# Sound-system test run 2026-12-02: TILESLIDE-01, PADLOCK-01, CLAYDIMPLE-01

Three new jobs, each with a different sound identity, built on the V29 sound library (commit 87258d1). All three pass the visual gates, the beat check, precheck, the palette and contrast checks, and loop_verify. Each audio.wav was made by make_audio.py with AUDIO_OK.

**Not done: earshot.** Installing earshot (torch + `earshot[listen,measure]` from GitHub + `earshot doctor --fetch`) was blocked by this session's permission system, so `earshot timeline` and `earshot match` were not run. In their place I measured each audio.wav myself: the per-frame loudness envelope (hush before the payoff, dead gaps, and onsets against the events). Those numbers are below and are labelled as mine, not earshot's. I make no claim that anything sounds pleasant; please listen on the phone.

## How your feedback changed this batch
- **POPRING-01 approve 9** (sound 9, "Loved it just the materials didn't clash well"). Restrained palettes: cobalt/white tiles with walnut and brass; brass on polished black granite against ink blue; porcelain clay with walnut, brass and teal leather. No competing saturated colours.
- **SANDTABLE-01 approve 8** (lighting 9, but "Too fast", motion 4, sound 2 "Bad sound"):
  - CLAYDIMPLE reuses SANDTABLE's set and light with a slower action (one press per 0.73 s).
  - Tiles now slide for ~1.4 s each, after the first build had them visible for 7 frames.
  - Every sound comes from the library (no legacy synth).
- **CANESLICE-01 reject 2** ("Loop jumps", "Looks CGI", "weird knife object", "weird scene"):
  - Only familiar objects: tiles in a tray, a combination padlock, a pestle on a sand-table style turntable.
  - Every loop is verified on rendered frame 1 vs 301 (mean_abs 0.0 for all three).
  - Each object jump (a tile returning up-slope, the dish wrapping 360°) happens out of frame or at rest.
  - CANESLICE passed loop_verify too, so its visible "jump" was most likely the cane sliding back 4 mm under the blade at each cut. Jobs now avoid in-frame swaps entirely.
- **THROW-01 "too harsh, doesn't sound like clay".** The clay job uses only `soft_material_ok` clips. I checked every take against the catalogue and removed `clay_lift_soft_3`, all five `dough_slap_soft` takes (harshness 3.3–6.6, not soft-OK), `sand_slice_soft_1-3`, three `sand_pour` takes and `tick__soft` (harshness 9).

## 1. CLAYDIMPLE-01 — soft / wet (call and answer)
A brass pestle on a tonearm presses a flower of eight dimples (a centre and a ring of seven) into porcelain clay on a walnut sand table. Each press is a low wet squish, answered by a softer suction as the pestle lifts. The finished flower is held, with a soft bloom after a breath. Then a brass scraper smooths the clay as the dish turns once.

| Cue | Takes (all soft_material_ok) | Gain | Notes |
|---|---|---|---|
| clay_press | `earshot/built/clay_squish_soft_0-4` (5) | −11 | the call: low, wet (fit z 2.35–4.87, p_real 0.86–0.98) |
| clay_lift | `clay_lift_soft_0,1,2,4` (4) | −15 | the answer, +2 semitones |
| carriage_glide | `slide__panel_1-3` | −27 | |
| spiral_bloom | `proc/payoff_bloom_*` + layer `felt_piano C5` ×3 | −19 / −23 | soft payoff bloom |
| scraper_slide | `whoosh__soft_1-3` | −24 | reset |
| scraper_down | `thump__soft_2,3`, `thump__door_1` | −15 | reset |
| clay_smooth | `sand_slice_soft_0,4`, `sand_pour_02,07` | −15 | reset texture, distinct identity |
| scraper_up | `whoosh__airy_1-3` | −26 | |

`_mix` room 0.09.
- **AUDIO_OK:** loudness ≈ −16.1 LUFS, sample peak −2.0 dBFS, limited by the loudness target (not the 6 dB cap).
- **My envelope check:** 0.53 s hush (≤ −18 dB re peak) before the bloom. No gaps over 0.5 s. 19 of 23 onsets within 2 frames of an event.
- **Creative moves:** call and answer; silence as a beat (the breath before the bloom); one identity per phase (clay / bloom / scraper sand).
- **Visuals:**
  - Contrast (half-res f195): 3.38, 3.81 and 4.99:1 against the back wall, the rear desk and the front desk → PASS.
  - Beats PASS (max gap 1.4 s); precheck PASS.
  - Loop: images mean_abs 0.0; pc2 max 0.0 m.
  - FAILs fixed on the way: dimples too small/sparse (pestle 30 mm, flower layout); a scraper shadow over half the clay (it now retracts over the rim); stacked ridge rings (the press is now built on the clay state at press start); the arm hiding a dimple (half-step index).
- ![CLAYDIMPLE-01](img/2026-12-02-audio-test-CLAYDIMPLE-01.jpg)

## 2. TILESLIDE-01 — repeated parts (rising scale)
Nine hand-painted azulejo tiles slide down a tilted walnut tray. Each seat plays the next C-pentatonic marimba note (C4 D4 E4 G4 A4 C5 D5 E5), panned by lane. The ninth tile slides in silence after a 0.9 s breath, completes the cobalt medallion on G5, and resolves to a celesta/crotales/glockenspiel C6. A brass gate then drops and the tiles slide away.

