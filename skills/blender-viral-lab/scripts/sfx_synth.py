#!/usr/bin/env python3
"""sfx_synth - the satisfy.exe procedural Foley bank (numpy). Original, generated sounds: CC0 / public domain.

Physically informed synthesis for the materials satisfying videos need and stock packs lack: wet clay, silicone domes,
felt, walnut, brass, glass, ceramic, marbles, sand, honey, water, coins, threads, ratchets, magnets, paper, payoff blooms.
Every generator is deterministic from (family, variant) so the library can be rebuilt bit-for-bit:

    python sfx_synth.py render --out sounds/proc            # writes every family x variant as 48 kHz mono 16-bit WAV
    python sfx_synth.py list                                # families, variant counts, one-line descriptions

Design rules (from the user's reviews): soft materials sound low, wet and rounded (no transients above ~4 kHz:
THROW-01 "too harsh, doesn't sound like clay"); metals and glass may ring but never pierce; every clip has a natural
envelope, no clicks at the ends, and a touch of early reflections so it sits in a room instead of sounding like a beep.
"""
import argparse, math, pathlib, sys, wave
import numpy as np

SR = 48000
NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
PENTA = [0, 2, 4, 7, 9]


def hz(name):
    """'A4' -> 440.0"""
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[n] + 12 * (o + 1) - 69) / 12)


def penta_notes(root='C', octaves=(4, 5), n=10):
    out = []
    for o in octaves:
        for s in PENTA:
            out.append(hz(f'{root}{o}') * 2 ** (s / 12))
    return out[:n]


# ---------------- DSP helpers ----------------
def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def env_ad(n, attack_s, decay_s, curve=1.0):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack_s, 1e-4), 0, 1) ** curve
    d = np.exp(-np.maximum(t - attack_s, 0) / max(decay_s, 1e-4))
    return a * d


def onepole_lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    return y


def lp(x, fc, poles=2):
    """Cheap smooth low-pass (cascaded one-pole) via FFT-free IIR in numpy using lfilter-like loop on blocks."""
    for _ in range(poles):
        x = _iir1(x, fc)
    return x


