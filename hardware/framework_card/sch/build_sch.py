#!/usr/bin/env python3
"""Build the schematic of the Framework card (MIT). Overwrites the .kicad_sch files.

  python3 sch/build_sch.py   -> framework_card.kicad_sch + <sheet>.kicad_sch
"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HW = HERE.parent
sys.path[:0] = [str(HERE), str(HERE / "sheets"), str(HW / "scripts")]

import emitter  # noqa: E402

SHEETS = ["power", "fpga_core", "fpga_serdes_clk", "usbc", "sfp", "mgmt", "bringup"]


def load_sheets(names=SHEETS):
    out = []
    for n in names:
        try:
            mod = importlib.import_module(n)
        except ModuleNotFoundError as e:
            if e.name == n:
                continue          # sheet not written yet
            raise
        out.append(mod.sheet())
    return out


def main():
    emitter.PROJECT = "framework_card"
    emitter.write_root(load_sheets(), HW / "framework_card.kicad_sch", title="usbc-sfp Framework card")


if __name__ == "__main__":
    main()
