"""usbc-sfp Framework card with ONE board: enclosure, board and part envelopes.

Changed from ../../framework13/mechanical/build_enclosure.py (two boards), which comes from leia's SFP-Framwork-13 project. 28 December 2026:
one 0.8 mm board at the same height everywhere, so the part outside the laptop is 3.1 mm lower.

Run in FreeCAD 1.1 (Macro > Execute, or freecadcmd build_enclosure.py).
Creates a NEW document Framework_Card_One_Board and writes FCStd, STEP and STL next to this file.
It never touches other open documents. With board_parts.json (from read_board.py) it uses the real board,
without it a provisional outline and the largest parts only.

Card coordinates in mm (same as Rev 12): x 0..30 width, y 0 = laptop side face,
+y towards the USB-C plug, z 0 = underside of a standard Framework card.

In-slot shape (rails, latch pockets, USB-C opening, card lid) follows Framework's
ExpansionCard.scad, (c) 2021 Nirav Patel / Framework Computer, CC BY 4.0, modified.
"""
import json
import math
import os
import FreeCAD as App
import Part
from FreeCAD import Vector as V

try:
    OUT = os.path.dirname(os.path.abspath(__file__))
except NameError:
    OUT = "."

# ---------------------------------------------------------------- parameters
# status: [F] Framework, [K] KiCad footprint, [G] Gowin UG983, [H] HCTL drawings, [R] repo, [?] unverified
W = 30.0                 # [R] maximum width in the slot
FLOOR_BOT, FLOOR = -1.0, 1.0    # 1 mm downward extension (Leia); floor just below the mainboard's parts (up to 1.75 mm high)
FLOOR_OUT = 0.3                 # floor outside the laptop: 1.3 mm thick, 0.55 mm below the cage posts
MAIN_Z, MAIN_T = 3.05, 0.8      # [F] underside of the board, [M] thickness for the Molex 105444 plug
BOARD_TOP = MAIN_Z + MAIN_T
FPGA_H = 1.35                   # [G] MG132 maximum height (1.27 nominal); 0.5 mm Minus Pad Extreme 2 below it
FPGA_PAD = 0.30                 # gap to the heat block at maximum height
FLASH_GAP = 0.3                 # below the RP2040's flash at its maximum height (2.16)
CAGE_L, CAGE_OVER = 48.7, 7.1   # [H] HCTL HC-SFP-01L (C2897292): length, overhang past the board edge
CAGE_W, CAGE_H = 14.6, 9.7      # [H] body; 15.6 x 10.55 over the springs
MOUTH_W, MOUTH_LOW, MOUTH_HIGH = 15.25, 0.4, 10.0   # [H] bezel opening, relative to the board top
CAGE_KEEPOUT = 16.25            # [H] no parts beside the cage within this width
CAGE_REAR = -3.0                # leaves 1.2 mm of board behind the last cage posts
FRONT = CAGE_REAR - CAGE_L
CAGE_POST = 3.0                 # [H] post length from the cage seat, untrimmed
TOP = BOARD_TOP + MOUTH_HIGH     # underside of the outer lid
LID_T = 1.0                     # both lids: 1 mm aluminium sheet, cut and bent (Leia)
BEND_R = 1.0                    # inside bend radius
BEND_K = 0.44                   # neutral line for the flat pattern, ask the sheet metal shop
RELIEF = 0.6                    # width of the bend relief slots
CARD_LID_Z = 6.8 - LID_T        # underside of the card lid
CARD_LID_Y = 0.5                # its front edge
HOLE_D = 3.0                    # drilled cooling holes in the sides
TOOL_R = 1.6                    # inside corner radius of the tub, for a 3 mm end mill
CORNER = 1.5                    # corner chamfer on boards and card lid to clear that radius
DB_FRONT = CAGE_REAR - (CAGE_L - CAGE_OVER)
USB_Z = 3.515                   # [F] USB-C opening centre
PLUG_Y = 28.0                   # [F] plug footprint origin: 2.0 mm behind the board shoulder, which is at 30.0 on Framework's card
PLUG_TIP = PLUG_Y + 11.0        # tip, from Molex's drawing; also Framework's 7 mm past the end of the card
# (x, y, screw) positions
M2 = [(3.4, FRONT + 3.5), (26.6, FRONT + 3.5), (3.3, -2.9), (26.7, -2.9)]
SCREWS_OUT = [(3.6, -42.2), (26.4, -42.2), (3.6, -8.3), (26.4, -8.3)]   # M2x3 pan head, all board screws
SCREWS_SLOT = [(4.1, 14.5), (25.9, 8.5), (25.9, 23.8)]
SCREW_L, TAP_END = 3.0, -0.25    # blind holes, 0.75 mm of floor stays
LED_D = 1.2                     # light holes above the status LEDs
FRONT_LEDGE_X = 13.0            # the ledge under the board's front edge starts here; U102 sits left of it
HEAD_D, HEAD_H = 4.0, 1.6       # M2 pan head, ISO 7045
M16 = [(4.0, 28.4), (26.0, 28.4)]

