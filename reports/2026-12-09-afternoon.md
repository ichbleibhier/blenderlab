# Design run 2026-12-09 (afternoon): POTPULL-01, SUNBURST-01, SWAPROSE-01

**Result: 3 new jobs pushed.** All three passed every gate: concept score, palette, beats, precheck, photoreal gate checks 1–20 (including 18 contrast and 20 maker's mark), loop_verify, AUDIO_OK and earshot. SWAPROSE-01 is the 8 s job for the completion test.

Timing: the previous design push (the evening run, ba70dea) went out earlier today. This run was started after it and nothing else was in progress.

## How your feedback changed this batch
| Review | What you said | What changed |
|---|---|---|
| DIALSPIN-01 approve 6 (payoff 2, satisfying 4, hook 4; motion 9, sound 9; "Photoreal", "Love the materials") | Motion and sound worked. The payoff (rings lining up into a spiral) did not land. | Every payoff in this batch is **one big picture or a new object** that is plainly broken or absent until the last move. POTPULL ends on a finished vase, SUNBURST on a sunburst across the whole board, SWAPROSE on a compass rose. The materials and the sound recipe stay. |
| TRUCHET-01 approve 8 (photoreal 8; "Love the materials", "Great lighting", "Great sound", "Perfect loop") | | SUNBURST and SWAPROSE keep the TRUCHET set: real veneers, holly stringing, window + bounce light, slate-blue leather desk, wooden clicks under climbing notes. |
| MIURA-01 reject 4 ("Doesn't look like it's actually squeezing") | | POTPULL's clay only changes shape where a tool touches it. A walnut rib outside and a sponge inside travel up together, and a brass bell press does the reset squash. |
| POPFLIP-01 reject 5 ("wood doesn't look real") | | No plain block faces. Every wood is a scan with per-tile texture offsets. |

HEXCUBE-01 and YOSEGI-01 (evening run) are not reviewed yet.

## What the audience data changed
From the phone site's `analytics.json` (generated 2026-12-09 12:38 UTC):
- **THROW-01 has 5,109 TikTok views.** Every other job sits at 180–591.
- The evening run's figures still hold: most viewers leave at 0:01, average watch is 3.2–4.5 s and full watch is 8.6–9.8 %.

What I did with it:
- **POTPULL-01 is a pottery job**, THROW-01's subject. It follows the rule from the last report: a real tool is in contact for every change of shape.
- **Frame 1 is the most active moment** in every job:
  - POTPULL opens mid-pull, with the collar rising under the rib.
  - SUNBURST opens with the finished sunburst spinning apart.
  - SWAPROSE opens with the finished rose breaking up as pairs swap out.
  - So the payoff is glimpsed at 0:00 and the motion is big from the start.
- **SWAPROSE-01 is 8 s** (240 frames) for the 7–8 s vs 10 s completion test. POTPULL and SUNBURST are 10 s.

## POTPULL-01 — Pulling a Vase (10 s)
Wet buff stoneware spins on a slip-smeared wheel. A walnut kidney rib outside and a sponge on a walnut stick inside pinch the wall and travel up together. The clay rises ahead of them in a rolling collar. Three pulls take the wall from 50 to 80 to 106 to 128 mm tall, thinning it from 21 to 7 mm. The sponge then swells the cylinder into a round-bellied vase under the rib, which rests on the belly through the hold. A brass bell press then squashes the vase back into the thick ring the first pull starts from. Built on the THROW-01 lathe-profile engine.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| POTPULL-01 | 2.5 | 4.52 | **PICK** |
| POTCONE-01 | 2.5 | 4.00 | no visible tool |
| POTTRIM-01 | 2.5 | 3.67 | |
| GLAZEBAND-01 | 2.5 | 3.57 | REJECT (loop 2) |
| SLIPTRAIL-01 | 2.5 | 3.57 | REJECT (loop 2) |

- PALETTE CHECK: hero #E6CDB4 vs background #164A4F: split-complementary/triadic (137°), luminance 6.47:1, chroma 0.044/0.054 → PASS (luminance-carried)
- Measured (gate 18, half-res f245): vase vs wall 3.06:1 → PASS. Vase vs wheel 2.41:1 (borderline; see weak spots).
- Beats PASS (13 beats, max gap 1.4 s, payoff hold 1.4 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. **Contrast:** brown clay on a brown wall measured 1.01:1. Fixed: matte teal plaster wall, lighter clay, stronger key.
  2. The wall went black in the corners. Fixed: wall tint #164A4F, specular 0.
  3. **Check 20:** the mark on the spinning wheel head smeared and could not be read. Fixed: engraved into the rib's face, which rests still during the hold. Then moved so the frame edge does not cut it.
  4. **Loop:** motion blur sampled before frame 1, so the seam differed (mean 0.0024). Fixed: motion blur off.
  5. **Sound rule:** the `clay_squish` takes are not soft_material_ok. Fixed: `clay_squish_soft` pitched down.
- Final gate: PASS. Check 20 PASS (engraved mark on the rib, full-res crop).
- loop_verify: images f1 vs f301 mean_abs 0.00033 (tolerance 0.004) → PASS; pc2 max 0.0.
- Audio:
  - AUDIO_OK; earshot timeline −16.2 LUFS integrated, **no gaps**.
  - earshot match: pulls vs "wet clay squishing" plausible (z +2.8).
  - **Weak spot:** the payoff chime did not match "a music box chime" (z +0.6).
- **Weak spot:** the vase vs the wheel head is only 2.41:1. The vase reads against the wall, but its foot merges with the wet wheel.
- Cost tier T2 (PC2 mesh cache + subsurf, like THROW-01). Estimate ~45–60 min, not benchmarked.

![POTPULL-01](img/2026-12-09-afternoon-POTPULL-01.jpg)

## SUNBURST-01 — Sunburst Marquetry (10 s)
A walnut tray lined with charcoal felt holds 24 square tiles (4 × 6). Together they carry one picture: a parquetry sunburst of 24 rays in maple and walnut around a cherry medallion, with holly stringing. It opens as a diagonal cascade spins fourteen tiles away and the picture breaks. Then each wrong tile, one at a time, pops up on a brass pin, turns a quarter and drops back with a click and a climbing kalimba note, until the rays run unbroken.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| SUNBURST-01 | 6.2 | 4.67 | **PICK** |
| ROWSLIDE-01 | 6.2 | 4.14 | REJECT (loop 2) |
| CRYPTEX-01 | 6.2 | 4.14 | payoff half hidden |
| FLIPPIC-01 | 6.2 | 4.05 | REJECT (originality 2) |
| POPWAVE-01 | 12.5 | 4.05 | pop toy (POPFLIP lesson) |

- PALETTE CHECK: hero #E9D3B0 vs background #0B0A0C: split-complementary/triadic (131°), luminance 13.56:1, chroma 0.052/0.005 → PASS (luminance-carried)
- Measured (gate 18, half-res f245): tile field vs walnut rim 6.35:1 → PASS. Vs desk 2.88:1.
- Beats PASS (19 beats, max gap 1.17 s, payoff hold 1.2 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. The audio had a 1.15 s dead gap between turns. Fixed: turns every 13 frames.
  2. A build assert about frame 1 was wrong after the time shift that puts the cascade at 0:00. Fixed: removed (the loop is verified on images instead).
- Final gate: PASS. Check 20 PASS (holly inlay on the tray's front rim, full-res crop).
- loop_verify images f1 vs f301: mean_abs 6e-6 → PASS. Every wrong tile turns exactly 360° per loop (90° solve + 270° cascade).
- Audio:
  - AUDIO_OK; earshot timeline −16.4 LUFS integrated. One 0.35 s drop and a 0.5 s tail.
  - earshot match: cascade vs "a cascade of wooden clicks" **strong** (z +3.7 to +4.2). Chime vs "a music box chime" **strong** (z +3.0).
- **Weak spot:** the same tray, tiles and turning motion as TRUCHET-01 and HEXCUBE-01. The new part is the picture.
- Cost tier T1 (24 rigid pivots). Estimate ~30–40 min, not benchmarked.

![SUNBURST-01](img/2026-12-09-afternoon-SUNBURST-01.jpg)

## SWAPROSE-01 — Compass Rose Swap (8 s)
The same tray and tiles, but the picture is an eight-point compass rose. The long points are teak and walnut and the short points cherry and walnut, with holly stringing, inside a walnut ring on a pale maple field. The motion is new: tiles trade places. It opens as seven pairs lift and swap out and the rose breaks. Then, one pair at a time, two tiles lift, arc over each other and drop into each other's slots with a double wooden click and a climbing glockenspiel note, until the rose is whole.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| SWAPROSE-01 | 6.2 | 4.67 | **PICK** |
| SLIDE15-01 | 6.2 | 4.14 | REJECT (originality 2) |
| STACKROSE-01 | 6.2 | 3.95 | weak hook |
| FOLDROSE-01 | 12.5 | 3.52 | deformation without a tool |

- PALETTE CHECK: hero #D6BBA6 vs background #101924: complementary (166°), luminance 9.71:1, chroma 0.042/0.026 → PASS (luminance-carried)
- Measured (gate 18, half-res f195): tile field vs walnut rim 9.71:1, vs desk 4.4:1 → PASS.
- Beats PASS (12 beats, max gap 1.1 s, payoff hold 1.1 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. The star points were too thin to read on a phone, and teak knots repeated on every tile. Fixed: wider points, and a plain maple field.
  2. The audio had a 0.85 s dead gap between swaps. Fixed: retimed.
  3. Retimed from 10 s to 8 s for the completion test.
- Final gate: PASS. Check 20 PASS (holly inlay on the tray's front rim, full-res crop).
- loop_verify images f1 vs f241: mean_abs 0.0 → PASS. Every swapped tile makes one out-and-back round trip per loop; no tile passes through another (asserted).
- Audio:
  - AUDIO_OK; earshot timeline −16.2 LUFS integrated, true peak −1.9 dBTP. One 0.3 s drop and a 0.4 s tail.
  - earshot match: swaps vs "wooden block hit" **strong** (z +4.0, ranked #1 of 322). Chime vs "a music box chime" plausible (z +2.8).
- **Weak spot:** the loudest accent is the burst click at 0:07.96, not the payoff chime.
- Cost tier T1 (24 rigid tiles). Estimate ~25–35 min, not benchmarked.

![SWAPROSE-01](img/2026-12-09-afternoon-SWAPROSE-01.jpg)

## Notes
- No engine changes. The jobs use satlib and the V29 sound library as on main.
- Assets as before: `white_maple_veneer`, `black_walnut_veneer_01`, `cherry_veneer`, `teak_veneer`, `fabric_leather_02`, downloaded at build time on the PC. Procedural fallbacks are in place.
- SUNBURST and SWAPROSE both use the TRUCHET tray. If you want variety in the feed, post them apart.
