"""STRATA-01 scene builder — Strata Clay Press & Wire Reveal.

Run (Blender 4.2 LTS .. 5.x):
    blender -b --factory-startup --python build_strata.py -- [--textures auto|off] [--out strata.blend]
Creates strata.blend, cache/slab_whole.pc2 (pressing deformation), events.json and assets.json.
Deterministic: same inputs -> same scene. Units: metres in Blender, millimetres in the maths below.

Mechanism (declared approximation, see qc notes): the clay is plastic. Emboss depth is an analytic
heightfield = die relief x rolling-contact ratio, applied per vertex for every frame and baked to a
point cache. Interior strata move with depth-decayed displacement (100% top -> 0% at the board), so a
cut reveals the folded layers. The cut halves are pre-split meshes swapped in under the wire.
"""
import bpy, bmesh, math, json, os, sys, struct, pathlib, hashlib, urllib.request
import numpy as np

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default
TEXTURES = arg('--textures', 'auto')
OUT = arg('--out', 'strata.blend')
ROOT = pathlib.Path(os.path.abspath(OUT)).parent
(ROOT / 'cache').mkdir(parents=True, exist_ok=True)
ASSETS = pathlib.Path(os.path.abspath(arg('--assets', str(ROOT / 'assets'))))
ASSETS.mkdir(parents=True, exist_ok=True)

# ---------------- design constants (mm unless noted) ----------------
FPS, F_END = 30, 360
PRE = 20                    # cached pressing frames before frame 1 (the roller re-enters during the loop transition)
F_NEW0, F_NEW1, F_LAND0, F_LAND1 = 300, 330, 322, 340   # loop: fresh slab slides in, roller lands, presses into frame 1
SL_X, SL_Y, SL_Z = 160.0, 90.0, 22.0           # slab
LAYERS = [('ivory', 6.0, '#D8C9AE'), ('terracotta', 5.0, '#C0643F'), ('sage', 5.0, '#7E9A7A'), ('indigo', 6.0, '#2E3A5C')]
GRID = 0.6                                      # surface sample spacing
R_BASE = 18.5                                   # die base radius (rolls on clay surface)
RELIEF = 3.5                                    # die rib height = max groove depth
C_ROLL = 2 * math.pi * R_BASE                   # rolling circumference 116.2
ROW_P = C_ROLL / 13.0                           # row pitch 8.94 (exact repeat on die)
COL_P = 12.0
SCALE_R, SCALE_W = 6.6, 0.95
X_START = -70.0                                 # clay x where die coordinate u = 0
TRAVEL = 112.0                                  # < C_ROLL: each die point prints once
CART_U, CART_Y = 104.0, -18.0                   # brand cartouche centre (u along roll, y)
CART_W, CART_H = 6.0, 22.0                      # cartouche size along u (x) and y
CUT_ANG = math.radians(20.0)                    # cut line angle from +x
CUT_C = np.array([5.0, 6.0])                    # point on cut line (mm)
SLIDE = 30.0                                    # front half slide distance (mm)

F_PRESS_END, F_LIFT_END, F_WIRE_IN, F_CUT_END, F_SLIDE_END = 150, 178, 186, 228, 258

def hex_lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)

# ---------------- die relief: original "offset ripple-scale" ----------------
def groove(u, y):
    """Relief depth (mm, >=0) printed at die coordinate u (mm along roll) and y (mm)."""
    u = np.asarray(u, float); y = np.asarray(y, float)
    g = np.zeros(np.broadcast(u, y).shape)
    band = smooth(-1.0, 1.5, u) * (1 - smooth(95.5, 97.5, u)) * (1 - smooth(39.0, 41.5, np.abs(y)))
    k0 = np.floor(u / ROW_P).astype(int)
    for dk in (-1, 0, 1):
        k = k0 + dk
        cu = (k + 0.5) * ROW_P
        off = np.where(k % 2 == 0, 0.0, COL_P / 2)
        j0 = np.floor((y - off) / COL_P + 0.5).astype(int)
        for dj in (-1, 0, 1):
            cy = (j0 + dj) * COL_P + off
            du, dy = u - cu, y - cy
            d = np.sqrt(du * du + dy * dy)
            front = smooth(-0.35 * SCALE_R, 0.25 * SCALE_R, du)          # arc opens toward -u
            ring = np.exp(-((d - SCALE_R) / SCALE_W) ** 2)
            inner = 0.55 * np.exp(-((d - SCALE_R * 0.52) / (SCALE_W * 0.7)) ** 2)
            g = np.maximum(g, (ring + inner) * front)
    g = RELIEF * np.minimum(g, 1.0) * band
    # cartouche: recessed panel 1.2 mm (letters are separate raised geometry on the panel floor)
    pu = np.abs(u - CART_U) <= CART_W / 2; py = np.abs(y - CART_Y) <= CART_H / 2
    soft = (1 - smooth(CART_W / 2 - 0.5, CART_W / 2, np.abs(u - CART_U))) * (1 - smooth(CART_H / 2 - 0.5, CART_H / 2, np.abs(y - CART_Y)))
    g = np.maximum(g, 1.2 * soft * (pu & py))
    return g

