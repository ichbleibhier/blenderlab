# CLAYDIMPLE-01 — Porcelain Clay Dimple Table (V29 production spec, sound-system test, built as jobs/CLAYDIMPLE-01)

```text
CARRIED-FORWARD LEARNING
- POPRING-01 9/10 ("Loved it, just the materials didn't clash well", sound 9) and DOMES-01 8/10: recognisable tactile objects, warm brass + walnut + one restrained colour, nothing that clashes.
- SANDTABLE-01 8/10 but "Too fast", sound 2: slower actions (each press/seat readable), sounds from the V29 library only, never legacy synth.
- CANESLICE-01 2/10 ("Loop jumps", "weird knife object", "weird scene"): familiar objects, a loop verified numerically (frame 301 == frame 1), no odd tools.
- THROW-01 sound 2 "too harsh": soft_material_ok clips only on soft materials; brand is a small crafted maker's mark, never glowing text. Original design.

OBJECTIVE
A brass pestle on a tonearm presses eight dimples into a disc of soft porcelain clay in a brass dish on a walnut table (a centre and a ring of seven); each press is a low wet squish answered by a softer suction as it lifts; the flower is held with a soft bloom; a brass scraper smooths the clay as the dish turns once. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- CLAY: 264 mm disc, porcelain #D9D1C3 over the dense_sand grain, subsurface 0.12, damp sheen; dimples 22 mm wide, 5.2 mm deep, soft 7 mm lip.
- PESTLE: 30 mm brass ball tip on a 7 mm rod in a sliding carriage on a brass arm; SCRAPER: brass blade on a rim post, retracts over the walnut rim when idle.
- SET: SANDTABLE-01 table (walnut rim 324 mm, brass dish) on teal-dyed leather #072429.
- Brand: "satisfy.exe" maker's mark, 6.2 mm refined serif, holly inlay set 0.5 mm into the walnut rim via satlib engrave_brand; no glow, no plaque.
- PALETTE CHECK: hero #D9D1C3 vs background #072429: split-complementary/triadic (129°), luminance 10.71:1, chroma 0.021/0.035 → PASS (luminance-carried). Measured (half-res f195): 3.38 / 3.81 / 4.99:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce, raking window ~1 m back), front fill, warm rim. Camera locked, 75 mm, 62 deg down, f/13.

TIMELINE (30 fps)
- f1: dish indexing, pestle carriage already moving [sound: carriage_glide]
- f5: press 1, low wet squish [sound: clay_press]
- f14: lift 1, suction answer [sound: clay_lift]
- f27: press 2 [sound: clay_press]
- f49: press 3 [sound: clay_press]
- f71: press 4 [sound: clay_press]
- f93: press 5 [sound: clay_press]
- f115: press 6 [sound: clay_press]
- f137: press 7 [sound: clay_press]
- f159: press 8 [sound: clay_press]
- f172: PAYOFF: flower complete, pestle parks, soft bloom after a breath; hold 1.4 s [sound: spiral_bloom]
- f214: RESET beat: scraper slides in [sound: scraper_slide]
- f230: dish turns under the scraper [sound: clay_smooth]
- f262: half smooth, half dimpled [sound: clay_smooth]
- f296: scraper lifts, next press [sound: scraper_up]
- LOOP: reverse-state (scraper smooths the clay) + rotation symmetry; 2-loop warm-up cache; frame N+1 == frame 1, verified with loop_verify.py images (and pc2 where cached).

TECHNICAL PLAN
- T1: dimple/scrape heightfield PC2 (34k points, ~117 MB written at build); Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, sequence/semitones, _mix room), make_audio to -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
