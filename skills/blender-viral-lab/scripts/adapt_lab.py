#!/usr/bin/env python3
"""Turn real creative ratings and posted-video statistics into concrete next-prompt directives.

Standard library only. Ratings and audience statistics are reported as separate evidence
streams. Missing files/fields stay missing; nothing is invented. See
references/adaptive-learning-loop.md.
"""
import argparse, collections, json, math, pathlib, statistics, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from experiment_lab import load, verify, timestamp, med
from feedback_lab import validate as validate_feedback, summarize as summarize_feedback

RATING_FIXES = {
    'visuals': ['Use a new named lighting concept (masterclass section 2) and render A/B look studies',
                'Raise hero-vs-ground value contrast; frame subject at 75-85% of width',
                'Add macro material swatch gate; remove decorative props that compete with the action'],
    'satisfying': ['Strengthen the tactile verb with larger visible deformation or contact',
                   'Add an earned second payoff (reveal/twist) caused by the first action',
                   'Escalate repeated events and give the payoff a 1-2 s hold'],
    'motion': ['Give every movement a visible physical cause; contact shadows on every touch',
               'Physically motivated easing; no floating or uniform linear glides',
               'Use credible simulation or volume-preserving deformation for soft materials'],
    'hook': ['Start mid-action: tool already in contact on frame 1',
             'Bolder first-frame contrast; no slow intro or empty set'],
    'pacing': ['Visible state change every 0.5-1.5 s; cut dead holds',
               'Shorten total length 20-30% or accelerate the middle section'],
    'payoff': ['Design a thumbnail-worthy final state with a unique payoff sound',
               'Make the reveal surprising but causally linked to the main action'],
    'originality': ['Change hero material, verb and twist together (not just colour); use concept starters bank'],
    'audio': ['Rebuild audio only and remux (no visual rerender): softer attacks, distinct per-phase timbres, fewer cues, natural tails'],
    'brand_integration': ['Move brand into physical geometry, reduce size, show it clearly only in the final hold'],
    'challenge_clarity': ['Make target window and timing cue visible at phone size; test with a fresh viewer'],
    'overall': ['Treat as a redesign: revisit concept engine (masterclass section 1) before polishing'],
}

# Keyword hints in free-text notes -> suggested preference (requires user confirmation).
NOTE_HINTS = [
    (('zoom', 'pullback', 'pull back', 'camera move'), 'camera', 'Keep the camera locked; no zoom/pullback'),
    (('cycles',), 'renderer', 'Use Cycles for finals'),
    (('eevee',), 'renderer', 'User mentioned Eevee; confirm preference'),
    (('realistic', 'realism', 'hyperreal', 'fake', 'plastic', 'cgi'), 'realism', 'Push photorealistic materials; swatch-test against real references'),
    (('noise', 'grain', 'grainy', 'denois'), 'render_quality', 'Denoise every full frame; raise samples in glossy regions'),
    (('sound', 'audio', 'ears', 'harsh', 'loud'), 'audio', 'Audio needs attention; audition preview before final'),
    (('pop', 'suction'), 'audio', 'User likes/asks about suction pops on release'),
    (('lighting', 'light', 'shadow'), 'lighting', 'Lighting needs a stronger named concept; A/B test'),
    (('boring', 'not satisfying', 'not so satisfying', 'meh'), 'satisfaction', 'Raise satisfaction: stronger verb, earned twist payoff'),
    (('slow', 'long', 'drag'), 'pacing', 'Tighten pacing and shorten'),
    (('wood',), 'materials', 'Wood material needs real-reference finish (neutral, satin, coherent grain)'),
]

DIAG_KEYS = ('hold_3s_rate', 'completion_rate', 'watch_fraction', 'likes_per_view', 'shares_per_view', 'saves_per_view', 'replays_per_view')


def note_hints(text):
    if not text:
        return []
    low = text.lower()
    out = []
    for words, topic, hint in NOTE_HINTS:
        if any(w in low for w in words):
            out.append({'topic': topic, 'suggestion': hint, 'status': 'suggested_needs_confirmation'})
    return out


