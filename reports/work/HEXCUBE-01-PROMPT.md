# HEXCUBE-01 — Tumbling Blocks Marquetry (V29.1 production spec, built as jobs/HEXCUBE-01)

```text
CARRIED-FORWARD LEARNING
- TRUCHET-01 8/10 (photoreal 8, "Love the materials", "Great lighting", "Perfect loop"): the same real-veneer marquetry, pivot-pin mechanism and window + bounce light, with a new pattern and a 120-degree mechanic.
- POPFLIP-01 5/10 "The wood doesn't look real at all" (a plain walnut block, flat light): every visible wood here is a scan, each tile cut from a different part of the veneer; the tiles sit on charcoal felt.
- Audience data (TikTok, 2026-12-03): most viewers leave at 0:01, so frame 1 is the most active moment (a cascade of spinning tiles); 8 s length to test completion against 10 s.
- MIURA-01 4/10 "not realistic": rigid parts only, nothing deforms. Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A dark walnut tray lined with charcoal felt holds 35 hexagonal marquetry tiles. Each tile is three rhombi of real veneer (pale maple, red cherry, dark walnut) split by holly stringing, so it reads as a small cube. The video opens mid-cascade, tiles spinning on brass pins. Then one by one fourteen wrong tiles pop up 11 mm, turn 120 deg and drop back with a wooden click and a climbing kalimba note, until every cube faces the same way: a perfect field of tumbling blocks. A diagonal double cascade then spins the same tiles twice more. 8 s seamless loop, 240 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- TILES: pointy-top hexes, 40 mm across the points, 8 mm thick; maple top rhombus, cherry left, walnut right, 0.7 mm holly stringing; 1.1 mm gaps.
- TRAY: oiled walnut (black_walnut_veneer_01 scan, tint #2E1A0F) 227 x 256 x 22 mm, charcoal felt bed 1.2 mm; brass pivot pins 4.2 mm.
- SET: deep teal leather desk (fabric_leather_02 scan, #0D2A2E) fills the frame.
- Brand: "satisfy.exe" maker's mark, 5 mm refined serif, holly inlay set 0.5 mm flush into the tray's front rim via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #E9D3B0 vs background #1B1A1E: split-complementary/triadic (142°), luminance 11.88:1, chroma 0.052/0.008 → PASS (luminance-carried). Measured (half-res f170): tile field vs felt 5.19-5.31:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce, TRUCHET-01 recipe), soft front key, front fill, warm rim. Camera locked, 75 mm, 70 deg down, f/16.

TIMELINE (30 fps)
- f1: opens mid-cascade, seven tiles already spinning on their pins [sound: cascade_click]
- f14: the cascade lands tile after tile [sound: cascade_click]
- f48: tile 1 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f56: tile 2 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f64: tile 3 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f72: tile 4 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f80: tile 5 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f88: tile 6 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f96: tile 7 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f104: tile 8 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f112: tile 9 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f120: tile 10 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f128: tile 11 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f136: tile 12 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f144: tile 13 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f152: tile 14 turns into line, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f162: PAYOFF after a 0.3 s breath: a perfect field of tumbling blocks, chime; payoff hold 1.1 s [sound: blocks_chime]
- f195: RESET beat: a soft sweep starts the diagonal wave [sound: wave_start]
- f215: double cascade, the blocks tumble apart [sound: cascade_click]
- LOOP: cyclic program + rotation symmetry: every wrong tile turns exactly 360 deg per loop (solve 120 + cascade 240), frame N+1 == frame 1, verified with loop_verify (images) and satlib.max_loop_error < 1e-9.

TECHNICAL PLAN
- T1: rigid keyframes only (35 pivots), no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, semitones, _mix room 0.12), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
