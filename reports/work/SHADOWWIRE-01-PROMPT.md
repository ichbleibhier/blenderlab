# SHADOWWIRE-01 — Shadow Bicycle (V29.1 production spec, built as jobs/SHADOWWIRE-01)

```text
CARRIED-FORWARD LEARNING
- GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3, payoff 2; "Looks CGI", "Boring", "Loop jumps", "Bad sound"): pieces flew in unsupported over a glowing light box, the reset was a 0.5 s burst right after a light drop (it read as a cut), and the sound was glass tings under a celesta/crotales bed. Here: nothing moves without a visible physical cause, every reset is a slow mechanical move of 1 s or more with no sudden light change, and the sound is wooden ticks and knocks with kalimba notes (DIALSPIN-01 sound 9, TRUCHET-01 "Great sound").
- DIALSPIN-01 6/10 (motion 9, sound 9, payoff 2): keep its mechanism and sound; the payoff must be one big picture.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Perfect loop"): scanned woods, soft light, nothing exotic.
- MIURA-01 4/10 ("not realistic"): every change has a tool or mechanism you can see.
- Audience (analytics.json, 2026-12-10): THROW-01 5,109 TikTok views vs 180-591 for the rest; most viewers leave at 0:01, so frame 1 is the busiest moment of the loop.
- Brand is a crafted maker's mark (holly inlay / engraved), never glowing, never a plaque. Original designs.

OBJECTIVE
A tangle of bent brass wire stands on a brass rod over a walnut turntable on a walnut shelf, in front of a pale blue-grey plaster wall. A low sun from the left throws its shadow on the wall. While the turntable spins (two turns per loop) the shadow is a churning scribble; it slows, creeps the last 10 degrees, and stops: the shadow is a clean line drawing of a bicycle (payoff). Then the turntable eases back into its spin and the drawing dissolves. The sculpture is built from the drawing: every vertex moves back along the light ray by a smooth depth field, so the shadow is exact and the wire is a tangle from every other angle. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- SCULPTURE: 2.2-2.6 mm brass wire, depth field up to 115 mm, drawing 170 mm wide; 3.2 mm brass support rod; solder beads 3.8 mm at the joints.
- TURNTABLE: 180 mm square walnut plinth, 156 mm platter with a brass ring and 36 brass detent pips.
- SET: clay_plaster scan wall tinted blue-grey (#C9D6E0 overlay), walnut shelf; sun 0.1 deg (crisp shadow), colours brass #C9A055, walnut #3A2418.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the plinth's front face via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #484949 vs background #C0BBB4: split-complementary/triadic (120°), luminance 4.74:1, chroma 0.001/0.011 → PASS (luminance-carried)
- Measured (full-res crop f110): shadow drawing vs wall 4.74:1 PASS; brass wire vs wall 1.64:1 (carried by hue and specular).
- LIGHT: single spotlight look from a low sun (rig: blind-slat sun family without slats, a single hard key) plus a soft fill and a wall wash. Camera locked, 50 mm, square to the wall, f/8.

TIMELINE (30 fps)
- f1: opens mid-spin: the brass tangle turning fast, its shadow churning on the wall [sound: detent_tick]
- f16: the detent ticks slow as the turntable loses speed [sound: detent_tick]
- f39: the shadow starts to look like something [sound: detent_tick]
- f54: the last detent; the turntable creeps the final 10 degrees in a hush [sound: detent_tick]
- f87: the turntable stops with a soft wooden click [sound: stop_click]
- f95: PAYOFF: the shadow is a clean line drawing of a bicycle, chime; payoff hold 1.2 s [sound: shadow_chime]
- f133: RESET beat: the turntable releases and eases back into its spin [sound: release]
- f166: ticks speed up [sound: detent_tick]
- f200: full spin [sound: detent_tick]
- f240: full spin [sound: detent_tick]
- f280: full spin [sound: detent_tick]
- LOOP: cyclic program: the turntable makes exactly two turns per loop with continuous speed, stopping at the picture angle; frame N+1 == frame 1 (loop_verify images mean_abs 1e-5; satlib.max_loop_error < 1e-9). The projection of every wire point onto the wall is asserted at build time.

TECHNICAL PLAN
- T1: rigid keyframes only (one turntable); Cycles, denoised; sounds.json from the V29 library, make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
