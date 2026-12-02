#!/usr/bin/env python3
"""Event-driven Foley mixer: places licensed/recorded sound takes exactly on animation events. Stdlib only.

  python audio_kit.py mix --events events.json --cues cues.json --fps 30 --duration 10 --out audio.wav
  python audio_kit.py placeholder --events events.json --fps 30 --duration 10 --out audio_placeholder.wav
  python audio_kit.py loudness --wav audio.wav

events.json: [{"frame": 14, "type": "row_release", "intensity": 0.7, "pan": -0.2}, ...]
             (or {"events": [...]}); frame may be fractional; intensity 0..1 (default 0.7); pan -1..1.
cues.json:   {"row_release": {"takes": ["sfx/pop1.wav","sfx/pop2.wav"], "gain_db": -6, "pitch_var": 0.06,
              "jitter_ms": 12, "offset_ms": 0, "max_per_100ms": 2}, ...}
Each event picks a different take (no machine-gun repeats), random +/- pitch and timing jitter (seeded),
gain scaled by intensity, short fades, equal-power pan; dense same-type events are thinned to max_per_100ms.
The mix is peak-limited to --peak-db (default -8 dBFS sample peak) with a soft knee. Output 48 kHz stereo 16-bit.
'placeholder' synthesises soft rounded pops/clicks/glides ONLY for timing previews; label them placeholders,
never final sound, never "recorded Foley". Pleasantness still needs a human listen.
"""
import argparse, array, json, math, pathlib, random, sys, wave

SR = 48000


def read_wav(path):
    with wave.open(str(path), 'rb') as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        data = array.array('h'); data.frombytes(raw); scale = 32768.0
        vals = [x / scale for x in data]
    elif sw == 3:
        vals = []
        for i in range(0, len(raw), 3):
            v = int.from_bytes(raw[i:i + 3], 'little', signed=True); vals.append(v / 8388608.0)
    elif sw == 1:
        vals = [(b - 128) / 128.0 for b in raw]
    else:
        raise ValueError(f'{path}: unsupported sample width {sw}')
    left = vals[0::ch]; right = vals[1::ch] if ch > 1 else left
    if sr != SR:
        left, right = resample(left, sr / SR), resample(right, sr / SR)
    return left, right


def resample(x, ratio):
    """ratio = source step per output sample (>1 = higher pitch / shorter)."""
    if not x:
        return []
    n = int(len(x) / ratio)
    out = [0.0] * n
    for i in range(n):
        p = i * ratio; j = int(p); f = p - j
        a = x[j]; b = x[j + 1] if j + 1 < len(x) else a
        out[i] = a + (b - a) * f
    return out


def fade(x, ms_in=2.0, ms_out=8.0):
    ni, no = max(1, int(SR * ms_in / 1000)), max(1, int(SR * ms_out / 1000))
    n = len(x)
    for i in range(min(ni, n)):
        x[i] *= i / ni
    for i in range(min(no, n)):
        x[n - 1 - i] *= i / no
    return x


def load_events(path):
    d = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    ev = d['events'] if isinstance(d, dict) else d
    for e in ev:
        if 'frame' not in e or 'type' not in e:
            raise ValueError('each event needs frame and type')
    return sorted(ev, key=lambda e: e['frame'])


def thin(events, cues, fps):
    last = {}
    out = []
    for e in events:
        lim = (cues.get(e['type']) or {}).get('max_per_100ms')
        t = e['frame'] / fps
        if lim:
            recent = [x for x in last.get(e['type'], []) if t - x < 0.1]
            if len(recent) >= lim:
                continue
            last[e['type']] = recent + [t]
        out.append(e)
    return out


