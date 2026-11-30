#!/usr/bin/env python3
"""Tests for adapt_lab.py, pc_preflight.py and the enhanced prompt contract. Fixtures are synthetic, never research."""
import unittest, sys, pathlib, json, subprocess, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from adapt_lab import build, note_hints


def vid(i, cat, views, hold=None, comp=None, shares=None, plat='tiktok'):
    v = dict(video_id=f'v{i}', asset_id=f'a{i}', platform=plat, account='main', template_id=f't{i}', experiment_id='fx',
             variant='base', published_at='2026-11-01T00:00:00Z', duration_seconds=10, category=cat, qc_pass=True, organic=True)
    m = dict(video_id=f'v{i}', observed_at='2026-11-04T00:00:00Z', views=views, organic_views=views, likes=views // 50,
             shares=shares if shares is not None else views // 200, hold_3s_rate=hold, completion_rate=comp, paid=False)
    return v, m


class Enhancements(unittest.TestCase):
    def test_empty_inputs_valid(self):
        r = build()
        self.assertEqual(r['creative']['status'], 'no_ratings')
        self.assertEqual(r['audience']['status'], 'no_posted_statistics')
        self.assertEqual(r['next_prompt_directives'], [])

    def test_ratings_to_directives_and_locks(self):
        fb = [{'asset_id': 'STRATA-01', 'template_id': 'strata', 'revision': 1, 'reviewed_at': '2026-11-30T10:00:00Z',
               'preview_type': 'final', 'decision': 'revise',
               'ratings': {'visuals': 9, 'satisfying': 5, 'audio': 3, 'hook': 8},
               'disliked': 'the zoom at the end and harsh sound', 'liked': 'suction pops'}]
        r = build(feedback=fb)
        c = r['creative']
        dims = [d['dimension'] for d in c['directives']]
        self.assertEqual(dims[0], 'audio')  # lowest first
        self.assertIn('satisfying', dims)
        self.assertNotIn('hook', dims)
        self.assertEqual(c['locked_controls'][0]['dimension'], 'visuals')
        topics = {h['topic'] for h in c['note_hints']}
        self.assertIn('camera', topics); self.assertIn('audio', topics)
        self.assertTrue(all('confirm' in h['status'] for h in c['note_hints']))

    def test_stats_insufficient_sample_no_signals(self):
        vs, ms = zip(*[vid(1, 'traditional', 1000, hold=0.3), vid(2, 'traditional', 2000, hold=0.6)])
        r = build(videos=list(vs), metrics=list(ms))
        co = r['audience']['cohorts'][0]
        self.assertEqual(co['confidence'], 'insufficient')
        self.assertTrue(all(not v['signals'] for v in co['videos']))
        self.assertIsNone(co['category_lead'])

    def test_stats_signals_and_category_lead(self):
        rows = [vid(1, 'traditional', 5000, 0.6, 0.30), vid(2, 'traditional', 6000, 0.6, 0.30), vid(3, 'traditional', 7000, 0.6, 0.30),
                vid(4, 'hypnotic', 1000, 0.6, 0.30), vid(5, 'hypnotic', 1100, 0.6, 0.30), vid(6, 'hypnotic', 900, 0.3, 0.30)]
        vs, ms = zip(*rows)
        r = build(videos=list(vs), metrics=list(ms))
        co = r['audience']['cohorts'][0]
        self.assertEqual(co['n_comparable_assets'], 6)
        self.assertEqual(co['category_lead'], 'traditional')
        last = [v for v in co['videos'] if v['video_id'] == 'v6'][0]
        self.assertIn('low early hold', last['signals'])

    def test_platforms_not_pooled(self):
        rows = [vid(1, 'traditional', 100, plat='tiktok'), vid(2, 'traditional', 100, plat='shorts')]
        vs, ms = zip(*rows)
        r = build(videos=list(vs), metrics=list(ms))
        self.assertEqual(len(r['audience']['cohorts']), 2)

    def test_wrong_age_excluded(self):
        v, m = vid(1, 'traditional', 100)
        m['observed_at'] = '2026-11-10T00:00:00Z'
        r = build(videos=[v], metrics=[m])
        self.assertEqual(r['audience']['status'], 'no_comparable_snapshots')

    def test_note_hints(self):
        self.assertEqual(note_hints(None), [])
        self.assertTrue(any(h['topic'] == 'realism' for h in note_hints('looks fake and plastic')))

    def test_cli_and_preflight_syntax(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / 'a.json'
            subprocess.check_call([sys.executable, str(ROOT / 'scripts/adapt_lab.py'), '--output', str(out)], stdout=subprocess.DEVNULL)
            self.assertIn('next_prompt_directives', json.loads(out.read_text()))
            # Preflight must run anywhere and report honestly (no Blender in CI = ready False, exit 1).
            prof = pathlib.Path(d) / 'm.json'
            code = subprocess.call([sys.executable, str(ROOT / 'scripts/pc_preflight.py'), '--output', str(prof), '--skip-blender-devices'],
                                   stdout=subprocess.DEVNULL, cwd=d)
            data = json.loads(prof.read_text())
            self.assertIn('warnings', data); self.assertEqual(code == 0, data['ready'])

    def test_forge_has_environment_section_and_new_refs_linked(self):
        forge = (ROOT / 'references/production-prompt-forge.md').read_text()
        self.assertIn('0. **ENVIRONMENT**', forge)
        skill = (ROOT / 'SKILL.md').read_text()
        for ref in ('local-pc-runbook.md', 'prompt-craft-masterclass.md', 'adaptive-learning-loop.md', 'adapt_lab.py', 'pc_preflight.py'):
            self.assertIn(ref, skill)
            self.assertTrue(any((ROOT / sub / ref).exists() for sub in ('references', 'scripts')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
