#!/usr/bin/env python3
"""V24 tests: render_kit (stdlib + optional real bpy), audio_kit, lab.py flow, SKILL.md structure. Synthetic fixtures only."""
import unittest, sys, pathlib, json, subprocess, tempfile, re, wave, os
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / 'scripts'
sys.path.insert(0, str(S))
import render_kit as rk, audio_kit as ak


def run(*args, cwd):
    return subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True)


class V24(unittest.TestCase):
    def test_frame_specs(self):
        self.assertEqual(rk.parse_frames('1-10:3,90'), [1, 4, 7, 10, 90])
        self.assertEqual(rk.parse_frames('5,5,6'), [5, 6])
        with self.assertRaises(ValueError): rk.parse_frames('')

    def test_manifest_verify_detects_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            # minimal valid PNG (1x1)
            png = bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108020000009077'
                                '53de0000000c4944415408d763f8cfc000000301010018dd8db00000000049454e44ae426082')
            for f in (1, 2):
                rk.frame_path(d, f).write_bytes(png)
            m = {'frames': {str(f): {'sha256': rk.sha256(rk.frame_path(d, f)), 'fingerprint': 'x'} for f in (1, 2)}}
            rk.save_manifest(d, m)
            self.assertTrue(rk.verify(d, [1, 2], (1, 1))['ok'])
            self.assertFalse(rk.verify(d, [1, 2], (2, 2))['ok'])
            rk.frame_path(d, 2).write_bytes(png[:-6])
            v = rk.verify(d, [1, 2, 3], (1, 1))
            self.assertEqual([p[0] for p in v['problems']], [2, 3])

    def test_ffmpeg_cmd(self):
        c = rk.ffmpeg_cmd('frames', 30, 'o.mp4', 'a.wav')
        for x in ('libx264', 'yuv420p', 'aac', '-shortest', '+faststart'):
            self.assertIn(x, c)
        self.assertNotIn('aac', rk.ffmpeg_cmd('frames', 30, 'o.mp4'))

    def test_render_needs_blender(self):
        with tempfile.TemporaryDirectory() as d:
            r = run(S / 'render_kit.py', 'render', '--frames', '1-2', cwd=d)
            if 'bpy' not in sys.modules:
                self.assertEqual(r.returncode, 2); self.assertIn('inside Blender', r.stderr)

    def test_audio_placeholder_and_mix(self):
        with tempfile.TemporaryDirectory() as d:
            ev = pathlib.Path(d, 'ev.json'); ev.write_text(json.dumps(
                [{'frame': f, 'type': 'row_release', 'intensity': 0.8} for f in (3, 3.2, 3.4, 30)] + [{'frame': 60, 'type': 'settle_click'}]))
            r = run(S / 'audio_kit.py', 'placeholder', '--events', ev, '--duration', '3', '--out', 'p.wav', cwd=d)
            self.assertEqual(r.returncode, 0, r.stderr); res = json.loads(r.stdout)
            self.assertIn('PLACEHOLDER', res['kind']); self.assertLessEqual(res['stats']['peak_dbfs'], -7.9)
            with wave.open(os.path.join(d, 'p.wav')) as w:
                self.assertEqual((w.getnchannels(), w.getframerate(), w.getnframes()), (2, 48000, 144000))
            pathlib.Path(d, 'cues.json').write_text(json.dumps({'row_release': {'takes': ['p.wav'], 'max_per_100ms': 1}}))
            r = run(S / 'audio_kit.py', 'mix', '--events', ev, '--cues', 'cues.json', '--duration', '3', '--out', 'm.wav', cwd=d)
            res = json.loads(r.stdout)
            self.assertEqual(res['events_placed'], 2)  # 3 near-simultaneous thinned to 1 + frame 30; settle has no cue
            self.assertEqual(res['skipped'][0]['type'], 'settle_click')

    def test_limiter(self):
        L, R, info = ak.limit([0.0, 1.5, -2.0], [0.1, 0.2, 0.3], -8)
        self.assertLessEqual(max(map(abs, L + R)), 10 ** (-8 / 20) + 1e-9)

    def test_lab_flow(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run(S / 'lab.py', 'init', cwd=d).returncode, 0)
            prefs = json.loads(pathlib.Path(d, 'viral_lab/preferences.json').read_text())
            self.assertEqual(prefs['branding']['text'], 'satisfy.exe')
            self.assertEqual(run(S / 'lab.py', 'rate', '--asset', 'X', '--visuals', '9', '--audio', '3', cwd=d).returncode, 0)
            self.assertNotEqual(run(S / 'lab.py', 'rate', '--asset', 'X', '--visuals', '11', cwd=d).returncode, 0)
            self.assertEqual(run(S / 'lab.py', 'post', '--asset', 'X', '--platform', 'tiktok', '--published', '2026-12-01T00:00:00Z', '--duration', '10', cwd=d).returncode, 0)
            self.assertNotEqual(run(S / 'lab.py', 'stats', '--video', 'X-tiktok', '--observed', '2026-11-30T00:00:00Z', '--views', '5', cwd=d).returncode, 0)
            self.assertEqual(run(S / 'lab.py', 'stats', '--video', 'X-tiktok', '--observed', '2026-12-04T00:00:00Z', '--views', '500', cwd=d).returncode, 0)
            self.assertEqual(run(S / 'lab.py', 'prefer', '--topic', 'pacing', '--rule', 'Max 10 s', '--source', 'X', cwd=d).returncode, 0)
            st = json.loads(run(S / 'lab.py', 'status', cwd=d).stdout)
            self.assertEqual(st['next_prompt_directives'][0]['dimension'], 'audio')
            self.assertEqual(st['locked_controls'][0]['dimension'], 'visuals')

    def test_skill_md_structure(self):
        t = (ROOT / 'SKILL.md').read_text()
        desc = re.search(r'description: (.*)', t).group(1)
        self.assertLess(len(desc), 1024)
        for h in ('## A. New prompt', '## B. Production run', '## C. Feedback loop', '## D. Stats loop', '## Quality floor'):
            self.assertIn(h, t)
        for ref in sorted((ROOT / 'references').glob('*.md')):
            self.assertIn(ref.name, t, f'{ref.name} not linked from SKILL.md')
        for script in sorted(S.glob('*.py')):
            self.assertIn(script.name, t, f'{script.name} not documented')
        bad = [(f, l) for f in [ROOT / 'SKILL.md', *(ROOT / 'references').glob('*.md')]
               for l in re.findall(r'\]\(([^)#:]+)\)', f.read_text()) if not (f.parent / l).exists()]
        self.assertEqual(bad, [])

    def test_windows_scripts_lint_clean_and_catch_known_bugs(self):
        r = subprocess.run([sys.executable, str(S / 'lint_windows.py'), str(S), str(ROOT / 'examples')], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, 'bad.ps1').write_text('[void][Win.Power]::SetThreadExecutionState(0x80000001)\n$profile = "final"\nfoo && bar\n')
            pathlib.Path(d, 'bad.bat').write_bytes(b'@echo off\npause\n')
            out = subprocess.run([sys.executable, str(S / 'lint_windows.py'), d], capture_output=True, text=True).stdout
            for code in ('PS001', 'PS002', 'PS003', 'PS004', 'BAT001'):
                self.assertIn(code, out)

    def test_atlas_unchanged(self):
        self.assertEqual(len((ROOT / 'references/atlas-evidence.jsonl').read_text().strip().splitlines()), 100)


@unittest.skipUnless(os.environ.get('VLAB_BPY_PYTHON'), 'set VLAB_BPY_PYTHON to a python with bpy to run the real Blender test')
class RealBlender(unittest.TestCase):
    def test_render_resume(self):
        code = f"""
import sys,os,bpy; sys.path.insert(0,{str(S)!r}); import render_kit as rk
rk.PROFILES['final']=dict(rk.PROFILES['final'],res=(32,56),max_samples=2,min_samples=1)
bpy.ops.wm.read_factory_settings(use_empty=False); bpy.context.scene.frame_end=4
rk.main(['render','--frames','1-4','--out','f'])
os.remove('f/0002.png'); rk.main(['render','--frames','1-4','--out','f'])
"""
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([os.environ['VLAB_BPY_PYTHON'], '-c', code], cwd=d, capture_output=True, text=True, timeout=300)
            self.assertIn('3 frames verified, 1 to render', r.stdout, r.stderr[-800:])
            self.assertTrue(rk.verify(os.path.join(d, 'f'), [1, 2, 3, 4], (32, 56))['ok'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
