"""Does the metal case or the SFP+ cage touch copper on the board that is not ground?

Run after build_enclosure.py with KiCad's Python:  /usr/bin/python3 check_contact.py
Tub: contact areas from contact.json, widened by MARGIN. Cage: areas read from HCTL's drawing HC-SFP-01L.
Solder mask is not counted as insulation. Card coordinates (KiCad X = 100 + x, Y = 100 - y).
"""
import json
import os
import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
MARGIN = 0.2
b = P.LoadBoard(os.path.join(os.path.dirname(HERE), "framework_card.kicad_pcb"))


def region(polys, grow=0):
    s = P.SHAPE_POLY_SET()
    for q in polys:
        s.NewOutline()
        for x, y in q:
            s.Append(P.VECTOR2I(int((100 + x) * 1e6), int((100 - y) * 1e6)))
    s.Simplify()
    if grow:
        s.Inflate(int(grow * 1e6), P.CORNER_STRATEGY_ROUND_ALL_CORNERS, 5000)
    return s


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def report(name, zone, layer):
    hits = []
    pads = [(p, f.GetReference() + "." + p.GetNumber()) for f in b.GetFootprints() for p in f.Pads() if p.GetNumber()]
    for it, label in [(t, "via" if t.Type() == P.PCB_VIA_T else "track") for t in b.GetTracks()] + pads:
        if not it.IsOnLayer(layer) or it.GetNetname().split("/")[-1] == "GND":
            continue
        s = P.SHAPE_POLY_SET()
        it.TransformShapeToPolygon(s, layer, 0, 5000, P.ERROR_OUTSIDE)
        s.BooleanIntersection(zone)
        if s.Area() > 1e6:
            q = it.GetPosition()
            hits.append("%-8s %-18s x %.2f y %.2f" % (label, it.GetNetname().split("/")[-1], q.x / 1e6 - 100, 100 - q.y / 1e6))
    for z in b.Zones():
        if z.IsOnLayer(layer) and not z.GetIsRuleArea() and z.GetNetname().split("/")[-1] != "GND":
            s = P.SHAPE_POLY_SET(z.GetFilledPolysList(layer))
            s.BooleanIntersection(zone)
            for i in range(s.OutlineCount()):
                q = s.Outline(i).BBox().GetCenter()
                hits.append("%-8s %-18s x %.2f y %.2f" % ("area", z.GetNetname().split("/")[-1], q.x / 1e6 - 100, 100 - q.y / 1e6))
    print("%s: %d places with copper that is not ground" % (name, len(hits)))
    for h in sorted(hits):
        print("   " + h)


tub = json.load(open(os.path.join(HERE, "contact.json")))
report("Tub under the board, with %.1f mm margin" % MARGIN, region(tub, MARGIN), P.B_Cu)
# side walls of the cage at its rear end stand on the board; the flat bottom plate is 0.05 mm above it (9.70 - 9.65)
report("Cage, rear ends of the side walls", region([rect(7.6, -6.6, 8.1, -2.7), rect(21.9, -6.6, 22.4, -2.7)]), P.F_Cu)
report("Cage, flat bottom plate", region([rect(7.6, -44.6, 22.4, -19.3)]), P.F_Cu)
