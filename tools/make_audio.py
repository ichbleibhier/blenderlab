"""Generic job soundtrack: <job>/events.json + <job>/sounds.json -> <job>/audio.wav (stdlib only).
sounds.json maps event type -> [synth_kind, gain_db(, max_per_100ms)]; kinds: press pop click glide slice thud wire_pluck wire_slice.
    python make_audio.py <job_dir>
"""
import json, random, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import audio_kit as ak
job = pathlib.Path(sys.argv[1]).resolve()
d = json.loads((job / 'events.json').read_text())
ev = ak.load_events(job / 'events.json')
kinds = json.loads((job / 'sounds.json').read_text())
rng = random.Random(11)
cues = {}
for t, spec in kinds.items():
    k, g = spec[0], spec[1]
    mx = spec[2] if len(spec) > 2 else 2          # optional 3rd value: max cues per 100 ms (dense rains)
    cues[t] = {'takes': [ak.synth(k, rng) for _ in range(6)], 'gain_db': g, 'pitch_var': 0.08, 'jitter_ms': 9, 'max_per_100ms': mx}
L, R, rep = ak.mix(ev, cues, d.get('fps', 30), d.get('frames', 300) / d.get('fps', 30), seed=11)
L, R, lim = ak.limit(L, R, -8.0)
ak.write_wav(job / 'audio.wav', L, R)
miss = sorted({r['type'] for r in rep if 'skipped' in r})
print('AUDIO_OK', job / 'audio.wav', json.dumps(ak.stats(L, R)), ('missing sounds for: ' + ', '.join(miss)) if miss else '')
