# Design run 2026-12-01 (afternoon): POPRING-01, SANDTABLE-01

**Result: 2 new jobs pushed to the render queue, not 3.** Both passed every gate. I didn't build a third job. Every remaining candidate (bubble wrap, memory foam, wax seal) scored photoreal achievability 3: clear film, open-cell foam and poured wax are exactly the materials that read as "Looks CGI". After ROSETTE-01 and FERRO-01 got 2/10, two jobs I trust seemed better than three with one likely repeat. Scores are in `reports/work/POPRING-01-score-table.md`.

Timing: the last design push before this run was 2026-12-01 12:50 UTC (held run), and no other run was in progress. This run started 19:38 UTC.

## How your feedback changed this batch
| Review | What you said | What changed |
|---|---|---|
| DOMES-01 approve 8 | Photoreal, Super satisfying, **Want more like this** | POPRING-01 is in the same family (silicone pop-it, soft suction pops, a pattern revealed by what *doesn't* pop) with a new mechanism (turntable + tonearm follower wheels) and a new payoff shape (spiral). Both jobs reuse DOMES' lighting recipe: low back window, front fill, warm rim. |
| THREAD-01 reject 5 | sound 1, lighting 3, payoff 3, Boring | No metal clicks anywhere: soft pops, low thuds and sand hiss at −15 to −24 dB. Dropped the softbox/strip look. Both payoffs are big shapes that fill the frame (pinwheel, five-petal rose), not a thin engraved line. |
| ROSETTE-01 / FERRO-01 reject 2 | Looks CGI, Weird object, Boring, Too slow, Too busy, "doesn't look photorealistic at all" | SANDTABLE-01 has no studio sweep under the hero: the table stands on a real leather desk dyed deep teal. Sand, walnut and leather are Poly Haven scans (`dense_sand`, `black_walnut_veneer_01`, `fabric_leather_02`). POPRING-01's turntable is the scanned walnut too. Both objects are things people know: a pop-it on a record-player style turntable, and a Sisyphus-style sand table. |
| SORTER-01 approve 7 | Super satisfying, Weird object, lighting 4 | Every mechanism is a familiar form: a tonearm, follower wheels, a comb on the rim, a magnet-driven ball. |
| VORTEX-01 | too fast | POPRING: one slow 6.5 s turn. SANDTABLE: ball at ~6 mm/frame, one petal per 1.2 s. Payoff holds 1.1 s and 1.4 s. |
| Brand rule | "make it fancy, engraved" | POPRING: debossed into the silicone (moulded). SANDTABLE: holly inlay set into the walnut rim (gilt and flush brass were tried first and were illegible in the shade). Check 20 PASS on full-res crops. |

## POPRING-01 — Marigold Pop-It Turntable
A round marigold silicone pop-it (91 domes) sits on a walnut turntable. Five brass follower wheels on a tonearm ride its rings through one slow turn. They press every dome through with a soft pop, lifting over a three-arm spiral. The tonearm then swings aside to reveal the raised pinwheel in a field of glowing cups. The cups spring back in a ripple from the centre, the arm swings back in, and the wheels drop for the next turn.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| POPRING-01 | 16.1 | 4.48 | **PICK** |
| BUBBLEWRAP-01 | 16.1 | 4.14 | photoreal 3 (clear film) |
| WAXSEAL-01 | 2.1 | 4.00 | photoreal 3 |
| MEMFOAM-01 | 1.4 | 3.71 | photoreal 3 |
| SPRINGS-01 | 10.4 | 3.81 | REJECT (payoff 2) |

- PALETTE CHECK: hero #F2A93B vs background #1E3F66: complementary (179°), luminance 5.37:1, chroma 0.147/0.078 → PASS (luminance-carried)
- Measured (gate 18, half-res f228): 172°, 1.5:1, chroma 0.101/0.062 → PASS (hue-carried, warm rim present)
- Beats PASS (max gap 1.33 s), precheck PASS (incl. brand_crafted)
- Photoreal gate, fixes made along the way (FAILs first):
  - Washed-out exposure, with the window reflecting as a white slab on the tray. Fixed: window lowered to 12 cm so its reflection falls off the tray.
  - A six-petal flower built from rings with different dome counts came out ragged. Fixed: a three-arm spiral.
  - A fixed bridge hid the centre at the payoff. Fixed: tonearm swing.
  - The arm swung out of frame. Fixed: 50° swing.
- Final gate: PASS.
- loop_verify images f1 vs f301: mean_abs 0.0 → PASS; max_loop_error < 1e-9 (turntable, arm, wheels, 91 dome states).
- Audio OK (63 pops, 63 springs; peak −12.4 dBFS). Cost tier T1 (shape keys, SSS silicone); estimate ~60–80 min on the RTX 3060, not benchmarked.

![POPRING-01](img/2026-12-01-afternoon-POPRING-01.jpg)

## SANDTABLE-01 — Kinetic Sand Table Rose
A polished steel ball on a walnut sand table ploughs a five-petal rose through fine raked rings, one petal at a time. The rose is held. Then a brass comb lowers and the sand dish turns once under it, combing the rose back into rings (half rose, half rings mid-turn). The comb lifts and the ball sets off again.

- Concept score: 4.57, **PICK** over the same pool (table in `reports/work/SANDTABLE-01-score-table.md`).
- PALETTE CHECK: hero #EDE3D1 vs background #1A5C66: split-complementary/triadic (127°), luminance 5.97:1, chroma 0.026/0.066 → PASS (luminance-carried)
- Measured (gate 18, half-res f200): sand vs back wall 3.05:1, vs rear desk 3.49:1, vs front desk 4.5:1 → PASS
- Beats PASS (max gap 1.4 s), precheck PASS
- Photoreal gate, fixes made along the way (FAILs first):
  - `sand_01` scan carried dark rock blotches. Fixed: `dense_sand` grain over a pale ivory base.
  - Grooves too shallow to read. Fixed: 3 mm grooves with 1.4 mm berms.
  - The table floated over a teal studio sweep ("CG studio"). Fixed: it now stands on a scanned leather desk dyed deep teal.
  - Boolean slivers smeared the rim's shading. Fixed: flat-shaded top.
  - The rim was pinkish. Fixed: walnut tint.
  - Leather glare from the back window, and contrast measured 1.1–2.9:1. Fixed: matte leather, window moved ~1 m back, darker dye, field light dimmed.
  - A snooted top key flattened the relief. Fixed: removed.
  - Gilt and brass marks were illegible. Fixed: holly inlay.
- Final gate: PASS.
- loop_verify pc2 (sand cache, sample 300 vs 0): max 0.0 m → PASS; images f1 vs f301: mean_abs 0.0 → PASS.
- Audio OK (peak −17.0 dBFS, soft hiss + low thuds). Cost tier T1 (heightfield PC2 cache, ~117 MB written at build time on the PC). Estimate ~50–70 min, not benchmarked.

![SANDTABLE-01](img/2026-12-01-afternoon-SANDTABLE-01.jpg)

## Notes
- No engine changes this run: both jobs use satlib as it is on main (`colour_field`, `engrave_brand`, `mat_pbr`, `rig_window_bounce`).
- Poly Haven assets download at build time on the PC: `black_walnut_veneer_01`, `dense_sand`, `fabric_leather_02`. Procedural fallbacks are in place if a download fails.
