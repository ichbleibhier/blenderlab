# Sound library and satisfying sound design

Purpose: how to give every animation high-quality, copyright-free, genuinely satisfying sound by combining a large curated sound library, earshot's listening and building tools, the procedural bank and the event-driven mixer, and how to be creative with it.

## 1. What exists

| Layer | What | Where |
|---|---|---|
| **Library** | 1,098 clips: 436 Kenney CC0 recordings (impacts in metal, glass, wood, plates and soft surfaces; footsteps; cards, chips and dice; foley; UI clicks), 572 earshot renders (397 real-recording designs × up to 3 takes, 110 tuned notes on 11 instruments in C pentatonic, 65 takes of 8 materials **built from real recordings**, with darker `_soft` versions for soft materials: wet clay squish, clay lift, silicone pop, magnet clack, sand slice, dough slap, honey drip, thread spin) and 90 procedural clips the listening model recognised | blenderlab `sounds/` (catalogue `sounds/library.jsonl`, credits `sounds/CREDITS.md`); skill copy of the catalogue: `references/sound-library.jsonl`, recipes: `references/sound-recipes.json` |
| **Catalogue fields** | id (= path without .wav), source, licence, author, description, material, action, roles (hook/beat/payoff/reset/texture/sequence), character (soft/bright/heavy/tonal/noisy/ringing/dry/wet), duration, peak/RMS, attack, decay, centroid, HF ratio, dominant Hz, **harshness 0-10**, `soft_material_ok`, and from the listening pass: `heard` (what earshot's ears hear), `fit_z` (match to the description), `p_real` (real recording vs code-synthesised), `recommended` | `library.jsonl` |
| **sound_lab.py** | `search "soft wet clay press" --soft`, `recipe clay`, `recipes`, `notes kalimba`, `stats`, `fetch <recipe or globs>` (downloads clips from the public blenderlab repo for other projects) | `scripts/sound_lab.py` (blenderlab `tools/`) |
| **Mixer** | `make_audio.py` + `audio_kit.py`: library takes by path/glob, layers per event, ordered sequences (tuned notes), semitone steps, loop-wrapped tails, loop-aware room reverb, BS.1770 loudness to -16 LUFS with a 3 ms look-ahead limiter (max 6 dB, ceiling -2 dBFS) | `factory/tools/` |
| **earshot** | MIT tool by Leon Lin (github.com/Leonxlnx/earshot): 922 designs rendered from code (309 learned from public-domain recordings), `build` (new sounds from recorded parts, tuned by its ears), and listening: `match`, `describe`, `realness`, `timeline`, `find`, `rank`, `ab`. Renders are free for any use without credit | cloud design sessions: `pip install torch --index-url https://download.pytorch.org/whl/cpu` then `pip install "earshot[listen,measure] @ git+https://github.com/Leonxlnx/earshot"`; `earshot doctor --fetch` (≈1.1 GB models) |
| **Procedural bank** | `sfx_synth.py`: 41 families / 356 clips of physically-informed synthesis. Only the families the listening model recognised are in the library; the rest are kept as code for future work | `scripts/sfx_synth.py` |

**The agent cannot hear.** Never describe a sound as pleasant, satisfying or realistic from its name. Use earshot's ears (`match`, `timeline`, `realness`) and the catalogue's `heard` / `fit_z` / `p_real`, report the numbers, and ask the user to listen once.

## 2. The method (every job)

1. **List the events** the animation produces (events.json): each contact, press, seat, pop, lift, slide, payoff and reset, with intensity and pan (x position → pan).
2. **Start from a recipe** (`sound_lab.py recipe <scene>`: clay, silicone, precision_metal, marbles_pins, stacking, wood_blocks, glass_ceramic, liquid, sand, paper_cards, sweeteners), then search for anything specific (`search "brass latch" --max-harsh 5`).
3. **One sound identity per phase** (beat rule 3): the main action, the payoff and the reset each get their own material or timbre, so a stranger hears the structure with eyes closed.
4. **Match the material on screen.** On soft materials (clay, silicone, sand, dough, foam) use only `soft_material_ok` clips (harshness ≤ 3, centroid ≤ 2.4 kHz). Bright clicks on clay were the user's 2/10 sound ("too harsh, doesn't sound like clay"). Metal and glass may ring, but keep them short and under the action.
5. **Layer for realism** (layers): a body (the real recording) plus a texture or tail 10-20 dB under it (e.g. clay squish + soft impact; latch + a quiet glockenspiel note). Never more than three layers per event.
6. **Make repeats musical, not mechanical:** at least 3 takes per event type (the mixer rotates them without repeating), pitch_var 0.04-0.08, and for sequences of the same action, **climb a scale**: `"sequence": true` over a tuned note set (`sound_lab.py notes kalimba`) or `"semitones": [0, 2, 4, 7, 9, 12]` on a pop. Rising pitch on each seated part is one of the most satisfying devices there is.
7. **Payoff sweetener:** at the payoff, one tuned chime or the `payoff_bloom` 18-24 dB under the action, held under the 1-2 s visual hold. It should feel like completion, not music.
8. **The reset is a beat with its own sound** (whoosh, breath, magnet clack, dough slap), and the soundtrack loops: tails wrap across the loop point (`"loop": true`, default) and the reverb is loop-aware.
9. **Density:** thin rains (max_per_100ms 2-4) so pins and marbles never machine-gun; leave 0.3-0.8 s of near-silence before the payoff so it lands.
10. **Mix:** `_mix` room 0.06-0.12 (small wooden room), loudness -16 LUFS (default). Sparse click tracks can't reach it within 6 dB of limiting: add a quiet continuous texture (thread whir, marble roll, sand pour) under the beats instead of pushing the limiter.
11. **Verify with ears** before committing: `earshot timeline audio.wav` (events where the animation has them, no dead gaps except the pre-payoff breath, loudness), `earshot match` on the payoff moment, and check the AUDIO_OK line (loudness, limiter). Put the numbers in the report.

## 3. Creative moves (use one or two per video, not all)

- **Rising scale:** each seat, stack or pop one pentatonic step higher; the last one resolves to the root an octave up at the payoff.
- **Call and answer:** the press is low and wet, the release is a higher suction pop; the ear learns the pair and anticipates it.
- **Material reveal:** the payoff swaps material (metal clicks give way to a glass chime as the gold layer appears).
- **Rhythmic lock:** time beats to a steady 0.5 s or 0.67 s grid (90 or 120 BPM) so the loop feels musical; the visual beat map already sits on it.
- **Stereo travel:** pan follows the object (roller left to right, nut 1 to nut 5).
- **Silence as a beat:** a 0.3-0.5 s hush right before the payoff.
- **Build from parts** when nothing fits: `earshot build "WORDS" --part "..." --part "..."`, accept only fit z ≥ 1.5 and `p_real` ≥ 0.8, render 4 seeded takes (`--recipe X.recipe.json --rounds 0 --seed N`), add them under `sounds/earshot/built/<name>/` with a `.json` sidecar, and rebuild the catalogue (`python tools/build_sound_library.py --listen listen.jsonl`).

## 4. Licences and honesty

All library clips are free for commercial use with no attribution (Kenney CC0; earshot renders belong to the renderer and come from CC0/public-domain recordings; procedural clips are original, CC0). Never add music, a voice, a brand jingle or any clip from a source without a CC0/public-domain/explicit free-use licence. Synthetic placeholders and procedural clips the ears don't recognise (`recommended: false`) are for timing only. Report the listening numbers honestly; the user's ears decide.
