"""Posting scheduler. Windows Task Scheduler runs this every 15 minutes (set up by SETUP_POSTING.bat).

Each run:
 1. git pull, then read reviews/*.json: every APPROVED video joins the queue (rejected ones never post).
 2. For each platform and each daily slot whose time has passed today and has no post yet, post the next queued video:
       YouTube Shorts: full upload (title, description, hashtags, #Shorts, 'altered or synthetic content' flag).
       TikTok: upload to your TikTok inbox as a draft; you open TikTok, paste the caption, Post.
 3. Collect view stats at ~24 h and ~72 h after each YouTube post (and recent TikTok stats when available).
 4. Smart timing: each slot alternates between its current time and a trial time 1 h away. Once both have 4 posts
    with 72 h views, the better one is kept (>=15 % better, otherwise keep current) and a new trial starts on the other side.
Never posts more than posts_per_day per platform per day. Every action is logged to post/state/posting.log.
"""
import sys, json, os, subprocess, pathlib, datetime, statistics
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import postlib as P

def pull():
    if P.DRY: return
    subprocess.run(['git', '-C', str(P.ROOT), 'pull', '-q', '--ff-only', 'origin', 'main'], capture_output=True)

def approved():
    out = []
    for f in sorted((P.ROOT / 'reviews').glob('*.json')):
        try: r = json.loads(f.read_text(encoding='utf-8'))
        except ValueError: continue
        if r.get('decision') == 'approve' and (P.OUTPUT / r['id'] / f"{r['id']}.mp4").exists():
            out.append(r)
    out.sort(key=lambda r: r.get('at', ''))
    return out

def hm(s):
    h, m = s.split(':'); return int(h) * 60 + int(m)

def fmt(mins):
    mins %= 1440; return f'{mins // 60:02d}:{mins % 60:02d}'

def ai_label(job):
    f = P.ROOT / 'reviews' / f'{job}.json'
    try: return json.loads(f.read_text(encoding='utf-8')).get('ai_label', True) is not False
    except (OSError, ValueError): return True

def caption_for(job, platform):
    meta_p = P.ROOT / 'jobs' / job / 'job.json'
    meta = json.loads(meta_p.read_text()) if meta_p.exists() else {}
    tags = meta.get('hashtags', ['#satisfying'])
    title = (meta.get('caption') or meta.get('title') or job).strip()
    disc = P.schedule().get('disclosure', '') if ai_label(job) else ''
    if platform == 'youtube':
        return f'{title} #Shorts', f"{title}\n\n{' '.join(tags)} #Shorts" + (f"\n\n{disc}" if disc else ''), [t.lstrip('#') for t in tags] + ['Shorts']
    return title, f"{title} {' '.join(tags)}" + (f"\n{disc}" if disc else ''), []

TT_OK = ('SEND_TO_USER_INBOX', 'PUBLISH_COMPLETE')
TT_PENDING_LIMIT_HINT = ('TikTok only allows a few unposted drafts in your inbox per 24 h. Open TikTok -> Inbox, post (or delete) '
                         'the waiting drafts; the missing videos are re-sent automatically at the next slots.')

def tiktok_state(posts):
    """Latest known status per TikTok upload, and the set of jobs that are really in TikTok (or still processing)."""
    last = {}
    for p in posts:
        if p['platform'] != 'tiktok': continue
        last[(p['id'], p.get('video_id'))] = p
    delivered = {jid for (jid, _), p in last.items() if p.get('status') != 'failed'}
    return last, delivered

def notify(title, msg):
    try:
        if (P.SECRETS / 'ntfy_topic.txt').exists() and not P.DRY:
            P.http('POST', f"https://ntfy.sh/{(P.SECRETS / 'ntfy_topic.txt').read_text().strip()}", msg, {'Title': title, 'Tags': 'iphone'})
    except Exception:
        pass

