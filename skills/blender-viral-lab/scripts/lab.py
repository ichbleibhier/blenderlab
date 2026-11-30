#!/usr/bin/env python3
"""One-command project memory for Blender Viral Lab. Stdlib only; validates with the existing lab tools.

  python lab.py init  [--dir viral_lab]                       create the project structure + default preferences
  python lab.py rate  --asset STRATA-01 --revision 1 --visuals 8 --audio 6 --liked "pops" --disliked "too slow" --decision revise
  python lab.py post  --asset STRATA-01 --platform tiktok --account main --published "2026-12-01T18:30:00-05:00" --duration 10 --category traditional
  python lab.py stats --video STRATA-01-tiktok --observed "2026-12-04T18:30:00-05:00" --views 12000 --likes 900 --shares 40 --avg-watch 7.8
  python lab.py prefer --topic camera --rule "Locked camera, no zoom/pullback" --source MARBLE-SUNSET-01 --quote "didn't like the zooming"
  python lab.py status                                         summary + adapt_lab directives for the next prompt
Missing values stay null. Rows are appended; nothing is overwritten.
"""
import argparse, datetime, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from experiment_lab import load, verify
from feedback_lab import validate as validate_feedback, DIMENSIONS
import adapt_lab

DEFAULT_PREFS = {
    'version': 1,
    'confirmed': [
        {'topic': 'renderer', 'rule': 'Cycles full-frame with denoising for Blender finals; Eevee previews only', 'source': 'MARBLE-SUNSET-01'},
        {'topic': 'camera', 'rule': 'Locked camera; no end zoom/pullback/orbit', 'source': 'MARBLE-SUNSET-01'},
        {'topic': 'realism', 'rule': 'Hyperreal photographic materials; no plastic/candy look; satin neutral wood', 'source': 'MARBLE-SUNSET-01 V2'},
        {'topic': 'render_quality', 'rule': 'Denoise every frame; no grain', 'source': 'SOFT-01'},
        {'topic': 'lighting', 'rule': 'Imaginative named lighting (spot, shutter/blind, leaf dapple); never flat', 'source': 'SOFT-01 V2'},
        {'topic': 'audio', 'rule': 'Soft pleasant event Foley; no harsh synthetic tones; distinct sound per phase', 'source': 'PRISM V1 / HONEYCOMB'},
        {'topic': 'audio', 'rule': 'Suction/peel pops when sticky material releases', 'source': 'HONEYCOMB-LOOP-01'},
        {'topic': 'satisfaction', 'rule': 'Must be genuinely satisfying, not a tech demo; strong payoff', 'source': 'multiple'},
    ],
    'platforms': ['tiktok', 'shorts'],
    'branding': {'mode': 'name', 'text': 'satisfy.exe', 'prominence': 'subtle'},
    'hardware': {'gpu': 'RTX 3060 12 GB', 'blender': r'C:\blender\blender.exe (4.2.1 LTS)', 'cpu': 'Ryzen 5 5600X', 'ram_gb': 32, 'os': 'Windows'},
    'compute_route': 'local_pc', 'automation': 'full_no_posting', 'quality': 'balanced_high_floor',
}
FILES = ['videos.jsonl', 'metrics.jsonl', 'feedback.jsonl']
DIRS = ['prompts', 'experiments', 'runs', 'assets']


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def append(path, row):
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def default_view_definition(root, video_id):
    """Label what a public view count means on each platform (Nov 2026 facts, see platform-learning.md)."""
    plat = next((v.get('platform') for v in load(root / 'videos.jsonl') if v.get('video_id') == video_id), None)
    return {'shorts': 'shorts_public_starts_and_replays_since_2025-03-31', 'tiktok': 'tiktok_public_starts_and_replays',
            'reels': 'reels_public'}.get(plat)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dir', default='viral_lab')
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('init')
    r = sp.add_parser('rate'); r.add_argument('--asset', required=True); r.add_argument('--revision', type=int, default=1)
    r.add_argument('--template'); r.add_argument('--preview', default='final', choices=['stills', 'motion', 'final', 'unknown'])
    r.add_argument('--decision', default='pending', choices=['pending', 'approve', 'revise', 'reject', 'skip'])
    for d in DIMENSIONS:
        r.add_argument('--' + d.replace('_', '-'), dest=d, type=float)
    for k in ('liked', 'disliked', 'notes', 'raw'):
        r.add_argument('--' + k)
    p = sp.add_parser('post'); p.add_argument('--asset', required=True); p.add_argument('--platform', required=True, choices=['tiktok', 'shorts', 'reels'])
    p.add_argument('--account', default='main'); p.add_argument('--published', required=True); p.add_argument('--duration', type=float, required=True)
    p.add_argument('--category'); p.add_argument('--template'); p.add_argument('--experiment'); p.add_argument('--variant', default='base')
    p.add_argument('--video-id'); p.add_argument('--url'); p.add_argument('--render-seconds', type=float); p.add_argument('--hardware')
    s = sp.add_parser('stats'); s.add_argument('--video', required=True); s.add_argument('--observed', required=True)
    for k in ('views', 'organic-views', 'likes', 'comments', 'shares', 'saves', 'replays', 'follower-gains'):
        s.add_argument('--' + k, type=int)
    # Shorts since 31 Mar 2025: public "views" count every start/replay; Studio "engaged views" exclude loops and drive monetisation.
    s.add_argument('--engaged-views', type=int, help='YouTube Studio engaged views (Shorts); store separately from public views')
    s.add_argument('--view-definition', help='e.g. shorts_public_starts_and_replays_since_2025-03-31, tiktok_public')
    s.add_argument('--avg-watch', type=float, help='average watch seconds'); s.add_argument('--completion', type=float, help='0-1')
    s.add_argument('--hold3s', type=float, help='0-1'); s.add_argument('--paid', action='store_true'); s.add_argument('--source', default='user_reported')
    pr = sp.add_parser('prefer'); pr.add_argument('--topic', required=True); pr.add_argument('--rule', required=True)
    pr.add_argument('--source', required=True); pr.add_argument('--quote')
    sp.add_parser('status')
    a = ap.parse_args()
    root = pathlib.Path(a.dir)
    try:
        if a.cmd == 'init':
            root.mkdir(parents=True, exist_ok=True)
            for d in DIRS:
                (root / d).mkdir(exist_ok=True)
            for f in FILES:
                (root / f).touch()
            pp = root / 'preferences.json'
            if not pp.exists():
                pp.write_text(json.dumps(DEFAULT_PREFS, indent=2) + '\n', encoding='utf-8')
            st = root / 'state.json'
            if not st.exists():
                st.write_text(json.dumps({'created_at': now(), 'skill_version': 'V28'}, indent=2) + '\n')
            print(f'Initialised {root.resolve()}'); return 0
        if not root.exists():
            raise ValueError(f'{root} not found: run "python lab.py init" first')
        if a.cmd == 'rate':
            ratings = {d: getattr(a, d) for d in DIMENSIONS if getattr(a, d) is not None}
            row = {'asset_id': a.asset, 'template_id': a.template or a.asset, 'revision': a.revision, 'reviewed_at': now(),
                   'preview_type': a.preview, 'decision': a.decision, 'ratings': ratings, 'liked': a.liked,
                   'disliked': a.disliked, 'extra_notes': a.notes, 'raw_feedback': a.raw}
            validate_feedback(load(root / 'feedback.jsonl') + [row]); append(root / 'feedback.jsonl', row)
        elif a.cmd == 'post':
            row = {'video_id': a.video_id or f'{a.asset}-{a.platform}', 'asset_id': a.asset, 'platform': a.platform, 'account': a.account,
                   'template_id': a.template or a.asset, 'experiment_id': a.experiment or a.asset, 'variant': a.variant,
                   'published_at': a.published, 'duration_seconds': a.duration, 'category': a.category, 'url': a.url,
                   'qc_pass': True, 'organic': True, 'render_seconds': a.render_seconds, 'hardware_id': a.hardware}
            _, _, errs = verify(load(root / 'videos.jsonl') + [row], load(root / 'metrics.jsonl'))
            if errs: raise ValueError('\n'.join(errs))
            append(root / 'videos.jsonl', row)
        elif a.cmd == 'stats':
            row = {'video_id': a.video, 'observed_at': a.observed, 'views': a.views, 'organic_views': a.organic_views,
                   'likes': a.likes, 'comments': a.comments, 'shares': a.shares, 'saves': a.saves, 'replays': a.replays,
                   'follower_gains': a.follower_gains, 'average_watch_seconds': a.avg_watch, 'completion_rate': a.completion,
                   'hold_3s_rate': a.hold3s, 'paid': a.paid, 'source': a.source,
                   'engaged_views': a.engaged_views, 'view_definition': a.view_definition or default_view_definition(root, a.video)}
            _, _, errs = verify(load(root / 'videos.jsonl'), load(root / 'metrics.jsonl') + [row])
            if errs: raise ValueError('\n'.join(errs))
            append(root / 'metrics.jsonl', row)
        elif a.cmd == 'prefer':
            pp = root / 'preferences.json'
            prefs = json.loads(pp.read_text()) if pp.exists() else dict(DEFAULT_PREFS)
            prefs.setdefault('confirmed', []).append({'topic': a.topic, 'rule': a.rule, 'source': a.source, 'quote': a.quote, 'at': now()})
            tmp = pp.with_suffix('.tmp'); tmp.write_text(json.dumps(prefs, indent=2) + '\n'); tmp.replace(pp)
        elif a.cmd == 'status':
            prefs = json.loads((root / 'preferences.json').read_text()) if (root / 'preferences.json').exists() else None
            res = adapt_lab.build(load(root / 'feedback.jsonl'), load(root / 'videos.jsonl'), load(root / 'metrics.jsonl'), prefs)
            (root / 'adaptations.json').write_text(json.dumps(res, indent=2) + '\n')
            print(json.dumps({'videos': len(load(root / 'videos.jsonl')), 'snapshots': len(load(root / 'metrics.jsonl')),
                              'reviews': len(load(root / 'feedback.jsonl')), 'next_prompt_directives': res['next_prompt_directives'],
                              'locked_controls': res['creative'].get('locked_controls', [])}, indent=2))
            return 0
        print(f'Recorded {a.cmd}.'); return 0
    except (OSError, ValueError) as e:
        print(str(e), file=sys.stderr); return 2


if __name__ == '__main__':
    sys.exit(main())
