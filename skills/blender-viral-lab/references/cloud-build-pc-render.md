# Cloud build → PC render (the low-cost default route)

Purpose: the low-cost route: build and look-dev in the cloud with bpy, render on the user's PC with one click; Windows script checklist.

Use when the user renders on their own PC (RTX 3060) and wants the lowest cost and wait. The expensive part of a production is the **agent's thinking loop** (API usage). The final render costs no API usage and runs best on the user's GPU. So we split the work:

| Step | Where | Why |
|---|---|---|
| Design, bpy scene script, look-dev iteration, audio, packaging | Cloud session (CPU, bpy wheel) | Many fast iterations; nothing billed per-hour on the user's machine; no Windows quirks |
| Final 1080×1920 Cycles render + encode | User's PC via one double-click | GPU OptiX; zero API usage; resumable |

## Cloud setup (once per session, about 2 min)
- Install bpy matching the user's Blender **major.minor** in a venv: Blender 4.2 → Python 3.11 + `bpy==4.2.0`; 5.x → Python 3.13 + `bpy==5.x`. With uv: `uv venv -p 3.11 env && uv pip install -p env/bin/python bpy==4.2.0`. Test on the user's version, because .blend files are not backward compatible. That's why the PC rebuilds the .blend from the script.
- The pip bpy builds lack audio (Audaspace) and, on 5.x, the FFmpeg writer. Test encode paths for video only here; the user's Blender has both.
- Poly Haven: send a `User-Agent` header (the default Python UA gets 403). Verify md5 from the API.

## Build contract (every project folder)
- `build_strata.py`-style deterministic builder: factory-startup, no add-ons, relative paths, point-cache (`.pc2` + Mesh Cache modifier) for per-frame deformation, keyframed visibility swaps. No Python handlers or drivers that need auto-run.
- `render_kit.py` (profiles, benchmark, resume), `encode_video.py` (Blender FFmpeg), `make_audio.py` + `audio_kit.py`, `events.json`.
- `render_on_pc.ps1` + `RENDER_ON_MY_PC.bat` + `PREVIEW_ON_MY_PC.bat`. These find Blender (`C:\blender\blender.exe` first), keep the PC awake only while running, build, benchmark (ask only if the forecast is over 8 h), render, verify, audio, encode and report. Use Blender's bundled Python; ffmpeg is not required.
- README with honest limits. Zip it and send it with SendUserFile.

## Look-dev loop in the cloud (cheap and effective)
1. Quarter-res (25%), 24 spp, OIDN stills of 4 key frames: about 5 s each on 4 CPU cores. Combine them into one hstack sheet and look at it.
2. Fix the biggest visible problem per iteration (composition, exposure, light direction, materials). Diagnose with targeted tests, not guesses: ray-cast toward the sun to prove shadow casters, a sun-only render to find fill wash-out, a 50% crop for detail.
3. Stop when the key frames read well at phone size. Final quality is judged on the PC render.
4. Optional motion check: 20% res, 10 spp, every 2nd frame. This takes about 15 s/frame on CPU (≈40 min), so run it in the background while packaging.

## Lessons from STRATA-01 (2026-11-29)
- Aim the sun with `(-to_sun).to_track_quat('-Z','Y')`. Hand-written Euler angles pointed it the wrong way, so the blind slats cast nothing on the subject.
- Fill and reflection-card lights at "normal" strengths washed out low raking key light. Start the fill at ≤3% of the key's effect, check sun-only, then add fill.
- An empty `ed.strips` collection is falsy. Use `hasattr`, not `or`.
- `$profile` is a reserved PowerShell automatic variable. Don't reuse it.

## Efficiency playbook (measured on STRATA-01, 2026-11-29)

Real costs observed in the cloud (4 CPU cores, bpy 4.2.0): scene build 9 s · quarter-res 24 spp still ≈ 5 s · half-res crop ≈ 20 s · 20%-res motion preview ≈ 15 s/frame (150 frames ≈ 40 min). Agent turns, not compute, were the main cost, so cut turns:

