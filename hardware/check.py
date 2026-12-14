"""Cross-check PIM724 header orientation and signal endpoints using KiCad 9."""

import csv
import io
from pathlib import Path
import pcbnew as k

root = Path(__file__).parent.resolve()
b = k.LoadBoard(str(root / "fm1-pim724.kicad_pcb"))


def check(ref, expected):
    fp = b.FindFootprintByReference(ref)
    pads = {int(p.GetNumber()): p.GetNetname() for p in fp.Pads() if p.GetNumber()}
    if isinstance(expected, str):
        expected = dict(enumerate(expected.split(), 1))
    for pin, net in expected.items():
        assert pads[pin] == net, (ref, pin, pads[pin], net)


check("J5", "GND LCD_9 LCD_8 J12_3V3 LCD_6 H_MOSI H_SCK H_CS H_DC GND GND GND")
check("J6", "GND LCD_9 LCD_8 J12_3V3 LCD_6 LCD_MOSI LCD_SCK LCD_CS LCD_DC GND GND GND")
check("J7", "SD_D2 SD_CS SD_DI CARD_3V3 SD_CLK GND SD_DO SD_D1 GND DETECT")
check("J8", "GND H_DC H_CS H_SCK H_MOSI")
check("J9", "GND LCD_DC LCD_CS LCD_SCK LCD_MOSI")
check("J10", "GND SD_DO SD_SEL SD_CLK SD_DI")
check(
    "U4",
    "L_OWN H_DC /GPIO4 LCD_DC H_CS /GPIO5 LCD_CS GND LCD_SCK /GPIO6 H_SCK LCD_MOSI /GPIO7 H_MOSI GND J12_3V3",
)
check(
    "U5",
    "S_OWN LEG_DO /GPIO8 SD_DO H_CS /GPIO9 SD_SEL GND SD_CLK /GPIO10 LEG_CLK SD_DI /GPIO11 LEG_DI GND J12_3V3",
)
check(
    "U6",
    "GND T_MOSI GND H_MOSI T_SCK GND H_SCK GND H_CS GND T_CS H_DC GND T_DC TAP_OFF J12_3V3",
)
check("U7", {2: "SD_SEL", 3: "GND", 4: "SD_CS", 5: "CARD_3V3"})
check("Q1", "TAP_GATE GND TAP_OFF")
check("JP1", "CARD_3V3 J12_3V3")
check("JP2", "L_OWN OWN")
check("JP3", "S_OWN OWN")
check("JP4", "TAP_GATE /GPIO13")
check("J11", "GND PICO_3V3 /GPIO16 /GPIO17 /GPIO18 MIC_SEL")
check("JP5", "GND MIC_SEL PICO_3V3")

# The two optional headers face opposite ways when viewed from the top.
for ref, count, y1, step in [("J11", 6, 48.8, -2.54), ("JP5", 3, 22.0, 2.54)]:
    f = b.FindFootprintByReference(ref)
    assert f.IsDNP() and len(list(f.Pads())) == count
    for i in range(count):
        pad = f.FindPadByNumber(str(i + 1))
        assert k.ToMM(pad.GetPosition()) == (101.1, round(70 + y1 + step*i, 3))
        assert pad.GetAttribute() == k.PAD_ATTRIB_PTH and not pad.IsOnLayer(k.F_Paste)
        assert k.ToMM(pad.GetDrillSize()) == (1, 1)
        assert (pad.GetShape() == k.PAD_SHAPE_RECT) == (i == 0)

# Keep the module supply separate from both J12_3V3 and CARD_3V3.
for net, endpoints in {
    "PICO_3V3": {"U8.36", "J11.2", "JP5.3"},
    "MIC_SEL": {"JP5.2", "J11.6"},
    "/GPIO16": {"U8.21", "J11.3"},
    "/GPIO17": {"U8.22", "J11.4"},
    "/GPIO18": {"U8.24", "J11.5"},
}.items():
    actual = {f"{f.GetReference()}.{p.GetNumber()}" for f in b.GetFootprints()
              for p in f.Pads() if p.GetNetname() == net}
    assert actual == endpoints, (net, actual)
print("Optional I2S header, selector, pin orientation and Pico power net checked.")

