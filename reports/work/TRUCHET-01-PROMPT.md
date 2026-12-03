# TRUCHET-01 — Marquetry Truchet Turn (V29 production spec, built as jobs/TRUCHET-01)

```text
CARRIED-FORWARD LEARNING
- "Love the materials" x4, "Looks CGI" x4 (SPIRALRUN-01 photoreal 3, lighting 3): real scanned woods (white_maple_veneer, black_walnut_veneer_01), each tile cut from a different part of the veneer, oiled not lacquered; no polished metal beyond hairline brass stringing.
- Payoff is our weakest dimension (avg 3.9, PADLOCK-01 payoff 4 "Boring"): the payoff is a big, unmistakable pattern (a field of perfect rings) that fills the frame.
- SPIRALRUN-01 loop 2: no hidden teleport; every tile stays in view and only ever turns forward.
- POPBOX-01 "didn't fill the scene": the board fills the frame on a slate-blue leather desk. TILESLIDE-01 sound 8: rising tuned notes per seat. Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A dark oiled walnut board holds 24 maple marquetry tiles (4 x 6), each inlaid with a walnut Truchet ribbon (two quarter arcs) edged in brass stringing. Twelve tiles sit a quarter-turn wrong, so the ribbons meander. One by one each wrong tile pops up 11 mm on its brass pivot pin, turns 90 deg, and drops back into its pocket with a wooden click and a kalimba note, until the ribbons close into a perfect field of rings. Then a diagonal wave turns the same twelve tiles another quarter in a falling cascade of clicks. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- TILES: 40 mm maple squares, 8 mm thick, 0.9 mm gaps; walnut ribbon 5.8 mm wide, brass stringing 0.7 mm; per-tile veneer offset (no repeated grain).
- BOARD: oiled walnut (scan, tint #2E1A0F) 204 x 285 x 22 mm with a pocketed well; brass pivot pins 4.2 mm.
- SET: slate-blue leather desk (fabric_leather_02 scan, #142236) fills the frame.
- Brand: "satisfy.exe" maker's mark, 5 mm refined serif, holly inlay set 0.5 mm flush into the board's front margin via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #E9D3B0 vs background #2E1A0F: analogous (30°), luminance 11.34:1, chroma 0.052/0.037 → PASS (luminance-carried). Measured (half-res f160): tile field vs board 3.8:1, maple vs board 5.19:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce, SANDTABLE-01 recipe), soft front key, front fill, warm rim. Camera locked, 75 mm, 70 deg down, f/16.

TIMELINE (30 fps)
- f1: first wrong tile already rising off its pivot pin [sound: tile_turn]
- f17: tile 1 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f31: tile 2 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f45: tile 3 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f59: tile 4 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f73: tile 5 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f87: tile 6 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f101: tile 7 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f115: tile 8 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f129: tile 9 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f143: tile 10 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f157: tile 11 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f171: tile 12 drops into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f183: PAYOFF after a 0.4 s breath: a perfect field of rings, chime; payoff hold 1.1 s [sound: rings_chime]
- f217: RESET beat: a soft sweep starts the diagonal wave [sound: wave_start]
- f242: cascade: tiles turn another quarter, clicks falling in pitch [sound: cascade_click]
- f262: the rings unravel into a new meander [sound: cascade_click]
- f280: last tile of the wave drops in [sound: cascade_click]
- LOOP: rotation symmetry + cyclic program: each wrong tile turns 180 deg per loop and every tile is 180-deg symmetric, so frame N+1 == frame 1, verified with loop_verify (images mean_abs 0.0) and satlib.max_loop_error < 1e-9 on (sin 2a, cos 2a, lift).

TECHNICAL PLAN
- T1: rigid keyframes only (24 pivots), no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, semitones, _mix room 0.12), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
