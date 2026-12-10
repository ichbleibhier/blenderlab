# SPIROGRAPH-01 — Spirograph Scroll (V29.1 production spec, built as jobs/SPIROGRAPH-01)

```text
CARRIED-FORWARD LEARNING
- GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3, payoff 2; "Looks CGI", "Boring", "Loop jumps", "Bad sound"): pieces flew in unsupported over a glowing light box, the reset was a 0.5 s burst right after a light drop (it read as a cut), and the sound was glass tings under a celesta/crotales bed. Here: nothing moves without a visible physical cause, every reset is a slow mechanical move of 1 s or more with no sudden light change, and the sound is wooden ticks and knocks with kalimba notes (DIALSPIN-01 sound 9, TRUCHET-01 "Great sound").
- DIALSPIN-01 6/10 (motion 9, sound 9, payoff 2): keep its mechanism and sound; the payoff must be one big picture.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Perfect loop"): scanned woods, soft light, nothing exotic.
- MIURA-01 4/10 ("not realistic"): every change has a tool or mechanism you can see.
- Audience (analytics.json, 2026-12-10): THROW-01 5,109 TikTok views vs 180-591 for the rest; most viewers leave at 0:01, so frame 1 is the busiest moment of the loop.
- Brand is a crafted maker's mark (holly inlay / engraved), never glowing, never a plaque. Original designs.

OBJECTIVE
A strip of cream cotton paper runs between two walnut rollers on a walnut drawing table. On it lies a hinged rig: a walnut ring with 96 internal teeth, a maple gear with 42 teeth rolling inside it, pushed round by a brass arm on a centre pivot, and a black lacquer pen with a deep-blue felt tip standing in the gear's 34 mm hole. The arm drives the gear round seven times; the pen draws one continuous line that closes into a sixteen-loop rosette. The rig swings up on its hinge to show the drawing (payoff). Then the rollers wind the paper on by one page, carrying the drawing away under the far roller and bringing blank paper in, and the rig swings back down (reset). 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- RIG: ring 244 mm across (96 teeth, 1 mm module), gear 84 mm (42 teeth) with five holes, pen 8.4 mm barrel; brass arm 6 mm wide; brass hinge leaves.
- PAPER: cream cotton (#EFE6D2) with fibre texture periodic along the strip; ink #16255E, 1.7 mm line that soaks in slightly unevenly.
- WOOD: black_walnut_veneer_01 and white_maple_veneer scans; table natural_walnut_veneer scan.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the walnut paper bed's right border via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #D4C9BD vs background #5C3A22: analogous (15°), luminance 6.19:1, chroma 0.021/0.061 → PASS (luminance-carried)
- Measured (half-res f262): paper vs table 6.19:1 PASS; ink vs paper 11.59:1 PASS.
- LIGHT: window + bounce card (rig_window_bounce), soft front key, warm rim. Camera locked, 50 mm, 80 deg down, f/14.

TIMELINE (30 fps)
- f1: opens mid-change: the last rosette rolling away while the rig swings down onto fresh paper [sound: paper_roll]
- f27: the rig lands on the paper, wooden knock [sound: rig_down]
- f29: the pen touches down; the arm starts to drive the gear [sound: pen_touch]
- f55: arm turn 1 complete, note climbs [sound: turn_note]
- f81: arm turn 2 complete, note climbs [sound: turn_note]
- f107: arm turn 3 complete, note climbs [sound: turn_note]
- f133: arm turn 4 complete, note climbs [sound: turn_note]
- f159: arm turn 5 complete, note climbs [sound: turn_note]
- f185: arm turn 6 complete, note climbs [sound: turn_note]
- f211: arm turn 7 complete, note climbs [sound: turn_note]
- f215: the rig swings up and back on its hinge [sound: rig_lift]
- f237: PAYOFF: the uncovered rosette, chime; payoff hold 1.7 s [sound: rosette_chime]
- f277: RESET beat: the roller pawl clicks and the paper winds on by one page [sound: roller_click]
- LOOP: cyclic program: the arm makes exactly 7 turns per loop (gear back at its start angle), the paper advances one page and the drawing is carried under the far roller before the page snaps back blank (the cotton texture is periodic in the page length, so the snap is invisible); frame N+1 == frame 1 (loop_verify images mean_abs 0.0; satlib.max_loop_error < 1e-9).

TECHNICAL PLAN
- T1: rigid keyframes + keyed shader values; the ink is a draw-time map baked at build time (the pen path sampled 60,000 times; ink shows where its time has passed), packed in the blend; Cycles, denoised; sounds.json from the V29 library, make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
