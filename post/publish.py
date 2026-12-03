"""Publish review previews to the phone review site (GitHub Pages, branch gh-pages).
    python publish.py                # publish every finished video that is not on the site yet
    python publish.py PINART-01      # publish one
The gh-pages branch is rewritten as a single commit each time (no history growth); it keeps the newest 40 previews.
Needs post/secrets/github_token.txt (fine-grained token, Contents: Read and write on blenderlab).
Optional: post/secrets/ntfy_topic.txt -> phone notification via the free ntfy app.
"""
import sys, os, json, shutil, subprocess, pathlib, glob
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import postlib as P

OWNER, REPO = 'ichbleibhier', 'blenderlab'
SITE_SRC = P.ROOT / 'site'
WORK = P.ROOT / 'work' / '_site'
KEEP = 40

def git(*args, cwd=WORK, check=True):
    return subprocess.run(['git', *args], cwd=str(cwd), check=check, capture_output=True, text=True)

def find_blender():
    for c in [r'C:\blender\blender.exe'] + sorted(glob.glob(r'C:\Program Files\Blender Foundation\*\blender.exe'), reverse=True):
        if os.path.exists(c): return c
    return shutil.which('blender')

def make_preview(job):
    """Phone preview (540x960) + poster. Fallback chain: ffmpeg -> Blender -> publish the full-quality MP4 as-is."""
    d = P.OUTPUT / job
    src = d / f'{job}.mp4'
    pv, po = d / 'preview.mp4', d / 'preview.jpg'
    if pv.exists() and po.exists(): return pv, po
    ff = shutil.which('ffmpeg')
    if ff:
        r1 = subprocess.run([ff, '-y', '-loglevel', 'error', '-i', str(src), '-vf', 'scale=540:960', '-c:v', 'libx264', '-crf', '26',
                             '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(pv)])
        r2 = subprocess.run([ff, '-y', '-loglevel', 'error', '-sseof', '-0.8', '-i', str(src), '-frames:v', '1', '-vf', 'scale=540:960', str(po)])
        if r1.returncode == 0 and pv.exists() and po.exists(): return pv, po
    b = find_blender()
    if b:
        try:
            subprocess.run([b, '-b', '--factory-startup', '--python', str(P.ROOT / 'tools' / 'make_preview.py'), '--',
                            str(src), str(pv), str(po)], capture_output=True, timeout=900)
        except Exception as e:
            P.log(f'publish: Blender preview failed for {job}: {e}')
        if pv.exists() and pv.stat().st_size > 10000 and po.exists(): return pv, po
    P.log(f'publish: {job}: using the full-quality MP4 for the phone (preview encode unavailable)')
    shutil.copy2(src, pv)
    poster_png = d / 'poster.png'
    if poster_png.exists(): shutil.copy2(poster_png, po)
    return pv, po

def main(jobs):
    token_f = P.SECRETS / 'github_token.txt'
    if not token_f.exists():
        P.log('publish: no post/secrets/github_token.txt yet. Run SETUP_POSTING.bat. (Skipping phone publish.)'); return 0
    token = token_f.read_text().strip()
    remote = f'https://x-access-token:{token}@github.com/{OWNER}/{REPO}.git'
    if not (WORK / '.git').exists():
        WORK.mkdir(parents=True, exist_ok=True)
        git('init', '-q'); git('remote', 'add', 'origin', remote)
    git('remote', 'set-url', 'origin', remote)
    fetched = git('fetch', '-q', '--depth', '1', 'origin', 'gh-pages', check=False).returncode == 0
    if fetched:
        git('checkout', '-q', '-f', '-B', 'gh-pages', 'FETCH_HEAD')
    index_p = WORK / 'previews' / 'index.json'
    index = json.loads(index_p.read_text()) if index_p.exists() else []
    on_site = {i['id'] for i in index}
    if not jobs:
        jobs = sorted(d.name for d in P.OUTPUT.glob('*') if (d / f'{d.name}.mp4').exists() and d.name not in on_site)
    a_src = P.STATE / 'analytics.json'; a_dst = WORK / 'analytics.json'
    stats_changed = a_src.exists() and (not a_dst.exists() or a_src.read_text(encoding='utf-8') != a_dst.read_text(encoding='utf-8'))
    if not jobs and not stats_changed:
        P.log('publish: nothing new'); return 0
    # refresh site shell from the repo
    for f in SITE_SRC.glob('*'):
        if f.is_file(): shutil.copy2(f, WORK / f.name)
    (WORK / 'previews').mkdir(exist_ok=True)
    added = []
    for job in jobs:
        try:
            pv, po = make_preview(job)
        except Exception as e:
            P.log(f'publish: {job} preview failed: {e}'); continue
        shutil.copy2(pv, WORK / 'previews' / f'{job}.mp4'); shutil.copy2(po, WORK / 'previews' / f'{job}.jpg')
        meta = json.loads((P.ROOT / 'jobs' / job / 'job.json').read_text()) if (P.ROOT / 'jobs' / job / 'job.json').exists() else {}
        index = [i for i in index if i['id'] != job]
        index.append({'id': job, 'title': meta.get('title', job), 'caption': meta.get('caption', ''),
                      'hashtags': meta.get('hashtags', []), 'created': P.iso(),
                      'mp4': f'previews/{job}.mp4', 'poster': f'previews/{job}.jpg'})
        added.append(job)
    index.sort(key=lambda i: i.get('created', ''))
    for old in index[:-KEEP]:
        for ext in ('mp4', 'jpg'):
            fp = WORK / 'previews' / f"{old['id']}.{ext}"
            if fp.exists(): fp.unlink()
    index = index[-KEEP:]
    index_p.write_text(json.dumps(index, indent=1))
    (WORK / '.nojekyll').touch()
    # single-commit branch: no history growth
    a = P.STATE / 'analytics.json'
    if a.exists():                          # audience stats for the cloud design runs
        (WORK / 'analytics.json').write_text(a.read_text(encoding='utf-8'), encoding='utf-8')
    git('checkout', '-q', '--orphan', 'tmp_pages'); git('add', '-A')
    git('-c', 'user.name=satisfy-factory', '-c', 'user.email=factory@localhost', 'commit', '-q', '-m', 'review site update')
    git('branch', '-q', '-D', 'gh-pages', check=False); git('branch', '-q', '-m', 'gh-pages')
    r = git('push', '-q', '-f', 'origin', 'gh-pages', check=False)
    if r.returncode != 0:
        P.log('publish: push failed: ' + r.stderr.replace(token, '***')[-300:]); return 1
    P.log(f'publish: on the review site now: {", ".join(added)}')
    topic_f = P.SECRETS / 'ntfy_topic.txt'
    if topic_f.exists() and added:
        topic = topic_f.read_text().strip()
        P.http('POST', f'https://ntfy.sh/{topic}', f'{len(added)} new video(s) ready to review: {", ".join(added)}',
               {'Title': 'satisfy.exe', 'Click': f'https://{OWNER}.github.io/{REPO}/', 'Tags': 'movie_camera'})
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
