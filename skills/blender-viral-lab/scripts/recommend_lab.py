#!/usr/bin/env python3
"""Evidence-first category planning; standard library, no live analytics or rendering."""
import argparse, collections, json, pathlib, statistics, re, sys, math
from experiment_lab import load, verify, rank, timestamp
from feedback_lab import validate as validate_feedback, summarize as summarize_feedback
ROOT=pathlib.Path(__file__).resolve().parents[1]
CATS=('traditional','precision','assembly','hypnotic','adaptation','hybrid','experimental')
PLATFORMS=('shorts','tiktok','reels')
LABELS=dict(zip(CATS,('Traditional satisfying','Interactive precision','Interactive assembly','Hypnotic/mathematical','2D-to-3D adaptation','Hybrid','Original experimental')))
CONCEPTS={
 'traditional':('Satin clay emboss / physical tactile reveal','Visible continuous contact and material payoff','medium'),
 'precision':('Ceramic bead and brass alignment instrument','Clear target, repeated timing opportunities','low–medium'),
 'assembly':('Original ceramic espresso brewer with precise fit','Progressive silhouette, tactile snaps, optional hidden timer','medium'),
 'hypnotic':('Interlocking glazed rings with periodic synchronization','Repeatable analytic motion, clear loop','low–medium'),
 'adaptation':('2D timing motif reimagined as an original sculptural mechanism','Clear abstract motion, premium depth','medium'),
 'hybrid':('Precision-fit sculpture with optional final-alignment challenge','Satisfaction plus optional participation','medium'),
 'experimental':('Original kinetic material experiment with unexpected reveal','Novelty and exploration','unknown until concept')}
def parse_count(s):
    if isinstance(s,int) and not isinstance(s,bool) and s>=0:return s
    if not isinstance(s,str):return None
    m=re.fullmatch(r'(\d+(?:\.\d+)?)([KMB])?',s.strip().replace(',',''),re.I)
    if not m:return None
    return int(float(m[1])*{'K':1000,'M':1000000,'B':1000000000,None:1}[m[2].upper() if m[2] else None])
def median(v):return statistics.median(v) if v else None
def stat(xs):return {'n':len(xs),'median':median(xs),'min':min(xs) if xs else None,'max':max(xs) if xs else None}
def duration_seconds(raw):
    if isinstance(raw,(int,float)) and not isinstance(raw,bool) and raw>0:return raw
    if not isinstance(raw,str):return None
    m=re.search(r'\b(\d+(?:\.\d+)?)\s*(?:s(?:ec(?:onds?)?)?)\b',raw,re.I)
    if m:return float(m[1])
    m=re.search(r'(\d+):(\d{2})',raw)
    return 60*int(m[1])+int(m[2]) if m else None
def comparable_baseline(x):
    b=x.get('account_baseline')
    if not isinstance(b,dict):return None
    views=parse_count(x.get('metrics',{}).get('views'))
    median=b.get('median_views');n=b.get('n');age=x.get('observed_age_hours')
    h=b.get('horizon_hours');tol=b.get('tolerance_hours')
    numeric=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
    if views is None or not all(numeric(v) for v in (median,n,age,h,tol)) or median<=0 or n<3 or tol<0 or abs(age-h)>tol:return None
    if b.get('platform')!=x.get('platform') or b.get('creator')!=x.get('creator') or not b.get('source') or b.get('metric_definition')!=x.get('view_definition') or not b.get('metric_definition'):return None
    return {'ratio_to_typical':views/median,'baseline_n':n,'horizon_hours':h,'source':b['source']}
def canonical(url):
    if not url:return None
    m=re.search(r'(?:youtube\.com/(?:shorts/|watch\?v=)|youtu\.be/)([\w-]+)',url)
    if m:return 'youtube:'+m[1]
    return url.split('?')[0].rstrip('/')
