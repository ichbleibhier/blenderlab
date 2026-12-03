# Platform-specific creative and timing learning

Purpose: how to choose the destination, keep TikTok and Shorts evidence separate, and read each platform's view counts correctly (Nov 2026 facts below).

## Platform facts, November 2026 (dated, sourced; re-check before relying on them)
Source: the user's Reference Atlas §19 (30 Nov 2026), which cites the sources named here. These are reported facts about counting, not ranking secrets.

| Fact | Since | Source cited in the atlas | What the skill does |
|---|---|---|---|
| A Short logs a **public view** every time it starts or replays, with no minimum watch time | 31 Mar 2025 | vidIQ, "How the YouTube Shorts algorithm works in 2026" | Store as `views` with `view_definition=shorts_public_starts_and_replays_since_2025-03-31` |
| YouTube Studio keeps **engaged views** (the old metric, excludes loops); monetisation uses engaged views and engaged watch hours | 2025, still current Nov 2026 | Tubefilter, "engaged views" | Store separately: `lab.py stats --engaged-views N`. Never compare one to the other |
| YouTube extended **first-frame view counting to all formats**, without restating old totals | Aug 2026 | Notebookcheck; ppc.land | Never compare post-2025 public counts with older atlas references as if they meant the same thing |
| Seamless loops that people let replay add plays to the public counter | — | mubert | One more reason for the loop rule; it does **not** prove reach. Judge with engaged views, avg watch, 3 s hold |
| Shorts can be up to 3 minutes | Oct 2024 | Toptal | Atlas median length was 21 s; test length per mechanic, not as a cause |
| TikTok public views also count starts and replays | (YouTube aligned to this model) | TechCrunch | Label `view_definition=tiktok_public_starts_and_replays` |
| TikTok/Reels "shifted toward retention" in 2026 | 2026 | creator-blog commentary | **Unverified industry claim.** Measure 3 s hold and average watch yourself |
| TikTok's caption block and right rail cover more of the frame than Shorts | — | atlas §19.2 | Hero in the upper-middle; nothing important in the bottom 20% or right 15% |

Snapshot checklist per post (atlas §19.4): 24 h and 72 h; views, **engaged views (Shorts)**, likes, shares, saves, average watch time, 3 s hold. Fair cohorts only: same platform and account, 72 h ± 12 h, organic, n ≥ 3.

## Required next-platform selection

Within the single category-workflow.md intake (after recommendation, category and concept), ask or confirm for each new prompt, concept batch or publishing plan: **Where will this animation be uploaded? TikTok, Instagram Reels, YouTube Shorts, multiple (which ones), or undecided?** If already specified in the current request, acknowledge the choice, do not ask again. Never assume the next destination from the previous video's platform. Ask this even on the first video and when the user skips analytics. Combine with the optional analytics check-in if a previous post exists. If undecided, provide a platform-neutral master with conditional variants; don't claim a platform-specific winner. Respect an explicitly configured unattended target and log it. Ask for confirmation again before actually posting if the destination changed or is ambiguous; knowing the platform is not authorization to publish.

For past posts, distinguish **where the video was actually published** from the intended platform. Retrieve actual platform/account, video ID or title, publication date and time, and observation date/time automatically first using analytics-retrieval.md; ask only for missing details, such as the local timezone or actual upload time if different from publication time. Accept screenshots and approximate dates/times when necessary. Record precision and raw wording. Convert exact timezone-aware times to UTC for age comparisons, retaining the original local time and timezone for posting-slot analysis. If exact dates/times are unavailable, retain the unresolved record rather than inventing a timestamp. A cross-posted asset has a common asset_id and distinct video_id for each platform/account.

## Separate evidence and profiles

Maintain `viral_lab/platform_profiles.json` keyed by platform then account. Use the existing rank command separately for shorts, reels and tiktok, at matched observation horizons (2h/24h/72h/7d) and only for valid comparable records. Maintain an explicit version/updated date, sample size, date range, strengths, weak spots, promising hypotheses, preferred/uncertain duration ranges, hook patterns, framing, payoff, audio, caption/hashtags, audience distribution, posting-slot observations, and next experiments. Use actual creative reviews for user's preferences; they are not audience statistics. Never pool raw views or treat view definitions as identical across platforms. Cross-platform observations can inspire exploratory hypotheses, but account-specific evidence for the chosen platform takes priority.

When sample sizes are small or no target-specific data exists, say so and use the atlas and other-platform evidence only as weak priors. The original atlas is mostly Shorts, with only four TikTok examples and no verified Reels sample; never infer Reels-specific performance from it. Don't fabricate optimal posting hours or platform algorithms.

## Platform-specific output

For the selected destination, inspect actual platform/account history and adapt one principal experiment variable at a time: first-second hook, duration, pace, final payoff, loop, audio, captions, hashtags, composition/safe areas, and when to post. Use 1080×1920 / 30 fps as a shared sensible production default, subject to current platform specs. Verify current official upload requirements and relevant policies if making a factual claim about them. Treat distribution/algorithm assumptions as hypotheses. Distinguish metrics that are actually reported by the platform (e.g., retention, saves, shares, viewed vs swiped if available); don't synthesize missing metrics.