def reconcile_tiktok(now=None):
    """Re-check every TikTok upload that was never confirmed in the inbox. FAILED, or still not confirmed 6 h later,
    is marked failed so the video goes back in the queue and is re-sent at the next TikTok slot (max 3 tries per video).
    Before this, an upload still 'processing' after the 1-minute check was counted as posted forever, even when TikTok
    later dropped it: that is how videos went missing."""
    if P.DRY or not (P.SECRETS / 'tiktok_token.json').exists(): return
    now = now or P.now()
    posts = P.read_jsonl(P.STATE / 'posts.jsonl')
    last, _ = tiktok_state(posts)
    for (jid, vid), p in last.items():
        if p.get('status') in TT_OK or p.get('status') == 'failed' or not vid: continue
        if p.get('status') is None: continue        # uploads from before status tracking: they reached the inbox, never re-send
        try:
            st_, r_ = P.tt_status(vid)
        except Exception as e:
            P.log(f'tiktok: status check for {jid} failed ({e}); will retry'); continue
        d_ = (r_ or {}).get('data') or {}; stat = d_.get('status')
        age_h = (now - datetime.datetime.fromisoformat(p['at'])).total_seconds() / 3600 if p.get('at') else 99
        base = {'platform': 'tiktok', 'id': jid, 'video_id': vid, 'slot_index': -2, 'slot_time': 'reconcile', 'trial': False,
                'date': '', 'at': P.iso(now)}
        if stat in TT_OK:
            P.append_jsonl(P.STATE / 'posts.jsonl', {**base, 'status': stat})
            P.log(f'tiktok: {jid} confirmed in your TikTok inbox ({stat})')
        elif stat == 'FAILED' or (age_h > 6 and stat not in (None,) and stat != 'SEND_TO_USER_INBOX'):
            reason = d_.get('fail_reason') or (r_ or {}).get('error', {}).get('message', '') or f'still {stat or st_} after {age_h:.0f} h'
            P.append_jsonl(P.STATE / 'posts.jsonl', {**base, 'status': 'failed', 'reason': reason})
            P.log(f'tiktok: {jid} never reached your inbox ({reason}); re-queued for the next TikTok slot')
            if 'pending' in reason.lower() or 'spam' in reason.lower():
                P.log('tiktok: ' + TT_PENDING_LIMIT_HINT); notify('TikTok inbox is full', TT_PENDING_LIMIT_HINT)

def tiktok_tries(posts, jid):
    return sum(1 for p in posts if p['platform'] == 'tiktok' and p['id'] == jid and p.get('status') == 'failed')


