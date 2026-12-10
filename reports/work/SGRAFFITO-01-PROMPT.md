# SGRAFFITO-01 — Sgraffito Petal Plate (V29.1 production spec, built as jobs/SGRAFFITO-01)

```text
CARRIED-FORWARD LEARNING
- DIALSPIN-01 6/10, payoff 2, satisfying 4 (motion 9, sound 9, "Photoreal", "Love the materials"): lining up a pattern was too subtle. The payoff here is one big picture that is plainly unfinished until the last move.
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Great sound", "Perfect loop"): real scanned woods, window + bounce light, clean ASMR Foley.
- MIURA-01 4/10 ("Doesn't look like it's actually squeezing"): nothing changes shape unless a visible tool touches it.
- POPFLIP-01 5/10 ("wood doesn't look real"): scanned veneers only, no plain block faces.
- Audience (analytics.json 2026-12-09 23:53 UTC): THROW-01 5,109 TikTok views vs 180-591 for every other job; most viewers leave at 0:01, so frame 1 is the busiest moment of the loop.
- Brand is a crafted maker's mark (engraved / inlay), never glowing, never a plaque. Original design.

OBJECTIVE
A leather-hard terracotta plate coated in near-black slip turns on a cast aluminium banding wheel (7 turns per loop). A steel loop tool on a walnut handle cuts through the slip and the orange clay shows in the groove. It cuts four closed rings, one turn each, rocking in and out five times per turn; each pair of rings is out of phase, so they cross into a chain of five petals. Two chains make the flower (payoff). Then a wide goat-hair hake brush loaded with slip touches down and, in one turn, paints the plate black again (reset). 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- PLATE: lathe-turned terracotta with a raised rim; slip only in the well; clay grain, brush streaks running round the plate, a low burr of slip along every cut, hand-cut edge irregularity.
- TOOLS: loop tool (walnut handle, brass ferrule, steel ribbon loop) and a flat hake brush (walnut paddle, goat hair, slip-dark tips).
- SET: pale grey plaster bench; the plate is the darkest thing in frame.
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay in the hake brush's walnut paddle; the brush lies on the bench mark-up through the payoff; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #654738 vs background #B6ADA4: analogous (20°), luminance 3.78:1, chroma 0.048/0.016 → PASS (luminance-carried)
- Measured (half-res f245): plate vs bench 3.73:1 PASS; cut lines vs slip 4.37:1 PASS (#C9612F on #1E1816).
- DIMENSIONS: plate 190 mm across, well 171 mm, rings at 67 mm and 34 mm radius rocking 10.5 / 9 mm, cut line 3 mm wide, wheel head 224 mm; colours slip #0E0B0A, terracotta #B4552A, bench #B7B8B6.
- LIGHT: softbox + shaped strip feel (rig_softbox_strip recipe: large soft key upper left), front fill, warm rim. Camera locked, 60 mm, 66 deg down, f/14.

TIMELINE (30 fps)
- f1: opens mid-brush: the hake brush half way round, painting black slip over the finished flower [sound: brush_swish]
- f32: the loop tool touches down at the rim [sound: tool_touch]
- f45: ring 1 is cut, orange clay in the groove behind the rocking tool [sound: carve_scrape]
- f56: the brush is laid on the bench, maker's mark up [sound: brush_rest]
- f74: ring 1 closes on itself, note; the tool steps in [sound: ring_note]
- f94: ring 2 half cut, crossing ring 1 into petals [sound: carve_scrape]
- f124: ring 2 closes: the outer petal chain is whole, note climbs [sound: ring_note]
- f144: ring 3 half cut [sound: carve_scrape]
- f173: ring 3 closes, note climbs [sound: ring_note]
- f193: ring 4 half cut, crossing ring 3 into petals [sound: carve_scrape]
- f223: ring 4 closes: the inner chain is whole, note climbs [sound: ring_note]
- f236: PAYOFF: the tool lifts away, two chains of five petals, chime; payoff hold 1.5 s [sound: plate_chime]
- f282: RESET beat: the loaded brush touches down on the plate (wet squish) [sound: brush_down]
- LOOP: the wheel turns exactly 7 times per loop; ring reveals and brush coverage are keyed shader values that close; the tool and brush poses close (cyclic program); frame N+1 == frame 1 (loop_verify images mean_abs 1e-6; satlib.max_loop_error < 1e-9). The tool tip is asserted to sit on the reveal front.

TECHNICAL PLAN
- T1: rigid keyframes + keyed shader values (no caches); Cycles, denoised; sounds.json from the V29 library (only soft_material_ok takes on clay), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
