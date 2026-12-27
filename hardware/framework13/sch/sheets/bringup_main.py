"""Sheet `bringup_main`: upstream's signal test points, moved to the mainboard (MIT)."""
from bringup import RAIL_TPS, SIGNAL_TPS
from common import FP_TP, Builder
from netlist_model import Part


def sheet():
    b = Builder("bringup_main", 700)
    b.note("Upstream's signal test points with their reference numbers. They sit here because the daughterboard is full; "
           "every one of these nets comes through J402. TP729 and TP730 (CC sense) are on sheet usbc_front, "
           "TP742 (FPGA_RECONFIG_N) stays on the daughterboard.")
    first = 701 + len(RAIL_TPS)
    tps = [(first + i, n) for i, n in enumerate(SIGNAL_TPS) if n not in ("USB_CC1_SENSE", "USB_CC2_SENSE", "FPGA_RECONFIG_N")]
    tps += [(first + len(SIGNAL_TPS) + i, "GND") for i in range(2)]
    for k, net in tps:
        b.add(Part(f"TP{k}", "Connector:TestPoint", net, {"Footprint": FP_TP, "LCSC": ""}, {"1": net}))
    return b.sheet
