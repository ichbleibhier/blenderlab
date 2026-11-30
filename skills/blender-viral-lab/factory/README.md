# satisfy.exe factory

Every folder in `jobs/` is one complete, original, **seamlessly looping** animation. The factory renders them on your PC one after another, unattended, and leaves finished videos in `output/`. Rendering uses no Claude/API usage.

## Start it (Windows)
1. Unzip this folder somewhere with space, e.g. `Documents\satisfy-factory`. Allow about 5 GB free; frames are deleted after each video is encoded.
2. Close other GPU apps (Blender windows, games, ChatGPT/Codex, overlays).
3. Double-click **`RUN_FACTORY.bat`**. Leave it running overnight; the PC stays awake while the window is open.
4. In the morning, open `output\<JOB>\`. Each job folder has `<JOB>.mp4`, `poster.png` and `caption.txt` (caption + hashtags).

- **Stop:** double-click `STOP_FACTORY.bat`. It finishes the current video, then stops. You can also just close the window.
- **Resume:** double-click `RUN_FACTORY.bat` again. Finished videos are skipped and half-rendered ones continue from their last frame.
- **Log:** `factory.log` records what was rendered, how long it took and any failures. A job that fails twice is skipped. Delete `work\<JOB>.fails` to retry it.
- **New jobs:** when this folder is a GitHub clone, the runner `git pull`s between videos, so new animations designed in the cloud appear automatically.

## Current jobs (all loop seamlessly)
| Job | What it is | Frames |
|---|---|---|
| STRATA-01 | Brass ripple die presses 4-layer clay, wire slice reveals folded strata. A fresh slab pushes the halves out and the roller returns | 360 (12 s) |
| PINART-01 | 1,936 chrome pins with real gravity: wave, rolling dome, ripples, gold spiral staircase, click cascade | 300 |
| THROW-01 | Wet stoneware on a wheel, brass plunger opens it, mirror-steel profile template presses a vase, trim curl, brass bell squashes it back | 300 |
| PLANE-01 | Brass flywheel + steel connecting rod drive an oak kanna that shaves rose / mint / butter soap into fat curls. The block rises one layer per pass, forever | 300 |

Expected time on an RTX 3060: about 14 s per frame, so roughly **75–85 min per video** (about 5 hours for all four). Speed varies per scene; see `factory.log` for actual times.

## Job contract (for new animations)
`jobs/<ID>/build.py` (bpy, Blender 4.2–5.x, uses `tools/satlib.py`) · `sounds.json` · `job.json` (`frames`, `fps`, `caption`, `hashtags`).
`build.py` must accept `-- --out <scene.blend> --assets <cache dir>` and write `events.json` next to the .blend. It must print `BUILD_OK`. No Python handlers or drivers: put deformation in point caches. Frame N+1 must equal frame 1.
