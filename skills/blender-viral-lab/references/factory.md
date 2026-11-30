# satisfy.exe factory — overnight, hands-off production of completely different animations

Purpose: how the cloud-design → GitHub → PC-render factory works, the job contract, and the per-animation design checklist.

User goal (2026-11-29): leave the PC running overnight and come back to many **completely different** finished animations, not variants. Chosen route: **cloud designs → (GitHub) → PC auto-renders**, 3 new animations per design batch.

- **Design (cloud, costs Claude usage):** each new animation is a new job built from `factory/tools/satlib.py` (materials, Poly Haven textures + HDRIs, lighting rigs, camera, caches, text). Each gets look-dev sheets, the harsh photoreal gate ([photoreal-gate.md](photoreal-gate.md)) and a loop verification ([looping.md](looping.md)). Test builds on the user's Blender major version (bpy wheel, e.g. 4.2.0).
- **Render (PC, free):** `RUN_FACTORY.bat` → `factory_runner.ps1` loops over `jobs/`: build → render (render_kit, checksummed resume) → audio (make_audio from events.json + sounds.json) → encode (Blender FFmpeg) → `output/<ID>/<ID>.mp4 + poster + caption.txt`. It frees frames and caches after each video, skips a job after 2 failures, honours a STOP file, keeps the PC awake and `git pull`s between videos when the folder is a git clone.
- **Delivery:** with GitHub connected, push new jobs to the user's repo and the PC picks them up automatically. A scheduled cloud task can design a new batch on a cadence the user approves. Without GitHub, send `satisfy-factory.zip` (≈60 KB) and the user unzips it over the old folder.
- **Throughput (measured 29–30 Nov 2026):** RTX 3060 ≈ 9–18 s/frame at the final profile; 10 s T1 videos took 49–61 min each and STRATA-01 (12 s) 96 min, so ≈ 6–8 videos per night. Never lower the quality floor to hit a count.

## GitHub (live since 2026-11-30)
Repo: **ichbleibhier/blenderlab** (public: never commit secrets; tokens live in the gitignored `post/secrets/`). The PC clones it once; `RUN_FACTORY.bat` pulls new jobs between videos. A scheduled cloud task adds new looping jobs (designed with this skill, passing the photoreal gate) and pushes them to `main`. Each job folder is self-contained, so never modify a job the user has already rendered: add new IDs instead.

## Job contract
`jobs/<ID>/build.py` · `sounds.json` (event → [synth kind, gain dB, optional max per 100 ms]) · `job.json` (id, title, frames, fps, caption, hashtags). The build must accept `-- --out <blend> --assets <dir>`, write events.json, print BUILD_OK, add caches BEFORE subsurf, and use no handlers or drivers. It must loop exactly.

## Design batch checklist (per new animation)
1. Concept engine ([concept-engine.md](concept-engine.md)): candidates from [format-library.md](format-library.md), score table, palette pass, beat check; completely different from existing jobs (check `jobs/` and `jobs_archive/`). Prefer T1 formats and the satlib T1 builders.
2. Build with satlib; quarter-res 6-frame sheet → fix the biggest problem; then a half-res hero frame → harsh photoreal gate until PASS.
3. Loop check (`loop_verify.py` on frame 1 vs N+1 + seam sheet), audio build check, lint_windows on any script changes.
4. Commit the job; push if GitHub is connected; otherwise re-zip.

## Design runner and phone review (live since 2026-11-30)
A dedicated cloud design session receives two scheduled runs a day (afternoon and evening) and pushes jobs to `main`; the user can pause them. Finished videos appear in the phone review app (GitHub Pages); approvals in `reviews/*.json` (decision, 1–10 ratings per dimension, liked/disliked, note, AI label) feed the next design run and the auto-poster (YouTube Shorts + TikTok inbox, 2 slots a day). Read `reviews/*.json` before designing.