For multiple platforms, produce a reusable high-quality master and only meaningful platform-specific variations, with separate proposed captions, crop/text safe-area checks, edits or audio where justified. No needless re-render if a shared master or inexpensive post-processing is sufficient. Each destination has its own experiment record, expected evaluation horizon, and eventual upload timestamp/snapshot. Vary one factor if testing a platform-specific creative change; do not claim a causal platform comparison between different audiences.

## Posting day and hour analysis

From sufficiently precise local upload timestamps, derive weekday and local hour using the confirmed audience/account timezone when available. Record timezone, not just UTC offset; avoid unconfirmed daylight-time conversions. Use coarse time slots (e.g. morning, afternoon, evening) only when useful and consistent with the user's schedule. Compare within the same platform/account and horizon, show sample counts and median views/retention; account for template, date, paid traffic, audience changes and cross-posted duplicates. Treat fewer than three independent posts per slot as exploratory, and seek replication (at least five per slot preferable). Don't recommend a fixed “best time” from one hit or a blended comparison. Suggest a next posting-slot test with unchanged creative controls when adequate evidence exists; otherwise choose a convenient time and log it. Posting-date/time correlation is not causation.

## Example prompt-cycle exchange (fictional)

**Claude:** Which platform is the next video for: TikTok, Reels, Shorts or multiple? For the last upload, which platform was it on, what date/time (timezone) was it posted, and how many views/likes/watch-time did it get? You can paste a screenshot or skip stats.

**User:** Next is Reels. Previous TikTok posted Monday at 8pm Arizona time, 4,200 views after 24h, 42 shares.

**Claude:** The TikTok share/view ratio is 1%. I don't have comparable TikTok posts or Reels data, so this is an exploratory baseline, not an established platform trend. I'll keep the liked mechanical concept and create a Reels-ready prompt with a prominent first contact and legible final transformation. We will record the actual Reels posting time and assess it separately at 24h/72h. [Full prompt follows.]

## Audience log (real account data; append, never overwrite)

What to collect from each TikTok "Video analysis" screen (transcribe exactly, unknown = null) into `analytics/tiktok_manual.jsonl`: views, likes, comments, shares, saves, total play time, average watch time (s), watched full video (%), average retention (%), the second where most viewers stopped, the second where most liked, traffic sources (For You / profile / search), search queries; from Analytics → Viewers: gender, active hours, total vs new viewers. YouTube numbers arrive automatically from the PC as `analytics.json` on the phone site (views, likes, comments per video; retention needs YouTube Studio screenshots).

### 2026-12-03, first week, TikTok (n = 3 videos, one new account: LOW confidence, hypotheses only)
| Video | Views | Avg watch | Full watch | Avg retention | Biggest drop | Likes peak |
|---|---|---|---|---|---|---|
| Hex roller over gradient slab (pre-factory, 9.07 s) | 512 | 3.2 s | 8.6 % | ~35 % | – | 0:02 |
| PINART-01 (10 s) | 190 | 3.5 s | 9.1 % | 34 % | 0:01 | 0:01 |
| VORTEX-01 (10 s) | 186 | 4.5 s | 9.8 % | 44 % | 0:01 | 0:03, 0:07 |
Account: 805 post views, 97.9 % from For You, 0 shares/saves/follows, viewers 70 % female, only search term "asmr", most active Tuesday 18:00-19:00.

What it suggests (to test, not proven):
1. **The first second is the bottleneck.** Every video loses most viewers at 0:01 and ~190 views is TikTok's first test batch that was not extended. A slow or ambiguous opening (PINART's gentle wave) loses people before the satisfying part. Rule for new jobs: at frame 1 the hero is already in big, obvious, high-contrast motion toward a visible goal, and the most satisfying moment (or a taste of it) lands inside the first 2 s, not only at the payoff.
2. **Audience taste and the user's taste differ.** The user rated VORTEX 5/10 ("too fast, boring") and loves PINART, but VORTEX held viewers best (44 % vs 34 %). Constant readable motion with colourful moving parts from frame 1 may hold strangers better. Keep ratings and stats separate (priority: user instruction > quality floor > ratings > stats), but feed both into the next batch.
3. **Completion is low (~9 %).** Test 7-8 s loops against 10 s, and choose the loop's start frame so frame 1 is the most active moment (a seamless loop can start anywhere: rotate the start, don't re-render).
4. **Sound matters to this audience** ("asmr" is the only search; 70 % female viewers): soft, crisp, ASMR-style Foley (sound-library.md), #asmr in hashtags.
5. **Timing:** post TikTok drafts so they go live around 18:00 local on weekdays (viewers peak 18:00-19:00); one week of data, re-check weekly.
Next experiments (one variable each, compare at matched age, n ≥ 3 per arm before deciding): A) hook-first opening vs build-up opening; B) 7-8 s vs 10 s; C) rotated start frame on an existing loop.
