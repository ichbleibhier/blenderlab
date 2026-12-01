# THREAD-01 — Gold Nuts on Lead Screws (V28 production spec, built as jobs/THREAD-01)

```text
CARRIED-FORWARD LEARNING
- No brown-on-brown (GALTON/FLIPTILE/GIMBAL rejected on sight): gold hero on a saturated deep-blue colour field, black granite.
- Every action readable at phone speed (VORTEX-01 "too fast"): each spin-down takes 2.0 s at 13 deg/frame; payoff held 1.6 s.
- Brand is a small engraved maker's mark, never a plaque or glowing text.
- Real Poly Haven HDRI (studio_small_09) for metal reflections.
- Metal sounds only on metal; soft low thud for the seat (THROW-01 "too harsh").

OBJECTIVE
A blued-steel magnet bar releases five gold TiN-coated hex nuts one by one onto five coarse 6-start steel lead screws; each spins down and seats on a washer; when the fifth seats their engraved segments join into one wave; the magnet comes down, lifts all five spinning back up, and releases the first again. 10 s seamless loop, 300 frames, 1080x1920, 30 fps. Original design.

VISUAL DESIGN / BRAND
- NUTS: 32 mm across flats, 16 mm thick, corner-forward, 30-degree chamfered rims, gold #D9B160, roughness 0.10-0.17; dark engraved wave 3.0 mm wide, amplitude 5 mm, period 120 mm across the row.
- SCREWS: 20 mm diameter, 1.6 mm thread depth, lead 72 mm, 6 starts, 160 mm exposed, steel #A4A9AF.
- MAGNET: blued steel #1B2230 bar 214 x 44 x 24 mm with five 24.4 mm bores (screws pass through), brass caps and pole rings, chrome lift rod 11 mm.
- SET: black granite plinth 270 x 110 mm; deep-blue field #0E2440 (renders about #1D4471).
- Brand: "satisfy.exe" maker's mark, 4.5 mm refined serif, gilt-engraved (cut 0.4 mm into the granite plinth front face, gold-leaf fill) via satlib engrave_brand; no glow, no plaque.
- PALETTE CHECK: hero #D9B160 vs background #1E3A5F: complementary (173°), luminance 5.7:1, chroma 0.11/0.074 → PASS (luminance-carried). Measured on the half-res frame: 180°, 2.37:1, chroma 0.065/0.089 → PASS (hue-carried, cool rim present).
- LIGHT: softbox + shaped strip (rig_softbox_strip), plus two low side strips at azimuth -150/-30 deg for the corner-forward flats and a cool rim. Camera locked, 70 mm, 13 deg down, f/7.1.

TIMELINE (30 fps)
- f1: nut 1 already landing on its screw tip, spinning down [sound: nut_land]
- f29: nut 2 released and lands [sound: nut_land]
- f61: nut 1 seats with a clunk [sound: nut_seat]
- f85: nut 4 lands [sound: nut_land]
- f117: nut 3 seats [sound: nut_seat]
- f145: nut 4 seats [sound: nut_seat]
- f173: PAYOFF: nut 5 seats, the wave is complete; hold 1.6 s [sound: wave_complete]
- f222: RESET beat: magnet descends through its bores onto the nuts [sound: magnet_contact]
- f244: lift: all five spin back up together [sound: spin_up]
- f282: off the thread tips, up to park [sound: thread_exit]
- f297: first nut released again
- LOOP: cyclic + reset; frame N+1 == frame 1, verified with loop_verify.py images and satlib.max_loop_error.

TECHNICAL PLAN
- T1 rigid analytic keyframes, thread-locked rotation; Cycles, denoised; benchmark on the factory PC (render_kit benchmark).
```
