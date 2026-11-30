#!/usr/bin/env python3
"""Reusable, resumable, checksummed Blender render kit (Cycles GPU first). Copy into the project folder.

Inside Blender (headless):
  blender -b scene.blend --python render_kit.py -- devices
  blender -b scene.blend --python render_kit.py -- benchmark --profile final --frames 90,210
  blender -b scene.blend --python render_kit.py -- render --profile final --frames 1-300 --out frames
  blender -b scene.blend --python render_kit.py -- render --profile preview --frames 1-300:3 --out previews/motion
Outside Blender (plain Python):
  python render_kit.py verify --out frames --frames 1-300 --width 1080 --height 1920
  python render_kit.py encode --out frames --fps 30 --audio audio.wav --mp4 output/final.mp4

Resume = run the same render command again: frames whose file SHA-256, size and settings fingerprint match
manifest.json are skipped; missing/corrupt/mismatched frames are re-rendered. Writes are atomic (.partial -> rename).
"""
import argparse, hashlib, json, os, pathlib, struct, subprocess, sys, time, datetime

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

PROFILES = {
    # Look-dev / motion review: clearly labelled previews, never a final.
    'preview': dict(res=(540, 960), pct=100, noise=0.08, max_samples=64, min_samples=8, denoise=True, bounces=6, label='PREVIEW'),
    # Native look-dev stills at final quality.
    'still': dict(res=(1080, 1920), pct=100, noise=0.015, max_samples=384, min_samples=32, denoise=True, bounces=8, label='STILL'),
    # Final master. Tune noise/max with matched crops; re-benchmark after any change.
    'final': dict(res=(1080, 1920), pct=100, noise=0.02, max_samples=256, min_samples=16, denoise=True, bounces=8, label='FINAL'),
}


# ---------- stdlib helpers (testable without Blender) ----------
def parse_frames(spec):
    """'1-300', '1-300:3', '6,90,210', '1-10,20' -> sorted unique ints."""
    out = set()
    for part in str(spec).split(','):
        part = part.strip()
        if not part:
            continue
        step = 1
        if ':' in part:
            part, s = part.split(':'); step = int(s)
        if '-' in part:
            a, b = part.split('-'); out.update(range(int(a), int(b) + 1, step))
        else:
            out.add(int(part))
    if not out or min(out) < 0:
        raise ValueError('invalid frame spec')
    return sorted(out)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    return struct.unpack('>II', head[16:24])


def png_complete(path):
    try:
        with open(path, 'rb') as f:
            f.seek(-12, os.SEEK_END)
            return f.read(12)[4:8] == b'IEND'
    except OSError:
        return False


def frame_path(out, frame):
    return pathlib.Path(out) / f'{frame:04d}.png'


def load_manifest(out):
    p = pathlib.Path(out) / 'manifest.json'
    if p.exists():
        return json.loads(p.read_text(encoding='utf-8'))
    return {'frames': {}}


def save_manifest(out, data):
    p = pathlib.Path(out) / 'manifest.json'
    tmp = p.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(data, indent=1), encoding='utf-8')
    os.replace(tmp, p)


def frame_ok(out, frame, manifest, fingerprint, size=None):
    p = frame_path(out, frame)
    rec = manifest.get('frames', {}).get(str(frame))
    if not p.exists() or not rec or rec.get('fingerprint') != fingerprint:
        return False
    if not png_complete(p):
        return False
    if size and png_size(p) != tuple(size):
        return False
    return rec.get('sha256') == sha256(p)


def verify(out, frames, size=None):
    m = load_manifest(out)
    fps = {r.get('fingerprint') for r in m.get('frames', {}).values()}
    problems = []
    for f in frames:
        rec = m.get('frames', {}).get(str(f))
        if not rec:
            problems.append((f, 'missing from manifest')); continue
        if not frame_ok(out, f, m, rec.get('fingerprint'), size):
            problems.append((f, 'file missing/corrupt/size or checksum mismatch'))
    return {'checked': len(frames), 'problems': problems, 'fingerprints': sorted(x for x in fps if x),
            'consistent_settings': len(fps) <= 1, 'ok': not problems and len(fps) <= 1}


