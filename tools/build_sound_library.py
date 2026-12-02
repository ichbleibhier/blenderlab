#!/usr/bin/env python3
"""Build the satisfy.exe sound library catalogue (sounds/library.jsonl) from the WAVs under sounds/.

Dev-time tool (numpy). Every clip gets measured features plus tags so a design run can search it like the reference
atlas: material, action, character, satisfying role, harshness, and which format families it suits.

    python tools/build_sound_library.py                     # rescan sounds/ and rewrite sounds/library.jsonl
    python tools/build_sound_library.py --listen listen.jsonl   # merge earshot listening notes (describe/realness)

Sources (all free for any use, commercial too):
  sounds/kenney/<pack>/   Kenney audio packs, CC0 1.0 (kenney.nl)
  sounds/proc/<family>/   satisfy.exe procedural Foley bank (tools/sfx_synth.py), original, CC0
  sounds/earshot/<fam>/   renders from earshot (github.com/Leonxlnx/earshot, MIT code; renders belong to the renderer,
                          learned from CC0/public-domain recordings)
"""
import argparse, json, math, pathlib, re, sys, wave
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'sounds'
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

LICENCE = {'kenney': ('CC0-1.0', 'Kenney (kenney.nl)'),
           'proc': ('CC0-1.0', 'satisfy.exe procedural bank (tools/sfx_synth.py)'),
           'earshot': ('free for any use (earshot render; MIT code, CC0/public-domain sources)', 'rendered with earshot by satisfy.exe')}

# Kenney filename prefix -> (material, action, roles, formats)
KENNEY_RULES = [
    (r'impactMetal', 'metal', 'impact', 'beat', 'precision fit, gears, marbles'),
    (r'impactBell', 'brass', 'chime', 'payoff', 'precision fit, payoff accents'),
    (r'impactGlass', 'glass', 'impact', 'beat', 'marbles, glass, crystal'),
    (r'impactPlate', 'ceramic', 'impact', 'beat', 'stacking, precision fit'),
    (r'impactTin', 'metal', 'impact', 'beat', 'containers, drops'),
    (r'impactWood|impactPlank', 'wood', 'impact', 'beat', 'dominoes, blocks, walnut'),
    (r'impactSoft', 'soft', 'thud', 'beat,payoff', 'clay, foam, soft landings'),
    (r'impactPunch', 'soft', 'thud', 'beat', 'heavy press (use low gain)'),
    (r'impactGeneric', 'generic', 'impact', 'beat', 'generic light hits'),
    (r'impactMining', 'stone', 'impact', 'beat', 'stone, carving'),
    (r'footstep_wood', 'wood', 'step', 'texture', 'walking rhythm on wood'),
    (r'footstep_concrete', 'stone', 'step', 'texture', 'stone texture'),
    (r'footstep_grass|footstep_snow|footstep_carpet', 'soft', 'step', 'texture', 'soft crunch textures (sand, snow)'),
    (r'footstep', 'generic', 'step', 'texture', 'rhythm'),
    (r'card-', 'paper', 'slide', 'texture,beat', 'cards, paper, flips, tiles'),
    (r'cards-pack', 'paper', 'tear', 'beat', 'unboxing'),
    (r'chip', 'plastic', 'clack', 'beat,texture', 'coin & token stacking, tiles'),
    (r'dice|die-', 'plastic', 'roll', 'beat', 'dice, small parts tumbling'),
    (r'book', 'paper', 'impact', 'beat', 'paper, flaps, folds'),
    (r'cloth|Belt|Leather|beltHandle', 'cloth', 'rustle', 'texture', 'soft handling'),
    (r'creak', 'wood', 'creak', 'texture', 'hinges (use sparingly)'),
    (r'door', 'wood', 'door', 'beat', 'lids, boxes, puzzle boxes'),
    (r'drawKnife|knifeSlice|chop', 'metal', 'slice', 'beat', 'slicing, cutting (gentle gain)'),
    (r'handleCoins', 'metal', 'jingle', 'texture', 'coins'),
    (r'metalClick|metalLatch', 'metal', 'latch', 'beat,payoff', 'latches, precision locks'),
    (r'metalPot', 'metal', 'impact', 'beat', 'pots, bowls'),
    (r'switch|toggle', 'plastic', 'click', 'beat', 'switches, precision clicks'),
    (r'click|mouseclick|mouserelease|tick|select', 'plastic', 'click', 'beat,texture', 'ticks, counters'),
    (r'drop', 'generic', 'drop', 'beat', 'drops'),
    (r'glass', 'glass', 'tink', 'beat', 'glass accents'),
    (r'scratch|scroll', 'generic', 'scrape', 'texture', 'scrapes'),
    (r'pluck', 'tonal', 'pluck', 'beat,sequence', 'plucks'),
    (r'bong|confirmation|maximize|minimize|open|close|back|question|rollover|error|glitch', 'ui', 'ui', 'texture', 'interface (rarely right for 3D foley)'),
    (r'forceField|engine|Engine|thruster|computerNoise|laser|Laser|explosion|slime|lowFrequency|zap|phaser|phase|powerUp|pepSound|spaceTrash|Tone|tone|high|low', 'synthetic', 'sci-fi', 'texture', 'sci-fi/game (avoid for photoreal satisfying)'),
]