def creative_directives(fb_rows, preferences):
    if not fb_rows:
        return {'status': 'no_ratings', 'locked_controls': [], 'directives': [], 'note_hints': []}
    summary = summarize_feedback(fb_rows)
    latest = summary['latest_reviews']
    # Use the most recent review overall for directives; templates kept for context.
    by_time = sorted(fb_rows, key=lambda r: timestamp(r['reviewed_at']))
    newest = by_time[-1]
    key = (newest['asset_id'], newest['revision'])
    merged = {}
    for r in by_time:
        if (r['asset_id'], r['revision']) == key:
            merged.update({k: v for k, v in (r.get('ratings') or {}).items() if v is not None})
    directives, locked = [], []
    for dim, score in sorted(merged.items(), key=lambda kv: kv[1]):
        if score <= 4:
            sev = 'major'
        elif score <= 6:
            sev = 'improve'
        elif score >= 9:
            locked.append({'dimension': dim, 'score': score, 'action': 'lock as control in next experiment'})
            continue
        else:
            continue
        directives.append({'dimension': dim, 'score': score, 'severity': sev, 'changes': RATING_FIXES.get(dim, [])})
    notes = ' '.join(filter(None, [newest.get('disliked'), newest.get('extra_notes'), newest.get('raw_feedback')]))
    liked = newest.get('liked')
    hints = note_hints(notes)
    if liked:
        hints += [dict(h, suggestion='Keep: ' + h['suggestion'], status='liked_trait_needs_confirmation') for h in note_hints(liked)]
    confirmed = (preferences or {}).get('confirmed', []) if isinstance(preferences, dict) else []
    return {'status': 'ok', 'source_asset': newest['asset_id'], 'source_revision': newest['revision'],
            'decision': newest.get('decision', 'pending'), 'ratings_used': merged,
            'directives': directives, 'locked_controls': locked, 'note_hints': hints,
            'confirmed_preferences': confirmed, 'template_summary': summary['templates']}


def video_diagnostics(v, m):
    d = {}
    for k in ('hold_3s_rate', 'completion_rate'):
        if m.get(k) is not None:
            d[k] = m[k]
    if m.get('average_watch_seconds') is not None and v.get('duration_seconds'):
        d['watch_fraction'] = m['average_watch_seconds'] / v['duration_seconds']
    views = m.get('views')
    if views:
        for k in ('likes', 'shares', 'saves', 'replays'):
            if m.get(k) is not None:
                d[k + '_per_view'] = m[k] / views
    return d


def audience_directives(videos, metrics, horizon=72.0, tolerance=12.0):
    if not videos or not metrics:
        return {'status': 'no_posted_statistics', 'cohorts': []}
    index, snaps, errors = verify(videos, metrics)
    if errors:
        raise ValueError('\n'.join(errors))
    cohorts = collections.defaultdict(dict)
    for m in snaps:
        v = index[m['video_id']]
        if v.get('qc_pass') is False or m.get('paid') is True:
            continue
        age = (timestamp(m['observed_at']) - timestamp(v['published_at'])).total_seconds() / 3600
        if abs(age - horizon) > tolerance:
            continue
        views = m.get('organic_views') if m.get('organic_views') is not None else (m.get('views') if v.get('organic') is not False else None)
        if views is None:
            continue
        key = (v['platform'], v['account'])
        prev = cohorts[key].get(v['asset_id'])
        if prev is None or abs(age - horizon) < prev['age_gap']:
            cohorts[key][v['asset_id']] = {'video': v, 'metrics': m, 'views': views, 'age_gap': abs(age - horizon),
                                           'diag': video_diagnostics(v, m)}
    out = []
    for (platform, account), assets in sorted(cohorts.items()):
        rows = list(assets.values())
        n = len(rows)
        conf = 'moderate/preliminary' if n >= 5 else ('preliminary/low' if n >= 3 else 'insufficient')
        base_views = med([r['views'] for r in rows])
        base_diag = {k: med([r['diag'][k] for r in rows if k in r['diag']]) for k in DIAG_KEYS}
        per_video = []
        for r in sorted(rows, key=lambda r: timestamp(r['video']['published_at'])):
            ratio = (r['views'] / base_views) if base_views else None
            signals, changes = [], []
            if n >= 3:
                dg = r['diag']
                def rel(k):
                    b = base_diag.get(k)
                    return (dg[k] / b) if (k in dg and b) else None
                hold, comp, watch = rel('hold_3s_rate'), rel('completion_rate'), rel('watch_fraction')
                shares, likes, replays = rel('shares_per_view'), rel('likes_per_view'), rel('replays_per_view')
                if hold is not None and hold < 0.85:
                    signals.append('low early hold'); changes.append('Frame-1 action, bolder first-frame contrast; test hook as the single variable')
                if (hold is None or hold >= 0.95) and ((comp is not None and comp < 0.85) or (watch is not None and watch < 0.85)):
                    signals.append('good hook, weak completion'); changes.append('Shorten 20-30%, denser beats, move payoff earlier')
                if ((comp is not None and comp >= 1.1) or (watch is not None and watch >= 1.1)) and shares is not None and shares < 0.85:
                    signals.append('watched but rarely shared'); changes.append('Stronger, more surprising twist payoff; thumbnail-worthy end state')
                if replays is not None and replays >= 1.2:
                    signals.append('strong replay'); changes.append('Keep loop structure as a locked control')
                if ratio is not None and ratio >= 1.5 and likes is not None and likes < 0.85:
                    signals.append('broad reach, weak likes'); changes.append('Improve payoff and audio; keep the hook')
                if ratio is not None and ratio <= 0.67 and ((shares is not None and shares >= 1.2) or (likes is not None and likes >= 1.2)):
                    signals.append('strong engagement, weak reach'); changes.append('Re-test concept with a stronger hook before abandoning')
            per_video.append({'video_id': r['video']['video_id'], 'asset_id': r['video']['asset_id'],
                              'template_id': r['video']['template_id'], 'category': r['video'].get('category'),
                              'views': r['views'], 'views_vs_median': round(ratio, 3) if ratio is not None else None,
                              # Shorts: public views include every replay (since 31 Mar 2025); engaged views exclude loops. Never mix them.
                              'engaged_views': r['metrics'].get('engaged_views'), 'view_definition': r['metrics'].get('view_definition'),
                              'diagnostics': {k: round(x, 5) for k, x in r['diag'].items()},
                              'signals': signals, 'suggested_changes': changes})
        cats = collections.defaultdict(list)
        for r in rows:
            if r['video'].get('category'):
                cats[r['video']['category']].append(r['views'])
        cat_summary = {c: {'n': len(x), 'median_views': med(x)} for c, x in cats.items()}
        qualified = {c: s for c, s in cat_summary.items() if s['n'] >= 3}
        lead = max(qualified, key=lambda c: qualified[c]['median_views']) if len(qualified) >= 2 else None
        out.append({'platform': platform, 'account': account, 'horizon_hours': horizon, 'n_comparable_assets': n,
                    'confidence': conf, 'median_views': base_views, 'median_diagnostics': base_diag,
                    'category_summary': cat_summary,
                    'category_lead': lead,
                    'batch_mix_advice': (f'Shift ~60% of next batch toward {lead}, keep 25% variations and 15% exploration' if lead
                                         else 'Not enough comparable posts per category; keep exploring and collect matched 72 h snapshots'),
                    'videos': per_video})
    return {'status': 'ok' if out else 'no_comparable_snapshots', 'cohorts': out}