# ---------------- timeline ----------------
def roller_x(f):
    """Roller centre x (mm) at frame f. Already pressing at frame 1; speed 0.9x -> 1.15x."""
    if f <= F_PRESS_END:
        t = (f - 1) / (F_PRESS_END - 1)
        s = (0.9 * t + 0.125 * t * t) / 1.025
        return X_START + 6.0 + (TRAVEL - 6.0) * s
    t = (f - F_PRESS_END) / (F_LIFT_END - F_PRESS_END)
    return X_START + TRAVEL + 140.0 * (t ** 1.6 if t < 1 else 1 + (t - 1) * 3)

def roller_lift(f):
    if f <= F_PRESS_END: return 0.0
    return 7.0 * ease_io((f - F_PRESS_END) / 8.0)

def press_ratio(dx):
    """Fraction of full groove depth at clay point dx = x - roller_x (behind = permanent)."""
    dx = np.asarray(dx, float)
    rt = R_BASE + RELIEF
    zc = SL_Z + R_BASE                       # axle height
    ahead = np.sqrt(np.clip(rt * rt - dx * dx, 0, None))
    pen = SL_Z - (zc - ahead)                # penetration of rib tips
    r = np.clip(pen / RELIEF, 0, 1)
    return np.where(dx <= 0, 1.0, r)

def deform(rest, f, pressed_max=None):
    """rest: (N,3) mm. Returns deformed (N,3) mm at frame f (pressing phase)."""
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    d = SL_Z - z                                         # depth below original top
    decay = np.clip(1 - d / SL_Z, 0, 1) ** 0.7      # ~100/80/62/40% at the layer interfaces
    u = x - X_START
    xr = roller_x(min(f, F_PRESS_END))
    dx = x - xr
    ratio = press_ratio(dx)
    if f > F_PRESS_END:
        ratio = np.where(u <= TRAVEL + 0.5, 1.0, 0.0) * (u >= -1)
    G = groove(u, y)
    depth = G * ratio
    out = rest.copy()
    out[:, 2] -= depth * decay
    if f <= F_PRESS_END:
        # tacky release lip just behind contact (recovers), bow wave ahead of the die
        lip = 0.45 * (G / RELIEF) * np.exp(-((dx + 7.0) / 2.6) ** 2) * (dx < 0)
        bow = 0.35 * np.exp(-((dx - 13.0) / 4.0) ** 2) * (1 - smooth(40, 44, np.abs(y)))
        out[:, 2] += (lip + bow) * decay
    # side bulge (volume preservation) on the long walls, grows with pressed coverage
    cover = np.clip(ratio, 0, 1) * smooth(-1, 2, u) * (1 - smooth(TRAVEL - 2, TRAVEL + 1, u))
    side = (np.abs(np.abs(y) - SL_Y / 2) < 1e-3)
    out[:, 1] += np.where(side, np.sign(y) * 0.8 * cover * decay ** 1.5, 0.0)
    return out

# ---------------- mesh construction ----------------
def top_grid_bmesh():
    bm = bmesh.new()
    nx, ny = int(round(SL_X / GRID)) + 1, int(round(SL_Y / GRID)) + 1
    xs = np.linspace(-SL_X / 2, SL_X / 2, nx); ys = np.linspace(-SL_Y / 2, SL_Y / 2, ny)
    verts = [[bm.verts.new((x, y, SL_Z)) for x in xs] for y in ys]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    return bm

def build_block(name, keep=None):
    """keep: None (whole), 'back' or 'front' half of the cut plane. Returns (mesh, rest_mm, cut_mask)."""
    bm = top_grid_bmesh()
    if keep:
        n = np.array([math.sin(CUT_ANG), -math.cos(CUT_ANG), 0.0])   # points to front (camera side)
        co = (CUT_C[0], CUT_C[1], 0.0)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=n.tolist(),
                               clear_outer=(keep == 'back'), clear_inner=(keep == 'front'))
    bm.verts.ensure_lookup_table()
    boundary = [e for e in bm.edges if e.is_boundary]
    nz = int(round(SL_Z / GRID))
    edges = boundary
    for _ in range(nz):
        res = bmesh.ops.extrude_edge_only(bm, edges=edges)
        nv = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=nv, vec=(0, 0, -SL_Z / nz))
        edges = [g for g in res['geom'] if isinstance(g, bmesh.types.BMEdge) and all(v in nv for v in g.verts)]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    rest = np.array([v.co[:] for v in me.vertices])
    rest[:, 2] = np.clip(rest[:, 2], 0, SL_Z)
    if keep:
        n2 = np.array([math.sin(CUT_ANG), -math.cos(CUT_ANG)])
        cut = (np.abs((rest[:, :2] - CUT_C) @ n2) < 1e-3).astype(float)
    else:
        cut = np.zeros(len(rest))
    return me, rest, cut

def set_points(me, pts_mm):
    me.vertices.foreach_set('co', (pts_mm / 1000.0).astype(np.float32).ravel())
    me.update()

def add_attr(me, name, values):
    a = me.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.asarray(values, np.float32))