def _iir1(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    # vectorised recursive filter via scan in chunks (fast enough for short clips)
    y = np.empty_like(x); acc = 0.0; b = 1 - a
    xl = x.tolist(); yl = [0.0] * len(xl)
    for i, v in enumerate(xl):
        acc = b * v + a * acc; yl[i] = acc
    return np.asarray(yl)


def hp(x, fc):
    return x - lp(x, fc, 1)


def bandpass_noise(n, fc, q, rng, tv=None):
    """Two-pole resonator driven by white noise; tv: optional per-sample centre frequency array."""
    x = rng.standard_normal(n)
    y = np.zeros(n); y1 = y2 = 0.0
    fcs = tv if tv is not None else np.full(n, fc)
    xl, fl = x.tolist(), fcs.tolist(); out = [0.0] * n
    for i in range(n):
        w = 2 * math.pi * fl[i] / SR; r = math.exp(-w / (2 * q))
        a1, a2 = -2 * r * math.cos(w), r * r
        v = (1 - r) * xl[i] - a1 * y1 - a2 * y2; y2, y1 = y1, v; out[i] = v
    return np.asarray(out)


def modal(freqs, decays, amps, dur, rng, strike=0.002, detune=0.0):
    """Sum of exponentially decaying partials (modal synthesis) with a short noise strike for the contact."""
    t = t_axis(dur); y = np.zeros_like(t)
    for f, d, a in zip(freqs, decays, amps):
        f = f * (1 + rng.uniform(-detune, detune))
        ph = rng.uniform(0, 2 * math.pi)
        y += a * np.sin(2 * math.pi * f * t + ph) * np.exp(-t / d)
    n = int(strike * SR)
    if n > 4:
        s = rng.standard_normal(n) * np.hanning(2 * n)[n:] * 0.25
        y[:n] += lp(s, 3500, 1)
    return y


def room(y, amount=0.12, size=1.0, rng=None):
    """Early reflections + short diffuse tail (small wooden room). Keeps sounds from feeling like beeps."""
    rng = rng or np.random.default_rng(1)
    out = np.concatenate([y, np.zeros(int(0.25 * SR * size))])
    for ms, g in ((7.1, 0.32), (11.3, 0.25), (17.9, 0.18), (23.7, 0.13), (31.3, 0.09), (43.0, 0.06)):
        d = int(ms * size * SR / 1000); out[d:d + len(y)] += amount * 4 * g * y
    tail = rng.standard_normal(int(0.22 * SR * size)) * np.exp(-np.arange(int(0.22 * SR * size)) / (0.05 * SR * size))
    tail = lp(tail, 3000, 1) * amount * 0.02
    conv = np.convolve(y, tail)[:len(out)]
    out[:len(conv)] += conv
    return out


def finish(y, peak_db=-3.0, fade_in_ms=1.0, fade_out_ms=25.0, trim_db=-60):
    y = np.asarray(y, dtype=float)
    y = y - np.mean(y)
    a = np.abs(y); thr = a.max() * 10 ** (trim_db / 20) if a.max() > 0 else 0
    nz = np.nonzero(a > thr)[0]
    if len(nz):
        y = y[max(0, nz[0] - int(0.002 * SR)): nz[-1] + int(0.01 * SR)]
    ni, no = max(1, int(fade_in_ms * SR / 1000)), max(1, int(fade_out_ms * SR / 1000))
    y[:ni] *= np.linspace(0, 1, ni); y[-no:] *= np.linspace(1, 0, no) ** 2
    pk = np.abs(y).max()
    if pk > 0:
        y = y / pk * 10 ** (peak_db / 20)
    return y


# ---------------- generators: each returns a mono float array ----------------
def clay_press_wet(v, rng):
    """Wet clay squelch: slow-attack low noise through a falling 'mouth' formant + sparse sticky crackle."""
    dur = 0.28 + 0.05 * (v % 4); n = int(dur * SR)
    f0 = 520 - 40 * (v % 5)
    sweep = f0 * np.exp(-np.linspace(0, 1.4, n)) + 140
    body = bandpass_noise(n, 0, 3.0, rng, tv=sweep) * 6
    body *= env_ad(n, 0.04 + 0.01 * (v % 3), dur * 0.35, 1.4)
    crack = np.zeros(n)
    for _ in range(18 + 4 * (v % 3)):
        i = rng.integers(int(0.03 * SR), n - 200)
        crack[i:i + 120] += rng.standard_normal(120) * np.hanning(120) * rng.uniform(0.05, 0.18)
    crack = lp(crack, 1800, 2)
    thump = np.sin(2 * math.pi * (75 + 6 * (v % 4)) * t_axis(dur)) * env_ad(n, 0.02, 0.07)
    return room(lp(body + crack + 0.5 * thump, 2600, 2), 0.06)


def clay_release_suction(v, rng):
    """Stamp lifting off clay: stretched suction then a rounded, downward-swept pop."""
    dur = 0.32; n = int(dur * SR); t = t_axis(dur)
    stretch = bandpass_noise(n, 0, 4, rng, tv=np.linspace(300, 700, n)) * env_ad(n, 0.12, 0.05, 2.0) * 2.5
    i0 = int((0.13 + 0.01 * (v % 3)) * SR)
    f = (380 + 25 * (v % 5)) * (1.7 - 0.7 * np.clip((t - t[i0]) / 0.03, 0, 1))
    pop = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-np.maximum(t - t[i0], 0) * 45) * (t >= t[i0])
    return room(lp(stretch + pop, 3200, 2), 0.06)


def silicone_dome_pop(v, rng):
    """Silicone dome snapping through: soft low thump + short rounded snap + tiny air puff."""
    dur = 0.22; n = int(dur * SR); t = t_axis(dur)
    thump = np.sin(2 * math.pi * (125 + 9 * (v % 6)) * t) * np.exp(-t * 32)
    fs = (720 + 40 * (v % 4)) * (1.25 - 0.25 * np.clip(t / 0.012, 0, 1))
    snap = np.sin(2 * math.pi * np.cumsum(fs) / SR) * np.exp(-t * 120) * 0.6
    air = lp(rng.standard_normal(n), 1400, 2) * env_ad(n, 0.004, 0.03) * 0.35
    return room(lp(thump + snap + air, 3800, 1), 0.07)


def silicone_dome_return(v, rng):
    """Dome springing back up: softer, higher, quicker than the press."""
    y = silicone_dome_pop(v + 3, rng)
    return lp(y[: int(0.16 * SR)] * np.linspace(1, 0.6, int(0.16 * SR)), 3000, 1)


