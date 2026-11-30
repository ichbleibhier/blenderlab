"""Build STRATA-01 draft soundtrack from events.json (stdlib only; runs with Blender's bundled Python).

    python make_audio.py            -> audio.wav  (DRAFT: original synthesized Foley, timing-accurate)
To upgrade: put licensed recorded takes in sfx/ and list them in cues.json, then:
    python audio_kit.py mix --events events.json --cues cues.json --fps 30 --duration 10 --out audio.wav
"""
import json, random, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import audio_kit as ak

KIND = {'press_start': ('press', -9), 'press_roll': ('press', -16), 'row_release': ('pop', -9),
        'cartouche_press': ('press', -8), 'settle_click': ('click', -14), 'lift_glide': ('glide', -15),
        'wire_contact': ('wire_pluck', -13), 'wire_slice': ('wire_slice', -14), 'cut_complete': ('thud', -14),
        'slab_slide': ('glide', -11), 'slide_stop': ('thud', -10)}
root = pathlib.Path(__file__).parent
ev = ak.load_events(root / 'events.json')
d = json.loads((root / 'events.json').read_text())
rng = random.Random(11)
cues = {t: {'takes': [ak.synth(k, rng) for _ in range(5)], 'gain_db': g, 'pitch_var': 0.07, 'jitter_ms': 9,
            'max_per_100ms': 2} for t, (k, g) in KIND.items()}
L, R, rep = ak.mix(ev, cues, d.get('fps', 30), d.get('frames', 300) / d.get('fps', 30), seed=11)
L, R, lim = ak.limit(L, R, -8.0)
ak.write_wav(root / 'audio.wav', L, R)
print('AUDIO_OK audio.wav (DRAFT synthesized Foley)', json.dumps(ak.stats(L, R)))
