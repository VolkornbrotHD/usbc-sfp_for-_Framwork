# Framework Laptop 13 card on one board

A changed copy of `../rev2/` from [nicko170/usbc-sfp](https://github.com/nicko170/usbc-sfp) (commit 7a65b18), modified on 28 December 2026. **Draft: parts placed and wired, not reviewed, never built, not ordered.** It replaces the two-board version in `../framework13/`. Read [HANDOFF.md](HANDOFF.md) first: it lists the open issues.

Open `framework_card.kicad_pro`. One board, 0.8 mm thick, 6 layers. The FPGA sits on the underside in the slot part. The SFP+ cage and the coils are on top, the RP2040 and most supply parts on the underside below the cage.

The outline inside the laptop, the screw holes, the height limits and the choice of cage come from [SFP-Framwork-13](https://github.com/VolkornbrotHD/SFP-Framwork-13). The board is 26 mm wide in the slot, 27.4 mm outside and 17.4 mm where it passes the laptop's side wall, for a case 30 mm wide.

## Differences from upstream's circuit
- USB-C plug (Molex 105444) instead of the socket. The laptop's transmitter arrives on A2/A3, our transmitter is on B11/B10. **Needs an independent check.**
- Only USB lane 0 is used. Lane 1 of the FPGA is open, and its two capacitors and one ESD part are gone.
- A plug has one CC contact. The CC2 net stays and is held at 0 V, so the RP2040 firmware reports lane 0 without a change. The FPGA does not read that signal: build its image with `make -C fpga/rev2 card`, which always uses lane 0.
- SFP+ cage HCTL HC-SFP-01L and connector HC-SFP-20P instead of the TE and Molex parts.
- The four equal channels of the ESD part U402 are used in the order of the lines on the board.
- Test points have 0.6 mm pads instead of 1 mm. The two plated M2 holes have a 3.8 mm pad instead of 4.4 mm.

## Checked
- Every part is on the board and every pad has the net from the schematic. The 217 nets are the same as in the two-board version.
- KiCad's electrical rule check: 0 violations (schematic, before wiring).
- KiCad's DRC: 0 unconnected items, 0 spacing or hole errors, 36 remaining messages: 35 courtyard overlaps (real gaps checked, no parts touch, soldered pads at least 0.19 mm apart) and 1 overlap of two printed marks.
- `mechanical/check_contact.py`: no copper other than ground under the metal bottom and side walls of the SFP+ cage, or under the tub.
- KiCad's comparison of board and schematic: no differences.
- Every FPGA supply ball has a capacitor within 4.5 mm.
- `layout/check_wiring.py` looks at the ground under the fast lines and the voltage drop of the supplies.

## Still to check
- **Cage on a 0.8 mm board.** HCTL asks for at least 1.57 mm, but the USB-C plug needs 0.8 mm. It can be soldered, the pins stick out about 2.2 mm, and the case has to take the force of plugging in a module. That is a judgement, not a test.
- **SFP+ cage keep-out.** 21 vias that are not ground are still in the maker's trace keep-out, but not under metal that touches the board.
- **Layer stack.** JLC060811-3313, 6 layers, 0.8 mm. JLCPCB's calculator offers it (checked on 28 December 2026). The price is not checked.
- The HCTL footprints against their own drawings.

## Rebuilding
```
/usr/bin/python3 sch/build_sch.py
kicad-cli sch export netlist -o layout/framework_card.net framework_card.kicad_sch
/usr/bin/python3 layout/check_board.py framework_card
/usr/bin/python3 layout/finish_board.py framework_card.kicad_pcb layout/framework_card.net
/usr/bin/python3 layout/clean_print.py framework_card.kicad_pcb
```
`build_sch.py` overwrites the schematic files. `finish_board.py` copies part numbers from the schematic to the board and removes the printed lines of resistors, capacitors and ferrites. `clean_print.py` keeps the print and the plug's outer pads within JLCPCB's limits and removes loose copper. `layout/place_board.py` made the first placement and refuses to run without `--erase-wiring`; **do not run it**. `layout/route.py` erases all tracks and copper areas and redraws them; run it only for a deliberate re-route. See [HANDOFF.md](HANDOFF.md) for the check commands.

## Licence and credits
Hardware CERN-OHL-S-2.0, scripts MIT, see [LICENSE](../../LICENSE) and [the full CERN text](../../LICENSES/CERN-OHL-S-2.0.txt). The board outline inside the laptop follows Framework's [`ExpansionCard.scad`](https://github.com/FrameworkComputer/ExpansionCards), (c) 2021 Nirav Patel / Framework Computer, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modified.