DOC = "Framework_Card_One_Board"
if DOC in App.listDocuments():
    App.closeDocument(DOC)
doc = App.newDocument(DOC)


# ------------------------------------------------------------------- helpers
def box(name, x0, y0, z0, x1, y1, z1):
    o = doc.addObject("Part::Box", name)
    o.Length, o.Width, o.Height = x1 - x0, y1 - y0, z1 - z0
    o.Placement.Base = V(x0, y0, z0)
    return o


def cyl(name, x, y, z0, z1, d):
    o = doc.addObject("Part::Cylinder", name)
    o.Radius, o.Height = d / 2.0, z1 - z0
    o.Placement.Base = V(x, y, z0)
    return o


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


def fuse(name, objs):
    o = doc.addObject("Part::MultiFuse", name)
    o.Shapes = objs
    return o


def cut(name, a, b):
    o = doc.addObject("Part::Cut", name)
    o.Base, o.Tool = a, b
    return o


def prism(points, y0, y1):
    w = Part.makePolygon([V(x, y0, z) for x, z in points + points[:1]])
    return Part.Face(w).extrude(V(0, y1 - y0, 0))


def csk(name, x, y, z_top, thick, d_head, d_hole):
    """Through hole with a 90 degree countersink, flush at z_top."""
    h = (d_head - d_hole) / 2.0
    s = Part.makeCylinder(d_hole / 2.0, thick + 1, V(x, y, z_top - thick - 0.5))
    s = s.fuse(Part.makeCone(d_hole / 2.0, d_head / 2.0, h, V(x, y, z_top - h)))
    s = s.fuse(Part.makeCylinder(d_head / 2.0, 0.5, V(x, y, z_top)))
    return feat(name, s)


def capsule(y0, y1, w, h, zc):
    r = h / 2.0
    s = Part.makeBox(w - h, y1 - y0, h, V(15 - (w - h) / 2, y0, zc - r))
    for x in (15 - (w - h) / 2, 15 + (w - h) / 2):
        s = s.fuse(Part.makeCylinder(r, y1 - y0, V(x, y0, zc), V(0, 1, 0)))
    return s.removeSplitter()


def rail_tool():
    """Framework side rail and latch pocket, left side."""
    s = prism([(.81, 3.93), (-.566, 2.479), (-2.017, 3.855), (-1.642, 4.25), (.81, 4.25)], 1.5, 32.0)
    s = s.fuse(Part.makeBox(1.9, 4.16, 1.75, V(-.1, 27.94, 2.5)))
    s = s.fuse(Part.makeBox(1.9, 2.67, 2.85, V(-.1, 27.94, 1.4)))

    def sq(h, y):
        c = [(-h, -h), (h, -h), (h, h), (-h, h), (-h, -h)]
        return Part.makePolygon([V(.925 + a, y, 3.375 + b) for a, b in c])
    return s.fuse(Part.makeLoft([sq(.875, 31.0), sq(1.615, 32.0)], True))


# ----------------------------------------------------------------------- tub
JSON = os.path.join(OUT, "board_parts.json")
REAL = os.path.exists(JSON)
y0, ysh = 1.6, PLUG_Y


def chamfer(pts, corners, c):
    """Cut the listed convex corners of an axis-parallel outline."""
    out = []
    for i, p in enumerate(pts):
        if p not in corners:
            out.append(p)
            continue
        for q in (pts[i - 1], pts[(i + 1) % len(pts)]):
            k = c / max(abs(q[0] - p[0]), abs(q[1] - p[1]))
            out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return out


if REAL:
    BOARD = json.load(open(JSON))
else:
    def dummy(ref, value, x, y, wx, wy, h, bottom):
        return {"ref": ref, "value": value, "x": x, "y": y, "rot": 0, "bottom": bottom, "rect": [x - wx / 2, y - wy / 2, x + wx / 2, y + wy / 2],
                "height": h, "model": None, "dnp": False}
    corners = [(1.3, DB_FRONT), (28.7, DB_FRONT), (28.7, -5.9), (1.3, -5.9), (2, y0), (28, y0), (28, 26.9), (2, 26.9), (23.9, 30.4), (6.1, 30.4)]
    BOARD = {"thickness": MAIN_T, "outline": chamfer([
        (1.3, DB_FRONT), (28.7, DB_FRONT), (28.7, -5.9), (23.7, -5.9), (23.7, y0), (28, y0), (28, 26.9), (23.9, 26.9), (23.9, 30.4), (20, 30.4), (20, ysh),
        (18.05, ysh), (18.05, ysh + .96), (11.95, ysh + .96), (11.95, ysh), (10, ysh), (10, 30.4), (6.1, 30.4), (6.1, 26.9), (2, 26.9), (2, y0),
        (6.3, y0), (6.3, -5.9), (1.3, -5.9)], corners, CORNER),
        "parts": [dummy("U1", "GW5AT-15 (position provisional)", 15, 14.5, 8, 8, FPGA_H, True)]}
