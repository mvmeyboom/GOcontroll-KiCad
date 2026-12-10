#!/usr/bin/env python3
"""Update a KiCad project made with an older GOcontroll library to the current one.

What it does, for every schematic (*.kicad_sch) in the project folder:
  * GOcontroll:<name> and GO_<old>:<name>  -> GO_<category>:<name> (the library the symbol is in now)
  * renamed symbols (tools/symbol_renames.json, e.g. "0402 10kOhm" -> R_0402_10k) get their new name
  * the symbol copy embedded in the schematic is refreshed from the library, but ONLY when every pin
    keeps exactly the same number, position and orientation. Otherwise the project keeps its own
    copy, so no wire can come loose; the report lists those symbols.
  * a project sym-lib-table entry for the removed GOcontroll symbol library is removed.

Safety:
  * a zip backup of all changed files is written next to the project before anything changes
  * if kicad-cli is found, the netlist is exported before and after; if it differs in any way the
    backup is restored automatically
  * nothing is written with --dry-run

Footprints are not touched: the GOcontroll footprint library and footprint names did not change.
Close the project in KiCad first.

Usage:
  python tools/update_project.py PROJECT_FOLDER_OR_.kicad_pro [...] [--dry-run] [--no-verify]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SYMBOLS = REPO / "symbols"


# ---------------------------------------------------------------- library

def load_library():
    """name -> (library, block text) for every symbol in symbols/*.kicad_sym"""
    lib = {}
    for f in sorted(SYMBOLS.glob("*.kicad_sym")):
        t = f.read_text(encoding="utf-8").replace("\r\n", "\n")
        starts = [m for m in re.finditer(r'^\t\(symbol "([^"]+)"\n', t, re.M)]
        for i, m in enumerate(starts):
            end = starts[i + 1].start() if i + 1 < len(starts) else t.rstrip().rfind(")")
            lib.setdefault(m.group(1), (f.stem, t[m.start():end].rstrip("\n") + "\n"))
    return lib


def load_renames():
    p = Path(__file__).resolve().parent / "symbol_renames.json"
    return json.loads(p.read_text(encoding="utf-8"))["renames"] if p.exists() else {}


def cache_block(lid, block, name):
    """library block -> lib_symbols entry for a schematic (one extra tab, prefixed name)"""
    block = block.replace(f'\t(symbol "{name}"\n', f'\t(symbol "{lid}"\n', 1)
    return "".join("\t" + line if line.strip() else line for line in block.splitlines(True))


def pinmap(block):
    d = {}
    for m in re.finditer(r'\(pin (\w+) \w+\s+\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\).*?\(number "([^"]*)"', block, re.S):
        for n in m.group(5).strip("[]").split(","):
            d.setdefault(n, set()).add((m.group(1) == "no_connect", round(float(m.group(2)), 3),
                                        round(float(m.group(3)), 3), round(float(m.group(4))) % 360))
    return d


# ---------------------------------------------------------------- schematic

def update_schematic(text, lib, renames):
    """returns (new text, report dict)"""
    t = text.replace("\r\n", "\n")
    rep = {"remapped": set(), "refreshed": set(), "kept": set(), "unknown": set()}

    def new_id(lid):
        nick, name = lid.split(":", 1)
        if nick != "GOcontroll" and not nick.startswith("GO_"):
            return lid
        name2 = renames.get(name, name)
        if name2 not in lib:
            rep["unknown"].add(lid)
            return lid
        return f"{lib[name2][0]}:{name2}"

    def sub(m):
        old = m.group(2); new = new_id(old)
        if new != old:
            rep["remapped"].add(f"{old} -> {new}")
        return f'{m.group(1)}{new}"'

    t = re.sub(r'(\(lib_id "|\n\t\t\(symbol ")((?:GOcontroll|GO_[A-Za-z]+):[^"]+)"', sub, t)

    for lid in sorted(set(re.findall(r'\(lib_id "(GO_[A-Za-z]+:[^"]+)"', t))):
        key = f'\n\t\t(symbol "{lid}"\n'
        a = t.find(key)
        name = lid.split(":", 1)[1]
        if a < 0 or name not in lib or lib[name][0] != lid.split(":")[0]:
            continue
        a += 1
        b = t.index("\n\t\t)\n", a) + 5
        new = cache_block(lid, lib[name][1], name)
        if t[a:b] == new:
            continue
        if pinmap(t[a:b]) == pinmap(new):
            t = t[:a] + new + t[b:]
            rep["refreshed"].add(name)
        else:
            rep["kept"].add(name)
    return t, rep


def update_lib_table(path):
    t = path.read_text(encoding="utf-8")
    t2 = re.sub(r'\n\s*\(lib \(name "?GOcontroll"?\)[^\n]*GOcontroll\.kicad_sym[^\n]*\)', "", t)
    return t2 if t2 != t else None


# ---------------------------------------------------------------- kicad-cli

def find_kicad_cli():
    cands = [shutil.which("kicad-cli"), str(Path(sys.executable).parent / "kicad-cli.exe"),
             "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"]
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),):
        for v in ("10.0", "10.99", "9.99"):
            cands.append(str(Path(base) / "KiCad" / v / "bin" / "kicad-cli.exe"))
    return next((c for c in cands if c and Path(c).is_file()), None)


def netlist(cli, sch):
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "n.net"
        r = subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadsexpr", str(sch), "-o", str(out)],
                           capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            return None
        t = out.read_text(encoding="utf-8")
    t = t[t.index("\t(nets"):] if "\t(nets" in t else ""
    nets = {}
    for blk in re.split(r"\n\t\t\(net\n", t)[1:]:
        nodes = tuple(sorted(re.findall(r'\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', blk)))
        nets[nodes] = re.search(r'\(name "([^"]*)"\)', blk).group(1)
    return nets


# ---------------------------------------------------------------- main

def project_of(arg):
    p = Path(arg).resolve()
    if p.is_file() and p.suffix == ".kicad_pro":
        return p
    if p.is_dir():
        pros = sorted(p.glob("*.kicad_pro"))
        if len(pros) == 1:
            return pros[0]
        if not pros:
            sys.exit(f"No .kicad_pro in {p}")
        sys.exit(f"More than one .kicad_pro in {p}; pass the .kicad_pro file itself")
    sys.exit(f"Not a project folder or .kicad_pro: {arg}")


def process(pro, lib, renames, dry, verify, cli):
    root = pro.parent
    top = pro.with_suffix(".kicad_sch")
    print(f"\n== {pro.name}  ({root})")
    locks = [p.name for p in root.glob("*.lck")]
    if locks and not dry:
        print(f"   SKIPPED: the project seems to be open in KiCad ({', '.join(locks)}). Close it and run again.")
        return False
    schs = [p for p in sorted(root.rglob("*.kicad_sch")) if "-backups" not in str(p.relative_to(root))]
    changes, total = {}, {"remapped": set(), "refreshed": set(), "kept": set(), "unknown": set()}
    for s in schs:
        raw = s.read_bytes().decode("utf-8")
        new, rep = update_schematic(raw, lib, renames)
        for k in total:
            total[k] |= rep[k]
        if new != raw.replace("\r\n", "\n"):
            changes[s] = new.replace("\n", "\r\n") if "\r\n" in raw else new
    table = root / "sym-lib-table"
    if table.exists():
        t2 = update_lib_table(table)
        if t2 is not None:
            changes[table] = t2
            print("   sym-lib-table: entry for the old GOcontroll symbol library removed")

    for k, title in (("remapped", "renamed references"), ("refreshed", "symbols refreshed from the library"),
                     ("kept", "symbols kept as the project's own copy (pins differ from the library)"),
                     ("unknown", "references not found in the library (left unchanged)")):
        if total[k]:
            print(f"   {title}: {len(total[k])}")
            for x in sorted(total[k]):
                print(f"      {x}")
    if not changes:
        print("   Already up to date.")
        return True
    if dry:
        print(f"   Dry run: {len(changes)} file(s) would change, nothing written.")
        return True

    before = netlist(cli, top) if (verify and cli and top.exists()) else None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = root / f"{pro.stem}-gocontroll-update-backup-{stamp}.zip"
    with zipfile.ZipFile(backup, "w", zipfile.ZIP_DEFLATED) as z:
        for f in changes:
            z.write(f, f.relative_to(root))
    for f, content in changes.items():
        f.write_bytes(content.encode("utf-8"))
    print(f"   {len(changes)} file(s) updated; backup: {backup.name}")

    if before is not None:
        after = netlist(cli, top)
        if after != before:
            with zipfile.ZipFile(backup) as z:
                z.extractall(root)
            print("   !! The netlist changed, so the backup was restored and the project is as it was."
                  " Please report this project.")
            return False
        print(f"   Netlist check: {len(after)} nets, identical before and after.")
    elif verify:
        print("   (kicad-cli not found: netlist not checked. Run ERC and compare the netlist yourself.)")
    if total["kept"]:
        print("   Do not use 'Update symbols from library' on the kept symbols without checking the wiring"
              " (and their footprint pads) first.")
    return True


def main():
    ap = argparse.ArgumentParser(description="Update a KiCad project to the current GOcontroll library.")
    ap.add_argument("projects", nargs="+", help="project folder(s) or .kicad_pro file(s)")
    ap.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    ap.add_argument("--no-verify", action="store_true", help="skip the kicad-cli netlist check")
    a = ap.parse_args()
    lib, renames = load_library(), load_renames()
    cli = None if a.no_verify else find_kicad_cli()
    print(f"GOcontroll library: {REPO}  ({len(lib)} symbols)")
    print(f"kicad-cli: {cli or 'not found'}")
    ok = all([process(project_of(p), lib, renames, a.dry_run, not a.no_verify, cli) for p in a.projects])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
