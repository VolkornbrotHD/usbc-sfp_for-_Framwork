"""Copied from leia's SFP-Framwork-13 project (mechanical/read_boards.py), board paths changed.

Read both placed KiCad boards and write board_parts.json for build_enclosure.py.

Run with KiCad's Python after any change to the boards:  /usr/bin/python3 read_boards.py
Coordinates are the card coordinates (KiCad X = 100 + x, Y = 100 - y).
"""
import json
import os
import sys
import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "layout"))
from board_tools import HEIGHT      # typical part heights used for the placement

MODELS = "/usr/share/kicad/3dmodels"
out = {}
for key, path in (("MB", "mainboard/mainboard.kicad_pcb"), ("DB", "daughterboard.kicad_pcb")):
    b = P.LoadBoard(os.path.join(ROOT, path))
    parts, holes = [], []
    for f in b.GetFootprints():
        ref, name = f.GetReference(), f.GetFPIDAsString().split(":")[-1]
        pos = f.GetPosition()
        for p in f.Pads():
            if p.GetDrillSize().x and ref.startswith(("H", "J")):
                holes.append([ref, p.GetPosition().x / 1e6 - 100, 100 - p.GetPosition().y / 1e6, p.GetDrillSize().x / 1e6])
        if name.startswith("TestPoint") or ref.startswith("H"):
            continue
        g = [s for s in f.GraphicalItems() if s.GetLayer() in (P.F_Fab, P.B_Fab) and s.GetClass() == "PCB_SHAPE"]
        bb = [(s.GetBoundingBox(), s.GetWidth() / 2) for s in g]
        if not bb:                  # no body outline in the footprint: use its pads
            bb = [(p.GetBoundingBox(), 0) for p in f.Pads()]
            print('no body outline, pads used:', ref, name)
        rect = [min(q.GetLeft() + w for q, w in bb) / 1e6 - 100, 100 - max(q.GetBottom() - w for q, w in bb) / 1e6,
                max(q.GetRight() - w for q, w in bb) / 1e6 - 100, 100 - min(q.GetTop() + w for q, w in bb) / 1e6]
        model = None
        for m in f.Models():
            q = MODELS + "/" + m.m_Filename.split("}/")[-1]
            if os.path.exists(q):
                model = q
                assert all(abs(getattr(v, a)) < 1e-9 for v in (m.m_Offset, m.m_Rotation) for a in "xyz")
        parts.append({"ref": ref, "value": f.GetValue(), "footprint": name, "x": pos.x / 1e6 - 100, "y": 100 - pos.y / 1e6,
                      "rot": f.GetOrientationDegrees(), "bottom": f.IsFlipped(), "rect": [round(v, 3) for v in rect],
                      "height": next(v for k, v in HEIGHT.items() if k in f.GetFPIDAsString()), "model": model, "dnp": f.IsDNP()})
    poly = P.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(poly, True)
    o = poly.Outline(0)
    out[key] = {"thickness": b.GetDesignSettings().GetBoardThickness() / 1e6, "holes": holes,
                "outline": [[o.CPoint(i).x / 1e6 - 100, 100 - o.CPoint(i).y / 1e6] for i in range(o.PointCount())],
                "parts": sorted(parts, key=lambda p: p["ref"])}
    print(key, len(parts), "parts,", sum(p["model"] is None for p in parts), "without a 3D model:",
          " ".join(p["ref"] for p in parts if p["model"] is None), "| not fitted:", " ".join(p["ref"] for p in parts if p["dnp"]))
json.dump(out, open(os.path.join(HERE, "board_parts.json"), "w"), indent=0)
