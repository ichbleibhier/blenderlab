#!/usr/bin/env python3
"""V28 tests: format library, visual-tags sidecar, recommend_lab visual priors, concept engine (score / palette / beats /
precheck), loop verifier, satlib pure-math T1 builders, engaged views, reference purposes. Synthetic fixtures only."""
import unittest, sys, pathlib, json, subprocess, tempfile, hashlib, struct, zlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / 'scripts'; R = ROOT / 'references'
sys.path.insert(0, str(S)); sys.path.insert(0, str(ROOT / 'factory' / 'tools'))
import concept_lab as cl, loop_verify as lv, satlib as L
from experiment_lab import load
from recommend_lab import normalized, recommendation, visual_priors, load_visual_tags

ATLAS_SHA256 = 'ba20f3909410b0fe709d976a2f08c0e81e624f56b0741e59562dba28e4b678ce'   # V27 baseline, must never change


def png(path, w, h, fill):
    raw = b''.join(b'\x00' + bytes(fill(x, y) for x in range(w) for _ in range(3)) for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    pathlib.Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) +
                                   chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


class Evidence(unittest.TestCase):
    def test_atlas_rows_byte_identical(self):
        self.assertEqual(hashlib.sha256((R / 'atlas-evidence.jsonl').read_bytes()).hexdigest(), ATLAS_SHA256)

    def test_sidecar_parse(self):
        tags = load_visual_tags(R / 'atlas-visual-tags.jsonl')
        self.assertEqual(sorted(tags), list(range(1, 101)))
        fmt_ids = {f['format_id'] for f in json.loads((R / 'format-library.json').read_text())['formats']}
        for t in tags.values():
            for k in ('hero_material', 'hero_colour', 'background_colour', 'background_family', 'contrast_type', 'transparency',
                      'emissive', 'licensed_character', 'format_ids'):
                self.assertIn(k, t)
            self.assertTrue(set(t['format_ids']) <= fmt_ids, t['atlas_id'])
        self.assertEqual(sum(t['licensed_character'] for t in tags.values()), 13)
        self.assertTrue(tags[41]['licensed_character'])          # Pikachu overlay
        with tempfile.TemporaryDirectory() as d:
            bad = pathlib.Path(d, 'b.jsonl'); bad.write_text('{"atlas_id": "x"}\n')
            with self.assertRaises(ValueError): load_visual_tags(bad)

    def test_visual_priors_are_weak_and_never_override(self):
        atlas = load(R / 'atlas-evidence.jsonl')
        vp = visual_priors(atlas, load_visual_tags(R / 'atlas-visual-tags.jsonl'))
        self.assertIn('weak', vp['label']); self.assertIn('never overrides', vp['label'])
        self.assertTrue(vp['priority'].startswith('user instruction'))
        self.assertEqual(vp['baseline']['n'], 100); self.assertEqual(vp['licensed_character']['n_excluding_licensed'], 0)
        past = vp['background_family']['saturated pastel']
        self.assertLess(past['median_views_excluding_licensed'], past['median_views'])   # the IP inflation the atlas warns about
        rows = normalized(atlas, load(R / 'expanded-research.jsonl'), json.loads((R / 'atlas-category-map.json').read_text()))
        rec = recommendation(rows, ['shorts', 'tiktok'])
        out = json.loads(subprocess.check_output([sys.executable, str(S / 'recommend_lab.py'), '--platform', 'shorts', '--platform', 'tiktok'], text=True))
        self.assertIn('visual_priors', out['recommendation'])
        for p in ('shorts', 'tiktok'):
            self.assertEqual(out['recommendation']['recommendations'][p]['category'], rec['recommendations'][p]['category'])

    def test_engaged_views_stored_separately(self):
        with tempfile.TemporaryDirectory() as d:
            run = lambda *a: subprocess.run([sys.executable, str(S / 'lab.py'), *a], cwd=d, capture_output=True, text=True)
            self.assertEqual(run('init').returncode, 0)
            self.assertEqual(run('post', '--asset', 'X', '--platform', 'shorts', '--published', '2026-12-01T00:00:00Z', '--duration', '10').returncode, 0)
            self.assertEqual(run('stats', '--video', 'X-shorts', '--observed', '2026-12-04T00:00:00Z', '--views', '900', '--engaged-views', '400').returncode, 0)
            m = json.loads(pathlib.Path(d, 'viral_lab/metrics.jsonl').read_text().splitlines()[-1])
            self.assertEqual((m['views'], m['engaged_views']), (900, 400))
            self.assertIn('2025-03-31', m['view_definition'])
            self.assertNotEqual(run('stats', '--video', 'X-shorts', '--observed', '2026-12-04T00:00:00Z', '--engaged-views', '-1').returncode, 0)
        self.assertIn('31 Mar 2025', (R / 'platform-learning.md').read_text())