def felt_thock(v, rng):
    dur = 0.2; n = int(dur * SR); t = t_axis(dur)
    y = np.sin(2 * math.pi * (88 + 7 * (v % 5)) * t) * np.exp(-t * 26)
    y += lp(rng.standard_normal(n), 900, 2) * env_ad(n, 0.002, 0.018) * 0.8
    return room(y, 0.08)


def wood_knock(v, rng, light=False):
    base = (420 if light else 230) * (1 + 0.06 * (v % 5))
    ratios = [1.0, 2.57, 4.13, 6.3]; dec = [0.06, 0.03, 0.018, 0.01]
    y = modal([base * r for r in ratios], [d * (0.8 if light else 1.2) for d in dec], [1, 0.45, 0.25, 0.1], 0.3, rng, 0.0015, 0.01)
    return room(lp(y, 5200, 1), 0.1)


def walnut_tap(v, rng):
    return wood_knock(v, rng, light=True)


def brass_tick(v, rng):
    f = 2100 * (1 + 0.05 * (v % 6))
    y = modal([f, f * 2.76, f * 5.4], [0.035, 0.018, 0.008], [1, 0.4, 0.15], 0.18, rng, 0.0008, 0.005)
    return room(lp(y, 7000, 1) * 0.8, 0.08)


def steel_clink(v, rng):
    f = 1250 * (1 + 0.07 * (v % 6))
    y = modal([f, f * 2.32, f * 3.86, f * 5.6], [0.35, 0.22, 0.12, 0.06], [1, 0.5, 0.3, 0.12], 0.9, rng, 0.0012, 0.004)
    return room(lp(y, 6500, 1), 0.1)


def _bell(f0, dur, rng, bright=1.0, decay=1.6):
    ratios = [0.5, 1.0, 1.183, 1.506, 2.0, 2.514, 2.662, 3.011]
    amps = [0.35, 1.0, 0.55, 0.4, 0.45 * bright, 0.25 * bright, 0.18 * bright, 0.12 * bright]
    decs = [decay * 1.4, decay, decay * 0.7, decay * 0.6, decay * 0.45, decay * 0.35, decay * 0.3, decay * 0.25]
    return modal([f0 * r for r in ratios], decs, amps, dur, rng, 0.001, 0.001)


def brass_bell_note(v, rng):
    """Tuned small brass bell: C pentatonic C5..A6 (10 notes). Use for ascending sequences (each seat = next note)."""
    f = penta_notes('C', (5, 6), 10)[v % 10]
    return room(lp(_bell(f, 2.2, rng, 0.8, 1.1), 7500, 1), 0.12)


def glass_chime_note(v, rng):
    """Tuned glass/crystal chime, C pentatonic C6..A7: bright, pure, long."""
    f = penta_notes('C', (6, 7), 10)[v % 10]
    y = modal([f, f * 2.71, f * 5.15], [1.6, 0.6, 0.25], [1, 0.25, 0.08], 2.4, rng, 0.0006, 0.0)
    return room(lp(y, 9000, 1), 0.14)


def ceramic_tink(v, rng):
    f = 1800 * (1 + 0.08 * (v % 6))
    y = modal([f, f * 2.21, f * 3.9], [0.12, 0.05, 0.02], [1, 0.4, 0.15], 0.35, rng, 0.0008, 0.01)
    return room(lp(y, 6500, 1), 0.08)


def glass_tink(v, rng):
    f = 3000 * (1 + 0.07 * (v % 6))
    y = modal([f, f * 2.6, f * 4.9], [0.25, 0.09, 0.03], [1, 0.3, 0.1], 0.5, rng, 0.0005, 0.005)
    return room(lp(y, 9000, 1) * 0.7, 0.1)


def magnet_clack(v, rng):
    """Magnet snapping onto steel: firm dull clack with a low ring, no sizzle."""
    dur = 0.25; n = int(dur * SR); t = t_axis(dur)
    y = modal([620 * (1 + 0.05 * (v % 5)), 1580, 2900], [0.05, 0.02, 0.008], [1, 0.4, 0.15], dur, rng, 0.0015, 0.02)
    y += np.sin(2 * math.pi * 140 * t) * np.exp(-t * 35) * 0.6
    return room(lp(y, 4800, 1), 0.07)


