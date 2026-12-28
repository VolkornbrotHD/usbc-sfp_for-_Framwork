# Handoff: wiring (28 December 2026)

Wiring stopped here on purpose. leia then asked for **one single board**, a separate wiring agent and a separate case agent. The last two-board version is the commit that adds this file.

## State
- Both boards are placed and **not wired**. No clean wiring run exists.
- `layout/route_fast.py`: hand-drawn USB 3, SFP+ and clock lines for the two-board placement, equal lengths inside each pair to about 0.5 mm. Never put through KiCad's rule check.
- `layout/router.cpp` and `layout/route.py`: grid router for everything else. It works, but the first mainboard runs still had 24 to 42 of 121 connections in conflict, crowded around the RP2040 and the DF40 connector. The daughterboard was never tried.
- `layout/zones_fill.py`: ground areas only, no supply areas yet.

## Rules used
- Upstream's `../rev2/opensfp_rev2.kicad_dru` (JLCPCB limits): via hole to copper 0.2 mm, hole to hole 0.25 mm, copper to edge 0.3 mm.
- Daughterboard: 0.1 mm tracks and gaps, vias 0.3/0.15 mm, vias in pads allowed. Mainboard: 0.12 mm tracks, vias 0.4/0.2 mm, no vias in pads.
- No tracks on the top layer under the metal cage. Solid ground next to every fast line.
- 90 ohm pair on an outer layer over 0.0994 mm prepreg: 0.14 mm track, 0.15 mm gap. 100 ohm: 0.125 / 0.2 mm (upstream, from JLCPCB's calculator). On In2 of the 1.6 mm stack: 0.12 / 0.18 mm and 0.10 / 0.20 mm. These two are from our own field calculation, not from JLCPCB.

## Stack-up
- Daughterboard: JLC06161H-3313, 6 layers, 1.6 mm (`../rev2/docs/stackup.md`).
- Mainboard: 4 layers, 0.8 mm, 3313 prepreg. JLCPCB shows it only on an older help page, so check it in the order form.