def post_due(now=None):
    now = now or P.now()
    sched = P.schedule()
    posts = P.read_jsonl(P.STATE / 'posts.jsonl')
    today = now.date().isoformat()
    done = {(p['platform'], p['slot_index'], p['date']) for p in posts}
    posted_ids = {(p['platform'], p['id']) for p in posts if p['platform'] != 'tiktok'}
    posted_ids |= {('tiktok', j) for j in tiktok_state(posts)[1]}
    posted_ids |= {('tiktok', r['id']) for r in approved() if tiktok_tries(posts, r['id']) >= 3}   # give up after 3 failed tries
    queue = approved()
    for platform, slots in sched['slots'].items():
        if platform == 'youtube' and not (P.SECRETS / 'youtube_token.json').exists() and not P.DRY: continue
        if platform == 'tiktok' and not (P.SECRETS / 'tiktok_token.json').exists() and not P.DRY:
            if any(now.hour * 60 + now.minute >= hm(s['time']) for s in slots):
                P.log('tiktok: NOT CONNECTED, skipping. Run SETUP_POSTING.bat and choose step 4.')
            continue
        count_today = sum(1 for p in posts if p['platform'] == platform and p['date'] == today)
        for si, slot in enumerate(slots[: sched.get('posts_per_day', 2)]):
            use_trial = slot.get('trial') is not None and slot.get('alternate', False)
            t_str = slot['trial'] if use_trial else slot['time']
            if (platform, si, today) in done or count_today >= sched.get('posts_per_day', 2): continue
            if now.hour * 60 + now.minute < hm(t_str): continue
            if platform == 'youtube' and now.hour * 60 + now.minute > hm(t_str) + 180: continue   # PC was off: don't dump late public posts
            # TikTok only receives a draft in your inbox, so a late slot is still sent (the PC was asleep at slot time)
            nxt = next((r for r in queue if (platform, r['id']) not in posted_ids), None)
            if not nxt:
                P.log(f'{platform} slot {t_str}: queue empty (approve videos on your phone)'); continue
            job = nxt['id']; mp4 = str(P.OUTPUT / job / f'{job}.mp4')
            try:
                if platform == 'youtube':
                    title, desc, tags = caption_for(job, 'youtube')
                    vid = P.yt_upload(mp4, title, desc, tags, sched.get('youtube_privacy', 'public'), synthetic=ai_label(job))
                    note = 'uploaded'
                else:
                    stat = None
                    vid = P.tt_inbox_upload(mp4)
                    note = 'sent to TikTok inbox: open TikTok, paste caption, post'
                    if not P.DRY:
                        import time as _t
                        for _ in range(12):                 # up to ~1 min: report what TikTok did with it
                            _t.sleep(5)
                            st_, r_ = P.tt_status(vid)
                            d_ = (r_ or {}).get('data') or {}
                            stat = d_.get('status')
                            if stat in ('SEND_TO_USER_INBOX', 'PUBLISH_COMPLETE', 'FAILED'): break
                        note += f' | TikTok status: {stat or st_} {d_.get("fail_reason") or ""} {(r_ or {}).get("error", {}).get("message", "")}'.rstrip()
                        if stat == 'FAILED':
                            raise RuntimeError(f'TikTok processing failed: {d_.get("fail_reason")}')
                    (P.OUTPUT / job / 'tiktok_caption.txt').write_text(caption_for(job, 'tiktok')[1], encoding='utf-8')
                row = {'platform': platform, 'id': job, 'video_id': vid, 'slot_index': si, 'slot_time': t_str,
                       'trial': use_trial, 'date': today, 'at': P.iso(now)}
                if platform == 'tiktok':
                    row['status'] = (stat if not P.DRY else 'SEND_TO_USER_INBOX') or 'PROCESSING_UPLOAD'
                P.append_jsonl(P.STATE / 'posts.jsonl', row); posts.append(row)
                done.add((platform, si, today)); posted_ids.add((platform, job)); count_today += 1
                slot['alternate'] = not slot.get('alternate', False) if slot.get('trial') is not None else False
                P.save_json(P.STATE / 'schedule.json', sched)
                P.log(f'{platform}: posted {job} at slot {t_str} ({note}) id={vid}')
                if platform == 'tiktok' and (P.SECRETS / 'ntfy_topic.txt').exists():
                    P.http('POST', f"https://ntfy.sh/{(P.SECRETS / 'ntfy_topic.txt').read_text().strip()}",
                           f'{job} is in your TikTok inbox. Caption is in output/{job}/tiktok_caption.txt',
                           {'Title': 'Ready to post on TikTok', 'Tags': 'iphone'})
            except Exception as e:
                P.log(f'{platform}: FAILED to post {job}: {e} (retried at the next run)')
                if platform == 'tiktok' and any(k in str(e).lower() for k in ('pending', 'spam', 'too many')):
                    P.log('tiktok: ' + TT_PENDING_LIMIT_HINT); notify('TikTok inbox is full', TT_PENDING_LIMIT_HINT)

