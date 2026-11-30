#!/usr/bin/env python3
"""Numeric seamless-loop verification: frame N+1 must equal frame 1 (standard library only).

  python loop_verify.py images frame_0001.png frame_0301.png [--tol 0.004]     # rendered frame 1 vs frame N+1
  python loop_verify.py pc2 cache/slab.pc2 --frames 300 [--tol-m 1e-5]          # point cache sample N vs sample 0
  python loop_verify.py series values.json [--tol 1e-6]                          # {"name": [v_f1, ..., v_fN+1]} keyed values

Images: same seed + same settings should give a noise-level difference (mean abs < 0.004 on 0..1 is the default
pass); a visible pop shows up as a large max and a large mean. Prints JSON and exits 0 on PASS, 1 on FAIL, 2 on error.
"""
import argparse, json, math, struct, sys, zlib


def read_png(path):
    """Decode a non-interlaced 8/16-bit Gray/GrayA/RGB/RGBA PNG -> (width, height, channels, rows of floats 0..1)."""
    data = open(path, 'rb').read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'{path}: not a PNG')
    pos, idat, ihdr = 8, b'', None
    while pos < len(data):
        n, typ = struct.unpack('>I4s', data[pos:pos + 8]); body = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if typ == b'IHDR': ihdr = struct.unpack('>IIBBBBB', body)
        elif typ == b'IDAT': idat += body
        elif typ == b'IEND': break
    w, h, depth, ctype, _, _, interlace = ihdr
    if interlace or depth not in (8, 16) or ctype not in (0, 2, 4, 6):
        raise ValueError(f'{path}: unsupported PNG (depth {depth}, colour type {ctype}, interlace {interlace})')
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]; bpp = ch * depth // 8; stride = w * bpp
    raw = zlib.decompress(idat); rows = []; prev = bytearray(stride); i = 0
    for _ in range(h):
        ft = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if ft == 1: line[x] = (line[x] + a) & 255
            elif ft == 2: line[x] = (line[x] + b) & 255
            elif ft == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif ft == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        if depth == 8: rows.append([v / 255.0 for v in line])
        else: rows.append([(line[k] << 8 | line[k + 1]) / 65535.0 for k in range(0, stride, 2)])
    return w, h, ch, rows


def compare_images(a, b, tol=0.004):
    wa, ha, ca, ra = read_png(a); wb, hb, cb, rb = read_png(b)
    if (wa, ha, ca) != (wb, hb, cb):
        return {'ok': False, 'reason': f'size/channels differ: {(wa, ha, ca)} vs {(wb, hb, cb)}'}
    tot, mx, n = 0.0, 0.0, 0
    for la, lb in zip(ra, rb):
        for x, y in zip(la, lb):
            d = abs(x - y); tot += d; n += 1
            if d > mx: mx = d
    mean = tot / n; mse_proxy = mean
    psnr = float('inf') if mean == 0 else round(20 * math.log10(1.0 / max(mse_proxy, 1e-12)), 2)
    return {'ok': mean <= tol, 'mean_abs': round(mean, 6), 'max_abs': round(mx, 6), 'approx_psnr_db': psnr, 'tol_mean': tol,
            'size': [wa, ha], 'note': 'frame 1 vs frame N+1; render both with identical seed/settings'}


def read_pc2(path):
    data = open(path, 'rb').read()
    if not data.startswith(b'POINTCACHE2\0'):
        raise ValueError(f'{path}: not a PC2 cache')
    _, npts, _, _, nsamp = struct.unpack('<iiffi', data[12:32])
    fl = struct.unpack(f'<{npts * 3 * nsamp}f', data[32:32 + 12 * npts * nsamp])
    return npts, nsamp, fl


def compare_pc2(path, frames, tol_m=1e-5):
    """Sample index `frames` is frame N+1 (sample 0 = frame 1). Needs the cache to contain N+1 samples."""
    npts, nsamp, fl = read_pc2(path)
    if nsamp < frames + 1:
        return {'ok': False, 'reason': f'cache has {nsamp} samples; need {frames + 1} (frames 1..N+1)'}
    k = npts * 3; a = fl[:k]; b = fl[frames * k:(frames + 1) * k]
    mx = max(abs(x - y) for x, y in zip(a, b))
    return {'ok': mx <= tol_m, 'max_abs_m': mx, 'points': npts, 'samples': nsamp, 'tol_m': tol_m}


def compare_series(path, tol=1e-6):
    d = json.load(open(path)); bad = {}
    for name, vals in d.items():
        diff = abs(float(vals[-1]) - float(vals[0]))
        if diff > tol: bad[name] = diff
    return {'ok': not bad, 'checked': len(d), 'failing': bad, 'tol': tol}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    i = sp.add_parser('images'); i.add_argument('first'); i.add_argument('wrap'); i.add_argument('--tol', type=float, default=0.004)
    p = sp.add_parser('pc2'); p.add_argument('cache'); p.add_argument('--frames', type=int, required=True); p.add_argument('--tol-m', type=float, default=1e-5)
    s = sp.add_parser('series'); s.add_argument('json'); s.add_argument('--tol', type=float, default=1e-6)
    a = ap.parse_args(argv)
    try:
        r = compare_images(a.first, a.wrap, a.tol) if a.cmd == 'images' else compare_pc2(a.cache, a.frames, a.tol_m) if a.cmd == 'pc2' else compare_series(a.json, a.tol)
    except (OSError, ValueError, KeyError, struct.error, zlib.error) as e:
        print(json.dumps({'ok': False, 'error': str(e)})); return 2
    r['verdict'] = 'PASS' if r['ok'] else 'FAIL'
    print(json.dumps(r, indent=1)); return 0 if r['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
