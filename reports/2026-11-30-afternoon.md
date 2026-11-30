# Design run 2026-11-30 (afternoon)

Three new seamless 10 s jobs (300 frames, 30 fps, 1080×1920). Each was tested as a scene build on bpy 4.2.0, checked with a quarter-res sheet, passed the half-res (540×960, 64 spp) photoreal gate, and passed a numeric loop check (frame 301 vs frame 1) and `make_audio.py` (AUDIO_OK, no missing sounds).
These are rebuilds of the three concepts from the earlier afternoon run, which were lost because that session could not push.

## Reviews read (reviews/*.json)

| Job | Decision | Overall | Dims | Liked | Disliked | Note (verbatim) |
|---|---|---|---|---|---|---|
| PINART-01 | approve | – | – | – | – | – (FEEDBACK.md: "looks amazing") |
| STRATA-01 | approve | 8 | – | Photoreal, Super satisfying, Love the materials, Great sound | – | – |
| THROW-01 | approve | 6 | photoreal 7, satisfying 7, payoff 4, sound 2 | Photoreal, Great lighting, Perfect loop | – | "Sound isn't good, doesn't sound like clay it's too harsh of a noise" |
| VORTEX-01 | approve | 5 | motion 3, satisfying 3, payoff 1 | Photoreal | Boring | "The balls are too fast you can barely see them spin around the hole into the vertex" |

Approve rate 4/4. Photoreal is liked in 3 of 4 reviews and scored 7. The weak dimensions are **payoff** (avg 2.5), **sound** (2), and **motion and satisfying** on VORTEX (3).

## How your feedback changed this batch
- **"The balls are too fast you can barely see them…" (VORTEX-01)** → GALTON-01 runs at a readable pace: about 4 frames per pin row on a tilted board, about 9 releases a second. The 51 balls are checked numerically so they never overlap in the stream. GIMBAL-01's ring moves take 26–40 frames each.
- **Payoff 1 and 4 (VORTEX, THROW), "Boring"** → every job builds to a clear, visible payoff:
  - GALTON-01: the stacks fill an inlaid brass bell curve exactly.
  - GIMBAL-01: all four rings lock flat into concentric circles three times, the last time after a full-turn cascade.
  - FLIPTILE-01: whole-field reveals (diagonal sweep, ripple, spiral, row cascade).
- **"Too harsh of a noise" (THROW-01)** → no `slice` or `wire_*` sounds. High clicks are quiet (−18 to −24 dB, capped per 100 ms). Rounded `pop`, `thud` and `glide` carry the main beats, and each phase has its own sound.
- **PINART-01 is the favourite, and STRATA-01 got "Love the materials"** → FLIPTILE-01 borrows PINART's family of mechanics (a field of identical precision parts moving as one, with shape reveals) without cloning it. All three use scanned walnut, brass and chrome on dark premium surfaces.

## New jobs

### GALTON-01 — Walnut Galton Board
- **Concept:** a tilted walnut board with a lattice of brass pins. 51 chrome bearings come out of a brass hopper, bounce left or right pin by pin, and stack in 11 walnut bins until they meet an inlaid brass bell curve. Then a brass gate rod lifts, the stacks roll into the drain slot, and the rod drops back.
- **Why it should satisfy:** order emerges from randomness, the target curve gets filled exactly, and the drain is a tidy reset.
- **Set and lighting:** walnut desk with a dark leather blotter, theatrical spot, `music_hall_01` HDRI for reflections. "satisfy.exe" is engraved with dark fill in a brass plate on the header.
- **Gate:** PASS on pass 3, frame 194 (the full curve).
  - Fixed: board too small in frame; long pin shadows reading as streaks (key light moved more frontal); bell-curve wire too thin to read; walnut too pale; board floating about 1 mm above the desk.
  - Remaining compromise: the walnut is a little uniform.
- **Loop:** analytic paths as a function of loop time. Point cache max |f301 − f1| = **0**; all transforms are identical.
- **Ball spacing:** minimum 7.36 mm for an 8 mm ball. The 0.4 mm touch happens only at the hopper mouth.

### FLIPTILE-01 — Flip-Tile Field
- **Concept:** 135 two-faced tiles (walnut on one face, brushed brass on the other) on polished steel axles in a walnut tray lined with black felt. Four programs flip the whole field: diagonal sweep, ripple from the centre, inward spiral, and row cascade.
- **Loop mechanics:** each tile makes exactly 4 half-turns per loop, always in the same direction. Frame 1 lands in the middle of the cascade.
- **Why it should satisfy:** a PINART-style field reveal, with a crisp material switch from wood to metal.
- **Gate:** PASS on pass 5, frame 219.
  - Fixed: a granite floor with tile seams that read cheap (replaced by a leather blotter on a walnut desk); a blown specular square from the rim light; olive-tinted brass (HDRI rotated); identical smudge patterns on every tile (now randomised per tile); brand plate not legible.
- **Loop check:** max diff **1.0e-6** (float precision).

### GIMBAL-01 — Nested Gimbal
- **Concept:** four nested flat-band rings (polished brass, satin steel, brass, blued steel) hang on visible brass pivot pins in a brass yoke, on a walnut plinth with a black-marble cap. There is a mirror-chrome core and an engraved degree scale on the outer ring. The rings fold through half-turns, open into a 3-D cage, lock flat with a detent click three times, and finish in a staggered full-turn cascade.
- **Why it should satisfy:** precise mechanical alignment and a visible mechanism.
- **Set:** `music_hall_01` bokeh background, which is premium and not empty.
- **Gate:** PASS on pass 3, frame 133.
  - Fixed: walnut that read as pink laminate (now natural walnut veneer, darker); brand engraving not legible (bigger plate and text); marble cap too light.
- **Loop:** every ring turns an integer number of full turns, and the angles are unwrapped so nothing jumps at the wrap. Max diff **5e-7**.

## Stills (half-res, 64 spp)
![GALTON-01](img/2026-11-30-afternoon-GALTON-01.jpg)
![FLIPTILE-01](img/2026-11-30-afternoon-FLIPTILE-01.jpg)
![GIMBAL-01](img/2026-11-30-afternoon-GIMBAL-01.jpg)

## Notes
- Textures and HDRI (CC0 Poly Haven): `natural_walnut_veneer`, `brown_leather`, `marble_01`, `granite_tile`, `music_hall_01`. The builds download them on the PC exactly as earlier jobs do.
- No changes to satlib, the runner or any existing job.
