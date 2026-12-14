# TRIPANEL-01 — Three-Picture Marquetry Sign (V29.1 production spec, built as jobs/TRIPANEL-01)

```text
CARRIED-FORWARD LEARNING
- GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3; "Looks CGI", "Boring", "Loop jumps", "Bad sound"): nothing levitates, there is no glass and no glowing light box, every reset is a slow visible mechanical move, and the sound is wood and brass Foley with kalimba/marimba notes.
- SPIRALRUN-01 approve 7 (sound 7, "Great sound"; photoreal 3, loop 2, "Looks CGI"): marbles and clicks work, glass marbles and a fast roll-off reset did not. Audience: SPIRALRUN has the best like rate of any video (27 likes on 526 TikTok views), TRUCHET-01 next (17 on 535).
- DIALSPIN-01 6/10 (motion 9, sound 9, payoff 2): the payoff must be a big, plain change of state or picture.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Perfect loop"): scanned woods, window + bounce light.
- Audience (analytics.json 2026-12-14 16:08 UTC): most viewers leave at 0:01, so frame 1 is a busy moment of the loop.
- Brand is a crafted maker's mark (holly inlay), never glowing, never a plaque. Original designs.

OBJECTIVE
Ten tall triangular prisms stand side by side in an oiled walnut frame in front of a slate-blue leather wall, like a roadside trivision sign made by a cabinetmaker. Each prism face is a strip of marquetry (maple, cherry, teak and walnut with holly stringing), so the three faces of all ten prisms carry three whole pictures: a mountain sunrise, a sailboat and a low-poly fox. Under the prisms a brass rack slides from left to right; as its teeth pass each prism's brass pinion, that prism turns 120 degrees with a wooden click, so every picture change is a wave across the sign. Between waves the rack drops off the pinions and slides back. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- PARTS: prisms 26 mm faces x 340 mm tall, 1 mm between faces, brass pinions 17 mm, rack 90 x 6 x 5 mm, walnut frame 16-22 mm.
- WOODS: white_maple_veneer, cherry_veneer, black_walnut_veneer_01, teak_veneer scans; holly stringing 0.4 mm; colours teak #D98A30, cherry #93401F, maple #EFDDBE, walnut #3A2418.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the walnut base's front via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #B18B76 vs background #212A36: complementary (155°), luminance 4.71:1, chroma 0.055/0.026 → PASS (luminance-carried)
- Measured (half-res f62): sign vs wall 4.71:1 PASS; vs walnut frame 4.25:1 PASS.
- LIGHT: window + bounce card (rig_window_bounce), soft front key, warm rim. Camera locked, 50 mm, square to the sign, f/11.

TIMELINE (30 fps)
- f1: opens mid-wave: the sunrise turning into the sailboat, prism by prism [sound: prism_click]
- f26: PAYOFF: the sailboat, whole, chime; payoff hold 1.5 s [sound: picture_note]
- f31: the rack drops off the pinions [sound: rack_drop]
- f52: the rack slides back [sound: rack_return]
- f69: the rack rises [sound: rack_rise]
- f83: the rack engages [sound: rack_engage]
- f95: wave 2: prisms click round one after another [sound: prism_click]
- f126: the fox, whole [sound: picture_note]
- f131: rack drops [sound: rack_drop]
- f152: rack slides back [sound: rack_return]
- f169: rack rises [sound: rack_rise]
- f195: wave 3 [sound: prism_click]
- f226: the mountain sunrise, whole [sound: picture_note]
- f252: RESET beat: the rack slides back for the next wave [sound: rack_return]
- f269: rack rises [sound: rack_rise]
- f283: rack engages [sound: rack_engage]
- LOOP: cyclic program: every prism turns exactly 3 x 120 = 360 degrees per loop; the rack's stroke-drop-return-rise cycle repeats three times; frame N+1 == frame 1 (loop_verify images mean_abs 2e-6; satlib.max_loop_error < 1e-6). Neighbouring prisms never touch (asserted every 0.2 frame).

TECHNICAL PLAN
- T1: rigid keyframes only (10 prisms, 10 pinions, rack); the pictures are index maps rasterised at build time and packed into the blend; Cycles, denoised; sounds.json from the V29 library, make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
