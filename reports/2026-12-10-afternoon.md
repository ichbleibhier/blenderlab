# Design run 2026-12-10 (afternoon): FOXDIAL-01, SHADOWWIRE-01, SPIROGRAPH-01

**Result: 3 new jobs pushed.** All three passed every gate: concept score, palette, beats, precheck, photoreal gate checks 1–20 (including 18 contrast and 20 maker's mark), loop_verify, AUDIO_OK and earshot. FOXDIAL-01 is this run's 8 s job for the completion test.

Timing: the previous design push (evening run, e6dece7) was at 01:48 UTC. This run fired at 19:37 UTC. Nothing else was in progress.

## How your feedback changed this batch
| Review | What you said | What changed |
|---|---|---|
| **GLASSFIT-01 reject 5** (photoreal 2, sound 2, loop 3, payoff 2, lighting 3; "Looks CGI", "Boring", "Loop jumps", "Bad sound"; AI label) | | See the three points below the table. |
| DIALSPIN-01 approve 6 (motion 9, sound 9, payoff 2; "Photoreal", "Love the materials") | Motion and sound worked; the payoff did not land. | FOXDIAL-01 keeps DIALSPIN's mechanism and sound exactly. The rings now carry one picture, a fox, that only exists when every ring has seated. |
| TRUCHET-01 approve 8 ("Love the materials", "Great lighting", "Perfect loop") | | Scanned walnut, maple, cherry and teak, brass and cotton paper. The window + bounce light is reused. |
| MIURA-01 reject 4 ("not realistic") | | Every motion has a mechanism you can see: ring detents, an arm turning gear teeth, a hinge, paper rollers, a turntable. |

What the GLASSFIT review changed:
1. **"Loop jumps":** loop_verify said the GLASSFIT seam was exact (frame 1 = frame 241). My diagnosis is that the reset read as a cut: a 0.5 s burst right after the backlight dropped in 6 frames. Every reset in this batch is a slow mechanical move of 1 s or more, with no sudden light change:
   - the rings ease back into their spin over 1.1 s
   - the paper winds on over 1.1 s while the rig swings down
   - the turntable eases out of its stop
2. **"Looks CGI" / photoreal 2:** pieces flew in with nothing holding them, over a glowing light box. Nothing levitates now, and there is no glass and no emissive light.
3. **"Bad sound" / sound 2:** the glass tings over a celesta/crotales bed are gone. This batch uses the palette you rated 9 on DIALSPIN: wooden ticks and knocks with kalimba notes.

Not yet reviewed: HEXCUBE, YOSEGI, POTPULL, SUNBURST, SWAPROSE, SGRAFFITO, MARBLEPIX.

**One flag on an existing job:** MARBLEPIX-01's reset is also fast (the whole picture pours out in about 0.4 s). If GLASSFIT's "Loop jumps" came from its fast reset, MARBLEPIX may draw the same complaint. I have not edited it.

## What the audience data changed
From the phone site's `analytics.json`, fetched 2026-12-10 19:38 UTC:
- **THROW-01 still leads with 5,109 TikTok views.** Next are SORTER-01 591, CLAYDIMPLE-01 585, POPBOX-01 552 and SANDTABLE-01 519. TRUCHET-01 is at 348 and SPIRALRUN-01 at 295.
- From `analytics/tiktok_manual.jsonl`: most viewers leave at 0:01, and VORTEX-01 held 44 %.

What I did with it:
- **Frame 1 is the busiest moment of every loop:**
  - FOXDIAL opens with all six rings spinning.
  - SPIROGRAPH opens mid-change, with the old drawing rolling away and the rig swinging down.
  - SHADOWWIRE opens at full spin, with the shadow churning.
- **FOXDIAL-01 is 8 s** (240 frames).
- **No pottery this run:** POTPULL and SGRAFFITO are still unreviewed, and I didn't want to stack a third pottery job before hearing about them.

## FOXDIAL-01 — Fox Marquetry Dial (8 s)
A round walnut-based dial holds a centre disc and five concentric marquetry rings on charcoal felt, inside a brass rim. Together they carry one picture: a low-poly fox head in cherry and teak facets with maple cheeks and walnut ears, eyes and nose, every facet edged in holly stringing. It opens with all six parts spinning in alternating directions, the fox shredded. From the outside in, each ring slows and seats with a wooden click and a climbing kalimba note. When the centre seats, the fox is whole. Then the rings ease back into their spin, one after another.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| FOXDIAL-01 | 6.2 | 4.57 | **PICK** |
| PORTRAITDIAL-01 | 6.2 | 4.43 | faces in marquetry risk the uncanny |
| CRYPTEX-02 | 6.2 | 4.14 | picture half hidden on a cylinder |
| DIALSPIN-02 | 6.2 | 3.95 | REJECT (payoff 2, originality 2) |

- PALETTE CHECK: hero #C78D73 vs background #3F4856: split-complementary/triadic (146°), luminance 3.29:1, chroma 0.08/0.026 → PASS (luminance-carried)
- Measured (gate 18, half-res f140): fox vs desk 3.29:1 PASS; vs walnut base 5.54:1 PASS.
- Beats PASS (12 beats, max gap 1.27 s, payoff hold 1.2 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. **The picture did not render.** A generated float image packed into the blend lost its pixels, so every ring came out plain cherry. Fixed: the index map is saved as a PNG next to the blend, reloaded and packed.
  2. The fox read salmon pink. Fixed: deeper cherry, warmer teak.
  3. Loop: the picture is not symmetric, so every ring turns whole revolutions (asserted to 360°, not 90°).
- Final gate: PASS. Check 20 PASS (holly inlay on the walnut base's front margin, full-res crop).
- loop_verify images f1 vs f241: mean_abs 4e-6 → PASS; speed continuous across the seam (asserted).
- Audio:
  - AUDIO_OK; earshot timeline −16.1 LUFS integrated, true peak −1.9 dBTP. **No gaps.**
  - earshot match: seats vs "wooden block hit" plausible (z +2.7). Chime reads as "a success chime" (z +3.8).
- **Weak spots:**
  - The walnut field around the fox is fairly flat; its grain barely shows at phone size.
  - The same dial as DIALSPIN, by design.
- Cost tier T1 (6 rigid rings). Estimate ~30–40 min, not benchmarked.

![FOXDIAL-01](img/2026-12-10-afternoon-FOXDIAL-01.jpg)

## SHADOWWIRE-01 — Shadow Bicycle (10 s)
A tangle of bent brass wire stands on a brass rod over a walnut turntable, in front of a pale blue-grey plaster wall. A low sun from the left throws its shadow on the wall. While the turntable spins (two turns per loop), the shadow is a churning scribble. The turntable then slows, ticks through its last detents and creeps the final 10° in a hush. When it stops, the shadow is a clean line drawing of a bicycle. Then it eases back into its spin and the drawing dissolves. The sculpture is built from the drawing: every vertex moves back along the light ray by a smooth depth field. So the shadow is exact (asserted at build time), and the wire is a tangle from every other angle, including the camera's.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| SHADOWWIRE-01 | 10.5 | 4.43 | **PICK** |
| SHADOWBLOCKS-01 | 10.5 | 4.14 | blocks need visible supports |
| ANAMORPH-01 | 10.5 | 3.86 | REJECT (tactile 2) |
| SUNDIAL-01 | 10.5 | 3.19 | REJECT (tactile, hook, beats 2) |

- PALETTE CHECK: hero #484949 vs background #C0BBB4: split-complementary/triadic (120°), luminance 4.74:1, chroma 0.001/0.011 → PASS (luminance-carried)
- Measured (gate 18, full-res crop f110): shadow drawing vs wall 4.74:1 PASS. **Borderline:** the brass wire vs the wall is 1.64:1; it reads by hue and highlights.
- Beats PASS (11 beats, max gap 1.33 s, payoff hold 1.2 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. **No surprise:** with the light near the camera axis, the sculpture itself still looked like a bicycle. Fixed: the light comes from 50° to the side, the camera is square to the wall, and the depth scramble is deeper.
  2. **Weak shadow:** the first pass measured 2.2–2.7:1 on a too-dark wall and then a too-soft sun. Fixed: light blue-grey wall, 0.1° sun, 2.2 mm wire, less fill.
  3. **Check 20:** the mark on a round base was distorted and glinted. Fixed: a square walnut plinth with a flat front face.
  4. A 1.5 s silent stretch in the final creep. Fixed: 36 detents (10°) instead of 12. A 1.0 s hush remains before the stop, on purpose: the "hush before the payoff" rule.
- Final gate: PASS. Check 20 PASS (holly inlay on the plinth front, full-res crop).
- loop_verify images f1 vs f301: mean_abs 1e-5 → PASS.
- Audio:
  - AUDIO_OK; earshot timeline −16.8 LUFS integrated, true peak −1.5 dBTP. The 1.0 s pre-payoff hush is the only drop.
  - earshot match: detent ticks vs "wooden block hit" **strong** (z +4.0, #1 of 322). Chime vs "a kalimba note" **strong** (z +3.5).
- **Weak spots:**
  - The shadow of the support rod runs down from the bicycle like a kickstand.
  - The wall above the scene is empty.
- Cost tier T1 (one turntable, curve wires). Estimate ~20–30 min, not benchmarked.

![SHADOWWIRE-01](img/2026-12-10-afternoon-SHADOWWIRE-01.jpg)

## SPIROGRAPH-01 — Spirograph Scroll (10 s)
A strip of cream cotton paper runs between two walnut rollers on a walnut drawing table. On it lies a hinged rig: a walnut ring with 96 internal teeth, and a maple gear with 42 teeth pushed round inside it by a brass arm. A black lacquer pen with a deep-blue tip stands in one of the gear's holes. The arm drives the gear round seven times, and the pen draws one continuous line that closes into a sixteen-loop rosette. The rig swings up on its hinge to show the drawing. Then the rollers wind the paper on by one page, carrying the drawing under the far roller, and the rig swings back down onto blank paper. The ink is exact: the pen path is sampled 60,000 times into a draw-time map at build time, and the shader shows ink wherever the pen has already passed.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| SPIROGRAPH-01 | 10.4 | 4.43 | **PICK** |
| PLOTTER-01 | 15.2 | 3.90 | a machine on rails |
| INKSTAMP-01 | 2.1 | 3.81 | REJECT (originality 2) |
| HARMONOGRAPH-01 | 10.4 | 3.67 | its decay cannot loop |

- PALETTE CHECK: hero #D4C9BD vs background #5C3A22: analogous (15°), luminance 6.19:1, chroma 0.021/0.061 → PASS (luminance-carried)
- Measured (gate 18, half-res f262): paper vs table 6.19:1 PASS; ink vs paper 11.59:1 PASS.
- Beats PASS (13 beats, max gap 1.33 s, payoff hold 1.7 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. **The opaque gear and ring covered the finished drawing in the hold.** Fixed: the rig is a hinged lid that swings up and back after the last turn.
  2. The first ratio (96/60) drew a thin 8-petal outline, a weak payoff. Fixed: 96/42 for a 16-loop rosette, and a bolder 1.7 mm line.
  3. The rollers sat outside the portrait frame, so the paper's movement had no visible cause. Fixed: the paper runs vertically, with rollers at the top and bottom of the frame.
  4. **Check 20:** the mark on the lid faced away during the hold. Fixed: holly inlay in the walnut bed's border beside the paper, static and readable.
  5. A short audio gap during the scroll. Fixed: more paper-slide takes.
- Final gate: PASS. Check 20 PASS (full-res crop).
- loop_verify images f1 vs f301: mean_abs 0.0 → PASS. The old page is wound fully under the far roller before it snaps back blank, and the cotton texture is periodic in the page length, so the snap is invisible.
- Audio:
  - AUDIO_OK; earshot timeline −16.6 LUFS integrated, true peak −2.0 dBTP. **No gaps.**
  - earshot match: rig landing vs "wooden block hit" **strong** (z +3.3, #1). Chime vs "a kalimba note" **strong** (z +3.2).
- **Weak spots:**
  - The lifted lid is seen from below and reads as a dark ellipse at the top of the frame.
  - The rosette fills only about a third of the frame width.
- Cost tier T1. Estimate ~25–35 min, not benchmarked.

![SPIROGRAPH-01](img/2026-12-10-afternoon-SPIROGRAPH-01.jpg)

## Notes
- No engine changes. The jobs use satlib and the V29 sound library as on main.
- New build-time step in FOXDIAL and SPIROGRAPH: a picture or draw-time map is rasterised with numpy, saved next to the blend in `cache/` and packed into it. No new downloads; the assets are as before (`black_walnut_veneer_01`, `white_maple_veneer`, `cherry_veneer`, `teak_veneer`, `natural_walnut_veneer`, `fabric_leather_02`, `clay_plaster`).
- Reviews of the unreviewed jobs (especially MARBLEPIX's fast reset and SGRAFFITO's carve sound) would tell the next run the most.
