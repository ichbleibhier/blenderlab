#!/usr/bin/env python3
"""Concept engine helpers (standard library only). See references/concept-engine.md.

  score     --candidates candidates.json [--md table.md]      nine-dimension weighted score table + pick (design judgement, not evidence)
  palette   --hero #hex --background #hex [--accent #hex]     hue relationship, WCAG luminance ratio, OKLCH chroma, PASS/FAIL
  contrast  --image hero.png --hero x,y,w,h --bg x,y,w,h      the same rule measured on a rendered frame (photoreal gate check 18)
  phone     --feature-mm 1.6 --frame-width-mm 220             is a feature >= 8 px at 1080 wide? (gate check 19)
  beats     --beats beats.json --fps 30 --frames 300          action on frame 1, gaps <= 1.5 s, payoff hold 1-2 s, distinct phase sounds, reset beat
  precheck  --prompt PROMPT.md                                heuristic lint of a finished prompt against the 12-point pre-delivery check

Exit code 0 = PASS, 1 = FAIL, 2 = input error. Output is JSON (plus a Markdown table for `score`).
"""
import argparse, json, math, pathlib, re, sys

DIMS = ('tactile_empathy', 'hook_1s', 'beats_per_second', 'payoff_phone', 'loop_quality', 'contrast', 'material_richness', 'originality', 'render_cost')
WEIGHTS = {'tactile_empathy': 1.5, 'hook_1s': 1.5, 'payoff_phone': 1.5, 'beats_per_second': 1.0, 'loop_quality': 1.0, 'contrast': 1.0,
           'material_richness': 1.0, 'originality': 1.0, 'render_cost': 1.0}
RIGS = ('blind-slat sun', 'single spotlight', 'leaf dapple', 'softbox + shaped strip', 'window + bounce card', 'gallery spot', 'rim + backlight')
LOOP_METHODS = ('reverse-state', 'conveyor', 'modulo', 'cyclic', 'hand-off', 'rotation symmetry', 'cache crossfade')
BLOCKLIST = ('minecraft', 'pikachu', 'pokemon', 'pokémon', 'kirby', 'lego', 'disney', 'marvel', 'mario', 'sonic', 'hello kitty', 'coca-cola', 'nike')


# ---------------- score ----------------
def score(cands):
    rows = []
    for c in cands:
        s = c.get('scores', {})
        missing = [d for d in DIMS if not isinstance(s.get(d), (int, float))]
        if missing: raise ValueError(f"{c.get('name')}: missing scores {missing}")
        if any(not 1 <= s[d] <= 5 for d in DIMS): raise ValueError(f"{c.get('name')}: scores must be 1-5")
        pa = c.get('photoreal_achievability')
        if not isinstance(pa, (int, float)) or not 1 <= pa <= 5: raise ValueError(f"{c.get('name')}: photoreal_achievability 1-5 required")
        total = sum(WEIGHTS[d] * s[d] for d in DIMS) / sum(WEIGHTS.values())
        sat = (s['tactile_empathy'] + s['hook_1s'] + s['payoff_phone']) / 3.0
        reasons = [f'{d}={s[d]}' for d in DIMS if s[d] <= 2] + (['photoreal_achievability<3'] if pa < 3 else [])
        rows.append({'name': c['name'], 'format_id': c.get('format_id'), 'scores': s, 'photoreal_achievability': pa,
                     'weighted': round(total, 2), 'sat_x_photo_x_ease': round(sat * pa * s['render_cost'], 1),
                     'rejected': bool(reasons), 'reject_reasons': reasons, 'why': c.get('why', '')})
    ok = sorted([r for r in rows if not r['rejected']], key=lambda r: (-r['weighted'], -r['sat_x_photo_x_ease']))
    pick = ok[0] if ok else None
    runner = ok[1] if len(ok) > 1 else None
    return {'label': 'design judgement scores (not audience evidence)', 'weights': WEIGHTS, 'rows': rows,
            'pick': pick['name'] if pick else None, 'runner_up': runner['name'] if runner else None,
            'margin': round(pick['weighted'] - runner['weighted'], 2) if pick and runner else None}