def build(feedback=None, videos=None, metrics=None, preferences=None, horizon=72.0, tolerance=12.0):
    fb = validate_feedback(feedback or [])
    creative = creative_directives(fb, preferences)
    audience = audience_directives(videos or [], metrics or [], horizon, tolerance)
    nxt = []
    for d in creative.get('directives', [])[:4]:
        nxt.append({'source': 'rating', 'dimension': d['dimension'], 'change': d['changes'][0] if d['changes'] else None})
    for c in audience.get('cohorts', []):
        for v in c['videos'][-1:]:
            for ch in v['suggested_changes'][:2]:
                nxt.append({'source': f"stats:{c['platform']}/{c['account']}", 'video_id': v['video_id'], 'change': ch})
    return {'creative': creative, 'audience': audience, 'next_prompt_directives': nxt,
            'measurement_request': 'Send 24 h and 72 h snapshots (views, likes, shares, saves, average watch time or %, 3 s hold if available) per platform for each posted video.',
            'caution': 'Ratings are taste, statistics are audience; both are separate, observational and small-sample. Hypotheses, not guarantees. Confirm note-derived preferences with the user.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--feedback'); p.add_argument('--videos'); p.add_argument('--metrics'); p.add_argument('--preferences')
    p.add_argument('--horizon', type=float, default=72.0); p.add_argument('--tolerance', type=float, default=12.0)
    p.add_argument('--output')
    a = p.parse_args()
    try:
        prefs = None
        if a.preferences and pathlib.Path(a.preferences).exists():
            prefs = json.loads(pathlib.Path(a.preferences).read_text(encoding='utf-8'))
        result = build(load(a.feedback) if a.feedback else [], load(a.videos) if a.videos else [],
                       load(a.metrics) if a.metrics else [], prefs, a.horizon, a.tolerance)
        s = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
        if a.output:
            out = pathlib.Path(a.output); out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(out.suffix + '.tmp'); tmp.write_text(s, encoding='utf-8'); tmp.replace(out)
        print(s, end='')
    except (OSError, ValueError) as e:
        print(str(e), file=sys.stderr); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
