# Making a D0.2 prototype

**Unbuilt, untested.** These files are for engineering prototypes. The layout has passed KiCad checks, but the assembly has not been approved in a manufacturer's preview or tested in an FM-1. Check component availability, orientation and cable fit before spending money.

The carrier is 80 × 51 mm, two copper layers, 1.6 mm thick with top-side parts. The board sits outside an open case. It has a hinged card socket and no hot-swap support. Print page 2 of the [assembly and fit PDF](assembly.pdf) at 100% on A4 landscape. Measure the 50 mm scale bar before cutting. Page 1 identifies the parts and highlights pad 1.

## Choose exactly one set

| Assembly plan | Gerbers and drills | JLCPCB BOM | Placement (CPL) |
|---|---|---|---|
| All 32 surface-mount parts assembled | [ZIP](factory/gerbers.zip) | [CSV](factory/bom.csv) | [CSV](factory/cpl.csv) |
| 31 parts assembled, fit J5 yourself | [ZIP](hand-fit-j5/gerbers.zip) | [CSV](hand-fit-j5/bom.csv) | [CSV](hand-fit-j5/cpl.csv) |

If you are hand-assembling the entire board, the first ZIP includes paste for all surface-mount parts. Both sets have the same copper, mask, silkscreen, outline, plated and non-plated drills. The second set omits the J5 stencil openings and that component in the BOM and placement file. Fit the same J5 before use. Do not mix the files across rows.

For another assembly house use the [values, references and part numbers](../hardware/parts.csv) and [raw KiCad positions](kicad-pos.csv) with its own rotation rules. The two JLCPCB CPLs use millimetres from the lower left, positive Y up. They start from the original m-card preview adjustments. J5 and J6 move down 1.79 mm and 1.80 mm respectively, and U7 rotates an extra 180°. These are assembler-specific assumptions.

**Inspect the preview.** Check all pads, especially J5 and J6 anchor tabs, J7 hinge and shell tabs, Q1 gate, U7 pin 1, and all three TSSOP packages. U4 and U5 have pin 1 at upper left. U6 has it at lower right. Do not accept connector substitutions on pitch alone. Compare each part with [page 1](assembly.pdf).

## Parts to add by hand

These are excluded from both factory BOMs and CPLs.

| Quantity | Part | Notes |
|---:|---|---|
| 1 | [Pimoroni Pico Plus 2 PIM724](https://shop.pimoroni.com/products/pimoroni-pico-plus-2) | Non-wireless, with a separate USB-C data and power cable |
| 2 each | 1×20 female sockets and matching male pin strips | 2.54 mm pitch, 17.78 mm row spacing. Fit female sockets to U8, males to the module unless already fitted. |
| 1 | Short wire link | Solder across JP1 to power the SD section |
| 3 each | 1×2 headers and removable shunts | 2.54 mm pitch for JP2–JP4. Leave all three shunts off initially. |
| 1 | 10-way, 0.5 mm pitch, same-side FFC (type A) | FM-1 J12 to J5. A 100 mm cable is a starting point for the open bench. The existing LCD tail goes to J6. |
| 1 | XUNPU FPC-05F-10PH20, C2856798 | Only if using the hand-fit J5 option |
| Optional | 1×6 header or short wires for J11 | 2.54 mm pitch. Connect a separate [3.3 V I²S microphone breakout](../hardware/README.md#optional-i2s-microphone) by signal name. |
| Optional | 1×3 header and one shunt for JP5 | 2.54 mm pitch. Leave open if the breakout selects its own channel. |
| As needed | Insulated supports, spare microSD, optional 1×5 headers | Support the USB end. Leave J8–J10 bare at first. |

Allow at least 5 mm of space between the PCBs as a prototype target. Check the actual gap under the SP/CE connector near pins 20 and 21. Mark pin 1 on the unkeyed sockets and place USB-C at the top. Check the BOOT and RESET buttons, display latch, SD lid and USB cable access.

**Before connecting power, follow the [bring-up checklist](../docs/bring-up.md).** The two display ribbon connectors have different contact sides.

## Rebuild or audit

Use KiCad 9 with the standard footprints, `kicad-cli`, the matching `pcbnew` Python module and ReportLab. The original export used KiCad 9.0.8. Run from the repository root with assertions enabled.

```sh
# Inspect the checked-in set without rewriting it
python3 hardware/check.py
python3 hardware/verify_fab.py
kicad-cli pcb drc --all-track-errors --exit-code-violations -o /tmp/d01-drc.rpt hardware/fm1-pim724.kicad_pcb

# Regenerate both sets, the raw positions, pad list, drawing and render
python3 hardware/export.py
```

The scripts verify expected wiring, resistor values, U8 coordinates, the outline, drill centres and diameters, stencil locations, BOM membership and placement transforms. They do not prove the footprints match the delivered parts or validate the assembler's library. If you move parts, update the manual annotations in [assembly.py](../hardware/assembly.py) and review the drawing. KiCad adds timestamps to exports.