def mix(events, cues, fps, duration, seed=7, takes_cache=None, loop=False):
    """loop=True: a tail that runs past the end wraps to the start (seamless looping soundtrack).
    cue 'sequence': true plays the takes in order, one per event (tuned notes climbing a scale);
    event 'pitch' (ratio) and cue 'semitones' (list cycled per event) transpose the take."""
    rng = random.Random(seed)
    n = int(round(duration * SR))
    L = [0.0] * n; R = [0.0] * n
    takes_cache = takes_cache if takes_cache is not None else {}
    rot = {}
    report = []
    for e in thin(events, cues, fps):
        cue = cues.get(e['type'])
        if not cue:
            report.append({'frame': e['frame'], 'type': e['type'], 'skipped': 'no cue defined'}); continue
        takes = cue['takes']
        if cue.get('sequence'):
            occ = rot.get(('seq', e['type']), 0); rot[('seq', e['type'])] = occ + 1; i = occ % len(takes)
        else:
            i = rot.get(e['type'], rng.randrange(len(takes)))
            rot[e['type']] = (i + 1 + rng.randrange(max(1, len(takes) - 1))) % len(takes) if len(takes) > 1 else 0
        path = takes[i]
        if isinstance(path, str):
            if path not in takes_cache:
                takes_cache[path] = read_wav(path)
            l, r = takes_cache[path]
        else:
            l, r = path
        pv = cue.get('pitch_var', 0.04)
        ratio = (1.0 + rng.uniform(-pv, pv)) * float(e.get('pitch', 1.0))
        if cue.get('semitones'):
            occ = rot.get(('st', e['type']), 0); rot[('st', e['type'])] = occ + 1
            ratio *= 2 ** (cue['semitones'][occ % len(cue['semitones'])] / 12.0)
        l2, r2 = fade(resample(l, ratio)), fade(resample(r, ratio))
        inten = max(0.0, min(1.0, e.get('intensity', 0.7)))
        g = 10 ** (cue.get('gain_db', -6) / 20) * (0.35 + 0.65 * inten)
        pan = max(-1.0, min(1.0, e.get('pan', cue.get('pan', 0.0)) + rng.uniform(-0.08, 0.08)))
        gl, gr = math.cos((pan + 1) * math.pi / 4) * g * math.sqrt(2), math.sin((pan + 1) * math.pi / 4) * g * math.sqrt(2)
        t = e['frame'] / fps + (cue.get('offset_ms', 0) + rng.uniform(-1, 1) * cue.get('jitter_ms', 8)) / 1000
        start = max(0, int(t * SR))
        if loop:
            for k in range(len(l2)):
                j = (start + k) % n
                L[j] += l2[k] * gl; R[j] += r2[k] * gr
        else:
            for k in range(min(len(l2), n - start)):
                L[start + k] += l2[k] * gl; R[start + k] += r2[k] * gr
        report.append({'frame': e['frame'], 'type': e['type'], 'take': path if isinstance(path, str) else 'synthetic',
                       'time_s': round(t, 4), 'pitch_ratio': round(ratio, 4), 'gain': round(g, 4)})
    return L, R, report


def room(L, R, amount=0.12, size=1.0, loop=True):
    """Small-room reverb (Schroeder: 4 combs + 2 allpasses per channel, decorrelated L/R). With loop=True the
    signal is run twice and the second pass kept, so the tail at the end flows into frame 1 (seamless loop)."""
    if amount <= 0:
        return L, R
    def rev(x, combs, aps):
        n = len(x); src = x + x if loop else x
        out = [0.0] * len(src)
        for d, g in combs:
            d = max(1, int(d * size)); buf = [0.0] * d; i = 0; lp = 0.0
            for t, v in enumerate(src):
                y = buf[i]; lp = y * 0.7 + lp * 0.3
                buf[i] = v + lp * g; i = (i + 1) % d; out[t] += y * 0.25
        for d, g in aps:
            d = max(1, int(d * size)); buf = [0.0] * d; i = 0
            for t in range(len(out)):
                b = buf[i]; v = out[t]; y = -g * v + b; buf[i] = v + g * y; out[t] = y; i = (i + 1) % d
        return out[n:] if loop else out
    wl = rev(L, ((1557, 0.80), (1617, 0.79), (1491, 0.78), (1422, 0.77)), ((225, 0.5), (556, 0.5)))
    wr = rev(R, ((1580, 0.80), (1640, 0.79), (1514, 0.78), (1445, 0.77)), ((248, 0.5), (579, 0.5)))
    return [a + amount * b for a, b in zip(L, wl)], [a + amount * b for a, b in zip(R, wr)]


