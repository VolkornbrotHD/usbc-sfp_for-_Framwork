"""Drawing of sheet `bringup_main` (MIT). Electrical content: sch/sheets/bringup_main.py."""
from drawings.kit import G, notes

PAPER = "A4"
TITLE = "Bring-up: signal test points"


def draw(pg):
    sigs = [p for p in pg.sheet.parts if p.value != "GND"]
    gnds = [p for p in pg.sheet.parts if p.value == "GND"]
    for i, p in enumerate(sigs):
        x, y = 40.64 + (i // 6) * 66.04, 33.02 + (i % 6) * 7.62
        pg.place_pin(p.ref, "1", (x, y), 90, fields="left")
        pg.wire((x, y), (x + G, y))
        pg.label(p.value, (x + G, y), 0)
    pg.box(15.24, 22.86, 279.4, 76.2, "Signal test points: enables / PG, FPGA UART + config, SFP sideband")
    for i, p in enumerate(gnds):
        x = 25.4 + i * 12.7
        pg.place_pin(p.ref, "1", (x, 91.44), fields="right")
        pg.power("GND", (x, 91.44))
    pg.box(15.24, 78.74, 63.5, 99.06, "Scope GND pads")
    notes(pg, 76.2, 78.74, 120, "Bring-up", pg.sheet.notes, size=1.0)
