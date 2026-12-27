"""Drawing of the daughterboard sheet `usbc` (MIT). Electrical content: sch/sheets/usbc.py."""
from drawings.kit import notes
from drawings.usbc_front import link

PAPER = "A4"
TITLE = "Connector to the USB-C mainboard"


def draw(pg):
    link(pg, "P401", 88.9, 96.52)
    notes(pg, 180.34, 27.94, 96.52, "Notes", pg.sheet.notes, size=1.0)
