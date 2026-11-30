#!/usr/bin/env python3
"""Workflow/integration tests. All fabricated metrics here are clearly test fixtures, never research."""
import unittest,sys,pathlib,json,tempfile,subprocess,datetime
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from experiment_lab import load,verify
from feedback_lab import validate
from recommend_lab import normalized,recommendation,questions,CATS,duration_seconds,comparable_baseline
ATLAS=load(ROOT/'references/atlas-evidence.jsonl')
EXTRA=load(ROOT/'references/expanded-research.jsonl')
MAP=json.loads((ROOT/'references/atlas-category-map.json').read_text())
ROWS=normalized(ATLAS,EXTRA,MAP)
BASE={'platforms':['shorts','tiktok'],'concept_source':'original','environment':'local','priority':'balance','automation':'prompt_only','branding':'none'}
class Upgrade(unittest.TestCase):
    def setUp(self):self.rec=recommendation(ROWS,['shorts','tiktok','reels'])
    def test_01_honeycomb_brand(self):
        p={**BASE,'category':'traditional','concept_source':'own_idea','idea':'Honeycomb Clay Press','branding':'name','brand_name':'TEST STUDIO','brand_prominence':'subtle','renderer':'Cycles'}
        d=questions(p,self.rec);self.assertTrue(d['ready_for_prompt']);self.assertEqual(d['renderer_candidate'],'Cycles')
        self.assertEqual(d['resolved_preferences']['interaction'],'none');self.assertEqual(d['resolved_preferences']['brand_prominence'],'subtle')
    def test_02_non_blender_precision(self):
        p={**BASE,'category':'precision','interaction':'both','non_blender':True}
        d=questions(p,self.rec);self.assertTrue(d['ready_for_prompt']);self.assertIn('Three.js',d['renderer_candidate'])
        self.assertNotIn('Cycles',d['renderer_candidate'])
    def test_03_non_lego_hidden_timer(self):
        p={**BASE,'category':'assembly','interaction':'hidden_timer','concept_source':'reference','reference':'X002'}
        d=questions(p,self.rec);self.assertTrue(d['ready_for_prompt']);self.assertEqual(d['resolved_preferences']['interaction'],'hidden_timer')
    def test_04_original_no_brand(self):
        d=questions({**BASE,'category':'experimental'},self.rec)
        self.assertTrue(d['ready_for_prompt']);self.assertEqual(d['resolved_preferences']['branding'],'none')
        self.assertNotIn('brand_prominence',d['resolved_preferences'])
    def test_05_automatic_selection_real_logic_synthetic_fixture(self):
        # Fictional 72h data intentionally makes assembly outperform traditional, independent assets.
        vs=[];ms=[]
        for c,counts in [('traditional',[100,110,120]),('assembly',[1000,1100,1200])]:
            for i,v in enumerate(counts):
                id='test-'+c+str(i)
                vs.append(dict(video_id=id,asset_id=id,platform='shorts',account='test',template_id='test',experiment_id='fixture',variant='baseline',published_at='2026-11-01T00:00:00Z',duration_seconds=8,category=c,qc_pass=True,organic=True))
                ms.append(dict(video_id=id,observed_at='2026-11-04T00:00:00Z',organic_views=v,views=v,likes=None,paid=False))
        r=recommendation(ROWS,['shorts'],vs,ms,account='test')
        self.assertEqual(r['recommendations']['shorts']['category'],'assembly')
        self.assertEqual(r['recommendations']['shorts']['confidence'],'preliminary/low')
        d=questions({'delegate_all':True,'platforms':['shorts']},r)
        self.assertTrue(d['ready_for_prompt']);self.assertEqual(d['resolved_preferences']['category'],'assembly')
        self.assertEqual(d['resolved_preferences']['branding'],'none')
        self.assertIsNone(r['recommendations']['shorts']['estimated_cost'])
    def test_06_missing_statistics_no_false_confidence(self):
        self.assertEqual(len(ATLAS),100);self.assertEqual(len(ROWS),109)
        self.assertEqual(self.rec['visual_reference_count'],102);self.assertEqual(self.rec['metadata_lead_count'],7)
        p=self.rec['public_by_platform']['reels']['precision']
        self.assertEqual(p['visual_reference_n'],1)
        g=p['source_groups']['screen_recording_inspected']
        self.assertIsNone(g['views']['median']);self.assertIsNone(g['like_per_view']['median'])
        self.assertEqual(g['likes']['median'],15600)
        self.assertIn('low',self.rec['recommendations']['reels']['confidence'])
        self.assertIn('assembly',self.rec['recommendations']['reels']['alternatives'])
    def test_07_evidence_before_questions_and_gate(self):
        d=questions({},self.rec);self.assertFalse(d['ready_for_prompt'])
        self.assertEqual(d['questions'][0]['field'],'category');self.assertEqual(len(d['questions'][0]['options']),8)
        result=subprocess.check_output([sys.executable,str(ROOT/'scripts/recommend_lab.py'),'--platform','reels'],text=True)
        self.assertEqual(list(json.loads(result))[:2],['recommendation','intake'])
    def test_08_brand_missing_and_no_duplication(self):
        d=questions({**BASE,'category':'traditional','branding':'both'},self.rec)
        self.assertFalse(d['ready_for_prompt']);self.assertEqual([x['field'] for x in d['questions']],['brand_name','logo_asset','brand_prominence'])
        d=questions({**BASE,'category':'traditional','branding':'name','brand_name':'TEST','accept_defaults':True},self.rec)
        self.assertTrue(d['ready_for_prompt']);self.assertEqual(d['resolved_preferences']['brand_prominence'],'subtle')
    def test_09_explicit_cycles_and_rental_gate(self):
        d=questions({**BASE,'category':'precision','interaction':'pause','renderer':'Cycles','environment':'rented'},self.rec)
        self.assertFalse(d['ready_for_prompt']);self.assertEqual(d['renderer_candidate'],'Cycles')
        self.assertEqual(d['questions'][-1]['field'],'spend_cap')
    def test_10_backward_compatible_and_new_metrics(self):
        v=dict(video_id='x',asset_id='x',platform='shorts',account='test',template_id='old',experiment_id='e',variant='base',published_at='2026-11-01T00:00:00Z',duration_seconds=8)
        m=dict(video_id='x',observed_at='2026-11-04T00:00:00Z',views=12,likes=None,replay_rate=1.2,engagement_rate=1.2,audience_retention=[{'time_seconds':1,'rate':1.1}],followers_at_upload=100)
        self.assertFalse(verify([v],[m])[2]);self.assertTrue(verify([v],[{**m,'replay_rate':-1}])[2])
        f={'asset_id':'x','template_id':'old','revision':1,'reviewed_at':'2026-11-04T00:00:00Z','ratings':{'visuals':8,'challenge_clarity':9,'brand_integration':None}}
        self.assertEqual(len(validate([f])),1)
    def test_11_duration_and_public_baseline(self):
        self.assertEqual(duration_seconds('10 sec'),10)
        self.assertEqual(duration_seconds('0:24 (24 s)'),24)
        self.assertEqual(sum(duration_seconds(r.get('duration')) is not None for r in ATLAS),100)
        row={'platform':'shorts','creator':'TEST','metrics':{'views':200},'observed_age_hours':72,'view_definition':'organic','account_baseline':{'platform':'shorts','creator':'TEST','median_views':100,'n':5,'horizon_hours':72,'tolerance_hours':12,'metric_definition':'organic','source':'synthetic fixture'}}
        self.assertEqual(comparable_baseline(row)['ratio_to_typical'],2)
        self.assertIsNone(comparable_baseline({**row,'observed_age_hours':240}))
        self.assertIsNone(comparable_baseline({**row,'view_definition':'total'}))
    def test_12_scenario_prompt_contract(self):
        txt=(ROOT/'tests/scenario-prompts.md').read_text()
        for h in ['SCENARIO 1','SCENARIO 2','SCENARIO 3','SCENARIO 4','SCENARIO 5']:
            self.assertIn(h,txt)
        for segment in txt.split('## SCENARIO ')[1:]:
            for field in ('Decisions:','OBJECTIVE','VISUAL DESIGN','TIMELINE','TECHNICAL PLAN','QUALITY','DELIVERY','DEFINITION OF DONE','Cost:'):
                self.assertIn(field,segment)
if __name__=='__main__':unittest.main(verbosity=2)
