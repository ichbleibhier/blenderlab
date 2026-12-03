"""satisfy.exe posting toolkit — shared helpers (Python 3.11 stdlib only; runs with Blender's bundled Python).

Folders (all under post/, git-ignored except code):
  secrets/   OAuth client files + tokens (NEVER commit)
  state/     queue.json, reviews.jsonl, posts.jsonl, stats.jsonl, schedule.json, timing_log.jsonl
Set POST_DRYRUN=1 to exercise everything without network calls.
"""
import json, os, pathlib, time, datetime, urllib.request, urllib.parse, urllib.error, secrets as pysecrets, uuid

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SECRETS = HERE / 'secrets'
STATE = HERE / 'state'
OUTPUT = ROOT / 'output'
for d in (SECRETS, STATE):
    d.mkdir(exist_ok=True)
DRY = os.environ.get('POST_DRYRUN') == '1'

DEFAULT_SCHEDULE = {
    'posts_per_day': 2,
    # local PC times; tuned automatically from stats (see optimizer in post_due.py)
    'slots': {
        'youtube': [{'time': '12:15', 'trial': None, 'alternate': False}, {'time': '19:30', 'trial': None, 'alternate': False}],
        'tiktok': [{'time': '12:15', 'trial': None, 'alternate': False}, {'time': '19:30', 'trial': None, 'alternate': False}],
    },
    'youtube_privacy': 'public',          # unverified Google API projects are forced to private until audited
    'disclosure': 'CGI animation (AI-assisted).',
}

def now():
    return datetime.datetime.now().astimezone()

def iso(dt=None):
    return (dt or now()).isoformat(timespec='seconds')

def load_json(p, default):
    p = pathlib.Path(p)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding='utf-8'))
        except ValueError:
            pass
    return json.loads(json.dumps(default))

def save_json(p, data):
    p = pathlib.Path(p); tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=2), encoding='utf-8'); tmp.replace(p)

def append_jsonl(p, row):
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row) + '\n')

def read_jsonl(p):
    p = pathlib.Path(p)
    if not p.exists(): return []
    return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]

def schedule():
    s = load_json(STATE / 'schedule.json', DEFAULT_SCHEDULE)
    if not (STATE / 'schedule.json').exists():
        save_json(STATE / 'schedule.json', s)
    return s

def log(msg):
    line = f'[{iso()}] {msg}'
    print(line, flush=True)
    with open(STATE / 'posting.log', 'a', encoding='utf-8') as f:
        f.write(line + '\n')

# ---------------- HTTP ----------------
def http(method, url, data=None, headers=None, timeout=120):
    if DRY:
        log(f'DRYRUN {method} {url.split("?")[0]}')
        return 200, {'dry_run': True}, {}
    h = dict(headers or {})
    h.setdefault('User-Agent', 'satisfy-poster/1.0')
    if isinstance(data, (dict, list)):
        data = json.dumps(data).encode(); h.setdefault('Content-Type', 'application/json; charset=UTF-8')
    elif isinstance(data, str):
        data = data.encode()
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            try: payload = json.loads(body or b'{}')
            except ValueError: payload = {'raw': body[:500].decode('utf-8', 'replace')}
            return r.status, payload, dict(r.headers)
    except urllib.error.HTTPError as e:
        body = e.read()
        try: payload = json.loads(body or b'{}')
        except ValueError: payload = {'raw': body[:500].decode('utf-8', 'replace')}
        return e.code, payload, dict(e.headers or {})

def form(d):
    return urllib.parse.urlencode(d).encode()

# ---------------- YouTube (Data API v3, OAuth installed-app) ----------------
YT_SCOPES = 'https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly'

def yt_client():
    p = SECRETS / 'youtube_client_secret.json'
    if not p.exists(): return None
    j = json.loads(p.read_text())
    return j.get('installed') or j.get('web')

def yt_token():
    tok = load_json(SECRETS / 'youtube_token.json', {})
    if not tok: return None
    if tok.get('expires_at', 0) - 60 < time.time():
        c = yt_client()
        st, r, _ = http('POST', 'https://oauth2.googleapis.com/token', form({
            'client_id': c['client_id'], 'client_secret': c['client_secret'],
            'refresh_token': tok['refresh_token'], 'grant_type': 'refresh_token'}),
            {'Content-Type': 'application/x-www-form-urlencoded'})
        if st != 200 or 'access_token' not in r:
            if DRY: return 'dry-token'
            raise RuntimeError(f'YouTube token refresh failed: {st} {r}')
        tok['access_token'] = r['access_token']; tok['expires_at'] = time.time() + int(r.get('expires_in', 3600))
        save_json(SECRETS / 'youtube_token.json', tok)
    return tok['access_token']

