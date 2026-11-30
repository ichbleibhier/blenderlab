# Experiment protocol and durable data

Purpose: how to run fair experiments: one variable, locked controls, matched horizons, separate cohorts.

## Data contract

Store UTF-8 JSON Lines (one JSON object per line). Maintain separate files. Use UTC ISO 8601 times with timezone. The exact observation age is computed from timestamps; do not compare a 2-hour post to a 7-day post. Never sum cumulative snapshots.

**videos.jsonl** (one record per published platform post; use a different video_id for each platform posting even if asset is shared):
```json
{"video_id":"shorts-001","asset_id":"asset-001","platform":"shorts","account":"main","published_at":"2026-11-01T12:00:00Z","template_id":"SOFT-01","experiment_id":"E001","variant":"baseline","changed_variable":"none","seed":43829,"duration_seconds":12,"parameters":{"gate_clearance":0.72},"qc_pass":true,"render_seconds":180,"bake_seconds":18,"retry_seconds":0,"organic":true}
```
Preserve actual platform and account per publication, original local upload date/time and timezone when supplied (e.g. published_local, publication_timezone, publication_time_precision), normalized published_at for age comparisons. Never assign an invented exact timestamp to a date-only report. Maintain separate platform profiles per platform/account using platform-learning.md.

Optional fields: source_file, video_url, engine, blender_version, hardware_id, peak_memory_mb, cost_currency, render_money, caption, hashtags, posting_slot, audio_type, hook, aesthetic, quality_score, generation_time_seconds, qc_notes. Keep failed, unpublished render attempts in runs/ (do not add as published videos). Log their retry costs against the successful post where relevant. For failed or abandoned runs, track wasted costs separately.

**metrics.jsonl** (one cumulative snapshot per video and observation timestamp; append or correct same timestamp, never aggregate):
```json
{"video_id":"shorts-001","observed_at":"2026-11-04T12:00:00Z","views":8452,"likes":207,"comments":12,"shares":29,"saves":null,"average_watch_seconds":9.4,"completion_rate":0.48,"hold_3s_rate":0.76,"organic_views":null,"source":"user dashboard","paid":false}
```
Rates are fractions 0–1. Counts are nonnegative integers. Null means unavailable, never 0. Average watch time may exceed duration due to replays; do not clip it. Use organic_views when provided; otherwise views only when confirmed organic (organic=true and no paid snapshot). If mixed traffic cannot be separated, flag and exclude from primary ranking. Keep source and notes. For automated retrieval preserve source type, canonical source URL or endpoint, observed_at, source metric name/definition, reporting period/cutoff, precision and per-field provenance. Do not treat an aggregate reporting period as a lifetime snapshot unless it is explicitly equivalent. If only views/likes are supplied, use them, and request the observation age/platform. Cross-platform metrics definitions differ; no pooled view or retention leaderboard.

**Example prompt from user:** "Shorts main, E001, posted Sunday 10am ET, 3 days later 8,452 views, 207 likes, 12 comments, 29 shares." Resolve exact date and timezone from context; if not known, ask. Save data, then rank.

## Creative review before publication

Use [creative-feedback.md](creative-feedback.md) to collect user ratings, qualitative notes and decisions on each delivered asset/revision. Preserve them separately from public analytics; use them to guide revisions and preferences, not to fabricate reach or retention metrics.

## Optional pre-prompt check-in

Use category-workflow.md (evidence first) and [statistics-check-in.md](statistics-check-in.md) whenever the user asks for a new prompt. Offer Skip and accept partial analytics; explain observations and implications without invented metrics. Use the same snapshot schema and ranking procedure below.

