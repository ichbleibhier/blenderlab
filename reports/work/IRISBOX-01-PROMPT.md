# IRISBOX-01 — Walnut Iris Box (V29.1 production spec, built as jobs/IRISBOX-01)

```text
CARRIED-FORWARD LEARNING
- GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3; "Looks CGI", "Boring", "Loop jumps", "Bad sound"): nothing levitates, no glass, no glowing light box; every reset is a visible mechanical move; wood/brass/paper Foley with kalimba notes.
- SPIRALRUN-01 approve 7 ("Great sound"; photoreal 3, loop 2): the audience likes it best (27 likes on 526 TikTok views); keep the tactile clicks, drop the CGI look.
- DIALSPIN-01 6/10 (payoff 2): every payoff is a plain new thing - a castle standing up, a crest in wax, a medallion behind an iris.
- MIURA-01 4/10 ("not realistic"): every shape change is made by a tool you can see (the page lifter, the seal, the iris lever).
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Perfect loop"): scanned walnut and maple, window + bounce light.
- Audience (analytics.json 2026-12-15 17:08 UTC): most viewers leave at 0:01, so frame 1 is a moving moment.
- Brand is a crafted maker's mark (holly inlay), never glowing, never a plaque. Original designs.

OBJECTIVE
A round oiled-walnut box with a brass lever on its rim. Its lid is a mechanical iris: eight thin maple blades under a walnut top ring. The lever swings, the drive ring turns, and the blades swirl back into the rim - the aperture opens from closed to the full 80 mm and shows what the box keeps: a struck brass medallion with a rose, a ring and a beaded rim (payoff). Then the lever swings back and the blades swirl shut over it; twice per loop. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- BOX: 196 mm across, 50 mm tall; eight maple blades 48 mm across, 1.2 mm thick, tilted 3.2 deg; walnut top ring with a brass inlay line; brass medallion 69 mm with 0.9 mm relief on a walnut plinth.
- WOOD: black_walnut_veneer_01, white_maple_veneer scans; brass #D2AA5E satin; desk #142236.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the top ring via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #F6DFC8 vs background #020100: analogous (15°), luminance 16.2:1, chroma 0.04/0.015 → PASS (luminance-carried)
- Measured (half-res f45): medallion relief vs its field 16.2:1 PASS; relief vs walnut ring 2.74:1 (borderline).
- LIGHT: window + bounce card (rig_window_bounce), soft front key, warm rim, a soft display light over the box. Camera locked, 60 mm, 62 deg down, f/16.

TIMELINE (30 fps)
- f1: opens mid-swirl: the maple blades already moving back, the rose appearing [sound: blade_slide]
- f12: the blades sweep round [sound: blade_slide]
- f24: the iris stops fully open with a wooden click [sound: iris_stop]
- f30: PAYOFF: the medallion, chime; payoff hold 1.1 s [sound: reveal_chime]
- f66: RESET beat: the lever swings back, the blades swirl shut [sound: blade_close]
- f98: closing [sound: blade_close]
- f114: shut, soft knock [sound: iris_shut]
- f125: the lever clicks [sound: lever_tick]
- f130: the second opening begins [sound: blade_slide]
- f162: swirling open [sound: blade_slide]
- f174: open [sound: iris_stop]
- f180: the medallion again [sound: reveal_chime]
- f216: closing [sound: blade_close]
- f248: closing [sound: blade_close]
- f264: shut [sound: iris_shut]
- f275: lever [sound: lever_tick]
- f288: opening again [sound: blade_slide]
- LOOP: cyclic program: two identical 5 s open/close cycles; blade poses are a function of the lever angle only; frame N+1 == frame 1 (loop_verify images mean_abs 0.0, max_abs 0.0; satlib.max_loop_error < 1e-9). Closed, every point of the aperture is under a blade; open, every blade stays inside the box wall (both asserted).

TECHNICAL PLAN
- T1: rigid keyframes only (8 blades, lever); Cycles, denoised; sounds.json from the V29 library, make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
