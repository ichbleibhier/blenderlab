# PADLOCK-01 — Brass Combination Padlock (V29 production spec, sound-system test, built as jobs/PADLOCK-01)

```text
CARRIED-FORWARD LEARNING
- POPRING-01 9/10 ("Loved it, just the materials didn't clash well", sound 9) and DOMES-01 8/10: recognisable tactile objects, warm brass + walnut + one restrained colour, nothing that clashes.
- SANDTABLE-01 8/10 but "Too fast", sound 2: slower actions (each press/seat readable), sounds from the V29 library only, never legacy synth.
- CANESLICE-01 2/10 ("Loop jumps", "weird knife object", "weird scene"): familiar objects, a loop verified numerically (frame 301 == frame 1), no odd tools.
- THROW-01 sound 2 "too harsh": soft_material_ok clips only on soft materials; brand is a small crafted maker's mark, never glowing text. Original design.

OBJECTIVE
A heavy brass four-wheel combination padlock ticks detent by detent onto 2-5-8-0, one wheel at a time; after a 0.5 s breath the steel shackle springs up and swings open; it is pressed shut with a magnet clack and the wheels scramble under a soft whir. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- BODY: brass #C9A04E 66 x 26 x 74 mm, 3.5 mm bevel, wheel channel; WHEELS: 19.6 mm knurled brass, 9.4 mm wide, engraved digits 5.2 mm; SHACKLE: 8.4 mm steel rod, 34 mm inside, 46 mm tall.
- SET: polished black granite desk, deep ink-blue wall #0A2350.
- Brand: "satisfy.exe" maker's mark, 4.2 mm refined serif, engraved 0.3 mm into the brass body with a dark fill via satlib engrave_brand; no glow, no plaque.
- PALETTE CHECK: hero #C9A04E vs background #0A2350: complementary (178°), luminance 6.3:1, chroma 0.111/0.088 → PASS (luminance-carried). Measured (half-res f170): brass vs wall 3.08:1, vs granite 4.99:1 → PASS.
- LIGHT: window + bounce card (rig_window_bounce, bounce hidden from reflections), studio HDRI, reflection strip, cool rim. Camera locked, 85 mm, 12 deg down, f/9.

TIMELINE (30 fps)
- f1: wheel 1 already ticking [sound: wheel_tick]
- f26: wheel 1 seats on 2 [sound: wheel_seat]
- f60: wheel 2 seats on 5 [sound: wheel_seat]
- f80: wheel 3 ticking [sound: wheel_tick]
- f100: wheel 3 seats on 8 [sound: wheel_seat]
- f120: wheel 4 ticking [sound: wheel_tick]
- f134: wheel 4 seats on 0, then a 0.5 s breath [sound: wheel_seat]
- f152: PAYOFF: shackle springs open; hold 2.0 s [sound: shackle_pop]
- f213: RESET beat: shackle pressed home [sound: shackle_close]
- f232: wheels scramble [sound: scramble_whir]
- f260: scramble settles [sound: scramble_tick]
- LOOP: reverse-state (shackle closes, wheels scramble back to the start digits); frame N+1 == frame 1, verified with loop_verify.py images (and pc2 where cached).

TECHNICAL PLAN
- T1: rigid keyed detent wheels and shackle; no caches; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, sequence/semitones, _mix room), make_audio to -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
