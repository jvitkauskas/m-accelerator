#!/usr/bin/python3
"""Check D0.1 Gerbers, Excellon holes and stencil populations against the KiCad board."""

from pathlib import Path
import csv
import math
import re
import zipfile
import pcbnew as k

here = Path(__file__).parent.resolve()
b = k.LoadBoard(str(here / "fm1-pim724.kicad_pcb"))
pads = [p for f in b.GetFootprints() for p in f.Pads()]
holes = {"PTH": [], "NPTH": []}
for pad in pads:
    dx, dy = k.ToMM(pad.GetDrillSize())
    if dx:
        x, y = k.ToMM(pad.GetPosition())
        holes["NPTH" if pad.GetAttribute() == k.PAD_ATTRIB_NPTH else "PTH"].append(
            (x - 26, 121 - y, min(dx, dy), max(dx, dy))
        )
for v in b.GetTracks():
    if isinstance(v, k.PCB_VIA):
        x, y = k.ToMM(v.GetPosition())
        d = k.ToMM(v.GetDrillValue())
        holes["PTH"].append((x - 26, 121 - y, d, d))


def check_holes(kind, raw):
    remaining = holes[kind].copy()
    assert f",1,2,{kind}" in raw
    tools = dict(re.findall(r"^(T\d+)C([0-9.]+)", raw, re.M))
    for line in raw.splitlines():
        if line in tools:
            d = float(tools[line])
        if not line.startswith("X"):
            continue
        coords = re.findall(r"X([-0-9.]+)Y([-0-9.]+)", line)
        x, y = map(float, coords[0])
        u, v = map(float, coords[-1])
        actual = ((x + u) / 2, (y + v) / 2, d, d + math.hypot(u - x, v - y))
        matches = [h for h in remaining if math.dist(h, actual) < 0.0011]
        assert len(matches) == 1, (line, actual, matches)
        remaining.remove(matches[0])
    assert not remaining, remaining


fab = here.parent / "fab"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def inspect(option, skip):
    folder = fab / option
    with zipfile.ZipFile(folder / "gerbers.zip") as archive:
        assert archive.testzip() is None
        files = {n: archive.read(n) for n in archive.namelist()}
    paste = files["fm1-pim724-F_Paste.gtp"].decode()
    apertures = {}
    for ref, body in re.findall(r"%TO\.C,([^*]+)\*%(.*?)%TD\*%", paste, re.S):
        apertures.setdefault(ref, []).extend(re.findall(r"X(\d+)Y(\d+)D03", body))
    bom = read(folder / "bom.csv")
    refs = [ref for row in bom for ref in row["Designator"].split(",")]
    placements = read(folder / "cpl.csv")
    expected = {f.GetReference() for f in b.GetFootprints()
                if any(p.IsOnLayer(k.F_Paste) for p in f.Pads())} - skip
    assert sorted(refs) == sorted(expected) == sorted(apertures)
    assert sorted(row["Designator"] for row in placements) == sorted(expected)
    lookup = {r: part for part in read(here / "parts.csv") for r in part["References"].split()}
    for row in bom:
        for ref in row["Designator"].split(","):
            part = lookup[ref]
            assert (part["MPN"], part["LCSC"], part["Footprint"]) == (
                row["Comment"], row["LCSC Part #"], row["Footprint"])
            assert part["Value"] == b.FindFootprintByReference(ref).GetValue()
    for row in placements:
        ref = row["Designator"]
        f = b.FindFootprintByReference(ref)
        x, y = k.ToMM(f.GetPosition())
        offset = {"J5": 1.79, "J6": 1.8}.get(ref, 0)
        assert abs(float(row["Mid X"].removesuffix("mm")) - (x - 26)) < 0.0001
        assert abs(float(row["Mid Y"].removesuffix("mm")) - (121 - y - offset)) < 0.0001
        assert row["Layer"] == "Top"
        assert float(row["Rotation"]) == (f.GetOrientationDegrees() + 180 * (ref == "U7")) % 360
        pads = [(p.GetPosition().x - 26000000, 121000000 - p.GetPosition().y)
                for p in f.Pads() if p.IsOnLayer(k.F_Paste)]
        assert sorted(pads) == sorted((int(x), int(y)) for x, y in apertures[ref]), ref
    print(option, len(expected), "BOM, placement and paste matches")
    return files


full = inspect("factory", set())
local = inspect("hand-fit-j5", {"J5"})
assert full.keys() == local.keys()
assert {f for f in full if full[f] != local[f]} == {"fm1-pim724-F_Paste.gtp"}
outline = full["fm1-pim724-Edge_Cuts.gm1"].decode()
assert set(re.findall(r"X(\d+)Y(\d+)D0[12]", outline)) == {
    ("0", "0"), ("0", "51000000"), ("75000000", "0"), ("75000000", "51000000"),
}
for kind in holes:
    check_holes(kind, full[f"fm1-pim724-{kind}.drl"].decode())
    print(kind, len(holes[kind]), "centres and sizes match")
