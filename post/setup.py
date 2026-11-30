"""One-time posting setup (run SETUP_POSTING.bat). Every step can be skipped and re-run later.
 1. GitHub token  -> phone review site + reading your phone decisions
 2. Phone notifications (free ntfy app, optional)
 3. YouTube Shorts (Google OAuth, opens your browser)
 4. TikTok (TikTok OAuth, opens your browser, you paste back the code)
 5. Windows Task Scheduler: run the poster every 15 minutes
Secrets are saved in post/secrets/ (git-ignored, never uploaded).
"""
import sys, os, json, time, secrets, webbrowser, subprocess, pathlib, urllib.parse, http.server, threading, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import postlib as P

import re as _re
def clean(s):
    return _re.sub(r'[\x00-\x1f\x7f\s]+', '', s or '')

def ask(q, optional=True):
    """Read a pasted value. Ignores stray line breaks / control characters; an empty answer asks once more
    before skipping, so a paste that starts with a newline can't silently skip the step."""
    v = clean(input(q))
    if not v and optional:
        v = clean(input('   (nothing received: paste again, or press Enter to skip this step): '))
    return v

def yes(q):
    while True:
        v = clean(input(q + ' [y/n]: ')).lower()
        if v in ('y', 'yes'): return True
        if v in ('n', 'no', ''): return False
        print('   please type y or n')

def step_github():
    print('\n1) GitHub token for the phone review site')
    print('   github.com -> Settings -> Developer settings -> Fine-grained tokens -> Generate new token')
    print('   Repository access: Only select repositories -> blenderlab.  Permissions: Contents = Read and write.')
    tok = ask('   Paste token (Enter to skip): ')
    if not tok: return
    st, r, _ = P.http('GET', 'https://api.github.com/repos/ichbleibhier/blenderlab', headers={'Authorization': f'Bearer {tok}'})
    if st != 200 or not r.get('permissions', {}).get('push', False):
        print(f'   That token cannot write to blenderlab (HTTP {st}). Check its permissions and try again.'); return
    (P.SECRETS / 'github_token.txt').write_text(tok)
    print('   Saved. Use the SAME token once in the phone site (gear icon).')

def step_ntfy():
    print('\n2) Phone notifications when a new video is ready (optional)')
    if not yes('   Set up free notifications via the ntfy app?'): return
    topic = 'satisfy-' + secrets.token_hex(6)
    (P.SECRETS / 'ntfy_topic.txt').write_text(topic)
    print(f'   Install "ntfy" from the App Store / Play Store, tap +, subscribe to:  {topic}')
    P.http('POST', f'https://ntfy.sh/{topic}', 'Notifications are working.', {'Title': 'satisfy.exe'})
    print('   A test notification was sent.')

def step_youtube():
    print('\n3) YouTube Shorts')
    print('   One-time Google setup (about 10 min):')
    print('   a) console.cloud.google.com -> New project "satisfy-poster"')
    print('   b) APIs & Services -> Library -> enable "YouTube Data API v3"')
    print('   c) OAuth consent screen -> External -> add yourself as a Test user')
    print('   d) Credentials -> Create credentials -> OAuth client ID -> Desktop app -> Download JSON')
    path = input('   Path to the downloaded JSON (Enter to skip): ').strip().strip('"').strip()
    if not path: return
    shutil.copy(path, P.SECRETS / 'youtube_client_secret.json')
    c = P.yt_client()
    code_box = {}
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            code_box['code'] = q.get('code', [None])[0]
            self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers()
            self.wfile.write(b'<h2>YouTube connected. You can close this tab.</h2>')
        def log_message(self, *a): pass
    srv = http.server.HTTPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    redirect = f'http://127.0.0.1:{port}'
    url = 'https://accounts.google.com/o/oauth2/v2/auth?' + urllib.parse.urlencode({
        'client_id': c['client_id'], 'redirect_uri': redirect, 'response_type': 'code', 'scope': P.YT_SCOPES,
        'access_type': 'offline', 'prompt': 'consent'})
    threading.Thread(target=srv.handle_request, daemon=True).start()
    print('   Opening your browser: sign in with the account that owns your YouTube channel...')
    webbrowser.open(url)
    for _ in range(600):
        if 'code' in code_box: break
        time.sleep(0.5)
    if not code_box.get('code'): print('   No response from the browser. Run setup again.'); return
    st, r, _ = P.http('POST', 'https://oauth2.googleapis.com/token', P.form({
        'code': code_box['code'], 'client_id': c['client_id'], 'client_secret': c['client_secret'],
        'redirect_uri': redirect, 'grant_type': 'authorization_code'}), {'Content-Type': 'application/x-www-form-urlencoded'})
    if st != 200 or 'refresh_token' not in r: print(f'   Google sign-in failed: {st} {r}'); return
    P.save_json(P.SECRETS / 'youtube_token.json', {'access_token': r['access_token'], 'refresh_token': r['refresh_token'],
                                                   'expires_at': time.time() + int(r.get('expires_in', 3600))})
    print('   YouTube connected.')
    print('   NOTE: until Google audits your API project, uploads are forced to PRIVATE.')
    print('   Apply (free) at: https://support.google.com/youtube/contact/yt_api_form  -> then posts go public automatically.')

