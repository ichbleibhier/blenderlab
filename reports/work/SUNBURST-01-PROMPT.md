# SUNBURST-01 — Sunburst Marquetry (V29.1 production spec, built as jobs/SUNBURST-01)

```text
CARRIED-FORWARD LEARNING
- TRUCHET-01 8/10 (photoreal 8, "Love the materials", "Great lighting", "Great sound", "Perfect loop"): the same pop-up quarter-turn tiles, real veneers, holly stringing, slate-blue leather desk, wooden clicks under climbing notes.
- DIALSPIN-01 6/10, payoff 2, satisfying 4 (motion 9, sound 9): lining up a pattern was too subtle. Here the payoff is one big picture - a parquetry sunburst across the whole board - that is plainly broken until the last tile turns.
- Audience data: viewers leave at 0:01, so frame 1 is mid-cascade (the finished sunburst spinning apart: a glimpse of the payoff and big motion at 0:00).
- POPFLIP-01 / MIURA-01: no plain block surfaces, nothing deforms. Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A walnut tray lined with charcoal felt holds 24 square tiles (4 x 6) that together carry one picture: a parquetry sunburst of 24 rays of pale maple and dark walnut around a cherry medallion, with holly stringing. The video opens as a diagonal cascade spins fourteen tiles three quarters around and the picture breaks. Then one by one each wrong tile pops up 11 mm on its brass pin, turns a quarter and drops back with a wooden click and a climbing kalimba note, until the rays run unbroken: the sunburst (payoff). 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- TILES: 40 mm squares, 8 mm thick, 0.9 mm gaps; the picture is defined in board space (tile position + tile-local coordinates), so every tile carries its true piece and turns with it; medallion 56 mm.
- TRAY: oiled walnut (black_walnut_veneer_01 scan, tint #2E1A0F) 204 x 285 x 22 mm, charcoal felt bed.
- SET: slate-blue leather desk (fabric_leather_02 scan, #142236) fills the frame.
- Brand: "satisfy.exe" maker's mark, 5 mm refined serif, holly inlay set 0.5 mm flush into the tray's front rim via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #E9D3B0 vs background #0B0A0C: split-complementary/triadic (131°), luminance 13.56:1, chroma 0.052/0.005 → PASS (luminance-carried). Measured (half-res f245): tile field vs felt and walnut rim 6.35:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce, TRUCHET-01 recipe), soft front key, front fill, warm rim. Camera locked, 75 mm, 70 deg down, f/16.

TIMELINE (30 fps)
- f1: opens mid-cascade, the sunburst spinning apart [sound: cascade_click]
- f23: the last tiles land scrambled [sound: cascade_click]
- f45: first wrong tile pops up [sound: tile_turn]
- f62: tile 1 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f75: tile 2 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f88: tile 3 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f101: tile 4 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f114: tile 5 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f127: tile 6 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f140: tile 7 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f153: tile 8 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f166: tile 9 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f179: tile 10 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f192: tile 11 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f205: tile 12 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f218: tile 13 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f231: tile 14 turns into place, wooden click + kalimba note climbing [sound: tile_click + tile_note]
- f241: PAYOFF: one unbroken sunburst, chime; payoff hold 1.2 s [sound: sun_chime]
- f276: RESET beat: a soft sweep starts the diagonal cascade [sound: wave_start]
- LOOP: cyclic program + rotation symmetry: every wrong tile turns exactly 360 deg per loop (90 solve + 270 cascade spin); frame N+1 == frame 1, verified with loop_verify (images) and satlib.max_loop_error < 1e-9.

TECHNICAL PLAN
- T1: rigid keyframes only (24 pivots), no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, semitones, _mix room 0.12), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
