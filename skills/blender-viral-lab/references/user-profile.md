# Standing user profile — read before every prompt

Purpose: the user's standing setup and taste; it overrides generic advice and atlas priors (latest explicit instruction still wins).

Single source of truth distilled from every real test and conversation so far (details and evidence: production-lessons.md). These are the user's stated preferences, not audience evidence. Apply them by default; the user's latest explicit instruction always wins. When a new durable preference appears, add it here and to `viral_lab/preferences.json` (`lab.py prefer`).

## Setup
| Item | Value | Source |
|---|---|---|
| Platforms | TikTok + YouTube Shorts (keep cohorts separate) | MARBLE-SUNSET-01, STRATA-01 |
| Branding | name **satisfy.exe** (exact lowercase), subtle, physically integrated; **crafted, never cheap**: engraved / gilt / debossed / inlaid into a real part with a refined font, never glowing, neon, floating, overlay or plaque text (organic-branding.md, craftsmanship standard) | STRATA-01 intake; user 2026-11-30 "I don't like cheap glowy text, make it fancy, engraved" |
| Compute | own PC: RTX 3060 **12 GB** — measured ~14 s/frame at final settings on STRATA-01 (OptiX); first run +2 min kernel compile (nvidia-smi 2026-11-29, driver 610.88), Ryzen 5 5600X, 32 GB DDR4, Windows | STRATA-01 run |
| Blender | **C:\blender\blender.exe, 4.2.1 LTS** (not in Program Files; that folder holds only a stub). Use it; don't install 4.5 unless asked | STRATA-01 run |
| Shell | Claude Code on Windows uses Git Bash: backslash paths in double quotes break; use PowerShell tool or /c/... paths | STRATA-01 run |
| Billing | User's Claude Code showed API Usage Billing; keep runs efficient, avoid needless retries | STRATA-01 run |
| How they run | **Preferred: cloud build → one-click PC render** (`RENDER_ON_MY_PC.bat`); cost-sensitive (asked for the most efficient route twice) | 2026-11-29 |
| Automation | full: build, test, render, export; never post or spend without asking | STRATA-01 intake |
| Quality | balanced compute with a High-quality floor; never lower quality to save time | STRATA-01 intake |
| Analytics | auto-posting live since 2026-11-30: approved videos post 2×/day to YouTube Shorts (uploads private until Google's API audit) and the TikTok inbox; log public **and engaged** views separately | blenderlab post/ |
| Review | phone app (GitHub Pages) writes `reviews/<ID>.json`: decision, overall 1–10, per-dimension 1–10, liked/disliked chips, note, AI label | 2026-11-30 |

## Look and feel
- **Choose doable, photoreal-friendly ideas** over ambitious ones (2026-11-30). **Premium, fancy sets** (luxury HDRI bokeh, polished stone).
- GitHub: ichbleibhier/blenderlab is the factory repo.
- **Every video must loop seamlessly**, including STRATA (explicit, 2026-11-29).
- **Be harsh about photorealism.** The user said reviews were too lenient. Use photoreal-gate.md and never praise a pass with open failures.
- **Every object must be intriguing** (2026-11-29, rejected PLANE v1 open brass frame as "weird, not satisfying"): crafted tools + visible mechanisms (PLANE v2 = flywheel-driven kanna).
- **Imperfections are required**: no pristine CG; textures must never stretch.
- **Tools must be cool and satisfying objects in themselves:** mirror steel, polished brass, walnut (THROW-01 feedback).
- **Wants volume:** an overnight factory of *completely different* animations, not variants. Route: cloud design → PC auto-render; 3 new designs per batch.
- **Satisfaction first.** A technically correct but unexciting demo is a failure ("not so satisfying" was the most repeated complaint). Every video needs a strong tactile action and an earned payoff.
- **Hyperreal, photographic materials.** No plastic or candy look; wood is neutral brown, satin, coherent grain (orange glossy wood was disliked).
- **Cycles finals**, full-frame, **denoised every frame**; Eevee only for previews. No grain anywhere.
- **Lighting must be beautiful and named:** spotlight, blind/shutter shadows, leaf dapple, shaped reflections. Flat, uniform or clinical lighting was rejected twice.
- **Locked camera.** No ending zoom, pullback or orbit (explicitly disliked).
- **Designed apparatus.** Coherent, well-seated supports; no odd pillars or bases; no tiny subject in empty space.

## Sound
- Soft, pleasant, event-driven Foley (Moon V2's short contact sounds were liked).
- Never harsh, buzzing, synthetic or continuous ("hurts my ears" — Raspberry Prism V1).
- Distinct sounds for distinct phases; the reset must not be a quieter copy of the main action.
- **Suction/peel pops** when sticky material releases (requested on Honeycomb).
- **Each tool sounds different.** The STRATA wire had to sound unlike the stamping: give every tool its own timbre and frequency band.
- **Thin hero parts must read clearly** (wire made 1.6 mm after feedback).

## Phone reviews so far (2026-11-30; read reviews/*.json in the factory repo for the latest)
| Video | Decision | Overall | Notable |
|---|---|---|---|
| STRATA-01 | approve | **8** | liked: photoreal, super satisfying, love the materials, great sound |
| PINART-01 | approve | (no score; earlier "looks amazing") | best result so far |
| THROW-01 | approve | 6 | photoreal 7, satisfying 7, **payoff 4, sound 2**: "doesn't sound like clay, too harsh" |
| VORTEX-01 | approve | 5 | **motion 3, satisfying 3, payoff 1**, "boring": "balls are too fast, you can barely see them spin around the hole" |
| GALTON-01, FLIPTILE-01, GIMBAL-01 | rejected before render (design runner, 2026-11-30) | — | user disliked the look; archived. Hard-surface toy/apparatus scenes alone are not enough |

Directives: clay sounds must be soft, wet and low (no harsh transients); every motion must be readable at phone speed (slow enough to see spin and contact); photoreal alone does not save a weak payoff.

## Concepts that worked (keep exploring)
- **PINART-01 pin bed: "looks amazing" (2026-11-30). Best result so far:** precision metal parts as a field, real physics, sequential shape reveals, chrome-to-gold height colour, theatrical spot, exact loop.
- Clay embossing / pressing with release (Honeycomb: look liked).
- Rolling marbles forming a mosaic (Marble Sunset: "much better", wanted more realism).
- Rosette precision fit (concept liked, execution weak).
- PINART-01 (pins), THROW-01 v2 (jigger template vase), PLANE-01 (soap planer): built 2026-11-29, not yet rated. THROW v1 was rejected: "textures stretched, plate has no texture, not photoreal, tool not cool" → rebuilt with UV-attached scanned clay, spun-aluminium wheel and a mirror template.
- STRATA-01 press + wire-slice strata reveal: cloud look-dev and motion preview rated "really good" apart from the wire thickness and sound (fixed). Final GPU render pending.

## Concepts and traits to avoid
- Weightless floating stacks with predictable vertical drops (Rainbow Sphere rejected).
- Soft bodies that don't look soft (Crescent V1).
- Low-sample cropped Cycles composites; static lighting plates for finals.
- Tiny labels, huge empty margins, long motionless holds.

## Model notes
The user has tried GPT-6.2 Sol/Astra and Claude. Recommend the highest reasoning setting available in the tool they run; do not attribute a past failure to a model alone.