PARTS = [p for p in BOARD["parts"] if not p["dnp"]]
LEDS = [(p["x"], p["y"]) for p in PARTS if p["ref"].startswith("D7") and not p["bottom"]]     # status LEDs, light holes in the outer lid
FPGA = next(p for p in PARTS if p["ref"] == "U1")
FX, FY = [(FPGA["rect"][i] + FPGA["rect"][i + 2]) / 2 for i in (0, 1)]
assert FPGA["bottom"], "the heat block expects the FPGA on the underside"
FLOOR_FPGA = FLOOR if FY > 1.5 else FLOOR_OUT
# parts on the underside in the slot that are too high for the floor get a pocket
POCKETS = []
for p in PARTS:
    a, b, c, d = p["rect"]
    if p["bottom"] and d > 1.5 and p["height"] > MAIN_Z - FLOOR - FLASH_GAP + 1e-6 and p["ref"] != "J401":
        m = 1.6 if p["footprint"].startswith("SOIC") else .6       # SOIC: the legs stand outside the body outline
        POCKETS.append(("Pocket_" + p["ref"], a - m, b - m, MAIN_Z - p["height"] - FLASH_GAP, c + m, d + m, FLOOR + .01))
solid = fuse("Tub_outside", [
    box("Slot_body", 0, 0, 0, W, 32, 6.8),
    box("Bottom_extension", 0, 0, FLOOR_BOT, W, 28, 0.01),
    box("Outer_body", 0, FRONT, FLOOR_BOT, W, 0.01, TOP)])

rail = rail_tool()
slots = Part.makeCompound([Part.makeCylinder(HOLE_D / 2, 32, V(-1, -40.5 + i * 5, BOARD_TOP + z), V(1, 0, 0)) for i in range(7) for z in (3, 7)])
usb = capsule(29.6, 33, 8.49, 2.63, USB_Z).fuse(Part.makeBox(8.49, 3.4, 5, V(10.755, 29.6, USB_Z)))
hollow = fuse("Tub_cavity", [
    box("Slot_cavity_top", 1.5, 1.5, 1.5, 28.5, 30.5, 7),
    box("Slot_cavity_low", 1.5, 1.5, FLOOR, 28.5, 27.0, 1.6),
    box("Outer_cavity", 1.2, FRONT + 5, FLOOR_OUT, 28.8, -1.2, TOP + 1),
    box("Board_passage", 5.75, -1.3, FLOOR, 24.25, 1.6, TOP + 1),
    box("Cage_mouth", 15 - MOUTH_W / 2, FRONT - 1, BOARD_TOP - MOUTH_LOW, 15 + MOUTH_W / 2, FRONT + 5.1, TOP + 1),
    box("Slot_end_step", -1, 28.8, -.01, 31, 33, 0.6),
    feat("USB_C_opening", usb),
    feat("Cooling_holes", slots)] + [box(*p) for p in POCKETS])

# Bare metal under the board: every support stays at least 0.2 mm away from copper that is not ground (check_contact.py)
inside = fuse("Tub_supports", [
    box("Main_rail_L", 1.4, 8, FLOOR - .01, 3.15, 22, MAIN_Z),
    box("Main_rail_R", 27.3, 6.9, FLOOR - .01, 28.6, 27.1, MAIN_Z),
    box("Main_screw_block_L", 1.4, 12.6, FLOOR - .01, 5.9, 17.0, MAIN_Z),
    box("Main_screw_block_R1", 24.3, 6.9, FLOOR - .01, 28.6, 10.2, MAIN_Z),
    box("Main_screw_block_R2", 24.1, 21.4, FLOOR - .01, 28.6, 27.1, MAIN_Z),
    box("Outer_screw_block_FL", 1.1, DB_FRONT - .3, FLOOR_OUT - .01, 6.1, -40.7, MAIN_Z),
    box("Outer_screw_block_FR", 23.9, DB_FRONT - .3, FLOOR_OUT - .01, 28.9, -40.7, MAIN_Z),
    box("Outer_screw_block_RL", 1.1, -10.3, FLOOR_OUT - .01, 5.75, -5.6, MAIN_Z),
    box("Outer_screw_block_RR", 24.25, -10.3, FLOOR_OUT - .01, 28.9, -5.6, MAIN_Z),
    box("Outer_ledge_L", 1.1, DB_FRONT - .3, FLOOR_OUT - .01, 2.1, -5.6, MAIN_Z),
    box("Outer_ledge_R", 27.9, DB_FRONT - .3, FLOOR_OUT - .01, 28.9, -5.6, MAIN_Z),
    box("Front_ledge", FRONT_LEDGE_X, FRONT + 4.9, FLOOR_OUT - .01, 24, DB_FRONT + 1.2, MAIN_Z),
    box("FPGA_heat_block", FX - 4, FY - 4, FLOOR_FPGA - .01, FX + 4, FY + 4, MAIN_Z - FPGA_H - FPGA_PAD),
    box("Card_lid_post_L", 1.4, 27.0, 0.61, 5.9, 30.6, CARD_LID_Z),
    box("Card_lid_post_R", 24.1, 27.0, 0.61, 28.6, 30.6, CARD_LID_Z),
    box("Boss_front_L", 1.1, FRONT + 1.1, FLOOR_OUT - .01, 6.1, DB_FRONT - .2, TOP),
    box("Boss_front_R", 23.9, FRONT + 1.1, FLOOR_OUT - .01, 28.9, DB_FRONT - .2, TOP),
    box("Boss_rear_L", 1.1, -5.7, FLOOR_OUT - .01, 5.75, -1.1, TOP),
    box("Boss_rear_R", 24.25, -5.7, FLOOR_OUT - .01, 28.9, -1.1, TOP)])

