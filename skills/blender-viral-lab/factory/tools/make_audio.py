"""Job soundtrack: <job>/events.json + <job>/sounds.json -> <job>/audio.wav (stdlib only; runs with Blender's Python).

    python make_audio.py <job_dir>

sounds.json maps each event type to a cue. Three forms (mix them freely):

  legacy synth:   "press_start": ["press", -9]                      kinds: press pop click glide slice thud wire_pluck wire_slice
                  (optional 3rd value: max cues per 100 ms)
  library takes:  "nut_seat": ["lib:earshot/lock__latch/*", -10]    any path under sounds/ without .wav, globs allowed
  full cue:       "nut_seat": {
                     "takes": ["lib:kenney/impact-sounds/impactMetal_light_*", "lib:earshot/lock__latch/*"],
                     "gain_db": -10, "pitch_var": 0.04, "jitter_ms": 6, "max_per_100ms": 2, "offset_ms": 0,
                     "sequence": false,            # true: takes play in order, one per event (tuned notes up a scale)
                     "semitones": [0, 2, 4, 7, 9], # optional transposition cycled per event
                     "layers": [ {"takes": "lib:proc/felt_thock/*", "gain_db": -18} ]   # extra sounds on the same event
                  }
  "_mix": {"room": 0.10, "room_size": 1.0, "lufs": -16, "peak_db": -2.0, "max_limit_db": 6, "loop": true}   # optional global settings

Every factory job loops, so tails wrap across the loop point by default ("loop": true) and the room reverb is
loop-aware: frame 300 flows into frame 1 with no click or gap. Library: sounds/library.jsonl (search it with
python tools/sound_lab.py search "soft wet clay press").
"""
import json, random, pathlib, sys, glob
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import audio_kit as ak

SOUNDS = pathlib.Path(__file__).resolve().parents[1] / 'sounds'


def resolve(spec):
    """'lib:path/with/*glob' (or a list of them) -> list of wav paths; legacy synth kinds are left to the caller."""
    specs = spec if isinstance(spec, list) else [spec]
    out = []
    for s in specs:
        if isinstance(s, str) and s.startswith('lib:'):
            pat = str(SOUNDS / (s[4:] + ('' if s.endswith('.wav') else '.wav')))
            hits = sorted(glob.glob(pat))
            if not hits:
                raise ValueError(f'no library sound matches {s} (looked for {pat})')
            out += hits
        else:
            out.append(s)
    return out


def build_cues(kinds, rng):
    cues, layer_map = {}, {}
    for t, spec in kinds.items():
        if t.startswith('_'):
            continue
        if isinstance(spec, list) and spec and isinstance(spec[0], str) and not spec[0].startswith('lib:'):
            k, g = spec[0], spec[1]
            mx = spec[2] if len(spec) > 2 else 2
            cues[t] = {'takes': [ak.synth(k, rng) for _ in range(6)], 'gain_db': g, 'pitch_var': 0.08, 'jitter_ms': 9, 'max_per_100ms': mx}
            continue
        if isinstance(spec, list):                      # ["lib:...", gain(, max)]
            spec = {'takes': spec[0], 'gain_db': spec[1], 'max_per_100ms': spec[2] if len(spec) > 2 else 2}
        cue = {k: v for k, v in spec.items() if k not in ('takes', 'layers')}
        cue.setdefault('pitch_var', 0.05); cue.setdefault('jitter_ms', 6); cue.setdefault('max_per_100ms', 2)
        cue['takes'] = resolve(spec['takes'])
        cues[t] = cue
        for i, lay in enumerate(spec.get('layers', [])):
            lt = f'{t}#layer{i}'
            lc = {k: v for k, v in lay.items() if k != 'takes'}
            lc.setdefault('pitch_var', cue['pitch_var']); lc.setdefault('jitter_ms', 3)
            lc.setdefault('max_per_100ms', cue['max_per_100ms'])
            lc['takes'] = resolve(lay['takes'])
            cues[lt] = lc; layer_map.setdefault(t, []).append(lt)
    return cues, layer_map


def gated_loudness(L, R, sr=ak.SR):
    """Integrated loudness per ITU-R BS.1770 (K-weighting at 48 kHz, 400 ms blocks at 75 % overlap, channel mean
    squares summed, absolute gate -70 LUFS, relative gate -10 LU). Within ~0.5 LU of ffmpeg's ebur128 on test mixes."""
    import math
    def kw(x):
        out = []
        for b0, b1, b2, a1, a2 in ((1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585),
                                   (1.0, -2.0, 1.0, -1.99004745483398, 0.99007225036621)):
            out = []; x1 = x2 = y1 = y2 = 0.0
            for v in x:
                y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
                x2, x1, y2, y1 = x1, v, y1, y; out.append(y)
            x = out
        return out
    def csum(x):
        c = [0.0]; acc = 0.0
        for v in x: acc += v * v; c.append(acc)
        return c
    cl, cr = csum(kw(L)), csum(kw(R))
    blk = int(0.4 * sr); hop = blk // 4; ms = []
    for i in range(0, max(1, len(L) - blk), hop):
        m = (cl[i + blk] - cl[i]) / blk + (cr[i + blk] - cr[i]) / blk
        if m > 0: ms.append(m)
    ms = [m for m in ms if -0.691 + 10 * math.log10(m) > -70]
    if not ms: return -99.0
    rel = -0.691 + 10 * math.log10(sum(ms) / len(ms)) - 10
    ms = [m for m in ms if -0.691 + 10 * math.log10(m) > rel]
    return -0.691 + 10 * math.log10(sum(ms) / len(ms)) if ms else -99.0


