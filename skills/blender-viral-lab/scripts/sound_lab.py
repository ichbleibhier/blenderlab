#!/usr/bin/env python3
"""sound_lab - search the satisfy.exe sound library and get ready-to-paste sounds.json cues (stdlib only).

    python tools/sound_lab.py search "soft wet clay press" [--soft] [--role payoff] [--max-harsh 3] [--top 12]
    python tools/sound_lab.py recipe clay            # curated cue set for a scene type (see `recipes`)
    python tools/sound_lab.py recipes                # list the curated scene recipes
    python tools/sound_lab.py notes kalimba          # the tuned pentatonic note set of an instrument, in order
    python tools/sound_lab.py stats
    python tools/sound_lab.py fetch clay --dest sounds  # outside the blenderlab repo: download a recipe's clips (or ids/globs)

Ranking = word overlap with the clip's description, family, material, action, character and what the listening
model heard (earshot), boosted by the listening fit (z) and real-recording probability, penalised by harshness
when --soft is set. Library: sounds/library.jsonl (built by tools/build_sound_library.py).
"""
import argparse, json, pathlib, re, sys, collections

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'sounds'
RAW = 'https://raw.githubusercontent.com/ichbleibhier/blenderlab/main/sounds/'


def find_root():
    """sounds/ next to tools/ (blenderlab), else the skill's bundled catalogue (references/sound-library.jsonl)."""
    if (ROOT / 'library.jsonl').exists():
        return ROOT
    alt = pathlib.Path(__file__).resolve().parents[1] / 'references'
    return alt


def load():
    r = find_root(); f = r / 'library.jsonl' if (r / 'library.jsonl').exists() else r / 'sound-library.jsonl'
    return [json.loads(l) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]


def recipes():
    r = find_root(); f = r / 'recipes.json' if (r / 'recipes.json').exists() else r / 'sound-recipes.json'
    return json.loads(f.read_text(encoding='utf-8'))


def fetch(rows, what, dest):
    """Download clips (a recipe name, or lib: globs / ids) from the public blenderlab repo into dest/."""
    import fnmatch, urllib.request
    rec = recipes(); pats = []
    if what in rec:
        for cue in rec[what]['cues'].values():
            if not isinstance(cue, dict) or 'takes' not in cue: continue
            for t in ([cue['takes']] if isinstance(cue['takes'], str) else cue['takes']) + \
                     [x for l in cue.get('layers', []) for x in ([l['takes']] if isinstance(l['takes'], str) else l['takes'])]:
                pats.append(t[4:] if t.startswith('lib:') else t)
    else:
        pats = [w[4:] if w.startswith('lib:') else w for w in what.split(',')]
    ids = sorted({r['id'] for r in rows for p in pats if fnmatch.fnmatch(r['id'], p)})
    dest = pathlib.Path(dest); n = 0
    for i in ids:
        out = dest / (i + '.wav')
        if out.exists(): continue
        out.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(RAW + i + '.wav', timeout=60) as r:
            out.write_bytes(r.read()); n += 1
    print(f'FETCHED {n} new clips ({len(ids)} matched) into {dest}')


def words(s):
    return set(re.findall(r'[a-z]+', s.lower()))


def text_of(r):
    return ' '.join([r['id'], r.get('description', ''), r.get('material', ''), r.get('action', ''), ' '.join(r.get('character', [])),
                     ' '.join(r.get('roles', [])), ' '.join(r.get('heard', [])), r.get('formats', '')])


def search(rows, query, soft=False, role=None, max_harsh=None, top=12, source=None):
    q = words(query) - {'a', 'an', 'the', 'of', 'on', 'in', 'with', 'and', 'sound'}
    out = []
    for r in rows:
        if source and r['source'] != source: continue
        if role and role not in r.get('roles', []): continue
        if max_harsh is not None and r['harshness'] > max_harsh: continue
        if soft and not r.get('soft_material_ok'): continue
        if r.get('recommended') is False: continue
        w = words(text_of(r)); hit = len(q & w)
        if not hit: continue
        score = hit + 0.15 * (r.get('fit_z') or 0) + 0.8 * (r.get('p_real') or 0) - (0.15 * r['harshness'] if soft else 0)
        out.append((score, r))
    out.sort(key=lambda x: -x[0])
    return [r for _, r in out[:top]]


def family_glob(r):
    """lib: glob that covers every take of this clip's family (so the mixer rotates takes)."""
    p = pathlib.PurePosixPath(r['id'])
    stem = re.sub(r'(_\d+|_[0-9]+_[A-G]#?\d)$', '', p.name)
    return f'lib:{p.parent}/{stem}*'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('search'); s.add_argument('query'); s.add_argument('--soft', action='store_true')
    s.add_argument('--role'); s.add_argument('--max-harsh', type=float); s.add_argument('--top', type=int, default=12); s.add_argument('--source')
    r = sp.add_parser('recipe'); r.add_argument('name')
    sp.add_parser('recipes')
    n = sp.add_parser('notes'); n.add_argument('instrument')
    sp.add_parser('stats')
    fe = sp.add_parser('fetch'); fe.add_argument('what'); fe.add_argument('--dest', default='sounds')
    a = ap.parse_args(argv)
    rows = load()
    if a.cmd == 'search':
        for x in search(rows, a.query, a.soft, a.role, a.max_harsh, a.top, a.source):
            heard = (' | heard: ' + ', '.join(x.get('heard', [])[:2])) if x.get('heard') else ''
            fz = f" fit z {x['fit_z']:+.1f}" if x.get('fit_z') is not None else ''
            print(f"{x['id']:58s} {x['duration_s']:5.2f}s harsh {x['harshness']:3.1f}{fz}  {x.get('description','')[:60]}{heard}")
            print(f"    cue: \"{family_glob(x)}\"")
        return 0
    if a.cmd == 'fetch':
        fetch(rows, a.what, a.dest); return 0
    rec = recipes()
    if a.cmd == 'recipes':
        for k, v in rec.items():
            print(f"{k:16s} {v['use']}")
        return 0
    if a.cmd == 'recipe':
        if a.name not in rec:
            print('unknown recipe; try: ' + ', '.join(rec)); return 2
        print(json.dumps(rec[a.name]['cues'], indent=1)); print('\n# ' + rec[a.name]['use']); return 0
    if a.cmd == 'notes':
        hits = sorted(x['id'] for x in rows if x['source'] == 'earshot' and x['family'] == 'notes' and pathlib.PurePosixPath(x['id']).name.startswith(a.instrument + '__'))
        print('\n'.join(hits) or 'no such instrument (kalimba marimba glockenspiel music_box celesta crotales felt_piano handpan wine_glass vibraphone harp)')
        print(f'\n# cue: {{"takes": "lib:earshot/notes/{a.instrument}__*", "sequence": true, "gain_db": -16}}  (ascending C pentatonic)')
        return 0
    if a.cmd == 'stats':
        c = collections.Counter(x['source'] for x in rows); m = collections.Counter(x['material'] for x in rows)
        print(len(rows), 'clips', dict(c)); print('materials', dict(m.most_common()))
        print('soft-material safe', sum(1 for x in rows if x.get('soft_material_ok')))
        return 0


if __name__ == '__main__':
    sys.exit(main())