| Cue | Takes | Gain | Notes |
|---|---|---|---|
| tile_seat | `kenney impactPlate_light_000-004` (5) + layer `marimba C4..G5`, `sequence: true` | −16 / −15 | rising scale, one note per tile; pan −0.55 / 0 / +0.55 by lane |
| tile_slide | `slide__panel_1-3` | −22 | the ninth slide is silent |
| medallion_complete | `celesta C6`, `crotales C6`, `glockenspiel C6` + `payoff_bloom` | −17 / −24 | resolves to the high root |
| gate_drop | `lock__key_1-3` | −17 | reset |
| tiles_exit | `whoosh__soft_1-3` + `drawer__slide_1-3` | −15 / −21 | reset |
| gate_rise | `whoosh__airy_1-3` | −24 | |
| gate_latch | `lock__latch_1-3` | −14 | |

`_mix` room 0.08. The first build used vibraphone notes, which rang so long there was no hush; marimba decays fast enough.
- **AUDIO_OK:** ≈ −16.7 LUFS, peak −2.0 dBFS, limited by the loudness target.
- **My envelope check:** 0.47 s hush (≤ −18 dB re peak) before the ninth seat. The level falls from −13 to −40 dB re peak over the 0.6 s before frame 185. No gaps over 0.5 s. 16 of 22 onsets within 2 frames of an event; the others are note re-attacks under ringing tails.
- **Creative moves:** rising scale resolving to the root; stereo travel (pan by lane); silence as a beat (the silent ninth slide).
- **Visuals:**
  - Contrast: tiles vs lanes 5.0:1 → PASS.
  - Beats PASS (max gap 1.43 s); precheck PASS; loop mean_abs 0.0.
  - FAILs fixed on the way: slides too fast to see; an empty frame at the loop point; grey petal wash and vector-perfect painting (now pale cobalt wash, brush wobble, patchy brush load).
- ![TILESLIDE-01](img/2026-12-02-audio-test-TILESLIDE-01.jpg)

## 3. PADLOCK-01 — precise metal mechanism (layered recordings, texture bed, distinct reset)
A brass four-wheel combination padlock on polished black granite. The wheels tick detent by detent onto 2-5-8-0, one wheel at a time. After a 0.5 s breath the steel shackle springs open (held 2.0 s). It is then pressed shut with a magnet clack, and the wheels scramble under a soft whir.

| Cue | Takes | Gain | Notes |
|---|---|---|---|
| wheel_tick | `tick__metal_1-3` + layer `toggle__rocker_off_1-3` | −17 / −26 | body + quiet texture; pan per wheel |
| wheel_seat | `lock__latch_1-3` + layer `tick__metal` | −17 / −20 | |
| wheel_whir | `built/thread_spin_soft_0-4` | −14 | continuous bed under wheels 1–2 (3 s clips, ending before the pop) |
| shackle_pop | `lock__latch_1-3` + layer `kenney impactMetal_light_*` | −14 / −19 | payoff |
| unlock_bell / hold_shimmer | `crotales`/`glockenspiel`/`celesta` C6 and E6 | −21 / −28 | quiet sweetener under the hold |
| shackle_swing | `whoosh__airy_1-3` | −25 | |
| shackle_close | `built/magnet_clack_0-4` | −14 | distinct reset sound |
| scramble_whir / scramble_tick | `thread_spin_soft` / `tick__metal` | −15 / −24 | |

`_mix` room 0.10.
- **AUDIO_OK:** ≈ −16.9 LUFS, peak −2.0 dBFS, limited by the loudness target. The first mix hit the 6 dB limiter cap at −18.8 LUFS; the continuous whir bed and lower transient gains fixed that without pushing the limiter.
- **My envelope check:** 0.47 s hush (≤ −18 dB re peak) before the pop. No gaps over 0.5 s after adding the quiet hold shimmers. 31 of 32 onsets within 2 frames of an event.
- **Creative moves:** layering (body + quiet texture); a continuous texture bed; stereo travel (wheel 1 → 4); material reveal (metal ticks give way to a glass-like crotales at the unlock).
- **Visuals:**
  - Contrast: brass vs wall 3.08:1 and vs granite 4.99:1 → PASS. A soft sheen in the bottom-right granite corner measures 2.38:1, off the action.
  - Beats PASS (max gap 2.03 s, inside the payoff hold allowance); precheck PASS; loop mean_abs 0.0.
  - FAILs fixed on the way: a broken shackle leg; the lock too small; a sunburst knurl; green wall and walnut desk contrast (brown-on-brass); white reflection blobs (the bounce card and rim light) in the granite.
- ![PADLOCK-01](img/2026-12-02-audio-test-PADLOCK-01.jpg)

## Notes
- Takes per event type ≥ 3 for every cue except deliberate single-file layers (the per-tile note sequence). Pan follows the object on every positional cue; CLAYDIMPLE's presses are centred because the pestle always presses at the arm, at centre-back.
- Cost tier T1 for all three. CLAYDIMPLE writes a ~117 MB PC2 cache at build time on the PC. Estimates on the RTX 3060: 40–60 min (TILESLIDE), 35–50 min (PADLOCK), 55–75 min (CLAYDIMPLE); not benchmarked.