def score_table(res):
    short = {'tactile_empathy': 'Tact', 'hook_1s': 'Hook', 'beats_per_second': 'Beats', 'payoff_phone': 'Payoff', 'loop_quality': 'Loop',
             'contrast': 'Contr', 'material_richness': 'Mat', 'originality': 'Orig', 'render_cost': 'Cost'}
    head = '| Candidate | Format | ' + ' | '.join(short[d] for d in DIMS) + ' | Photo gate | Weighted | S×P×E | Result |'
    lines = [head, '|' + '---|' * (len(DIMS) + 6)]
    for r in sorted(res['rows'], key=lambda r: -r['weighted']):
        verdict = 'REJECT (' + ', '.join(r['reject_reasons']) + ')' if r['rejected'] else ('**PICK**' if r['name'] == res['pick'] else '')
        lines.append(f"| {r['name']} | {r['format_id'] or ''} | " + ' | '.join(str(r['scores'][d]) for d in DIMS) +
                     f" | {r['photoreal_achievability']} | {r['weighted']:.2f} | {r['sat_x_photo_x_ease']} | {verdict} |")
    return '\n'.join(lines)


# ---------------- colour ----------------
def hex_rgb(h):
    h = h.strip().lstrip('#')
    if not re.fullmatch(r'[0-9a-fA-F]{6}', h): raise ValueError(f'bad hex colour: {h}')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def rel_lum(rgb):
    r, g, b = (lin(v) for v in rgb); return 0.2126 * r + 0.7152 * g + 0.0722 * b

def contrast_ratio(a, b):
    la, lb = rel_lum(a), rel_lum(b); hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

