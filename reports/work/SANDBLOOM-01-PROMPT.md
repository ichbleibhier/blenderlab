# SANDBLOOM-01 — production spec (V28 template; built as jobs/SANDBLOOM-01)

```text
ENVIRONMENT (my PC, factory route)
- Built in the cloud, rendered by RUN_FACTORY.bat on: RTX 3060 12 GB, Ryzen 5 5600X, 32 GB, Windows, Blender C:\blender\blender.exe 4.2.1 LTS.
- Built with tools/satlib.py and tested on bpy 4.2.0. Never post, buy, or install anything new.

CARRIED-FORWARD LEARNING
- GALTON/FLIPTILE/GIMBAL rejected on sight (brown-on-brown, nothing tactile, plaque labels): ivory sand on a deep plum colour field (8.8:1), the most tactile action we have (cutting kinetic sand), a small engraved mark.
- THROW-01 "too harsh": soft sand slice at -18 dB, rounded pops, low presses and thuds; no clicks.
- VORTEX-01 "too fast": the cut takes 0.55 s, the bloom opens in two readable steps over 2 s, the payoff holds 1.3 s.
- STRATA-01 "love the materials": scanned sand grain, polished brass, white marble; locked camera; textures never stretch.

OBJECTIVE
A brass eight-blade flower cutter presses straight down through a puck of ivory kinetic sand on a brass iris platter. It lifts, the iris sectors slide outward, and the wedges bloom apart to reveal hidden terracotta and sage rings on every cut face (payoff). The iris closes, a polished brass bell mould comes down, presses and lifts off a fresh uncut puck: 10 s seamless loop, 300 frames, original design.

VISUAL DESIGN / BRAND
- Brand: "satisfy.exe" engraved with dark fill into the white marble plinth top, 4.8 mm cap height, 0.6 mm deep, refined serif (satlib engrave_brand, style engraved); never glowing, never a plaque.
- HERO: kinetic-sand puck 92 mm diameter x 38 mm, cut into 8 wedges of 45°; bands from a stored rest coordinate so they ride with each wedge: sage core < 13 mm, terracotta 13-24 mm, ivory 24-31 mm, terracotta 31-36 mm, ivory outside and a 2.5 mm ivory top skin; band edges wobble ±2.5 mm; scanned coast_sand_01 grain (BOX projection on rest coordinates), roughness 0.86.
- CUTTER: 8 polished brass blades 0.8 mm thick on a hub, outer ring, walnut knob. IRIS: 8 brass sectors on a brushed brass ring. BELL: polished brass lathe mould with a walnut knob.
- SET: deep plum seamless sweep (#45173C), procedural white marble plinth 180 x 180 x 30 mm; music_hall_01 HDRI for reflections.
- PALETTE: hero sand #D9C7A8, background field #45173C, accent brass #C9A45C (inner reveal terracotta #B4583A and sage #6F8F7C).
- PALETTE CHECK: hero #D9C7A8 vs background #45173C: split-complementary/triadic (105°), luminance 8.8:1, chroma 0.046/0.087 → PASS (luminance-carried)
- LIGHT: window + bounce card (rig_window_bounce, 34 W, cross-mullion gobo) + warm rim 4 W; look-dev alternative leaf dapple (rig_leaf_dapple).
- CAMERA: locked, 75 mm lens, 57° down, 0.37 m, f/11.

TIMELINE / CHOREOGRAPHY (30 fps, frames 1-300)
- f1: brass flower cutter already descending onto the sand puck [sound: cutter_glide]
- f6: blades bite into the sand [sound: sand_cut]
- f17: cutter seats on the brass iris: eight cuts [sound: cutter_seat]
- f24: cutter lifts away, seams visible [sound: cutter_lift]
- f54: iris sectors crack the wedges apart, first glimpse of colour [sound: bloom_crack]
- f86: full bloom, wedges slide 19 mm outward [sound: bloom_open]
- f112: PAYOFF: eight petals open, terracotta and sage rings on every cut face; hold 1.3 s [sound: bloom_settle]
- f152: RESET beat: the iris slides home and the wedges close [sound: close_glide]
- f194: wedges meet [sound: close_meet]
- f222: brass bell mould comes down and presses [sound: bell_press]
- f240: bell lifts off a fresh uncut puck [sound: bell_release]
- f280: cutter comes back into frame for the next cut [sound: cutter_glide]
- LOOP: reverse-state (the bell re-forms what the cutter divided); the uncut/cut swap happens only while the cutter or the bell fully covers the seams (asserted in build.py); all motion is periodic, frame N+1 == frame 1 (max_loop_error 0); verified with loop_verify.py images.

TECHNICAL PLAN
- Format 2.2 kinetic sand cutting (with an original bloom twist), cost tier T1 (rigid keyed wedges, opaque materials); forecast 10-14 s/frame, to confirm with the render_kit benchmark on the PC.
- No handlers or drivers; events.json lists cut, seat, lift, bloom, close, press and release.

LOOK DEVELOPMENT, PERFORMANCE AND AUDIO
- Quarter-res sheet under window + bounce and leaf dapple; half-res f135 through the photoreal gate (1-20) with contrast measured on the render; phone check: 5 mm colour bands = 31 px at 1080.
- Audio: sand_cut slice at -18 dB, cutter seat thud, lift pop, bloom press and glide, payoff thud, bell press at -11 dB, release pop. Nothing bright.

RENDER / DELIVERY
- 1080x1920, 30 fps, 300 frames, Cycles, denoised every frame, factory encoder.

AVOID
- Visible seams on the uncut puck (swap only under cover); straight ruler-line bands (wobble added); a washed-out pink field (darkened to plum).

DEFINITION OF DONE
- BUILD_OK; gate PASS at half-res; loop_verify PASS; precheck PASS; AUDIO_OK. Creative rating is the user's.
```
