"""Drawing of the mainboard sheet `usbc_front` (MIT). Electrical content: sch/sheets/usbc_front.py."""
from drawings.kit import G, hseries, notes, shunt

PAPER = "A3"
TITLE = "Mainboard: USB-C plug and DF40 connector"


def link(pg, J, x, y):
    pg.place(J, x, y, fields="nw")
    for n, net in pg.parts[J].pins.items():
        if net == "NC":
            pg.nc(pg.P(J, n))
        elif n != "MP":
            pg.stub(J, n, 2 * G, end="label")
    if "MP" in pg.parts[J].pins:
        pg.power("GND", pg.stub(J, "MP", G))


def draw(pg):
    J = "J401"
    pg.place(J, 45.72, 116.84, fields="nw")
    P = lambda n: pg.P(J, n)  # noqa: E731
    xs = P("A4")[0]                                   # connector pin column

    # ---- VBUS input: TVS at the connector, 2 A bead, local bulk -----------------------------------
    yb = 27.94
    pg.wire(P("A4"), (xs + G, P("A4")[1]), (xs + G, yb))
    pg.power("VBUS_C", (xs + G, yb))
    pg.wire((xs + G, yb), (116.84, yb))
    pg.flag("VBUS_C", (76.2, yb))
    shunt(pg, "D401", 101.6, yb)
    r = hseries(pg, "FB401", (116.84, yb), "VBUS_C")
    pg.wire(r, (160.02, yb))
    shunt(pg, "C401", 137.16, yb)
    shunt(pg, "C402", 149.86, yb)
    pg.power("VBUS", (160.02, yb))
    pg.box(91.44, 15.24, 170.18, 40.64, "VBUS input")

    # ---- CC: Rd to GND, ESD, 1k into the RP2040 ADC ------------------------------------------------
    for cc, y, jog, rd, esd, rs, tp in (("A5", 53.34, xs + 2 * G, "R401", "D402", "R402", "TP729"),
                                        (None, 69.85, None, "R403", None, "R404", "TP730")):
        if cc:
            pg.wire(P(cc), (jog, P(cc)[1]), (jog, y), (137.16, y))
            shunt(pg, esd, 114.3, y)
        else:                                         # CC2: no contact on a plug, held at 0 V by Rd
            pg.wire((101.6, y), (137.16, y))
            pg.label("USB_CC2", (106.68, y), 0)
        shunt(pg, rd, 101.6, y)
        r = hseries(pg, rs, (137.16, y))
        pg.wire(r, (149.86, y))
        pg.place_pin(tp, "1", (147.32, y), fields="above")
        pg.label(pg.net(rs, "2"), (149.86, y), 0)
    pg.box(91.44, 41.91, 170.18, 82.55, "CC: Rd 5.1k, ESD, ADC sense")

    # ---- USB 2.0: rows joined at the connector, flow-through ESD, 27R ------------------------------
    jx = xs + G
    pg.wire(P("A7"), (jx, P("A7")[1]))
    pg.wire(P("A6"), (jx, P("A6")[1]))
    pg.place_pin("U401", "1", (106.68, P("A6")[1]), fields={"ref": (-15.24, -7.62), "val": (-15.24, -5.72)})
    pg.wire((jx, P("A6")[1]), pg.P("U401", "1"))
    pg.wire((jx, P("A7")[1]), (81.28, P("A7")[1]), (81.28, pg.P("U401", "3")[1]), pg.P("U401", "3"))
    pg.label("USB_C_DM", (jx + 1.27, P("A7")[1]), 0)
    pg.power("VBUS", pg.P("U401", "5"))
    pg.power("GND", pg.P("U401", "2"))
    for n, ref, f in (("6", "R405", "above"), ("4", "R406", "below")):
        q = pg.P("U401", n)
        a = hseries(pg, ref, (129.54, q[1]), fields=f)
        pg.wire(q, pg.P(ref, "1"))
        pg.wire(a, (147.32, a[1]))
        pg.label(pg.net(ref, "2"), (147.32, a[1]), 0)
    pg.box(91.44, 83.82, 170.18, 121.92, "USB 2.0 to the RP2040: ESD + 27R")

    # ---- SuperSpeed pins straight to their lanes --------------------------------------------------
    for n in ("B10", "B11", "A3", "A2"):
        pg.stub(J, n, 2 * G, end="label")
    for n in ("A8", "B8", "B5", "A10", "A11", "B3", "B2"):
        pg.nc(P(n))

    # ---- shield: 1M || 4.7 nF to GND --------------------------------------------------------------
    s1 = P("SH")
    pg.power("GND", P("A1"))
    pg.wire(s1, (s1[0], s1[1] + 7.62))
    pg.wire((s1[0], s1[1] + 5.08), (22.86, s1[1] + 5.08), (22.86, s1[1] + 7.62))
    shunt(pg, "R407", s1[0], s1[1] + 7.62)
    shunt(pg, "C403", 22.86, s1[1] + 7.62)
    pg.label("USB_SHIELD", (24.13, s1[1] + 5.08), 0)
    pg.box(15.24, 76.2, 88.9, 180.34, "USB-C plug")

    # ---- SuperSpeed ESD at the connector (TPD4E05U06, pins straight through) ---------------------
    for u, y0 in (("U402", 39.37),):
        pg.place(u, 229.87, y0, fields="nw")
        for side, pairs in (("L", (("10", "1"), ("9", "2"))), ("R", (("7", "4"), ("6", "5")))):
            for outer, inner in pairs:
                po, pi = pg.P(u, outer), pg.P(u, inner)
                d = -G if side == "L" else G
                x1 = po[0] + d
                pg.wire(po, (x1, po[1]), (x1, pi[1]))
                pg.wire(pi, (x1 + 2 * d, pi[1]))
                pg.label(pg.net(u, inner), (x1 + 2 * d, pi[1]), 180 if side == "L" else 0)
        pg.power("GND", pg.P(u, "3"))
    pg.box(173.99, 15.24, 284.48, 92.71, "SuperSpeed ESD at the connector (TPD4E05U06)")

    # ---- DF40 to the daughterboard ------------------------------------------------------------------
    link(pg, "J402", 340.36, 116.84)
    # ---- notes --------------------------------------------------------------------------------------
    y = notes(pg, 173.99, 95.25, 110.49, "Lane mapping (USB-C plug)", [
        "Laptop TX1 -> plug A2/A3 -> our RX; our TX -> plug B11/B10 -> laptop RX1. Always lane0.",
        "Lane1 is not connected.",
        "TXC = connector side of the 100 nF TX AC caps (sheet fpga_serdes_clk).",
    ], size=1.0)
    notes(pg, 91.44, max(y, 121.92) + 2.54, 193.04, "Design notes", pg.sheet.notes, size=1.0)
