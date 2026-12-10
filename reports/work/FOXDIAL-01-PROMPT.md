# FOXDIAL-01 — Fox Marquetry Dial (V29.1 production spec, built as jobs/FOXDIAL-01)

```text
CARRIED-FORWARD LEARNING
- GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3, payoff 2; "Looks CGI", "Boring", "Loop jumps", "Bad sound"): pieces flew in unsupported over a glowing light box, the reset was a 0.5 s burst right after a light drop (it read as a cut), and the sound was glass tings under a celesta/crotales bed. Here: nothing moves without a visible physical cause, every reset is a slow mechanical move of 1 s or more with no sudden light change, and the sound is wooden ticks and knocks with kalimba notes (DIALSPIN-01 sound 9, TRUCHET-01 "Great sound").
- DIALSPIN-01 6/10 (motion 9, sound 9, payoff 2): keep its mechanism and sound; the payoff must be one big picture.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Perfect loop"): scanned woods, soft light, nothing exotic.
- MIURA-01 4/10 ("not realistic"): every change has a tool or mechanism you can see.
- Audience (analytics.json, 2026-12-10): THROW-01 5,109 TikTok views vs 180-591 for the rest; most viewers leave at 0:01, so frame 1 is the busiest moment of the loop.
- Brand is a crafted maker's mark (holly inlay / engraved), never glowing, never a plaque. Original designs.

OBJECTIVE
A round walnut-based dial holds a centre disc and five concentric rings on charcoal felt inside a brass rim. Together they carry one picture: a low-poly fox head in cherry and teak facets with maple cheeks and walnut ears, eyes and nose on a walnut field, every facet edged in holly stringing. It opens with all six parts spinning in alternating directions, the fox shredded. From the outside in, each ring slows and seats with a wooden click and a climbing kalimba note, until the centre seats and the fox is whole (payoff). Then the rings ease back into their spin. 8 s seamless loop (the 7-8 s completion test), 240 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- DIAL: centre disc 26 mm, five rings 14 mm wide, 0.7 mm gaps, 8 mm thick; brass rim 3 mm; fox fills 86 % of the 173 mm dial.
- WOODS: white_maple_veneer, cherry_veneer, black_walnut_veneer_01, teak_veneer scans; each part cut from a different patch; holly stringing 0.4 mm on every facet edge.
- SET: slate-blue leather desk (fabric_leather_02 scan, TRUCHET-01), colours fox teak #D98A30, cherry #93401F, maple #EFDDBE, desk #142236.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the walnut base's front margin via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #C78D73 vs background #3F4856: split-complementary/triadic (146°), luminance 3.29:1, chroma 0.08/0.026 → PASS (luminance-carried)
- Measured (half-res f140): fox vs desk 3.29:1 PASS; vs walnut base 5.54:1 PASS.
- LIGHT: window + bounce card (rig_window_bounce, TRUCHET-01 recipe), soft front key, warm rim. Camera locked, 75 mm, 72 deg down, f/16.

TIMELINE (30 fps)
- f1: opens mid-spin: all six rings spinning, the fox shredded [sound: spin_whirr]
- f16: the outer ring begins to slow [sound: spin_whirr]
- f34: ring 1 seats, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f50: ring 2 seats, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f66: ring 3 seats, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f82: ring 4 seats, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f98: ring 5 seats, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f114: ring 6 seats, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f124: PAYOFF: the whole fox, chime; payoff hold 1.2 s [sound: fox_chime]
- f162: RESET beat: the rings ease back into their spin one after another [sound: spin_up]
- f192: the centre disc spins up last [sound: spin_up]
- f213: all six spinning again [sound: spin_whirr]
- LOOP: cyclic program: every ring turns whole revolutions per loop (picture and grain repeat), speed continuous across the seam; frame N+1 == frame 1 (loop_verify images mean_abs 4e-6; satlib.max_loop_error < 1e-6).

TECHNICAL PLAN
- T1: rigid keyframes only (6 rings); the picture is an index map rasterised at build time and packed in the blend; Cycles, denoised; sounds.json from the V29 library (DIALSPIN-01 recipe), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
