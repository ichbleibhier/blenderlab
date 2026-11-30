# satisfy.exe factory

Every folder in `jobs/` is one complete, original, **seamlessly looping** animation. The factory renders them on your PC one after another, unattended, and leaves finished videos in `output/`. Rendering uses no Claude/API usage.

## Start it (Windows) — one-time setup
1. In PowerShell: `cd $HOME\Documents` then `git clone https://github.com/ichbleibhier/blenderlab`. Git for Windows is needed (`winget install Git.Git`). Allow about 5 GB free; frames are deleted after each video is encoded. If the repo is private, git will ask you to sign in to GitHub once.
2. Close other GPU apps (Blender windows, games, ChatGPT/Codex, overlays).
3. Double-click **`RUN_FACTORY.bat`**. Leave it running overnight; the PC stays awake while the window is open.
4. In the morning, open `output\<JOB>\`. Each job folder has `<JOB>.mp4`, `poster.png` and `caption.txt` (caption + hashtags).

- **Stop:** double-click `STOP_FACTORY.bat`. It finishes the current video, then stops. You can also just close the window.
- **Resume:** double-click `RUN_FACTORY.bat` again. Finished videos are skipped and half-rendered ones continue from their last frame.
- **Log:** `factory.log` records what was rendered, how long it took and any failures. A job that fails twice is skipped. Delete `work\<JOB>.fails` to retry it.
- **New jobs arrive automatically:** the runner `git pull`s between videos and whenever it is idle (every 30 min), so new animations designed in the cloud get rendered without you doing anything.

## Current jobs (all loop seamlessly)
| Job | What it is | Frames |
|---|---|---|
| STRATA-01 | Brass ripple die presses 4-layer clay, wire slice reveals folded strata. A fresh slab pushes the halves out and the roller returns | 360 (12 s) |
| PINART-01 | 1,936 chrome pins with real gravity: wave, rolling dome, ripples, gold spiral staircase, click cascade | 300 |
| THROW-01 | Wet stoneware on a wheel, brass plunger opens it, mirror-steel profile template presses a vase, trim curl, brass bell squashes it back | 300 |
| VORTEX-01 | Chrome bearings + cat's-eye glass marbles spiral down a satin graphite gravity well and drop through the centre; gilded-hall bokeh, black marble | 300 |

Expected time on an RTX 3060: about 14 s per frame, so roughly **75–85 min per video** (about 5 hours for all four). Speed varies per scene; see `factory.log` for actual times.

## Job contract (for new animations)
`jobs/<ID>/build.py` (bpy, Blender 4.2–5.x, uses `tools/satlib.py`) · `sounds.json` · `job.json` (`frames`, `fps`, `caption`, `hashtags`).
`build.py` must accept `-- --out <scene.blend> --assets <cache dir>` and write `events.json` next to the .blend. It must print `BUILD_OK`. No Python handlers or drivers: put deformation in point caches. Frame N+1 must equal frame 1.