def latch_click(v, rng):
    """Two-part precision latch: click ... clack (12-25 ms apart)."""
    a = brass_tick(v, rng); b = magnet_clack(v, rng) * 0.6
    gap = int((0.012 + 0.003 * (v % 5)) * SR); y = np.zeros(max(len(a), gap + len(b)))
    y[:len(a)] += a; y[gap:gap + len(b)] += b
    return y


def ratchet_run(v, rng):
    """Clockwork ratchet: N ticks with slight acceleration (winding)."""
    ticks = 6 + 2 * (v % 5); gap0 = 0.07 - 0.006 * (v % 4)
    seg = [brass_tick(v + k, rng) * (0.6 + 0.4 * rng.random()) for k in range(ticks)]
    total = int((gap0 * ticks + 0.3) * SR); y = np.zeros(total); p = 0.0
    for k, s in enumerate(seg):
        i = int(p * SR); y[i:i + len(s)] += s[:max(0, total - i)]; p += gap0 * (1 - 0.03 * k)
    return y


def thread_spin(v, rng):
    """Nut spinning down a coarse thread: soft whir with a periodic rotation tick (rate rises then settles)."""
    dur = 0.8 + 0.2 * (v % 4); n = int(dur * SR); t = t_axis(dur)
    rate = 9 + 2 * (v % 5)
    whir = bandpass_noise(n, 900 + 120 * (v % 3), 6, rng) * 2.5 * (0.6 + 0.4 * np.sin(2 * math.pi * rate * t) ** 2)
    ticks = np.zeros(n)
    for k in range(int(dur * rate)):
        i = int(k / rate * SR); ticks[i:i + 300] += np.hanning(300) * rng.standard_normal(300) * 0.3
    y = lp(whir + lp(ticks, 2500, 1), 3500, 1) * env_ad(n, 0.05, dur * 0.8)
    return room(y, 0.06)


def marble_roll(v, rng):
    """Marble rolling on a hard track: low rumble with rotation flutter (0.6-2.0 s). Material by variant: wood/stone/steel."""
    dur = 0.6 + 0.35 * (v % 5); n = int(dur * SR); t = t_axis(dur)
    mat = v % 3; fc = (320, 520, 900)[mat]
    rum = bandpass_noise(n, fc, 2.2, rng) * 3
    flutter = 1 + 0.35 * np.sin(2 * math.pi * (14 + 3 * (v % 4)) * t)
    y = lp(rum * flutter, (1600, 2400, 3600)[mat], 2) * env_ad(n, 0.05, dur * 0.9)
    return room(y, 0.08)


def marble_drop_bounce(v, rng):
    """Steel or glass ball dropped on stone: bounces with shrinking gaps (restitution 0.6-0.75)."""
    e = 0.6 + 0.03 * (v % 6); gap = 0.18 + 0.02 * (v % 3); y = np.zeros(int(1.4 * SR)); p = 0.0; amp = 1.0
    hit = glass_tink if v % 2 else ceramic_tink
    while gap > 0.012 and p < 1.2:
        s = hit(v, rng) * amp; i = int(p * SR); y[i:i + len(s)] += s[:max(0, len(y) - i)]
        p += gap; gap *= e; amp *= e ** 0.8
    return y


def coin_spin_settle(v, rng):
    """Euler's-disk coin settle: ringing wobble that speeds up and stops dead (iconic satisfying ending)."""
    dur = 1.6 + 0.3 * (v % 3); n = int(dur * SR); t = t_axis(dur)
    T = dur - 0.05; fw = 6 / np.sqrt(np.maximum(T - t, 0.004))
    ph = 2 * math.pi * np.cumsum(fw) / SR
    ring = np.sin(2 * math.pi * (2400 + 150 * (v % 4)) * t) * 0.25 + np.sin(2 * math.pi * 1180 * t) * 0.4
    y = ring * (0.55 + 0.45 * np.sin(ph)) * np.clip((T - t) / 0.02, 0, 1) * np.clip(t / 0.05, 0, 1)
    y = lp(y, 6000, 1) * (0.5 + 0.5 * t / dur)
    return room(y, 0.1)


