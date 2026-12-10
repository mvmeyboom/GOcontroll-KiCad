#!/usr/bin/env python3
"""Price the BOM of a KiCad project with KiCost.

1. Exports the BOM of the project with kicad-cli (KiCad 10).
2. Cleans it for KiCost:
   * parts marked DNP or "exclude from BOM" in KiCad are left out (KiCost does not read those flags)
   * one part number per part: the first non-empty of "Manufacturer Part Number", "MPN",
     "Manufacturer Number", "Part Number", "part#", "manf#" that is not the manufacturer's name
   * one manufacturer per part ("Manufacturer", "manf", or a manf# that holds the manufacturer name)
   * distributor part numbers (mouser#, digikey#, farnell#, ...) are kept, every other field is
     dropped, so KiCost does not stop on fields such as "Automotive Qualification"
3. Lists every part without a part number (those cannot be priced).
4. Runs KiCost and writes <project>_cost.xlsx next to the (first) project. Several projects give one
   combined BOM, for example all boards of one product.

KiCost must be installed (pip install kicost) and set up with your distributor API keys
(kicost --setup, see https://hildogjr.github.io/KiCost/). Nothing in the project is changed.

Usage:
  python tools/kicost_bom.py PROJECT [PROJECT ...] [-n 100] [--currency EUR] [--check]
  extra KiCost options go after "--", e.g.  ... -- --include mouser digikey
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import OrderedDict, defaultdict
from pathlib import Path

MPN_FIELDS = ["manufacturer part number", "mpn", "manufacturer number", "part number", "part#", "manf#"]
MANF_FIELDS = ["manufacturer", "manf", "mfr", "mfg"]
DISTRIBUTORS = ["arrow", "digikey", "farnell", "mouser", "newark", "rs", "tme", "lcsc"]
DIST_RE = re.compile(r"^(%s)[ _-]?(#|pn|p#|part#|vendor#|vp#|vpn|num)$" % "|".join(DISTRIBUTORS), re.I)
NO = {"", "0", "no", "false"}


def find_kicad_cli():
    cands = [shutil.which("kicad-cli"), str(Path(sys.executable).parent / "kicad-cli.exe"),
             "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"]
    for v in ("10.0", "10.99"):
        cands.append(str(Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "KiCad" / v / "bin" / "kicad-cli.exe"))
    return next((c for c in cands if c and Path(c).is_file()), None)


def find_kicost():
    exe = shutil.which("kicost")
    if exe:
        return [exe]
    for py in ("py", "python3", "python"):
        p = shutil.which(py)
        if p and subprocess.run([p, "-c", "import kicost"], capture_output=True).returncode == 0:
            return [p, "-m", "kicost"]
    return None


def project_of(arg):
    p = Path(arg).resolve()
    if p.is_file() and p.suffix in (".kicad_pro", ".kicad_sch"):
        return p.with_suffix(".kicad_pro")
    pros = sorted(p.glob("*.kicad_pro")) if p.is_dir() else []
    if len(pros) == 1:
        return pros[0]
    sys.exit(f"Give a project folder with one .kicad_pro, or the .kicad_pro itself: {arg}")


def fields_of(el):
    return OrderedDict((f.get("name"), (f.text or "").strip()) for f in el.findall("fields/field"))


def clean(xml_in, xml_out):
    tree = ET.parse(xml_in); root = tree.getroot()
    lib = {}
    libparts = root.find("libparts")
    if libparts is not None:
        for lp in libparts:
            lib[(lp.get("lib"), lp.get("part"))] = fields_of(lp)
        libparts.clear()
    comps = root.find("components")
    report = {"dnp": [], "no_mpn": defaultdict(list), "conflict": [], "priced": 0}
    for c in list(comps):
        ref = c.get("ref")
        props = {p.get("name"): (p.get("value") or "") for p in c.findall("property")}
        if ref.startswith("#") or any(k in props and props[k].lower() not in NO - {""}
                                      for k in ("dnp", "exclude_from_bom")):
            comps.remove(c); report["dnp"].append(ref); continue
        src = c.find("libsource")
        f = OrderedDict(lib.get((src.get("lib"), src.get("part")), {}) if src is not None else {})
        f.update(fields_of(c))
        low = {k.lower(): v for k, v in f.items() if v and v != "~"}
        manf = next((low[k] for k in MANF_FIELDS if k in low), "")
        names = {low[k] for k in MANF_FIELDS if k in low}
        # a part number contains a digit; a manufacturer name stored in manf# / part# does not count
        cands = [(k, low[k]) for k in MPN_FIELDS if k in low and low[k] not in names and re.search(r"\d", low[k])]
        if not manf:
            manf = next((low[k] for k in ("manf#", "part#") if k in low and not re.search(r"\d", low[k])), "")
        mpn = cands[0][1] if cands else ""
        if len({v for _, v in cands}) > 1:
            # prefer the part number that a distributor part number (e.g. mouser# 660-RK73...) confirms
            norm = lambda s: re.sub(r"[^0-9A-Z]", "", s.upper())
            dist = [norm(v) for k, v in f.items() if DIST_RE.match(k) and v]
            confirmed = [v for _, v in cands if any(norm(v) and norm(v) in d for d in dist)]
            why = "first field"
            if confirmed and len(set(confirmed)) == 1:
                mpn, why = confirmed[0], "matches the distributor number"
            shown = {}
            for k, v in cands:
                shown.setdefault(v, k)
            report["conflict"].append(f"{ref} ({c.findtext('value')}): "
                                      + ", ".join(f"{v} [{k}]" for v, k in shown.items())
                                      + f"  -> using {mpn} ({why})")
        keep = [("manf#", mpn), ("manf", manf)]
        keep += [(k.lower(), v) for k, v in f.items() if DIST_RE.match(k) and v]
        if "description" in low:
            keep.append(("desc", low["description"]))
        flds = c.find("fields")
        if flds is None:
            flds = ET.SubElement(c, "fields")
        flds.clear()
        for k, v in keep:
            if v:
                ET.SubElement(flds, "field", name=k).text = v
        for p in c.findall("property"):
            c.remove(p)
        if mpn:
            report["priced"] += 1
        else:
            fp = (c.findtext("footprint") or "").split(":")[-1]
            report["no_mpn"][(c.findtext("value") or "", fp)].append(ref)
    tree.write(xml_out, encoding="UTF-8", xml_declaration=True)
    return report


def main():
    argv = sys.argv[1:]
    extra = []
    if "--" in argv:
        i = argv.index("--"); extra = argv[i + 1:]; argv = argv[:i]
    ap = argparse.ArgumentParser(description="Price a KiCad project's BOM with KiCost.")
    ap.add_argument("projects", nargs="+", help="project folder(s), .kicad_pro or top-level .kicad_sch; several "
                    "projects give one combined BOM (e.g. all boards of one product)")
    ap.add_argument("-n", "--qty", nargs="+", default=["100"],
                    help="number of boards, one value for all projects or one per project (default 100); "
                         "can be changed afterwards in the spreadsheet's Board Qty cell")
    ap.add_argument("--currency", default="EUR", help="currency (default EUR)")
    ap.add_argument("-o", "--output", help="output .xlsx (default: <first project>_cost.xlsx next to it)")
    ap.add_argument("--check", action="store_true", help="only check the BOM, do not ask distributors for prices")
    a = ap.parse_args(argv)

    pros = [project_of(p) for p in a.projects]
    qty = a.qty * len(pros) if len(a.qty) == 1 else a.qty
    if len(qty) != len(pros):
        sys.exit("Give one board quantity for all projects, or one per project.")
    cli = find_kicad_cli()
    if not cli:
        sys.exit("kicad-cli not found. Install KiCad 10.")
    with tempfile.TemporaryDirectory() as td:
        cleaned = []
        for i, pro in enumerate(pros):
            print(f"\n== {pro.name}  ({qty[i]} boards)")
            raw, out_xml = Path(td) / f"raw{i}.xml", Path(td) / f"{pro.stem}.xml"
            r = subprocess.run([cli, "sch", "export", "python-bom", str(pro.with_suffix(".kicad_sch")), "-o", str(raw)],
                               capture_output=True, text=True)
            if r.returncode or not raw.exists():
                sys.exit(f"BOM export failed:\n{r.stdout}{r.stderr}")
            rep = clean(raw, out_xml); cleaned.append(str(out_xml))
            total = rep["priced"] + sum(len(v) for v in rep["no_mpn"].values())
            print(f"BOM: {total} parts, {rep['priced']} with a part number, {len(rep['dnp'])} DNP / excluded left out")
            if rep["conflict"]:
                print(f"\nParts with more than one different part number ({len(rep['conflict'])}). "
                      "Please correct these fields in the schematic:")
                for x in rep["conflict"]:
                    print(f"   {x}")
            if rep["no_mpn"]:
                print(f"\nParts WITHOUT a part number ({total - rep['priced']}), these cannot be priced:")
                for (val, fp), refs in sorted(rep["no_mpn"].items(), key=lambda kv: -len(kv[1])):
                    print(f"   {len(refs):3}x  {val:22} {fp:32} {', '.join(refs[:8])}{' ...' if len(refs) > 8 else ''}")
        if a.check:
            return 0

        kicost = find_kicost()
        if not kicost:
            sys.exit("\nKiCost not found. Install it with:  pip install kicost   and set up your distributor keys "
                     "with:  kicost --setup")
        out = Path(a.output) if a.output else pros[0].with_name(f"{pros[0].stem}_cost.xlsx")
        cmd = kicost + ["-i", *cleaned, "-o", str(out), "-w", "-n", *qty, "--currency", a.currency] + extra
        print(f"\nRunning KiCost ...")
        # UTF-8 mode: older KiCost versions read the XML with the Windows code page and fail on "Ω" / "µ"
        r = subprocess.run(cmd, env={**os.environ, "PYTHONUTF8": "1"})
        if r.returncode == 0 and out.exists():
            print(f"\nDone: {out}")
        return r.returncode


if __name__ == "__main__":
    sys.exit(main())
