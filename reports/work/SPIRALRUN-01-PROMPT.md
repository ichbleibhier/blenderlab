# SPIRALRUN-01 — Rainbow Marble Spiral (V29 production spec, built as jobs/SPIRALRUN-01)

```text
CARRIED-FORWARD LEARNING
- ROSETTE-01 / FERRO-01 2/10 "Looks CGI", SORTER-01 "Weird object": a familiar desk toy (brass marble spiral run), real materials (brushed brass, ebonised walnut scan, glass marbles with opal cores, polished granite).
- POPRING-01 "materials didn't clash well" was praised: brass + dark walnut + one rainbow accent row, nothing else coloured.
- THREAD-01 sound 1/10: glass clinks are bottle-clink takes at -20 dB pitched down, rolling is soft dice-on-felt takes; no metal clicks.
- CANESLICE-01 "Loop jumps": loop verified numerically. Brand is a crafted holly inlay, never glowing. Original design.

OBJECTIVE
Seven glass marbles (red to violet) leave a port at the top of a brass column one every 22 frames, roll down three turns of a brushed-brass spiral and click one by one into a row on the straight brass tray, each click a step higher in pitch; the full rainbow row is held; then the end stop flips down, the marbles roll off into the base and the stop swings back. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- MARBLES: 21 mm glass (transmission 0.92) with an opal core at 48 % radius, seven rainbow colours.
- TRACK: 3-turn helix, radius 68 mm, from 262 mm down to 34 mm round a 32 mm brass column, then a 160 mm straight tray.
- BASE: ebonised walnut (black_walnut_veneer_01 scan, tint #0A0705) 270 x 170 x 20 mm on polished granite; field #0A2350.
- Brand: "satisfy.exe" maker's mark, holly inlay set 0.5 mm into the walnut base via satlib engrave_brand, refined serif; no glow, no plaque.
- PALETTE CHECK: hero #D2AA58 vs background #0A2350: complementary (178°), luminance 7.03:1, chroma 0.111/0.088 → PASS (luminance-carried). Measured (half-res f236): column vs field 2.87:1 hue-carried PASS, coils vs field 1.6-2.0:1 hue-carried PASS, tray rail vs base 4.81:1 PASS, marbles vs base 3.18-5.2:1 PASS.
- LIGHT: window + bounce card (rig_window_bounce), HDRI studio_small_09 at 0.55, two tall strips and a low bar for brass highlights, cool rim; all hidden from glossy where the granite mirrored them. Camera locked, 16 deg elevation.

TIMELINE (30 fps)
- f1: first marble already rolling out of the column port [sound: port_release + marble_roll]
- f23: marble 2 released, rolling down the spiral [sound: port_release]
- f45: marble 3 released, rolling down the spiral [sound: port_release]
- f67: marble 4 released, rolling down the spiral [sound: port_release]
- f87: marble 1 clicks into the row, pitch climbing [sound: marble_click]
- f107: marble 2 clicks into the row, pitch climbing [sound: marble_click]
- f128: marble 3 clicks into the row, pitch climbing [sound: marble_click]
- f148: marble 4 clicks into the row, pitch climbing [sound: marble_click]
- f168: marble 5 clicks into the row, pitch climbing [sound: marble_click]
- f188: marble 6 clicks into the row, pitch climbing [sound: marble_click]
- f208: marble 7 clicks into the row, pitch climbing [sound: marble_click]
- f224: PAYOFF: after a 0.4 s hush, the full rainbow row, small-bell chime; payoff hold 1.1 s [sound: row_chime]
- f257: RESET beat: end stop flips down [sound: gate_flip, row_roll]
- f266: marbles roll off into the drop hole [sound: marble_drop]
- f288: end stop swings back up [sound: gate_reset]
- LOOP: conveyor hand-off (marbles drop into the base and re-emerge from the column port); frame N+1 == frame 1, verified with loop_verify (images mean_abs 0.0) and satlib.max_loop_error < 1e-9.

TECHNICAL PLAN
- T1: rigid keyframes only (arc-length path), no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, semitones, layers, sequence, _mix room 0.10), make_audio (-17.7 LUFS, limiter-capped); benchmark on the factory PC (render_kit benchmark).
```
