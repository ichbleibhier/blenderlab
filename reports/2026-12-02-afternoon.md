# Design run 2026-12-02 (afternoon): POPBOX-01, SPIRALRUN-01

**Result: 2 new jobs pushed, not 3.** Both pass every gate. I did not build a third. Contrast and sound work on SPIRALRUN took most of the run, and every remaining candidate (bubble wrap, wax seal, springs) scores photoreal achievability 3 or has a weak payoff. Score tables are in `reports/work/POPBOX-01-score-table.md` and `SPIRALRUN-01-score-table.md`.

Timing: the previous design push was 06:31 UTC, more than 4 h before this run fired (19:38 UTC). No run was in progress.

## How your feedback changed this batch
| Review | What you said | What changed |
|---|---|---|
| POPRING-01 9/10, DOMES-01 8/10 "Want more like this" | photoreal, materials | POPBOX-01 keeps the coral silicone dome engine but adds a new mechanic: felt hammers pop the domes and **every pop plays a music-box note**. The payoff is a heart. |
| CLAYDIMPLE-01 7, TILESLIDE-01 7, PADLOCK-01 5 (sound 7–8) | "Great sound", "Love the materials" | V29 library sound stays: real recorded takes only, soft_material_ok on silicone, a hush before each payoff. |
| PADLOCK-01 payoff 4, "Boring"; "texture on the lock's top is messed up" | | Both payoffs are big and readable at phone size: a heart filling the sheet, a full rainbow row of seven marbles. I didn't touch PADLOCK. |
| CANESLICE-01 2/10 "Loop jumps" | | Both loops are verified numerically: f1 vs f301 mean_abs 0.0, and satlib.max_loop_error < 1e-9 is asserted in the build. |
| ROSETTE/FERRO "Looks CGI", SORTER "Weird object" | | Familiar objects only: a pop-it music box and a brass marble spiral desk toy. |
| Brand rule | crafted, never glowing | POPBOX: debossed into the silicone. SPIRALRUN: flush brass inlay on the walnut base's front face. Check 20 PASS on full-res crops for both. |

## POPBOX-01 — Pop-It Music Box Heart
A brass carriage with seven felt-tipped hammers steps row by row over a 7×7 coral silicone pop-it. Each hammer that strikes pops its dome through and plays a pentatonic music-box note. After seven rows the carriage glides off. After a 0.35 s breath, a chime reveals an upright heart of popped cups framed by the domes left standing. The cups then spring back in a ripple from the centre, and the carriage slides slowly home.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| POPBOX-01 | 16.1 | 4.48 | **PICK** |
| SPIRALRUN-01 | 3.3 | 4.33 | second pick |
| BUBBLEWRAP-01 | 12.5 | 3.62 | photoreal 3 |
| WAXSEAL-01 | 2.1 | 3.62 | photoreal 3 |
| SPRINGS-01 | 10.4 | 3.24 | REJECT (payoff 2) |

- PALETTE CHECK: hero #E8735A vs background #1E4D3A: split-complementary/triadic (131°), luminance 3.23:1, chroma 0.151/0.061 → PASS (luminance-carried)
- Measured (gate 18, half-res f192): sheet vs green field 2.63:1, hue-carried → PASS. Sheet vs tray 5.52:1 → PASS.
- Beats PASS (14 beats, max gap 1.1 s, payoff hold 1.1 s); precheck PASS (incl. brand_crafted).
- Photoreal gate, fixes made along the way (FAILs first):
  - Tall rail walls boxed the sheet in. Fixed: low rails on posts.
  - The white granite tray glared. Fixed: a shorter tray.
  - The first sound mix was tagged "machine gun / gunshot" by earshot. Fixed: strikes 3 frames apart, pops at −23 dB under the notes, a slower ripple capped at 2 per 100 ms.
- Final gate: PASS.
- Check 20: the deboss is crisp and legible on the full-res crop.
- loop_verify images f1 vs f301: mean_abs 0.0 → PASS; max_loop_error < 1e-9.
- Audio: AUDIO_OK.
  - earshot timeline: −16.0 LUFS integrated, true peak −2.0 dBTP. One gap: 0:05.65, 0.3 s, the intended breath before the payoff. Section tags: "cheerful ukulele music?, glockenspiel". Strongest accent: the payoff chime at 0:06.00, +48 dB.
  - earshot match: payoff chime vs "a music box chime" **strong** (z +3.2). Row notes (1–3 s) 95 % "glockenspiel" vs 5 % "music box notes" (same family).
  - **Weak spot:** the reset ripple (7.1–8.2 s) does not match "soft rubber pops". Forced choice: 69 % popcorn popping, 21 % machine gun. It may still sound a bit rattly.
