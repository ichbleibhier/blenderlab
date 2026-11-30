#!/usr/bin/env python3
"""Validate real JSONL performance data and produce an exploratory ranking. No external deps."""
import argparse, collections, datetime as dt, json, math, pathlib, statistics, sys
PLATFORMS={'shorts','tiktok','reels'}
SEEDS=['SOFT-01','LOOP-01','PACK-01','FLOW-01','MUSIC-01']
COUNTS=('views','organic_views','engaged_views','likes','comments','shares','saves','replays','follower_gains','followers_at_upload')
RATES=('completion_rate','hold_3s_rate')
UNBOUNDED_RATES=('replay_rate','follower_conversion_rate','engagement_rate')

def load(path):
    p=pathlib.Path(path)
    if not p.exists(): return []
    rows=[]
    for i,line in enumerate(p.read_text(encoding='utf-8').splitlines(),1):
        if not line.strip(): continue
        try:
            r=json.loads(line)
            if not isinstance(r,dict): raise ValueError('expected object')
        except (ValueError,TypeError) as e: raise ValueError(f'{p}:{i}: {e}') from e
        rows.append(r)
    return rows

def timestamp(s):
    d=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
    if d.tzinfo is None: raise ValueError('timestamp must include timezone')
    return d

def num(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def med(x): return round(statistics.median(x),5) if x else None
def verify(vs,ms):
    index={}; errors=[]; snapshots={}
    for i,v in enumerate(vs,1):
        try:
            for k in ('video_id','asset_id','platform','account','template_id','experiment_id','variant','published_at'):
                if not isinstance(v.get(k),str) or not v[k]: raise ValueError(f'missing/invalid {k}')
            if v['video_id'] in index: raise ValueError('duplicate video_id')
            if v['platform'] not in PLATFORMS: raise ValueError('platform must be shorts/tiktok/reels')
            timestamp(v['published_at'])
            if not num(v.get('duration_seconds')) or v['duration_seconds']<=0: raise ValueError('duration_seconds must be positive')
            for k in ('render_seconds','bake_seconds','retry_seconds'):
                if v.get(k) is not None and (not num(v[k]) or v[k]<0): raise ValueError(f'invalid {k}')
            for k in ('qc_pass','organic'):
                if v.get(k) is not None and not isinstance(v[k],bool): raise ValueError(f'{k} must be boolean or null')
            index[v['video_id']]=v
        except (ValueError,TypeError,AttributeError,KeyError) as e: errors.append(f'videos row {i}: {e}')
    for i,m in enumerate(ms,1):
        try:
            v=index[m['video_id']]; age=(timestamp(m['observed_at'])-timestamp(v['published_at'])).total_seconds()/3600
            if age<0: raise ValueError('observed_at before publication')
            for k in COUNTS:
                x=m.get(k)
                if x is not None and (not isinstance(x,int) or isinstance(x,bool) or x<0): raise ValueError(f'{k} must be nonnegative integer or null')
            for k in RATES:
                x=m.get(k)
                if x is not None and (not num(x) or not 0<=x<=1): raise ValueError(f'{k} must be fraction in [0,1]')
            for k in UNBOUNDED_RATES:
                x=m.get(k)
                if x is not None and (not num(x) or x<0): raise ValueError(f'invalid {k}')
            curve=m.get('audience_retention')
            if curve is not None:
                if not isinstance(curve,list): raise ValueError('audience_retention must be a list or null')
                for pt in curve:
                    if not isinstance(pt,dict) or any(not num(pt.get(k)) or pt[k]<0 for k in ('time_seconds','rate')): raise ValueError('invalid retention point')
            x=m.get('average_watch_seconds')
            if x is not None and (not num(x) or x<0): raise ValueError('invalid average_watch_seconds')
            if m.get('paid') is not None and not isinstance(m['paid'],bool): raise ValueError('paid must be boolean or null')
            if m.get('organic_views') is not None and m.get('views') is not None and m['organic_views']>m['views']: raise ValueError('organic_views exceeds views')
            key=(m['video_id'],timestamp(m['observed_at']))
            if key in snapshots and snapshots[key]!=m: raise ValueError('conflicting duplicate snapshot; correct explicitly')
            snapshots[key]=m
        except (ValueError,TypeError,AttributeError,KeyError) as e: errors.append(f'metrics row {i}: {e}')
    return index,list(snapshots.values()),errors

def rank(index,metrics,platform,account,horizon,tolerance):
    selected={}; excluded=collections.Counter()
    for m in metrics:
        v=index[m['video_id']]
        if v['platform']!=platform or v['account']!=account: continue
        age=(timestamp(m['observed_at'])-timestamp(v['published_at'])).total_seconds()/3600
        if abs(age-horizon)>tolerance: excluded['outside_horizon_snapshots']+=1; continue
        views=m.get('organic_views')
        if views is None and v.get('organic') is True and m.get('paid') is not True: views=m.get('views')
        if views is None: excluded['unknown_organic_views_snapshots']+=1; continue
        if v.get('qc_pass') is False: excluded['failed_qc_snapshots']+=1; continue
        if m.get('paid') is True and m.get('organic_views') is None: excluded['mixed_traffic_snapshots']+=1; continue
        key=(abs(age-horizon),-age)
        video=m['video_id']
        if video not in selected or key<selected[video][0]: selected[video]=(key,v,m,views,age)
    # One asset per cohort; choose chronological first published, not best-performing repost.
    assets={}
    for _,v,m,views,age in sorted(selected.values(),key=lambda r:timestamp(r[1]['published_at'])):
        if v['asset_id'] in assets: excluded['duplicate_asset_posts']+=1; continue
        assets[v['asset_id']]=(v,m,views,age)
    records=list(assets.values())
    baseline=statistics.median([math.log1p(r[2]) for r in records]) if records else None
    groups=collections.defaultdict(list)
    for r in records: groups[r[0]['template_id']].append(r)
    ranked=[]
    for template,rows in groups.items():
        rel=[math.log1p(views)-baseline for v,m,views,age in rows]
        values=[views for v,m,views,age in rows]
        # Prior of 3 neutral observations. No forecast, significance or confidence interval.
        score=sum(rel)/(len(rows)+3)
        diagnostics=collections.defaultdict(list); costs=collections.defaultdict(list)
        for v,m,views,age in rows:
            for k in RATES+UNBOUNDED_RATES:
                if m.get(k) is not None:
                    if k in UNBOUNDED_RATES:
                        definition=(m.get('metric_definitions') or {}).get(k)
                        if isinstance(definition,str) and definition: diagnostics[k+' ['+definition+']'].append(m[k])
                    else: diagnostics[k].append(m[k])
            if m.get('average_watch_seconds') is not None: diagnostics['watch_fraction'].append(m['average_watch_seconds']/v['duration_seconds'])
            for pt in m.get('audience_retention') or []:
                definition=pt.get('definition') or (m.get('metric_definitions') or {}).get('audience_retention')
                if isinstance(definition,str) and definition: diagnostics[f"retention_at_{pt['time_seconds']}s [{definition}]"].append(pt['rate'])
            denom=m.get('views')  # rate counts often encompass all traffic, not just organic
            if denom is not None and denom>0:
                for k in ('likes','comments','shares','saves','replays','follower_gains'):
                    if m.get(k) is not None: diagnostics[k+'_per_view'].append(m[k]/denom)
            if v.get('qc_pass') is True and all(v.get(k) is not None for k in ('render_seconds','bake_seconds','retry_seconds')):
                hw=v.get('hardware_id')
                if hw: costs[hw].append(sum(v[k] for k in ('render_seconds','bake_seconds','retry_seconds'))/v['duration_seconds'])
        ranked.append({'template_id':template,'n':len(rows),'median_views':med(values),'min_views':min(values),'max_views':max(values),'shrunk_log_relative_score':round(score,6),'evidence':'preliminary' if len(rows)>=3 else 'replicate; insufficient sample','diagnostics':{k:{'median':med(x),'n':len(x)} for k,x in diagnostics.items()},'cost_seconds_per_approved_second_by_hardware':{k:{'median':med(x),'n':len(x)} for k,x in costs.items()}})
    ranked.sort(key=lambda x:(-x['shrunk_log_relative_score'],x['template_id']))
    missing=[t for t in SEEDS if t not in groups]
    return {'platform':platform,'account':account,'horizon_hours':horizon,'tolerance_hours':tolerance,'comparable_unique_assets':len(records),'median_cohort_views':med([r[2] for r in records]),'excluded':dict(excluded),'ranking':ranked,'untested_seed_templates':missing,'next_action':'Test or obtain comparable analytics for untested templates before favoring a winner.' if missing else 'Replicate uncertain results and plan one-variable experiments; keep exploration and inspect quality/cost independently.','caution':'Observational ranking only; not a causal estimate or predicted views. Check post age, cohort shifts, distribution and outliers.'}

def main():
    p=argparse.ArgumentParser(description=__doc__); sp=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('validate','rank'):
        q=sp.add_parser(cmd);q.add_argument('--videos',required=True);q.add_argument('--metrics',required=True)
        if cmd=='rank':
            q.add_argument('--platform',choices=sorted(PLATFORMS),required=True);q.add_argument('--account',required=True);q.add_argument('--horizon',type=float,default=72);q.add_argument('--tolerance',type=float);q.add_argument('--output')
    a=p.parse_args()
    try:
        vs=load(a.videos);ms=load(a.metrics);index,snap,errs=verify(vs,ms)
        if errs: raise ValueError('\n'.join(errs))
        result={'valid':True,'video_records':len(index),'unique_snapshots':len(snap)}
        if a.cmd=='rank':
            tol=a.tolerance if a.tolerance is not None else {2:1,24:4,72:12,168:24}.get(a.horizon,max(1,a.horizon/6))
            if not math.isfinite(a.horizon) or a.horizon<=0 or not math.isfinite(tol) or tol<0: raise ValueError('invalid horizon/tolerance')
            result=rank(index,snap,a.platform,a.account,a.horizon,tol)
            if a.output:
                out=pathlib.Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
                tmp=out.with_suffix(out.suffix+'.tmp');tmp.write_text(json.dumps(result,indent=2)+'\n');tmp.replace(out)
        print(json.dumps(result,indent=2))
    except (ValueError,OSError) as e: print(str(e),file=sys.stderr);return 2
    return 0
if __name__=='__main__': sys.exit(main())
