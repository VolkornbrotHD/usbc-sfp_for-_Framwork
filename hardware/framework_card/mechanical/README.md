# Enclosure for the single-board Framework card (draft, 28 December 2026)

**Not ready to machine.** Checked against the wired board (commit 1036539), which is not reviewed yet. Print it first and test the fit in the laptop.

![Closed, open, tub alone, board from below](overview.png)

It is the case from [SFP-Framwork-13](https://github.com/VolkornbrotHD/SFP-Framwork-13/tree/main/mechanical), rebuilt for one board. The laptop side follows the same rules: Framework's slot shape, 30 mm wide, 83.7 mm long without the plug, HCTL cage, metric screws, drilled cooling holes, both lids from 1 mm sheet, tub millable with a 3 mm tool.

## Changed from the two-board case
- **3.1 mm lower outside the laptop:** 15.85 mm instead of 18.95 mm with the lid. The slot part is unchanged (7.8 mm).
- **One 0.8 mm board, z 3.05 to 3.85 everywhere.** That height puts the USB-C plug where Framework has it. The plug is at the corrected position (reference line y 28.0) with room for its thicker rear body.
- **FPGA heat block in the slot part**, with 0.30 mm for the thermal pad (0.5 mm Thermal Grizzly Minus Pad Extreme 2). How far that pad compresses is not confirmed.
- **Floor outside is 1.3 mm thick instead of 3 mm**, because the cage pins stick out 2.2 mm under the thin board. They end 0.55 mm above the floor.
- **The case takes the force of plugging in a module**, since the cage maker asks for a thicker board (1.57 mm). When pushed in, the board's shoulders meet the rear screw posts after 0.2 mm; when pulled, its slot part meets the tub wall after 0.1 mm. Ledges support both long edges and part of the front edge, and four screws hold the outer part. Not calculated or tested.
- **Light holes** of 1.2 mm in the outer lid, above the status LEDs. The LEDs are 4 mm apart in a zigzag. How well they can be seen through the holes is not tested.

## Screws (all metric)
| Where | Screw | Count | Thread in the tub |
|---|---|---|---|
| Board | M2 x 3 pan head (ISO 7045) | 7 | M2, blind, 3.3 mm deep, 0.75 mm of floor left |
| Outer lid | M2 x 5 countersunk, 90 degrees | 4 | M2, 7 mm deep |
| Card lid | M1.6 x 4 countersunk, 90 degrees | 2 | M1.6 |

Drill 1.6 mm for M2 and 1.25 mm for M1.6. The board threads need a bottoming tap.
Order: board with cage and plug from above, seven screws, card lid, outer lid.

## Space for parts (for anyone moving parts)
- Slot part: 1.6 mm on top, 1.75 mm underneath. Taller parts underneath get a pocket from the script.
- Outside: 2.4 mm underneath, 9.5 mm on top beside the cage.
- No parts underneath at the edge ledges (x below 2.45 and above 27.55), the screw blocks, and the front ledge (x 13 to 24, y -44.6 to -43.4).

## Checked (`fit_check.txt`, `check_tool_reach.py`)
- All fitted parts of the wired KiCad board are in the model. No overlaps, and the finished board and both lids can be lowered in from above.
- Smallest gaps: plug to tub 0.05 mm, card lid to outer lid 0.05 mm, FPGA to heat block 0.30 mm, cage to tub 0.32 mm.
- The 3 mm tool reaches everything except the tapped holes and two 0.19 mm high corners behind the plug, where nothing sits.
- All seven screw holes match the KiCad board.

## Still to check
- Fit in the laptop with a printed case and a real plug. The plug's rear body is modelled from Framework's cut-out and Molex's drawing.
- Temperatures and strength.

## Rebuilding
1. `/usr/bin/python3 read_board.py` after moving parts in KiCad.
2. Run `build_enclosure.py` as a macro in FreeCAD. It opens a new document and **overwrites the files here**.
3. `python3 make_print_file.py` writes `Framework_Card_One_Board_print.3mf`, turned for printing, with a break-off block under the plug end.

The in-slot shape follows Framework's `ExpansionCard.scad`, (c) 2021 Nirav Patel / Framework Computer, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modified.
