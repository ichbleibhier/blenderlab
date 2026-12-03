# POPFLIP-01 — Rainbow Pop-It Flip (V29 production spec, built as jobs/POPFLIP-01)

```text
CARRIED-FORWARD LEARNING
- POPBOX-01 9/10 (sound 9) and POPRING-01 9/10, DOMES-01 8/10 "Want more like this": the pop-it family again, with music-box notes per row, and a new mechanic: flipping the pop-it over, which every owner does.
- POPBOX-01 note "background didn't really match everything ... like it didn't fill the scene": no exposed colour wall; the camera looks down at 72 deg so the walnut block and the teal leather desk fill the frame.
- SPIRALRUN-01 loop 2, "Looks CGI", photoreal 3, lighting 3: no mirror-polished metal, no hidden teleport. The loop is the pop-it's real physics, shown on screen; SANDTABLE-01's window + bounce card light (lighting 9).
- VORTEX-01 "too fast": one row every ~9 frames (0.3 s), the pin slows over the sheet. Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A rainbow silicone pop-it (7 colour columns x 6 rows, 42 domes) is pinned at its middle across a deep well in a solid walnut block. A walnut rolling pin rolls across the block and presses every row through with a soft pop; it parks, and the frame flips over on its brass pins and lands with a wooden thunk: the other side is a fresh sheet of raised domes. The pin rolls back and pops every row again; the frame flips home and the sheet is exactly as it started. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- SHEET: 171 x 149 mm, 7.8 mm thick, domes 16.4 mm wide on a 22.5 mm pitch, 6.8 mm proud of either face; colours #D9434A #EC8436 #EFC443 #58AE5E #34A3B4 #4777CF #8A5EC2, SSS silicone; thin walnut frame 12 mm.
- BLOCK: oiled walnut (black_walnut_veneer_01 scan, tint #2E1C11), 263 x 307 x 119 mm with a felt-lined well; brass pivot pins and stop pegs; walnut rolling pin 32 mm with brass ferrules and turned handles.
- SET: teal-dyed leather desk (fabric_leather_02 scan, #072429) fills the background.
- Brand: "satisfy.exe" maker's mark, 6 mm refined serif, holly inlay set 0.5 mm flush into the block's top front margin via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #D9434A vs background #2E1C11: analogous (30°), luminance 3.76:1, chroma 0.186/0.035 → PASS (luminance-carried). Measured (half-res f128): every colour column vs the frame and well gap 3.2-4.3:1, sheet vs block 3.45:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce, SANDTABLE-01 recipe), soft front key, front fill, warm rim. Camera locked, 75 mm, 72 deg down, f/16.

TIMELINE (30 fps)
- f1: rolling pin already rolling onto the sheet [sound: pin_roll]
- f7: row 1 pressed through, 7 soft pops + a music-box note climbing [sound: dome_pop + row_note]
- f16: row 2 pressed through, 7 soft pops + a music-box note climbing [sound: dome_pop + row_note]
- f26: row 3 pressed through, 7 soft pops + a music-box note climbing [sound: dome_pop + row_note]
- f35: row 4 pressed through, 7 soft pops + a music-box note climbing [sound: dome_pop + row_note]
- f45: row 5 pressed through, 7 soft pops + a music-box note climbing [sound: dome_pop + row_note]
- f54: row 6 pressed through, 7 soft pops + a music-box note climbing [sound: dome_pop + row_note]
- f80: pin parked; frame swings over on its pins [sound: flip_swing]
- f114: frame lands, soft wooden thunk [sound: flip_land]
- f118: PAYOFF: a fresh sheet of raised rainbow domes, music-box chime; payoff hold 1.3 s [sound: fresh_chime]
- f157: pin rolling back, row 6 popped again [sound: dome_pop + row_note]
- f166: pin rolling back, row 5 popped again [sound: dome_pop + row_note]
- f176: pin rolling back, row 4 popped again [sound: dome_pop + row_note]
- f185: pin rolling back, row 3 popped again [sound: dome_pop + row_note]
- f195: pin rolling back, row 2 popped again [sound: dome_pop + row_note]
- f204: pin rolling back, row 1 popped again [sound: dome_pop + row_note]
- f230: frame swings back [sound: flip_swing]
- f264: RESET beat: frame settles home, soft box-lid close [sound: reset_land]
- LOOP: reverse-state + rotation symmetry: two passes and two 180 deg flips; the membrane is mirror-symmetric, so frame N+1 == frame 1, verified with loop_verify (images mean_abs 0.0) and satlib.max_loop_error < 1e-9.

TECHNICAL PLAN
- T1: 42 dome shape keys + keyed frame and pin; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, _mix room 0.10), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
