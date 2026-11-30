# Optional analytics check-in before generating new prompts

Purpose: when and how to ask for (or retrieve) post statistics before a new prompt, and how to turn them into honest insights.

For YouTube Shorts always ask for **engaged views** next to public views: public views count every replay since 31 Mar 2025, so a looping Short can show many more public views than people who watched. Record both (`lab.py stats --views N --engaged-views M`); details in platform-learning.md.

## When to ask

Whenever the user requests a new animation prompt, new idea, new batch, or the next creative experiment, check the last published asset(s) and their performance snapshot(s) **before generating**. Follow category-workflow.md: present evidence-based recommendation before category and fold missing analytics into the single intake; do not repeat platform questions. Ask or confirm the **target platform for the next video every time**, including first videos and after a skip of statistics. If a prior video exists and fresh metrics have not been supplied in this request, **first attempt automatic retrieval** per analytics-retrieval.md; only if that fails or leaves important gaps, combine the missing-data question with the next-platform question. Do not request a metric that was successfully retrieved. See platform-learning.md. Do not make the user fill out a long form as a prerequisite.

- If the request includes new statistics, ingest them and continue to insights and prompt creation without asking the same statistics question, once the next target platform is established.
- If the user says **Skip**, "no stats yet," "just make a prompt," or equivalent, proceed with available data, personal ratings, and atlas evidence once the target platform is established. Skipping analytics does not mean skipping the platform selection. No invented values, no penalty for missing values, and no repeat request during that prompt batch.
- If this is a first-ever video or none has been published, state that no audience data is available, ask the target platform if not yet specified, and proceed; don't ask for nonexistent metrics.
- If the user wants analytics only, give insights without automatically generating or rendering another animation. When revising an unpublished asset, use the creative feedback questionnaire; don't ask for nonexistent post analytics.
- If the user explicitly wants unattended prompt generation, respect the configured skip policy and log the reason. Never infer consent to publish or retrieve private platform data.

## Ask exactly what is useful

If automatic retrieval is complete, summarize retrieved stats and do not ask for stats again. Resolve only the remaining fields through category-workflow.md; ask for platform only if not already specified. Otherwise display only the applicable parts of this fallback check-in, identifying the relevant video(s):

> **1. Where will the next video be uploaded?** TikTok, Instagram Reels, YouTube Shorts, multiple platforms (specify), or undecided.
>
> **2. I couldn’t retrieve all the stats automatically.** You can send the post link, connect your analytics account, paste a screenshot from TikTok/Instagram/YouTube analytics, type whatever numbers you have, or reply **Skip**.
>
> **Essential missing fields only (if available):** video title or ID, actual platform/account, **upload date and local time (including timezone)**, analytics observation date/time or time since posting, views. If exact upload time is unknown, accept an approximate date/age and mark its precision; no guessing.
>
> **Useful extras not automatically retrieved:** likes, comments, shares, saves, average watch time, video length, completion rate, 1–3 second hold or retention, watch-time graph, follows gained, traffic source, and whether it was promoted. Any extras are optional.
>
> **Example format:** Next: Instagram Reels. Previous: TikTok, uploaded Nov 24 at 7pm Arizona time, snapshot Nov 25 at 7pm, 8,000 views, 400 likes, 25 shares, average watch 9s / 12s, 45% completed. (Illustrative only.)

Accept one or several posts; match each to its asset/template when known. Cross-posts are separate platform observations. Keep actual upload date/time and next intended destination distinct; never infer either from the other. If identity or observation age is ambiguous, use known context, or ask one focused question only if necessary and the user wants a precise comparison. Otherwise provide limited directional insights and carry on. Do not convert missing information to zero. Retain raw screenshots/text when authorized and store transcribed values exactly, marking rounded dashboard numbers as rounded. Resolve dates/timezones using known context. Do not invent exact dates, counts or denominators. Relative ages are usable as a descriptive snapshot if timestamps cannot be resolved; do not fabricate timestamps to satisfy the ranked analytics schema. Store such raw observations separately until resolved.

