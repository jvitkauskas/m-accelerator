#!/usr/bin/python3
"""Regenerate both untested D0.1 manufacturing options from the KiCad board."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

import pcbnew as k

here = Path(__file__).resolve().parent
pcb = here / "fm1-pim724.kicad_pcb"
fab = here.parent / "fab"
fab.mkdir(exist_ok=True)
subprocess.run([sys.executable, here / "check.py"], check=True)
board = k.LoadBoard(str(pcb))


def cli(*args, source=pcb):
    subprocess.run(["kicad-cli", "pcb", *args, source], check=True, stdout=subprocess.DEVNULL)


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


with (here / "nets.csv").open("w", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["Reference", "Pin", "Net", "X from left mm", "Y from top mm"])
    for f in sorted(board.GetFootprints(), key=lambda item: item.GetReference()):
        for pad in f.Pads():
            x, y = k.ToMM(pad.GetPosition())
            writer.writerow([f.GetReference(), pad.GetNumber(), pad.GetNetname(),
                             round(x - 26, 4), round(y - 70, 4)])

parts = rows(here / "parts.csv")
smt = {f.GetReference() for f in board.GetFootprints()
       if any(p.IsOnLayer(k.F_Paste) for p in f.Pads())}
assert sorted(r for p in parts for r in p["References"].split()) == sorted(smt)
assert len(smt) == 32


def assembly(folder, populate, positions):
    with (folder / "bom.csv").open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for part in parts:
            refs = [r for r in part["References"].split() if r in populate]
            if refs:
                w.writerow([part["MPN"], ",".join(refs), part["Footprint"], part["LCSC"]])
    with (folder / "cpl.csv").open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref, row in positions.items():
            if ref not in populate:
                continue
            # Starting offsets from m-card J2, J3 and U1. Confirm in assembler preview.
            x = float(row["PosX"])
            y = float(row["PosY"]) - {"J5": 1.79, "J6": 1.80}.get(ref, 0)
            rot = (float(row["Rot"]) + (180 if ref == "U7" else 0)) % 360
            w.writerow([ref, f"{x:.4f}mm", f"{y:.4f}mm", "Top", f"{rot:.1f}"])


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    cli("drc", "--all-track-errors", "--exit-code-violations", "-o", path / "drc.rpt")
    cli("export", "pos", "--format", "csv", "--side", "front", "--units", "mm",
        "--use-drill-file-origin", "--exclude-dnp", "--smd-only", "-o", fab / "kicad-pos.csv")
    positions = {p["Ref"]: p for p in rows(fab / "kicad-pos.csv")}
    assert set(positions) == smt
    for part in parts:
        for ref in part["References"].split():
            row = positions[ref]
            assert row["Val"] == part["Value"] and row["Package"] == part["Footprint"], ref
            assert row["Side"] == "top"
    cli("export", "gerbers", "--layers",
        "F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask", "--use-drill-file-origin", "-o", path)
    cli("export", "drill", "--format", "excellon", "--excellon-units", "mm",
        "--excellon-separate-th", "--drill-origin", "plot", "-o", tmp + "/")
    files = sorted(path.glob(pcb.stem + "*"))
    assert {f.suffix for f in files} >= {
        ".gtl", ".gbl", ".drl", ".gm1", ".gts", ".gbs", ".gto", ".gbo", ".gtp"}
    assert len(list(path.glob("*.drl"))) == 2

    # Leave J5 copper and mask intact, omit its stencil apertures on the hand-fit option.
    local = path / "local"
    local.mkdir()
    for pad in board.FindFootprintByReference("J5").Pads():
        layers = pad.GetLayerSet()
        layers.RemoveLayer(k.F_Paste)
        pad.SetLayerSet(layers)
    board.Save(str(local / pcb.name))
    cli("export", "gerbers", "--layers", "F.Paste", "--use-drill-file-origin",
        "-o", local, source=local / pcb.name)
    (paste,) = local.glob("*.gtp")
    for option, omit in [("factory", set()), ("hand-fit-j5", {"J5"})]:
        folder = fab / option
        folder.mkdir(exist_ok=True)
        assembly(folder, smt - omit, positions)
        with zipfile.ZipFile(folder / "gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(paste if omit and f.suffix == ".gtp" else f, f.name)
        print(option, len(smt - omit), "surface-mount placements")

subprocess.run([sys.executable, here / "verify_fab.py"], check=True)
subprocess.run([sys.executable, here / "assembly.py"], check=True)
cli("render", "--zoom", "1.34", "--width", "1360", "--height", "956",
    "--side", "top", "-o", here.parent / "docs" / "carrier.png")
