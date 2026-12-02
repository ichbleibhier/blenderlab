# CANESLICE-01 — Millefiori Cane Slicer (V28 production spec, built as jobs/CANESLICE-01)

```text
CARRIED-FORWARD LEARNING
- STRATA-01 8/10 (clay + slice reveal, "love the materials") and DOMES-01 8/10 ("Want more like this", pattern payoff): a soft clay object sliced to reveal a hidden pattern, repeated.
- ROSETTE/FERRO "Looks CGI", SORTER "Weird object": a recognisable craft object (a polymer-clay cane on a lever slicer) on real oiled walnut (Poly Haven black_walnut_veneer_01) and a felt belt (velour_velvet scan, dyed navy); hand-made wobble in every outline, blade-drag marks on the cut faces.
- THREAD-01 sound 1: soft clay sounds only (slice hiss, low thud on landing), no metal clicks. Brand is a small inlaid maker's mark, never glowing text.
- VORTEX-01 "too fast": one slice every 1.13 s; payoff held 1.5 s.

OBJECTIVE
A steel blade on a walnut lever slices 4.2 mm coins off a mint polymer-clay millefiori cane; each coin tips forward onto a navy felt belt and lands face up showing a marigold flower; the belt steps the row toward the camera; after five slices the row is held, then the belt carries it away. 10 s seamless loop, 300 frames, 1080x1920, 30 fps. Original design.

VISUAL DESIGN / BRAND
- CANE: 36 mm diameter mint #86CDB2 skin; six marigold #EE9F2F petals 12.8 x 7.0 mm with 0.8 mm cream #F1E8D6 outlines, plum #5A2348 centre 8.0 mm; outlines wobble 0.3 mm, cane squashed 3 %.
- SLICER: 125 mm steel blade 0.7 mm thick on a walnut lever, brass hub and post; brass guide collar 45 mm.
- SET: oiled walnut deck; navy felt belt #1C2B48, 86 mm wide, with brass guides.
- Brand: "satisfy.exe" maker's mark, 5 mm refined serif, holly inlay set 0.5 mm into the walnut deck via satlib engrave_brand; no glow, no plaque.
- PALETTE CHECK: hero #86CDB2 vs background #1C2B48: adjacent contrast (94°), luminance 7.65:1, chroma 0.082/0.057 → PASS (luminance-carried). Measured (half-res f190): slices vs felt 6.11:1, cane vs walnut 4.04:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce, back-left window), front fill, warm rim. Camera locked, 75 mm, 55 deg down, f/11.

TIMELINE (30 fps)
- f1: blade already coming down on the cane [sound: blade_slice]
- f19: slice 1 lands face up [sound: slice_land]
- f38: slice 2 cut [sound: blade_slice]
- f53: slice 2 lands [sound: slice_land]
- f87: slice 3 lands [sound: slice_land]
- f121: slice 4 lands [sound: slice_land]
- f155: slice 5 lands [sound: slice_land]
- f172: PAYOFF: row of five flowers + the cane's cut end; hold 1.5 s [sound: row_complete]
- f218: RESET beat: the belt carries the row away [sound: belt_run]
- f245: the last slices leave the frame [sound: belt_run]
- f272: cane slides 4 mm forward under the blade [sound: cane_push]
- LOOP: conveyor / modulo (the uniform cane slides back one slice at each cut under the blade); frame N+1 == frame 1, verified with loop_verify.py images and satlib.max_loop_error.

TECHNICAL PLAN
- T1: rigid keyed cane, slices, lever and belt; no deformation, no caches; Cycles, denoised; benchmark on the factory PC (render_kit benchmark).
```
