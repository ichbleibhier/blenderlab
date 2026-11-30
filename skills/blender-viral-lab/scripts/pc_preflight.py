#!/usr/bin/env python3
"""Preflight check for running Blender Viral Lab productions on the user's own PC.

Run on the PC (not in a cloud container):  python pc_preflight.py [--blender PATH] [--output machine_profile.json]
Detects GPU/VRAM/driver (nvidia-smi), Blender path+version, Cycles GPU devices (OptiX/CUDA/HIP/Metal),
ffmpeg/ffprobe, free disk and CPU/RAM. Standard library only. Reports what it finds; never installs anything.
"""
import argparse, json, os, platform, shutil, subprocess, sys, pathlib, datetime

CANDIDATES = {
    'Windows': [r'C:\blender\blender.exe', r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe',
                r'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe',
                r'C:\Program Files\Blender Foundation\Blender 4.3\blender.exe'],
    'Darwin': ['/Applications/Blender.app/Contents/MacOS/Blender'],
    'Linux': ['/usr/bin/blender', '/snap/bin/blender', '/opt/blender/blender'],
}

DEVICE_EXPR = (
    "import bpy,json\n"
    "p=bpy.context.preferences.addons['cycles'].preferences\n"
    "out={}\n"
    "for t in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):\n"
    "    try:\n"
    "        p.compute_device_type=t; p.get_devices()\n"
    "        out[t]=[{'name':d.name,'type':d.type} for d in p.devices if d.type==t]\n"
    "    except Exception as e: out[t]='unavailable'\n"
    "print('VLAB_DEVICES='+json.dumps(out))\n"
)


def run(cmd, timeout=120):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, '', str(e)


def find_blender(explicit):
    if explicit:
        return explicit if pathlib.Path(explicit).exists() else None
    found = shutil.which('blender')
    if found:
        return found
    for c in CANDIDATES.get(platform.system(), []):
        if pathlib.Path(c).exists():
            return c
    if platform.system() == 'Windows':
        base = pathlib.Path(r'C:\Program Files\Blender Foundation')
        if base.exists():
            exes = sorted(base.glob('*/blender.exe'), reverse=True)
            if exes:
                return str(exes[0])
    return None


def ram_gb():
    try:
        if platform.system() == 'Windows':
            import ctypes
            class M(ctypes.Structure):
                _fields_ = [('l', ctypes.c_ulong), ('m', ctypes.c_ulong), ('t', ctypes.c_ulonglong), ('a', ctypes.c_ulonglong),
                            ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong), ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong), ('e', ctypes.c_ulonglong)]
            s = M(); s.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
            return round(s.t / 2**30, 1)
        if hasattr(os, 'sysconf'):
            return round(os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30, 1)
    except Exception:
        pass
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--blender'); ap.add_argument('--output', default='machine_profile.json'); ap.add_argument('--skip-blender-devices', action='store_true')
    a = ap.parse_args()
    prof = {'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'os': f'{platform.system()} {platform.release()}',
            'cpu': platform.processor() or platform.machine(), 'logical_cpus': os.cpu_count(), 'ram_gb': ram_gb(),
            'gpus': [], 'blender': None, 'cycles_devices': None, 'ffmpeg': None, 'ffprobe': None, 'free_disk_gb': None, 'warnings': []}
    code, out, _ = run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader,nounits'])
    if code == 0:
        for line in out.strip().splitlines():
            parts = [x.strip() for x in line.split(',')]
            if len(parts) >= 3:
                prof['gpus'].append({'name': parts[0], 'vram_mb': int(parts[1]) if parts[1].isdigit() else parts[1], 'driver': parts[2]})
    else:
        prof['warnings'].append('nvidia-smi not found or failed: no NVIDIA GPU detected (or driver missing). Cycles may fall back to CPU.')
    b = find_blender(a.blender)
    if b:
        code, out, err = run([b, '-v'], timeout=60)
        ver = next((l.strip() for l in out.splitlines() if l.strip().startswith('Blender')), None)
        prof['blender'] = {'path': b, 'version': ver}
        if ver and not any(ver.startswith(f'Blender {v}') for v in ('4.2', '4.5', '5.')):
            prof['warnings'].append(f'Blender found ({ver}); validated versions are 4.2 LTS, 4.5 LTS and 5.x. Adapt APIs; install another version only with user approval.')
        if not a.skip_blender_devices:
            code, out, err = run([b, '-b', '--factory-startup', '--python-expr', DEVICE_EXPR], timeout=180)
            line = next((l for l in out.splitlines() if l.startswith('VLAB_DEVICES=')), None)
            if line:
                prof['cycles_devices'] = json.loads(line.split('=', 1)[1])
                if not prof['cycles_devices'].get('OPTIX') or prof['cycles_devices'].get('OPTIX') == 'unavailable':
                    prof['warnings'].append('No OptiX device reported; update NVIDIA driver or use CUDA. Do not assume GPU rendering.')
            else:
                prof['warnings'].append('Could not query Cycles devices from Blender.')
    else:
        prof['warnings'].append('Blender not found. Install Blender 4.5 LTS from blender.org or pass --blender PATH.')
    for tool in ('ffmpeg', 'ffprobe'):
        path = shutil.which(tool)
        if path:
            code, out, _ = run([path, '-version'], timeout=30)
            prof[tool] = {'path': path, 'version': out.splitlines()[0] if out else None}
        else:
            prof['warnings'].append(f'{tool} not on PATH (Windows: winget install Gyan.FFmpeg, then reopen the terminal).')
    try:
        prof['free_disk_gb'] = round(shutil.disk_usage(os.getcwd()).free / 2**30, 1)
        if prof['free_disk_gb'] < 30:
            prof['warnings'].append('Less than 30 GB free; a 300-frame 1080x1920 PNG sequence plus caches can use 3-10 GB, previews and assets more.')
    except OSError:
        pass
    prof['ready'] = bool(prof['blender'] and prof['ffmpeg'])
    s = json.dumps(prof, indent=2)
    pathlib.Path(a.output).write_text(s + '\n', encoding='utf-8')
    print(s)
    return 0 if prof['ready'] else 1


if __name__ == '__main__':
    sys.exit(main())