def limit(L, R, peak_db=-8.0):
    target = 10 ** (peak_db / 20)
    peak = max([abs(x) for x in L] + [abs(x) for x in R] + [1e-9])
    gain = min(1.0, target / peak) if peak > target else 1.0
    # gentle soft-knee for residual spikes
    def sk(x):
        x *= gain
        a = abs(x); k = target * 0.9
        if a <= k:
            return x
        return math.copysign(k + (target - k) * math.tanh((a - k) / (target - k)), x)
    return [sk(x) for x in L], [sk(x) for x in R], {'input_peak_dbfs': round(20 * math.log10(peak), 2), 'gain_db': round(20 * math.log10(gain), 2)}


def write_wav(path, L, R):
    data = array.array('h')
    for a, b in zip(L, R):
        data.append(int(max(-1, min(1, a)) * 32767)); data.append(int(max(-1, min(1, b)) * 32767))
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())


def stats(L, R):
    peak = max([abs(x) for x in L] + [abs(x) for x in R] + [1e-12])
    rms = math.sqrt(sum(x * x for x in L + R) / max(1, len(L) * 2))
    return {'peak_dbfs': round(20 * math.log10(peak), 2), 'rms_dbfs': round(20 * math.log10(max(rms, 1e-12)), 2),
            'seconds': round(len(L) / SR, 3), 'note': 'Sample peak/RMS only; not true-peak LUFS and not a pleasantness test.'}


# --- placeholder synth: soft, rounded, low-harshness timing sounds ---
def wire_pluck(rng):
    """Soft Karplus-Strong pluck of a taut steel wire: a gentle 'ting', clearly tonal (unlike clay sounds)."""
    f0 = rng.uniform(520, 600); n = int(SR * 0.9); period = int(SR / f0)
    buf = [rng.uniform(-1, 1) for _ in range(period)]
    lp = 0.0
    for i in range(period):                       # soften the excitation (no harsh attack)
        lp += (buf[i] - lp) * 0.35; buf[i] = lp
    out = [0.0] * n
    for i in range(n):
        j = i % period
        nxt = buf[(i + 1) % period]
        buf[j] = 0.4985 * (buf[j] + nxt)          # gentle decay
        out[i] = buf[j] * 0.8
    fade(out, 4, 120)
    return out, list(out)


def wire_slice(rng):
    """Fine 'singing' wire through clay: band-limited hiss through a two-pole resonator (~1.5 kHz) plus a
    faint tonal partial. Brighter and more tonal than the low clay press, but soft (no piercing highs)."""
    n = int(SR * 0.34); fc = rng.uniform(1350, 1650); r = 0.992
    w = 2 * math.pi * fc / SR; a1, a2 = -2 * r * math.cos(w), r * r
    y1 = y2 = 0.0; out = [0.0] * n; ft = rng.uniform(540, 600)
    for i in range(n):
        x = rng.uniform(-1, 1)
        y = x * (1 - r) - a1 * y1 - a2 * y2; y2, y1 = y1, y
        env = math.sin(math.pi * i / n) ** 1.5
        out[i] = (y * 3.2 + 0.12 * math.sin(2 * math.pi * ft * i / SR)) * env
    fade(out, 6, 40)
    return out, list(out)


