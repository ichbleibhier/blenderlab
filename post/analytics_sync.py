"""Audience stats snapshot for the cloud design runs (runs inside post_due.py at most every 6 h).

Collects current numbers for every posted video:
  YouTube: views, likes, comments, privacy (YouTube Data API, already authorised by SETUP_POSTING step 3)
  TikTok:  views, likes, comments, shares of your recent videos (video.list scope; skipped quietly if not granted)
and writes post/state/analytics.json. publish.py copies it to the phone site as analytics.json, so the design runs
can read https://ichbleibhier.github.io/blenderlab/analytics.json. No tokens or personal data are included.
"""
import sys, json, time, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import postlib as P

OUT = P.STATE / 'analytics.json'

def caption_index():
    idx = {}
    for j in (P.ROOT / 'jobs').glob('*/job.json'):
        try: m = json.loads(j.read_text(encoding='utf-8'))
        except ValueError: continue
        cap = (m.get('caption') or m.get('title') or '').strip().lower()
        if cap: idx[cap[:40]] = m.get('id', j.parent.name)
    return idx

def run(force=False):
    if P.DRY: return
    if not force and OUT.exists() and time.time() - OUT.stat().st_mtime < 6 * 3600: return
    snap = {'generated_at': P.iso(), 'youtube': [], 'tiktok': [], 'notes': []}
    posts = P.read_jsonl(P.STATE / 'posts.jsonl')
    yt = [p for p in posts if p['platform'] == 'youtube' and p.get('video_id')]
    if yt and (P.SECRETS / 'youtube_token.json').exists():
        try:
            st = P.yt_stats(sorted({p['video_id'] for p in yt}))
            for p in yt:
                s = st.get(p['video_id'])
                if s:
                    age = (P.now() - datetime.datetime.fromisoformat(p['at'])).total_seconds() / 3600
                    snap['youtube'].append({'id': p['id'], 'posted_at': p['at'], 'slot_time': p.get('slot_time'), 'age_h': round(age, 1), **s})
        except Exception as e:
            snap['notes'].append(f'youtube stats failed: {str(e)[:120]}')
    if (P.SECRETS / 'tiktok_token.json').exists():
        try:
            idx = caption_index()
            for v in P.tt_recent_videos():
                title = (v.get('title') or '').strip().lower()
                job = next((jid for cap, jid in idx.items() if cap and cap in title), None)
                snap['tiktok'].append({'id': job, 'title': v.get('title', '')[:80], 'create_time': v.get('create_time'),
                                       'views': v.get('view_count'), 'likes': v.get('like_count'), 'comments': v.get('comment_count'),
                                       'shares': v.get('share_count')})
        except Exception as e:
            snap['notes'].append(f'tiktok stats unavailable (needs the video.list scope): {str(e)[:120]}')
    P.save_json(OUT, snap)
    P.log(f"analytics: {len(snap['youtube'])} YouTube + {len(snap['tiktok'])} TikTok videos snapshotted")

if __name__ == '__main__':
    run(force=True); print(OUT.read_text(encoding='utf-8'))