ledge = Part.makeBox(27, 5, 2, V(1.5, 0.25, CARD_LID_Z))     # the card lid's front edge rests on this step
ledge = ledge.makeFillet(TOOL_R, [e for e in ledge.Edges if abs(e.Length - 2) < 1e-6 and e.CenterOfMass.y < 1])
# room for the plug's rear body, 3.84 mm high up to y 31.3 [F]; cut from above, corners for a 3 mm end mill
pocket = Part.makeBox(13, 3.4, 7, V(8.5, 28.0, USB_Z - 2.2))
pocket = pocket.makeFillet(TOOL_R, [e for e in pocket.Edges if abs(e.Length - 7) < 1e-6 and e.CenterOfMass.y > 31])
tools = fuse("Tub_finish_cuts", [
    feat("Plug_body_pocket", pocket),
    feat("Card_lid_ledge", ledge),
    feat("Framework_rail_L", rail),
    feat("Framework_rail_R", rail.mirror(V(15, 0, 0), V(1, 0, 0)))]
    + [cyl("Tap_M2_%d" % i, x, y, TOP - 7, TOP + 1, 1.6) for i, (x, y) in enumerate(M2)]
    + [cyl("Tap_M16_%d" % i, x, y, 1.6, 6, 1.25) for i, (x, y) in enumerate(M16)]
    + [cyl("Tap_board_%d" % i, x, y, TAP_END, MAIN_Z + .5, 1.6) for i, (x, y) in enumerate(SCREWS_OUT + SCREWS_SLOT)])
tub_body = fuse("Tub_body", [cut("Tub_hollowed", solid, hollow), inside])
tub_body.Refine = True
doc.recompute()


def concave_vertical(shape):
    """Edges parallel to z between two flat walls that meet in an inside corner."""
    out = []
    for i, e in enumerate(shape.Edges, 1):
        if len(e.Vertexes) != 2 or e.Curve.TypeId != "Part::GeomLine" or e.Length < .3:
            continue
        d = e.Vertexes[1].Point - e.Vertexes[0].Point
        if abs(d.x) + abs(d.y) > 1e-6:
            continue
        f = [a for a in shape.Faces if any(e.isSame(b) for b in a.Edges)]
        if len(f) != 2 or any(a.Surface.TypeId != "Part::GeomPlane" for a in f):
            continue
        m, n = e.CenterOfMass, f[0].normalAt(0, 0) + f[1].normalAt(0, 0)
        if n.Length > .1 and not shape.isInside(m + n * .05, 1e-6, False) and shape.isInside(m + (f[0].normalAt(0, 0) - f[1].normalAt(0, 0)) * .05, 1e-6, False):
            out.append(i)
    return out


rounded = doc.addObject("Part::Fillet", "Tub_tool_radii")
rounded.Base = tub_body
rounded.Edges = [(i, TOOL_R, TOOL_R) for i in concave_vertical(tub_body.Shape)]
tub = cut("Tub", rounded, tools)

# ---------------------------------------------------------------------- lids
# Sheet metal, LID_T thick. The card lid is flat; its tab towards the laptop side is trapped under the outer lid's flap.
corner_cuts = feat("Card_lid_corner_cuts", Part.makeCompound([
    Part.Face(Part.makePolygon([V(x, y, 3), V(x + sx * CORNER, y, 3), V(x, y + sy * CORNER, 3), V(x, y, 3)])).extrude(V(0, 0, 5))
    for x, sx in ((1.75, 1), (28.25, -1)) for y, sy in ((CARD_LID_Y, 1), (30.25, -1))]))
card_body = fuse("Card_lid_body", [
    box("Card_lid_plate", 1.75, CARD_LID_Y, CARD_LID_Z, 28.25, 30.25, 6.8),
    box("Card_lid_front_tab", 6.4, -0.8, CARD_LID_Z, 23.6, 1.8, 6.8),
    box("Card_lid_usb_tab", 11.005, 30.2, CARD_LID_Z, 18.995, 32, 6.8)])
card_body.Refine = True
card_lid = cut("Card_lid", card_body, fuse("Card_lid_cuts", [corner_cuts]
               + [csk("Csk_M16_%d" % i, x, y, 6.8, LID_T, 3.2, 1.8) for i, (x, y) in enumerate(M16)]))

