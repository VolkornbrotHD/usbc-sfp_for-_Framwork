#!/usr/bin/env python3
"""Build both schematics of the Framework card (MIT). Overwrites the .kicad_sch files.

  python3 sch/build_sch.py   -> daughterboard.kicad_sch + <sheet>.kicad_sch, mainboard/mainboard.kicad_sch
"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HW = HERE.parent
sys.path[:0] = [str(HERE), str(HERE / "sheets"), str(HW / "scripts")]

import emitter  # noqa: E402

SHEETS = ["power", "fpga_core", "fpga_serdes_clk", "usbc", "sfp", "bringup"]
MAIN_SHEETS = ["usbc_front", "mgmt", "bringup_main"]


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
    sheets = load_sheets()
    emitter.PROJECT = "daughterboard"
    emitter.write_root(sheets, HW / "daughterboard.kicad_sch", title="usbc-sfp Framework card: daughterboard")
    emitter.PROJECT = "mainboard"
    emitter.write_root(load_sheets(MAIN_SHEETS), HW / "mainboard" / "mainboard.kicad_sch",
                       title="usbc-sfp Framework card: mainboard")


if __name__ == "__main__":
    main()
