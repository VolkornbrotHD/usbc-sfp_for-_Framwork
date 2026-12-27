"""Sheet `bringup`: test points and LEDs (spec sec 9 'design for bring-up') (MIT)."""
from common import Builder
from power import ISOLATED

RAIL_TPS = [n for r in ISOLATED for n in (f"{r}_REG", r)] + ["VBUS", "VBUS_SW", "3V3_SFP", "3V3_SFP_T", "3V3_SFP_R"]
SIGNAL_TPS = ["PWR_PG", "PWR_EN_AUX", "PWR_EN_CORE", "PWR_EN_SFP", "FPGA_UART_TX", "FPGA_UART_RX", "FPGA_IRQ_N",
              "USB_CC1_SENSE", "USB_CC2_SENSE", "USB_LANE_SEL", "SFP_SDA", "SFP_SCL", "SFP_MOD_ABS",
              "SFP_TX_FAULT", "SFP_RX_LOS", "SFP_TX_DISABLE", "SFP_RS0", "SFP_RS1", "FPGA_DONE", "FPGA_READY",
              "FPGA_RECONFIG_N"]
# LED: (anode drive net, label). KT-0603R VF 1.8-2.4 V: (3.3 - 1.8) / 1k = 1.5 mA <= 2 mA
LEDS = [("3V3_AON", "PWR"), ("LED_STATUS", "STATUS"), ("LED_LINK_FPGA", "LINK"), ("LED_ACT_FPGA", "ACT")]


def sheet():
    b = Builder("bringup", 700)
    b.note("Test points (0.6 mm pads) on every rail on both sides of its 0R isolation link. The signal test points "
           "are on the mainboard (sheet bringup_main), where the same nets arrive through J402. LEDs <= 2 mA (KT-0603R VF 1.8-2.4 V, 1k).")
    for n in RAIL_TPS + SIGNAL_TPS:
        if n in SIGNAL_TPS and n != "FPGA_RECONFIG_N":   # that net does not cross the connector (series resistor)
            b.reserve(TP=1)                         # on the mainboard, sheets usbc_front and bringup_main
        else:
            b.TP(n)
    b.reserve(TP=2)                                 # two of upstream's four ground pads: mainboard
    for _ in range(2):
        b.TP("GND", note="scope ground")
    for drive, label in LEDS:
        a = f"LED_{label}_A"
        b.R("1k", drive, a, note=f"{label} LED current limit")
        b.ic("KT-0603R", {"2": a, "1": "GND"}, prefix="D", note=f"{label} LED")
    # two M2 mounting holes, plated and GND-connected (plan Task 12); no BOM part. Plain 3.8 mm pad (upstream 4.4, too close to this board edge) on every copper
    # layer, no via ring (re-audit N2: the _Pad_Via ring sat 0.35 mm from the 2.2 mm hole, JLC pad hole-to-hole
    # 0.45 mm); the pad itself joins the GND planes.
    from netlist_model import Part
    for _ in range(2):
        b.add(Part(b.ref("H"), "Mechanical:MountingHole_Pad", "M2",
                   {"Footprint": "usbc_sfp:MountingHole_2.2mm_M2_Pad3.8mm", "LCSC": ""}, {"1": "GND"},
                   note="M2 mounting hole, GND"))
    return b.sheet
