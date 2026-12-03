# V28 — atlas-driven creative engine: format library, visual-appeal rules, scored concepts + palette pass, seven named rigs, material library, T1 builders, loop verifier, engaged views (2026-11-30)

Source: the user's "Satisfying 3D Animation Reference Atlas — Blender Viral Lab" (30 Nov 2026, 105 pages). (The user asked for "V27"; the report already had a V27 entry from earlier the same day, so this is labelled V28.)

**Creative engine**
- New `references/format-library.json` + `.md`: all 102 atlas formats parsed verbatim (mechanism, beat map, look, light, Foley, cheapest build, loop, tier, pitfalls, twists, key, linked atlas IDs). Fields an entry omits are filled with the atlas §20 family default and listed in `derived_fields` (shown as `*` in the index). Why: candidates now come from a vetted vocabulary instead of being invented from zero.
- New `references/concept-engine.md` + `scripts/concept_lab.py score`: nine scored dimensions (tactile empathy, 1 s hook, beats/s, phone payoff, loop, contrast, material richness, originality, GPU cost) with a photoreal gate; the table is shown to the user and the pick is explained. The older satisfaction × photoreal × ease product is now the tie-breaker.
- Palette pass (Flow A step 4): `concept_lab.py palette` reports the hue relationship, the WCAG luminance ratio and OKLCH chroma, with PASS/FAIL against a stated rule; every prompt carries a PALETTE CHECK line.
- New `references/visual-appeal-rules.md`: the atlas §1C table with its caveats, the same table re-derived from the sidecar with licensed videos excluded (the pastel advantage drops from 3.38M to 1.59M), the warm-glossy-on-cool recipe, texture rules for phone size, how gloss and imperfection are reconciled, and six default palettes that all measure PASS.
- The five beat rules are mandatory in every prompt; the masterclass check grows from 10 to 12 points (beat density + contrast); `concept_lab.py beats` and `precheck` lint them.

**Evidence layer**
- New sidecar `references/atlas-visual-tags.jsonl` (hero material/colour, background colour + family, contrast type, gloss, transparency, emissive, wood, marble, rainbow, licensed_character, format_ids). The 100 atlas rows are byte-identical (sha256 ba20f390…78ce before and after).
- `recommend_lab.py` adds `visual_priors`, labelled weak and descriptive and placed below the user's ratings and own stats; the category recommendations are unchanged (tested).
- `platform-learning.md`: Nov 2026 facts with dates and sources (Shorts public views count every start and replay since 31 Mar 2025; engaged views exclude loops and drive monetisation; first-frame counting for all formats since Aug 2026; the TikTok retention shift is marked unverified).
- `lab.py stats --engaged-views` and `view_definition` are stored separately from public views; `experiment_lab` validates the new field; `adapt_lab` passes it through.

**Best-looking output**
- `satisfaction-lighting.md`: the seven named rigs with exact Blender light types, sizes, energies, angles and colour temperatures; `satlib` adds `rig_leaf_dapple`, `rig_softbox_strip`, `rig_window_bounce`, `rig_gallery_spot`, `rig_rim_backlight` and `kelvin()`. All seven rendered in bpy 4.2.0, and frames 1 and N+1 match pixel for pixel.
- `material-assets.md`: library of 8 materials (mirror steel, brass, walnut, clay, jelly, glass, honey, stone) with shader values, an imperfection layer per material, Poly Haven IDs checked against the live API, and the hard rules that stop textures stretching.
- `photoreal-gate.md`: check 18 (measured hero/background contrast, `concept_lab.py contrast` on the render) and check 19 (phone-size readability). The default verdict is still FAIL.

**Loops and efficiency**
- `looping.md`: recipes per family and technique (reverse-state, conveyor/modulo, cyclic math, hand-off, rotation symmetry, cache crossfade as a last resort) + new `scripts/loop_verify.py` (frame 1 vs N+1 on images, point caches, keyed series).
- `satlib.py` T1 builders, each a pure-math core plus a thin bpy wrapper: pendulum wave, polyrhythm (with events), marble path with energy-correct rolling speed, extrusion, clay emboss heightfield (`build_emboss_slab`), pin field, precision drop, plus `loop_phase` and `max_loop_error`. bpy is now imported defensively so the math is testable without Blender; all 4 existing jobs still build (BUILD_OK on bpy 4.2.0).
- `compute-cost-planning.md`: T1/T2/T3 tiers and a benchmark-first rule. Besides STRATA-01's ~14 s/frame benchmark, the four full factory renders from the user's log are now recorded as measured (9–18 s/frame, 49–96 min per video); T2/T3 stay labelled estimates.