## Comparable outcomes
- Default 72h horizon, tolerance ±12h; 24h ±4h; 2h ±1h; 168h ±24h. Choose nearest observation at specified horizon per post (ties pick latest). Never extrapolate. Compare like with like: same platform/account and roughly matched posting windows, dates and organic distribution. If sample is stale, create a filtered recent cohort; prefer latest 30–60 days after enough samples.
- Primary score = log(1 + organic_views) relative to same-cohort median log views. Template score shrinks mean log relative performance toward zero with a prior weight of 3 observations. Score is an exploratory ranking signal, **not a predicted view count**. Review medians, sample size and outlier sensitivity; do not treat multiple posts of same asset as independent replications within a cohort.
- Diagnostics: average_watch_seconds / duration (may exceed 100%), completion, 3s hold, share/view, save/view and like/view only when both counts known and views > 0. Summarize per post then medians. Don't combine incompatible platform definitions.
- At cold start with no or scarce samples, recommend one evidence-led baseline or an explicitly requested batch across promising categories; publish only after authorization. The five original templates remain available as traditional examples, not a mandatory batch. Choose approximately 60% exploitation, 25% controlled variations, 15% novel exploration over future batches; if noisy/uncertain use 40/35/25. A family with just one high performer gets replication, not major promotion.
- A/B: define one main variable (hook, duration, sound, camera, palette, obstacle geometry, speed, number of trials), baseline, replicates and measurement horizon before rendering. Randomize order and rotate posting slots, hold other variables constant. Use new seeds/designs within planned conditions; avoid exact reposts. Track differences in distribution and time. Compare at least 3 independent assets per condition before preliminary promotion; 5+ better. Show median and dispersion; avoid claiming significance without a suitable test and sample.
- If a variation raises median same-horizon views ~20% or more and does not degrade retention/quality materially, replicate it before scaling. If uncertain, keep both in exploration. If ≥3 comparable poor variants have low early hold, prioritize hook; strong hold but low completion, shorten/rework pacing; strong completion but weak shares, strengthen novelty/final reward. These are diagnostic hypotheses, not guaranteed fixes. If fewer data fields, do not infer retention.
- Efficiency is a Pareto tradeoff, not a replacement KPI. Among QA-passing assets, record total measured bake+render+retry cost / approved seconds. Compare on same machine/hardware and resolution; prefer faster method at equivalent look and organic performance. If faster version has quality degradation, return to reference settings or revise. Do not compare render timings across machines as if equivalent.
- Budget and stops: ask/derive user-set max render minutes, concurrent jobs, max batch size and authorized publish scope. Default one 5-video baseline batch, then only proceed when new data or explicit exploration requested. Stop on repeated QA failure (2 retries per variant), missing authorization, lost analytics access or budget exhaustion. Save checkpoint. No automatic repost/metric manipulation.

## Render and creative acceptance gates
1. Before rendering: verify selected renderer installed/version, graphics support and device; check writable output/cache, deterministic seed, unique asset ID and scene scale; test one frame with actual engine.
2. Inspect first 1s, middle, climax and end in reduced motion preview; action begins immediately, target readable muted on a phone, clean attractive lighting and material separation, no awkward dead time. Validate safe area on 9:16; no tiny critical text or UI-covered content. Quality score 0–5 for each: hook readability, composition, material realism/stylization consistency, temporal smoothness, payoff and audio alignment. Require every dimension >=3 and total >=24/30 before full render; human/visual review needed, not self-awarded score with no preview.
3. Technical: reject NaNs, mesh explosions, blank frames, visible unintended intersections, unintended stutter/flicker, missing textures, unreadable labels, black bars, clipping audio. If true loop, compare first vs virtual endpoint pose and frame, omit duplicate last frame. For comparison edits, use identical specimen geometry and explain qualitative stiffness/viscosity labels.
4. Benchmark: render matched frames at identical resolution, compare visual features and timing, then check low-res motion. Pick cheaper if equal quality; log baseline and variant. For repeated renders reuse compatible caches, linked geometry and materials. Hash bake config. Do not sacrifice quality for time. Inspect high-res frames to catch aliasing/denoise flicker.
5. Final: image sequence count and dimensions, decode final MP4 with ffprobe/ffmpeg, confirm target duration, audio/video sync, no missing frames, visual sample and full motion check. H.264 MP4, yuv420p, 1080×1920, 30fps, AAC audio; use 60fps only if motion benefits and evidence supports extra cost. Example (choose actual paths):
```sh
blender -b --python generate.py -- --seed 43829 --output runs/E001
ffmpeg -framerate 30 -start_number 1 -i runs/E001/frames/%06d.png -i runs/E001/audio.wav -c:v libx264 -crf 18 -preset fast -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest runs/E001/final.mp4
ffprobe -v error -show_streams -show_format runs/E001/final.mp4
```
Generator must explicitly implement those arguments, image sequence and frame numbering; don't assume an arbitrary script supports them. Audio duration must equal video duration so -shortest cannot truncate visual content.

## Cross-renderer/category extension (backward compatible)
New video/run/prompt fields: category (traditional/precision/assembly/hypnotic/adaptation/hybrid/experimental; unknown for legacy), rendering_technology, renderer_version, concept, reference_ids, interaction_mode, challenge_type, target_window_seconds, fps, duration_seconds, brand_mode/branding_mode, brand_name_or_asset (authorized only), branding_prominence, materials, lighting, audio_type, hook, aesthetic, loop_quality, posting_slot, hardware_id, generation_time_seconds, bake_seconds, render_seconds, retry_seconds, cost_currency, render_money/AI cost and actual vs estimated basis. Track unpublished runs separately. Never silently map unknown legacy categories to successful formats.
Optional metric fields: replays, replay_rate, follower_gains, follower_conversion_rate, followers_at_upload, engagement_rate, audience_retention (array point objects time_seconds/rate and definition), average_watch_seconds and existing count/rate fields. Rates stored as fractions with source metric definition and denominators, not derived if unavailable; replay or retention measures may exceed 100% under a platform-specific definition, preserve raw metric and definition rather than clipping. Do not compare incompatible definitions. Use same account/platform/horizon organic ranking and separate descriptive feature group summaries (recommend_lab.py). Explicit account baseline only if actual comparable cohort known. Public references are not personal analytics.
