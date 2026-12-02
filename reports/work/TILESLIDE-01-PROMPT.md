# TILESLIDE-01 — Azulejo Tile Slide (V29 production spec, sound-system test, built as jobs/TILESLIDE-01)

```text
CARRIED-FORWARD LEARNING
- POPRING-01 9/10 ("Loved it, just the materials didn't clash well", sound 9) and DOMES-01 8/10: recognisable tactile objects, warm brass + walnut + one restrained colour, nothing that clashes.
- SANDTABLE-01 8/10 but "Too fast", sound 2: slower actions (each press/seat readable), sounds from the V29 library only, never legacy synth.
- CANESLICE-01 2/10 ("Loop jumps", "weird knife object", "weird scene"): familiar objects, a loop verified numerically (frame 301 == frame 1), no odd tools.
- THROW-01 sound 2 "too harsh": soft_material_ok clips only on soft materials; brand is a small crafted maker's mark, never glowing text. Original design.

OBJECTIVE
Nine hand-painted azulejo tiles slide one by one down a tilted walnut tray and seat against a brass gate; each seat plays the next C-pentatonic marimba note; the ninth tile, after a silent slide, completes a cobalt medallion and resolves to a celesta C6; the gate drops and the tiles slide away. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- TILES: 42 x 42 x 8 mm tin-glazed #F3EFE4, hand-painted cobalt #1C3A8E with a pale #8FA9DA wash, brush wobble 1.5 mm, glaze crazing; medallion spans 130 mm across the 3 x 3 set.
- TRAY: walnut (Poly Haven black_walnut_veneer_01) sides, dark felt lanes #20262E, 1.6 mm brass dividers, 16 deg tilt, brass gate 12 mm.
- Brand: "satisfy.exe" maker's mark, 5 mm refined serif, holly inlay set 0.5 mm into the walnut desk via satlib engrave_brand; no glow, no plaque.
- PALETTE CHECK: hero #F3EFE4 vs background #20262E: complementary (165°), luminance 13.26:1, chroma 0.015/0.017 → PASS (luminance-carried). Measured (half-res f195): tiles vs lanes 5.0:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce), front fill, warm rim, studio HDRI reflections in the glaze. Camera locked, 75 mm, 62 deg down, f/11.

TIMELINE (30 fps)
- f1: first tile already sliding down its lane [sound: tile_slide]
- f24: tile 1 seats, marimba C4 [sound: tile_seat]
- f43: tile 2 seats, D4 [sound: tile_seat]
- f62: tile 3, E4 [sound: tile_seat]
- f81: tile 4, G4 [sound: tile_seat]
- f100: tile 5, A4 [sound: tile_seat]
- f119: tile 6, C5 [sound: tile_seat]
- f138: tile 7, D5 [sound: tile_seat]
- f157: tile 8, E5, then a 0.9 s breath [sound: tile_seat]
- f185: PAYOFF: tile 9 seats (G5), medallion complete, celesta C6; hold 1.4 s [sound: medallion_complete]
- f228: RESET beat: brass gate drops [sound: gate_drop]
- f238: tiles slide away [sound: tiles_exit]
- f267: gate swings up [sound: gate_rise]
- f276: gate latches, next tile enters [sound: gate_latch]
- LOOP: conveyor / modulo (tiles leave down-slope and re-enter from above while out of frame); frame N+1 == frame 1, verified with loop_verify.py images (and pc2 where cached).

TECHNICAL PLAN
- T1: rigid keyed gravity slides; no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, sequence/semitones, _mix room), make_audio to -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
