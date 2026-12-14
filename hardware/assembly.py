"""Generate the D0.2 component reference and printable fit template."""
from pathlib import Path
import pcbnew as k
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4, landscape

here = Path(__file__).resolve().parent
b = k.LoadBoard(str(here / "fm1-pim724.kicad_pcb"))
c = canvas.Canvas(str(here.parent / "fab" / "assembly.pdf"), pagesize=landscape(A4), invariant=1)
c.setTitle("m-accelerator   /   D0.2   /   Placement and actual-size fit")
ink, pad, accent, body, red = "#132D41", "#597587", "#046A61", "#E0F4EF", "#BC360B"


def label(x, y, msg, size=9, col=ink, bold=False, center=False):
    c.setFillColor(HexColor(col))
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    (c.drawCentredString if center else c.drawString)(x * mm, (210 - y) * mm, msg)


def rect(x, y, w, h, color, stroke=False):
    c.setFillColor(HexColor(color))
    c.setStrokeColor(HexColor(ink))
    c.setLineWidth(0.55)
    c.rect(x * mm, (210 - y - h) * mm, w * mm, h * mm, fill=1, stroke=int(stroke))


def draw(ox, oy, m, detail):
    def xy(v):
        x, y = k.ToMM(v)
        return ox + (x - 26) * m, oy + (y - 70) * m

    def text(x, y, msg, size=9, col=ink):
        label(ox + x*m, oy + y*m + size*0.12, msg, size, col, True, True)

    rect(ox, oy, 80*m, 51*m, "#F3F7F9", True)
    rect(ox+51.39*m, oy, 21*m, 51*m, body, True)
    for x, y, w, h in [(7.4,0.8,11.2,6.8), (20.55,0.8,9.9,6.8), (7.5,33.8,15,16)]:
        rect(ox+x*m, oy+y*m, w*m, h*m, body, True)
    for f in b.GetFootprints():
        ref = f.GetReference()
        for p in f.Pads():
            x, y = xy(p.GetPosition())
            w, h = k.ToMM(p.GetSize())
            if int(p.GetOrientationDegrees()) % 180:
                w, h = h, w
            one = p.GetNumber() == "1" and ref.startswith(("J","U","Q"))
            color = red if one else pad
            if p.GetShape() == k.PAD_SHAPE_CIRCLE:
                c.setFillColor(HexColor(color))
                c.circle(x*mm, (210-y)*mm, m*w/2*mm, fill=1, stroke=0)
            else:
                rect(x-m*w/2, y-m*h/2, m*w, m*h, color)
            if p.GetDrillSize().x:
                c.setFillColor(HexColor("#ffffff"))
                c.circle(x*mm, (210-y)*mm, m*k.ToMM(p.GetDrillSize().x)/2*mm, fill=1, stroke=0)
    for x,y,t in [(13,3.3,"J6"),(25.5,3.3,"J5"),(15,42,"J7"),(61.89,2.1,"USB-C"),
                  (61.89,22,"U8"),(61.89,26,"PIM724")]:
        text(x, y, t, 11 if detail else 6)
    for y,t in [(18.75,"JP5 CH"), (32.95,"J11 MIC")]:
        text(76.3,y,t,8 if detail else 4.2,accent)
    if not detail:
        return
    for ref, names in [("J11", ("GND","3V3","DAT","BCK","WS","SEL")), ("JP5", ("GND","SEL","3V3"))]:
        header = b.FindFootprintByReference(ref)
        for pin, name in enumerate(names, 1):
            _, y = xy(header.FindPadByNumber(str(pin)).GetPosition())
            label(ox + 78.1*m, y + 0.9, name, 7.5, ink, True, True)
    for x,y,t in [(13,4.7,"LCD UP"),(25.5,4.7,"J12 DOWN"),(15,44,"HINGED SD"),
                  (61.89,29,"Two raised sockets"),(61.89,46,"SP/CE below"),
                  (56,1.35,"1"),(67.7,1.35,"40")]:
        text(x,y,t,8,accent)
    for x,y,t in [(10.5,15,"U4"),(20,24,"U5"),(35,14,"U6"),(8.65,27.8,"U7"),
                  (35,21.8,"Q1"),(39,6.25,"J8"),(3,8.5,"J9"),(25,30.5,"J10"),
                  (4,27.7,"JP1"),(36.3,35.35,"JP2"),(36.3,40.5,"JP3"),(42.4,28.5,"JP4")]:
        text(x,y,t,9)
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref[0] not in "RC":
            continue
        x,y = xy(f.GetPosition())
        c.saveState()
        c.translate(x*mm,(210-y)*mm)
        if int(f.GetOrientationDegrees()) % 180:
            c.rotate(90)
        c.setFillColor(HexColor("#ffffff"))
        c.rect(-2.6*mm,-1.35*mm,5.2*mm,2.7*mm,fill=1,stroke=0)
        c.setFillColor(HexColor(ink))
        c.setFont("Helvetica-Bold",7.5)
        c.drawCentredString(0,-2.6,ref)
        c.restoreState()


label(23,13,"m-accelerator   /   D0.2     +     Component side",17,ink,True)
label(162,12,"Orange marks pad 1 on ICs, Q1, headers and sockets.",10,red,True)
label(23,20,"Untested prototype. Check pick origins and pin 1 in the assembly preview. J5 and J6 cable line 1 lands on pad 10.",10)
draw(18,26,3.26,True)
label(23,201,"Fit JP1 as a wire link. Start with JP2 to JP5 open and J11 empty. J11 pin 1 is at the bottom. Page 2 prints at actual size.",10,accent,True)
c.showPage()
label(22,21,"m-accelerator   /   D0.2     +     Paper fit check",18,ink,True)
label(22,30,"A4 landscape. Print at 100% with scaling disabled. Measure the scale bar before cutting along the 80 x 51 mm outline.",10)
draw(30,75,1,False)
for x,t,y in [(43,"J6 LCD up",60),(55.5,"J5 host down",51),(91.89,"USB-C",60)]:
    label(x,y,t,8,accent,True,True)
    rect(x-0.1,y+2,0.2,72-y,accent)
rect(30,141,50,0.35,ink)
for x in [30,80]:
    rect(x,139,0.35,4,ink)
label(55,149,"50 mm",9,ink,True,True)
for i,(title,lines) in enumerate([
    ("Ribbons",["Place the paper beside the open instrument.", "Check both tails can approach the top edge without a fold.",
                 "J6 takes the LCD tail. J5 takes a same-side 10-way FFC."]),
    ("Module",["Centre the USB-C plug above U8. Leave room for the cable.",
                "Allow at least 5 mm between the PCBs for this prototype.",
                "Support the right edge on an insulated foot."]),
    ("Access",["Check the SD lid and the latches with test leads attached.",
                "Leave J8 and J10 bare until clearance is confirmed.",
                "The shaded envelopes are approximate. Verify with actual parts."])]):
    y = 55 + i * 38
    label(133,y,title,13,accent,True)
    for j,line in enumerate(lines):
        label(133,y+7+5.4*j,line,10)
label(22,189,"Only the second page is actual size. Pads are simplified. Do not use the paper drawing as a drill pattern.",10,pad)
c.save()
