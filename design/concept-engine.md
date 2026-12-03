# Concept engine — scored candidates, palette pass and beat rules (Flow A steps 3–5)

Purpose: generate candidates from the format library, score them on nine dimensions, pick one with a stated reason, then fix its palette and beat map before the prompt is written.

Inputs: [format-library.md](format-library.md) (+ `format-library.json`), [user-profile.md](user-profile.md), `adapt_lab.py` directives, [visual-appeal-rules.md](visual-appeal-rules.md). Tool: `scripts/concept_lab.py`.

## 1. Generate 4–6 candidates
- Start from formats that fit the chosen category key (1–8; keys unchanged) and the cost tier (low-cost mode: T1 first).
- Each candidate = **hero material + verb + visible progress + earned twist + loop method** (the format's loop field). Use the entry's twists and pitfalls; never copy a reference scene.
- At least one candidate from a format the factory has not used yet (`jobs/`, `jobs_archive/`), and none that resembles a rejected concept (user-profile.md "avoid" list).

## 2. Score: nine dimensions, 1–5 each
| Dimension | 5 means | 1 means |
|---|---|---|
| tactile_empathy | the viewer's hands feel the press/squish/cut/seat | nothing to feel; pure display |
| hook_1s | a stranger says what will happen within 1 s, action on frame 1 (score 5 only if frame 1 shows big, obvious, high-contrast motion and a taste of the payoff lands by 2 s: real TikTok data shows most viewers leave at 0:01) | needs explanation, a slow or subtle start (PINART's gentle wave held 34 %) |
| beats_per_second | a visible change every 0.5–1.0 s | gaps > 2 s |
| payoff_phone | earned payoff clearly visible on a phone, held 1–2 s | tiny, hidden or unearned |
| loop_quality | the reset is itself a satisfying beat, exact numeric loop | jump cut or crossfade |
| contrast | hero/background passes the contrast rule with margin | analogous, low luminance contrast |
| material_richness | crafted, photoreal-friendly materials (brass, steel, walnut, stone, glass) with imperfections | flat or plastic |
| originality | new mechanism or twist, no reference copied | close to a known video or an earlier job |
| render_cost | T1, measured or near a measured job | T3 or unmeasured heavy sim |

Plus one **gate** (not summed): `photoreal_achievability` 1–5 from the user's rule (masterclass §0). Below 3 = reject (soft deformables, fluids, cloth need proof first).

Weighted total (max 5.0): tactile 1.5, hook 1.5, payoff 1.5, beats 1.0, loop 1.0, contrast 1.0, material 1.0, originality 1.0, cost 1.0 (divided by the weight sum 10.5). **Any dimension ≤ 2 rejects the candidate** unless the user asked for that trade-off. Ties go to the higher satisfaction × photoreal × ease product (mean of tactile, hook and payoff × photoreal_achievability × render_cost).

```sh
python SKILL_PATH/scripts/concept_lab.py score --candidates candidates.json        # prints the table and the pick
```
`candidates.json` = `[{"name": "...", "format_id": "5.6", "scores": {"tactile_empathy": 4, ...}, "photoreal_achievability": 5, "why": "..."}]`

**Show the score table to the user** with one line on why the winner won and why the runner-up lost. These are design judgements, not audience evidence: label them so.

## 3. Palette pass (required before writing the prompt)
1. Pick **hero material**, **background colour** and **accent** explicitly, as hex values with roles. Start from the recipe in visual-appeal-rules.md §2 and the user's premium-set rule (§3 there).
2. Run `concept_lab.py palette --hero #C9A45C --background #1F6F6B --accent #E8D8B0`. It prints the hue relationship, the hue angle, the WCAG luminance contrast ratio, OKLCH chroma and PASS/FAIL against the contrast rule.
3. Write the result into the prompt's PALETTE line, e.g. `PALETTE CHECK: hero #C9A45C vs background #1F6F6B: split-complementary/triadic (107°), luminance 2.52:1, chroma 0.101/0.075 → PASS (hue-carried)` + "rim light required".
4. On FAIL, change the background first (cheapest), then the hero finish, never by adding a floating outline.

## 4. Beat rules (every prompt must have all five)
1. **Action on frame 1**: something is already moving or in contact.
2. **A visible change at least every 1.5 s** (aim 0.5–1.0 s): contact, reveal, seat, note, colour change. List beats with frame numbers.
3. **A distinct sound per phase**: each mechanically different phase has its own timbre/frequency band (press ≠ wire ≠ reset).
4. **An earned payoff held 1–2 s**: it follows from what we watched; no longer than 2 s motionless.
5. **A reset that is itself a satisfying beat**: a named mechanism (reverse-state, conveyor, hand-off, cyclic, rotation symmetry) with its own sound, verified numerically (frame N+1 == frame 1).

`concept_lab.py beats --beats beats.json --fps 30 --frames 300` checks gaps, frame-1 action, payoff hold and reset from a beat list. `concept_lab.py precheck --prompt PROMPT.md` lints a finished prompt for all of the above (heuristic: a text check, not a render check).

## 5. Then
Write the prompt with [prompt-template.md](prompt-template.md) and run the 12-point pre-delivery check in [prompt-craft-masterclass.md](prompt-craft-masterclass.md) §8.
