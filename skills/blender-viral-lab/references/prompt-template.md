# Fill-in production prompt template (V28)

Purpose: the copy-and-fill skeleton for every production prompt, including the outside-the-block delivery order.

Copy this skeleton, replace every <…>, delete sections marked (if) when not applicable. Rules for each section: production-prompt-forge.md. Craft: prompt-craft-masterclass.md. Defaults: user-profile.md. Keep numbers everywhere.

Outside the code block, in this order:
1. **Decisions:** tier · category · platforms · interaction · branding · renderer · route · automation · priority · key trade-off
2. **Why this concept:** the concept score table (concept_lab.py score, labelled design judgement) + 2–4 lines on why the winner beat the runner-up, with evidence IDs/n and confidence
2b. **Palette pass:** the PALETTE CHECK line (hue relationship, angle, luminance ratio, verdict)
3. **What changed from your feedback/stats:** 2–4 lines (or "first prompt: no prior feedback")
4. The code block below
5. **How to run it:** exact local steps (folder, `claude`, paste, resume)
6. **Cost/time:** AI vs render, measured vs forecast vs unknown
7. **Follow-up fixes:** 2–3 copyable one-liners
8. **Best run in:** tool + reasoning tier

```text
ENVIRONMENT (my PC)                                   (if local/rented route)
- You run locally on my PC: <GPU>, <CPU>, <RAM>, <OS>. First run pc_preflight.py (or nvidia-smi + blender -v) and save machine_profile.json.
- Blender: <path>. ffmpeg from PATH. Work only inside this folder.
- Automation: <full|assisted|script-only>. Ask before purchases, paid services, uploads, or new software beyond free licensed assets.
- Use render_kit.py for GPU setup, benchmark, checksummed resumable rendering and encode; audio_kit.py for event-driven Foley mixing; lab.py to log runs.
- Headless Blender. Keep everything in this folder. If I say "resume the render", rerun the same render_kit command.
- Print the plan first; after benchmarking print forecast render time and VRAM.

CARRIED-FORWARD LEARNING
- <rule> — <source asset / feedback / stat>
- <locked control> — rated <9/10> on <asset>

OBJECTIVE
<one sentence: action + visual reward + duration + platforms + experiment ID + what a silent viewer understands>

VISUAL DESIGN / BRAND
- Brand: <none | "satisfy.exe" subtle and crafted: method (engraved + fill / gilt / debossed / cast / inlay), part, depth mm, font, cap height mm, when visible; never glow, neon, overlay, floating or plaque>
- HERO <NAME>: <dimensions mm>, <material params>, <imperfections>
- <MECHANISM NAME>: <dimensions>, <material>, <how it moves>
- SET: <surface + PBR source>, framing fraction
- PALETTE: hero <material #hex>, background <#hex>, base <material>, accent <#hex>
- PALETTE CHECK: hero <#hex> vs background <#hex>: <relation> (<angle>°), luminance <x.xx>:1, chroma <a>/<b> → PASS (<luminance|hue>-carried)
- LIGHT: <one of the seven named rigs> (satlib rig_<…>): key <angle, size, K>, fill <ratio>, rim <direction>, HDRI <id + use>; look-dev alternative: <second rig>
- CAMERA: locked, <focal> mm, <angle>, safe zones (avoid bottom 20%, right 12%)

TIMELINE / CHOREOGRAPHY (<fps> fps, frames 1-<N>; one line per beat, a beat at least every 1.5 s = <45 frames>)
- f1: <hook: already moving / in contact> [sound: <phase-1 sound>]
- f<a>: <beat> [sound: <…>]
- f<b>: <escalation / second phase> [sound: <different timbre>]
- f<c>: <PAYOFF / twist>, hold <1-2> s [sound: <most distinctive>]
- f<d>: <RESET beat: named mechanism> [sound: <own reset sound>]
- LOOP: <reverse-state | conveyor/modulo | cyclic math | hand-off | rotation symmetry>; frame N+1 == frame 1, verified with loop_verify.py (images + pc2)

TECHNICAL PLAN
- Format <atlas format id + name>, cost tier <T1|T2|T3> (<measured | estimate until benchmark>)
- <renderer + version check>, <construction method: satlib builder if one exists>, <deformation/physics method + fallback>
- Deterministic, seeded; events.json with every sound-relevant event frame
- Validation: <scene-specific geometry/contact checks>

LOOK DEVELOPMENT, PERFORMANCE AND AUDIO
- Look-dev stills f<…> in two different named light rigs; macro swatches; phone-size check
- Full-speed preview (labelled) for pacing
- render_kit.py benchmark --profile final --frames <2 representative> → forecast; cap <hours>
- Native excerpt f<…>-<…> before full run
- Audio: <event → sound family list>; audio_kit.py mix (licensed takes) or placeholder for timing only; 3 s audio+motion preview

RENDER / DELIVERY
- 1080x1920, <fps> fps, <N> frames, H.264 CRF 16 + AAC 320k; output\<ID>_final.mp4
- Save .blend, scripts, events.json, assets.json, previews, poster, qc_report.md, README with run/resume commands

AVOID
- <visible shortcut> → <correct method>   (4–8 scene-specific items, cite past feedback)

DEFINITION OF DONE
- Technical: <named stills, excerpt clean, checks pass, render_kit verify ok, ffprobe frame count>
- Creative (separate): <thumbnail frame, payoff surprising, sound pleasant>; rework if it reads as a generic demo
- Present for my 1-10 ratings; never self-approve

EXPERIMENT / PLATFORM
- Variable: <one principal change> · Controls: <locked> · Horizon: 72 h per platform
- Caption: "<…>" · Hashtags: <3-5> · CGI/AI disclosure · Do not upload
```