def sand_pour(v, rng):
    """Fine sand pouring / kinetic sand: soft grain texture (granular), never hissy."""
    dur = 0.8 + 0.4 * (v % 4); n = int(dur * SR)
    dens = 1800 + 600 * (v % 3); y = np.zeros(n)
    for _ in range(int(dens * dur)):
        i = rng.integers(0, n - 100); L_ = rng.integers(30, 90)
        y[i:i + L_] += rng.standard_normal(L_) * np.hanning(L_) * rng.uniform(0.02, 0.1)
    y = lp(hp(y, 300), 3200 - 300 * (v % 3), 2) * env_ad(n, 0.12, dur * 0.7)
    return room(y, 0.05)


def kinetic_sand_slice(v, rng):
    """Blade through packed sand: crumbly crunch grains under a soft scrape."""
    dur = 0.45; n = int(dur * SR)
    y = sand_pour(v, rng)[:n] * 1.6
    y += bandpass_noise(n, 700 + 80 * (v % 4), 3, rng) * env_ad(n, 0.06, 0.18) * 1.5
    return lp(y, 3000, 1)


def honey_drip(v, rng):
    """Thick drip landing: low viscous blob with a slow, rising bloop."""
    dur = 0.35; n = int(dur * SR); t = t_axis(dur)
    f = (180 + 15 * (v % 5)) * (1 + 0.8 * np.clip(t / 0.08, 0, 1))
    y = np.sin(2 * math.pi * np.cumsum(f) / SR) * env_ad(n, 0.01, 0.06)
    y += lp(rng.standard_normal(n), 700, 2) * env_ad(n, 0.003, 0.02) * 0.4
    return room(lp(y, 2400, 1), 0.07)


def water_plink(v, rng):
    """Drop into water: Minnaert bubble with an upward chirp (plink)."""
    dur = 0.25; n = int(dur * SR); t = t_axis(dur)
    f0 = 900 + 120 * (v % 6); f = f0 * (1 + 1.2 * np.clip(t / 0.03, 0, 1))
    y = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 28) * np.clip(t / 0.002, 0, 1)
    return room(lp(y, 6000, 1), 0.12)


def bubble_pop(v, rng):
    dur = 0.08; n = int(dur * SR); t = t_axis(dur)
    f = (1400 + 200 * (v % 5)) * (1 - 0.3 * t / dur)
    y = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 90)
    return room(lp(y, 5000, 1), 0.06)


def paper_slide(v, rng):
    """Card or paper sliding on felt/wood: soft band-limited friction with grip modulation."""
    dur = 0.3 + 0.1 * (v % 4); n = int(dur * SR); t = t_axis(dur)
    y = bandpass_noise(n, 1500 + 200 * (v % 3), 1.5, rng) * 2 * (0.7 + 0.3 * np.sin(2 * math.pi * 23 * t + v))
    return room(lp(y, 4000, 2) * env_ad(n, 0.04, dur * 0.6), 0.05)


def soft_whoosh(v, rng):
    """Gentle air movement for a lift, swing or exit (no wind noise, no sci-fi)."""
    dur = 0.4 + 0.15 * (v % 4); n = int(dur * SR)
    sweep = np.linspace(350, 1100 + 100 * (v % 3), n)
    y = bandpass_noise(n, 0, 1.2, rng, tv=sweep) * np.sin(np.linspace(0, math.pi, n)) ** 2 * 2
    return lp(y, 2600, 2)


def pin_cascade(v, rng):
    """A rain of tiny metal pin clicks (PINART-style collapse), density by variant."""
    dur = 0.9 + 0.2 * (v % 3); n = int(dur * SR); y = np.zeros(n)
    count = 40 + 25 * (v % 4)
    for k in range(count):
        tt = (rng.random() ** 1.6) * dur * 0.9; i = int(tt * SR)
        s = brass_tick(int(rng.integers(0, 12)), rng)[: int(0.06 * SR)] * rng.uniform(0.15, 0.5)
        y[i:i + len(s)] += s[:max(0, n - i)]
    return lp(y, 6500, 1)


def brittle_crack(v, rng):
    """Caramel / sugar-glass crack: crackle burst plus a few glassy tinks."""
    dur = 0.5; n = int(dur * SR); y = np.zeros(n)
    for _ in range(60 + 15 * (v % 3)):
        i = int((rng.random() ** 2) * 0.25 * SR); L_ = int(rng.integers(40, 160))
        y[i:i + L_] += rng.standard_normal(L_) * np.hanning(L_) * rng.uniform(0.1, 0.4)
    y = lp(hp(y, 500), 5000, 1)
    for k in range(3):
        s = glass_tink(v + k, rng) * 0.25; i = int(rng.uniform(0.02, 0.2) * SR); y[i:i + len(s)] += s[:max(0, n - i)]
    return room(y, 0.08)


