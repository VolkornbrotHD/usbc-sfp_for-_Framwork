"""Sheet `usbc_front` of the mainboard: USB-C plug of the Framework expansion card, one SuperSpeed pair, CC sense, USB 2.0, ESD, VBUS (MIT).

Changed for the Framework card on 2026-12-28: plug instead of receptacle. A plug sits in the laptop's receptacle
pin on pin (A2 on A2), so the plug's "TX1" contacts carry the LAPTOP's transmitter: A2/A3 is our receiver and
B11/B10 our transmitter. The card has one CC contact (A5) and always uses lane0; the laptop handles the
orientation. Lane1 is not connected. Needs an independent check against the Type-C specification before ordering.
"""
from board_link import LINK
from common import FP_TP, NC, Builder
from netlist_model import Part

# plug pin -> net (lib parts.USBC_PLUG_PINS)
CONN = {
    "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND",
    "A4": "VBUS_C", "A9": "VBUS_C", "B4": "VBUS_C", "B9": "VBUS_C",
    "A5": "USB_CC1", "B5": NC,
    "A6": "USB_C_DP", "A7": "USB_C_DM", "A8": NC, "B8": NC,
    # lane0, crossed because this is a plug: the laptop's TX1 arrives on A2/A3, its RX1 listens on B11/B10
    "A2": "USB_SS_A_RX_P", "A3": "USB_SS_A_RX_N", "B11": "USB_SS_A_TXC_P", "B10": "USB_SS_A_TXC_N",
    "B2": NC, "B3": NC, "A11": NC, "A10": NC,
    "SH": "USB_SHIELD",
}


def sheet():
    b = Builder("usbc_front", 400)
    b.note("Plug: the laptop's TX1 arrives on A2/A3 (our RX), our TX leaves on B11/B10. Lane0 only; lane1 is unused. "
           "The laptop resolves the orientation from our single CC contact A5. VCONN (B5) and SBU are open.")
    b.note("Rd 5.1k 1% on CC (Type-C Table 4-25). CC sense: 1k series to the RP2040 ADC.")
    b.note("VBUS: SMF5.0A TVS at the connector, 2 A bead, <= 10 uF total on VBUS (USB 2.0 7.2.4.1; FPGA bucks "
           "sit behind the TPS22918 inrush limiter on sheet power).")
    b.note("Shield: 1M || 4.7nF to GND -- DC-isolated chassis (no ground loop through the cable shield) with an "
           "HF/ESD return path.")
    b.ic("USB_C_Plug_Molex_105444", CONN, prefix="J")
    b.ic("DF40C-60DS-0.4V", {k: v for k, v in LINK.items() if k != "MP"}, prefix="J", note="to P401 on the daughterboard")

    # ---- VBUS input ----------------------------------------------------------------------------------
    b.ic("SMF5.0A", {"1": "VBUS_C", "2": "GND"}, prefix="D", note="VBUS TVS, Vrwm 5 V")
    b.FB("VBUS_C", "VBUS", value="220R@100MHz", size="0805", note="VBUS bead rated 2 A (BLM21PG221SN1D)")
    b.C("1u", "VBUS", note="connector bulk (counts toward the 10 uF limit)")
    b.C("100n", "VBUS")

    # ---- CC: Rd + sense ------------------------------------------------------------------------------
    # The plug has one CC contact. CC2 stays as a net that Rd holds at 0 V, so the RP2040 firmware reads
    # "CC1 orientation" and selects lane0 without any change.
    for i in (1, 2):
        b.R("5.1k", f"USB_CC{i}", "GND", note="Rd 5.1k (Type-C Table 4-25)")
        b.R("1k", f"USB_CC{i}", f"USB_CC{i}_SENSE", note="series R into RP2040 ADC")

    # ---- USB 2.0: one D+/D- pair on a plug, ESD, 27R at the RP2040 ---------------------
    b.ic("USBLC6-2SC6", {"1": "USB_C_DP", "6": "USB_C_DP", "3": "USB_C_DM", "4": "USB_C_DM",
                         "2": "GND", "5": "VBUS"}, note="flow-through USB2 ESD at the connector")
    b.R("27", "USB_C_DP", "USB_DP", note="RP2040 HW design guide: 27R series on D+/D-")
    b.R("27", "USB_C_DM", "USB_DM", note="RP2040 HW design guide: 27R series on D+/D-")

    # ---- SuperSpeed ESD (connector side of the TX AC caps); NC pins carry the line (TI: straight-through) --
    for lane in ("A",):
        tp, tn, rp, rn = (f"USB_SS_{lane}_TXC_P", f"USB_SS_{lane}_TXC_N", f"USB_SS_{lane}_RX_P", f"USB_SS_{lane}_RX_N")
        b.ic("TPD4E05U06DQAR", {"1": rp, "10": rp, "2": rn, "9": rn, "3": "GND", "8": "GND",
                                "4": tp, "7": tp, "5": tn, "6": tn},
             note=f"lane {lane} SS ESD, 0.5 pF; the four equal channels are used in the order of the lines on the board; NC pins used for straight-through routing (TI SLVSBO7O)")

    # ---- shield ----------------------------------------------------------------------------------------
    b.R("1M", "USB_SHIELD", "GND")
    b.C("4.7n", "USB_SHIELD")
    # ---- CC ESD (review 2026-12-16): 24 V standoff tolerates a CC-to-VBUS(20 V) short --------------------
    b.reserve(U=1)                                  # U403 was the ESD part of lane1
    for i in (1,):
        b.ic("PESD24VS1UL", {"1": f"USB_CC{i}", "2": "GND"}, prefix="D", note="CC ESD, VRWM 24 V, 23 pF")
    # upstream's CC test points, on the sheet that now has their nets
    for ref, net in (("TP729", "USB_CC1_SENSE"), ("TP730", "USB_CC2_SENSE")):
        b.add(Part(ref, "Connector:TestPoint", net, {"Footprint": FP_TP, "LCSC": ""}, {"1": net}))
    b.flag("VBUS_C", "VBUS", "GND", "3V3", "3V3_AON", "3V3_VCCIO")
    return b.sheet
