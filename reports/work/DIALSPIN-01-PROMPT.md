# DIALSPIN-01 — Marquetry Spiral Dial (V29.1 production spec, built as jobs/DIALSPIN-01)

```text
CARRIED-FORWARD LEARNING
- TRUCHET-01 8/10 (photoreal 8, "Love the materials", "Great lighting", "Great sound", "Perfect loop"): real scanned veneers with holly stringing, wooden clicks under climbing kalimba notes, a payoff that is a pattern lining up.
- Audience data (TikTok, 2026-12-03): VORTEX-01 held viewers best (44 %) with constant readable motion from frame 1; most viewers leave at 0:01. Every ring is already spinning at frame 1.
- POPFLIP-01 "The wood doesn't look real at all": every visible wood is a scan with per-part veneer offsets; charcoal felt bed for contrast; no plain block faces.
- MIURA-01 "not realistic": rigid rotation only. Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
A round marquetry dial on an oiled walnut base: a centre disc and five concentric rings, each 16 wedges of real veneer (maple, cherry, walnut, teak) with holly stringing, the woods of each ring shifted one wedge from its neighbour. The video opens with all six spinning at different speeds and in alternating directions. From the outside in, each ring slows and seats into alignment with a wooden click and a climbing kalimba note; when the centre seats, the wedges line up into a four-armed spiral. Then the rings spin off again. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- DIAL: 184 mm diameter; centre disc 26 mm, rings 14 mm wide with 0.7 mm gaps, 8 mm thick; brass rim ring; charcoal felt bed.
- BASE: oiled walnut (black_walnut_veneer_01 scan, tint #2E1A0F) 219 x 249 x 20 mm.
- SET: oxblood leather desk (fabric_leather_02 scan, #2A1012) fills the frame.
- Brand: "satisfy.exe" maker's mark, 5 mm refined serif, holly inlay set 0.5 mm flush into the base's front margin via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #E9D3B0 vs background #0B0A0C: split-complementary/triadic (131°), luminance 13.56:1, chroma 0.052/0.005 → PASS (luminance-carried). Measured (half-res f170): dial vs felt 3.2-5.9:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce), soft front key, front fill, warm rim. Camera locked, 75 mm, 72 deg down, f/16.

TIMELINE (30 fps)
- f1: all six rings already spinning, a whirl of wood [sound: spin_whirr]
- f28: the outer ring slows [sound: spin_whirr]
- f46: outer ring seats into alignment, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f66: ring 4 seats into alignment, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f86: ring 3 seats into alignment, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f106: ring 2 seats into alignment, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f126: ring 1 seats into alignment, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f146: centre disc seats into alignment, wooden click + kalimba note climbing [sound: ring_seat + ring_note]
- f156: PAYOFF: the four-armed spiral, chime; payoff hold 1.4 s [sound: spiral_chime]
- f198: RESET beat: the centre spins off first, then each ring in turn [sound: spin_up]
- f235: the whirl returns [sound: spin_whirr]
- f271: all rings spinning [sound: spin_whirr]
- LOOP: rotation symmetry + cyclic program: every ring turns a whole number of revolutions per loop (grain and pattern repeat), speed continuous across the seam; frame N+1 == frame 1, verified with loop_verify (images) and satlib.max_loop_error < 1e-6.

TECHNICAL PLAN
- T1: rigid keyframes only (6 rings), no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, _mix room 0.12), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
