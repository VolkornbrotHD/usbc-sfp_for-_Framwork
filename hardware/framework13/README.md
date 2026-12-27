# Framework Laptop 13 card: the two boards

A changed copy of `../rev2/` from [nicko170/usbc-sfp](https://github.com/nicko170/usbc-sfp) (commit 7a65b18), modified on 28 December 2026. **Draft: parts not placed, not wired, not reviewed, never built.**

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

## Checked
- KiCad's electrical rule check: 0 violations on both boards.
- Both netlists joined through the connector give the same 217 nets as the circuit with everything on one board.

## Still to check
- Which Molex 105444 variant matches KiCad's footprint.
- The current rating of the DF40 contacts, and 5 Gbit/s USB through them.
- The HCTL parts against their own drawings.

## Rebuilding
`/usr/bin/python3 sch/build_sch.py` writes all schematic files again. **It overwrites changes made by hand in KiCad.**

## Licence and credits
Hardware CERN-OHL-S-2.0, scripts MIT, see [LICENSE](../../LICENSE) and [the full CERN text](../../LICENSES/CERN-OHL-S-2.0.txt). The board outline inside the laptop follows Framework's [`ExpansionCard.scad`](https://github.com/FrameworkComputer/ExpansionCards), (c) 2021 Nirav Patel / Framework Computer, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modified.
