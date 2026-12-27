"""Root sheets of the two boards: one box per sub-sheet with a short description (MIT)."""
from canvas import Page
from netlist_model import Sheet

PAPER = "A4"

# sheet name -> (x, y, w, h) in mm, on the 50 mil grid
BOXES = {
    "power":           (25.4, 33.02, 236.22, 30.48),
    "usbc":            (25.4, 81.28, 66.04, 30.48),
    "fpga_serdes_clk": (110.49, 81.28, 66.04, 30.48),
    "sfp":             (195.58, 81.28, 66.04, 30.48),
    "fpga_core":       (110.49, 129.54, 66.04, 30.48),
    "bringup":         (195.58, 129.54, 66.04, 30.48),
    "usbc_front":      (25.4, 33.02, 101.6, 45.72),
    "mgmt":            (152.4, 33.02, 101.6, 45.72),
    "bringup_main":    (25.4, 96.52, 101.6, 30.48),
}

BLURB = {
    "power": ["VBUS -> TPS22918 inrush limiter -> 3 x TLV62569 bucks (3V3, 1V8, 0V9_CORE)",
              "LDOs: 1V8_SDS (TPS7A20), 0V9_AQ / 0V9_TQ / 1V2 (TLV758P); XC6206 always-on 3V3_AON",
              "0R isolation link on every rail; ferrite-isolated FPGA analog rails; BGA decoupling",
              "PWR_EN_AUX / PWR_EN_CORE from the RP2040 (mainboard), wired-AND PWR_PG back (sequence C3)"],
    "usbc": ["DF40 connector to the mainboard", "(USB-C plug and RP2040 are there)"],
    "fpga_serdes_clk": ["GW5AT-15 SerDes quad 0", "lane0 = USB SS, lane2 = SFP+", "lane3 = loopback pads",
                        "REFCLK0 125 MHz (USB + SFP+)", "CLK_FABRIC 25 MHz"],
    "sfp": ["SFP+ host (SFF-8431 rev 4.1)", "HCTL HC-SFP-20P + HC-SFP-01L cage", "VccT/VccR switch + Fig 56 filters",
            "sideband pull-ups, RS0/RS1 1k"],
    "fpga_core": ["MSPI config flash (shared), straps", "JTAG, bank-1 IO, MIPI (unused)"],
    "bringup": ["Test points on every rail (both", "sides of each 0R link);", "LEDs, M2 mounting holes"],
    "bringup_main": ["Signal test points"],
    "usbc_front": ["USB-C plug (Molex 105444), lane0 only", "Rd 5.1k + CC sense, VBUS TVS + 2 A bead",
                   "USB 2.0 ESD + 27R, SS ESD", "DF40 connector to the daughterboard"],
    "mgmt": ["RP2040 management MCU", "12 MHz crystal, QSPI boot flash", "SWD (TC2050) + FPGA JTAG (TC2030)",
             "sequencing, SFP I2C, CC sense"],
}


def layout(names):
    return {n: BOXES[n] for n in names}


def page(boxes):
    pg = Page(Sheet("root", []), PAPER)
    for name, (x, y, _w, _h) in boxes.items():
        for i, ln in enumerate(BLURB[name]):
            pg.text(ln, x + 2.54, y + 3.81 + i * 2.54)
    pg.text("Electronics from nicko170/usbc-sfp rev2 (CERN-OHL-S-2.0), modified 2026-12-28 for a Framework expansion card: "
            "USB-C plug instead of socket, one USB lane, two boards joined by a DF40 connector (J402 / P401, pin n to pin n).",
            25.4, 170.18, width=180)
    return pg
