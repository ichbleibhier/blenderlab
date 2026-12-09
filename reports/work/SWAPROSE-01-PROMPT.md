# SWAPROSE-01 — Compass Rose Swap (V29.1 production spec, built as jobs/SWAPROSE-01)

```text
CARRIED-FORWARD LEARNING
- TRUCHET-01 8/10 (photoreal 8, "Love the materials", "Great lighting", "Great sound", "Perfect loop"): real veneers, holly stringing, slate-blue leather desk, wooden clicks under climbing notes.
- DIALSPIN-01 6/10, payoff 2, satisfying 4 (motion 9, sound 9): lining up a pattern was too subtle. Here the payoff is one big picture - an eight-point compass rose in a walnut ring across the whole board - plainly broken until the last pair lands.
- Audience data: viewers leave at 0:01, so frame 1 is mid-burst (the finished rose breaking up: a glimpse of the payoff and big motion at 0:00).
- Different motion from SUNBURST-01: tiles trade places in arcs over each other instead of turning on pins. Nothing deforms. Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A walnut tray lined with charcoal felt holds 24 square tiles (4 x 6) that together carry one picture: an eight-point compass rose (long points teak and walnut, short points cherry and walnut, holly stringing) inside a walnut ring on a pale maple field. Each tile stores its home position, so its piece of the picture travels with it. The video opens as seven pairs lift and swap out of place and the picture breaks. Then one pair at a time lifts, arcs over each other and drops into the other's slot with a double wooden click and a climbing glockenspiel note, until the rose is whole (payoff). 8 s seamless loop (the 7-8 s completion test), 240 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- TILES: 40 mm squares, 8 mm thick, 0.9 mm gaps; rose centre 30 mm, long points 78 mm, short points 54 mm, ring at 81 mm.
- TRAY: oiled walnut (black_walnut_veneer_01 scan, tint #2E1A0F), charcoal felt bed.
- SET: slate-blue leather desk (fabric_leather_02 scan, #142236) fills the frame.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the tray's front rim via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #D6BBA6 vs background #101924: complementary (166°), luminance 9.71:1, chroma 0.042/0.026 → PASS (luminance-carried)
- Measured (half-res f195): tile field #D6BBA6 vs walnut rim #101924 9.71:1 PASS; vs desk #49515D 4.4:1 PASS.
- LIGHT: window + bounce card (rig_window_bounce, TRUCHET-01 recipe), soft front key, front fill, warm rim. Camera locked, 75 mm, 70 deg down, f/16.

TIMELINE (30 fps)
- f1: opens mid-burst, the rose breaking up [sound: cascade_click]
- f23: the last swapped pair lands scrambled [sound: cascade_click]
- f31: first wrong pair lifts [sound: tile_lift]
- f52: pair 1 lifts, arcs over each other and drops into place, double wooden click + glockenspiel note climbing [sound: tile_click + tile_note]
- f72: pair 2 lifts, arcs over each other and drops into place, double wooden click + glockenspiel note climbing [sound: tile_click + tile_note]
- f92: pair 3 lifts, arcs over each other and drops into place, double wooden click + glockenspiel note climbing [sound: tile_click + tile_note]
- f112: pair 4 lifts, arcs over each other and drops into place, double wooden click + glockenspiel note climbing [sound: tile_click + tile_note]
- f132: pair 5 lifts, arcs over each other and drops into place, double wooden click + glockenspiel note climbing [sound: tile_click + tile_note]
- f152: pair 6 lifts, arcs over each other and drops into place, double wooden click + glockenspiel note climbing [sound: tile_click + tile_note]
- f172: pair 7 lifts, arcs over each other and drops into place, double wooden click + glockenspiel note climbing [sound: tile_click + tile_note]
- f182: PAYOFF: one unbroken compass rose, chime; payoff hold 1.1 s [sound: rose_chime]
- f215: RESET beat: a soft sweep starts the staggered swap-out [sound: wave_start]
- LOOP: cyclic program: every swapped tile makes one out-and-back round trip per loop; frame N+1 == frame 1, verified with loop_verify (images, mean_abs 0.0).

TECHNICAL PLAN
- T1: rigid keyframes only (24 pivots), no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, semitones), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
