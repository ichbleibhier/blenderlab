"""Post one video right now, outside the schedule (e.g. re-send to the correct TikTok account).
    python post_now.py PINART-01 tiktok      (platform: tiktok | youtube | both)"""
import sys, json, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import postlib as P, post_due as D

def main():
    job = (sys.argv[1] if len(sys.argv) > 1 else input('Video ID (e.g. PINART-01): ')).strip().upper()
    plat = (sys.argv[2] if len(sys.argv) > 2 else input('Platform: tiktok / youtube / both: ')).strip().lower() or 'tiktok'
    mp4 = P.OUTPUT / job / f'{job}.mp4'
    if not mp4.exists(): print(f'Not found: {mp4}'); return
    for platform in (['tiktok', 'youtube'] if plat == 'both' else [plat]):
        try:
            if platform == 'tiktok':
                st, r = P.tt_user(); name = ((r.get('data') or {}).get('user') or {}).get('display_name', '?')
                print(f'TikTok account: {name}')
                pid = P.tt_inbox_upload(str(mp4)); stat = '?'
                for _ in range(12):
                    time.sleep(5); s, rr = P.tt_status(pid); d = rr.get('data') or {}; stat = d.get('status')
                    if stat in ('SEND_TO_USER_INBOX', 'PUBLISH_COMPLETE', 'FAILED'): break
                cap = D.caption_for(job, 'tiktok')[1]
                (P.OUTPUT / job / 'tiktok_caption.txt').write_text(cap, encoding='utf-8')
                print(f'TikTok: {stat}  {d.get("fail_reason") or ""}')
                print('Caption to paste:\n' + cap)
                vid = pid
            else:
                title, desc, tags = D.caption_for(job, 'youtube')
                vid = P.yt_upload(str(mp4), title, desc, tags, P.schedule().get('youtube_privacy', 'public'), synthetic=D.ai_label(job))
                print(f'YouTube: uploaded https://youtube.com/shorts/{vid}')
            P.append_jsonl(P.STATE / 'posts.jsonl', {'platform': platform, 'id': job, 'video_id': vid, 'slot_index': -1, 'slot_time': 'manual',
                                                     'trial': False, 'date': P.now().date().isoformat(), 'at': P.iso(), 'manual': True})
            P.log(f'{platform}: MANUAL post of {job} id={vid}')
        except Exception as e:
            print(f'{platform}: failed: {e}')

if __name__ == '__main__':
    main()
