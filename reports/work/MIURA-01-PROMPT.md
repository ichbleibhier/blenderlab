# MIURA-01 — Miura-ori Fold Press (V29 production spec, built as jobs/MIURA-01)

```text
CARRIED-FORWARD LEARNING
- "Looks CGI" x4 (SPIRALRUN-01 photoreal 3): paper, oiled walnut and satin brass rods only; the fold is exact rigid origami, so nothing bends that real paper could not.
- SPIRALRUN-01 loop 2 and CANESLICE-01 "Loop jumps": no conveyor, no hidden swap; the sheet visibly springs open and the next fold starts from where it lies.
- POPBOX-01 "didn't fill the scene": the press fills the frame on a deep green leather desk; camera looks along the fold axis so the press is tall in the portrait frame.
- VORTEX-01 "too fast" / SANDTABLE-01 motion 4: one detent per second, each readable; tactile 4 (creasing paper). Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A sheet of heavy coral paper, pre-creased in the Miura-ori map fold (16 x 10 facets), is clipped between a fixed walnut bar and a walnut bar sliding on two brass guide rods. The bar steps in seven detents; with each step the whole sheet folds further along its zig-zag creases in both directions at once, with a paper whisper and a wooden tock rising in pitch. Compact, a brass hook latches the bar with a soft box-lid thunk and a small bell rings. The hook lifts, the sheet springs open with a papery riffle and settles almost flat. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- PAPER: coral #EA8566 heavy paper, 0.35 mm, fibre bump + slight translucency; facets 11.5 x 13.5 mm at 62 deg; flat 170 x 133 mm, folded 81 x 72 x 11 mm.
- PRESS: oiled walnut (black_walnut_veneer_01 scan, tint #2E1A0F) base, bars 16 x 20 mm, charcoal felt bed, brass guide rods 4.8 mm and latch hook.
- SET: deep green leather desk (fabric_leather_02 scan, #12261A) fills the frame.
- Brand: "satisfy.exe" maker's mark, 5 mm refined serif, holly inlay set 0.5 mm flush into the base's near margin via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #E27A5C vs background #2E1A0F: analogous (12°), luminance 5.64:1, chroma 0.136/0.037 → PASS (luminance-carried). Measured (half-res f160): folded block vs felt bed 3.25:1, vs walnut 3.16:1; flat sheet vs base 3.77:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce) raking across the creases, soft front key, front fill, warm rim. Camera locked, 75 mm, 56 deg down, f/14.

TIMELINE (30 fps)
- f1: slider bar already moving, the sheet starts folding [sound: fold_slide]
- f23: detent 1, the sheet folds a notch further (paper whisper, wooden tock rising) [sound: fold_slide + detent]
- f53: detent 2, the sheet folds a notch further (paper whisper, wooden tock rising) [sound: fold_slide + detent]
- f83: detent 3, the sheet folds a notch further (paper whisper, wooden tock rising) [sound: fold_slide + detent]
- f113: detent 4, the sheet folds a notch further (paper whisper, wooden tock rising) [sound: fold_slide + detent]
- f143: detent 5, the sheet folds a notch further (paper whisper, wooden tock rising) [sound: fold_slide + detent]
- f173: detent 6, the sheet folds a notch further (paper whisper, wooden tock rising) [sound: fold_slide + detent]
- f203: detent 7, the sheet folds a notch further (paper whisper, wooden tock rising) [sound: fold_slide + detent]
- f206: brass hook latches the bar, soft box-lid thunk [sound: latch]
- f216: PAYOFF: a crisp compact chevron block, small bell; payoff hold 1.1 s [sound: block_chime]
- f251: RESET beat: hook lifts, the sheet springs open with a papery riffle [sound: spring_open]
- f261: paper flutters and lies down [sound: paper_settle]
- f279: last flutter settles [sound: paper_settle]
- LOOP: cyclic program with a spring-open reset (fast) against a stepped fold (slow): frame N+1 == frame 1, verified with loop_verify (images mean_abs 0.0, pc2 max 0.0 m) and satlib.max_loop_error < 1e-9.

TECHNICAL PLAN
- T1: rigid-origami sheet as a point cache (187 points x 301 samples, 0.7 MB) before solidify; keyed slider and hook; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, _mix room 0.12), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
