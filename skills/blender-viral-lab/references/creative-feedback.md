# Human creative feedback

Purpose: the short 1–10 ratings questionnaire and how to record feedback without inventing scores.

## Ask every time a video is reviewable

After each delivered animation or motion preview (not each internal test frame), show a playable preview or video link, identify the asset and revision, then ask:

**How would you rate this animation out of 10?**

| Aspect | Rating (1–10) |
|---|---|
| Visuals (materials, lighting, colors, framing) | /10 |
| How satisfying it feels | /10 |
| Motion/physics (smoothness, realism, weight) | /10 |
| Opening hook (first 1–3 seconds) | /10 |
| Pacing (too slow or too fast?) | /10 |
| Payoff/ending or loop | /10 |
| Originality/creativity | /10 |
| Sound design/ASMR and synchronization | /10 |
| Overall | /10 |

**What did you like most?**
**What looks wrong, boring, or unsatisfying?**
**Extra notes: what should I change or try next?** Include timestamps if helpful.
**Decision:** approve / revise / reject / skip feedback.

Offer a low-friction reply format:
`Visuals 8, satisfying 6, motion 7, hook 8, pacing 5, payoff 9, originality 7, audio 6, overall 7. Notes: 0:04 too slow; love the glossy surface; louder clicks. Revise.`
This is illustrative only, never store it as user data. If user has only seen stills, don't request motion, sound or pacing ratings until they can see/hear playback; mark these unknown. User can reply with just a few numbers or notes. If they prefer one question at a time, ask the dimensions sequentially; otherwise ask in one compact block. For a batch, collect ratings per asset, not one average for all.

## Save and apply

- Keep raw user wording and an explicit interpretation. Do not invent scores from adjectives or ask for every missing score repeatedly. If user says "looks good but the movement is stiff," save that as a qualitative note and leave numeric values null.
- Store `viral_lab/feedback.jsonl` independent of published-video records and metrics. Review an asset before it is posted; multiple revisions share asset_id but have distinct revision numbers, and the same revision may have multiple feedback timestamps. Correct the exact same record only when the user corrects it. Keep original inputs; never treat multiple rating submissions for one revision as independent assets.
- Keep `viral_lab/preferences.json` as a durable, editable summary: explicit preferences, rejected traits, liked traits, optional defaults, confidence and evidence (asset ID, revision, date, exact words). Distinguish one-off fixes from standing preferences. User's latest explicit instruction overrides old preferences. Do not infer a global preference from a single example; record one-off observations as tentative and generalize only when explicitly requested or repeated across distinct assets.
- On receipt, acknowledge the ratings; list 1–3 changes in priority order and what stays unchanged, then execute requested changes within budget. Resolve explicit notes before numeric patterns. Prioritize the lowest rated dimensions; ratings 1–4 are major problems, 5–6 need improvement, 7–8 good, 9–10 preserve. Any explicit rejection, technical failure, or low overall/satisfying/visual rating of 6 or below prompts a revision proposal before publication, not automatic approval. Approval is separate from rating, and skip does not equal approval. Ask whether to revise if ambiguous; never publish a rejected version.
- Map feedback to changes: low visuals -> lighting/material/composition review; low satisfaction -> sharper buildup, controlled impacts and cleaner payoff; low motion -> smoother curves, believable weight, collision/deformation checks; low hook -> start in motion and make the challenge immediately readable; low pacing -> remove dead time or allow payoff to breathe; low payoff -> stronger clear completion or exact loop; low originality -> new mechanic, shapes and art direction; low sound -> collision sync, texture and balanced volume. Specific notes override this generic map.
- For a revision, preserve baseline, keep new derivative under same asset_id with incremented revision, generate a before/after preview, record exact changed variables and production cost, ask for feedback again (especially previously low dimensions). Compare rating deltas only when both ratings are known; never imply improvement without evidence.
- For future creative selection, use repeated high ratings to prefer aesthetic/mechanical traits and repeated low ratings to avoid them. Do not abandon a template because of one disliked execution; improve it first if appropriate. When personal taste and audience metrics diverge, explain the tradeoff: e.g., high views but low satisfaction to the user means design a more satisfying variant of the mechanic, not clone the disliked version. Primary reach KPI remains comparable organic views; the user's quality bar remains a distinct creative constraint. No invented weighted forecast.

## Feedback data contract

UTF-8 JSON Lines. A single record per asset/revision/reviewed_at. The example is fictional and must not be copied into live data.

```json
{"asset_id":"asset-001","template_id":"SOFT-01","revision":1,"reviewed_at":"2026-11-03T18:00:00Z","preview_type":"motion","ratings":{"visuals":8,"satisfying":6,"motion":7,"hook":8,"pacing":5,"payoff":9,"originality":7,"audio":6,"overall":7},"liked":"glossy surface","disliked":"slow middle","extra_notes":"0:04 too slow; louder clicks","decision":"revise","raw_feedback":"Visuals 8, satisfying 6, motion 7, hook 8, pacing 5, payoff 9, originality 7, audio 6, overall 7. Notes: 0:04 too slow; love glossy surface; louder clicks. Revise.","changed_variables":[]}
```

Ratings may be absent or null; accept numbers 1 through 10 inclusive, including decimals. `preview_type`: stills / motion / final / unknown. `decision`: pending / approve / revise / reject / skip. Do not infer decision from ratings alone. Record explicitly requested changes and what to keep. Keep `feedback-summary.json` generated by the helper, and read it alongside actual notes and the analytics ranking. Summary uses latest record per revision, reports counts and medians for newest reviewed revision per asset, and lists known rating deltas for the two newest reviewed revisions; it is descriptive, not a reach predictor. Never mark a feedback rating as a platform metric.

For challenges optionally ask clarity/fairness and whether viewer could pause or score as intended (actual browser only); for branding ask natural integration/distraction if enabled. Record these as qualitative notes or optional challenge_clarity/brand_integration ratings; skip allowed. Ask visual/satisfaction/audio ratings and notes first, offer other existing dimensions rather than force a long form.