1. **Start from known-good presets, don't rediscover them.** Copy `examples/strata-01/build_strata.py` and keep its lighting rig unless the concept needs another: blind-slat sun aimed with `to_track_quat`, sun 14 at 13° from the back-left of the camera, fill 0.35, reflection card 0.8, rim 2.5, AgX exposure −0.55, a 70 mm locked camera at 41°/0.37 m, ivory clay #D8C9AE. It took 6 look-dev passes to find these.
2. **Look-dev pass = one 4-frame sheet (≈25 s).** Fix the biggest visible problem per pass. If a fix doesn't show up, diagnose immediately rather than re-guessing: ray-cast toward the sun, a sun-only render, or a 50% crop. Two of the STRATA bugs needed exactly that.
3. **Skip the cloud motion preview by default.** Key-frame sheets plus `PREVIEW_ON_MY_PC.bat` (GPU, ~10 min) are cheaper. Only run a cloud motion pass when pacing is genuinely uncertain, then at 15% res, 8 spp, every 3rd frame, in the background while packaging.
4. **Readability rules that avoid revision rounds:**
   - thin hero parts (wires, threads, edges) at least 6–8 px wide at 1080 px final width, plus a bright, low-roughness material to catch the key light;
   - every tool or phase gets its own sound in its own frequency band. For STRATA: clay press ≈100–250 Hz warm noise, suction pop ≈350 Hz, wire pluck ≈900 Hz tonal, wire slice ≈1.4 kHz resonant hiss. User feedback: the wire must not sound like the stamping.
5. **Audio-only and look-only revisions never redo motion.** events.json drives the sound (remux only), and point caches are reused when only materials or light change.
6. **Package once, update in place.** The PC launcher rebuilds automatically when `build_strata.py` is newer than the .blend, and render_kit's fingerprint includes the .blend hash, so stale frames are never reused. The user can simply unzip the update over the old folder and double-click.
7. **Keep replies short.** State what changed, one image or sheet, and the next action. No full recaps.
- Windows PowerShell 5.1 parses hex literals ≥ 0x80000000 as negative Int32. Use decimal with `[uint32]` casts (e.g. `[uint32]2147483649`) for Win32 flags, and wrap non-essential calls (keep-awake) in try/catch so they can never stop a render.

## Windows script checklist (mandatory before sending .ps1/.bat)

Target **Windows PowerShell 5.1** (the default), not PowerShell 7. Run `python scripts/lint_windows.py <package-folder>` and fix every finding before calling SendUserFile.
1. No hex literals ≥ 0x80000000: 5.1 makes them negative Int32. Use `[uint32]<decimal>` (PS001; this crashed STRATA-01's first run).
2. Never assign automatic variables: `$profile`, `$home`, `$host`, `$input`, `$args`, `$error`, `$pid`, `$pwd` and so on (PS002).
3. Wrap every non-essential Win32/P-Invoke call (keep-awake, notifications) in `try { } catch { }` with a friendly fallback message (PS003).
4. No `&&` / `||` chains; use `if ($LASTEXITCODE -eq 0) { }` (PS004).
5. Here-string terminators `"@` must start at column 1 (PS005).
6. `.bat` files use CRLF line endings and call `powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0script.ps1" %*`, then `pause` so errors stay visible (BAT001).
7. Use paths relative to `$PSScriptRoot`; search `C:\blender\blender.exe` first, then Program Files.
8. Use Blender's bundled Python (`<blender>\<ver>\python\bin\python.exe`) and Blender's FFmpeg, so the user needs nothing extra installed.
9. A PowerShell parser can't be executed in the cloud sandbox, so the lint plus a careful read are the gate. Say so honestly when delivering.
10. **Always give Blender ABSOLUTE output paths** (`pathlib.Path(p).resolve()`) and set `use_file_extension = False` when you name the file yourself. On Windows, Blender resolved a relative `render.filepath` against the drive root (`C:\benchmarks\…`), not the working directory. This broke STRATA-01's first benchmark. It can't be reproduced on Linux, so the rule must be followed rather than tested.
11. Launch render/benchmark Blender runs with `--factory-startup`. The user's add-ons (Substance, BlenderKit) otherwise load on every run, slowing it down and risking side effects. GPU devices are set inside render_kit, so factory preferences are fine.
12. Check that each step's expected output file exists before reading it, and throw a plain-English error that says "send the messages above to Claude".

### Measured on the user's PC (STRATA-01, Blender 4.2.1, RTX 3060 12 GB, OptiX)
- First run: about 1 min 56 s of one-time OptiX kernel compile.
- Final profile (1080×1920, adaptive 0.02, max 256 spp, OptiX denoise): about 14 s/frame, GPU memory ~1.27 GB peak. So a 300-frame film takes roughly 70–80 min. Use this as the forecast prior for similar scenes and re-benchmark per scene.
- **BAT002:** in a `.bat` file, FOR loop variables are `%%X`, never `%X` (that only works typed at the prompt). Writing .bat files with `printf` silently turns `%%` into `%`, which crashed SETUP_POSTING.bat instantly. Write .bat files from Python with explicit CRLF, prefer `if exist … set` chains over FOR loops, and always run lint_windows.py.
