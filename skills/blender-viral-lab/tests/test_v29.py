"""V29 tests: sound library catalogue + recipes, sound_lab search, mixer sequences / semitones / loop wrap, BS.1770
loudness meter, look-ahead limiter. Synthetic fixtures only (no audio files needed)."""
import fnmatch, json, math, pathlib, sys, unittest

HERE = pathlib.Path(__file__).resolve().parent
SK = HERE.parent
sys.path.insert(0, str(SK / 'scripts')); sys.path.insert(0, str(SK / 'factory' / 'tools'))
import audio_kit as ak          # noqa: E402
import make_audio as ma         # noqa: E402
import sound_lab as sl          # noqa: E402


def sine(freq, db, secs, sr=ak.SR):
    a = 10 ** (db / 20); n = int(secs * sr)
    return [a * math.sin(2 * math.pi * freq * i / sr) for i in range(n)]


class Catalogue(unittest.TestCase):
    def setUp(self):
        self.rows = [json.loads(l) for l in (SK / 'references' / 'sound-library.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
        self.rec = json.loads((SK / 'references' / 'sound-recipes.json').read_text(encoding='utf-8'))

    def test_large_and_licensed(self):
        self.assertGreaterEqual(len(self.rows), 900)
        for r in self.rows:
            for k in ('id', 'licence', 'author', 'harshness', 'material', 'duration_s'):
                self.assertIn(k, r)
            self.assertTrue(r['licence'].startswith('CC0') or 'free for any use' in r['licence'], r['id'])

    def test_recipes_resolve(self):
        ids = [r['id'] for r in self.rows]
        for name, rec in self.rec.items():
            for cue_name, cue in rec['cues'].items():
                if cue_name.startswith('_'): continue
                takes = cue['takes'] if isinstance(cue['takes'], list) else [cue['takes']]
                for lay in cue.get('layers', []):
                    takes += lay['takes'] if isinstance(lay['takes'], list) else [lay['takes']]
                for t in takes:
                    self.assertTrue(any(fnmatch.fnmatch(i, t[4:]) for i in ids), f'{name}.{cue_name}: {t}')

    def test_soft_recipes_are_soft(self):
        """Clay/silicone/sand main cues must only use clips that are safe on soft materials (THROW-01 lesson)."""
        by = {r['id']: r for r in self.rows}
        for name in ('clay', 'sand'):
            for cue_name in ('press', 'lift', 'slice', 'pour'):
                cue = self.rec[name]['cues'].get(cue_name)
                if not cue: continue
                takes = cue['takes'] if isinstance(cue['takes'], list) else [cue['takes']]
                hits = [by[i] for i in by for t in takes if fnmatch.fnmatch(i, t[4:])]
                self.assertTrue(hits)
                self.assertLessEqual(sum(h['harshness'] for h in hits) / len(hits), 3.5, f'{name}.{cue_name}')

    def test_search_soft_filter(self):
        res = sl.search(self.rows, 'clay squish press', soft=True, top=5)
        self.assertTrue(res)
        self.assertTrue(all(r['soft_material_ok'] for r in res))


class Mixer(unittest.TestCase):
    def test_sequence_and_loop_wrap(self):
        a = sine(440, -12, 0.2); b = sine(880, -12, 0.2)
        cues = {'hit': {'takes': [(a, a), (b, b)], 'sequence': True, 'gain_db': 0, 'pitch_var': 0, 'jitter_ms': 0}}
        ev = [{'frame': 1, 'type': 'hit', 'intensity': 1.0}, {'frame': 299.5, 'type': 'hit', 'intensity': 1.0}]
        L, R, rep = ak.mix(ev, cues, 30, 10, loop=True)
        self.assertGreater(max(abs(x) for x in L[: int(0.1 * ak.SR)]), 0.05)   # tail of the late hit wrapped to the start
        self.assertEqual([r['take'] for r in rep], ['synthetic', 'synthetic'])

    def test_semitones(self):
        a = sine(440, -12, 0.3)
        cues = {'p': {'takes': [(a, a)], 'semitones': [0, 12], 'gain_db': 0, 'pitch_var': 0, 'jitter_ms': 0}}
        ev = [{'frame': 1, 'type': 'p'}, {'frame': 60, 'type': 'p'}]
        L, R, rep = ak.mix(ev, cues, 30, 3)
        self.assertAlmostEqual(rep[1]['pitch_ratio'], 2.0, places=3)

    def test_loudness_meter_matches_bs1770(self):
        x = sine(1000, -20, 3)                      # stereo 1 kHz sine at -20 dBFS peak -> -20.0 LUFS (BS.1770)
        self.assertAlmostEqual(ma.gated_loudness(x, x), -20.0, delta=0.5)

    def test_limiter_ceiling(self):
        x = sine(200, -20, 1); x[24000] = 0.99      # one spike
        L, R, info = ma.lookahead_limit(list(x), list(x), -2.0)
        self.assertLessEqual(max(abs(v) for v in L), 10 ** (-2 / 20) + 1e-9)
        self.assertGreater(max(abs(v) for v in L[:20000]), 0.09)   # the quiet part is untouched


if __name__ == '__main__':
    unittest.main()
