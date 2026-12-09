# POTPULL-01 — Pulling the Walls (V29.1 production spec, built as jobs/POTPULL-01)

```text
CARRIED-FORWARD LEARNING
- Audience data (phone site, 2026-12-09): THROW-01 (pottery) has 5,109 TikTok views against 180-590 for every other job; the user rated it photoreal 7, "Great lighting", "Perfect loop" but sound 2 "too harsh". So: THROW-01's wheel, wet stoneware, studio light and bell-press reset, with V29 wet-clay recordings (soft_material_ok only).
- MIURA-01 4/10 "Doesn't look like it's actually squeezing": every change of shape has a visible tool in contact (outside rib, inside sponge, bell press).
- DIALSPIN-01 payoff 2: the payoff is a whole new object - a round-bellied vase - held 1.4 s.
- GALTON-01 brown-on-brown: warm clay against a deep teal plaster wall. Hook-first: frame 1 is mid-pull. Brand is a crafted maker's mark, never glowing. Original design.

OBJECTIVE
Wet buff stoneware spins on a slip-smeared wheel. A walnut kidney rib outside and a sponge on a walnut stick inside pinch the wall and travel up together; the clay rises ahead of them in a rolling collar and the wall comes out taller and thinner behind. Three pulls (50 -> 80 -> 106 -> 128 mm tall, walls 21 -> 7 mm). The sponge then rides up the inside and swells the cylinder into a round-bellied vase under the rib, which rests on the belly through the hold. A brass bell press squashes the vase back into the thick ring the first pull starts from. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- CLAY: Poly Haven clay_plaster scan on stable UVs, buff #E6CDB4 tint, wet coat; faint throwing lines; belly +19 mm at 42 % height.
- TOOLS: walnut kidney rib 62 x 34 mm, 3.2 mm thick; natural sponge 17 mm on a walnut stick; satin brass bell press 136 mm.
- SET: spun-aluminium wheel head with slip smears, splash pan, deep teal plaster wall (#164A4F tint), dark bench.
- Brand: "satisfy.exe" maker's mark, 3.8 mm refined serif, engraved 0.4 mm into the face of the walnut rib (the potter's own tool) via satlib engrave_brand, readable while the rib rests on the vase in the payoff hold; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #E6CDB4 vs background #164A4F: split-complementary/triadic (137°), luminance 6.47:1, chroma 0.044/0.054 → PASS (luminance-carried). Measured (half-res f245): vase vs wall 3.06:1 → PASS.
- LIGHT: softbox + shaped strip (THROW-01 studio: HDRI brown_photostudio_02, large softbox key, warm strip kicker; rated "Great lighting"). Camera locked, 85 mm, 15 deg, f/10.

TIMELINE (30 fps)
- f1: mid-pull, the rib already pinching the wall [sound: clay_pull]
- f25: pull 1 climbs, the wall thinning behind the rib [sound: clay_pull]
- f48: pull 1 done, soft wet release [sound: rib_off]
- f66: pull 2, rib back at the foot [sound: rib_on]
- f92: pull 2 climbs higher [sound: clay_pull]
- f118: pull 2 done [sound: rib_off]
- f136: pull 3 at the foot [sound: rib_on]
- f162: pull 3, a tall thin cylinder [sound: clay_pull]
- f188: pull 3 done [sound: rib_off]
- f210: the sponge swells the belly under the rib [sound: belly_swell]
- f234: PAYOFF: a glossy round-bellied vase, chime; payoff hold 1.4 s [sound: vase_chime]
- f276: RESET beat: the brass bell press lands and squashes the vase [sound: bell_land]
- f288: the vase folds down under the bell [sound: clay_squash]
- LOOP: reverse-state reset (bell squash back to the pull-1 ring) + exactly 10 wheel turns: frame N+1 == frame 1, verified with loop_verify (pc2 max 0.0 m; images) and an assert on the lathe profile.

TECHNICAL PLAN
- T1: analytic lathe profile per frame baked to a PC2 point cache before subsurf (THROW-01 engine); keyed tools; Cycles, denoised; sounds.json from the V29 library (lib: takes, layers, semitones, _mix room 0.12), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
