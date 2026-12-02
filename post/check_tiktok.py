"""TikTok diagnosis: is it connected, does the token work, what happened to each upload?  (CHECK_TIKTOK.bat)"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import postlib as P
print('TikTok check\n')
if not (P.SECRETS / 'tiktok_client.json').exists() or not (P.SECRETS / 'tiktok_token.json').exists():
    print('NOT CONNECTED. Run SETUP_POSTING.bat, choose step 4, and finish the browser sign-in + code paste.'); sys.exit(0)
try:
    st, r = P.tt_user()
    u = (r.get('data') or {}).get('user') or {}
    print(f'Connected as: {u.get("display_name") or "?"}  (HTTP {st})' if st == 200 else f'Token problem: HTTP {st} {r}')
except Exception as e:
    print(f'Token problem: {e}\n-> Re-run SETUP_POSTING.bat step 4.'); sys.exit(0)
posts = [p for p in P.read_jsonl(P.STATE / 'posts.jsonl') if p['platform'] == 'tiktok']
if not posts:
    print('\nNo TikTok uploads attempted yet. They happen at the posting slots for APPROVED videos.')
from collections import Counter
sent = Counter(p['id'] for p in posts if p.get('slot_index', 0) != -2)
dups = {k: v for k, v in sent.items() if v > 1}
if dups:
    print('\nSent more than once: ' + ', '.join(f'{k} x{v}' for k, v in dups.items()) + '  (an old draft of these can show "Error occurred"; use the newest one)')
print('\nLast uploads (newest last):')
posts = [p for p in posts if p.get('slot_index', 0) != -2]
for p in posts[-10:]:
    mp4 = P.OUTPUT / p['id'] / f"{p['id']}.mp4"
    print(f"  file {p['id']}.mp4: {mp4.stat().st_size / 1e6:.1f} MB" if mp4.exists() else f"  file {p['id']}.mp4: MISSING on this PC")
    try:
        st, r = P.tt_status(p['video_id'])
        d = r.get('data') or {}
        print(f"{p['date']} {p['slot_time']}  {p['id']}:  {d.get('status') or st}  {d.get('fail_reason') or ''}  {(r.get('error') or {}).get('message','')}")
    except Exception as e:
        print(f"{p['id']}: status check failed: {e}")
print('\nSEND_TO_USER_INBOX = success: open TikTok -> Inbox -> notifications ("ready to edit"), tap it, paste caption from output/<ID>/tiktok_caption.txt, post.')
print('\nRecent TikTok lines from the posting log:')
log = P.STATE / 'posting.log'
if log.exists():
    for line in [l for l in log.read_text(encoding='utf-8').splitlines() if 'tiktok' in l.lower()][-10:]: print('  ' + line)
