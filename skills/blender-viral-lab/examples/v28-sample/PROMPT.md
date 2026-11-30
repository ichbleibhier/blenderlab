# EMBOSS-ROSETTE-01 — sample V28 production prompt (worked example, not rendered)

Purpose: proves the V28 engine end to end (score table → palette pass → beat check → prompt → pre-check). Nothing here has been rendered.

**Decisions:** High tier · category 1 traditional (atlas format 2.1 clay emboss stamp) · TikTok + YouTube Shorts · no interaction · branding "satisfy.exe" subtle (physical maker's mark) · Cycles · route: cloud build → factory PC render · full automation, never post · priority balanced · trade-off: clay is harder to make photoreal than metal, accepted because pressing is the user's most-liked mechanic.

**Why this concept** (design judgement, not audience evidence; table from `concept_lab.py score`, full version in [score-table.md](score-table.md)):

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| EMBOSS-ROSETTE | 2.1 | 4.52 | **PICK** |
| RING-NEST | 5.6 | 4.19 | runner-up |
| AIR-PISTON | 5.4 | 3.95 | |
| POLY-ARMS | 9.3 | 3.95 | REJECT (tactile 2) |
| PENDULUM-WAVE | 10.1 | 3.57 | REJECT (tactile 2, originality 2) |

EMBOSS-ROSETTE wins on tactile empathy, hook and phone-size payoff (all 5): pressing clay is the user's most-liked mechanic (Honeycomb look, STRATA-01 rated 8/10). RING-NEST is cheaper and easier to make photoreal (its satisfaction × photoreal × ease product is higher: 100 vs 80), but its payoff (engraving lines up) is small on a phone, and VORTEX-01 showed that photoreal with a weak payoff reads as "boring". Atlas evidence for the family is weak and descriptive (clay/plastic deformation has no separate atlas median).

**Palette pass:** `PALETTE CHECK: hero #B07A55 vs background #1F5A63: complementary (154°), luminance 2.13:1, chroma 0.085/0.061 → PASS (hue-carried)`, so a rim light is required. Accent: brass #C9A45C.

**What changed from your feedback:** THROW-01 sound was "too harsh, doesn't sound like clay" (sound 2/10), so every clay sound here is soft, wet and low, with no transients above 4 kHz. VORTEX-01 was "too fast to see", so every action is slow enough to read (a press takes ≥ 0.6 s). STRATA-01's liked materials and sound carry forward.

```text
ENVIRONMENT (my PC, factory route)
- This job is built in the cloud and rendered by my factory (RUN_FACTORY.bat) on: RTX 3060 12 GB, Ryzen 5 5600X, 32 GB, Windows, Blender C:\blender\blender.exe 4.2.1 LTS.
- Build with factory/tools/satlib.py and test it on bpy 4.2.0. Never post, buy, or install anything new.

CARRIED-FORWARD LEARNING
- Clay sounds soft, wet and low; no harsh transients (THROW-01: sound 2/10, "too harsh, doesn't sound like clay").
- Every motion is readable at phone speed; a press takes at least 0.6 s (VORTEX-01: "too fast", motion 3/10).
- Keep STRATA-01's material and sound quality (8/10: photoreal, super satisfying, love the materials, great sound).
- Locked camera, no ending zoom; imperfections on everything; textures never stretch (standing profile).

OBJECTIVE
A mirror-steel stamp presses four guilloche rosettes into a slab of satin stoneware clay, punches a tiny satisfy.exe maker's mark, lifts away to reveal the finished tile in raking light, then a walnut roller heals the clay flat as the stamp returns: a 10 s seamless loop (300 frames) for TikTok + Shorts (EMBOSS-ROSETTE-01). Muted, a stranger understands "stamp → pattern → smoothed → again".

VISUAL DESIGN / BRAND
- Brand: "satisfy.exe", 3.2 mm tall lowercase letters debossed 0.5 mm deep by a separate brass MARK punch at the slab's front-right corner; readable during the payoff hold; < 3 % of frame area.
- HERO SLAB: stoneware clay 120 x 120 x 20 mm, edges hand-cut and slightly wavy (±0.6 mm), heightfield top 160 x 160 verts driven by a point cache (satlib build_emboss_slab, extended to 4 rosettes); scanned clay_plaster albedo + displacement on UVs, roughness 0.62-0.75 with patchy 0.45 damp streaks, subsurface 0.08 warm radius; crumbs and tool drag marks.
- STAMP: mirror-steel rosette die 44 mm diameter, 30 mm tall, 0.4 mm edge bevel, anisotropic ground face (roughness 0.05, anisotropy 0.4) on a walnut handle 28 mm diameter x 90 mm with a brass ferrule; fingerprint smudges in roughness.
- ROSETTE: original guilloche motif (satlib rosette_stamp: 8 petals, r0 20 mm, groove width 2.5 mm, depth 1.2 mm), 4 rosettes on a 2 x 2 grid at 52 mm pitch.
- ROLLER: walnut rolling pin 160 mm long, 36 mm diameter, brass end caps, rides on two brass rails seated on the stone base.
- SET: polished black marble base (marble_01, roughness 0.2-0.3, water marks); music_hall_01 HDRI as blurred bokeh, rotated so the defocused field reads deep teal; hero fills 78 % of frame width.
- PALETTE: hero clay #B07A55, background field #1F5A63 (deep teal bokeh), base black marble, accent brass #C9A45C.
- PALETTE CHECK: hero #B07A55 vs background #1F5A63: complementary (154°), luminance 2.13:1, chroma 0.085/0.061 → PASS (hue-carried); warm rim light required.
- LIGHT: blind-slat sun (satlib rig_blind_sun: sun 1.2°, strength 14, about 4500 K, elevation 13°, slats 6.2 mm every 12.5 mm, 4-6 stripes across the slab, kept off the brand) + warm rim area 0.25 m behind-left at 2.5 W for silhouette separation. Look-dev alternative: single spotlight (rig_theatre_spot).
- CAMERA: locked, 75 mm lens, 38° down-angle, 0.42 m to target, f/6.3; hero in the upper-middle; nothing important in the bottom 20 % or right 15 %.

TIMELINE / CHOREOGRAPHY (30 fps, frames 1-300; a beat at least every 45 frames)
- f1: STAMP already in contact, pressing rosette A, 0.8 mm into the clay and still descending; clay bulges at the die edge [sound: wet_press]
- f22: STAMP lifts from A with clay clinging, then releasing; imprint A revealed [sound: suction_pop]
- f42: STAMP slides 52 mm right and presses B, 0.7 s ease-in [sound: wet_press]
- f62: lift B [sound: suction_pop]
- f82: press C, slower and deeper (1.4 mm): escalation [sound: wet_press, lower]
- f104: lift C [sound: suction_pop]
- f124: press D [sound: wet_press]
- f146: lift D, the four rosettes are complete [sound: suction_pop]
- f166: brass MARK punch taps the satisfy.exe maker's mark into the corner [sound: brass_tick]
- f188: PAYOFF: STAMP rises out of frame; the raking blind-slat light crosses the full 2 x 2 rosette tile; hold 1.5 s (to f233) [sound: felt_thock]
- f233: RESET beat: ROLLER rolls in from the left on its rails, pressing the pattern flat [sound: wet_roll]
- f262: ROLLER mid-pass, left half smooth and right half patterned [sound: wet_roll]
- f286: ROLLER parks at the right rail stop; STAMP descends into frame above A [sound: soft_click]
- LOOP: reverse-state (the roller heals the imprint, a different mechanism from the press); frame N+1 == frame 1 (slab flat except for the start of A's press, STAMP at its frame-1 height); verify with loop_verify.py images (frame 1 vs 301, same seed) and loop_verify.py pc2 on the slab cache (sample 300 vs 0).

TECHNICAL PLAN
- Format 2.1 clay emboss stamp, cost tier T1 (heightfield point cache, opaque materials, no simulation); forecast about 10-14 s/frame from the measured T1 factory jobs, an estimate until benchmarked.
- Blender 4.2 LTS Cycles; satlib build_emboss_slab with the sum of 4 offset rosette_stamp fields, each with its own stamp_depth_profile window (press, hold, lift); the heal is the ROLLER's contact line moving across x, setting depth to 0 behind it. Every frame is written to one PC2 cache with N+1 samples; the MESH_CACHE modifier comes before subdivision.
- Deterministic and seeded; no handlers or drivers; events.json lists every press, lift, mark, payoff and roll frame.
- Validation: the die never intersects the slab by more than the press depth; clay volume is roughly conserved (the bulge at the die edge reaches 30-40 % of the press depth); assert satlib.max_loop_error(...) < 1e-9 for the stamp, roller and depth profiles.

LOOK DEVELOPMENT, PERFORMANCE AND AUDIO
- Quarter-res 6-frame sheet (f1, 42, 104, 166, 200, 262) under the blind-slat sun and under the single spotlight; then a half-res f200 hero frame through the photoreal gate including check 18 (concept_lab.py contrast on the clay vs the bokeh) and check 19 (phone size: the groove width of 2.5 mm becomes 18 px at 1080 wide, and the 1.2 mm brand stroke becomes 8.6 px, a PASS).
- render_kit.py benchmark --profile final --frames 104,200 → forecast; cap 75 min for this job.
- Audio: wet_press = low, soft wet clay squish (80-400 Hz, 250 ms); suction_pop = short rounded pop, slight pitch rise, 80 ms; brass_tick = small dry metal tick; felt_thock = soft felt-mallet tone on the payoff; wet_roll = low continuous wet roll that fades between beats; soft_click = rail stop. ±3 % pitch, ±10 ms timing variation; nothing harsh, nothing above 4 kHz in the clay sounds.

RENDER / DELIVERY
- 1080x1920, 30 fps, 300 frames (frames 1..300 only; frame 301 is the loop check), Cycles OptiX, adaptive 0.02, max 256 spp, denoised every frame; H.264 + AAC through the factory encoder.
- Job folder: build.py, sounds.json, job.json (caption "four rosettes, one roller" + 3-5 hashtags), plus events.json from the build.

AVOID
- Clay that reads as chocolate or plastic: satin roughness with patchy damp streaks, never a uniform gloss (THROW-01 lesson).
- Object-space noise on the deforming slab: UVs on the rest shape only, so the texture never swims or stretches.
- Harsh clicky clay sounds: wet, low, soft (THROW-01 feedback).
- Fast, unreadable motion: a press of at least 0.6 s and a visible lift (VORTEX-01 feedback).
- Stripes across the brand or the payoff centre: rotate the slats so 4-6 stripes cross the slab, clear of the mark.
- A floating stamp: the walnut handle enters from above the frame on a visible path; the roller rides on seated rails.

DEFINITION OF DONE
- Technical: BUILD_OK; quarter sheet and half-res hero frame pass the photoreal gate (checks 1-19, default FAIL); loop_verify images PASS (mean abs ≤ 0.004) and pc2 PASS (≤ 1e-5 m); concept_lab precheck PASS; benchmark printed.
- Creative (separate): the payoff tile is thumbnail-worthy, the press feels heavy and soft, and the sound is pleasant; rework if it reads as a generic demo. Present it for my 1-10 ratings and never self-approve.

EXPERIMENT / PLATFORM
- Variable: soft wet clay sound design (vs THROW-01) · Controls: locked camera, blind-slat sun, 10 s loop · Horizon: 72 h per platform; log public and engaged views separately.
- Original design: no copied scene, character, logo or music. CGI/AI disclosure per the phone review toggle. Do not upload; the poster handles approved videos.
```

**How to run it:** this is a factory job, so the design runner builds `jobs/EMBOSS-ROSETTE-01/` and pushes it, and your PC renders it overnight. Nothing to paste.

**Cost/time:** cloud design about 25 min of agent time. Render is an estimate: about 50-70 min on your RTX 3060 (T1, like PINART-01, THROW-01 and VORTEX-01, which took 49-61 min), confirmed by the benchmark.

**Follow-up fixes:** "deeper grooves: depth 1.6 mm, groove width 3 mm" · "spotlight version: swap to rig_theatre_spot, keep everything else" · "slower heal: roller pass 2.0 s, shorten the payoff hold to 1.2 s".

**Best run in:** the factory design runner (Claude Code, high effort) with bpy 4.2.0 for look-dev.