class FormatLibrary(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((R / 'format-library.json').read_text())

    def test_102_formats_complete(self):
        f = self.d['formats']; self.assertEqual(len(f), 102)
        self.assertEqual(len({x['format_id'] for x in f}), 102); self.assertEqual({x['family'] for x in f}, set(range(1, 17)))
        keys = {'traditional', 'precision', 'assembly', 'hypnotic', 'adaptation', 'hybrid', 'experimental'}
        for x in f:
            for k in ('mechanism', 'named_light', 'foley', 'loop_method', 'cost_tier', 'category_key', 'atlas_ids', 'derived_fields'):
                self.assertIn(k, x)
            self.assertTrue(x['mechanism'], x['format_id'])
            self.assertIn(x['category_key'], keys); self.assertTrue(set(x['secondary_keys']) <= keys)
            self.assertIn(x['named_light'], cl.RIGS); self.assertIn(x['cost_tier'], ('T1', 'T2', 'T3', 'T1–T2', 'T2–T3'))
            self.assertTrue(all(1 <= i <= 100 for i in x['atlas_ids']))
        self.assertGreaterEqual(sum(x['cost_tier'] == 'T1' for x in f), 50)

    def test_md_index_matches_json(self):
        md = (R / 'format-library.md').read_text()
        for x in self.d['formats']:
            self.assertIn(f"| {x['format_id']} | {x['name']} |", md)

    def test_category_keys_unchanged(self):
        cmap = json.loads((R / 'atlas-category-map.json').read_text())
        self.assertEqual(len(cmap), 100)


class ConceptEngine(unittest.TestCase):
    def cand(self, name, **over):
        s = dict.fromkeys(cl.DIMS, 4); s.update(over)
        return {'name': name, 'format_id': '5.6', 'scores': s, 'photoreal_achievability': over.pop('pa', 5) if 'pa' in over else 5}

    def test_score_pick_and_reject(self):
        a = self.cand('A', tactile_empathy=5, payoff_phone=5); b = self.cand('B'); c = self.cand('C', loop_quality=2)
        d = self.cand('D', hook_1s=5); d['photoreal_achievability'] = 2
        r = cl.score([a, b, c, d])
        self.assertEqual(r['pick'], 'A'); self.assertEqual(r['runner_up'], 'B')
        rej = {x['name'] for x in r['rows'] if x['rejected']}; self.assertEqual(rej, {'C', 'D'})
        self.assertIn('| **PICK** |', cl.score_table(r)); self.assertIn('not audience evidence', r['label'])
        with self.assertRaises(ValueError): cl.score([{'name': 'X', 'scores': {}, 'photoreal_achievability': 3}])

    def test_palette_contrast(self):
        self.assertAlmostEqual(cl.contrast_ratio((1, 1, 1), (0, 0, 0)), 21.0, places=3)
        ok = cl.palette_check('#C9A45C', '#1F6F6B'); self.assertTrue(ok['ok']); self.assertEqual(ok['carried_by'], 'hue')
        self.assertIn('rim', ok['requirement'])
        self.assertFalse(cl.palette_check('#C8CCD0', '#E8B49A')['ok'])         # chrome on peach: fails
        self.assertFalse(cl.palette_check('#E3A3A8', '#8E4F9E')['ok'])         # analogous low contrast (atlas #99 type)
        self.assertEqual(cl.palette_check('#B8693A', '#1D3557')['hue_relation'], 'complementary')
        defaults = [('#C9A45C', '#1F6F6B'), ('#D9902B', '#1E5F5D'), ('#E3A3A8', '#2F5E63'), ('#B8693A', '#1D3557'), ('#C8CCD0', '#1D3557'), ('#5E4634', '#E8B49A')]
        self.assertTrue(all(cl.palette_check(h, b)['ok'] for h, b in defaults))

    def test_contrast_measured_on_image_and_phone(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d, 'f.png'); png(p, 40, 20, lambda x, y: 230 if x < 20 else 20)
            out = subprocess.run([sys.executable, str(S / 'concept_lab.py'), 'contrast', '--image', str(p), '--hero', '0,0,20,20', '--bg', '20,0,20,20'],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stdout); self.assertGreater(json.loads(out.stdout)['luminance_ratio'], 10)
        self.assertFalse(cl.phone_check(1.6, 220)['ok']); self.assertTrue(cl.phone_check(2.0, 220)['ok'])

    def test_beats(self):
        good = [{'frame': 1, 'role': 'hook', 'phase': 'main', 'sound': 'press'}, {'frame': 30, 'role': 'beat', 'phase': 'main', 'sound': 'press'},
                {'frame': 60, 'role': 'beat', 'phase': 'slice', 'sound': 'wire'}, {'frame': 95, 'role': 'beat', 'phase': 'slice', 'sound': 'wire'},
                {'frame': 130, 'role': 'payoff', 'phase': 'reveal', 'sound': 'chime', 'hold_frames': 45},
                {'frame': 180, 'role': 'beat', 'phase': 'reveal', 'sound': 'chime'},
                {'frame': 220, 'role': 'reset', 'phase': 'reset', 'sound': 'roll'}, {'frame': 255, 'role': 'beat', 'phase': 'reset', 'sound': 'roll'}]
        r = cl.beats_check(good, 30, 270); self.assertTrue(r['ok'], r)
        bad = [b for b in good if b['frame'] not in (30, 60)]
        r = cl.beats_check(bad, 30, 270); self.assertFalse(r['checks']['change_every_1.5s'])
        late = [dict(good[0], frame=10)] + good[1:]
        self.assertFalse(cl.beats_check(late, 30, 270)['checks']['action_on_frame_1'])

    def test_brand_must_be_crafted(self):
        self.assertFalse(cl.brand_crafted('- brand: "satisfy.exe" glowing neon text floating above the tray'))
        self.assertFalse(cl.brand_crafted('- brand: "satisfy.exe" on a brass name plaque'))
        self.assertTrue(cl.brand_crafted('- brand: "satisfy.exe" engraved 0.3 mm into the brass collar, dark fill; never glow, overlay or plaque'))
        self.assertTrue(cl.brand_crafted('no brand in this prompt'))

    def test_sample_prompt_prechecks(self):
        p = ROOT / 'examples' / 'v28-sample' / 'PROMPT.md'
        r = cl.precheck(p.read_text()); self.assertTrue(r['ok'], r)
        r2 = cl.precheck(p.read_text().replace('PALETTE CHECK', 'PALETTE'))
        self.assertFalse(r2['checks']['07_palette_contrast_pass'])
        r3 = cl.precheck(p.read_text() + '\nA Minecraft character watches.')
        self.assertFalse(r3['checks']['12_original_and_honest'])


class Loops(unittest.TestCase):
    def test_loop_verify_images(self):
        with tempfile.TemporaryDirectory() as d:
            a, b, c = (pathlib.Path(d, n) for n in ('a.png', 'b.png', 'c.png'))
            png(a, 16, 8, lambda x, y: (x * 13 + y * 7) % 256); png(b, 16, 8, lambda x, y: (x * 13 + y * 7) % 256)
            png(c, 16, 8, lambda x, y: 255 - (x * 13 + y * 7) % 256)
            self.assertEqual(lv.main(['images', str(a), str(b)]), 0); self.assertEqual(lv.main(['images', str(a), str(c)]), 1)
            w, h, ch, rows = lv.read_png(a); self.assertEqual((w, h, ch), (16, 8, 3)); self.assertAlmostEqual(rows[1][3 * 2], (2 * 13 + 7) / 255)

    def test_loop_verify_pc2_and_series(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            frames = [np.array([[L.stamp_depth_profile(f, 30), 0, 0]], dtype=np.float32) for f in range(1, 32)]
            L.write_pc2(pathlib.Path(d, 'ok.pc2'), frames)
            self.assertEqual(lv.main(['pc2', str(pathlib.Path(d, 'ok.pc2')), '--frames', '30']), 0)
            self.assertEqual(lv.main(['pc2', str(pathlib.Path(d, 'ok.pc2')), '--frames', '40']), 1)   # not enough samples
            pathlib.Path(d, 's.json').write_text(json.dumps({'a': [0, 1, 0], 'b': [0, 1, 0.5]}))
            self.assertEqual(lv.main(['series', str(pathlib.Path(d, 's.json'))]), 1)

    def test_t1_builders_loop_exactly(self):
        N = 300
        for fn in (lambda f: L.pendulum_wave_angles(f, N), lambda f: [L.stamp_depth_profile(f, N)], lambda f: [L.precision_drop_z(f, N)],
                   lambda f: [L.extrusion_lengths(f, N)], lambda f: [L.polyrhythm_angle(f, N, 5) % (2 * 3.141592653589793)],
                   lambda f: L.pin_field_heights(f, N, [-0.01, 0, 0.01], [0, 0.01], lambda x, y: L.rosette_stamp(x * 2, y * 2))):
            self.assertLess(L.max_loop_error(fn, N), 1e-9)
        pts = [(0.3 * i / 20, 0, 0.12 * (1 - i / 20)) for i in range(21)]
        pos, scale = L.marble_path_positions(pts, 90, 30, lift_frames=40)
        self.assertEqual(pos[0], pos[90]); self.assertGreater(scale, 0)
        ev = L.polyrhythm_events(N, (3, 4, 5)); self.assertEqual(len(ev), 12); self.assertTrue(all(1 <= e['frame'] <= N for e in ev))
        lens = L.pendulum_lengths(N, 30, 3, 20); self.assertTrue(lens[0] > lens[1] > lens[2])
        v, f = L.extrusion_mesh([(0, 0), (1, 0), (0, 1)], 0.05, rings=2); self.assertEqual((len(v), len(f)), (9, 8))
        self.assertEqual(set(L.RIGS), set(cl.RIGS)); self.assertTrue(all(hasattr(L, fn) for fn in L.RIGS.values()))


class Structure(unittest.TestCase):
    def test_reference_purposes_and_links(self):
        for f in sorted(R.glob('*.md')):
            self.assertTrue(f.read_text().split('\n')[2].startswith('Purpose: '), f.name)
        skill = (ROOT / 'SKILL.md').read_text()
        for name in ('format-library.md', 'visual-appeal-rules.md', 'concept-engine.md', 'concept_lab.py', 'loop_verify.py', 'atlas-visual-tags.jsonl'):
            self.assertIn(name, skill)
        bad = [(f.name, l) for f in [ROOT / 'SKILL.md', *R.glob('*.md'), *(ROOT / 'examples').rglob('*.md')]
               for l in re.findall(r'\]\(([^)#:]+)\)', f.read_text()) if not (f.parent / l).exists()]
        self.assertEqual(bad, [])

    def test_lighting_and_materials_complete(self):
        light = (R / 'satisfaction-lighting.md').read_text().lower()
        for rig in cl.RIGS: self.assertIn(rig, light)
        mats = (R / 'material-assets.md').read_text().lower()
        for m in ('mirror steel', 'polished brass', 'walnut', 'clay', 'jelly', 'glass', 'honey', 'stone base'): self.assertIn(m, mats)
        gate = (R / 'photoreal-gate.md').read_text()
        self.assertIn('| 18 | Hero/background contrast', gate); self.assertIn('| 19 | Phone-size readability', gate)
        self.assertIn('Default verdict FAIL', gate)

    def test_windows_scripts_lint_clean(self):
        r = subprocess.run([sys.executable, str(S / 'lint_windows.py'), str(S), str(ROOT / 'examples'), str(ROOT / 'factory')], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