def oklch(rgb):
    r, g, b = (lin(v) for v in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    A = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    B = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return L, math.hypot(A, B), (math.degrees(math.atan2(B, A)) + 360) % 360

def hue_relation(dh):
    return ('complementary' if dh >= 150 else 'split-complementary/triadic' if dh >= 100 else
            'adjacent contrast' if dh >= 45 else 'analogous')

def palette_check(hero, background, accent=None, rim_light=True):
    h, b = hex_rgb(hero), hex_rgb(background)
    Lh, Ch, Hh = oklch(h); Lb, Cb, Hb = oklch(b)
    dh = abs(Hh - Hb); dh = min(dh, 360 - dh)
    ratio = contrast_ratio(h, b)
    lum_pass = ratio >= 3.0
    hue_pass = dh >= 100 and min(Ch, Cb) >= 0.06 and ratio >= 1.25
    ok = lum_pass or hue_pass
    res = {'hero': hero, 'background': background, 'hue_relation': hue_relation(dh), 'hue_angle_deg': round(dh, 1),
           'luminance_ratio': round(ratio, 2), 'chroma': {'hero': round(Ch, 3), 'background': round(Cb, 3)},
           'carried_by': 'luminance' if lum_pass else 'hue' if hue_pass else None, 'ok': ok}
    if hue_pass and not lum_pass: res['requirement'] = 'hue-carried contrast: add a rim/edge light to separate the silhouette'
    if accent:
        a = hex_rgb(accent); La, Ca, Ha = oklch(a)
        res['accent'] = {'hex': accent, 'ratio_vs_background': round(contrast_ratio(a, b), 2),
                         'hue_vs_hero_deg': round(min(abs(Ha - Hh), 360 - abs(Ha - Hh)), 1)}
    rel = res['hue_relation']
    res['line'] = (f"PALETTE CHECK: hero {hero} vs background {background}: {rel} ({res['hue_angle_deg']:.0f}°), luminance "
                   f"{res['luminance_ratio']}:1, chroma {res['chroma']['hero']}/{res['chroma']['background']} → "
                   f"{'PASS' if ok else 'FAIL'}" + (f" ({res['carried_by']}-carried)" if ok else ''))
    return res


def region_mean(rows, ch, box):
    x, y, w, h = box; tot = [0.0, 0.0, 0.0]; n = 0
    for r in rows[y:y + h]:
        for px in range(x, x + w):
            v = r[px * ch:px * ch + ch]
            rgb = v[:3] if ch >= 3 else [v[0]] * 3
            for i in range(3): tot[i] += rgb[i]
            n += 1
    if not n: raise ValueError('empty region')
    return tuple(t / n for t in tot)

def to_hex(rgb):
    return '#' + ''.join(f'{max(0, min(255, round(v * 255))):02X}' for v in rgb)


# ---------------- phone readability ----------------
def phone_check(feature_mm, frame_width_mm, width_px=1080, min_px=8.0):
    px = feature_mm / frame_width_mm * width_px
    return {'feature_mm': feature_mm, 'frame_width_mm': frame_width_mm, 'pixels_at_1080': round(px, 2),
            'pixels_on_360px_preview': round(px / 3, 2), 'min_px': min_px, 'ok': px >= min_px,
            'fix': None if px >= min_px else f'make it ≥ {min_px * frame_width_mm / width_px:.2f} mm or frame tighter'}


# ---------------- beats ----------------
def beats_check(beats, fps=30, frames=300, max_gap_s=1.5):
    """beats: [{"frame": int, "label": str, "phase": str, "sound": str|None, "role": hook|beat|payoff|reset, "hold_frames": int}]"""
    if not beats: raise ValueError('no beats')
    bs = sorted(beats, key=lambda b: b['frame'])
    frames_list = [b['frame'] for b in bs]
    gaps = [(b - a) / fps for a, b in zip(frames_list, frames_list[1:] + [frames + frames_list[0]])]
    holds = {b['frame']: b.get('hold_frames', 0) / fps for b in bs if b.get('role') == 'payoff'}
    # the payoff hold is an intentional gap: allow up to 2 s after a payoff
    bad_gaps = [{'after_frame': bs[i]['frame'], 'gap_s': round(g, 2)} for i, g in enumerate(gaps)
                if g > (max(max_gap_s, holds.get(bs[i]['frame'], 0) + 0.25) if bs[i].get('role') == 'payoff' else max_gap_s)]
    phases = {}
    for b in bs:
        if b.get('sound'): phases.setdefault(b.get('phase', 'main'), set()).add(b['sound'])
    phase_sounds = {p: sorted(s) for p, s in phases.items()}
    distinct = len({tuple(v) for v in phase_sounds.values()}) == len(phase_sounds) and len(phase_sounds) >= 2
    reset = [b for b in bs if b.get('role') == 'reset']
    payoff = [b for b in bs if b.get('role') == 'payoff']
    checks = {
        'action_on_frame_1': frames_list[0] == 1 and bs[0].get('role') in ('hook', 'beat'),
        'change_every_1.5s': not bad_gaps,
        'distinct_sound_per_phase': distinct,
        'payoff_held_1_to_2s': bool(payoff) and all(1.0 <= p.get('hold_frames', 0) / fps <= 2.0 for p in payoff),
        'reset_is_a_beat_with_own_sound': bool(reset) and all(r.get('sound') for r in reset) and
                                           all(r.get('sound') not in phase_sounds.get('main', []) for r in reset),
    }
    return {'checks': checks, 'ok': all(checks.values()), 'beats': len(bs), 'beats_per_second': round(len(bs) / (frames / fps), 2),
            'max_gap_s': round(max(gaps), 2), 'gaps_over_limit': bad_gaps, 'phase_sounds': phase_sounds}


# ---------------- prompt precheck ----------------
BRAND_CHEAP = ('glow', 'neon', 'emissi', 'emission', 'bloom', 'halo', 'overlay', 'floating', 'hovering', 'sticker', 'decal', 'plaque', 'name plate', 'nameplate', 'label')
BRAND_CRAFT = ('engrav', 'deboss', 'emboss', 'etch', 'inlay', 'inlaid', 'stamp', 'gilt', 'gold leaf', 'cast', 'hallmark', 'punch', 'cut into', 'carved')

def brand_crafted(low):
    """User rule (2026-11-30): if the prompt brands with satisfy.exe, the mark must be physically crafted (engraved, gilt,
    debossed, cast, inlaid) and never glowing/neon/overlay/floating/plaque. Lines that say "never/no/not ..." are allowed to name them."""
    lines = [ln for ln in low.splitlines() if 'satisfy.exe' in ln or ln.strip().startswith('- brand')]
    if not lines:
        return True
    def cheap(ln):
        for w in BRAND_CHEAP:
            i = ln.find(w)
            while i != -1:
                pre = ln[max(0, i - 40):i]
                if not any(n in pre for n in ('never', 'no ', 'not ', 'without', 'avoid', 'instead of')):
                    return True
                i = ln.find(w, i + 1)
        return False
    return any(any(w in ln for w in BRAND_CRAFT) for ln in lines) and not any(cheap(ln) for ln in lines)


def precheck(text, fps_default=30):
    t = text; low = t.lower()
    fps = int(m.group(1)) if (m := re.search(r'(\d{2})\s*fps', low)) else fps_default
    beat_frames = sorted({int(x) for x in re.findall(r'^\s*-\s*f(\d+)\b', t, re.M)})
    gaps = [(b - a) / fps for a, b in zip(beat_frames, beat_frames[1:])]
    hold = re.search(r'payoff[^\n]*?hold[^\n]*?(\d+(?:\.\d+)?)\s*s', low)
    sounds = re.findall(r'sound:\s*([a-z0-9 _\-/]+)', low)
    reset_line = re.search(r'^\s*-\s*f\d+[^\n]*reset[^\n]*$', low, re.M)
    def has(*ws): return any(w in low for w in ws)
    checks = {
        '01_hook_frame_1': bool(re.search(r'^\s*-\s*f1\b[^\n]*(already|in contact|mid-|moving|descend|rolling|pressing|falling|spinning)', low, re.M)),
        '02_tactile_verb_causality': has('press', 'squash', 'slice', 'seat', 'roll', 'emboss', 'stamp', 'cut', 'peel', 'fit', 'drop', 'swing', 'strike'),
        '03_beat_density_<=1.5s': len(beat_frames) >= 4 and (max(gaps) if gaps else 99) <= 1.5 + 2.0 * bool(hold) and
                                  sum(g > 1.5 for g in gaps) <= (1 if hold else 0),
        '04_payoff_held_1_2s': bool(hold) and 1.0 <= float(hold.group(1)) <= 2.0,
        '05_distinct_sound_per_phase': len(set(s.strip() for s in sounds)) >= 3,
        '06_reset_is_a_beat_and_numeric_loop': bool(reset_line) and has('n+1') and has(*LOOP_METHODS) and has('loop_verify'),
        '07_palette_contrast_pass': bool(re.search(r'palette check:[^\n]*\d+°[^\n]*\d(?:\.\d+)?:1[^\n]*→ pass', low)),
        '08_numbers_everywhere': len(re.findall(r'\d+(?:\.\d+)?\s*mm\b', low)) >= 6 and len(re.findall(r'#[0-9a-f]{6}', low)) >= 3,
        '09_named_light': any(r in low for r in RIGS),
        '10_feasible_tier_benchmark': bool(re.search(r'\bt[123]\b', low)) and has('benchmark'),
        '11_carried_forward_learning': has('carried-forward learning'),
        '12_original_and_honest': not any(w in low for w in BLOCKLIST) and has('original'),
        '13_brand_crafted': brand_crafted(low),
    }
    floor = {'1080x1920': '1080x1920' in low.replace('×', 'x'), '30fps': '30 fps' in low or '30fps' in low, 'cycles': 'cycles' in low,
             'denoise': 'denois' in low, 'locked_camera': 'locked' in low}
    return {'label': 'heuristic text lint, not a render check; manual review still required', 'checks': checks,
            'quality_floor_mentioned': floor, 'beat_frames': beat_frames, 'max_gap_s': round(max(gaps), 2) if gaps else None,
            'fps': fps, 'ok': all(checks.values()) and all(floor.values())}


# ---------------- CLI ----------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('score'); s.add_argument('--candidates', required=True); s.add_argument('--md')
    p = sp.add_parser('palette'); p.add_argument('--hero', required=True); p.add_argument('--background', required=True); p.add_argument('--accent')
    c = sp.add_parser('contrast'); c.add_argument('--image', required=True); c.add_argument('--hero', required=True); c.add_argument('--bg', required=True)
    ph = sp.add_parser('phone'); ph.add_argument('--feature-mm', type=float, required=True); ph.add_argument('--frame-width-mm', type=float, required=True)
    b = sp.add_parser('beats'); b.add_argument('--beats', required=True); b.add_argument('--fps', type=int, default=30); b.add_argument('--frames', type=int, required=True)
    pc = sp.add_parser('precheck'); pc.add_argument('--prompt', required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'score':
            res = score(json.loads(pathlib.Path(a.candidates).read_text(encoding='utf-8')))
            md = score_table(res)
            if a.md: pathlib.Path(a.md).write_text(md + '\n', encoding='utf-8')
            print(md); print(json.dumps({k: res[k] for k in ('pick', 'runner_up', 'margin', 'label')}, ensure_ascii=False))
            return 0 if res['pick'] else 1
        if a.cmd == 'palette':
            res = palette_check(a.hero, a.background, a.accent)
        elif a.cmd == 'contrast':
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            from loop_verify import read_png
            w, h, ch, rows = read_png(a.image)
            hb = tuple(int(v) for v in a.hero.split(',')); bb = tuple(int(v) for v in a.bg.split(','))
            res = palette_check(to_hex(region_mean(rows, ch, hb)), to_hex(region_mean(rows, ch, bb)))
            res['measured_on'] = a.image
        elif a.cmd == 'phone':
            res = phone_check(a.feature_mm, a.frame_width_mm)
        elif a.cmd == 'beats':
            res = beats_check(json.loads(pathlib.Path(a.beats).read_text(encoding='utf-8')), a.fps, a.frames)
        else:
            res = precheck(pathlib.Path(a.prompt).read_text(encoding='utf-8'))
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(json.dumps({'ok': False, 'error': str(e)})); return 2
    res['verdict'] = 'PASS' if res['ok'] else 'FAIL'
    print(json.dumps(res, indent=1, ensure_ascii=False)); return 0 if res['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
