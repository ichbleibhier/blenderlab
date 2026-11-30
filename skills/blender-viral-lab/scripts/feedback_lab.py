#!/usr/bin/env python3
"""Validate and summarize human creative reviews of Blender videos."""
import argparse, collections, json, pathlib, statistics, sys
from experiment_lab import load, timestamp, num, med

DIMENSIONS = ('visuals','satisfying','motion','hook','pacing','payoff','originality','audio','overall','challenge_clarity','brand_integration')
DECISIONS = {'pending','approve','revise','reject','skip'}
PREVIEWS = {'stills','motion','final','unknown'}

def validate(rows):
    seen = {}
    for i, row in enumerate(rows, 1):
        try:
            for k in ('asset_id', 'template_id', 'reviewed_at'):
                if not isinstance(row.get(k), str) or not row[k]:
                    raise ValueError(f'invalid {k}')
            r = row.get('revision')
            if not isinstance(r, int) or isinstance(r, bool) or r < 1:
                raise ValueError('revision must be a positive integer')
            time = timestamp(row['reviewed_at'])
            if row.get('decision', 'pending') not in DECISIONS:
                raise ValueError('invalid decision')
            if row.get('preview_type', 'unknown') not in PREVIEWS:
                raise ValueError('invalid preview_type')
            ratings = row.get('ratings', {})
            if not isinstance(ratings, dict):
                raise ValueError('ratings must be an object')
            for k,v in ratings.items():
                if k not in DIMENSIONS:
                    raise ValueError(f'unknown rating dimension: {k}')
                if v is not None and (not num(v) or not 1 <= v <= 10):
                    raise ValueError(f'{k} must be 1–10 or null')
                if row.get('preview_type') == 'stills' and k in ('motion','audio','pacing') and v is not None:
                    raise ValueError(f'{k} cannot be rated from stills alone')
            for k in ('liked','disliked','extra_notes','raw_feedback'):
                if row.get(k) is not None and not isinstance(row[k],str):
                    raise ValueError(f'{k} must be text or null')
            key = (row['asset_id'], r, time)
            if key in seen and row != seen[key]:
                raise ValueError('conflicting duplicate review; correct explicitly')
            seen[key] = row
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            raise ValueError(f'feedback row {i}: {e}') from e
    return list(seen.values())

def summarize(rows):
    revisions = collections.defaultdict(dict)
    for row in sorted(rows,key=lambda r:timestamp(r['reviewed_at'])):
        key = row['asset_id']
        rev = row['revision']
        old = revisions[key].get(rev,{})
        # New partial review updates supplied scores, but keeps earlier known
        # ratings unless explicitly corrected to null; keep raw records intact.
        ratings = dict(old.get('ratings',{}), **row.get('ratings',{}))
        revisions[key][rev] = {**old,**row,'ratings':ratings}
    latest = [rs[max(rs)] for rs in revisions.values()]
    groups = collections.defaultdict(list)
    for row in latest: groups[row['template_id']].append(row)
    result=[]
    for template, records in sorted(groups.items()):
        dims={}
        for key in DIMENSIONS:
            vals=[r.get('ratings',{}).get(key) for r in records]
            vals=[v for v in vals if v is not None]
            dims[key]={'median':med(vals),'n':len(vals)}
        result.append({'template_id':template,'reviewed_assets':len(records),'ratings':dims,
                       'decisions':dict(collections.Counter(r.get('decision','pending') for r in records))})
    deltas=[]
    for asset, rs in sorted(revisions.items()):
        if len(rs)<2: continue
        old,new=sorted(rs)[-2:]
        a,b=rs[old].get('ratings',{}),rs[new].get('ratings',{})
        deltas.append({'asset_id':asset,'from_revision':old,'to_revision':new,
             'rating_delta':{k:round(b[k]-a[k],4) for k in DIMENSIONS if a.get(k) is not None and b.get(k) is not None}})
    flags=[]
    for r in latest:
        low={k:v for k,v in r.get('ratings',{}).items() if v is not None and v<=6}
        decision=r.get('decision','pending')
        critical=any(k in low for k in ('visuals','satisfying','overall'))
        flags.append({'asset_id':r['asset_id'],'revision':r['revision'],'decision':decision,'low_ratings':low,
                      'revision_review_needed':decision in ('revise','reject') or critical,
                      'liked':r.get('liked'),'disliked':r.get('disliked'),'extra_notes':r.get('extra_notes')})
    return {'unique_reviews':len(rows),'reviewed_assets':len(latest),'templates':result,'revision_deltas':deltas,
            'latest_reviews':flags,'caution':'Human creative ratings only. Review raw notes and audience analytics separately. No rating implies approval or guaranteed reach.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    for name in ('validate','summarize'):
        p=sub.add_parser(name);p.add_argument('--feedback',required=True)
        if name=='summarize':p.add_argument('--output')
    args=parser.parse_args()
    try:
        rows=validate(load(args.feedback))
        data={'valid':True,'unique_reviews':len(rows)} if args.cmd=='validate' else summarize(rows)
        s=json.dumps(data,indent=2,ensure_ascii=False)+'\n'
        if getattr(args,'output',None):
            p=pathlib.Path(args.output);p.parent.mkdir(parents=True,exist_ok=True)
            temp=p.with_suffix(p.suffix+'.tmp');temp.write_text(s,encoding='utf-8');temp.replace(p)
        print(s,end='')
    except (OSError,ValueError) as e:
        print(str(e),file=sys.stderr);return 2
    return 0

if __name__=='__main__':sys.exit(main())