# procedural families kept in the library: recognised by the earshot listening model (fit z >= 2.5) or tonal sweeteners
PROC_OK = {'pin_cascade', 'chain_jingle', 'sand_pour', 'glass_chime_note', 'walnut_tap', 'brass_bell_note', 'payoff_bloom',
           'soft_riser', 'wood_knock', 'ceramic_tink'}


def read_wav(p):
    with wave.open(str(p), 'rb') as w:
        n, ch, sr = w.getnframes(), w.getnchannels(), w.getframerate()
        x = np.frombuffer(w.readframes(n), '<i2').astype(float) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    return x, sr


def features(x, sr):
    a = np.abs(x); pk = float(a.max()) + 1e-12
    rms = float(np.sqrt(np.mean(x ** 2)) + 1e-12)
    env = np.convolve(a, np.ones(int(0.005 * sr)) / int(0.005 * sr), 'same')
    ipk = int(np.argmax(env))
    above = np.nonzero(env > 0.1 * env.max())[0]
    attack_ms = float((ipk - above[0]) / sr * 1000) if len(above) else 0.0
    tail = np.nonzero(env > env.max() * 10 ** (-40 / 20))[0]
    decay_ms = float((tail[-1] - ipk) / sr * 1000) if len(tail) else 0.0
    seg = x[: min(len(x), int(sr * 1.5))]
    nfft = 1 << int(math.ceil(math.log2(max(len(seg), 2048))))
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), nfft)) ** 2
    f = np.fft.rfftfreq(nfft, 1 / sr)
    tot = S.sum() + 1e-18
    centroid = float((f * S).sum() / tot)
    hf = float(S[f > 4000].sum() / tot)
    lowf = float(S[f < 250].sum() / tot)
    flat = float(np.exp(np.mean(np.log(S[(f > 50) & (f < 12000)] + 1e-18))) / (np.mean(S[(f > 50) & (f < 12000)]) + 1e-18))
    band = (f > 60) & (f < 5000)
    pitch = float(f[band][np.argmax(S[band])]) if band.any() else 0.0
    crest = 20 * math.log10(pk / rms)
    # harshness 0..10: bright energy, fast transients and sizzle; calibrated so soft clay/felt land < 2.5,
    # small metal ticks ~4-6, sci-fi zaps and sharp clicks > 7 (THROW-01 "too harsh" was a bright click on clay)
    harsh = 10 * min(1.0, max(0.0, (centroid - 900) / 4200)) * 0.55 + 10 * min(1.0, hf * 2.2) * 0.35 + \
        (1.0 if attack_ms < 1.5 and centroid > 2500 else 0.0)
    return {'duration_s': round(len(x) / sr, 3), 'peak_dbfs': round(20 * math.log10(pk), 1), 'rms_dbfs': round(20 * math.log10(rms), 1),
            'crest_db': round(crest, 1), 'attack_ms': round(attack_ms, 1), 'decay_ms': round(decay_ms, 0),
            'centroid_hz': round(centroid), 'hf_ratio': round(hf, 3), 'low_ratio': round(lowf, 3),
            'flatness': round(flat, 3), 'dominant_hz': round(pitch), 'harshness': round(min(10.0, harsh), 1)}