def normalized(atlas,extra,catmap):
    out=[];seen=set()
    for a in atlas:
        ident='A'+str(a['atlas_id']);p={'YouTube Shorts':'shorts','TikTok':'tiktok','Instagram Reels':'reels'}.get(a['platform'])
        r={'id':ident,'platform':p,'category':catmap[str(a['atlas_id'])],'creator':a.get('creator'),'url':a.get('source_url'),'scope':'atlas_visual_summary','metric_label':a['metric_label'],'metric_source':a.get('metric_source'),'views':parse_count(a.get('views_reported')),'likes':parse_count(a.get('likes_reported')),'scriptability':a.get('scriptability_heuristic'),'duration_seconds':duration_seconds(a.get('duration')),'published':a.get('posted'),'observed_on':'2026-11-26','hook_or_audio_hypothesis':a.get('hook_or_audio_hypothesis'),'visual_summary':a.get('observed_visuals'),'baseline':None}
        out.append(r);seen.add(ident);seen.add(canonical(r['url']))
    for x in extra:
        if x['id'] in seen or (x.get('url') and canonical(x['url']) in seen):continue
        if x.get('category') not in CATS or x.get('platform') not in PLATFORMS:raise ValueError('Invalid extra category/platform: '+x['id'])
        seen.add(x['id']);seen.add(canonical(x.get('url')))
        metrics=x.get('metrics',{})
        r={'id':x['id'],'platform':x['platform'],'category':x['category'],'creator':x.get('creator'),'url':x.get('url'),'scope':x['evidence_scope'],'metric_label':x['evidence_scope'],'metric_source':x.get('metric_source'),'views':parse_count(metrics.get('views')),'likes':parse_count(metrics.get('likes')),'metrics':metrics,'scriptability':None,'duration_seconds':duration_seconds(x.get('duration_seconds')),'published':x.get('published_date'),'observed_on':x.get('observed_on'),'baseline':comparable_baseline(x),'analysis':x.get('analysis')}
        out.append(r)
    return out
def public_summary(rows,platform):
    res={}
    for c in CATS:
        rr=[r for r in rows if r['platform']==platform and r['category']==c]
        observed=[r for r in rr if r['scope']!='indexed_metadata_only'];groups={}
        for lab in sorted(set(r['metric_label'] for r in observed)):
            g=[r for r in observed if r['metric_label']==lab]
            groups[lab]={'n':len(g),'views':stat([r['views'] for r in g if r['views'] is not None]),'likes':stat([r['likes'] for r in g if r['likes'] is not None]),'like_per_view':stat([r['likes']/r['views'] for r in g if r['likes'] is not None and r['views'] is not None and r['views']>0])}
        res[c]={'visual_reference_n':len(observed),'unique_creators':len({r['creator'] for r in observed if r.get('creator')}),'metadata_leads_n':len(rr)-len(observed),'source_groups':groups,'reference_ids':[r['id'] for r in observed],'metadata_lead_ids':[r['id'] for r in rr if r['scope']=='indexed_metadata_only'],'screen_observations':[{'id':r['id'],'metrics':r['metrics'],'source':r['metric_source']} for r in observed if r['scope']=='screen_recording_inspected'],'scriptability_heuristic':stat([r['scriptability'] for r in observed if r['scriptability'] is not None]),'duration_seconds':stat([r['duration_seconds'] for r in observed if r.get('duration_seconds') is not None]),'comparable_account_baselines':[{'id':r['id'],**r['baseline']} for r in observed if r.get('baseline')]}
    return res