def chain_jingle(v, rng):
    dur = 0.6; y = np.zeros(int(dur * SR))
    for k in range(10 + 2 * (v % 4)):
        s = steel_clink(int(rng.integers(0, 12)), rng)[: int(0.25 * SR)] * rng.uniform(0.1, 0.35)
        i = int(rng.uniform(0, 0.35) * SR); y[i:i + len(s)] += s[:max(0, len(y) - i)]
    return lp(y, 6000, 1)


def gear_mesh(v, rng):
    """Gear train meshing: regular soft ticks over a quiet hum, 1.2 s."""
    dur = 1.2; n = int(dur * SR); t = t_axis(dur); rate = 10 + 3 * (v % 4)
    y = np.sin(2 * math.pi * (110 + 10 * (v % 3)) * t) * 0.05
    for k in range(int(dur * rate)):
        s = brass_tick(v + k % 3, rng)[: int(0.05 * SR)] * 0.35; i = int(k / rate * SR); y[i:i + len(s)] += s[:max(0, n - i)]
    return lp(y, 5000, 1)


def spring_boing(v, rng):
    dur = 0.5; n = int(dur * SR); t = t_axis(dur)
    f = (220 + 20 * (v % 5)) * (1 + 0.15 * np.exp(-t * 8))
    y = np.sin(2 * math.pi * np.cumsum(f) / SR) * (1 + 0.5 * np.sin(2 * math.pi * 18 * t)) * np.exp(-t * 7)
    return room(lp(y, 3000, 1) * 0.6, 0.08)


def suction_cup_peel(v, rng):
    """Suction cup / gel pad slowly peeling: rising stretchy squeak-free tension, then a satisfying pop."""
    dur = 0.7; n = int(dur * SR); t = t_axis(dur)
    tens = bandpass_noise(n, 0, 5, rng, tv=np.linspace(250, 650, n)) * np.clip(t / 0.5, 0, 1) ** 2 * 2.2 * (t < 0.52)
    y = tens.copy(); p = clay_release_suction(v, rng)[int(0.12 * SR):]
    i = int(0.5 * SR); y[i:i + len(p)] += p[:max(0, n - i)] * 1.2
    return lp(y, 3200, 1)


def payoff_bloom(v, rng):
    """Payoff sweetener: a soft low tonal swell with a faint shimmer (C pentatonic triad family), 1.5 s.
    Mix it 12-18 dB under the payoff action so it feels like satisfaction, not music."""
    dur = 1.6; n = int(dur * SR); t = t_axis(dur)
    root = [hz('C3'), hz('D3'), hz('E3'), hz('G3'), hz('A3')][v % 5]
    y = np.zeros(n)
    for r, a in ((1, 1.0), (1.5, 0.5), (2, 0.4), (3, 0.15)):
        y += a * np.sin(2 * math.pi * root * r * t + rng.uniform(0, 6))
    y *= np.sin(np.clip(t / dur, 0, 1) * math.pi) ** 1.5
    sh = bandpass_noise(n, 4200, 8, rng) * 0.4 * np.sin(np.linspace(0, math.pi, n)) ** 3
    return room(lp(y * 0.6 + sh, 6000, 1), 0.18, 1.3)


def soft_riser(v, rng):
    """Gentle build-up under the last beats before a payoff (0.8-1.6 s), ends exactly at the clip end."""
    dur = 0.8 + 0.2 * (v % 5); n = int(dur * SR)
    y = bandpass_noise(n, 0, 3, rng, tv=np.geomspace(250, 1800, n)) * np.linspace(0, 1, n) ** 2 * 2.5
    return lp(y, 3000, 1)


def reset_rewind(v, rng):
    """Reset beat: a reversed soft bloom (swells in, stops clean) for the loop wrap."""
    y = payoff_bloom(v, rng)[: int(1.0 * SR)][::-1].copy()
    return y


def press_hiss(v, rng):
    """Soft pneumatic press settle: quiet airy exhale, dark."""
    dur = 0.5; n = int(dur * SR)
    y = lp(hp(rng.standard_normal(n), 250), 1800 + 200 * (v % 3), 2) * env_ad(n, 0.03, 0.18) * 1.2
    return y


