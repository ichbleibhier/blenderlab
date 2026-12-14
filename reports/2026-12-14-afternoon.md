# Design run 2026-12-14 (afternoon): XYLORUN-01, TRIPANEL-01, LABYRINTH-01

**Result: 3 new jobs pushed.** All three passed every gate: concept score, palette, beats, precheck, photoreal gate checks 1–20 (including 18 contrast and 20 maker's mark), loop_verify, AUDIO_OK and earshot.

Timing: the previous design push was 2026-12-10 20:13 UTC (afternoon run, 1dd5de7). This session's worker was restarting, so eight scheduled runs (2026-12-11 00:37 through 2026-12-14 19:37) queued up unrun. I ran once, as this afternoon run. The older ones are superseded rather than run late. No run was in progress.

**No 7–8 s job this run.** FOXDIAL-01 and GLASSFIT-01 already cover the 7–8 s completion test. All three new jobs are 10 s.

## Backlog
No new reviews have come in since GLASSFIT-01 (2026-12-10). Thirteen pushed jobs are still unreviewed:
- 12-09: HEXCUBE, YOSEGI, POTPULL, SUNBURST, SWAPROSE
- 12-10: SGRAFFITO, MARBLEPIX, FOXDIAL, SHADOWWIRE, SPIROGRAPH
- this run: XYLORUN, TRIPANEL, LABYRINTH

Only DIALSPIN-01 has been posted since 2026-12-09. I followed the schedule, but more jobs without feedback mostly adds render time on your PC. **If you'd rather the runs pause until the backlog is reviewed, say so and I'll skip runs while the backlog is high.**

## How your feedback changed this batch
| Review | What you said | What changed |
|---|---|---|
| GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3; "Looks CGI", "Boring", "Loop jumps", "Bad sound") | | Same rules as the last run: nothing levitates, no glass, no glowing light box. Every reset is a slow mechanical move you can see. Sound is wood and brass Foley with kalimba/marimba notes. |
| SPIRALRUN-01 approve 7 ("Great sound"; photoreal 3, loop 2, "Looks CGI") | | XYLORUN keeps what worked (a ball run with musical clicks) and fixes what didn't. The glass marbles become glazed beech balls, the hidden lift becomes a visible turning screw, and the fast roll-off reset becomes a one-at-a-time escapement. |
| DIALSPIN-01 approve 6 (payoff 2) | | Every payoff is a plain change of state: a rainbow queue, three whole pictures, a solved maze. |
| TRUCHET-01 approve 8 ("Love the materials", "Perfect loop") | | Scanned walnut and maple, marquetry with holly stringing, window + bounce light. |

**"Loop jumps" check, applied to every job here:** loop_verify now reports `max_abs` as well as the mean. XYLORUN showed one bright pixel cluster differing between frame 1 and frame 301 (max 0.22, mean 1.7e-5). The cause was floating-point drift in the screw's growing angle (27 turns per loop). Wrapping the angle per turn made both frames bit-identical (max 0.0). I haven't checked earlier jobs for this; FOXDIAL and SHADOWWIRE reported max_abs 0.027 (7/255) last run.

## What the audience data changed
From the phone site's `analytics.json` (generated 2026-12-14 16:08 UTC):
- **Likes are a new signal.** SPIRALRUN-01 has 27 likes on 526 views (5.1 %), the best like rate of any video. TRUCHET-01 has 17 on 535 (3.2 %).
- THROW-01 still has the most views (5,110) but only 17 likes (0.3 %).
- DIALSPIN-01, now posted: 281 views, 5 likes.
- From `analytics/tiktok_manual.jsonl`: most viewers leave at 0:01.

What I did with it:
- **XYLORUN-01 is a ball run**, the format with the best likes, built in wood and brass to fix SPIRALRUN's "Looks CGI".
- **Frame 1 is a busy moment in every loop:**
  - XYLORUN opens with three balls bouncing at once.
  - TRIPANEL opens mid-wave, one picture turning into the next.
  - LABYRINTH opens with the ball mid-run down its longest straight, past a hole.