def own_cohorts(videos,metrics,platforms,horizon=72,tolerance=12):
    idx,ms,errors=verify(videos,metrics)
    if errors:raise ValueError('\n'.join(errors))
    result={}
    for p in platforms:
        accounts=sorted({v['account'] for v in videos if v['platform']==p})
        result[p]={}
        for a in accounts:
            # Preserve old records: uncategorized is explicitly unknown, not traditional.
            grouped={k:{**v,'template_id':v.get('category') if v.get('category') in CATS else 'unknown'} for k,v in idx.items()}
            report=rank(grouped,ms,p,a,horizon,tolerance)
            report.pop('untested_seed_templates',None);report.pop('next_action',None)
            report['untested_categories']=[c for c in CATS if not any(r['template_id']==c for r in report['ranking'])]
            report['next_action']='Replicate comparable categories; keep exploration.'
            # Same cohort comparator for individual creative features, excluding missing labels from group comparison.
            features={}
            for key in ('hook','aesthetic','challenge_type','audio_type','loop_quality','rendering_technology','branding_mode','duration_band','posting_slot'):
                gs={k:{**v,'template_id':str(v.get(key) or 'unknown')} for k,v in idx.items()}
                if key=='duration_band':
                    for v in gs.values():
                        d=v['duration_seconds'];v['template_id']='<=10s' if d<=10 else '10–20s' if d<=20 else '>20s'
                fr=rank(gs,ms,p,a,horizon,tolerance)
                features[key]=[r for r in fr['ranking'] if r['template_id']!='unknown']
            report['feature_groups']=features
            result[p][a]=report
    return result
def recommendation(rows,platforms,videos=(),metrics=(),feedback=(),account=None,horizon=72,tolerance=12):
    public={p:public_summary(rows,p) for p in platforms}
    own=own_cohorts(videos,metrics,platforms,horizon,tolerance)
    fr=summarize_feedback(validate_feedback(list(feedback))) if feedback else None
    recommendations={}
    for p in platforms:
        choices=public[p]
        # Selected historical corpus: breadth supports a provisional test, not superiority by raw views.
        ordered=sorted(CATS,key=lambda c:(-choices[c]['visual_reference_n'],-choices[c]['unique_creators'],CATS.index(c)))
        best=ordered[0] if choices[ordered[0]]['visual_reference_n'] else 'hypnotic'
        conf='low/provisional'; basis='observed-reference coverage and feasible original baseline; not a raw-view ranking'
        relevant=None;accounts=own[p]
        if account and account in accounts: relevant=accounts[account]
        elif len(accounts)==1:relevant=next(iter(accounts.values()))
        if relevant:
            comparable=[r for r in relevant['ranking'] if r['template_id'] in CATS and r['n']>=3]
            if len(comparable)>=2:
                best=comparable[0]['template_id'];conf='preliminary/moderate' if min(r['n'] for r in comparable)>=5 else 'preliminary/low'
                basis='same-account organic views at matched horizon, shrinkage; observational, not causal'
        title,strength,complexity=CONCEPTS[best]
        alt=[c for c in ordered if c!=best and choices[c]['visual_reference_n']][:2]
        if len(alt)<2:alt+=(['precision','assembly','hypnotic','experimental'][i] for i in range(4) if ['precision','assembly','hypnotic','experimental'][i]!=best and ['precision','assembly','hypnotic','experimental'][i] not in alt)
        recommendations[p]={'category':best,'recommended_concept':title,'strengths':strength,'production_complexity':complexity,'prior_measured_cost_per_approved_second': next((r['cost_seconds_per_approved_second_by_hardware'] for r in relevant['ranking'] if r['template_id']==best),{}) if relevant else {},'estimated_cost':None,'cost_note':'unknown until route/hardware and native benchmark; compare AI, compute and elapsed separately','confidence':conf,'basis':basis,'support':choices[best],'account_cohort':relevant,'alternatives':list(alt)[:2],'limitations':'Selected historic atlas, incomplete public statistics, unequal ages, missing creator baselines; no retention/replay inferred from public counters. No view forecast.'}
    return {'recommendations':recommendations,'public_by_platform':public,'authorized_or_user_cohorts':own,'creative_feedback_separate':fr,'project_creative_reviews_by_category':{c:{'n':sum(f.get('category')==c for f in feedback),'notes':'review raw ratings and explicit preferences; not audience metrics'} for c in CATS},'reference_count':len(rows),'visual_reference_count':sum(r['scope']!='indexed_metadata_only' for r in rows),'metadata_lead_count':sum(r['scope']=='indexed_metadata_only' for r in rows),'caution':'Do not pool platform counts, use private data without permission, or infer causal effects. Feature groups are descriptive and missing values stay null.'}
