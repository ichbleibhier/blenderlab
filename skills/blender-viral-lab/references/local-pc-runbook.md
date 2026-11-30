# Local PC runbook — how the user runs productions on their own computer

Purpose: how the user runs productions on their own Windows PC (setup, ENVIRONMENT block, resume).

Use this whenever the chosen compute route is "local" / "my PC" / "my computer", and whenever a cloud session cannot reach the user's machine. The user's known hardware profile is RTX 3060, Ryzen 5 5600X, 32 GB DDR4, Windows (computer name seen once as THECOOLONE). Treat this as a profile to verify on the machine, never as measured fact: VRAM (8 GB or 12 GB variants exist), driver and Blender version must be checked by `scripts/pc_preflight.py` or `nvidia-smi`.

## 1 — Decide where the agent actually runs

| Situation | What to do |
|---|---|
| Session already runs on the user's PC (Claude Code terminal/desktop, Codex local) | Execute directly. Run preflight first. |
| Cloud session, user's PC offered through Remote Control and listed as usable | Request that folder; then run everything there with the machine's tools. |
| Cloud session, folder listed under "cannot be used" or no folders | Explain the stated reason in one line (usually: update the Claude desktop app, or use a non-hidden folder such as `Documents\viral_lab`). Offer the **direct run** route below. Never pretend to render. |
| User wants hands-off long render | Prefer the direct run: a local terminal session survives better than a remote attachment over many hours. |

A cloud container has no GPU and no Blender by default. Do not report scripts written in the cloud as tested on the user's GPU.

## 2 — One-time setup (Windows; give these exact steps)

Give each command in its own fenced block. Tell the user to use PowerShell.

1. Blender 4.5 LTS from blender.org (LTS download page). Default path: `C:\Program Files\Blender Foundation\Blender 4.5\blender.exe`.
2. ffmpeg: `winget install Gyan.FFmpeg` (then reopen PowerShell so PATH updates).
3. Git for Windows: `winget install Git.Git` (Claude Code on Windows needs Git Bash).
4. Claude Code: either the **Code** tab of the Claude desktop app, or `irm https://claude.ai/install.ps1 | iex`. (Codex or another local agent works too; the prompt is agent-neutral.)
5. Latest NVIDIA Studio or Game Ready driver so Cycles can use OptiX.
6. Project folder: `mkdir $HOME\Documents\viral_lab`, then `cd $HOME\Documents\viral_lab`.
7. Optional: copy `scripts/pc_preflight.py` into the folder and run `python pc_preflight.py` (or ask the agent to run it). It writes `machine_profile.json` with GPU, VRAM, driver, Blender version, Cycles device list, ffmpeg and free disk.

macOS/Linux: same steps with the platform's Blender build, `brew install ffmpeg` / package manager, and Metal (Apple) or OptiX/CUDA (NVIDIA). Do not promise OptiX on non-NVIDIA hardware.

## 3 — Launching a production

