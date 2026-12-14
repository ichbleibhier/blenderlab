# XYLORUN-01 — Xylophone Ball Run (V29.1 production spec, built as jobs/XYLORUN-01)

```text
CARRIED-FORWARD LEARNING
- GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3; "Looks CGI", "Boring", "Loop jumps", "Bad sound"): nothing levitates, there is no glass and no glowing light box, every reset is a slow visible mechanical move, and the sound is wood and brass Foley with kalimba/marimba notes.
- SPIRALRUN-01 approve 7 (sound 7, "Great sound"; photoreal 3, loop 2, "Looks CGI"): marbles and clicks work, glass marbles and a fast roll-off reset did not. Audience: SPIRALRUN has the best like rate of any video (27 likes on 526 TikTok views), TRUCHET-01 next (17 on 535).
- DIALSPIN-01 6/10 (motion 9, sound 9, payoff 2): the payoff must be a big, plain change of state or picture.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Perfect loop"): scanned woods, window + bounce light.
- Audience (analytics.json 2026-12-14 16:08 UTC): most viewers leave at 0:01, so frame 1 is a busy moment of the loop.
- Brand is a crafted maker's mark (holly inlay), never glowing, never a plaque. Original designs.

OBJECTIVE
A dark oiled-walnut backboard on a slate-blue leather desk. On the left a maple Archimedes screw with a brass flight turns steadily; balls ride up it between two brass guide rods. At the top each ball rolls off onto a staircase of seven maple xylophone bars on brass pins and bounces down them, one bar per bounce, playing a seven-note pentatonic phrase, and lands on a brass rail that runs back to the left. The seven balls are glazed beech in rainbow colours, released 0.8 s apart, so their phrases overlap as a round. On the rail they queue against a brass escapement in the order they came; when the last one lands the rail holds a rainbow (payoff). Then the escapement lets them go one at a time into the screw, which lifts each back to the top. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- PARTS: balls 17 mm glazed beech, bars 28 x 44 x 7 mm maple, bar steps 33 mm across and 40 mm down, rail two 3.6 mm brass rods, screw core 21 mm maple, brass flight 43 mm across with a 99 mm pitch.
- WOOD: black_walnut_veneer_01 (board, tinted dark #1E120B), white_maple_veneer (bars, screw core); ball colours #B3141C, #D9561A, #E6A812, #1F7F34, #1466A8, #26318F, #5E237E.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the walnut backboard, bottom right, via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #CBB6A3 vs background #4E3B30: analogous (13°), luminance 5.4:1, chroma 0.036/0.033 → PASS (luminance-carried)
- Measured (half-res f250, cores): maple bars vs board 5.4:1 PASS; yellow, green and cyan balls 3.4-3.9:1 PASS; red 2.75:1, blue/indigo/violet 1.6-2.3:1 (carried by hue).
- LIGHT: window + bounce card (rig_window_bounce), soft front key, warm rim. Camera locked, 50 mm, square to the board, f/11.

TIMELINE (30 fps)
- f1: opens mid-round: three balls bouncing down the bars at once [sound: bar_note + bar_knock]
- f10: ball 1 lands on the brass rail [sound: rail_land]
- f24: the next ball starts its phrase [sound: bar_note]
- f34: ball 2 lands [sound: rail_land]
- f48: canon continues [sound: bar_note]
- f58: ball 3 lands [sound: rail_land]
- f82: ball 4 lands [sound: rail_land]
- f106: ball 5 lands [sound: rail_land]
- f130: ball 6 lands [sound: rail_land]
- f154: ball 7 lands [sound: rail_land]
- f162: PAYOFF: a full rainbow queued on the rail, chime; payoff hold 1.4 s [sound: rainbow_chime]
- f203: RESET beat: the escapement lets the first ball into the screw [sound: escape_tick]
- f227: the next ball goes [sound: escape_tick]
- f251: and the next [sound: escape_tick]
- f275: and the next [sound: escape_tick]
- LOOP: cyclic program: seven balls on one cyclic route (screw -> bars -> rail queue -> escapement), the rail queue simulated over three cycles; the screw turns exactly 27 times per loop and its key is wrapped per turn; frame N+1 == frame 1 (loop_verify images mean_abs 0.0, max_abs 0.0; satlib.max_loop_error < 1e-6). No two balls overlap on the rail (asserted every frame).

TECHNICAL PLAN
- T1: rigid keyframes only (7 balls, screw, escapement); ballistic bounces (restitution about 0.8), rolling on the rail at 5/7 g sin(a); Cycles, denoised; sounds.json from the V29 library, make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