VISUAL_TRAITS=('glossy','transparency','emissive','wood','marble_base','rainbow')
def load_visual_tags(path):
    """Sidecar of descriptive visual tags per atlas_id (atlas-visual-tags.jsonl). The 100 atlas rows stay untouched."""
    rows={}
    for line in pathlib.Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip():
            r=json.loads(line)
            if not isinstance(r.get('atlas_id'),int) or not isinstance(r.get('licensed_character'),bool):raise ValueError('bad visual tag row: '+line[:80])
            rows[r['atlas_id']]=r
    return rows
def visual_priors(atlas,tags):
    """WEAK, DESCRIPTIVE priors from the selected viral sample. Lifetime views at unequal ages; traits overlap; licensed-character
    videos are reported separately because their reach is inflated by the characters. Never overrides the user's ratings or real post stats."""
    views={a['atlas_id']:parse_count(a.get('views_reported')) for a in atlas}
    ids=[i for i in views if i in tags and views[i] is not None]
    def group(sel):
        allv=[views[i] for i in ids if sel(tags[i])];clean=[views[i] for i in ids if sel(tags[i]) and not tags[i]['licensed_character']]
        return {'n':len(allv),'median_views':median(allv),'n_excluding_licensed':len(clean),'median_views_excluding_licensed':median(clean)}
    traits={t:group(lambda r,t=t:r.get(t) is True) for t in VISUAL_TRAITS}
    by=lambda field:{v:group(lambda r,v=v:r.get(field)==v) for v in sorted({tags[i].get(field) for i in ids}) if v not in (None,'unspecified','unknown')}
    return {'label':'weak descriptive prior: selected viral sample, lifetime counts at unequal ages, overlapping traits; not causal, never overrides ratings or own stats',
            'priority':'user instruction > quality floor > user ratings > own post stats > these priors',
            'baseline':group(lambda r:True),'licensed_character':group(lambda r:r['licensed_character']),'traits':traits,
            'background_family':by('background_family'),'contrast_type':by('contrast_type'),'hero_material':by('hero_material')}