def step_tiktok():
    print('\n4) TikTok (videos arrive in your TikTok inbox as drafts; you tap Post)')
    print('   One-time TikTok setup:')
    print('   a) developers.tiktok.com -> Manage apps -> Connect an app (platform: Web)')
    print('   b) Add products: Login Kit + Content Posting API (enable "Upload")')
    print('   c) Redirect URI:  https://ichbleibhier.github.io/blenderlab/   Scopes: user.info.basic, video.upload, video.list')
    key = ask('   Client key (Enter to skip): ')
    if not key: return
    sec = ask('   Client secret: ', optional=False)
    while not sec: sec = ask('   Client secret (required): ', optional=False)
    redirect = 'https://ichbleibhier.github.io/blenderlab/'
    P.save_json(P.SECRETS / 'tiktok_client.json', {'client_key': key, 'client_secret': sec, 'redirect_uri': redirect})
    state = 'tiktok-' + secrets.token_hex(4)
    url = 'https://www.tiktok.com/v2/auth/authorize/?' + urllib.parse.urlencode({
        'client_key': key, 'scope': P.TT_SCOPES, 'response_type': 'code', 'redirect_uri': redirect, 'state': state})
    print('   Opening TikTok sign-in. After you approve, your review site shows a code: copy it.')
    webbrowser.open(url)
    code = input('   Paste the code (or the whole address-bar URL): ').strip()
    while not code.strip(): code = input('   Paste the code: ').strip()
    if code.startswith('http'):
        code = urllib.parse.parse_qs(urllib.parse.urlparse(code).query).get('code', [''])[0]
    code = urllib.parse.unquote(code)
    st, r, _ = P.http('POST', 'https://open.tiktokapis.com/v2/oauth/token/', P.form({
        'client_key': key, 'client_secret': sec, 'code': code, 'grant_type': 'authorization_code', 'redirect_uri': redirect}),
        {'Content-Type': 'application/x-www-form-urlencoded'})
    if st != 200 or 'access_token' not in r: print(f'   TikTok sign-in failed: {st} {r}'); return
    P.save_json(P.SECRETS / 'tiktok_token.json', {'access_token': r['access_token'], 'refresh_token': r.get('refresh_token'),
                                                  'expires_at': time.time() + int(r.get('expires_in', 86400)), 'open_id': r.get('open_id')})
    print('   TikTok connected. (Until TikTok approves your app, uploads may be limited to drafts or private: that is expected.)')

def step_scheduler():
    print('\n5) Automatic posting')
    if not yes('   Run the poster every 15 minutes in the background (Windows Task Scheduler)?'): return
    py = sys.executable; script = str(pathlib.Path(__file__).resolve().parent / 'post_due.py')
    cmd = ['schtasks', '/Create', '/F', '/SC', 'MINUTE', '/MO', '15', '/TN', 'satisfy.exe poster', '/TR', f'"{py}" "{script}"']
    r = subprocess.run(cmd, capture_output=True, text=True)
    print('   ' + (r.stdout or r.stderr).strip())
    s = P.schedule()
    print(f"   Posting {s['posts_per_day']}x/day at {', '.join(x['time'] for x in s['slots']['youtube'])} (auto-tuned from your stats).")

if __name__ == '__main__':
    print('satisfy.exe posting setup. Press Enter to skip any step; re-run any time.')
    steps = {'1': step_github, '2': step_ntfy, '3': step_youtube, '4': step_tiktok, '5': step_scheduler}
    print('   1 GitHub token   2 Phone notifications   3 YouTube   4 TikTok   5 Background poster')
    pick = clean(input('   Run which step? (Enter = all, or a number like 4): '))
    chosen = [steps[c] for c in pick if c in steps] or list(steps.values())
    for step in chosen:
        try: step()
        except KeyboardInterrupt: print('\n   skipped')
        except Exception as e: print(f'   step failed: {e}')
    print('\nPublishing any finished videos to your phone review site...')
    import publish; publish.main([])
    print('\nDone. Phone review site: https://ichbleibhier.github.io/blenderlab/  (Share -> Add to Home Screen)')
