# Enclosure for the Framework card (draft)

**Replaced by the single-board case in [`../../framework_card/mechanical`](../../framework_card/mechanical).**

**Not ready to machine.** The boards are not wired yet, so parts can still move. Print it first and test the fit in the laptop.

The case is the one from [SFP-Framwork-13](https://github.com/VolkornbrotHD/SFP-Framwork-13/tree/main/mechanical): an aluminium tub, two lids of 1 mm sheet, metric screws, 30 mm wide in the slot, drilled cooling holes. Assembly, screws and machining notes are in its README and apply here too.

## Changed from that case
- **USB-C plug 0.5 mm further in.** Framework's own board file and `ExpansionCard.scad` put the plug's reference line 4.0 mm inside the end of the card. The old model had it 3.5 mm inside, so the plug would have stuck out 0.5 mm too far. The old project still has this.
- **Room for the plug's thicker rear body** (3.84 mm high), which the old model did not contain. The cut-out in the board is 10 mm wide, as on Framework's board.
- **Pocket under the RP2040's flash**, which can be 2.16 mm high. The old floor left only 2.05 mm.
- **No heat block for a bridge chip.** This design has none. The FPGA keeps its heat block and thermal pad.

## Checked by the script (`fit_check.txt`)
- No overlaps, and both boards and both lids can be lowered into place.
- Smallest gaps: plug to tub 0.05 mm, card lid to outer lid 0.05 mm, small resistors to tub 0.17 mm, FPGA to its heat block 0.30 mm for the thermal pad.
- `check_tool_reach.py`: a 3 mm end mill reaches everything from above and below except the tapped holes and two corners 0.19 mm high behind the plug, where nothing sits.

## Still to check
- The plug's rear body: its size comes from Framework's cut-out and is not measured on a real plug.
- The fit in a laptop, with a printed case and a real plug.

## Rebuilding
1. `/usr/bin/python3 read_boards.py` after moving parts in KiCad.
2. Run `build_enclosure.py` as a macro in FreeCAD 1.1. It opens a new document and **overwrites the files in this folder**.

The in-slot shape follows Framework's `ExpansionCard.scad`, (c) 2021 Nirav Patel / Framework Computer, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modified.
