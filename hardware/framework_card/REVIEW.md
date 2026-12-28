# Independent design review, 28 December 2026

**Update, same day:** point 2 has a fix in the gateware (`make -C fpga/rev2 card`), simulated and built with Gowin with timing met (`fpga/rev2/docs/TIMING.md`), not tried on a chip.

Reviewed: commit b00e37d. Done by AI (Claude) in a separate session, not by a person. No hardware exists, so nothing here is measured. The board, schematic, firmware and FPGA files were not changed.

**Result: no wiring or footprint error found. Three things should be settled before ordering (below).**

## Settle before ordering
1. **SFP+ cage on a 0.8 mm board.** HCTL's drawing of the HC-SFP-01L asks for 1.57 mm at least and recommends 2.36 mm. The USB-C plug asks for 0.80 +/-0.03 mm. One board cannot meet both, so the case must carry the force. This is still a judgement: print the case and try it with the real cage, plug and a module.
2. **The FPGA image does not know that lane 1 is missing.** The RP2040 sends `USB_LANE_SEL`, but the gateware never reads it (`fpga/rev2/rev2_platform.py` lists the net without making it an input). The FPGA chooses by itself: when lane 0 is quiet and it sees activity on lane 1, it switches (`fpga/rev2/ip/lane_select.py`). On this card lane 1 is unconnected, so noise there could move it to a dead lane. Whether that happens on a real chip is unknown. Fix in the gateware, not on the board: always use lane 0 (`lane_force` = 1) for this card. The sentence in README.md that upstream's firmware chooses lane 0 without a change is not enough.
3. **HCTL's connector drawing states no data rate.** The drawing of the HC-SFP-20P (rev A) gives sizes, materials and durability, but nothing about 10 Gbit/s; its title only says SFP. Upstream used Molex 74441-0010. Ask HCTL, or use the Molex part, which has the same pads.

## Small improvements, not blocking
- The 125 MHz clock changes layer at (20.58, 7.45) and (19.56, 7.45) with the nearest ground via about 3 mm away. The other fast layer changes have one within 1.4 mm. Add a ground via there if the board is edited again.
- 21 live vias are still in HCTL's trace keep-out (confirmed by an own count), none under metal according to `mechanical/check_contact.py`, which was not repeated. No live tracks on the top layer there.
- The four outer plug pads were narrowed from 0.38 to 0.285 mm. At nominal size the 0.23 mm contact then hangs 0.02 mm over the pad's outer edge. It should solder; look at these four joints on the first board.

## What was checked
| Check | Result |
|---|---|
| USB-C plug, pin table | All 22 contacts agree with Molex drawing 1054440001 rev B |
| USB-C plug, sides and order | A row on top, B row underneath, A1 above B12: agrees with the drawing |
| USB 3 direction | The laptop's transmitter arrives on A2/A3 and ours leaves on B11/B10. The USB Type-C specification R2.0 (tables 3-4 and 3-10, direct connect device rule) gives this by inference; it has no single sentence saying it. CC on A5 only and B5 open is what it asks for |
| USB 3 polarity | Plus and minus are straight on both pairs, and capacitors are only in our transmit pair |
| Plug footprint | Pad positions, shield pads, 6.10 mm tongue and 0.96 mm step agree with the drawing |
| SFP+ connector footprint (HC-SFP-20P) | 20 pads, 2 pegs, pin order agree with HCTL's drawing |
| SFP+ cage footprint (HC-SFP-01L) | All 20 holes agree in position and diameter |
| SFP+ contacts | Agree with SFF-8431 table 3 |
| All other footprints | Pads on the board equal the library, also on the underside. The library's own comparison with the makers' drawings was upstream's and was not repeated |
| FPGA balls | 62 balls (used fast lanes, clock, JTAG, configuration, all supplies and ground) agree with Gowin UG1224E |
| Regulators and switches | Pins agree with the makers' data sheets (Torex: a third-party copy); output voltages from the resistors 3.32, 1.80, 0.96, 0.94, 0.94, 1.21 V |
| Circuit against upstream rev2 | Same nets on all common parts except the plug, the removed lane 1 and the channel order of U402. This shows the circuit was carried over correctly, not that upstream's circuit works |
| KiCad 10.0.9 rule checks | Schematic: 0. Board: 36 known messages (35 courtyard, 1 print), 0 unconnected, 0 differences from the schematic |
| Ground under the fast lines | Same figures as HANDOFF.md, at most 1.35 mm without ground, clock 2.4 mm |
| Voltage drop | VBUS_SW 33.7 mV, 3V3 7.9 mV, 0V9_CORE_REG 15.5 mV, as in HANDOFF.md. It uses the script's assumed loads |
| RP2040 pins | `board_pins_generated.h` matches the board |
| FPGA constraints | `opensfp_rev2.cst` matches the board. Its `USB_SS_B` lines are comments only |

## Layer-3 pair widths
JLCPCB's online calculator, queried with the stack from the board file (core 0.1 mm Er 4.36, prepreg 0.218 mm Er 4.16, copper 0.03 mm). The two values depend on whether the prepreg thickness includes the copper.

| Pair | Track / gap | Target | JLCPCB's calculator | Own field calculation |
|---|---|---|---|---|
| USB 3 | 0.10 / 0.20 mm | 90 ohm | 90.7 to 91.9 | 92 |
| SFP+ and clock | 0.09 / 0.30 mm | 100 ohm | 98.4 to 100.0 | 100 |

The widths are fine. The outer layers were repeated too: 89.9 and 99.9 ohm. This is the calculator's answer, not a confirmation from JLCPCB's engineers.

## Not checked
Signal quality at 5 and 10 Gbit/s, heat, strength, fit in the laptop, part stock, price, and order files (none exist).