def character(ft, material):
    c = []
    c.append('soft' if ft['harshness'] < 2.5 else 'bright' if ft['harshness'] > 5.5 else 'medium')
    if ft['low_ratio'] > 0.35: c.append('heavy')
    if ft['flatness'] < 0.05: c.append('tonal')
    elif ft['flatness'] > 0.3: c.append('noisy')
    if ft['decay_ms'] > 600: c.append('ringing')
    elif ft['decay_ms'] < 120: c.append('dry')
    if material in ('clay', 'liquid', 'silicone'): c.append('wet')
    return c


def tag_kenney(name):
    for rx, mat, act, roles, fmts in KENNEY_RULES:
        if re.search(rx, name):
            return mat, act, roles, fmts
    return 'generic', 'misc', 'texture', ''


def soft_ok(ft):
    """May this clip sit on a soft material (clay, silicone, sand, dough) without sounding harsh?"""
    return ft['harshness'] <= 3.0 and ft['centroid_hz'] <= 2400


def scan(listen=None):
    from sfx_synth import FAMILIES
    rows = []
    for p in sorted(ROOT.rglob('*.wav')):
        rel = p.relative_to(ROOT); src = rel.parts[0]
        x, sr = read_wav(p); ft = features(x, sr)
        stem = p.stem
        if src == 'kenney':
            mat, act, roles, fmts = tag_kenney(stem); desc = f'{rel.parts[1]}: {stem}'
            fam = re.sub(r'[_-]?\d+$', '', stem)
        elif src == 'proc':
            fam = rel.parts[1]; g, n, mat, act, roles, d = FAMILIES[fam]; fmts = ''; desc = d
        else:
            meta = json.loads((p.with_suffix('.json')).read_text()) if p.with_suffix('.json').exists() else {}
            fam = rel.parts[1]; mat = meta.get('material', 'generic'); act = meta.get('action', 'misc')
            roles = meta.get('roles', 'beat'); fmts = meta.get('formats', ''); desc = meta.get('want', stem)
        lic, author = LICENCE[src]
        row = {'id': str(rel.with_suffix('')).replace('\\', '/'),
               'file': str(rel).replace('\\', '/'), 'source': src, 'family': fam, 'licence': lic, 'author': author,
               'description': desc, 'material': mat, 'action': act, 'roles': roles.split(','),
               'formats': fmts, **ft}
        row['character'] = character(ft, mat)
        row['soft_material_ok'] = soft_ok(ft)
        if src == 'earshot' and p.with_suffix('.json').exists():
            meta = json.loads(p.with_suffix('.json').read_text())
            if meta.get('fit_z_build') is not None: row['fit_z_build'] = meta['fit_z_build']; row['recipe'] = meta.get('recipe', '')
            row['design'] = meta.get('design', '')
        if listen and row['id'] in listen:
            row.update(listen[row['id']])
        # recommended: real recordings and designs by default; synthetic sci-fi / UI blips and procedural families
        # the listening model could not recognise are kept but not offered by default (sound_lab search hides them)
        row['recommended'] = mat not in ('synthetic', 'ui') and not (src == 'proc' and fam not in PROC_OK)
        rows.append(row)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--listen', help='jsonl of {id, heard, realness, fit} from earshot to merge')
    a = ap.parse_args(argv)
    listen = None
    if a.listen:
        listen = {}
        for ln in pathlib.Path(a.listen).read_text().splitlines():
            if ln.strip():
                d = json.loads(ln); listen[d.pop('id')] = d
    rows = scan(listen)
    out = ROOT / 'library.jsonl'
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf-8')
    by = {}
    for r in rows: by[r['source']] = by.get(r['source'], 0) + 1
    print('LIBRARY', len(rows), 'clips', json.dumps(by), '->', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