def bubble_wrap(v, rng):
    dur = 0.12; n = int(dur * SR); t = t_axis(dur)
    y = lp(rng.standard_normal(n), 2600, 1) * np.exp(-t * 160) + np.sin(2 * math.pi * (520 + 60 * (v % 5)) * t) * np.exp(-t * 70) * 0.5
    return room(y, 0.05)


def stone_slide(v, rng):
    """Heavy stone or brass block sliding on stone: low grinding glide."""
    dur = 0.6 + 0.15 * (v % 3); n = int(dur * SR); t = t_axis(dur)
    y = bandpass_noise(n, 260 + 40 * (v % 4), 1.8, rng) * 3 * (0.8 + 0.2 * np.sin(2 * math.pi * 7 * t))
    return room(lp(y, 1500, 2) * env_ad(n, 0.08, dur * 0.6), 0.06)


def clay_slice_wire(v, rng):
    """Taut wire through clay: soft singing hiss (~1.2-1.6 kHz resonance) + faint tone; gentle."""
    dur = 0.4; n = int(dur * SR); t = t_axis(dur)
    y = bandpass_noise(n, 1250 + 70 * (v % 5), 14, rng) * 3 * np.sin(np.linspace(0, math.pi, n)) ** 1.5
    y += 0.06 * np.sin(2 * math.pi * 560 * t) * np.sin(np.linspace(0, math.pi, n))
    return room(lp(y, 3000, 1), 0.05)


def dough_fold(v, rng):
    """Soft dough/clay fold or slap: padded low slap with a moist tail."""
    dur = 0.3; n = int(dur * SR); t = t_axis(dur)
    y = lp(rng.standard_normal(n), 900, 2) * env_ad(n, 0.004, 0.05) * 1.5 + np.sin(2 * math.pi * 95 * t) * np.exp(-t * 30) * 0.7
    y += clay_press_wet(v, rng)[:n] * 0.3
    return lp(y, 2200, 1)


