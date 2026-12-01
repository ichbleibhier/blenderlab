# POPRING-01 — Marigold Pop-It Turntable (V28 production spec, built as jobs/POPRING-01)

```text
CARRIED-FORWARD LEARNING
- DOMES-01 approved 8/10, "Want more like this": same silicone dome family, same proven look (low back window light, warm rim, deep colour field, black granite), new mechanism and payoff. Original design.
- THREAD-01 rejected (sound 1, lighting 3): no metal clicks; soft rounded pops and low thuds only; DOMES lighting recipe instead of the softbox strip.
- ROSETTE/FERRO "Looks CGI", SORTER "Weird object": recognisable objects only (a pop-it on a record-player style turntable with a tonearm), scanned Poly Haven walnut veneer on the turntable.
- Readable at phone speed (VORTEX-01): one slow turn over 6.5 s; payoff held 1.1 s with the tonearm swung aside.
- Brand is a small moulded maker's mark, never a plaque or glowing text.

OBJECTIVE
A round marigold silicone pop-it on a walnut turntable: five brass follower wheels on a tonearm ride its rings during one slow turn and press every dome through with a soft pop, lifting over a three-arm spiral; the raised pinwheel is revealed, the cups spring back in a ripple from the centre, the tonearm swings back in. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- SHEET: silicone #F2A93B, 236 mm diameter, 7.5 mm thick; 91 domes 15.2 mm across, 7.0 mm high, 5.6 mm deep inverted, rings every 19 mm; subsurface 0.35.
- TURNTABLE: 272 mm walnut (Poly Haven black_walnut_veneer_01), 18 mm thick, on a 6 mm brass bearing ring.
- TONEARM: brass post and 12 mm beam pivoting behind the turntable; five 19 mm brass wheels in forks on 4.4 mm steel plungers.
- SET: black granite tray 460 x 420 mm; deep-blue field #1E3F66 lit by its own hidden light.
- Brand: "satisfy.exe" maker's mark, 5.5 mm refined serif, debossed 0.7 mm into the sheet's front margin via satlib engrave_brand; no glow, no plaque.
- PALETTE CHECK: hero #F2A93B vs background #1E3F66: complementary (179°), luminance 5.37:1, chroma 0.147/0.078 → PASS (luminance-carried). Measured: 172°, 1.5:1 → PASS (hue-carried, warm rim present).
- LIGHT: window + bounce card (rig_window_bounce, low back window at 12 cm so its reflection falls off the tray), front fill, field-only light, warm rim. Camera locked, 75 mm, 58 deg down, f/13.

TIMELINE (30 fps)
- f1: turntable already turning, wheels riding the rings [sound: turntable_hum]
- f7: first domes pressed through [sound: dome_pop]
- f40: cups trail behind the wheels [sound: dome_pop]
- f80: wheels lift over the spiral arms [sound: dome_pop]
- f120: three-quarter turn [sound: dome_pop]
- f160: last domes [sound: dome_pop]
- f196: turn ends, wheels lift [sound: followers_lift]
- f199: PAYOFF: raised pinwheel in a field of cups, tonearm swings aside; hold 1.1 s [sound: spiral_reveal]
- f232: RESET beat: cups spring back in a ripple from the centre [sound: dome_spring]
- f262: tonearm swings back in [sound: arm_swing]
- f291: wheels drop, next turn begins [sound: followers_drop]
- LOOP: rotation symmetry (one full turn) + reverse-state ripple; frame N+1 == frame 1, verified with loop_verify.py images and satlib.max_loop_error.

TECHNICAL PLAN
- T1: one shape key per dome keyed every frame, keyed turntable/tonearm/followers; Cycles, denoised; benchmark on the factory PC (render_kit benchmark).
```