1. `cd` into the project folder, run `claude` (or open the folder in the desktop app's Code tab).
2. Paste the full production prompt. Every prompt for the local route MUST begin with the ENVIRONMENT block below (production-prompt-forge.md section 0), so the user does not need to add anything.
3. Approve permission prompts for Blender, Python, ffmpeg and free asset downloads. Suggest the user allow those tools for the session to avoid hundreds of prompts during render, but never claim to change their permissions.
4. Power settings: Settings → System → Power → Screen and sleep → "Never" while plugged in, for the duration of the render. Close games and GPU-heavy apps (VRAM contention).

## 4 — ENVIRONMENT block template (insert at the top of every local prompt)

```text
ENVIRONMENT (my PC)
- You run locally on my PC: <GPU>, <CPU>, <RAM>, <OS>. First run nvidia-smi (or pc_preflight.py if present) and record actual VRAM, driver, Blender version and Cycles devices in machine_profile.json.
- Blender: <path>. If missing, search standard install locations and confirm `blender -v`; do not install a different version without asking.
- ffmpeg/ffprobe from PATH.
- Work only inside the current folder. Never touch other folders.
- Automation: <full | assisted | script-only>. Full = build, test, optimise, render, export without stopping; still ask before purchases, paid services, uploads/posting, or installing software beyond free licensed assets.
- Run Blender headless: blender -b <file> --python <script>. Keep source, assets, frames, logs in this folder so the job survives restarts. If I say "resume the render", continue from manifest.json, re-verifying checksums.
- Use render_kit.py (GPU setup, benchmark, checksummed resumable render, verify, encode), audio_kit.py (event-driven Foley mix) and lab.py (project log), copied from the skill's scripts/ folder.
- At the start print a short plan; after benchmarking print the forecast full render time and peak VRAM before continuing.
```

## 4b — Tool commands on the PC (PowerShell, inside the project folder)

- `python lab.py init` — creates viral_lab/ with default preferences.
- `python pc_preflight.py --output viral_lab/machine_profile.json`
- `& "C:\blender\blender.exe" -b scene.blend --python render_kit.py -- benchmark --profile final --frames 90,210`
- same with `-- render --profile final --frames 1-300 --out frames` (rerun the identical command to resume)
- `python render_kit.py verify --out frames --frames 1-300 --width 1080 --height 1920`
- `python audio_kit.py mix --events events.json --cues cues.json --fps 30 --duration 10 --out audio.wav`
- `python render_kit.py encode --out frames --fps 30 --audio audio.wav --mp4 output\final.mp4`
- After review/posting: `python lab.py rate …`, `python lab.py post …`, `python lab.py stats …`, `python lab.py status`.

## 5 — GPU rendering settings that matter on an RTX 3060

- Preferences → System → Cycles Render Devices → OptiX, GPU only (set via bpy: `prefs.addons['cycles'].preferences.compute_device_type='OPTIX'`, call `get_devices()`, enable the RTX device, scene `cycles.device='GPU'`). Verify by reading the device list back, not by assuming.
- Denoiser: OptiX (fastest) or OpenImageDenoise GPU; compare one frame each for detail loss on fine relief/text. Denoise every full frame.
- Adaptive sampling: start noise threshold 0.02, max 256; tune with matched crops. Persistent data on for animations. Tile size default (Cycles X handles it).
- VRAM budget: keep below ~85% of measured VRAM. Biggest consumers: 4K/8K textures, adaptive subdivision dicing, hair/particles, volumes. Downsize textures not seen up close to 2K/1K first.
- One Blender render process at a time on a single consumer GPU. CPU bakes can run in parallel only if RAM allows (32 GB: at most one heavy bake alongside).
- Typical forecasting: render 2 representative frames after a warm-up frame, multiply the mean by the frame count, add 15% for encode/retries. Report as a forecast, re-measure after any settings change.

## 6 — Resume and recovery

- Frames go to `frames/####.png` via `.partial` then atomic rename; `manifest.json` stores per-frame SHA-256, dimensions and a fingerprint of effective render settings.
- On restart: re-hash existing frames, render only missing/corrupt/mismatched ones. Do not trust file existence alone.
- Encode only when all frames verify. Keep previews in `previews/` separate from `frames/`.

## 6b — Known facts about this user's PC (from the first real run, 2026-11-29)

- Blender lives at `C:\blender\blender.exe` (4.2.1 LTS). Put this exact path in the ENVIRONMENT block; 4.2 LTS supports Cycles OptiX + OptiX/OIDN denoise.
- GPU: RTX 3060 12 GB; ~1.7 GB used at idle by desktop apps. Ask the user to close Blender UI, ChatGPT/Codex, overlays before final renders.
- Claude Code uses Git Bash on Windows: `ls "C:\Program Files\..."` fails (trailing backslash escapes the quote). Use the PowerShell tool or `/c/Program Files/...` paths.
- "Waiting for API response · will retry" = network/API hiccup, not a hang: wait; if stuck press Esc and type continue; `claude --continue` restores a closed session.

## 7 — Troubleshooting table (give the matching fix, not a lecture)

| Symptom | Likely cause | Fix |
|---|---|---|
| Cycles renders on CPU, very slow | OptiX not enabled in headless prefs | Enable device in script each run; print device list |
| "Out of GPU memory" | Textures/dicing too heavy | Halve texture res, raise dicing rate, disable unused high-poly objects, close other GPU apps |
| Black or pink frames | Missing textures/paths | Pack resources or use relative paths; check assets.json |
| Grainy reflections after denoise | Too few samples in glossy regions | Lower noise threshold for that region's materials or raise max samples; compare crops |
| Flicker between frames | Denoiser on very low samples, changing seeds | Fixed seed or animated seed tested; raise min samples |
| ffmpeg not found | PATH not refreshed | Reopen PowerShell or call full path |
| Agent stops mid-render | Session timeout/sleep | Restart `claude` in folder, say "resume the render" |
| "Waiting for API response… will retry" | Network/API hiccup | Wait for retry; Esc + "continue"; or `claude --continue` |
| Bash errors on Windows paths | Git Bash quoting | Use PowerShell tool or /c/... paths |
| Remote Control folder "cannot be used" | Old desktop app or hidden folder | Update the Claude desktop app; use a normal folder under Documents |

## 8 — After the render

Ask the user to send the MP4 (or poster + 2–3 stills if upload is too large) and the `qc_report.md`. Then run the creative-feedback questionnaire, record real timings in `videos.jsonl` (render_seconds, hardware_id), and continue the adaptive loop (adaptive-learning-loop.md).
