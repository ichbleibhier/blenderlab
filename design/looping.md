# Seamless loops — mandatory for every animation (user requirement, 2026-11-29)

Purpose: how to make frame N+1 equal frame 1 for each family, how to make the reset a satisfying beat, and how to prove it numerically.

## Loop recipes by technique (atlas §2.5, §20.4)
| Technique | How it works | Families (atlas) | satlib helper | Reset beat (must have its own sound) |
|---|---|---|---|---|
| **Reverse-state** | the reset is the action undone by a *different* mechanism (halves rejoin, imprint heals under a roller, press lifts and the block reinflates) | 1 soft-body, 3 slicing, 4 press, 11 morphs, 12 cloth, 14 destruction | `stamp_depth_profile` (press → hold → lift → heal) | heal/rejoin/reinflate with a soft suction or click, not a quieter copy of the action |
| **Conveyor / modulo** | identical units enter and leave; at N+1 the composition is the same with the next unit | 4, 5 precision, 6 marble runs, 8 fluids (pour-into-shape), 15 machine | `precision_drop_z`, `extrusion_lengths(cuts)` | the finished piece slides out as the next arrives: a belt step or turntable click |
| **Cyclic math** | every motion is sin/cos or a rotation with an **integer** number of cycles over the loop | 9 music, 10 hypnotic, 16 challenges | `pendulum_wave_angles`, `polyrhythm_angle`, `polyrhythm_events` | the realignment itself is the payoff (all arms on the line, a chord) |
| **Hand-off** | the end state of object A is the start state of identical object B | 2 clay, 5 precision | `loop_phase` for B's offset | B's arrival or seating |
| **Rotation symmetry** | rotate by 360°/n so an n-fold-symmetric scene restores itself | 7 grains (hourglass flip), 10 | integer turns per loop (THROW: 10 turns) | the flip or index click |
| **Cache crossfade** | simulate 2× the duration and blend geometry where motion is invisible | 7, 8 (fluids) | — | **last resort**: say so in the prompt and test the seam at native resolution |

Rules: start the cycle mid-action so the hook is on frame 1; never a fade or jump cut; the reset gets a distinct sound; export frames 1..N only (never duplicate frame N+1).

## Numeric verification with `scripts/loop_verify.py`
- Rendered frames: render frame 1 and frame N+1 with the same seed and settings, then `python loop_verify.py images f0001.png f0301.png` (PASS when mean abs difference ≤ 0.004 on 0..1; V28 rig tests gave 0.0).
- Point caches: write N+1 samples and run `python loop_verify.py pc2 cache/slab.pc2 --frames 300` (PASS when max |sample N − sample 0| ≤ 1e-5 m).
- Keyed values or driver-free curves: dump `{name: [value at f1..fN+1]}` and run `python loop_verify.py series values.json`.
- In the build script itself: `assert satlib.max_loop_error(state_fn, N) < 1e-9` for every analytic motion.

Every video must loop: **frame N+1 must equal frame 1** (geometry, transforms, materials, lights, sound bed). Verify numerically, not by eye.

## Techniques that worked (STRATA / PINART / THROW / PLANE)
- **Reset beat that is itself satisfying** (never a jump cut): e.g. a fresh slab slides in and pushes the cut halves out while the roller returns (STRATA-01, +60 frames); a brass bell-press squashes the vase back into the starting lump (THROW-01).
- **Periodic programs + warm-up physics:** make the driving function periodic (`t mod N`) and simulate one extra period first, keeping the second. The physics state then wraps exactly (PINART-01 pins).
- **Periodic material state:** cumulative changes such as layers removed are made periodic by a shader offset. Stripes are `floor((z - lift)/D) mod 3`, with the lift advancing 3 layers per loop (PLANE-01).
- **Rotations:** spin an integer number of turns per loop (THROW: 60 rpm × 10 s = 10 turns).
- **Mesh caches with re-use:** Mesh Cache modifier `play_mode='CUSTOM'` with a keyed `eval_frame` (0-based sample index, verified) lets one cache show earlier states again, e.g. an untouched slab.
- Start the cycle mid-action so the hook is on frame 1, and run the "pre-roll" (negative time) as the end of the loop.

## Verification (required before packaging)
- Point caches: max |sample(N+1) − sample(1)| == 0 (or < 0.01 mm).
- Evaluated mesh at frame N+1 vs frame 1 (mesh-cache CUSTOM mapping), keyed transforms and visibility at N+1 vs 1, animated shader values mod period.
- Render frames N−10, N, 1, 10 side by side and look for pops.
- Audio: events near the end must not cut off harshly; the factory encodes frames 1..N only (never duplicate frame N+1).