def ffmpeg_cmd(out, fps, mp4, audio=None, start=1, crf=16):
    cmd = ['ffmpeg', '-y', '-framerate', str(fps), '-start_number', str(start), '-i', str(pathlib.Path(out) / '%04d.png')]
    if audio:
        cmd += ['-i', str(audio)]
    cmd += ['-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', str(crf), '-pix_fmt', 'yuv420p',
            '-movflags', '+faststart']
    if audio:
        cmd += ['-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-shortest']
    return cmd + [str(mp4)]


# ---------- Blender side ----------
def setup_gpu(prefer=('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI')):
    import bpy
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for t in prefer:
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
        except Exception:
            continue
        gpus = [d for d in prefs.devices if d.type == t]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == t
            for s in bpy.data.scenes:
                s.cycles.device = 'GPU'
            return {'backend': t, 'devices': [d.name for d in gpus]}
    for s in bpy.data.scenes:
        s.cycles.device = 'CPU'
    return {'backend': 'CPU', 'devices': [], 'warning': 'No GPU backend found: rendering on CPU. Forecast accordingly.'}


def apply_profile(scene, name, gpu):
    p = PROFILES[name]
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x, scene.render.resolution_y = p['res']
    scene.render.resolution_percentage = p['pct']
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.use_persistent_data = True
    c = scene.cycles
    c.use_adaptive_sampling = True
    c.adaptive_threshold = p['noise']
    c.samples = p['max_samples']
    c.adaptive_min_samples = p['min_samples']
    c.max_bounces = p['bounces']
    c.use_denoising = p['denoise']
    try:
        c.denoiser = 'OPTIX' if gpu.get('backend') == 'OPTIX' else 'OPENIMAGEDENOISE'
    except Exception:
        pass
    return p


def fingerprint(scene, profile, gpu):
    import bpy
    c = scene.cycles
    data = {'profile': profile, 'blender': bpy.app.version_string, 'res': [scene.render.resolution_x, scene.render.resolution_y],
            'noise': round(c.adaptive_threshold, 5), 'samples': c.samples, 'min': c.adaptive_min_samples,
            'bounces': c.max_bounces, 'denoise': c.use_denoising, 'denoiser': getattr(c, 'denoiser', None),
            'backend': gpu.get('backend'), 'file': pathlib.Path(bpy.data.filepath).name,
            'file_sha256': sha256(bpy.data.filepath) if bpy.data.filepath else None,
            'seed': c.seed, 'animated_seed': c.use_animated_seed}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16], data


def render_one(scene, frame, path):
    import bpy
    path = pathlib.Path(path).resolve()           # ABSOLUTE: on Windows Blender resolves relative render paths
    tmp = path.with_name(path.stem + '.partial.png')   # against the drive root (C:\\benchmarks), not the CWD
    scene.frame_set(frame)
    scene.render.filepath = str(tmp)
    scene.render.use_file_extension = False
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t
    os.replace(tmp, path)
    return dt


def peak_vram_mb():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=10)
        return int(r.stdout.strip().splitlines()[0])
    except Exception:
        return None