FLAP = (6.4, 23.6, 6.85)         # x from, x to, lower edge
bend_o = BEND_R + LID_T
bend = Part.makeCylinder(bend_o, FLAP[1] - FLAP[0], V(FLAP[0], -bend_o, TOP + LID_T - bend_o), V(1, 0, 0))
bend = bend.cut(Part.makeCylinder(BEND_R, 40, V(0, -bend_o, TOP + LID_T - bend_o), V(1, 0, 0)))
bend = bend.common(Part.makeBox(40, bend_o, bend_o, V(0, -bend_o, TOP + LID_T - bend_o)))
top_body = fuse("Outer_lid_body", [
    box("Outer_lid_plate", 0, FRONT, TOP, W, -bend_o, TOP + LID_T),
    box("Outer_lid_ear_L", 0, -bend_o - .5, TOP, FLAP[0] - RELIEF, 0, TOP + LID_T),
    box("Outer_lid_ear_R", FLAP[1] + RELIEF, -bend_o - .5, TOP, W, 0, TOP + LID_T),
    feat("Outer_lid_bend", bend),
    box("Outer_lid_flap", FLAP[0], -LID_T, FLAP[2], FLAP[1], 0, TOP + LID_T - bend_o)])
top_body.Refine = True
top_lid = cut("Outer_lid", top_body, fuse("Outer_lid_cuts", [
    csk("Csk_M2_%d" % i, x, y, TOP + LID_T, LID_T, 4.0, 2.2) for i, (x, y) in enumerate(M2)]
    + [cyl("LED_hole_%d" % i, x, y, TOP - 1, TOP + 3, LED_D) for i, (x, y) in enumerate(LEDS)]
    + [box("Bend_relief_%d" % i, x, -bend_o - .5, TOP - 1, x + RELIEF, 1, TOP + 3) for i, x in enumerate((FLAP[0] - RELIEF, FLAP[1]))]))

# -------------------------------------------------------------------- boards
def plate(pts, z, t):
    return Part.Face(Part.makePolygon([V(a, b, z) for a, b in pts + pts[:1]])).extrude(V(0, 0, t))


# cage post positions in the KiCad SFP footprint: (distance from rear, offset, drill)
PINS = [(-37.1, -7.125), (-37.1, 1.45), (-32.1, 7.125), (-27.1, -7.125), (-22.1, 7.125), (-17.1, -7.125),
        (-17.1, -1.45), (-17.1, 3.95), (-14.3, -7.125), (-14.3, 7.125), (-12.1, 7.125), (-9.6, -7.125),
        (-9.6, 7.125), (-7.1, -7.125), (-4.6, -7.125), (-4.6, 7.125), (-2.1, 7.125), (0, -4.8), (0, 0), (0, 4.8)]
PINXY = [(15 + o, CAGE_REAR + d) for d, o in PINS]      # seen from above, mouth towards -y
posts = Part.makeCompound([Part.makeCylinder(.45, CAGE_POST, V(x, y, BOARD_TOP - CAGE_POST)) for x, y in PINXY])
holes = Part.makeCompound([Part.makeCylinder(.525, MAIN_T + 1, V(x, y, MAIN_Z - .5)) for x, y in PINXY]
                          + [Part.makeCylinder(.775, MAIN_T + 1, V(15 + o, CAGE_REAR - 6.2, MAIN_Z - .5)) for o in (-4.8, 4.8)])



def screw_holes(pos, z):
    return Part.makeCompound([Part.makeCylinder(1.1, 4, V(x, y, z - .5)) for x, y in pos])


def m2_screws(name, pos, z_top, length):
    return feat(name, Part.makeCompound([Part.makeCylinder(.79, length, V(x, y, z_top - length)).fuse(
        Part.makeCylinder(HEAD_D / 2, HEAD_H, V(x, y, z_top))) for x, y in pos]))


board = feat("PCB", plate([tuple(p) for p in BOARD["outline"]], MAIN_Z, MAIN_T).cut(holes).cut(screw_holes(SCREWS_OUT + SCREWS_SLOT, MAIN_Z)))

# ----------------------------------------------- parts from the KiCad boards
# KiCad's own 3D models where they exist, plain blocks otherwise.
OWN = {"J401", "J501", "J502", "J601", "J602"}   # modelled by hand below; J601, J602: bare pads
parts, epart, models = {}, {}, {}
for p in PARTS:
    if p["ref"] in OWN:
        continue
    name = "P_" + p["ref"]
    if p["model"]:
        if p["model"] not in models:
            m = Part.Shape()
            m.read(p["model"])
            models[p["model"]] = m
        pl = App.Placement(V(p["x"], p["y"], MAIN_Z if p["bottom"] else BOARD_TOP), App.Rotation(V(0, 0, 1), p["rot"]))
        if p["bottom"]:
            pl = pl.multiply(App.Placement(V(), App.Rotation(V(0, 1, 0), 180).multiply(App.Rotation(V(0, 0, 1), 180))))
        o = feat(name, models[p["model"]])
        o.Placement = pl
    else:
        a, b, c, d = p["rect"]
        o = box(name, a, b, MAIN_Z - p["height"] if p["bottom"] else BOARD_TOP, c, d, MAIN_Z if p["bottom"] else BOARD_TOP + p["height"])
    o.Label = "%s %s" % (p["ref"], p["value"])
    parts[name] = o
    epart[name] = p

