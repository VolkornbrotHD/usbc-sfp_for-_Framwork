# Framework Laptop 13 card: the two boards

> **Superseded.** The card is now one single board, see [`../framework_card/`](../framework_card/). This folder is kept for reference.

A changed copy of `../rev2/` from [nicko170/usbc-sfp](https://github.com/nicko170/usbc-sfp) (commit 7a65b18), modified on 28 December 2026. **Draft: parts placed, not wired, not reviewed, never built.**

| Board | Project | What is on it |
|---|---|---|
| Mainboard, 0.8 mm | `mainboard/mainboard.kicad_pro` | USB-C plug and its protection parts, RP2040 with flash and crystal, connector J402 |
| Daughterboard, 1.6 mm | `daughterboard.kicad_pro` | FPGA, all power supplies, SFP+ connector and cage, connector P401 |

J402 and P401 (Hirose DF40, 60 pins) join the boards, pin n to pin n. The pin plan is in `sch/sheets/board_link.py`. Board outlines, height limits and the choice of cage come from [SFP-Framwork-13](https://github.com/VolkornbrotHD/SFP-Framwork-13).

## Differences from upstream's circuit
- USB-C plug (Molex 105444) instead of the socket. The laptop's transmitter arrives on A2/A3, our transmitter is on B11/B10. **Needs an independent check.**
- Only USB lane 0 is used. Lane 1 of the FPGA is open, and its two capacitors and one ESD part are gone.
- A plug has one CC contact. The CC2 net stays and is held at 0 V, so upstream's firmware should choose lane 0 without a change.
- SFP+ cage HCTL HC-SFP-01L and connector HC-SFP-20P instead of the TE and Molex parts.

- Upstream's signal test points are on the mainboard. The rail test points stay on the daughterboard with 0.6 mm pads instead of 1 mm.
- The two plated M2 holes have a 3.8 mm pad instead of 4.4 mm, because of the board edge.

## Placement
`layout/place_mainboard.py` and `layout/place_daughterboard.py` place all parts and **overwrite the board files**. They read netlists that you export first:

```
kicad-cli sch export netlist -o layout/daughterboard.net daughterboard.kicad_sch
kicad-cli sch export netlist -o layout/mainboard.net mainboard/mainboard.kicad_sch
/usr/bin/python3 layout/place_mainboard.py
/usr/bin/python3 layout/place_daughterboard.py
/usr/bin/python3 layout/check_board.py daughterboard
```

The daughterboard is very full, so wiring it may still need parts to move. The USB 3 lines run about 45 mm across the mainboard and about 6 mm on the daughterboard. The SFP+ lines are about 14 to 17 mm.

## Checked
- All parts are on the boards and every pad has the net from the schematic. Pin n of J402 is exactly below pin n of P401.
- KiCad's layout rule check, apart from missing wires: the outer two pads on each side of the USB-C plug are 0.11 mm from the edge of its tongue (that is how the footprint is drawn), parts are inside the cage footprint's courtyard but outside the cage body, and some printed markings touch pads.
- The capacitors at the FPGA are about as far from its supply balls as on upstream's board (up to about 7 mm, upstream up to 8.6 mm).
- KiCad's electrical rule check: 0 violations on both boards.
- Both netlists joined through the connector give the same 217 nets as the circuit with everything on one board.

## Still to check
- 5 Gbit/s USB through the DF40 connector. Its contacts carry 0.3 A each. VBUS has 8 of them, so 2.4 A.
- The enclosure is in `mechanical/`, with its own list of open points.
- The HCTL parts against their own drawings.

## Rebuilding
`/usr/bin/python3 sch/build_sch.py` writes all schematic files again. **It overwrites changes made by hand in KiCad.**

## Licence and credits
Hardware CERN-OHL-S-2.0, scripts MIT, see [LICENSE](../../LICENSE) and [the full CERN text](../../LICENSES/CERN-OHL-S-2.0.txt). The board outline inside the laptop follows Framework's [`ExpansionCard.scad`](https://github.com/FrameworkComputer/ExpansionCards), (c) 2021 Nirav Patel / Framework Computer, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modified.
