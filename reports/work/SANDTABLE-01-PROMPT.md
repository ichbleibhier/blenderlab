# SANDTABLE-01 — Kinetic Sand Table Rose (V28 production spec, built as jobs/SANDTABLE-01)

```text
CARRIED-FORWARD LEARNING
- ROSETTE/FERRO "Looks CGI" (2/10): no seamless studio sweep under the hero; the table stands on a real leather desk dyed deep teal; Poly Haven scans for sand (dense_sand), walnut (black_walnut_veneer_01) and leather (fabric_leather_02).
- SORTER "Weird object": a kinetic sand table is an object people know; the comb and magnet ball are how real tables work.
- STRATA-01 8/10 (heightfield press, "love the materials"), DOMES-01 "Want more like this": tactile surface transformed by a tool, a big clear pattern payoff.
- VORTEX-01 "too fast": the ball moves ~6 mm/frame, one petal every 1.2 s; payoff held 1.4 s.
- THREAD-01 sound 1: soft sand hiss and low thuds only, no clicks. Brand is a small inlaid maker's mark, never glowing text.

OBJECTIVE
A polished steel ball on a walnut kinetic sand table ploughs a five-petal rose through fine raked rings; the rose is held; a brass comb lowers and the sand dish turns once beneath it, combing the rose back into rings; the ball sets off again. 10 s seamless loop, 300 frames, 1080x1920, 30 fps. Original design.

VISUAL DESIGN / BRAND
- SAND: 264 mm disc, pale ivory #EDE3D1 over the dense_sand scan; groove 3.0 mm deep, 10.6 mm wide, 1.4 mm berms; raked rings 5 mm pitch, 0.45 mm.
- BALL: polished steel, 18 mm. TABLE: walnut rim 324 mm, 24 mm wide; brass dish lip. COMB: brass bar with 1.6 mm tines every 5 mm on a rim post.
- SET: desk top in teal-dyed leather #072429 (scan grain kept), far teal wall #123A40.
- Brand: "satisfy.exe" maker's mark, 6.2 mm refined serif, holly inlay set 0.5 mm into the walnut rim via satlib engrave_brand; no glow, no plaque.
- PALETTE CHECK: hero #EDE3D1 vs background #1A5C66: split-complementary/triadic (127°), luminance 5.97:1, chroma 0.026/0.066 → PASS (luminance-carried). Measured (half-res f200): 3.05:1 / 3.49:1 / 4.5:1 against back wall, rear desk and front desk → PASS.
- LIGHT: window + bounce card (rig_window_bounce, raking window ~1 m back at 9 deg so every groove casts a shadow), front fill, faint field light, warm rim. Camera locked, 75 mm, 62 deg down, f/13.

TIMELINE (30 fps)
- f1: ball already ploughing the first petal [sound: sand_plough]
- f16: petal 1 tip [sound: petal_tip]
- f52: petal 2 tip [sound: petal_tip]
- f88: petal 3 tip [sound: petal_tip]
- f124: petal 4 tip [sound: petal_tip]
- f160: petal 5 tip [sound: petal_tip]
- f180: PAYOFF: five-petal rose complete; hold 1.4 s [sound: rose_complete]
- f222: RESET beat: comb lowers into the sand [sound: comb_down]
- f240: dish turns, the rose combed away behind the comb [sound: comb_rake]
- f290: comb lifts, ball sets off [sound: comb_up]
- LOOP: rotation symmetry (one dish turn) + reverse-state sand (2-loop warm-up); frame N+1 == frame 1, verified with loop_verify.py pc2 and images.

TECHNICAL PLAN
- T1: analytic plough/comb heightfield in one PC2 cache (34k points, ~117 MB written at build), keyed ball/dish/comb; Cycles, denoised; benchmark on the factory PC (render_kit benchmark).
```