**Other**
- `user-profile.md` gains the phone reviews (STRATA 8, THROW 6 with sound 2 "too harsh", VORTEX 5 "too fast / boring", design-runner trio rejected) and the auto-posting setup; factory.md corrects the repo visibility (public) and documents the design runner and phone review.
- Every reference .md now has a one-line Purpose; SKILL.md routing, Flow A (8 steps), tools and the reference map are updated.
- Worked example `examples/v28-sample/` (score table, palette, beats, PROMPT.md, precheck output): not rendered.
- Tests: new `tests/test_v28.py` (18 tests); all four suites pass; lint_windows reports 0 problems; no broken internal links.
- Not done: the sample concept was not rendered (only its builder pieces were render-tested); sidecar tags are keyword rules plus hand-read backgrounds (descriptive, may contain misreads); the live posting code in the factory repo does not fetch engaged views yet (YouTube Analytics API, needs an extra scope).

---

# V27 — idea-selection rule (photoreal x doable x satisfying), pre-show photoreal gate, premium sets, VORTEX-01, GitHub factory repo (2026-11-30)

# V26.1 — intriguing-objects rule, automatic imperfections, BOX projection fix, PLANE v2 flywheel kanna (2026-11-29)

# V26 — factory route (overnight, completely different looping animations), mandatory seamless loops, harsh photorealism gate, satlib + 4 example jobs (2026-11-29)

# V25.2 — lint_windows.py (mandatory before sending Windows scripts) + PowerShell 5.1 checklist + regression test for the 0x80000001 crash (2026-11-29)

# V25.1 — STRATA-01 efficiency playbook: presets, readability & sound-band rules, stale-scene auto-rebuild, .blend hash in render fingerprint, distinct wire sounds (2026-11-29)

# V25: low-cost cloud-build → PC-render route (2026-11-29)

