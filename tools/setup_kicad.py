#!/usr/bin/env python3
"""Register the GOcontroll KiCad library in a KiCad installation.

What it does, in the user's KiCad configuration folder (e.g. %APPDATA%\\kicad\\10.0):
  * kicad_common.json      -> sets the GOCONTROLL_* path variables to this repository
  * sym-lib-table          -> adds every symbols/*.kicad_sym library
  * fp-lib-table           -> adds every footprints/*.pretty library
  * design-block-lib-table -> adds every design_blocks/*.kicad_blocks library

Existing entries with the same name are updated, nothing else is touched. A backup of
every changed file is written next to it (<file>.gocontroll-backup).

Close KiCad before running: KiCad rewrites its settings when it exits and would undo
the changes. Uses only the Python standard library, so KiCad's bundled Python works:
    "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools\\setup_kicad.py
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

ENV_VARS = {
    "GOCONTROLL_3DMODEL_DIR": REPO / "3dmodels",
    "GOCONTROLL_FOOTPRINT_DIR": REPO / "footprints",
    "GOCONTROLL_SYMBOL_DIR": REPO / "symbols",
    "GOCONTROLL_TEMPLATE_DIR": REPO / "template",
    "GOCONTROLL_DESIGN_BLOCK_DIR": REPO / "design_blocks",
}

# (table file, folder variable, folder, library glob, table root token)
TABLES = [
    ("sym-lib-table", "GOCONTROLL_SYMBOL_DIR", REPO / "symbols", "*.kicad_sym", "sym_lib_table"),
    ("fp-lib-table", "GOCONTROLL_FOOTPRINT_DIR", REPO / "footprints", "*.pretty", "fp_lib_table"),
    ("design-block-lib-table", "GOCONTROLL_DESIGN_BLOCK_DIR", REPO / "design_blocks", "*.kicad_blocks",
     "design_block_lib_table"),
]


def config_dir(version: str) -> Path:
    """KiCad's per-user configuration folder for one major version."""
    base = os.environ.get("KICAD_CONFIG_HOME")
    if base:
        return Path(base) / version
    system = platform.system()
    if system == "Windows":
        return Path(os.environ["APPDATA"]) / "kicad" / version
    if system == "Darwin":
        return Path.home() / "Library" / "Preferences" / "kicad" / version
    xdg = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(xdg) / "kicad" / version


def kicad_running() -> bool:
    try:
        if platform.system() == "Windows":
            out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
            names = {line.split(",")[0].strip('"').lower() for line in out.splitlines() if line}
            return bool(names & {"kicad.exe", "eeschema.exe", "pcbnew.exe"})
        out = subprocess.run(["ps", "-A", "-o", "comm="], capture_output=True, text=True).stdout
        return any(Path(p.strip()).name.lower() in {"kicad", "eeschema", "pcbnew"} for p in out.splitlines())
    except OSError:
        return False  # cannot tell; do not block


def write(path: Path, text: str, dry_run: bool) -> None:
    if dry_run:
        return
    shutil.copy2(path, path.with_name(path.name + ".gocontroll-backup"))
    path.write_text(text, encoding="utf-8", newline="\n")


def update_env_vars(cfg: Path, dry_run: bool) -> list[str]:
    path = cfg / "kicad_common.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    env = data.setdefault("environment", {})
    if env.get("vars") is None:
        env["vars"] = {}
    vars_ = env["vars"]
    changes = []
    for name, folder in ENV_VARS.items():
        value = str(folder)
        if vars_.get(name) != value:
            changes.append(f"{name} = {value}")
            vars_[name] = value
    if changes:
        write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n", dry_run)
    return changes


def lib_line(indent: str, name: str, uri: str, descr: str) -> str:
    return f'{indent}(lib (name "{name}") (type "KiCad") (uri "{uri}") (options "") (descr "{descr}"))'


def update_table(cfg: Path, table: str, var: str, folder: Path, pattern: str, root: str,
                 dry_run: bool) -> list[str]:
    path = cfg / table
    text = path.read_text(encoding="utf-8")
    if not text.lstrip().startswith("(" + root):
        raise SystemExit(f"{path} does not look like a KiCad library table.")

    m = re.search(r"^([ \t]+)\(", text, re.M)
    indent = m.group(1) if m else "  "
    changes = []
    for lib in sorted(folder.glob(pattern)):
        name = lib.stem
        uri = "${%s}/%s" % (var, lib.name)
        entry = re.compile(r'^[ \t]*\(lib \(name "?%s"?\).*$' % re.escape(name), re.M)
        found = entry.search(text)
        if found:
            if f'(uri "{uri}")' in found.group(0):
                continue  # already correct, keep the user's description and options
            descr_m = re.search(r'\(descr "((?:[^"\\]|\\.)*)"\)', found.group(0))
            line = lib_line(indent, name, uri, descr_m.group(1) if descr_m else "GOcontroll")
            text = text[:found.start()] + line + text[found.end():]
            changes.append(f"{name}: updated -> {uri}")
        else:
            close = text.rstrip().rfind(")")
            line = lib_line(indent, name, uri, "GOcontroll")
            text = text[:close].rstrip("\n") + "\n" + line + "\n" + text[close:]
            changes.append(f"{name}: added -> {uri}")
    if changes:
        write(path, text, dry_run)
    return changes


def main() -> int:
    ap = argparse.ArgumentParser(description="Register the GOcontroll KiCad library in KiCad.")
    ap.add_argument("--kicad-version", default="10.0", help="KiCad config version folder (default 10.0)")
    ap.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    ap.add_argument("--force", action="store_true", help="run even if KiCad appears to be running")
    args = ap.parse_args()

    cfg = config_dir(args.kicad_version)
    print(f"Repository : {REPO}")
    print(f"KiCad config: {cfg}")

    missing = [f for f in ["kicad_common.json"] + [t[0] for t in TABLES] if not (cfg / f).is_file()]
    if missing:
        print(f"\nNot found in the config folder: {', '.join(missing)}\n"
              f"Start KiCad {args.kicad_version} once (and let it set up the default libraries), "
              f"close it, then run this script again.", file=sys.stderr)
        return 1

    if not args.dry_run and not args.force and kicad_running():
        print("\nKiCad is running. Close all KiCad windows first (KiCad overwrites its settings on exit),\n"
              "or pass --force if you are sure.", file=sys.stderr)
        return 1

    sections = [("Path variables (kicad_common.json)", update_env_vars(cfg, args.dry_run))]
    for table, var, folder, pattern, root in TABLES:
        sections.append((table, update_table(cfg, table, var, folder, pattern, root, args.dry_run)))

    for title, changes in sections:
        print(f"\n{title}:")
        print("\n".join(f"  {c}" for c in changes) if changes else "  up to date")

    if args.dry_run:
        print("\nDry run: nothing was written.")
    elif any(c for _, c in sections):
        print("\nDone. Backups were saved as *.gocontroll-backup. Start KiCad to use the library.")
    else:
        print("\nEverything was already set up.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
