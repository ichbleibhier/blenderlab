# MARBLEPIX-01 — Marble Mosaic Board (V29.1 production spec, built as jobs/MARBLEPIX-01)

```text
CARRIED-FORWARD LEARNING
- DIALSPIN-01 6/10, payoff 2, satisfying 4 (motion 9, sound 9, "Photoreal", "Love the materials"): lining up a pattern was too subtle. The payoff here is one big picture that is plainly unfinished until the last move.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Great sound", "Perfect loop"): real scanned woods, window + bounce light, clean ASMR Foley.
- MIURA-01 4/10 ("Doesn't look like it's actually squeezing"): nothing changes shape unless a visible tool touches it.
- POPFLIP-01 5/10 ("wood doesn't look real"): scanned veneers only, no plain block faces.
- Audience (analytics.json 2026-12-09 23:53 UTC): THROW-01 5,109 TikTok views vs 180-591 for every other job; most viewers leave at 0:01, so frame 1 is the busiest moment of the loop.
- Brand is a crafted maker's mark (engraved / inlay), never glowing, never a plaque. Original design.

OBJECTIVE
An oiled walnut board leans back at 35 degrees on a slate-blue leather desk. Nine maple rails divide it into nine grooves, closed at the bottom by an engraved brass gate bar, with a felt-lined walnut catch trough at its foot. It opens as the gate has just dropped: all 108 glass marbles roll out together. The gate rises. Then, row by row from the bottom, marbles roll in from above the frame, run down their grooves and clack onto the stacks, until the board shows a picture: a red tulip with a yellow heart and green leaves on milk-white glass above a cobalt band (payoff). The gate drops again. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- MARBLES: 12 mm glass marbles: opal milk glass and dense ruby, amber, emerald and cobalt glass with a clear coat and a faint swirl; each rotates as it rolls.
- BOARD: black_walnut_veneer_01 scan, maple rails (white_maple_veneer scan), brass gate bar; felt-lined walnut trough.
- SET: slate-blue leather desk (fabric_leather_02 scan, TRUCHET-01).
- Brand: "satisfy.exe" maker's mark, refined serif, engraved into the top face of the brass gate bar via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #BEB5AB vs background #29313C: complementary (174°), luminance 6.5:1, chroma 0.017/0.023 → PASS (luminance-carried)
- Measured (half-res f250, marble cores): milk marbles vs desk 6.5:1 PASS, vs walnut 5.82:1 PASS; ruby tulip vs milk field 2.98:1 (carried by hue).
- DIMENSIONS: marbles 12 mm, groove pitch 13.6 mm, rails 1.6 mm maple, gate bar 7 mm, board 148 x 360 mm, trough 50 mm deep; colours ruby #C0142C, amber #F2A516, emerald #139448, cobalt #1B3FB8.
- LIGHT: window + bounce card (rig_window_bounce, TRUCHET-01 recipe), HDRI for glass reflections, soft front key. Camera locked, 75 mm, square to the board, f/16.

TIMELINE (30 fps)
- f1: opens just after the gate drops: the whole picture already rolling out into the trough [sound: roll_out]
- f24: the brass gate rises and clicks [sound: gate_click]
- f29..f37: row 1: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f46..f54: row 2: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f63..f71: row 3: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f80..f88: row 4: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f97..f105: row 5: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f114..f122: row 6: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f131..f139: row 7: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f148..f156: row 8: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f165..f173: row 9: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f182..f190: row 10: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f199..f207: row 11: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f216..f224: row 12: nine marbles roll in and clack onto the stacks, left to right; note climbs [sound: marble_clack + row_note]
- f235: PAYOFF: the last marble lands, a red tulip on milk glass, chime; payoff hold 1.8 s [sound: picture_chime]
- f288: RESET beat: the gate lever ticks, the gate drops, the picture pours out [sound: lever_tick]
- LOOP: cyclic program: each marble enters, stacks, rolls out with the gate and falls into the trough once per loop; frame N+1 == frame 1 (loop_verify images mean_abs 0.0; satlib.max_loop_error < 1e-9). No marble passes through the closed gate or the marble below it (asserted every frame).

TECHNICAL PLAN
- T1: rigid keyframes only (108 marble pivots + the gate), rolling on the incline at 5/7 g sin(35 deg); Cycles, denoised, transmission bounces 10; sounds.json from the V29 library, make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