def collect_stats(now=None):
    now = now or P.now()
    posts = [p for p in P.read_jsonl(P.STATE / 'posts.jsonl') if p['platform'] == 'youtube' and p.get('video_id')]
    have = {(s['video_id'], s['horizon']) for s in P.read_jsonl(P.STATE / 'stats.jsonl')}
    want = []
    for p in posts:
        age_h = (now - datetime.datetime.fromisoformat(p['at'])).total_seconds() / 3600
        for hz in (24, 72):
            if age_h >= hz and (p['video_id'], hz) not in have:
                want.append((p, hz, age_h))
    if not want or P.DRY and not os.environ.get('POST_FAKE_STATS'): return
    if os.environ.get('POST_FAKE_STATS'):
        stats = {p['video_id']: {'views': int(json.loads(os.environ['POST_FAKE_STATS']).get(p['slot_time'], 100))} for p, _, _ in want}
    else:
        stats = P.yt_stats(sorted({p['video_id'] for p, _, _ in want}))
    for p, hz, age_h in want:
        s = stats.get(p['video_id'])
        if s:
            P.append_jsonl(P.STATE / 'stats.jsonl', {'platform': 'youtube', 'id': p['id'], 'video_id': p['video_id'], 'horizon': hz,
                                                    'age_h': round(age_h, 1), 'slot_time': p['slot_time'], 'slot_index': p['slot_index'], **s,
                                                    'observed_at': P.iso(now)})

def optimize():
    """Per slot: compare current vs trial time on 72 h YouTube views; adopt the winner; start a new trial."""
    sched = P.schedule()
    st72 = [s for s in P.read_jsonl(P.STATE / 'stats.jsonl') if s['horizon'] == 72]
    changed = False
    for si, slot in enumerate(sched['slots']['youtube']):
        if slot.get('trial') is None:
            slot['trial'] = fmt(hm(slot['time']) + 60); slot['alternate'] = False; changed = True
            P.append_jsonl(P.STATE / 'timing_log.jsonl', {'at': P.iso(), 'slot': si, 'action': 'start_trial', 'current': slot['time'], 'trial': slot['trial']})
            continue
        cur = [s['views'] for s in st72 if s['slot_index'] == si and s['slot_time'] == slot['time']]
        tri = [s['views'] for s in st72 if s['slot_index'] == si and s['slot_time'] == slot['trial']]
        if len(cur) >= 4 and len(tri) >= 4:
            mc, mt = statistics.median(cur[-6:]), statistics.median(tri[-6:])
            winner = slot['trial'] if mt >= mc * 1.15 else slot['time']
            d = 1 if hm(slot['trial']) > hm(slot['time']) else -1
            # trial won: keep moving the same way; current won: probe the other side
            new_trial = fmt(hm(winner) + 60 * d) if winner == slot['trial'] else fmt(hm(winner) - 60 * d)
            P.append_jsonl(P.STATE / 'timing_log.jsonl', {'at': P.iso(), 'slot': si, 'action': 'decide', 'current': slot['time'], 'trial': slot['trial'],
                                                        'median_current': mc, 'median_trial': mt, 'n': [len(cur), len(tri)], 'winner': winner, 'next_trial': new_trial})
            P.log(f'smart timing: youtube slot {si + 1}: {slot["time"]} median {mc:.0f} vs {slot["trial"]} median {mt:.0f} -> keep {winner}, next test {new_trial}')
            slot['time'], slot['trial'], slot['alternate'] = winner, new_trial, False
            changed = True
    # TikTok follows YouTube's learned times (its API gives no per-post timing control for drafts)
    for si, slot in enumerate(sched['slots']['tiktok']):
        yt = sched['slots']['youtube'][si] if si < len(sched['slots']['youtube']) else None
        if yt and slot['time'] != yt['time']:
            slot['time'] = yt['time']; changed = True
    if changed: P.save_json(P.STATE / 'schedule.json', sched)

if __name__ == '__main__':
    pull()
    try:                                   # audience stats for the design runs (every 6 h, published with the phone site)
        import analytics_sync; analytics_sync.run()
    except Exception as e:
        P.log(f'analytics sync failed (will retry): {e}')
    try:                                   # self-healing: any finished video missing from the phone site gets published
        import publish; publish.main([])
    except Exception as e:
        P.log(f'phone publish catch-up failed (will retry next run): {e}')
    try:
        reconcile_tiktok()
    except Exception as e:
        P.log(f'tiktok reconcile failed (will retry next run): {e}')
    post_due()
    try:
        collect_stats(); optimize()
    except Exception as e:
        P.log(f'stats/timing step failed (will retry next run): {e}')