def write_pc2(path, frames_pts):
    n = frames_pts[0].shape[0]
    with open(path, 'wb') as f:
        f.write(b'POINTCACHE2\0' + struct.pack('<iiffi', 1, n, 1.0, 1.0, len(frames_pts)))
        for p in frames_pts:
            f.write((p / 1000.0).astype('<f4').tobytes())

# ---------------- materials ----------------
def nodes_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs[0], out.inputs['Surface'])
    return m, nt, bsdf

def sock(bsdf, *names):
    for n in names:
        if n in bsdf.inputs: return bsdf.inputs[n]
    return None

def noise(nt, scale, detail=6.0, coord='Object'):
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs[coord], nz.inputs['Vector'])
    return nz

def bump(nt, height_out, strength, distance):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = distance
    nt.links.new(height_out, b.inputs['Height'])
    return b

def mat_clay():
    m, nt, b = nodes_mat('Clay_Strata')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest_d'
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'LINEAR'
    stops, acc = [], 0.0
    for i, (nm, th, hx) in enumerate(LAYERS):
        a, acc = acc, acc + th
        stops.append((a / SL_Z + (0.004 if i else 0), hex_lin(hx)))
        stops.append((acc / SL_Z - (0.004 if i < 3 else 0), hex_lin(hx)))
    cr.elements[0].position, cr.elements[0].color = stops[0]
    cr.elements[1].position, cr.elements[1].color = stops[1]
    for p, c in stops[2:]:
        e = cr.elements.new(p); e.color = c
    nt.links.new(at.outputs['Fac'], ramp.inputs['Fac'])
    # subtle tonal variation so the clay is not flat CG colour
    nz = noise(nt, 180.0, 4.0)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.10
    nt.links.new(ramp.outputs['Color'], mix.inputs['A']); nt.links.new(nz.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    # roughness: satin 0.62, fresh cut face slightly smoother (0.48)
    cut = nt.nodes.new('ShaderNodeAttribute'); cut.attribute_name = 'cut_face'
    rmap = nt.nodes.new('ShaderNodeMapRange'); rmap.inputs['To Min'].default_value = 0.64; rmap.inputs['To Max'].default_value = 0.48
    nt.links.new(cut.outputs['Fac'], rmap.inputs['Value']); nt.links.new(rmap.outputs['Result'], b.inputs['Roughness'])
    s = sock(b, 'Subsurface Weight', 'Subsurface')
    if s: s.default_value = 0.12
    r = sock(b, 'Subsurface Radius')
    if r: r.default_value = (1.0, 0.55, 0.35)
    sc = sock(b, 'Subsurface Scale')
    if sc: sc.default_value = 0.0015
    sp = sock(b, 'Specular IOR Level', 'Specular')
    if sp: sp.default_value = 0.35
    micro = noise(nt, 2600.0, 3.0)
    bp = bump(nt, micro.outputs['Fac'], 0.12, 0.00015)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def mat_brass(name='Brass', dark=False):
    m, nt, b = nodes_mat(name)
    base = hex_lin('#C9A45C' if not dark else '#8A6A35')
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.002
    ao.inputs['Color'].default_value = base
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
    mix.inputs['B'].default_value = hex_lin('#5A4422')
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(ao.outputs['AO'], inv.inputs[1]); nt.links.new(inv.outputs[0], mix.inputs['Factor'])
    nt.links.new(ao.outputs['Color'], mix.inputs['A']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 1.0
    nz = noise(nt, 900.0, 2.0)
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = 0.27; rm.inputs['To Max'].default_value = 0.36
    nt.links.new(nz.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
    a = sock(b, 'Anisotropic')
    if a: a.default_value = 0.55
    return m

def mat_simple(name, hexc, rough, metal=0.0, noise_scale=None, bump_s=0.0, var=0.0):
    m, nt, b = nodes_mat(name)
    b.inputs['Metallic'].default_value = metal
    if noise_scale:
        nz = noise(nt, noise_scale, 8.0)
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = var; mix.inputs['A'].default_value = hex_lin(hexc)
        nt.links.new(nz.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
        rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = rough - 0.06; rm.inputs['To Max'].default_value = rough + 0.06
        nt.links.new(nz.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
        if bump_s:
            bp = bump(nt, nz.outputs['Fac'], bump_s, 0.0004); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    else:
        b.inputs['Base Color'].default_value = hex_lin(hexc); b.inputs['Roughness'].default_value = rough
    return m

def mat_walnut():
    m, nt, b = nodes_mat('Walnut_Satin')
    tc = nt.nodes.new('ShaderNodeTexCoord'); wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'; wave.bands_direction = 'Z'
    wave.inputs['Scale'].default_value = 60.0; wave.inputs['Distortion'].default_value = 6.0; wave.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = hex_lin('#3B2A1E'); ramp.color_ramp.elements[1].color = hex_lin('#5E4634')
    nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.44
    return m

def try_polyhaven(asset, res='2k'):
    """Download a CC0 Poly Haven texture set (diffuse/rough/nor_gl). Returns dict of local paths or None."""
    if TEXTURES == 'off':
        return None
    try:
        UA = {'User-Agent': 'strata-build/1.0'}
        with urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{asset}', headers=UA), timeout=20) as r:
            files = json.load(r)
        out = {}
        for key, mapname in (('diff', 'Diffuse'), ('rough', 'Rough'), ('nor', 'nor_gl')):
            entry = files.get(mapname, {}).get(res, {}).get('jpg') or files.get(mapname, {}).get(res, {}).get('png')
            if not entry: continue
            dst = ASSETS / f'{asset}_{key}_{res}.{entry["url"].rsplit(".", 1)[1]}'
            if not dst.exists():
                with urllib.request.urlopen(urllib.request.Request(entry['url'], headers=UA), timeout=60) as r:
                    data = r.read()
                if entry.get('md5') and hashlib.md5(data).hexdigest() != entry['md5']:
                    raise ValueError('md5 mismatch')
                tmp = dst.with_suffix('.part'); tmp.write_bytes(data); tmp.replace(dst)
            out[key] = str(dst)
            out[key + '_md5'] = entry.get('md5')
        return out if 'diff' in out else None
    except Exception as e:
        print(f'[textures] Poly Haven {asset} unavailable ({e}); using procedural fallback')
        return None

def mat_pbr(name, tex, fallback, scale=4.0, tint=None):
    if not tex:
        return fallback()
    m, nt, b = nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(path, non_color):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path)
        n.projection = 'BOX'; n.projection_blend = 0.2
        if non_color: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    d = img(tex['diff'], False)
    if tint:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
        mix.inputs['B'].default_value = tint; nt.links.new(d.outputs['Color'], mix.inputs['A']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs['Color'], b.inputs['Base Color'])
    if 'rough' in tex: nt.links.new(img(tex['rough'], True).outputs['Color'], b.inputs['Roughness'])
    if 'nor' in tex:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
        nt.links.new(img(tex['nor'], True).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

# ---------------- object helpers ----------------
def obj(name, me, mat=None, parent=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    if parent: o.parent = parent
    return o

def prim_cyl(name, r, depth, verts=64, mat=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=depth)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return obj(name, me, mat)

def prim_box(name, sx, sy, sz, mat=None, bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = obj(name, me, mat)
    if bevel:
        bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3
    return o

def smooth_mesh(me):
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))

def text_mesh(name, body, size, depth, mat):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = depth / 2
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    return obj(name, me, mat)

def key(o, path, frame, value, interp='BEZIER'):
    setattr(o, path, value) if not isinstance(value, tuple) else None
    if isinstance(value, tuple):
        getattr(o, path)[:] = value
    o.keyframe_insert(path, frame=frame)

def fcurves_of(o):
    ad = o.animation_data
    if not ad or not ad.action: return []
    try:
        return list(ad.action.fcurves)
    except AttributeError:
        out = []
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
        return out

def set_interp(o, kind='LINEAR'):
    ad = o.animation_data
    if not ad or not ad.action: return
    fcs = []
    try:
        fcs = list(ad.action.fcurves)
    except AttributeError:   # Blender 5 layered actions
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs += list(cb.fcurves)
    for fc in fcs:
        for kp in fc.keyframe_points: kp.interpolation = kind

# ======================= BUILD =======================
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, F_END
    sc.render.fps = FPS
    sc.render.engine = 'CYCLES'
    sc.unit_settings.system = 'METRIC'
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.cycles.seed = 1729
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = -0.55

    clay = mat_clay(); brass = mat_brass(); brass_dark = mat_brass('Brass_Patina', dark=True)
    steel = mat_simple('Blackened_Steel', '#1C1D1F', 0.38, metal=1.0, noise_scale=400, var=0.15)
    wire_m = mat_simple('Wire_Steel', '#D4D7DC', 0.14, metal=1.0)
    slate_tex = try_polyhaven('smooth_concrete_floor')      # honed dark board (tinted)
    lime_tex = try_polyhaven('beige_wall_001')               # warm limestone-like table
    wal_tex = try_polyhaven('natural_walnut_veneer')
    slate = mat_pbr('Slate_Board', slate_tex, lambda: mat_simple('Slate_Board', '#3A3F44', 0.6, noise_scale=90, bump_s=0.25, var=0.25),
                    scale=3.0, tint=hex_lin('#4A4E55'))
    lime = mat_pbr('Limestone', lime_tex, lambda: mat_simple('Limestone', '#B9AE9C', 0.72, noise_scale=40, bump_s=0.2, var=0.3), scale=2.0)
    walnut = mat_pbr('Walnut_Satin', wal_tex, mat_walnut, scale=8.0, tint=hex_lin('#9A7A62'))
    assets = {'textures': {'slate': slate_tex, 'limestone': lime_tex, 'walnut': wal_tex,
                           'note': 'Poly Haven CC0 when available; procedural fallback otherwise'}, 'fonts': 'Blender built-in Bfont (GPL-compatible)'}

    # ---- set: limestone table + slate work board ----
    table = prim_box('Limestone_Table', 1.4, 1.0, 0.04, lime); table.location = (0, 0.15, -0.006 - 0.02)
    board = prim_box('Slate_Board', 0.30, 0.20, 0.006, slate, bevel=0.0012); board.location = (0.0, -0.005, -0.003)

    # ---- slab: whole (pressing) + two pre-split halves ----
    me_w, rest_w, _ = build_block('Slab_Whole')
    add_attr(me_w, 'rest_d', (SL_Z - rest_w[:, 2]) / SL_Z); add_attr(me_w, 'cut_face', np.zeros(len(rest_w)))
    frames = [rest_w.copy()] + [deform(rest_w, f) for f in range(1 - PRE, F_PRESS_END + 2)]   # sample 0 = untouched; sample i <-> time i - PRE
    write_pc2(ROOT / 'cache' / 'slab_whole.pc2', frames)
    set_points(me_w, frames[0]); smooth_mesh(me_w)
    whole = obj('Slab_Whole', me_w, clay)
    mc = whole.modifiers.new('press_cache', 'MESH_CACHE'); mc.cache_format = 'PC2'
    mc.filepath = '//cache/slab_whole.pc2'; mc.frame_start = 1.0
    mc.play_mode = 'CUSTOM'; mc.time_mode = 'FRAME'
    def press_time(f):                  # which pressing moment the whole slab shows at frame f
        if f <= F_PRESS_END: return f
        if f < F_NEW0: return F_PRESS_END + 1
        if f < F_LAND1: return -PRE          # -> sample 0: untouched fresh slab
        return f - F_END                # -20 .. 0, flows into frame 1
    for f in range(1, F_END + 2):
        mc.eval_frame = press_time(f) + PRE      # eval_frame == 0-based sample index (verified by mccheck)
        whole.keyframe_insert('modifiers["press_cache"].eval_frame', frame=f)
    whole.modifiers.new('subsurf', 'SUBSURF').levels = 0
    whole.modifiers['subsurf'].render_levels = 1

    halves = {}
    for side in ('back', 'front'):
        me, rest, cut = build_block(f'Slab_{side}', keep=side)
        add_attr(me, 'rest_d', (SL_Z - rest[:, 2]) / SL_Z); add_attr(me, 'cut_face', cut)
        final = deform(rest, F_PRESS_END + 1)
        # wire drag: top lip 0.4 mm down within 1.2 mm of the cut
        n2 = np.array([math.sin(CUT_ANG), -math.cos(CUT_ANG)])
        dist = np.abs((rest[:, :2] - CUT_C) @ n2)
        final[:, 2] -= 0.4 * np.exp(-(dist / 1.2) ** 2) * np.clip(1 - (SL_Z - rest[:, 2]) / 3.0, 0, 1)
        set_points(me, final); smooth_mesh(me)
        o = obj(f'Slab_{side.title()}', me, clay)
        sm = o.modifiers.new('subsurf', 'SUBSURF'); sm.levels = 0; sm.render_levels = 1
        halves[side] = o

    # visibility swap under the wire at F_WIRE_IN
    vis_keys = {whole: [(F_WIRE_IN - 1, True), (F_WIRE_IN, False), (F_NEW0 - 1, False), (F_NEW0, True)],
                halves['back']: [(F_WIRE_IN - 1, False), (F_WIRE_IN, True)],
                halves['front']: [(F_WIRE_IN - 1, False), (F_WIRE_IN, True)]}
    for o, keys in vis_keys.items():
        for f, v in keys:
            o.hide_render = not v; o.hide_viewport = not v
            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    # loop transition: a fresh slab slides in from the left and pushes the cut halves out to the right
    PUSH = 0.27
    for f, x in ((1, 0.0), (F_WIRE_IN, 0.0), (F_NEW0, -PUSH), (F_NEW1, 0.0)):   # moves only while hidden (186-299)
        whole.location = (x, 0, 0); whole.keyframe_insert('location', frame=f)
    hb = halves['back']
    for f, x in ((F_NEW0 + 12, 0.0), (F_NEW1 + 4, PUSH)):
        hb.location = (x, 0, 0); hb.keyframe_insert('location', frame=f)
    # front half slides toward camera along the cut normal, with a small yaw and settle
    fr = halves['front']
    n3 = (math.sin(CUT_ANG), -math.cos(CUT_ANG))
    for f, s, yaw in ((F_CUT_END + 2, 0.0, 0.0), (F_SLIDE_END - 6, 1.03, 3.2), (F_SLIDE_END, 1.0, 3.0)):
        fr.location = (n3[0] * SLIDE * s / 1000, n3[1] * SLIDE * s / 1000, 0.0)
        fr.rotation_euler = (0, 0, math.radians(yaw))
        fr.keyframe_insert('location', frame=f); fr.keyframe_insert('rotation_euler', frame=f)
    base_loc = tuple(fr.location)
    for f, dx in ((F_NEW0 + 10, 0.0), (F_NEW1 + 4, PUSH)):
        fr.location = (base_loc[0] + dx, base_loc[1], 0); fr.keyframe_insert('location', frame=f)
    for o in (whole, halves['back'], halves['front']):
        for fc in fcurves_of(o):
            if fc.data_path.startswith('hide') or 'eval_frame' in fc.data_path:
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT' if fc.data_path.startswith('hide') else 'LINEAR'

    # brand letters on the cartouche floor (raised 0.6 mm from the 1.2 mm recess -> top 0.6 mm below surface)
    letters = text_mesh('Brand_Letters', 'satisfy.exe', 0.0042, 0.0006, clay)
    # rest_d for letters ~ top layer colour
    add_attr(letters.data, 'rest_d', np.full(len(letters.data.vertices), 0.02)); add_attr(letters.data, 'cut_face', np.zeros(len(letters.data.vertices)))
    letters.rotation_euler = (0, 0, math.radians(90))     # read along y (die axis)
    letters.location = ((X_START + CART_U) / 1000, CART_Y / 1000, (SL_Z - 1.2 + 0.3) / 1000)
    letters.parent = None
    # the letters belong to the front half after the cut
    side_val = (np.array([X_START + CART_U, CART_Y]) - CUT_C) @ np.array([math.sin(CUT_ANG), -math.cos(CUT_ANG)])
    if side_val > 0:
        letters.parent = fr

    # ---- die roller ----
    yaw_root = bpy.data.objects.new('Roller_Rig', None); sc.collection.objects.link(yaw_root)
    nth, ny_ = 720, 220
    die_len = 110.0
    bm = bmesh.new()
    th = np.linspace(0, 2 * math.pi, nth, endpoint=False); ys = np.linspace(-die_len / 2, die_len / 2, ny_)
    TH, YY = np.meshgrid(th, ys)
    a = -TH                                    # local angle a = -u/R -> u = -a*R  (see derivation in qc_notes)
    u = np.mod(-a * R_BASE, C_ROLL)
    rr = R_BASE + groove(u, YY) * (np.abs(YY) < 41.5)
    # mirror: the die is the negative of the clay; ribs stand out where grooves are cut
    X = -np.sin(a) * rr; Z = -np.cos(a) * rr
    vs = [[bm.verts.new((X[j, i], YY[j, i], Z[j, i])) for i in range(nth)] for j in range(ny_)]
    for j in range(ny_ - 1):
        for i in range(nth):
            bm.faces.new((vs[j][i], vs[j][(i + 1) % nth], vs[j + 1][(i + 1) % nth], vs[j + 1][i]))
    for j in (0, ny_ - 1):
        bm.faces.new(vs[j] if j == ny_ - 1 else list(reversed(vs[j])))
    me = bpy.data.meshes.new('Die_Roller'); bm.to_mesh(me); bm.free()
    me.vertices.foreach_set('co', (np.array([v.co[:] for v in me.vertices]) / 1000).astype(np.float32).ravel())
    smooth_mesh(me)
    die = obj('Die_Roller', me, brass, parent=yaw_root)
    # end collars + axle + engraved brand on left collar face (camera side, -y)
    for sgn in (-1, 1):
        col = prim_cyl(f'Collar_{"L" if sgn < 0 else "R"}', 0.0195, 0.008, 96, brass_dark)
        col.rotation_euler = (math.radians(90), 0, 0); col.location = (0, sgn * (die_len / 2 + 4) / 1000, 0); col.parent = die
    engr = text_mesh('Collar_Engraving', 'satisfy.exe', 0.0026, 0.0002, brass)
    engr.rotation_euler = (math.radians(90), 0, 0); engr.location = (0, -(die_len / 2 + 8.1) / 1000, -0.009); engr.parent = die
    axle = prim_cyl('Axle', 0.004, 0.150, 32, steel); axle.rotation_euler = (math.radians(90), 0, 0); axle.parent = yaw_root
    # yoke arms rise up-and-back to a walnut handle out of frame
    for sgn in (-1, 1):
        arm = prim_box(f'Yoke_{sgn}', 0.004, 0.003, 0.26, steel, bevel=0.0006)
        arm.location = (0.0, sgn * 0.071 + 0.106, 0.075); arm.rotation_euler = (math.radians(-55), 0, 0); arm.parent = yaw_root
    grip = prim_cyl('Walnut_Grip', 0.012, 0.16, 48, walnut); grip.rotation_euler = (math.radians(90), 0, 0)
    grip.location = (0.0, 0.213, 0.15); grip.parent = yaw_root

    for f in range(1, F_LIFT_END + 12):
        x = roller_x(f)
        yaw_root.location = (x / 1000, 0, (SL_Z + R_BASE + roller_lift(f)) / 1000)
        yaw_root.keyframe_insert('location', frame=f)
        travel = (min(x, X_START + TRAVEL) - X_START) + (0 if f <= F_PRESS_END else 0)
        rot = travel / R_BASE + (0 if f <= F_PRESS_END else (x - X_START - TRAVEL) / R_BASE * 0.6)
        die.rotation_euler = (0, rot, 0); die.keyframe_insert('rotation_euler', frame=f)
    # loop transition: roller waits off-frame above-left, lands, then rolls into the frame-1 state
    x0 = roller_x(1 - PRE)
    z_c = (SL_Z + R_BASE) / 1000
    for f in range(F_LIFT_END + 12, F_END + 2):
        if f < F_LAND0:
            loc = (x0 / 1000, 0, 0.26); rot = (x0 - X_START) / R_BASE
        elif f < F_LAND1:
            k = ease_io((f - F_LAND0) / (F_LAND1 - F_LAND0)); loc = (x0 / 1000, 0, 0.26 + (z_c - 0.26) * (1 - (1 - k) ** 2)); rot = (x0 - X_START) / R_BASE
        else:
            tt = min(f - F_END, 1)          # -20 .. 0 (frame 361 == frame 1)
            xx = roller_x(tt); loc = (xx / 1000, 0, z_c); rot = (xx - X_START) / R_BASE
        yaw_root.location = loc; yaw_root.keyframe_insert('location', frame=f)
        die.rotation_euler = (0, rot, 0); die.keyframe_insert('rotation_euler', frame=f)
    set_interp(yaw_root, 'LINEAR'); set_interp(die, 'LINEAR')

    # ---- wire cutter: taut wire in a steel bow, descends along the cut line ----
    cutter = bpy.data.objects.new('Wire_Cutter', None); sc.collection.objects.link(cutter)
    span = 0.21
    wire = prim_cyl('Wire', 0.0008, span, 24, wire_m); wire.rotation_euler = (0, math.radians(90), 0); wire.parent = cutter
    for sgn in (-1, 1):
        tg = prim_cyl(f'Toggle_{sgn}', 0.005, 0.03, 48, brass); tg.location = (sgn * span / 2, 0, 0.0); tg.parent = cutter
        rod = prim_cyl(f'Bow_Rod_{sgn}', 0.0011, 0.30, 16, wire_m); rod.location = (sgn * span / 2, 0, 0.165); rod.parent = cutter
    bar = prim_cyl('Bow_Handle', 0.011, span + 0.03, 48, walnut); bar.rotation_euler = (0, math.radians(90), 0)
    bar.location = (0, 0, 0.31); bar.parent = cutter
    cutter.rotation_euler = (0, 0, CUT_ANG)
    cx, cy = CUT_C / 1000
    def wire_z(f):
        if f < F_LIFT_END - 10: return 0.40
        if f <= F_WIRE_IN: return 0.40 + (SL_Z / 1000 + 0.0009 - 0.40) * ease_io((f - (F_LIFT_END - 10)) / (F_WIRE_IN - F_LIFT_END + 10)) ** 0.7
        if f <= F_CUT_END:
            t = (f - F_WIRE_IN) / (F_CUT_END - F_WIRE_IN)
            return (SL_Z / 1000 + 0.0009) * (1 - (1 - (1 - t) ** 1.7))      # decelerating slice
        t = min(1.0, (f - F_CUT_END - 2) / 22)
        return -0.0002 + 0.42 * ease_io(max(t, 0)) if f > F_CUT_END + 2 else -0.0002
    for f in range(1, F_END + 1):
        cutter.location = (cx, cy, wire_z(f)); cutter.keyframe_insert('location', frame=f)
    set_interp(cutter, 'LINEAR')

    # ---- lighting: blind-slat raking sun (rig A) ----
    sun_d = bpy.data.lights.new('Key_Sun', 'SUN'); sun_d.energy = 14.0; sun_d.angle = math.radians(1.2)
    sun_d.color = (1.0, 0.86, 0.70)
    sun = bpy.data.objects.new('Key_Sun', sun_d); sc.collection.objects.link(sun)
    elev, azim = math.radians(13), math.radians(148)     # from left-back (camera is front-right)
    dirv = np.array([math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)])   # toward the sun
    # blind slats: bars perpendicular to the sun ray, stacked across it, rotated 30 deg for diagonal stripes
    from mathutils import Matrix, Vector as V
    d = V(dirv.tolist()).normalized()
    h = d.cross(V((0, 0, 1))).normalized()
    h = Matrix.Rotation(math.radians(30), 3, d) @ h
    v = h.cross(d).normalized()
    rot = Matrix((h, v, d)).transposed().to_4x4()
    p0 = d * 0.45
    sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for i in range(-30, 31):
        s = prim_box(f'Slat_{i}', 1.2, 0.0062, 0.003, steel)
        s.matrix_world = Matrix.Translation(p0 + v * (i * 0.0125)) @ rot
        s.visible_camera = False; s.visible_glossy = False
    fill_d = bpy.data.lights.new('Fill_Cool', 'AREA'); fill_d.shape = 'RECTANGLE'; fill_d.size = 0.6; fill_d.size_y = 0.4
    fill_d.energy = 0.35; fill_d.color = (0.82, 0.88, 1.0)
    fill = bpy.data.objects.new('Fill_Cool', fill_d); sc.collection.objects.link(fill)
    fill.location = (0.25, -0.45, 0.45); fill.rotation_euler = (math.radians(50), 0, math.radians(30))
    rim_d = bpy.data.lights.new('Rim_Warm', 'AREA'); rim_d.size = 0.25; rim_d.energy = 2.5; rim_d.color = (1.0, 0.78, 0.55)
    rim = bpy.data.objects.new('Rim_Warm', rim_d); sc.collection.objects.link(rim)
    rim.location = (-0.30, 0.35, 0.20); rim.rotation_euler = (math.radians(-60), 0, math.radians(-140))
    card_d = bpy.data.lights.new('Reflection_Card', 'AREA'); card_d.shape = 'RECTANGLE'; card_d.size = 0.5; card_d.size_y = 0.12
    card_d.energy = 0.8
    card = bpy.data.objects.new('Reflection_Card', card_d); sc.collection.objects.link(card)
    card.location = (0.05, -0.10, 0.42); card.rotation_euler = (0, 0, 0)
    try:
        card.visible_camera = False
    except Exception:
        pass
    world = bpy.data.worlds.new('World'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.012, 0.011, 0.010, 1); bg.inputs['Strength'].default_value = 1.0

    # ---- camera: locked, 70 mm, front-right three-quarter ----
    cam_d = bpy.data.cameras.new('Camera'); cam_d.lens = 70; cam_d.sensor_fit = 'HORIZONTAL'; cam_d.sensor_width = 36
    cam_d.clip_start = 0.01; cam_d.clip_end = 5
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 11.0
    cam = bpy.data.objects.new('Camera', cam_d); sc.collection.objects.link(cam); sc.camera = cam
    target = np.array([0.004, -0.004, 0.012])
    az, el, dist = math.radians(-58), math.radians(41), 0.37
    pos = target + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    cam.location = tuple(pos)
    look = target - pos
    from mathutils import Vector
    cam.rotation_euler = Vector(look.tolist()).to_track_quat('-Z', 'Y').to_euler()
    cam_d.shift_y = 0.0
    focus = bpy.data.objects.new('Focus', None); sc.collection.objects.link(focus); focus.location = tuple(target)
    cam_d.dof.focus_object = focus

    # ---- events for sound ----
    events = [{'frame': 1, 'type': 'press_start', 'intensity': 0.6}]
    for f in range(1, F_PRESS_END + 1, 5):
        events.append({'frame': f, 'type': 'press_roll', 'intensity': 0.35 + 0.25 * f / F_PRESS_END})
    for k in range(int(96 // ROW_P) + 1):
        u_rel = (k + 0.5) * ROW_P + 7.0                    # trailing-edge release of row k
        xr = X_START + u_rel
        fr_ = next((f for f in range(1, F_PRESS_END + 1) if roller_x(f) >= xr), None)
        if fr_:
            events.append({'frame': fr_, 'type': 'row_release', 'intensity': 0.55 + 0.04 * k, 'pan': -0.3 + 0.06 * k})
    fc = next(f for f in range(1, F_PRESS_END + 1) if roller_x(f) >= X_START + CART_U + 5)
    events.append({'frame': fc, 'type': 'cartouche_press', 'intensity': 0.8})
    events += [{'frame': F_PRESS_END + 1, 'type': 'settle_click', 'intensity': 0.6},
               {'frame': F_PRESS_END + 6, 'type': 'lift_glide', 'intensity': 0.4},
               {'frame': F_WIRE_IN, 'type': 'wire_contact', 'intensity': 0.5}]
    for f in range(F_WIRE_IN + 2, F_CUT_END, 6):
        events.append({'frame': f, 'type': 'wire_slice', 'intensity': 0.7 - 0.4 * (f - F_WIRE_IN) / (F_CUT_END - F_WIRE_IN)})
    events += [{'frame': F_CUT_END, 'type': 'cut_complete', 'intensity': 0.5},
               {'frame': F_CUT_END + 3, 'type': 'slab_slide', 'intensity': 0.6},
               {'frame': F_SLIDE_END - 2, 'type': 'slide_stop', 'intensity': 0.55}]
    events += [{'frame': F_NEW0 + 2, 'type': 'slab_slide', 'intensity': 0.65}, {'frame': F_NEW0 + 12, 'type': 'press_roll', 'intensity': 0.4},
               {'frame': F_NEW1, 'type': 'slide_stop', 'intensity': 0.6}, {'frame': F_LAND1, 'type': 'settle_click', 'intensity': 0.55}]
    for f in range(F_LAND1 + 2, F_END + 1, 5):
        events.append({'frame': f, 'type': 'press_roll', 'intensity': 0.35})
    events.sort(key=lambda e: e['frame'])
    (ROOT / 'events.json').write_text(json.dumps({'fps': FPS, 'frames': F_END, 'events': events}, indent=1))

    for k in ('slate', 'limestone', 'walnut'):
        t = assets['textures'][k]
        if t:
            assets['textures'][k] = {kk: (os.path.relpath(v, ROOT) if isinstance(v, str) and os.path.exists(v) else v) for kk, v in t.items()}
    assets['cache_sha256'] = hashlib.sha256((ROOT / 'cache' / 'slab_whole.pc2').read_bytes()).hexdigest()
    assets['blender'] = bpy.app.version_string
    (ROOT / 'assets.json').write_text(json.dumps(assets, indent=1))

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
    import satlib
    for m in bpy.data.materials:
        if m.use_nodes and not any(s in m.name for s in ('Slat', 'Shadow')):
            satlib.add_imperfections(m, dust=0.12 if 'Clay' in m.name else 0.22)
    sc.frame_set(1)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / OUT if not os.path.isabs(OUT) else OUT), relative_remap=True)
    print(f'BUILD_OK STRATA_BUILD_OK blender={bpy.app.version_string} verts_whole={len(rest_w)} frames_cached={len(frames)}')

main()
