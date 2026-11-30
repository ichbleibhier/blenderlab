# STRATA-01: Strata Clay Press & Wire Reveal

Designed and tested in the cloud, rendered on your PC with no Claude/API usage during rendering.

## Render it (Windows)

1. Unzip this folder anywhere, e.g. `Documents\viral_lab\STRATA-01`.
2. Close other GPU apps: Blender windows, games, ChatGPT/Codex desktop, overlays.
3. **Optional, about 10 min:** double-click `PREVIEW_ON_MY_PC.bat` for a 540×960 preview to check the motion.
4. Double-click **`RENDER_ON_MY_PC.bat`**.

It does everything automatically:
- finds Blender (`C:\blender\blender.exe` first);
- builds the scene and downloads free CC0 textures from Poly Haven;
- switches Cycles to your RTX 3060 (OptiX + OptiX denoiser) and applies the final settings: 1080×1920, 30 fps, adaptive sampling at noise threshold 0.02 with max 256 samples, 8 bounces, persistent data;
- benchmarks 2 frames and shows the forecast, asking you only if it's over 8 hours;
- renders all 300 frames with checksums and resume;
- builds the audio and encodes `output\STRATA-01_final.mp4`, plus `output\poster_f280.png` and `output\render_report.md`.

The PC stays awake while the window is open. To stop, press Ctrl+C. **To resume, double-click again**: only missing or corrupt frames are re-rendered.

Options (run from PowerShell in this folder):
- `.\RENDER_ON_MY_PC.bat -Blender "D:\path\blender.exe"`
- `.\RENDER_ON_MY_PC.bat -Rebuild` rebuilds the scene after editing `build_strata.py`.

## Files
| File | What it is |
|---|---|
| build_strata.py | builds the whole scene deterministically (Blender 4.2 LTS–5.x) |
| render_kit.py | GPU setup, render profiles, benchmark, resumable checksummed render, verify |
| encode_video.py | MP4 encode with Blender's built-in FFmpeg (no extra install) |
| make_audio.py / audio_kit.py | event-timed soundtrack from events.json |
| events.json | every sound-relevant event frame (row releases, wire, slide…) |
| lookdev/ | cloud look-dev stills (quarter resolution, CPU, low samples) |
| previews/ | cloud low-res motion preview |

## Known limits (honest)
- **Audio is a draft** (clay press ≈ low warm 100–250 Hz, suction pops ≈ 350 Hz, wire: tonal "ting" ≈ 900 Hz + singing slice ≈ 1.4 kHz, so every tool sounds different). It's original synthesized Foley, timed exactly to the events, but not recorded material. Listen before posting. To upgrade, put licensed takes in `sfx\`, list them in `cues.json`, then run `python audio_kit.py mix …` and re-encode. The video does not need re-rendering.
- **Deformation is analytic**, not a physics solver. Clay embossing is plastic, so a heightfield of die relief × rolling contact, with depth-decayed strata, is the right tool. Release lips and the bow wave are art-directed.
- **Slab corners are square,** not the 3 mm radius in the spec.
- **The front half slides 30 mm and doesn't tilt.** An 18 mm slide plus tilt would have hidden the reveal from this camera angle.
- **Brand:** "satisfy.exe" appears as raised letters in a debossed cartouche on the clay, and engraved on the roller end-cap. Check legibility in the final.
- **Cloud testing:** scene build, materials, look-dev and the encoder were tested in the cloud on Blender 4.2.0, CPU only. GPU/OptiX speed is only known after your benchmark.
