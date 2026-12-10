# GLASSFIT-01 — Stained Glass Light Table (V29.1 production spec, built as jobs/GLASSFIT-01)

```text
CARRIED-FORWARD LEARNING
- DIALSPIN-01 6/10, payoff 2, satisfying 4 (motion 9, sound 9, "Photoreal", "Love the materials"): lining up a pattern was too subtle. The payoff here is one big picture that is plainly unfinished until the last move.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Great sound", "Perfect loop"): real scanned woods, window + bounce light, clean ASMR Foley.
- MIURA-01 4/10 ("Doesn't look like it's actually squeezing"): nothing changes shape unless a visible tool touches it.
- POPFLIP-01 5/10 ("wood doesn't look real"): scanned veneers only, no plain block faces.
- Audience (analytics.json 2026-12-09 23:53 UTC): THROW-01 5,109 TikTok views vs 180-591 for every other job; most viewers leave at 0:01, so frame 1 is the busiest moment of the loop.
- Brand is a crafted maker's mark (engraved / inlay), never glowing, never a plaque. Original design.

OBJECTIVE
A walnut light table with an opal diffuser holds an empty lead-came window: a round medallion (an amber centre, eight ruby and violet petals, eight cobalt and emerald pieces) in a rectangle of eight pale aqua and straw corner pieces. The empty cells glow white. It opens as the finished panel lifts apart in a quick spiral. Then the 25 pieces of hand-rolled cathedral glass float back in, centre first, and settle into their cells with a glassy set and a climbing chime. When the last one seats, the backlight swells: one glowing stained-glass window (payoff). 8 s seamless loop (the 7-8 s completion test), 240 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- GLASS: transmissive cathedral glass with rolled streaks, a hammered surface and per-sheet tint variation; 3 mm thick, bevelled edges.
- CAME: round-faced lead came (dull grey patina) on every lead line, bright solder joints at the crossings.
- TABLE: oiled walnut (black_walnut_veneer_01 scan) frame around a warm opal diffuser; the backlight is the light table itself (hero light, not the brand).
- SET: dark green-black leather desk (fabric_leather_02 scan), AgX medium-high-contrast look so the window glows.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the walnut frame's front rail via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #A2A4A1 vs background #0F120C: analogous (6°), luminance 7.52:1, chroma 0.005/0.013 → PASS (luminance-carried)
- Measured (half-res f210): window vs desk 7.52:1 PASS; vs walnut frame 6.78:1 PASS.
- DIMENSIONS: window 148 x 208 mm, medallion 130 mm across, lead came 3.8 mm round-faced, glass 3 mm, solder joints 6.4 mm, walnut frame 20 mm wide x 38 mm tall; colours amber #E8961C, ruby #B3132E, cobalt #1D43B5, emerald #178A4C.
- LIGHT: window + bounce card (rig_window_bounce, dimmed) with the light-table backlight, soft front key, warm rim. Camera locked, 75 mm, 74 deg down, f/16.

TIMELINE (30 fps)
- f1: opens mid-burst, the finished window lifting apart [sound: lift_tink]
- f14: the first piece floats back in over the glowing empty came [sound: fly_in]
- f32: piece 1 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f38: piece 2 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f44: piece 3 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f50: piece 4 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f56: piece 5 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f62: piece 6 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f68: piece 7 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f74: piece 8 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f80: piece 9 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f86: piece 10 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f92: piece 11 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f98: piece 12 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f104: piece 13 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f110: piece 14 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f116: piece 15 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f122: piece 16 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f128: piece 17 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f134: piece 18 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f140: piece 19 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f146: piece 20 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f152: piece 21 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f158: piece 22 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f164: piece 23 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f170: piece 24 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f176: piece 25 settles into its cell, glassy set + climbing chime [sound: glass_set + glass_note]
- f188: PAYOFF: the backlight swells, one glowing window, chime; payoff hold 1.3 s [sound: window_chime]
- f227: RESET beat: a soft swoosh as the pieces lift and spiral out [sound: burst_whoosh]
- LOOP: cyclic program: every piece makes one out-and-back trip per loop and the backlight returns to its base level; frame N+1 == frame 1 (loop_verify images mean_abs 0.0; satlib.max_loop_error < 1e-9).

TECHNICAL PLAN
- T1: rigid keyframes only (25 pivots) + one keyed emission value; Cycles, denoised, transmission bounces 12; sounds.json from the V29 library (lib: takes), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