- Cost tier T1 (49 dome shape keys, SSS silicone). Estimate ~60–80 min on the RTX 3060, not benchmarked.

![POPBOX-01](img/2026-12-02-afternoon-POPBOX-01.jpg)

## SPIRALRUN-01 — Rainbow Marble Spiral
Seven glass marbles with opal cores, red to violet, leave a port at the top of a brass column, one every 22 frames. They roll down three turns of a brushed-brass spiral and click one by one into a row on the straight tray, each click a step higher in pitch. After a 0.4 s hush, a small bell marks the completed rainbow row, held 1.1 s. Then the end stop flips down, the marbles roll off into the base one by one, and the stop swings back. The first marble is already rolling out on frame 1.

- PALETTE CHECK: hero #D2AA58 vs background #0A2350: complementary (178°), luminance 7.03:1, chroma 0.111/0.088 → PASS (luminance-carried)
- Measured (gate 18, half-res f236):
  - column vs field 2.87:1, hue-carried → PASS
  - left coils vs field 2.0 and 1.58:1, hue-carried → PASS
  - tray rail vs base 4.81:1 → PASS
  - marbles vs base 3.18–5.22:1 → PASS
- Beats PASS (17 beats, max gap 1.1 s, payoff hold 1.1 s); precheck PASS (incl. brand_crafted).
- Photoreal gate, fixes made along the way (FAILs first):
  - The walnut read salmon. Fixed: ebonised walnut.
  - The marbles were too small to read. Fixed: 21 mm.
  - A white blob on the granite (the cool rim light mirrored). Fixed: the rim, key and bounce card are hidden from glossy.
  - Glass vane planes were visible. Fixed: removed.
  - The glass marbles rendered dark. Fixed: opal cores.
  - The walnut track was 1.2:1 against the field. Fixed: a brushed-brass track.
  - The brass reflected darkness (1.5:1). Fixed: tall highlight strips, a low bar and a brighter HDRI.
  - Blue and violet marbles were 2.5:1 on the walnut. Fixed: a darker base.
  - Frame 1 was still. Fixed: the first release moved to f1.
  - The payoff hold was 0.77 s. Fixed: the end stop drops 10 frames later.
  - Check 20 FAILED first: a pale holly mark on the base top was blurred and read almost like glowing text. Fixed: flush brass inlay on the front face, f/14.
- Final gate: PASS.
- loop_verify images f1 vs f301: mean_abs 0.0, max 0.0 → PASS; max_loop_error < 1e-9 (asserted in the build).
- Audio: AUDIO_OK.
  - earshot timeline: −17.7 LUFS integrated, about 1.7 LU under the −16 target because make_audio's 6 dB limiter cap held it there. True peak −1.3 dBTP.
  - Gaps: 0:07.05, 0.4 s, the intended hush before the payoff, and 0:09.30, 0.3 s, before the reset.
  - The marble clicks are tagged "glass clinking" in the timeline (strongest accent at 0:04.95, +22 dB).
  - earshot match: payoff vs "a small bell" plausible (z +2.9, 57 % forced choice). Rolling vs "marbles rolling" plausible (z +2.5, ranked #4), but the forced choice prefers "crackling fire".
  - **Weak spot:** one click window (4.9–5.15 s) matched "chat message pop" 97 % rather than "glass clinking". Some clicks may sound a little like UI pops.
- Cost tier T1 (rigid keyframes, no caches). Estimate ~40–55 min on the RTX 3060 (glass transmission adds a little), not benchmarked.

![SPIRALRUN-01](img/2026-12-02-afternoon-SPIRALRUN-01.jpg)

## Notes
- No engine changes. Both jobs use satlib and the V29 sound library as they are on main.
- Poly Haven assets download at build time on the PC: `black_walnut_veneer_01`, `studio_small_09`. Procedural fallbacks are in place.
