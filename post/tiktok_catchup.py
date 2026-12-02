"""TikTok catch-up (TIKTOK_CATCHUP.bat): shows every APPROVED video's TikTok status and re-sends the ones that never
reached your TikTok inbox. TikTok only accepts a few unposted drafts per 24 h, so it sends at most 5 per run: post the
drafts waiting in your TikTok inbox first, then run it again for the rest."""
import sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import postlib as P, post_due as D

MAX_PER_RUN = 5

def main():
    if not (P.SECRETS / 'tiktok_token.json').exists():
        print('TikTok is NOT CONNECTED. Run SETUP_POSTING.bat and choose step 4.'); return
    st, r = P.tt_user(); name = ((r.get('data') or {}).get('user') or {}).get('display_name', '?')
    print(f'TikTok account: {name}\n')
    print('Checking uploads TikTok never confirmed...')
    D.reconcile_tiktok()
    posts = P.read_jsonl(P.STATE / 'posts.jsonl')
    last, delivered = D.tiktok_state(posts)
    latest = {}
    for (jid, _), p in last.items(): latest[jid] = p
    missing = []
    print(f'\n{"video":16s} TikTok status')
    for rv in D.approved():
        jid = rv['id']; p = latest.get(jid)
        if p is None: state = 'never sent'
        elif p.get('status') == 'failed': state = f'FAILED ({p.get("reason", "")[:60]})'
        elif p.get('status') in D.TT_OK: state = 'in your inbox / posted'
        else: state = f'processing ({p.get("status") or "unknown"})'
        print(f'{jid:16s} {state}')
        if p is None or p.get('status') == 'failed': missing.append(jid)
    if not missing:
        print('\nNothing missing. If you can\'t see a video: TikTok app -> Inbox -> notifications ("ready to edit").'); return
    todo = missing[:MAX_PER_RUN]
    print(f'\n{len(missing)} missing. Sending now: {", ".join(todo)}')
    if input('Press Enter to send them (or type n to cancel): ').strip().lower() == 'n': return
    for jid in todo:
        mp4 = P.OUTPUT / jid / f'{jid}.mp4'
        try:
            pid = P.tt_inbox_upload(str(mp4)); stat = None; d = {}
            for _ in range(24):
                time.sleep(5); s_, rr = P.tt_status(pid); d = rr.get('data') or {}; stat = d.get('status')
                if stat in ('SEND_TO_USER_INBOX', 'PUBLISH_COMPLETE', 'FAILED'): break
            cap = D.caption_for(jid, 'tiktok')[1]
            (P.OUTPUT / jid / 'tiktok_caption.txt').write_text(cap, encoding='utf-8')
            row = {'platform': 'tiktok', 'id': jid, 'video_id': pid, 'slot_index': -1, 'slot_time': 'catch-up', 'trial': False,
                   'date': P.now().date().isoformat(), 'at': P.iso(), 'manual': True,
                   'status': 'failed' if stat == 'FAILED' else (stat or 'PROCESSING_UPLOAD')}
            if stat == 'FAILED': row['reason'] = d.get('fail_reason', '')
            P.append_jsonl(P.STATE / 'posts.jsonl', row)
            P.log(f'tiktok: CATCH-UP {jid} -> {stat} {d.get("fail_reason") or ""}')
            print(f'{jid}: {stat} {d.get("fail_reason") or ""}')
        except Exception as e:
            print(f'{jid}: failed: {e}')
            if any(k in str(e).lower() for k in ('pending', 'spam', 'too many')):
                print('  ' + D.TT_PENDING_LIMIT_HINT); break
    print('\nOpen TikTok -> Inbox -> notifications ("ready to edit"). Captions are in the phone app (Copy button).')

if __name__ == '__main__':
    main()