def yt_upload(mp4, title, description, tags, privacy='public', synthetic=True):
    """Resumable upload. Returns video id. Marks the video as containing synthetic (CGI) media."""
    tokn = yt_token()
    meta = {'snippet': {'title': title[:100], 'description': description[:4900], 'tags': tags[:15], 'categoryId': '24'},
            'status': {'privacyStatus': privacy, 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': bool(synthetic)}}
    size = os.path.getsize(mp4)
    st, r, h = http('POST', 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', meta,
                    {'Authorization': f'Bearer {tokn}', 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)})
    if DRY: return 'DRY_YT_' + uuid.uuid4().hex[:8]
    loc = h.get('Location') or h.get('location')
    if st not in (200, 201) or not loc:
        raise RuntimeError(f'YouTube init failed: {st} {r}')
    with open(mp4, 'rb') as f:
        st, r, _ = http('PUT', loc, f.read(), {'Authorization': f'Bearer {tokn}', 'Content-Type': 'video/mp4'}, timeout=1800)
    if st not in (200, 201) or 'id' not in r:
        raise RuntimeError(f'YouTube upload failed: {st} {r}')
    return r['id']

def yt_stats(ids):
    if not ids: return {}
    tokn = yt_token()
    out = {}
    for i in range(0, len(ids), 50):
        st, r, _ = http('GET', 'https://www.googleapis.com/youtube/v3/videos?part=statistics,status&id=' + ','.join(ids[i:i + 50]),
                        headers={'Authorization': f'Bearer {tokn}'})
        for it in r.get('items', []):
            s = it.get('statistics', {})
            out[it['id']] = {'views': int(s.get('viewCount', 0)), 'likes': int(s.get('likeCount', 0)) if 'likeCount' in s else None,
                             'comments': int(s.get('commentCount', 0)) if 'commentCount' in s else None,
                             'privacy': it.get('status', {}).get('privacyStatus')}
    return out

# ---------------- TikTok (Content Posting API: inbox upload = draft) ----------------
TT_SCOPES = 'user.info.basic,video.upload,video.list'

def tt_client():
    return load_json(SECRETS / 'tiktok_client.json', {})

def tt_token():
    tok = load_json(SECRETS / 'tiktok_token.json', {})
    if not tok: return None
    if tok.get('expires_at', 0) - 60 < time.time():
        c = tt_client()
        st, r, _ = http('POST', 'https://open.tiktokapis.com/v2/oauth/token/', form({
            'client_key': c['client_key'], 'client_secret': c['client_secret'],
            'grant_type': 'refresh_token', 'refresh_token': tok['refresh_token']}),
            {'Content-Type': 'application/x-www-form-urlencoded'})
        if st != 200 or 'access_token' not in r:
            if DRY: return 'dry-token'
            raise RuntimeError(f'TikTok token refresh failed: {st} {r}')
        tok.update(access_token=r['access_token'], refresh_token=r.get('refresh_token', tok['refresh_token']),
                   expires_at=time.time() + int(r.get('expires_in', 86400)))
        save_json(SECRETS / 'tiktok_token.json', tok)
    return tok['access_token']

def tt_inbox_upload(mp4):
    """Send the video to the user's TikTok inbox (draft). The user opens TikTok, pastes the caption and posts."""
    tokn = tt_token()
    size = os.path.getsize(mp4)
    st, r, _ = http('POST', 'https://open.tiktokapis.com/v2/post/publish/inbox/video/init/',
                    {'source_info': {'source': 'FILE_UPLOAD', 'video_size': size, 'chunk_size': size, 'total_chunk_count': 1}},
                    {'Authorization': f'Bearer {tokn}'})
    if DRY: return 'DRY_TT_' + uuid.uuid4().hex[:8]
    data = r.get('data') or {}
    if st != 200 or 'upload_url' not in data:
        raise RuntimeError(f'TikTok init failed: {st} {r}')
    with open(mp4, 'rb') as f:
        st2, r2, _ = http('PUT', data['upload_url'], f.read(),
                          {'Content-Type': 'video/mp4', 'Content-Range': f'bytes 0-{size - 1}/{size}'}, timeout=1800)
    if st2 not in (200, 201):
        raise RuntimeError(f'TikTok upload failed: {st2} {r2}')
    return data.get('publish_id')

def tt_recent_videos():
    tokn = tt_token()
    st, r, _ = http('POST', 'https://open.tiktokapis.com/v2/video/list/?fields=id,title,create_time,view_count,like_count,comment_count,share_count',
                    {'max_count': 20}, {'Authorization': f'Bearer {tokn}'})
    return (r.get('data') or {}).get('videos', [])


def tt_status(publish_id):
    """Ask TikTok what happened to an upload: PROCESSING_UPLOAD, SEND_TO_USER_INBOX (= success, check your TikTok inbox),
    PUBLISH_COMPLETE or FAILED (+ fail_reason)."""
    tokn = tt_token()
    st, r, _ = http('POST', 'https://open.tiktokapis.com/v2/post/publish/status/fetch/', {'publish_id': publish_id},
                    {'Authorization': f'Bearer {tokn}'})
    return st, r

def tt_user():
    tokn = tt_token()
    st, r, _ = http('GET', 'https://open.tiktokapis.com/v2/user/info/?fields=open_id,display_name', headers={'Authorization': f'Bearer {tokn}'})
    return st, r
