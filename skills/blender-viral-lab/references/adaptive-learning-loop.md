# Adaptive learning loop — turning user ratings and posted-video statistics into better prompts

Purpose: turn ratings and fair post stats into next-prompt directives and locked controls (adapt_lab.py).

Run this loop every time the user sends ratings, notes, a finished video, or analytics for a posted video. Run `scripts/adapt_lab.py` for a machine-readable directive list, then apply judgement. Ratings (taste) and statistics (audience) are separate evidence streams; never merge them into one number.

```sh
python SKILL_PATH/scripts/adapt_lab.py --feedback viral_lab/feedback.jsonl --videos viral_lab/videos.jsonl --metrics viral_lab/metrics.jsonl --preferences viral_lab/preferences.json --output viral_lab/adaptations.json
```
All inputs are optional; missing files produce an empty but valid result.

## 1 — Capture

- Ratings: store exactly what the user gave (1–10 per dimension, notes) in feedback.jsonl with asset_id and revision. Plain-language comments become notes; do not convert them into invented numbers.
- Statistics: store real snapshots in metrics.jsonl with observed_at, and the post's published_at in videos.jsonl. Screenshots: transcribe exactly; unknown = null.
- Preferences: when the user states a durable preference ("I hate zooms", "use Cycles", "loved the suction pops"), add it to preferences.json with source asset_id, date and quote. adapt_lab.py also extracts keyword hints from notes but these are suggestions until confirmed by repeat or explicit statement.

## 2 — Rating → prompt change map

Use the latest rating per dimension. 1–4 = major problem (rework the design), 5–6 = improve, 7–8 = keep and polish, 9–10 = lock as a control.

| Low dimension | Concrete prompt changes |
|---|---|
| visuals | New lighting concept (masterclass §2), stronger value contrast hero vs ground, tighter framing (subject 75–85% width), material swatch gate, fewer decorative props |
| satisfying | Stronger tactile verb, larger visible deformation, add an earned twist payoff, escalate repeated events, give payoff 1–2 s hold |
| motion | Physically motivated easing, visible cause for every move, contact shadows, no floating, real or credible simulation for deformables |
| hook | Action on frame 1, tool already in contact, start mid-process, remove slow intro |
| pacing | Beat every 0.5–1.5 s, cut dead holds, shorten to 7–10 s, accelerate middle |
| payoff | Thumbnail-worthy final state, surprise reveal causally linked, unique payoff sound |
| originality | Change hero material + verb + twist (not just colour), use concept starters bank |
| audio | Rebuild audio only (remux, no rerender): softer attacks, distinct per-phase timbres, fewer cues, natural tails |
| brand_integration | Move brand into physical geometry, reduce size, place in final hold only |

Scores ≥9 → list the trait under "locked controls" in the next experiment so it is not changed accidentally.

## 3 — Statistics → prompt change map (posted videos)

Only apply when the comparison is fair: same platform, same account, matched age (default 72 h ± 12 h), organic, QC-passed, at least 3 comparable videos for "preliminary" and 5+ for "moderate". With fewer, report the numbers and say the signal is too weak; keep exploring.

Compare each video to the account's median for the same cohort:
| Signal (vs account median) | Interpretation (hypothesis, not proof) | Next prompt change |
|---|---|---|
| Low 3 s hold / early retention | Hook not grabbing | Frame-1 action, bolder first-frame contrast, start mid-motion, test hook as single variable |
| Good hold, low completion / avg watch % | Middle drags or video too long | Shorten 20–30%, more frequent beats, move payoff earlier |
| High completion, low shares/saves | Satisfying but unremarkable | Stronger twist payoff, more distinctive material, thumbnail-worthy end |
| High replays / >100% watch | Loop works | Keep loop structure as control; vary concept |
| High views, low likes per view | Broad reach, weak emotional payoff | Improve payoff and audio; keep hook |
| Low views but high likes/shares per view | Good content, weak distribution signal | Re-test concept with stronger hook/thumbnail frame before abandoning |
| Category beats others repeatedly (n≥3 each) | Format fit for this account | Shift batch mix toward it (60/25/15 rule), keep 15% exploration |

Never infer causation from one post; time-of-day, trends and account growth confound. Record confounders.

## 4 — Conflict resolution

Priority: explicit latest user instruction > quality floor/feasibility > user taste (ratings) > account statistics > atlas priors. If the audience prefers something the user dislikes, propose a version that keeps the audience-winning mechanic while removing the disliked trait, and say so.

## 5 — Output to the user after each loop (keep short)

1. What was received (ratings / stats / notes) and what is still missing.
2. Keep (locked controls) — max 3.
3. Change (directives) — max 4, each tied to a rating, note or metric.
4. Evidence strength (n, horizon, confidence label).
5. Next experiment: one principal variable, hypothesis, measurement checkpoint (e.g. "send 72 h views, likes, shares, avg watch % for both TikTok and Shorts").
6. Offer the updated full prompt (or deliver it if asked).

## 6 — Writing the next prompt

Feed `adaptations.json` directives into the prompt: put locked controls into the Decisions line and EXPERIMENT section, put rating fixes into VISUAL DESIGN / TIMELINE / AUDIO specifics, and add matching AVOID items quoting the source ("No end zoom — MARBLE-SUNSET-01 feedback"). Set `parent_prompt_id` and `changed_variable` in the prompt manifest. For a causal test change one principal variable; for a rejected video a full redesign is fine but label it as not causal.

## 7 — Cadence

- After each render: ratings questionnaire (creative-feedback.md).
- After each post: ask for 24 h and 72 h snapshots (statistics-check-in.md); offer skip.
- Every 5 posted videos per platform: run experiment_lab.py rank and recommend_lab.py; re-balance the category mix.
