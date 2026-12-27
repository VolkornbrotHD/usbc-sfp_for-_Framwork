"""Sheet `usbc` of the daughterboard: only the DF40 connector to the mainboard (MIT).

USB-C front end and RP2040 are on the mainboard (sheets usbc_front and mgmt) with upstream's reference numbers."""
from board_link import LINK
from common import Builder


def sheet():
    b = Builder("usbc", 400)
    b.note("P401 plugs into J402 on the mainboard, pin n to pin n (sheets/board_link.py).")
    b.note("The USB-C plug and its front end (4xx) and the RP2040 with its parts (6xx) are on the mainboard.")
    b.ic("DF40C-60DP-0.4V", LINK, prefix="P", note="header on the underside")
    return b.sheet