## Turn the stats into useful insights

Always return a short, understandable insight summary before the new prompt. Distinguish the user's own creative ratings from audience behavior. Include:

1. **How it performed:** views at the given age, comparison to the user's comparable platform/account videos if available, and sample size. If it's the first observation, show it as the baseline, not a victory or failure. If observations are too different in age/platform, explain that no fair comparison is available.
2. **What the stats suggest:** calculate only supported metrics (like/view, share/view, save/view, average watch seconds/duration, completion, retention changes). When watch time exceeds 100%, note potential replay rather than claiming precise rewatch count. Explain which numbers are promising or concerning relative to the user's own comparable baseline; avoid universal benchmark claims.
3. **Why it may be happening:** use actual video characteristics, user notes and retention graph (if supplied) to hypothesize why. An early drop may suggest an unclear opening; strong early hold followed by a mid-video drop may suggest a slow buildup; high completion but few shares may suggest a less distinctive payoff. These are hypotheses, not validated causes. Low views alone cannot identify a bad hook or predict future reach.
4. **What I will change for the next platform:** identify 1–3 concrete creative changes and the parts to preserve. Link changes to evidence, e.g. shortening a 4s setup to 1s if early drop is visible; bringing the contact moment into the first frame; retaining highly rated materials and increasing contrast in the final result. For controlled experiments choose only one principal change and lock the rest. Keep production efficiency and aesthetic quality independent from views.
5. **What to test next:** state the hypothesis, primary evaluation metric, comparable observation horizon (default 72h), and one missing metric that would help if available. Then deliver the requested complete prompt(s) from prompt-generation.md.

If the user skips or stats are not yet available, say briefly: "No new audience data; using your existing ratings, prior analytics, and the 100-video research. This next prompt is a test, not a proven winner." If prior analytics exist, you may provide an insight grounded in them, clearly stating snapshot age; do not imply that it is a fresh update.

## Save and repeat

- Use videos.jsonl and metrics.jsonl as described in experiment-protocol.md. For each resolved platform/account/video and observation time, store or explicitly correct that snapshot; do not add cumulative counts together.
- Save an entry in state.json or the prompt manifest with check_in_status (retrieved, provided, partial, skipped, not_yet_published, already_current), relevant video IDs, snapshot timestamps or unresolved age, cohort, insights, selected design change and hypothesis, plus target_platforms, target_accounts, actual platform of prior posts, upload local timestamps/timezones and precision. A skip is not a rejection or a zero-view outcome.
- Run the existing experiment_lab.py ranking tool when valid comparable data exists; include confidence/sample-size limitations. Keep historical data for future requests. Revisit the next checkpoint when the user asks for a new prompt again, but do not demand statistics for the same prompt batch after the user has skipped.
- When the next rendered animation is delivered, still ask the nine creative ratings and extra notes using creative-feedback.md. This is a separate feedback opportunity from the optional pre-prompt performance check-in.

## Example interactions (fictional; never use as actual performance data)

**User:** Make a new prompt for a gel cube animation.
**Claude:** Which platform is the next video for? I couldn’t access statistics for your last post; send its link, connect the account, paste analytics, or reply Skip.
**User:** Reels. Skip.
**Claude:** No fresh analytics; using existing preferences and research. I’ll test a clear immediate collision and final fit. [Full prompt follows.]

**User:** Next prompt for Shorts. Last Short had 2,000 views after 24h, 100 likes, average watch 8s on a 16s video.
**Claude:** Like/view is 5%, and average watch percentage is 50%. We lack a comparable cohort and early-retention data, so I can't tell whether it outperformed or where viewers left. I'll preserve your approved glossy materials and test a shorter buildup while keeping the main mechanic constant. Compare the next Short at 24h. [Full prompt follows.]