def synth(kind, rng):
    if kind == 'wire_pluck':
        return wire_pluck(rng)
    if kind == 'wire_slice':
        return wire_slice(rng)
    n = int(SR * {'pop': 0.09, 'click': 0.05, 'glide': 0.35, 'press': 0.25, 'slice': 0.3, 'thud': 0.16}.get(kind, 0.08))
    out = [0.0] * n
    lp = lp2 = lp3 = 0.0
    f0 = {'pop': rng.uniform(330, 420), 'click': rng.uniform(900, 1200), 'thud': rng.uniform(90, 130)}.get(kind, 0)
    for i in range(n):
        t = i / SR
        if kind == 'pop':      # downward-swept damped sine: rounded suction pop
            f = f0 * (1.6 - 0.6 * min(1, t / 0.03)); s = math.sin(2 * math.pi * f * t) * math.exp(-t * 55)
        elif kind == 'click':  # short damped partials, softened
            s = (math.sin(2 * math.pi * f0 * t) + 0.4 * math.sin(2 * math.pi * f0 * 2.7 * t)) * math.exp(-t * 140) * 0.6
        elif kind == 'thud':
            s = math.sin(2 * math.pi * f0 * t) * math.exp(-t * 30)
        else:                  # filtered noise textures: glide/press/slice
            c = {'glide': 0.05, 'press': 0.025, 'slice': 0.12}.get(kind, 0.05)
            lp += (rng.uniform(-1, 1) - lp) * c          # 3-pole cascade: warm, no hiss
            lp2 += (lp - lp2) * c; lp3 += (lp2 - lp3) * c
            env = math.sin(math.pi * i / n) ** 2
            s = lp3 * env * (9.0 if kind == 'press' else 6.0)
        out[i] = s
    fade(out, 3, 20)
    return out, list(out)


PLACEHOLDER_MAP = {'wire_contact': 'wire_pluck', 'wire_slice': 'wire_slice', 'release': 'pop', 'pop': 'pop', 'click': 'click', 'settle': 'click', 'lock': 'click', 'seat': 'click',
                   'contact': 'press', 'press': 'press', 'roll': 'press', 'glide': 'glide', 'slide': 'glide', 'lift': 'glide',
                   'slice': 'slice', 'cut': 'slice', 'impact': 'thud', 'land': 'thud', 'stop': 'thud'}


def placeholder_cues(events, seed=7):
    rng = random.Random(seed)
    cues = {}
    for t in {e['type'] for e in events}:
        kind = next((v for k, v in PLACEHOLDER_MAP.items() if k in t.lower()), 'click')
        cues[t] = {'takes': [synth(kind, rng) for _ in range(4)], 'gain_db': -10, 'pitch_var': 0.06, 'jitter_ms': 10,
                   'max_per_100ms': 2}
    return cues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    for name in ('mix', 'placeholder'):
        q = sp.add_parser(name); q.add_argument('--events', required=True); q.add_argument('--fps', type=float, default=30)
        q.add_argument('--duration', type=float, required=True); q.add_argument('--out', required=True)
        q.add_argument('--peak-db', type=float, default=-8.0); q.add_argument('--seed', type=int, default=7)
        if name == 'mix':
            q.add_argument('--cues', required=True)
    q = sp.add_parser('loudness'); q.add_argument('--wav', required=True)
    a = ap.parse_args()
    try:
        if a.cmd == 'loudness':
            L, R = read_wav(a.wav); print(json.dumps(stats(L, R), indent=1)); return 0
        events = load_events(a.events)
        cues = json.loads(pathlib.Path(a.cues).read_text()) if a.cmd == 'mix' else placeholder_cues(events, a.seed)
        L, R, rep = mix(events, cues, a.fps, a.duration, a.seed)
        L, R, lim = limit(L, R, a.peak_db)
        write_wav(a.out, L, R)
        result = {'out': a.out, 'kind': 'PLACEHOLDER synthetic timing preview' if a.cmd == 'placeholder' else 'mixed from supplied takes',
                  'events_placed': sum(1 for r in rep if 'skipped' not in r), 'skipped': [r for r in rep if 'skipped' in r],
                  'limiter': lim, 'stats': stats(L, R)}
        pathlib.Path(a.out).with_suffix('.cues.json').write_text(json.dumps(rep, indent=1))
        print(json.dumps(result, indent=1)); return 0
    except (OSError, ValueError, KeyError, wave.Error) as e:
        print(str(e), file=sys.stderr); return 2


if __name__ == '__main__':
    sys.exit(main())