sfp = Part.makeBox(11, 7.9, 5.33, V(9.5, CAGE_REAR - 6.2 - 3.8, BOARD_TOP)).cut(Part.makeBox(9.4, 6.5, 1.1, V(10.3, CAGE_REAR - 10.1, BOARD_TOP + 2.75)))
for o in (-4.8, 4.8):
    sfp = sfp.fuse(Part.makeCylinder(.7, .95, V(15 + o, CAGE_REAR - 6.2, BOARD_TOP - .9)))
parts["SFP_connector"] = feat("SFP_connector", sfp)     # [H] HC-SFP-20P drawing
cb = Part.makeBox(CAGE_W, CAGE_L, CAGE_H, V(15 - CAGE_W / 2, CAGE_REAR - CAGE_L, BOARD_TOP))
cb = cb.cut(Part.makeBox(14.0, 38.5, 8.95, V(15 - 7.0, FRONT - .1, BOARD_TOP + .5)))
cb = cb.cut(Part.makeBox(14.0, CAGE_REAR - .3 - (FRONT + 38.4), 9.45, V(8, FRONT + 38.4, BOARD_TOP)))   # room for the connector
parts["Screws_board_M2x3"] = m2_screws("Screws_board_M2x3", SCREWS_OUT + SCREWS_SLOT, BOARD_TOP, SCREW_L)
parts["SFP_cage"] = feat("SFP_cage", cb)
parts["SFP_cage_posts"] = feat("SFP_cage_posts", posts)
parts["J401_USB_C_plug"] = feat("J401_USB_C_plug", capsule(ysh + .96, PLUG_TIP, 8.25, 2.4, MAIN_Z + MAIN_T / 2).fuse(
    capsule(PLUG_TIP - 10, PLUG_TIP - 7.7, 9.7, 3.84, MAIN_Z + MAIN_T / 2)))   # [F] thicker rear body, size from Framework's cut-out
parts["Pad_FPGA"] = box("Pad_FPGA", FX - 4, FY - 4, MAIN_Z - FPGA_H - FPGA_PAD, FX + 4, FY + 4, MAIN_Z - FPGA_H)
parts["Pad_cage_top"] = box("Pad_cage_top", 9, -49.5, BOARD_TOP + CAGE_H, 21, -8, TOP)
doc.recompute()

# -------------------------------------------------------------------- groups
g = doc.addObject("App::DocumentObjectGroup", "Enclosure")
g.Group = [tub, card_lid, top_lid]
g = doc.addObject("App::DocumentObjectGroup", "Electronics_reference")
g.Group = [board] + [o for n, o in parts.items() if n not in epart]
q = doc.addObject("App::DocumentObjectGroup", "Parts_on_board")
q.Group = [parts[n] for n in epart]
FINAL = [tub, card_lid, top_lid, board] + list(parts.values())
PART_COLOR = {"C": (.76, .62, .45), "R": (.2, .2, .22), "L": (.45, .45, .48), "F": (.45, .45, .48), "Y": (.8, .78, .7), "J": (.9, .88, .8)}
if App.GuiUp:
    import FreeCADGui as Gui
    for o in doc.Objects:
        if hasattr(o, "Shape") and not o.isDerivedFrom("App::DocumentObjectGroup"):
            o.ViewObject.Visibility = o in FINAL
    for o, c, t in ((tub, (.72, .74, .77), 0), (card_lid, (.35, .37, .42), 60), (top_lid, (.35, .37, .42), 60),
                    (board, (.05, .45, .2), 0)):
        o.ViewObject.ShapeColor = c
        o.ViewObject.Transparency = t
    for n, o in parts.items():
        o.ViewObject.ShapeColor = (.95, .55, .7) if n.startswith("Pad") else (.8, .8, .82) if n.startswith(("SFP", "J401")) else PART_COLOR.get(n[2], (.15, .15, .17)) if n in epart else (.15, .15, .17)
    Gui.getDocument(DOC).activeView().viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")

# -------------------------------------------------------------------- checks
import itertools
log = []
for o in (tub, card_lid, top_lid):
    s = o.Shape
    log.append("%-10s valid=%s solids=%d volume=%.0f mm3 (%.1f g aluminium)" % (o.Name, s.isValid(), len(s.Solids), s.Volume, s.Volume * 2.7e-3))


def touching(a, b, m=0):
    return a.XMin < b.XMax - m and b.XMin < a.XMax - m and a.YMin < b.YMax - m and b.YMin < a.YMax - m and a.ZMin < b.ZMax - m and b.ZMin < a.ZMax - m