def questions(prefs,rec):
    p=dict(prefs);delegate=p.get('delegate_all') is True
    ps=p.get('platforms')
    if delegate:
        if not ps:p['platforms']=['undecided']
        p.setdefault('category','auto');p.setdefault('concept_source','delegate');p.setdefault('branding','none');p.setdefault('environment','undecided');p.setdefault('priority','balance');p.setdefault('automation','prompt_only')
    q=[]
    for key,opts in {'category':CATS+('auto',),'concept_source':('own_idea','reference','original','delegate'),'interaction':('none','pause','hidden_timer','count_predict','browser','both'),'branding':('name','logo','both','none'),'brand_prominence':('subtle','balanced','prominent'),'environment':('local','hosted','hybrid','rented','undecided'),'priority':('max_quality','balance','max_efficiency'),'automation':('full','assisted','prompt_only')}.items():
        if p.get(key) is not None and p[key] not in opts:raise ValueError('invalid '+key)
    if ps is not None and (not isinstance(ps,list) or not ps or any(x not in PLATFORMS+('undecided',) for x in ps)):raise ValueError('platforms must be list of actual platforms or undecided')
    def ask(key,options):
        if p.get(key) is None:q.append({'field':key,'options':options})
    ask('category',list(CATS)+['auto'])
    if p.get('category')=='auto':
        # No pooling; prefer named primary platform, otherwise use a single clearly labeled platform prior.
        target=(p.get('platforms') or ['shorts'])[0];target=target if target in rec['recommendations'] else 'shorts' if 'shorts' in rec['recommendations'] else next(iter(rec['recommendations']))
        p['category']=rec['recommendations'][target]['category'];p['auto_basis_platform']=target
    ask('concept_source',['own_idea','reference','original','delegate'])
    if p.get('concept_source')=='own_idea' and not p.get('idea'):q.append({'field':'idea','options':[]})
    if p.get('concept_source')=='reference' and not p.get('reference'):q.append({'field':'reference','options':[]})
    ask('platforms',list(PLATFORMS)+['multiple','undecided'])
    if p.get('category') in ('precision','assembly','adaptation','hybrid'):
        if delegate:p.setdefault('interaction','pause' if p['category']=='precision' else 'none')
        ask('interaction',['none','pause','hidden_timer','count_predict','browser','both'])
    else:p.setdefault('interaction','none')
    ask('branding',['name','logo','both','none'])
    if p.get('branding') in ('name','both') and not p.get('brand_name'):q.append({'field':'brand_name','options':[]})
    if p.get('branding') in ('logo','both') and not p.get('logo_asset'):q.append({'field':'logo_asset','options':[]})
    if p.get('branding') in ('name','logo','both'):
        if delegate or p.get('accept_defaults'):p.setdefault('brand_prominence','subtle')
        if not p.get('brand_prominence'):q.append({'field':'brand_prominence','options':['subtle','balanced','prominent'],'default':'subtle'})
    else:p.pop('brand_prominence',None)
    ask('environment',['local','hosted','hybrid','rented','undecided'])
    ask('priority',['max_quality','balance','max_efficiency'])
    ask('automation',['full','assisted','prompt_only'])
    if p.get('environment')=='rented' and (p.get('spend_cap') is None or p['spend_cap']<=0):q.append({'field':'spend_cap','options':[]})
    p.setdefault('quality_tier','High')
    # Explicit engine instruction wins. Non-Blender is provisional until reference captures pass.
    if p.get('renderer'):renderer=p['renderer']
    elif p.get('interaction') in ('browser','both') or p.get('non_blender') is True:renderer='Three.js/WebGL or WebGPU with physically based quality validation'
    else:renderer='Cycles' if p.get('category') in ('traditional','assembly','hybrid') else 'Compare Cycles and Three.js/WebGL/WebGPU on actual quality'
    return {'questions':q,'resolved_preferences':p,'ready_for_prompt':not q,'renderer_candidate':renderer,'renderer_note':'Candidate; verify actual runtime and native visual quality. Explicit Cycles constraint remains binding. No purchase or publication implied.'}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--atlas',default=str(ROOT/'references/atlas-evidence.jsonl'));ap.add_argument('--extra',default=str(ROOT/'references/expanded-research.jsonl'));ap.add_argument('--project-extra');ap.add_argument('--category-map',default=str(ROOT/'references/atlas-category-map.json'));ap.add_argument('--visual-tags',default=str(ROOT/'references/atlas-visual-tags.jsonl'))
    ap.add_argument('--videos');ap.add_argument('--metrics');ap.add_argument('--feedback');ap.add_argument('--preferences');ap.add_argument('--account');ap.add_argument('--platform',choices=PLATFORMS,action='append');ap.add_argument('--output')
    a=ap.parse_args()
    try:
        p=json.loads(pathlib.Path(a.preferences).read_text()) if a.preferences else {}
        platforms=a.platform or [v for v in p.get('platforms',[]) if v in PLATFORMS] or list(PLATFORMS)
        atlas=load(a.atlas)
        rows=normalized(atlas,load(a.extra)+(load(a.project_extra) if a.project_extra else []),json.loads(pathlib.Path(a.category_map).read_text()))
        rec=recommendation(rows,platforms,load(a.videos) if a.videos else [],load(a.metrics) if a.metrics else [],load(a.feedback) if a.feedback else [],a.account)
        if a.visual_tags and pathlib.Path(a.visual_tags).exists():rec['visual_priors']=visual_priors(atlas,load_visual_tags(a.visual_tags))
        # Recommendation deliberately serialized BEFORE category-related questions.
        data={'recommendation':rec,'intake':questions(p,rec)}
        output=json.dumps(data,indent=2,ensure_ascii=False)+'\n'
        if a.output:
            out=pathlib.Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(output,encoding='utf-8')
        print(output,end='')
    except (OSError,ValueError,KeyError,TypeError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=='__main__':sys.exit(main())
