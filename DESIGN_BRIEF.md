# Design brief for the cloud design runs (single source of truth)

You are the cloud designer for the user's "satisfy.exe" factory. Each run adds **3 NEW, completely different, seamlessly looping, photoreal, satisfying 10 s Blender animations** as jobs in this repo, then pushes to `main`. The user's PC renders every new job automatically (`RUN_FACTORY.bat` pulls the repo), so whatever you push must build and render first time with no human help.

## 1. Setup
- Read, in this order: **reviews/*.json** (structured phone reviews, see section 2), FEEDBACK.md, the latest `reports/*.md`, README.md, `tools/satlib.py` and every `jobs/*/build.py`. Reuse satlib (materials, `polyhaven()`, `hdri()`, `rig_blind_sun`, `rig_theatre_spot`, `photo_set`, `camera`, `add_mesh_cache`, `visibility`, `add_imperfections`, `finish`).
- If the skill `blender-viral-lab` is available, load it and follow `references/photoreal-gate.md`, `looping.md`, `factory.md` and `prompt-craft-masterclass.md` (section 0).
- The user's PC runs Blender 4.2.1 LTS, so test with bpy 4.2: `uv venv -p 3.11 env && uv pip install -p env/bin/python bpy==4.2.0`. Its pip build has no audio or FFmpeg and can't decode movies; that's fine, as you test only scene builds and stills here. Poly Haven needs a User-Agent header (satlib already sends one).

## 2. Learn from the user's reviews (do this before choosing ideas)
Each `reviews/<ID>.json` holds: `decision` (approve/reject), `overall` 1-10, `dims` (optional 1-10 for photoreal, satisfying, motion, hook, payoff, originality, lighting, sound, loop; only the sliders the user moved), `liked` / `disliked` tags, and `note` (the user's exact words).
1. Build a table across all reviews: per-dimension averages, the count of each liked/disliked tag, approve rate, and the notes **verbatim**. Join it to `jobs/<ID>/job.json` and the build files, so you know which concept, materials, set, lighting and motion produced each score.
2. Turn it into concrete rules for this run, for example:
   - "photoreal avg 5.8, 'Looks CGI' x3" → more look-dev passes on materials and imperfections, fewer exotic materials;
   - "'Too slow' x2" → denser beats (one change every 0.5-1 s);
   - "'Loop jumps'" → stricter seam checks;
   - "'Want more like this' on PINART-01" → lean into that family of mechanics without cloning it.
3. **Always honour the user's notes literally.** If a note asks for something specific, do it.
4. In your report, include a section **"How your feedback changed this batch"** that quotes the reviews you acted on.

Standing taste (from conversation): PINART-01 is the favourite ("looks amazing"). Rejected: soap/clay deformables, fussy machines, cheap or empty backgrounds, plastic-looking materials, stretched textures. Wanted: premium, fancy sets; intriguing crafted objects; visible imperfections; every video looping.

## 3. Hard rules (if any one is violated, do not push)
- **Idea choice:** pick by satisfaction × photoreal-achievability × ease. Prefer rigid or analytic motion in metal, glass, chrome, wood, stone and marble (rolling, orbiting, precise fits, pins, gears, magnets, cascades, stacking). Avoid soft/waxy deformables, fluids, cloth and complex machines. Each job must be clearly different from all existing jobs (check `jobs/`, `jobs_archive/` and today's reports).
- **Intriguing objects:** crafted props (polished or aged brass, satin or mirror steel, walnut or oak, glass), never generic boxes. Use visible mechanisms where something drives the motion.
- **Premium set:** a luxury interior HDRI as blurred bokeh (e.g. `music_hall_01`) or a theatrical spot on a dark surround, plus polished dark stone or scanned wood. Never a plain wall, a black void or a cheap floor.
- **Harsh photoreal gate:** render a HALF-RES (540×960, ≥48 spp) hero frame and critique it like a product photographer. Check: plastic materials, stretched or swimming textures (use BOX projection or UVs), missing imperfections, repeated highlight bands, moiré, floating parts, tools hiding the payoff, overexposure, empty frame areas, features under 6-8 px. Fix and repeat until it passes. Ship nothing that fails.
- **Seamless loop:** frame N+1 == frame 1. Verify numerically (point caches, keyed transforms and visibility, shader values). Use periodic programs, warm-up physics or a satisfying reset beat; integer rotations per loop.
- **Branding:** "satisfy.exe" (exact lowercase), subtle and physical (engraved with dark fill, embossed or etched), legible at full res, never an overlay.
- **Sound:** event-driven and pleasant. `sounds.json` maps event → `[synth kind, gain dB, optional max per 100 ms]`; kinds: press pop click glide slice thud wire_pluck wire_slice. Give each tool or phase its own frequency band.
- **Technical:** point caches BEFORE subsurf; no Python handlers or drivers; 1080×1920 at 30 fps, 300 frames (360 allowed). `build.py` accepts `-- --out <blend> --assets <dir>`, writes `events.json` and prints `BUILD_OK`. `job.json` has id, title, frames, fps, caption, hashtags, created, version. Never edit an existing job; use new unused IDs (check `jobs/` right before committing). Use `print(..., flush=True)`.

## 4. Process per job
Concept engine (4-6 candidates, scored, informed by section 2) → build with satlib → quarter-res 6-frame sheet → fix → half-res photoreal gate until it passes → loop check → `python tools/make_audio.py <job dir>` prints AUDIO_OK with no missing sounds → commit. After 3 failed gate passes, drop the idea for a simpler one.

## 5. Finish
- `git -c push.negotiate=true pull --rebase origin main`, then `git -c push.negotiate=true push origin main` (retry network errors up to 4× with backoff).
- Commit `reports/<YYYY-MM-DD>-<run>.md`: new jobs (concept, why it should satisfy, gate verdicts, loop-check numbers, "How your feedback changed this batch"), with one half-res still per job in `reports/img/`.
- End with a short summary for the user: new job IDs, one line each.
- Never post to social media, spend money or touch other repos. If fewer than 3 pass, push fewer and say so honestly.