FAMILIES = {
    # name: (generator, variants, material, action, roles, description)
    'clay_press_wet': (clay_press_wet, 12, 'clay', 'press', 'beat,hook', 'wet clay squelch, low and rounded'),
    'clay_release_suction': (clay_release_suction, 10, 'clay', 'release', 'beat', 'stamp lifting off clay, suction then soft pop'),
    'clay_slice_wire': (clay_slice_wire, 8, 'clay', 'slice', 'beat', 'taut wire through clay, gentle singing hiss'),
    'dough_fold': (dough_fold, 8, 'clay', 'slap', 'beat,reset', 'padded dough/clay fold or slap'),
    'silicone_dome_pop': (silicone_dome_pop, 12, 'silicone', 'pop', 'beat,hook', 'silicone dome snapping through'),
    'silicone_dome_return': (silicone_dome_return, 8, 'silicone', 'pop', 'reset', 'dome springing back up'),
    'suction_cup_peel': (suction_cup_peel, 6, 'silicone', 'peel', 'beat,payoff', 'suction cup peeling then popping'),
    'felt_thock': (felt_thock, 10, 'felt', 'impact', 'beat,payoff', 'soft felt-damped thock'),
    'wood_knock': (wood_knock, 10, 'wood', 'impact', 'beat', 'resonant wood block knock'),
    'walnut_tap': (walnut_tap, 10, 'wood', 'tap', 'beat', 'light walnut tap'),
    'brass_tick': (brass_tick, 12, 'brass', 'tick', 'texture,beat', 'small brass tick'),
    'steel_clink': (steel_clink, 10, 'steel', 'clink', 'beat', 'ringing steel clink'),
    'brass_bell_note': (brass_bell_note, 10, 'brass', 'chime', 'payoff,sequence', 'tuned brass bell, C pentatonic C5-A6'),
    'glass_chime_note': (glass_chime_note, 10, 'glass', 'chime', 'payoff,sequence', 'tuned glass chime, C pentatonic C6-A7'),
    'ceramic_tink': (ceramic_tink, 10, 'ceramic', 'tink', 'beat', 'ceramic tink'),
    'glass_tink': (glass_tink, 10, 'glass', 'tink', 'beat', 'small glass tink'),
    'magnet_clack': (magnet_clack, 10, 'steel', 'clack', 'beat,reset', 'magnet snapping onto steel'),
    'latch_click': (latch_click, 10, 'brass', 'latch', 'beat,payoff', 'two-part precision latch click-clack'),
    'ratchet_run': (ratchet_run, 8, 'brass', 'ratchet', 'texture', 'clockwork ratchet run'),
    'thread_spin': (thread_spin, 8, 'steel', 'spin', 'texture', 'nut spinning down a thread'),
    'marble_roll': (marble_roll, 12, 'glass', 'roll', 'texture', 'marble rolling (wood/stone/steel track)'),
    'marble_drop_bounce': (marble_drop_bounce, 8, 'glass', 'bounce', 'beat,payoff', 'ball dropped on stone, shrinking bounces'),
    'coin_spin_settle': (coin_spin_settle, 6, 'metal', 'spin', 'payoff', 'Euler-disk coin settle'),
    'sand_pour': (sand_pour, 10, 'sand', 'pour', 'texture', 'fine sand pour, soft grains'),
    'kinetic_sand_slice': (kinetic_sand_slice, 8, 'sand', 'slice', 'beat', 'blade through packed sand'),
    'honey_drip': (honey_drip, 8, 'liquid', 'drip', 'beat', 'thick honey drip bloop'),
    'water_plink': (water_plink, 10, 'liquid', 'drip', 'beat', 'drop into water, plink'),
    'bubble_pop': (bubble_pop, 8, 'liquid', 'pop', 'texture', 'small bubble pop'),
    'paper_slide': (paper_slide, 8, 'paper', 'slide', 'texture', 'card/paper slide on felt or wood'),
    'soft_whoosh': (soft_whoosh, 8, 'air', 'whoosh', 'texture,reset', 'gentle air movement'),
    'pin_cascade': (pin_cascade, 8, 'steel', 'cascade', 'payoff,texture', 'rain of tiny pin clicks'),
    'brittle_crack': (brittle_crack, 8, 'sugar', 'crack', 'payoff', 'caramel/sugar-glass crack'),
    'chain_jingle': (chain_jingle, 6, 'steel', 'jingle', 'texture', 'small chain jingle'),
    'gear_mesh': (gear_mesh, 6, 'brass', 'mesh', 'texture', 'gear train ticking'),
    'spring_boing': (spring_boing, 6, 'steel', 'spring', 'beat', 'small spring boing (use sparingly)'),
    'payoff_bloom': (payoff_bloom, 10, 'tonal', 'bloom', 'payoff', 'soft tonal payoff swell (mix 12-18 dB under)'),
    'soft_riser': (soft_riser, 6, 'air', 'riser', 'texture', 'gentle build-up before a payoff'),
    'reset_rewind': (reset_rewind, 6, 'tonal', 'rewind', 'reset', 'reversed bloom for the loop reset'),
    'press_hiss': (press_hiss, 6, 'air', 'hiss', 'texture', 'soft pneumatic exhale'),
    'bubble_wrap': (bubble_wrap, 8, 'plastic', 'pop', 'beat', 'bubble wrap pop'),
    'stone_slide': (stone_slide, 8, 'stone', 'slide', 'texture,reset', 'heavy block sliding on stone'),
}


def render_one(family, v):
    gen = FAMILIES[family][0]
    rng = np.random.default_rng(sum(map(ord, family)) * 1009 + v * 7919)   # deterministic per clip
    return finish(gen(v, rng))


def write_wav(path, y):
    data = (np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    r = sp.add_parser('render'); r.add_argument('--out', required=True); r.add_argument('--family')
    sp.add_parser('list')
    a = ap.parse_args(argv)
    if a.cmd == 'list':
        for k, (g, n, m, act, roles, d) in FAMILIES.items():
            print(f'{k:24s} x{n:<3d} {m:9s} {act:8s} {d}')
        print('total', sum(v[1] for v in FAMILIES.values())); return 0
    out = pathlib.Path(a.out); count = 0
    for fam, spec in FAMILIES.items():
        if a.family and fam != a.family: continue
        for v in range(spec[1]):
            write_wav(out / fam / f'{fam}_{v:02d}.wav', render_one(fam, v)); count += 1
    print('RENDERED', count, 'clips to', out); return 0


if __name__ == '__main__':
    sys.exit(main())
