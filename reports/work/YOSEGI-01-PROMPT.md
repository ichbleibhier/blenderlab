# YOSEGI-01 — Yosegi Secret Box (V29.1 production spec, built as jobs/YOSEGI-01)

```text
CARRIED-FORWARD LEARNING
- TRUCHET-01 8/10 (photoreal 8, "Love the materials", "Great sound"): real scanned veneers (maple, cherry, teak, walnut), precise rigid parts, wooden clicks, a slate-blue leather desk.
- POPFLIP-01 5/10 "The wood doesn't look real at all": no plain block surfaces; every face is patterned marquetry with a walnut border.
- MIURA-01 4/10 "Doesn't look like it's actually squeezing": rigid sliding panels only, each move a few millimetres with a click.
- Audience data: viewers leave at 0:01, so the loop starts with the lid gliding shut over the open box (big motion + a glimpse of the payoff at 0:00). Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A Japanese secret box (himitsu-bako) 120 x 80 x 65 mm, covered in yosegi marquetry (herringbone and split-checker bands of maple, cherry, teak and walnut with walnut borders), sits on a slate-blue leather desk. The video opens as its lid glides shut. Then the box is opened move by move, each part seats with a precise wooden click: the near end panel slides 12 mm aside, the front panel slides 12 mm, the lid nudges 3 mm to unlock and glides 73 mm open, revealing a maple-lined compartment with the maker's mark inlaid in its walnut floor. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- BOX: 6 mm marquetry panels, herringbone chevrons 9 mm columns / 4.2 mm strips (lid, ends), split-checker 8 mm squares (front, back), 3.5 mm walnut borders; maple lining 2.5 mm; walnut floor.
- SET: slate-blue leather desk (fabric_leather_02 scan, #0E1828) fills the frame.
- Brand: "satisfy.exe" maker's mark, 6 mm refined serif, holly inlay set 0.5 mm flush into the compartment's walnut floor via satlib engrave_brand, revealed when the lid opens; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #C2805C vs background #0E1828: split-complementary/triadic (150°), luminance 5.54:1, chroma 0.096/0.035 → PASS (luminance-carried). Measured (half-res f250): lid vs desk 5.55:1, near end and front vs desk 3.38:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce), soft top key into the compartment, front fill, warm rim. Camera locked, 75 mm, 46 deg down, f/14.

TIMELINE (30 fps)
- f1: the lid already gliding shut over the open box [sound: close_glide]
- f21: lid shuts, soft box-lid close [sound: lid_shut]
- f39: lid slides 3 mm home, the lock clicks [sound: lock_click]
- f67: front panel slides home [sound: panel_click]
- f95: near end panel slides home, the box is sealed [sound: panel_click]
- f129: opening: the near end panel slides aside [sound: panel_click]
- f155: the front panel slides 12 mm [sound: panel_click]
- f175: the lid nudges 3 mm to unlock [sound: lock_click]
- f191: the lid glides open [sound: lid_glide]
- f229: the lid stops against its end [sound: lid_stop]
- f235: PAYOFF: the compartment and the maker's mark, harp chime; payoff hold 1.7 s [sound: reveal_chime]
- f287: RESET beat: the lid starts gliding shut with a soft panel slide [sound: close_start]
- LOOP: cyclic program with a rotated start (frame 1 is mid lid-close): frame N+1 == frame 1, verified with loop_verify (images mean_abs 0.0) and satlib.max_loop_error < 1e-9; parts never pass through each other (asserted).

TECHNICAL PLAN
- T1: rigid keyframes only (3 moving parts), no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, sequence, _mix room 0.12), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
