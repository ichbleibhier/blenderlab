# POPBOX-01 — Pop-It Music Box Heart (V29 production spec, built as jobs/POPBOX-01)

```text
CARRIED-FORWARD LEARNING
- DOMES-01 8/10 "Want more like this" and POPRING-01 9/10: same coral silicone dome engine, a new mechanic (each pop plays a note), recognisable pop-it object.
- THREAD-01 sound 1/10 and THROW-01 "too harsh": soft_material_ok silicone pops only, at -23 dB under music-box notes; no metal clicks.
- CANESLICE-01 "Loop jumps": loop verified numerically (frame 301 == frame 1, loop_verify mean_abs 0.0).
- SANDTABLE-01 "Too fast": one row every 22 frames (0.73 s), strikes 3 frames apart. Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A brass carriage with seven felt-tipped hammers steps row by row over a 7x7 coral silicone pop-it; each hammer that strikes pops its dome through and plays a music-box note (pentatonic C, D, E, G, A, C, D by column). Only the hammers over the heart strike, so after the seventh row the popped cups form an upright heart framed by the domes left standing. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- SHEET: coral silicone #E8735A, 49 domes on a 22.5 mm pitch, 16.4 mm wide, 7.4 mm tall up / 5.8 mm inverted, SSS silicone; brass tray 400 x 290 mm on polished granite.
- CARRIAGE: brass bar on low brass rails 10 mm above the sheet, seven 6 mm felt-tipped hammers.
- Brand: "satisfy.exe" maker's mark debossed 0.7 mm into the sheet's front margin via satlib engrave_brand, refined serif; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #E8735A vs background #1E4D3A: split-complementary/triadic (131°), luminance 3.23:1, chroma 0.151/0.061 → PASS (luminance-carried). Measured (half-res f192): sheet vs field 2.63:1 hue-carried PASS, vs tray 5.52:1 PASS.
- LIGHT: rig_window_bounce (low back window + bounce card), front fill, field light facing away, warm rim. Camera locked, 75 mm, 52 deg down, f/13.

TIMELINE (30 fps)
- f1: carriage already gliding in from the park [sound: carriage_return]
- f6: carriage seats on row 1 [sound: carriage_step]
- f13: row 1: hammers strike 3 frames apart, each pop a note [sound: hammer_note + dome_pop]
- f32: row 2: hammers strike 3 frames apart, each pop a note [sound: hammer_note + dome_pop]
- f54: row 3: hammers strike 3 frames apart, each pop a note [sound: hammer_note + dome_pop]
- f76: row 4: hammers strike 3 frames apart, each pop a note [sound: hammer_note + dome_pop]
- f101: row 5: hammers strike 3 frames apart, each pop a note [sound: hammer_note + dome_pop]
- f126: row 6: hammers strike 3 frames apart, each pop a note [sound: hammer_note + dome_pop]
- f151: row 7: hammers strike 3 frames apart, each pop a note [sound: hammer_note + dome_pop]
- f160: carriage glides off the far edge [sound: carriage_glide]
- f180: PAYOFF: after a 0.35 s breath, the heart of popped cups is revealed with a chime; payoff hold 1.1 s [sound: heart_chime]
- f213: RESET beat: cups spring back in a ripple from the centre, rising pentatonic pops [sound: dome_return]
- f236: carriage slides slowly home [sound: carriage_return]
- f268: carriage still gliding home [sound: carriage_return]
- LOOP: reverse-state ripple + carriage glide wraps past frame 300; frame N+1 == frame 1, verified with loop_verify (images mean_abs 0.0) and satlib.max_loop_error < 1e-9.

TECHNICAL PLAN
- T1: shape keys per dome + keyframes, SSS silicone; Cycles, denoised; sounds.json from the V29 library (lib: takes, semitones, layers, _mix room 0.10), make_audio to -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
