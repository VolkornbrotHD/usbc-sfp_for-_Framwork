# Handoff: wiring and case (28 December 2026)

Card coordinates: KiCad X = 100 + x, Y = 100 - y, in mm. x 0 to 30 across the slot, y 0 is the laptop's side face, +y towards the plug.

## Wiring
- State: placed, no tracks, no copper areas. Do not run `layout/place_board.py` once wiring has started.
- Rules: `framework_card.kicad_dru` (upstream's JLCPCB limits). Vias 0.3/0.15 mm. Vias in pads are allowed, JLCPCB fills and caps them on 6 layers.
- Stack: the wiring agent chose JLC06081H-2313 (0.8 mm, 6 layers, thinner inner copper), because 100 ohm pairs also work on layer 3 there. It comes from a May 2025 copy of JLCPCB's data, so check it in their calculator before ordering. **It is not entered in the board file yet**, only the 0.8 mm thickness and 6 layers are.
- Pair widths on that stack (track / gap) from the wiring agent's own field calculation, not from JLCPCB: outer layers 90 ohm 0.135 / 0.15 mm, 100 ohm 0.115 / 0.20 mm. Layer 3: 90 ohm about 0.12 / 0.14 mm, 100 ohm about 0.10 / 0.16 mm.
- Fallback stack JLC060811-3313: enabled in JLCPCB's calculator on 28 December 2026. Outer layers there: 90 ohm 0.132 / 0.15 mm, 100 ohm 0.115 / 0.20 mm, single 50 ohm 0.143 mm. Inner layers not checked.
- FPGA balls A1 to A14 point at the SFP+ connector. Intended paths on the underside: SFP+ straight down to C305 to C308, USB 3 round the left side (x 7.6 to 10.6) over C301/C302 and through U402 to the plug. U402's channels are assigned so that receive runs outside (left) and transmit inside, which should avoid a crossing. This is not drawn yet. `place_board.py` keeps parts out of these lanes ("fast lines").
- No tracks on the top layer under the metal cage (x 6.9 to 23.1, y below -1), and none under screw heads.
- Tools and hand-drawn pairs of the two-board version are in `../framework13/layout/` (`router.cpp`, `route.py`, `route_fast.py`, see `../framework13/HANDOFF.md`). The coordinates there do not fit this board.

## Case
- M2 holes at (3.6,-42.2) (26.4,-42.2) (3.6,-8.3) (26.4,-8.3) (4.1,14.5) (25.9,8.5) (25.9,23.8).
- Heights used for placing: underside parts up to 2.7 mm outside the laptop (floor 1 mm thick), 1.75 mm in the slot, 1.4 mm at the plug end. Top parts up to 1.4 mm in the slot. Coils 3 mm on top beside the cage.
- Tub supports may touch the underside only in the areas marked "tub support" in `place_board.py`.
- USB-C plug footprint origin at y 28.0, cage and connector origin at (15,-3).
- FPGA centre (15,13) on the underside. Status LEDs on top at D704 (24.4,-23.1), D703 (26.9,-26.25), D702 (24.4,-29.4), D701 (26.9,-32.55), rotation 0, at least 4 mm apart under light holes. `place_board.py` has these positions; the wiring agent moves them in the board file, so check there. J601 and J602 on top are reachable with the lids off.