def overlap(a, sa, b, sb):
    v = sa.common(sb)
    if v.Volume > 1e-3:
        q = v.BoundBox
        log.append("OVERLAP %s / %s: %.3f mm3, %.2f x %.2f x %.2f mm at x %.1f y %.1f z %.2f" % (
            a, b, v.Volume, q.XLength, q.YLength, q.ZLength, q.Center.x, q.Center.y, q.Center.z))
        return True


SH = [(o.Name, o.Shape, o.Shape.BoundBox) for o in FINAL if o.Name not in epart]
for (a, sa, ba), (b, sb, bb_) in itertools.combinations(SH, 2):
    if touching(ba, bb_, 1e-4):
        overlap(a, sa, b, sb)


def sweep(shapes, fixed, dz):
    """Worst overlap while the shapes come down dz mm from above. A plain box is tested as one tall column."""
    hit = 0
    for s in shapes:
        q = s.BoundBox
        if abs(q.XLength * q.YLength * q.ZLength - s.Volume) < 1e-6:
            steps = [Part.makeBox(q.XLength, q.YLength, q.ZLength + dz, V(q.XMin, q.YMin, q.ZMin))]
        else:
            steps = [s.translated(V(0, 0, i / 4.0)) for i in range(0, int(dz * 4) + 1)]
        for m in steps:
            hit = max([hit] + [m.common(f).Volume for f in fixed if touching(m.BoundBox, f.BoundBox, 1e-4)])
    return hit


# parts in the sweeps are their bounding boxes, at the larger of the 3D model's height and the placement table's height
def envelope(n):
    q, p = parts[n].Shape.BoundBox, epart[n]
    z0, z1 = q.ZMin, q.ZMax
    if n != "P_U1":
        if p["bottom"]:
            z0 = min(z0, MAIN_Z - p["height"])
        else:
            z1 = max(z1, BOARD_TOP + p["height"])
    return Part.makeBox(q.XLength, q.YLength, z1 - z0, V(q.XMin, q.YMin, z0))


ENV = {n: envelope(n) for n in epart}
rest = [(o.Name, o.Shape) for o in FINAL if o.Name not in epart]
for n, e in ENV.items():
    for m, t in rest + [(k, v) for k, v in ENV.items() if k > n]:
        if m == "PCB" or not touching(e.BoundBox, t.BoundBox, 1e-3):
            continue
        v = e.common(t)
        # the detailed 3D models are only compared where their boxes touch
        if v.Volume > 1e-3 and not overlap(n, parts[n].Shape, m, parts[m].Shape if m in epart else t):
            log.append("ENVELOPE %s / %s: %.2f mm in height" % (n, m, v.BoundBox.ZLength))
M = [board.Shape] + list(ENV.values()) + [parts[n].Shape for n in ("SFP_cage", "SFP_cage_posts", "SFP_connector", "J401_USB_C_plug", "Screws_board_M2x3")]
if REAL:
    log.append("board thickness in KiCad %.2f mm" % BOARD["thickness"])
    for x, y in SCREWS_OUT + SCREWS_SLOT:
        d = min([math.dist((x, y), h[1:3]) for h in BOARD["holes"]] or [99])
        if d > .02:
            log.append("NO HOLE in KiCad within 0.02 mm of the screw at %.2f, %.2f (nearest %.2f mm)" % (x, y, d))
else:
    log.append("PROVISIONAL: no KiCad board read, outline and FPGA position are guesses, other parts are missing")
log.append("lower the complete board into the tub, worst overlap %.4f mm3" % sweep(M, [tub.Shape], 16))
log.append("lower card lid, worst overlap %.4f mm3" % sweep([card_lid.Shape], [tub.Shape] + M, 8))
log.append("lower outer lid, worst overlap %.4f mm3" % sweep([top_lid.Shape], [tub.Shape, card_lid.Shape] + M, 8))


def gap(a, b):
    return a.Shape.distToShape(b.Shape)[0]


for a, b in ((board, tub), (parts["SFP_cage"], tub), (parts["SFP_cage"], top_lid), (parts["SFP_cage_posts"], tub), (parts["P_U1"], tub),
             (parts["J401_USB_C_plug"], tub), (parts["J401_USB_C_plug"], card_lid), (card_lid, tub), (top_lid, card_lid),
             (board, card_lid), (board, top_lid), (parts["Screws_board_M2x3"], card_lid), (parts["Screws_board_M2x3"], parts["SFP_cage"])):
    log.append("gap %-18s %-10s %.2f mm" % (a.Name, b.Name, gap(a, b)))
near = []
for n, e in ENV.items():
    for m, t in rest:
        if m.startswith("Pad") or m == "PCB":
            continue
        q = e.BoundBox
        q.enlarge(.5)
        if touching(q, t.BoundBox):
            near.append((e.distToShape(t)[0], n, m))
