# ROSETTE-01 — production spec (V28 template; built as jobs/ROSETTE-01)

```text
ENVIRONMENT (my PC, factory route)
- Built in the cloud, rendered by RUN_FACTORY.bat on: RTX 3060 12 GB, Ryzen 5 5600X, 32 GB, Windows, Blender C:\blender\blender.exe 4.2.1 LTS.
- Built with tools/satlib.py and tested on bpy 4.2.0. Never post, buy, or install anything new.

CARRIED-FORWARD LEARNING
- GALTON/FLIPTILE/GIMBAL rejected on sight: brown-on-brown, nothing tactile, label-like name plates. Here: terracotta hero on a deep-teal colour field, tactile press, a small gilt engraved mark.
- Clay sounds soft, wet and low; no harsh transients (THROW-01: sound 2/10, "too harsh, doesn't sound like clay").
- Every motion readable at phone speed: each press takes 0.6-0.9 s (VORTEX-01: "too fast", motion 3/10).
- Keep STRATA-01's material and sound quality (8/10). Locked camera, imperfections everywhere, textures never stretch.

OBJECTIVE
A mirror-steel guilloche die on a walnut handle presses four rosettes into a terracotta stoneware slab, rises out of frame for the payoff (the finished 2x2 tile in raking light), then a walnut roller on brass wheels rolls along brass rails and heals the clay flat while the die comes back down onto rosette A. 10 s seamless loop, 300 frames, original design.

VISUAL DESIGN / BRAND
- Brand: "satisfy.exe" engraved and gilt (gold-leaf fill) into the walnut bat's front margin, 5 mm cap height, 0.5 mm deep, refined serif font (satlib engrave_brand, style gilt); never glowing, never a plaque.
- HERO SLAB: terracotta stoneware 120 x 120 x 20 mm, heightfield 160 x 160 verts in a point cache, hand-cut sides with 0.5 mm waviness, 1.2 mm soft bevel; scanned clay_plaster (BOX projection, object space: the top only moves in z, so nothing swims), roughness 0.46-0.76 patchy damp streaks, subsurface 0.06.
- DIE: mirror steel 49 mm diameter, relief 1.2 mm, roughness 0.05-0.09, anisotropy 0.4; brass ferrule; walnut handle 26 mm with a turned knob.
- ROLLER: walnut body 36 mm diameter touching the clay, two 72 mm spoked brass wheels on 6 mm brass rails, steel axles.
- SET: deep-teal seamless sweep (painted plaster, tinted #04857C; renders about #1D584A) as the colour field, procedural polished Nero marble plinth 200 x 200 x 36 mm, walnut bat 150 x 140 x 8 mm; music_hall_01 HDRI for reflections only.
- PALETTE: hero clay #B07A55, background field #0E6F68, accent brass #C9A45C.
- PALETTE CHECK: hero #B07A55 vs background #0E6F68: split-complementary/triadic (132°), luminance 1.65:1, chroma 0.085/0.082 → PASS (hue-carried); warm rim light required (rig rim 3.5 W).
- LIGHT: blind-slat sun (rig_blind_sun, azimuth 172°, elevation 12°, 30° slats) + warm rim + a soft 24° pool spot on the tile only; look-dev alternative single spotlight (rig_theatre_spot).
- CAMERA: locked, 70 mm lens, 47° down, 0.37 m, f/11 focused between the tile and the maker's mark; hero fills about 80 % of the width.

TIMELINE / CHOREOGRAPHY (30 fps, frames 1-300)
- f1: die already pressing rosette A, 0.5 mm into the clay and still descending [sound: clay_press]
- f26: die lifts off A, rosette A revealed [sound: die_release]
- f55: die slides 52 mm and presses B over 0.6 s [sound: clay_press]
- f79: lift B [sound: die_release]
- f111: press C, slower (0.9 s): escalation [sound: clay_press]
- f145: lift C [sound: die_release]
- f175: press D [sound: clay_press]
- f199: lift D, the die rises out of frame [sound: die_release]
- f215: PAYOFF: full 2x2 rosette tile in raking light; hold 1.2 s [sound: payoff_thock]
- f252: RESET beat: the roller rolls in on its brass rails and heals the clay [sound: roller_roll]
- f266: roller mid-pass, half smooth and half patterned [sound: roller_roll]
- f280: roller leaves frame right; die descends from above toward A [sound: roller_roll]
- f289: roller clears the rails; die about to meet the clay [sound: rail_stop]
- LOOP: reverse-state (the roller heals what the die pressed); frame N+1 == frame 1: clay cache sample 301 == sample 1 (max error 0), die and roller keyed by periodic functions; verified with loop_verify.py pc2 and loop_verify.py images.

TECHNICAL PLAN
- Format 2.1 clay emboss stamp, cost tier T1 (heightfield point cache, opaque materials, no simulation); render_kit benchmark on the PC; forecast 10-14 s/frame like the measured T1 jobs (an estimate).
- Plastic clay: each rosette keeps its deepest die depth until the roller line passes it; edge bulge 0.28 x depth; the die geometry matches the imprint exactly (tip depth 1.45 mm, flat face kiss 0.25 mm).
- MESH_CACHE before SOLIDIFY/BEVEL/SUBSURF; no handlers or drivers; events.json lists every press, lift, payoff and roll.

LOOK DEVELOPMENT, PERFORMANCE AND AUDIO
- Quarter-res 6-frame sheet under blind-slat sun and single spotlight; half-res f215 through the photoreal gate (checks 1-20); contrast measured on the render; phone check: 3 mm grooves = 17 px at 1080 wide.
- Audio: clay_press = low soft press (-11 dB), die_release = rounded pop (-14 dB), payoff_thock = soft thud (-13 dB), roller_roll = glide (-15 dB), rail_stop = quiet click (-22 dB). Nothing bright on the clay.

RENDER / DELIVERY
- 1080x1920, 30 fps, 300 frames, Cycles, denoised every frame, factory encoder (H.264 + AAC).

AVOID
- Clay that reads as chocolate or plastic (no uniform gloss); per-vertex jitter on the sides (reads as streaks); a floating roller (it rides on rails); a die that is visible in the payoff hold.

DEFINITION OF DONE
- BUILD_OK; gate PASS at half-res; loop_verify PASS; precheck PASS; AUDIO_OK. Creative rating is the user's.
```