def cmd_render(a, benchmark=False):
    import bpy
    scene = bpy.context.scene
    gpu = setup_gpu()
    apply_profile(scene, a.profile, gpu)
    fp, fpdata = fingerprint(scene, a.profile, gpu)
    out = pathlib.Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    frames = parse_frames(a.frames)
    if benchmark:
        warm = frames[0]
        render_one(scene, warm, out / f'bench_warmup_{warm:04d}.png')
        times = []
        for f in frames:
            times.append(render_one(scene, f, out / f'bench_{f:04d}.png'))
        n = scene.frame_end - scene.frame_start + 1
        mean = sum(times) / len(times)
        rep = {'profile': a.profile, 'gpu': gpu, 'fingerprint': fp, 'settings': fpdata, 'frames': frames,
               'seconds': [round(t, 2) for t in times], 'mean_s': round(mean, 2), 'vram_used_mb_after': peak_vram_mb(),
               'scene_frames': n, 'forecast_full_hours': round(mean * n * 1.15 / 3600, 2),
               'note': 'Forecast = mean x frames x 1.15. Re-benchmark after ANY settings/scene change.'}
        (out / 'benchmark.json').write_text(json.dumps(rep, indent=2))
        print('VLAB_BENCHMARK=' + json.dumps(rep))
        return
    man = load_manifest(out)
    man.update({'profile': a.profile, 'settings': fpdata, 'gpu': gpu})
    todo = [f for f in frames if not frame_ok(out, f, man, fp, PROFILES[a.profile]['res'])]
    print(f'VLAB: {len(frames) - len(todo)} frames verified, {len(todo)} to render, profile={a.profile} backend={gpu["backend"]}', flush=True)
    for i, f in enumerate(todo, 1):
        p = frame_path(out, f)
        dt = render_one(scene, f, p)
        done_t = sum(man.get('frames', {}).get(str(x), {}).get('seconds', 0) for x in todo[:i - 1]) + dt
        eta = done_t / i * (len(todo) - i) / 60
        print(f'VLAB frame {f} ({i}/{len(todo)}) {dt:.1f}s  ETA {eta:.0f} min', flush=True)
        man.setdefault('frames', {})[str(f)] = {'sha256': sha256(p), 'size': list(png_size(p) or []), 'seconds': round(dt, 2),
                                                'fingerprint': fp, 'at': datetime.datetime.now(datetime.timezone.utc).isoformat()}
        if i % a.batch == 0 or i == len(todo):
            save_manifest(out, man)
            done = sum(1 for x in frames if str(x) in man['frames'])
            print(f'VLAB checkpoint: {done}/{len(frames)} frames saved', flush=True)
    save_manifest(out, man)
    v = verify(out, frames, PROFILES[a.profile]['res'])
    print(flush=True); print('VLAB_VERIFY=' + json.dumps({k: v[k] for k in ('checked', 'ok', 'consistent_settings')} | {'problems': v['problems'][:10]}))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('devices')
    for name in ('render', 'benchmark'):
        q = sp.add_parser(name); q.add_argument('--profile', choices=sorted(PROFILES), default='final')
        q.add_argument('--frames', required=True); q.add_argument('--out', default='frames' if name == 'render' else 'benchmarks')
        q.add_argument('--batch', type=int, default=25)
    q = sp.add_parser('verify'); q.add_argument('--out', default='frames'); q.add_argument('--frames', required=True)
    q.add_argument('--width', type=int); q.add_argument('--height', type=int)
    q = sp.add_parser('encode'); q.add_argument('--out', default='frames'); q.add_argument('--fps', type=int, default=30)
    q.add_argument('--audio'); q.add_argument('--mp4', required=True); q.add_argument('--start', type=int, default=1)
    q.add_argument('--crf', type=int, default=16); q.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv)
    if a.cmd in ('devices', 'render', 'benchmark'):
        if not IN_BLENDER:
            print('Run this subcommand inside Blender: blender -b scene.blend --python render_kit.py -- ' + a.cmd, file=sys.stderr)
            return 2
        if a.cmd == 'devices':
            print('VLAB_DEVICES=' + json.dumps(setup_gpu())); return 0
        cmd_render(a, benchmark=a.cmd == 'benchmark'); return 0
    if a.cmd == 'verify':
        size = (a.width, a.height) if a.width and a.height else None
        r = verify(a.out, parse_frames(a.frames), size)
        print(json.dumps(r, indent=1)); return 0 if r['ok'] else 1
    if a.cmd == 'encode':
        cmd = ffmpeg_cmd(a.out, a.fps, a.mp4, a.audio, a.start, a.crf)
        print(' '.join(cmd))
        if a.dry_run:
            return 0
        pathlib.Path(a.mp4).parent.mkdir(parents=True, exist_ok=True)
        return subprocess.call(cmd)
    return 2


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    code = main(argv)
    if not IN_BLENDER:
        sys.exit(code)