for g_, n, m in sorted(near):
    if g_ < .3:
        log.append("CLOSE %-8s %-20s %.2f mm" % (n, m, g_))
if len(LEDS) > 1:
    log.append("light holes: smallest strip of metal between two of them %.2f mm" % (min(math.dist(a, b) for a, b in itertools.combinations(LEDS, 2)) - LED_D))
vx = [v.Point for v in tub.Shape.Vertexes]      # the bounding box of the lofts is a little too large
log.append("board %.2f to %.2f, cage posts end at %.2f, floor below them %.2f, screw tips %.2f, tub bottom %.2f" % (MAIN_Z, BOARD_TOP, BOARD_TOP - CAGE_POST, FLOOR_OUT, BOARD_TOP - SCREW_L, FLOOR_BOT))
log.append("tub %.1f x %.1f mm, total height with lid %.2f mm, slot part %.1f mm wide" % (max(v.x for v in vx) - min(v.x for v in vx), max(v.y for v in vx) - min(v.y for v in vx), TOP + LID_T - FLOOR_BOT, W))
print("\n".join(log))
with open(os.path.join(OUT, "fit_check.txt"), "w") as f:
    f.write("\n".join(log) + "\n")

# ------------------------------------------------------------------- exports
# where the tub touches the underside of the board, as triangles, for check_contact.py
flat = lambda s: [f for f in s.Faces if f.Surface.TypeId == "Part::GeomPlane" and abs(f.BoundBox.ZMin - MAIN_Z) < 1e-4 and abs(f.BoundBox.ZMax - MAIN_Z) < 1e-4]
tri = []
for a in flat(tub.Shape):
    for b in flat(board.Shape):
        q = a.common(b)
        if q.Area > 1e-4:
            v, t = q.tessellate(.01)
            tri += [[[round(v[i].x, 4), round(v[i].y, 4)] for i in k] for k in t]
json.dump(tri, open(os.path.join(OUT, "contact.json"), "w"))
doc.saveAs(os.path.join(OUT, "Framework_Card_One_Board.FCStd"))
for o in (tub, card_lid, top_lid):
    Part.export([o], os.path.join(OUT, o.Name + ".step"))
    o.Shape.exportStl(os.path.join(OUT, o.Name + ".stl"), 0.02)


def dxf(name, outline, holes, bends=()):
    """Flat pattern: outline and holes on layer CUT, bend lines on layer BEND. mm, seen from outside."""
    e = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        e += ["0", "LINE", "8", "CUT", "10", "%.4f" % a[0], "20", "%.4f" % a[1], "11", "%.4f" % b[0], "21", "%.4f" % b[1]]
    for x, y, d in holes:
        e += ["0", "CIRCLE", "8", "CUT", "10", "%.4f" % x, "20", "%.4f" % y, "40", "%.4f" % (d / 2)]
    for a, b in bends:
        e += ["0", "LINE", "8", "BEND", "10", "%.4f" % a[0], "20", "%.4f" % a[1], "11", "%.4f" % b[0], "21", "%.4f" % b[1]]
    with open(os.path.join(OUT, name), "w") as f:
        f.write("\n".join(["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"] + e + ["0", "ENDSEC", "0", "EOF"]) + "\n")


c = CORNER
dxf("Card_lid_flat.dxf",
    [(1.75 + c, CARD_LID_Y), (6.4, CARD_LID_Y), (6.4, -.8), (23.6, -.8), (23.6, CARD_LID_Y), (28.25 - c, CARD_LID_Y), (28.25, CARD_LID_Y + c), (28.25, 30.25 - c),
     (28.25 - c, 30.25), (18.995, 30.25), (18.995, 32), (11.005, 32), (11.005, 30.25), (1.75 + c, 30.25), (1.75, 30.25 - c), (1.75, CARD_LID_Y + c)],
    [(x, y, 1.8) for x, y in M16])
arc = math.pi / 2 * (BEND_R + BEND_K * LID_T)
flat_end = -bend_o + arc + (TOP + LID_T - bend_o - FLAP[2])
yr = -bend_o - .5
dxf("Outer_lid_flat.dxf",
    [(0, FRONT), (W, FRONT), (W, 0), (FLAP[1] + RELIEF, 0), (FLAP[1] + RELIEF, yr), (FLAP[1], yr), (FLAP[1], flat_end), (FLAP[0], flat_end),
     (FLAP[0], yr), (FLAP[0] - RELIEF, yr), (FLAP[0] - RELIEF, 0), (0, 0)],
    [(x, y, 2.2) for x, y in M2] + [(x, y, LED_D) for x, y in LEDS], [((FLAP[0], -bend_o + arc / 2), (FLAP[1], -bend_o + arc / 2))])
# the small resistors, capacitors, coils and diodes stay out of the STEP file, it would be 14 MB with them
Part.export([o for o in FINAL if o.Name not in epart or epart[o.Name]["ref"].rstrip("0123456789") not in ("R", "C", "L", "FB", "D")],
            os.path.join(OUT, "Framework_Card_One_Board_Assembly.step"))