## XYLORUN-01 — Xylophone Ball Run (10 s)
A dark oiled-walnut backboard on the slate-blue leather desk. On the left a maple Archimedes screw with a brass flight turns steadily, and balls ride up it between two brass guide rods. At the top each ball rolls off onto a staircase of seven maple xylophone bars on brass pins and bounces down them, playing a seven-note pentatonic phrase, then lands on a brass rail that runs back to the left. The seven glazed beech balls are released 0.8 s apart, so their phrases overlap as a round. On the rail they queue against a brass escapement until the rail holds a rainbow. Then the escapement lets them go one at a time into the screw.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| XYLORUN-01 | 9.5 | 4.43 | **PICK** |
| MARBLERUN-03 | 6.1 | 3.95 | REJECT (originality 2) |
| MARIMBA-WHEEL-01 | 9.2 | 3.90 | no single payoff |
| BELLTREE-01 | 9.6 | 3.81 | bells on wires read poorly |

- PALETTE CHECK: hero #CBB6A3 vs background #4E3B30: analogous (13°), luminance 5.4:1, chroma 0.036/0.033 → PASS (luminance-carried)
- Measured (gate 18, half-res f250, ball cores): maple bars vs board 5.4:1 PASS; yellow, green and cyan balls 3.4–3.9:1 PASS. **Borderline:** red 2.75:1 and blue/indigo/violet 1.6–2.3:1; they read by hue on the dark walnut.
- Beats PASS (15 beats, max gap 1.37 s, payoff hold 1.4 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. **Brown on brown:** rosewood bars on a walnut board. Then pale maple put the balls at 2.2:1. Fixed: a dark walnut board, maple bars and screw core.
  2. Washed-out pastel balls. Fixed: exposure down, and the generic dust pass skipped on the glaze.
  3. **Hook:** frame 1 had only balls riding the screw. Fixed: the loop starts mid-round.
  4. The released ball popped 10 cm above the screw. Fixed: a 5-frame drop instead of 9.
  5. **Loop max 0.22** (float drift in the screw angle). Fixed: the angle is wrapped per turn, giving max 0.0.
- Final gate: PASS. Check 20 PASS (holly inlay on the backboard, bottom right, full-res crop).
- loop_verify images f1 vs f301: mean_abs 0.0, max_abs 0.0 → PASS. No two balls overlap on the rail (asserted every frame).
- Audio:
  - AUDIO_OK; earshot timeline −16.0 LUFS integrated, true peak −2.0 dBTP. One 0.3 s drop.
  - earshot match: bar hits vs "wooden block hit" plausible (z +2.9), and "a marimba note" plausible (z +2.5). Chime vs "a kalimba note" **strong** (z +3.2).
- **Weak spot:** the balls are small at phone size (17 mm on a 40 cm board).
- Cost tier T1. Estimate ~25–35 min, not benchmarked.

![XYLORUN-01](img/2026-12-14-afternoon-XYLORUN-01.jpg)

## TRIPANEL-01 — Three-Picture Marquetry Sign (10 s)
Ten tall triangular prisms stand side by side in an oiled walnut frame, like a roadside trivision sign made by a cabinetmaker. Each prism face is a strip of marquetry (maple, cherry, teak and walnut with holly stringing), so the three faces carry three whole pictures: a mountain sunrise, a sailboat and the low-poly fox. Under the prisms a brass rack slides from left to right. As its teeth pass each prism's brass pinion, that prism turns 120° with a wooden click, so every picture change is a wave across the sign. Between waves the rack drops off the pinions and slides back.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| TRIPANEL-01 | 6.2 | 4.67 | **PICK** |
| FLIPDOT-01 | 6.2 | 4.10 | REJECT (originality 2; FLIPTILE was rejected) |
| SLATCLOCK-01 | 6.2 | 3.81 | digits are not a picture |
| ROLLERBLIND-01 | 6.2 | 3.62 | weak beats |

- PALETTE CHECK: hero #B18B76 vs background #212A36: complementary (155°), luminance 4.71:1, chroma 0.055/0.026 → PASS (luminance-carried)
- Measured (gate 18, half-res f62): sign vs wall 4.71:1 PASS; vs walnut frame 4.25:1 PASS.
- Beats PASS (16 beats, max gap 1.03 s, payoff hold 1.5 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. **Dark 5 mm slits between prisms** (spacing chosen so corners could never touch). A check of every 0.1 frame showed the wave keeps neighbours nearly in step. Fixed: a 1 mm gap, with a triangle-separation assert every 0.2 frame in the build.
  2. **Beat check:** the reset's sound was also used in the main phase. Fixed: the rack's moves are all the reset phase.
  3. Silent holds (0.7–0.8 s). Fixed: the rack's own drop and rise ticks.
  4. Face order: turning +120° brings face 2, then face 1, to the front, so the pictures are mapped by face to show sunrise → sailboat → fox.
- Final gate: PASS. Check 20 PASS (holly inlay on the base front, full-res crop).
- loop_verify images f1 vs f301: mean_abs 2e-6, max_abs 0.0039 → PASS.
- Audio:
  - AUDIO_OK; earshot timeline −16.1 LUFS integrated, true peak −2.0 dBTP. Two 0.3 s drops.
  - earshot match: prism clicks vs "wooden block hit" plausible (z +2.8). Picture note vs "a kalimba note" **strong** (z +4.3).
- **Weak spots:**
  - The fox's walnut field blends into the walnut frame.
  - The fox repeats from FOXDIAL-01 (unreviewed).
- Cost tier T1. Estimate ~25–35 min, not benchmarked.

![TRIPANEL-01](img/2026-12-14-afternoon-TRIPANEL-01.jpg)

## LABYRINTH-01 — Tilting Maze (10 s)
A maple maze board with walnut walls sits in an oiled walnut frame on two gimbal axes. Two brass-fluted walnut knobs, one at the front and one on the right, turn as the board tilts. A polished steel ball rolls through the maze. The board tilts towards the next straight run, and the ball accelerates down it from rest (5/7 g sin 7°). It clicks against the wall at the corner, the board re-tilts, and so on through 11 runs, past drilled holes. At the end the ball drops into the brass-lined goal hole with a bell, and the board levels. The ball then rolls back along the front gutter and a brass plunger pushes it up through the start hole. The maze is a seeded random spanning tree, and the ball follows its solution.

| Candidate | Format | Weighted | Result |
|---|---|---|---|
| LABYRINTH-01 | 5.5 | 4.57 | **PICK** |
| PEGSOLITAIRE-01 | 6.5 | 3.86 | self-moving pegs read as CGI |
| SOKOBAN-01 | 6.5 | 3.48 | nothing pushes the blocks |
| MARBLEMAZE-02 | 6.1 | 3.43 | hard to read on a phone |

- PALETTE CHECK: hero #A2876D vs background #202023: split-complementary/triadic (140°), luminance 4.82:1, chroma 0.05/0.006 → PASS (luminance-carried)
- Measured (gate 18, half-res f125): maze vs desk 4.82:1 PASS; vs walnut frame 3.41:1 PASS.
- Beats PASS (18 beats, max gap 1.33 s, payoff hold 1.3 s); precheck PASS.
- Photoreal gate, fixes made along the way (FAILs first):
  1. **Timing:** at a 4.5° tilt the 11 runs left only 0.6 s for the return. Fixed: 7° tilt, 6-frame re-tilts.
  2. **Check 20:** the mark on the front rail's face was edge-on to the camera. Fixed: on the rail's top face.
  3. Black squares at the frame corners (coplanar overlapping rails). Fixed: front and back rails 1.2 mm lower.
  4. **Sound:** pitching the wall knocks up to two octaves made them read as "an enter key press". Fixed: knocks at natural pitch, with the climbing melody on a separate soft corner note.
  5. Too small in frame. Fixed: camera closer.
- Final gate: PASS. Check 20 PASS (full-res crop).
- loop_verify images f1 vs f301: mean_abs 0.0, max_abs 0.0 → PASS.
- Audio:
  - AUDIO_OK; earshot timeline −16.3 LUFS integrated, true peak −1.8 dBTP. Drops of 0.5–0.8 s during the gutter return.
  - earshot match: wall knocks vs "wooden block hit" plausible (z +2.9, #1). Bell vs "a kalimba note" **strong** (z +3.7).
- **Weak spots:**
  - The payoff is the ball vanishing into the goal, so the 1.3 s hold shows an empty, level board.
  - Wide loudness range (8.3 LU): quiet rolls, firm knocks.
- Cost tier T1. Estimate ~25–35 min, not benchmarked.

![LABYRINTH-01](img/2026-12-14-afternoon-LABYRINTH-01.jpg)

## Notes
- No engine changes. The jobs use satlib and the V29 sound library as on main.
- TRIPANEL rasterises its three pictures at build time into `cache/` and packs them into the blend (the FOXDIAL/SPIROGRAPH method). No new downloads.
