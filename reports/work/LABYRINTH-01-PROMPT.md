# LABYRINTH-01 — Tilting Maze (V29.1 production spec, built as jobs/LABYRINTH-01)

```text
CARRIED-FORWARD LEARNING
- GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3; "Looks CGI", "Boring", "Loop jumps", "Bad sound"): nothing levitates, there is no glass and no glowing light box, every reset is a slow visible mechanical move, and the sound is wood and brass Foley with kalimba/marimba notes.
- SPIRALRUN-01 approve 7 (sound 7, "Great sound"; photoreal 3, loop 2, "Looks CGI"): marbles and clicks work, glass marbles and a fast roll-off reset did not. Audience: SPIRALRUN has the best like rate of any video (27 likes on 526 TikTok views), TRUCHET-01 next (17 on 535).
- DIALSPIN-01 6/10 (motion 9, sound 9, payoff 2): the payoff must be a big, plain change of state or picture.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Perfect loop"): scanned woods, window + bounce light.
- Audience (analytics.json 2026-12-14 16:08 UTC): most viewers leave at 0:01, so frame 1 is a busy moment of the loop.
- Brand is a crafted maker's mark (holly inlay), never glowing, never a plaque. Original designs.

OBJECTIVE
A maple maze board with walnut walls sits in an oiled walnut frame on two gimbal axes, on a slate-blue leather desk. Two brass-fluted walnut knobs, one on the front and one on the right side, turn and the board tilts with them. A polished steel ball rolls through the maze: the board tilts towards the next straight run, the ball accelerates down it from rest, clicks against the wall at the corner, the board re-tilts, and on to the next run, past drilled holes it must not fall into. At the end the ball drops into the brass-lined goal hole with a bell (payoff), the board levels, and the ball rolls back along the front gutter and is pushed up through the start hole by a brass plunger. The maze is a seeded random spanning tree; the ball follows its solution. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- PARTS: maze 6 x 8 cells of 30 mm, walnut walls 4.5 x 10 mm, steel ball 13.6 mm, trap holes 12 mm, goal 18 mm brass-lined, knobs 25 mm; tilt 7 deg.
- WOOD: white_maple_veneer (floor), black_walnut_veneer_01 (walls, frame); steel #D4D7DA, brass #C9A055, desk #142236.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the top of the walnut front rail via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #A2876D vs background #202023: split-complementary/triadic (140°), luminance 4.82:1, chroma 0.05/0.006 → PASS (luminance-carried)
- Measured (half-res f125): maze vs desk 4.82:1 PASS; vs walnut frame 3.41:1 PASS.
- LIGHT: window + bounce card (rig_window_bounce), soft front key, warm rim. Camera locked, 60 mm, 64 deg down, f/14.

TIMELINE (30 fps)
- f1: opens mid-run: the steel ball rolling down the longest straight [sound: ball_roll]
- f11: click against the wall; the knobs turn and the board re-tilts [sound: wall_click + corner_note]
- f30: corner, click + climbing note, re-tilt [sound: wall_click + corner_note]
- f48: corner, click + climbing note, re-tilt [sound: wall_click + corner_note]
- f65: corner, click + climbing note, re-tilt [sound: wall_click + corner_note]
- f79: corner, click + climbing note, re-tilt [sound: wall_click + corner_note]
- f93: corner, click + climbing note, re-tilt [sound: wall_click + corner_note]
- f107: corner, click + climbing note, re-tilt [sound: wall_click + corner_note]
- f113: the ball drops into the goal hole [sound: goal_drop]
- f119: PAYOFF: solved, bell, the board levels; payoff hold 1.3 s [sound: goal_bell]
- f159: RESET beat: the ball rolls back along the front gutter [sound: gutter_roll]
- f183: still rolling [sound: gutter_roll]
- f214: the brass plunger pushes it up through the start hole [sound: plunger_pop]
- f223: the knobs turn, the first run begins [sound: knob_turn]
- f236: corner [sound: wall_click]
- f256: corner [sound: wall_click]
- f270: corner [sound: wall_click]
- f287: corner [sound: wall_click]
- LOOP: cyclic program: 11 runs, the drop, a 1.3 s hold and the return fill exactly 300 frames; frame N+1 == frame 1 (loop_verify images mean_abs 0.0, max_abs 0.0; satlib.max_loop_error < 1e-6).

TECHNICAL PLAN
- T1: rigid keyframes only (gimbal, ball, knobs, plunger); the ball rolls each straight from rest at 5/7 g sin(7 deg); Cycles, denoised; sounds.json from the V29 library, make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
