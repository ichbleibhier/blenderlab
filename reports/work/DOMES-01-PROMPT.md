# DOMES-01 — Coral Dome Sheet & Pocket Roller (V28 production spec, built as jobs/DOMES-01)

```text
CARRIED-FORWARD LEARNING
- No brown-on-brown: coral silicone on black granite in a deep-green colour field; tactile empathy 5 (everyone wants to press these).
- Readable at phone speed (VORTEX-01): roller at 1.1 mm/frame, one snapping half-column every 8.6 frames; payoff held 1.3 s.
- Real Poly Haven assets where a scan exists (no polished black granite slab scan: procedural stone kept).
- Soft material = soft, low, rounded sounds (THROW-01): suction pops and low thuds, no clicks.
- Brand is a small moulded maker's mark, never a plaque.

OBJECTIVE
A polished brass roller with 37 machined pockets rolls across a coral silicone sheet of 135 domes; every dome it crosses snaps through with a suction pop except the ones its pockets skip, leaving a raised bullseye; the cups spring back in a ripple from the centre; the roller rolls in again. 10 s seamless loop, 300 frames, 1080x1920, 30 fps. Original design.

VISUAL DESIGN / BRAND
- SHEET: silicone #E8735A, 183 x 236 mm, 7.5 mm thick, hex grid pitch 19 mm, domes 15.2 mm across, 7.0 mm high, 5.6 mm deep when inverted; subsurface 0.35.
- ROLLER: brass #CFA960, 60 mm diameter, 268 mm long, pockets 18.4 mm wide 8.0 mm deep, steel hubs and axles riding on brass rails.
- SET: black granite tray 460 x 330 mm; deep-green field #1E4D3A lit by its own hidden light.
- Brand: "satisfy.exe" maker's mark, 6 mm refined serif, debossed 0.7 mm into the silicone sheet's front margin (moulded) via satlib engrave_brand; no glow, no plaque.
- PALETTE CHECK: hero #E8735A vs background #1E4D3A: split-complementary/triadic (131°), luminance 3.23:1, chroma 0.151/0.061 → PASS (luminance-carried). Measured: 117°, 2.11:1 → PASS (hue-carried, warm rim present).
- LIGHT: window + bounce card (rig_window_bounce, low back light so raised domes cast shadows toward camera, the roller's shadow stays narrow), front fill, warm rim. Camera locked, 75 mm, 50 deg down, f/11.

TIMELINE (30 fps)
- f1: roller already pressing the first column; first domes snap [sound: dome_pop]
- f30: column 3 snaps; the pockets let the ring domes pass [sound: dome_pop]
- f60: mid-sheet: cups behind, domes ahead [sound: dome_pop]
- f90: centre dome slips into its pocket [sound: dome_pop]
- f120: columns 6-7 [sound: dome_pop]
- f157: last column [sound: dome_pop]
- f185: PAYOFF: roller gone, raised bullseye in a field of cups; hold 1.3 s [sound: pattern_reveal]
- f224: RESET beat: cups spring back up in a ripple from the centre [sound: dome_spring]
- f270: roller rolls in from the left [sound: roller_roll]
- LOOP: conveyor (roller re-enters off-frame) + reverse-state ripple; frame N+1 == frame 1, verified with loop_verify.py images and satlib.max_loop_error.

TECHNICAL PLAN
- T1: one shape key per dome keyed every frame, keyframed roller; Cycles, denoised; benchmark on the factory PC (render_kit benchmark).
```