def lookahead_limit(L, R, peak_db=-1.5, look_ms=3.0, release_ms=80.0, sr=ak.SR):
    """Transparent peak limiter: 3 ms look-ahead (gain is down before the transient arrives), instant attack,
    exponential release, stereo-linked, plus a final safety clip at the ceiling. Only peaks are touched."""
    import math
    thr = 10 ** (peak_db / 20); n = len(L); la = max(1, int(look_ms * sr / 1000))
    rel = math.exp(-1.0 / (release_ms * sr / 1000))
    need = [min(1.0, thr / max(abs(a), abs(b), 1e-12)) for a, b in zip(L, R)]
    # forward min over the look-ahead window (block-wise, cheap)
    from collections import deque
    dq = deque(); out = [1.0] * n
    for i in range(n + la):
        if i < n:
            while dq and need[dq[-1]] >= need[i]: dq.pop()
            dq.append(i)
        k = i - la
        if k >= 0:
            while dq and dq[0] < k: dq.popleft()
            out[k] = need[dq[0]] if dq else 1.0
    g = 1.0; maxred = 1.0
    for i in range(n):
        t = out[i]
        g = t if t < g else t + (g - t) * rel
        L[i] = max(-thr, min(thr, L[i] * g)); R[i] = max(-thr, min(thr, R[i] * g)); maxred = min(maxred, g)
    return L, R, {'max_gain_reduction_db': round(20 * math.log10(maxred), 2)}


def loudness(L, R, target_lufs=-16.0, peak_db=-1.5, max_limit_db=6.0):
    """Gain to the target loudness, but never more than max_limit_db of peak limiting (keeps clicks crisp),
    then a soft-knee limiter at peak_db. Social platforms turn loud audio down but quiet audio stays quiet."""
    import math
    lu = gated_loudness(L, R)
    pk = max([abs(x) for x in L] + [abs(x) for x in R] + [1e-9])
    g_lu = 10 ** ((target_lufs - lu) / 20) if lu > -98 else 1.0
    g_pk = 10 ** ((peak_db + max_limit_db) / 20) / pk
    g = min(g_lu, g_pk)
    L = [x * g for x in L]; R = [x * g for x in R]
    L, R, lim = lookahead_limit(L, R, peak_db)
    lim.update(loudness_in=round(lu, 1), loudness_out_approx=round(gated_loudness(L, R), 1), target_lufs=target_lufs,
               limited_by=('loudness target' if g_lu <= g_pk else f'{max_limit_db} dB limiter cap'))
    return L, R, lim


def main(job_dir):
    job = pathlib.Path(job_dir).resolve()
    d = json.loads((job / 'events.json').read_text())
    ev = ak.load_events(job / 'events.json')
    kinds = json.loads((job / 'sounds.json').read_text())
    mixcfg = kinds.get('_mix', {})
    rng = random.Random(11)
    cues, layer_map = build_cues(kinds, rng)
    ev2 = list(ev)
    for e in ev:
        for lt in layer_map.get(e['type'], []):
            ev2.append({**e, 'type': lt})
    ev2.sort(key=lambda e: e['frame'])
    fps = d.get('fps', 30); dur = d.get('frames', 300) / fps
    loop = mixcfg.get('loop', True)
    L, R, rep = ak.mix(ev2, cues, fps, dur, seed=11, loop=loop)
    L, R = ak.room(L, R, mixcfg.get('room', 0.0), mixcfg.get('room_size', 1.0), loop=loop)
    L, R, lim = loudness(L, R, mixcfg.get('lufs', -16.0), mixcfg.get('peak_db', -2.0), mixcfg.get('max_limit_db', 6.0))
    ak.write_wav(job / 'audio.wav', L, R)
    miss = sorted({r['type'] for r in rep if 'skipped' in r and '#layer' not in r['type']})
    st = ak.stats(L, R); st['loudness_approx_lufs'] = lim['loudness_out_approx']; st['limited_by'] = lim['limited_by']
    print('AUDIO_OK', job / 'audio.wav', json.dumps(st), ('missing sounds for: ' + ', '.join(miss)) if miss else '')


if __name__ == '__main__':
    main(sys.argv[1])