- New references/cloud-build-pc-render.md: split the work so the agent's design and look-dev loop runs in the cloud and the final GPU render runs on the user's PC with zero API usage. Covers bpy version matching, the build contract, the look-dev loop and STRATA-01 lessons.
- SKILL.md: new "Low-cost mode" (same quality floor, fewer agent turns, reuse tools/builders, short intake, targeted diagnostics) and the cloud-build route as the default for production runs.
- New scripts: encode_video.py (MP4 via Blender's FFmpeg; tested on 4.2.0), render_on_pc.ps1 + RENDER_ON_MY_PC.bat.template (one-click build, benchmark, render with resume, verify, audio, encode, report; keeps the PC awake only while running).
- examples/strata-01: a working builder tested on Blender 4.2.0 (bpy wheel). It covers point-cache plastic deformation with strata folding, a pre-split cut reveal, Poly Haven CC0 textures with md5 checks, a blind-slat raking sun, a locked camera and events.json.
- Not verified here: PowerShell execution (a syntax check was blocked; reviewed by hand), GPU/OptiX timings and the audio mux in a full Blender build.

---

# V24 — complete revamp (2026-11-29)

## What changed
- **SKILL.md rewritten** from a dense 24 KB rulebook into a clear router: four flows (A new prompt, B production run, C feedback loop, D stats loop), one quality floor, an efficiency ladder, a tools table, a full reference map and maintenance steps. All previous rules are kept in the references.
- **references/user-profile.md (new):** the single source of truth for this user's setup and taste, distilled from every test: TikTok+Shorts, satisfy.exe subtle, RTX 3060 12 GB, Blender at C:\blender 4.2.1 LTS, Cycles, locked camera, hyperreal, named lighting, pleasant Foley with suction pops; what worked and what to avoid.
- **references/prompt-template.md (new):** fill-in production prompt skeleton, including ENVIRONMENT, CARRIED-FORWARD LEARNING and the required outside-block reply order.
- **scripts/render_kit.py (new):** GPU setup (OptiX→CUDA→HIP→Metal→CPU), preview/still/final profiles, benchmark plus forecast, atomic checksummed resumable rendering with a settings fingerprint, verify, and H.264/AAC encode. **Tested against real Blender (bpy 5.3.0) here: render, then resume re-rendering only a deleted and a corrupted frame, verify, ffmpeg encode.** Not yet run on the user's 4.2.1 install.
- **scripts/audio_kit.py (new):** an event-driven Foley mixer using licensed takes, take rotation, pitch/timing jitter, density thinning, equal-power pan and a soft limiter. It also has a labelled placeholder synth for timing previews only, and loudness stats.
- **scripts/lab.py (new):** init / rate / post / stats / prefer / status (status runs adapt_lab); validated and append-only.
- First local-run lessons recorded: the real Blender path, Git Bash quoting on Windows, API-retry messages and billing. The preflight now searches C:\blender and accepts 4.2/4.5/5.x.
- tests/test_v24.py (new): 9 tests, plus an optional real-Blender test (set VLAB_BPY_PYTHON).

## Verification
- test_upgrade 12 OK · test_enhancements 9 OK · test_v24 9 OK + real-bpy resume test OK (run with bpy 5.3.0 in the cloud container, CPU only). Internal links checked by the tests. 100 atlas rows unchanged.
- Not verified: the GPU/OptiX path on the user's RTX 3060, Blender 4.2.1 API differences, and how pleasant the audio is (it needs a human listen).

---

# V23 upgrade — beautiful prompts, adaptive learning, local PC execution

User-facing date: 2026-11-29. Builds on V22 (below). 100 original research rows unchanged.

## New
- references/prompt-craft-masterclass.md — concept engine (material + verb + progress + earned twist), hook/payoff archetypes, numeric material/lighting/camera recipes, choreography/sound/branding craft, 10-point pre-delivery prompt score, concept starters, STRATA-01 gold example.
- references/adaptive-learning-loop.md — rating→prompt-change and statistic→prompt-change maps, fair-comparison rules, conflict priority, output format, cadence.
- references/local-pc-runbook.md — Windows setup (Blender 4.5 LTS, ffmpeg, Git, Claude Code), launch, ENVIRONMENT prompt block, RTX 3060 OptiX/VRAM guidance, power, resume, troubleshooting, Remote Control notes.
- scripts/adapt_lab.py — real ratings + matched-age same-platform stats → next-prompt directives, locked controls, note hints (need confirmation), category lead only with n≥3 per category.
- scripts/pc_preflight.py — run on the user's PC; detects GPU/VRAM/driver, Blender + Cycles devices, ffmpeg, disk, RAM → machine_profile.json. Never installs.
- tests/test_enhancements.py — 9 tests.

## Modified
- SKILL.md — V23 resources, "Running on the user's PC", "Beautiful prompts, every time", adapt_lab in operating cycle, CLI, broader description.
- references/production-prompt-forge.md — section 0 ENVIRONMENT, craft/adaptation inputs, "What changed from your feedback/stats", 900–1,500 word High target.
- references/prompt-generation.md, references/compute-cost-planning.md, references/production-lessons.md (STRATA-01 entry).

## Verification
- python tests/test_upgrade.py → 12 OK; python tests/test_enhancements.py → 9 OK. Internal Markdown links validated.
- pc_preflight.py tested only in a cloud container without Blender/GPU (reports ready=false honestly); not yet run on the user's PC.
- adapt_lab.py tested with synthetic fixtures only; no real user ratings or analytics exist yet.

---

# V22 major upgrade — implementation and verification

User-facing date: 2026-11-28. Package identity retained; 100 original research rows byte-for-byte unchanged. 2 additional inspected reference recordings and 7 search metadata-only leads (not equivalent to verified visual research). No actual user post metrics supplied; synthetic fixture isolated in tests.

## Modified resources
- SKILL.md
- references/audio-quality.md
- references/compute-cost-planning.md
- references/creative-feedback.md
- references/experiment-protocol.md
- references/material-assets.md
- references/platform-learning.md
- references/production-lessons.md
- references/production-prompt-forge.md
- references/prompt-generation.md
- references/research-priors.md
- references/satisfaction-lighting.md
- references/statistics-check-in.md
- scripts/experiment_lab.py
- scripts/feedback_lab.py

## New resources
- references/atlas-category-map.json
- references/category-workflow.md
- references/challenges-and-assembly.md
- references/expanded-research.jsonl
- references/expanded-research.md
- references/organic-branding.md
- references/precision-assembly-research.md
- references/recommendation-engine.md
- references/technology-selection.md
- scripts/recommend_lab.py
- tests/scenario-prompts.md
- tests/test-results.txt
- tests/test_upgrade.py
- UPGRADE_REPORT.md (this report)

## Unchanged resources
- references/analytics-retrieval.md
- references/atlas-evidence.jsonl
- references/next-test-rosette.md
- references/second-round-prompts.md
- references/starting-prompts.md

## Verification
- 12 executable tests passed: five specified scenarios; missing-data, recommendation ordering, brand gates, no duplicate questions, explicit Cycles constraint, rental budget, backward compatibility and prompt-section contract.
- Scenario prompt drafts are dry runs and were not executed by a separate LLM or rendered. No actual web/Blender production runs or posting.
- Original 100 atlas records kept byte-identical. Internal Markdown links validated; ZIP integrity verified at packaging.
- Source Reels link blocked; user recordings inspected including visible UI counters. YouTube/TikTok/Reddit research as documented, metadata-only references excluded from visual cohort. Private account analytics not available; no fabricated view, replay or retention metrics.
- Public reference snapshots are not a representative sample or age-matched; recommendations provisional. More research and authorized actual posts required.
- Real renderer availability and production benchmarks must be verified per job. No user machine or paid access granted by package.
- Honeycomb completed report and browser prototype audit appended to historical notes.

Run tests: python tests/test_upgrade.py

## V28.1 (2026-11-30): crafted brand marks

User rule: "I don't like it when it puts a cheap glowy text that says it; make it fancy, engraved or something like that", applied to every scene including ones in progress.
- `references/organic-branding.md`: new craftsmanship standard (never glow/neon/emissive/floating/overlay/plaque; engraved, gilt, debossed, cast or inlaid; refined font, tracking, sizes, placement).
- `references/user-profile.md`: branding row now says crafted, never cheap.
- `references/photoreal-gate.md`: check 20 brand craftsmanship (automatic FAIL for glow or floating text).
- `references/prompt-template.md` + `SKILL.md` quality floor: brand line requires method, part, depth and font.
- `scripts/concept_lab.py`: precheck check 13 `brand_crafted` (flags glow/neon/emissive/overlay/plaque near the brand; "never ..." phrasing allowed). Test added in `tests/test_v28.py`.
- `factory/tools/satlib.py`: `brand_font()`, `brand_text()`, `engrave_brand(style=engraved|gilt|deboss|inlay|raised)` (boolean EXACT cut with bevelled walls + fill), plus `colour_field()` arrives with the next design run. Rendered test of all five styles on bpy 4.2.0.

## V29 (2026-12-02): sound library + earshot

Goal (user): "a very large library, hundreds of copyright-free high-quality sound effects; use it with the skill's own audio, creatively", then "use earshot in tandem with all the other audio methods".
- **Library (blenderlab `sounds/`, 1,098 clips, all free for commercial use):** 436 Kenney CC0 recordings (7 packs); 572 earshot renders (145 real-recording designs, 110 tuned C-pentatonic notes on 11 instruments, 8 materials built from real recordings with `earshot build` plus `_soft` variants); 90 procedural clips that the listening model recognised. Catalogue `sound-library.jsonl` with measured features, harshness 0-10, soft-material flag, tags, and earshot listening fields (heard, fit_z, p_real). Credits in `sounds/CREDITS.md`.
- **earshot (MIT, github.com/Leonxlnx/earshot)** installed with its listening models: used to render the designs, build the missing materials from real parts, judge every clip, and verify mixes (`timeline`). Findings that changed the plan: pure synthesis of wet sounds reads as code-made ("clay" heard as a whoosh), so built-from-recordings won; the first clay builds were harsh (7.5/10), so `_soft` variants cut only the sizzle above 4.5 kHz (harshness 1.5, still heard as "a squishy wet squelch", z +3 to +5).
- `scripts/sound_lab.py` (search / recipe / notes / stats / fetch), `references/sound-recipes.json` (11 scene recipes), `scripts/sfx_synth.py` (41-family procedural bank), `scripts/build_sound_library.py`.
- Mixer (`factory/tools/make_audio.py`, `audio_kit.py`): `lib:` takes and globs, layers, ordered sequences, semitone steps, loop-wrapped tails, loop-aware room reverb, BS.1770 loudness (checked against ffmpeg ebur128 within 0.1 LU) to -16 LUFS with a 3 ms look-ahead limiter (max 6 dB, ceiling -2 dBFS). Legacy `["press", -9]` cues still work.
- `references/sound-library.md`: the method (11 steps) and creative moves; SKILL.md routing, quality floor and tools table updated; DESIGN_BRIEF sound rule rewritten.
- Tests: `tests/test_v29.py` (catalogue size and licences, recipes resolve, soft recipes stay soft, search filter, sequence + loop wrap, semitones, loudness meter vs BS.1770, limiter ceiling). All suites pass.

## V29.1 (2026-12-03): first audience data

- `references/platform-learning.md`: Audience log with the first week of TikTok analytics (n = 3, low confidence): most viewers leave at 0:01, avg watch 3.2-4.5 s of 10 s, full watch ~9 %, ~190 views per video (first test batch only), 70 % female viewers, only search "asmr", peak hour 18:00. Hypotheses and three one-variable experiments (hook-first opening, 7-8 s loops, rotated loop start).
- `references/concept-engine.md`: hook_1s scores 5 only with big obvious motion on frame 1 and a taste of the payoff by 2 s.
- SKILL.md stats loop step 0: read `analytics/tiktok_manual.jsonl` and the PC-published `analytics.json` first.
- blenderlab (not in the skill): `post/analytics_sync.py` publishes YouTube + TikTok per-video counts to the phone site every 6 h; DESIGN_BRIEF "Audience directives".