# As drawn in D0.2. Update these together with any approved changes to the board.
resistors = {
    "R11": ("470", "T_SCK /GPIO1"),
    "R12": ("510", "T_CS /GPIO2"),
    "R13": ("470", "T_MOSI /GPIO3"),
    "R14": ("510", "T_DC /GPIO12"),
    "R15": ("150", "H_DC LEG_DO"),
    "R16": ("470", "H_SCK LEG_CLK"),
    "R17": ("470", "H_MOSI LEG_DI"),
    "R18": ("10k", "H_CS GND"),
    "R19": ("47k", "LCD_CS J12_3V3"),
    "R20": ("6.8k", "SD_SEL GND"),
    "R21": ("47k", "CARD_3V3 SD_D2"),
    "R22": ("47k", "CARD_3V3 SD_DI"),
    "R23": ("47k", "CARD_3V3 SD_DO"),
    "R24": ("47k", "CARD_3V3 SD_D1"),
    "R25": ("5.1k", "L_OWN GND"),
    "R26": ("5.1k", "S_OWN GND"),
    "R27": ("1k", "OWN /GPIO14"),
    "R28": ("10k", "J12_3V3 TAP_OFF"),
    "R29": ("4.7k", "TAP_GATE GND"),
}
assert {f.GetReference() for f in b.GetFootprints() if f.GetReference().startswith("R")} == set(resistors)
for ref, (value, nets) in resistors.items():
    check(ref, nets)
    actual = b.FindFootprintByReference(ref).GetValue()
    assert actual == value, (ref, actual, value)
print(f"{len(resistors)} resistor values and connections checked.")

module = b.FindFootprintByReference("U8")
assert module.GetValue() == "PIM724"
assert len(list(module.Pads())) == 40
# PIM724 schematic, sheet 3, from top with USB-C up.
labels = (
    "GP0 GP1 GND GP2 GP3 GP4 GP5 GND GP6 GP7 GP8 GP9 GND GP10 GP11 GP12 GP13 GND GP14 GP15 "
    "GP16 GP17 GND GP18 GP19 GP20 GP21 GND GP22 RUN GP26 GP27 GND GP28 ADC_VREF 3V3 3V3_EN GND VSYS VBUS"
).split()
expected = {
    2: ("R11", 2, "Host clock"),
    4: ("R12", 2, "S/PDIF return to PC7"),
    5: ("R13", 2, "Host MOSI"),
    6: ("U4", 3, "LCD D/C, shared with module Qw/ST SDA"),
    7: ("U4", 6, "LCD CS active low, shared with module Qw/ST SCL"),
    9: ("U4", 10, "LCD clock"),
    10: ("U4", 13, "LCD MOSI"),
    11: ("U5", 3, "SD MISO"),
    12: ("U5", 6, "SD select active high before U7"),
    14: ("U5", 10, "SD clock"),
    15: ("U5", 13, "SD MOSI"),
    16: ("R14", 2, "Reply to PC8"),
    17: ("JP4", 2, "Enable U6 via Q1"),
    19: ("R27", 2, "LCD and SD takeover via JP2 and JP3"),
    21: ("J11", 3, "I2S microphone data input"),
    22: ("J11", 4, "I2S bit clock output"),
    24: ("J11", 5, "I2S word select output"),
    36: ("J11", 2, "Pico supply for optional microphone and JP5"),
}
assert len(labels) == 40
with io.StringIO() as out:
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["U8 pad", "PIM724", "Carrier net", "Role", "x from left mm", "y from top mm"])
    for i, label in enumerate(labels, 1):
        p = module.FindPadByNumber(str(i))
        x = 53.0 if i <= 20 else 70.78
        y = 1.37 + 2.54 * (i - 1 if i <= 20 else 40 - i)
        assert k.ToMM(p.GetPosition()) == (round(26 + x, 3), round(70 + y, 3))
        net = p.GetNetname()
        if i in expected:
            ref, pin, desc = expected[i]
            assert net == ("PICO_3V3" if i == 36 else "/GPIO" + label[2:])
            assert b.FindFootprintByReference(ref).FindPadByNumber(str(pin)).GetNetname() == net
        elif i in (3, 8, 13, 18, 23, 28, 38):
            assert net == label == "GND"
            desc = "Common ground"
        else:
            assert net == ""
            desc = "No carrier connection"
        w.writerow([i, label, net, desc, x, round(y, 3)])
    assert out.getvalue() == (root / "pins.csv").read_text(), "pins.csv differs from the checked board"
print("U8 positions, 17 GPIOs, Pico supply, 7 grounds, 15 unused pads and pins.csv checked.")
print("J5–J11, JP1–JP5, U4–U7 and Q1 pin maps checked.")
