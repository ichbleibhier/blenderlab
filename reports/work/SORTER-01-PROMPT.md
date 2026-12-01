# SORTER-01 — production spec (V28 template; built as jobs/SORTER-01)

```text
ENVIRONMENT (my PC, factory route)
- Built in the cloud, rendered by RUN_FACTORY.bat on: RTX 3060 12 GB, Ryzen 5 5600X, 32 GB, Windows, Blender C:\blender\blender.exe 4.2.1 LTS.
- Built with tools/satlib.py and tested on bpy 4.2.0. Never post, buy, or install anything new.

CARRIED-FORWARD LEARNING
- GALTON/FLIPTILE/GIMBAL rejected on sight: warm metals now sit on a royal-blue colour field (4.41:1 planned, 2.18:1 hue-carried measured), every coin is a seat-and-clink you can feel, the mark is a small gilt engraving, never a plaque.
- VORTEX-01 "too fast": coins slide at 165 mm/s, 27.5 mm apart; each drop and landing is its own readable event.
- THROW-01 "too harsh": clinks are capped (max 2 per 100 ms) at -15 to -17 dB, ticks at -27 dB, one band per metal.
- Glass tubes were tried in look-dev and read as murky liquid: open brass cages keep every coin visible.

OBJECTIVE
Copper, brass and nickel coins slide one by one along a polished brass ramp with three holes of increasing size; each coin rides over the holes that are too small and drops through the one that fits into its own open brass column. The three columns rise together and the last coin of each lands flush with its rim (payoff). A brass gate slides out, all three columns drop through the bores into the base, the gate locks and the next coins are already on the ramp: 10 s seamless loop, 300 frames, original design.

VISUAL DESIGN / BRAND
- Brand: "satisfy.exe" engraved with dark fill into the front face of the white marble base, 4.8 mm cap height, 0.5 mm deep, refined serif (satlib engrave_brand, style engraved); never glowing, never a plaque.
- COINS: 36 lathe-profile coins 4 mm thick with raised rims: copper 18 mm, brass 22 mm, nickel 26 mm diameter, 12 of each, shuffled (seeded) with a nickel coin last.
- RAMP: polished brass plate 260 x 34 x 2 mm with holes 19.2 / 23.2 / 27.2 mm, walnut side rails 4.5 mm tall, brass posts; runs out of frame left.
- COLUMNS: four 2.2 mm brass rods per column plus rim and foot rings, 48 mm tall, on 40 mm centres.
- BASE: white marble 170 x 62 x 28 mm with three bores into drop shafts, on a 10 mm walnut plinth; a brushed brass gate plate runs in a slot 2 mm under the marble top and slides 42 mm out the back.
- SET: royal-blue seamless sweep (#0A36A8 plaster tint; renders as about #344070 under warm light), music_hall_01 HDRI for reflections only.
- PALETTE: hero brass #C9A45C (with copper #B8693A and nickel #C4C8CC), background field #1E3A8A, accent copper #B8693A.
- PALETTE CHECK: hero #C9A45C vs background #1E3A8A: complementary (177°), luminance 4.41:1, chroma 0.101/0.138 → PASS (luminance-carried)
- LIGHT: gallery spot (rig_gallery_spot, two 30° spots 30 W and 21 W crossing from 24° elevation so they reach under the ramp) + warm rim 5 W; look-dev alternative single spotlight (rig_theatre_spot).
- CAMERA: locked, 70 mm lens, 40° down, 0.31 m, f/10.

TIMELINE / CHOREOGRAPHY (30 fps, frames 1-300)
- f1: coins already sliding along the brass ramp toward the holes [sound: coin_slide]
- f19: first coin finds its hole and drops [sound: coin_drop]
- f29: first clink, the brass column starts [sound: land_brass]
- f41: a big nickel coin rides over two smaller holes and drops in the last one [sound: land_nickel]
- f76: copper column rising [sound: land_copper]
- f108: three columns climbing side by side [sound: land_copper]
- f144: columns two-thirds full [sound: land_brass]
- f173: brass column lands flush with its rim [sound: land_brass]
- f199: last nickel coin seats flush [sound: land_nickel]
- f202: PAYOFF: all three columns flush with their brass rims; hold 1.5 s [sound: columns_full]
- f249: RESET beat: the brass gate slides out under the columns [sound: gate_slide]
- f258: all three columns drop into the base [sound: columns_drop]
- f276: gate slides back and locks; the next coins are already on the ramp [sound: gate_lock]
- LOOP: conveyor / hand-off: every coin's position is a periodic function of time (coins 0-2 enter before the loop point), so frame N+1 == frame 1 (satlib max_loop_error 0 over all 36 coins); verified with loop_verify.py images; no point caches.

TECHNICAL PLAN
- Format 5.1 shape through the hole (sorting), cost tier T1 (rigid keyed transforms, opaque metals); forecast 10-14 s/frame, to confirm with the render_kit benchmark on the PC.
- Ramp collision check in build.py: consecutive coins never overlap on the ramp; every coin lands at least 45 frames before the gate opens.
- Coins: constant ramp speed, 2-frame tip into the hole, 6 mm/frame air-cushioned fall, 3° settling wobble that decays in 8 frames; columns drop under gravity (9.81 m/s²).

LOOK DEVELOPMENT, PERFORMANCE AND AUDIO
- Quarter-res sheet under gallery spot and single spotlight; half-res f215 through the photoreal gate (1-20) with contrast measured on the render; phone check: 4 mm coin edges = 23 px at 1080.
- Audio: one clink band per metal (land_copper / land_brass / land_nickel), soft hole ticks, low pops on drops, a thud for the payoff and a deeper thud for the column drop, glides for the gate. Nothing harsh.

RENDER / DELIVERY
- 1080x1920, 30 fps, 300 frames, Cycles, denoised every frame, factory encoder.

AVOID
- Glass tubes (murky); a walnut-dominated frame (brown-on-brown); a black gate plate reading as a void; coins overlapping on the ramp; any coin still moving when the gate opens.

DEFINITION OF DONE
- BUILD_OK; gate PASS at half-res; loop_verify PASS; precheck PASS; AUDIO_OK. Creative rating is the user's.
```
