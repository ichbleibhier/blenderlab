"""POPUPCARD-01 - Pop-up Castle Card (satisfy.exe factory job).

A heavy cream card lies on a walnut desk-tray, hinged at its spine. A brass lifter arm behind the spine raises the back
page from flat to upright; as it rises, four parallel-fold paper layers stand up between the pages - a hedge, the
castle wall with its gate, two towers with red roofs, and blue hills - in front of a printed dawn sky. The card opens
(payoff: the whole castle standing, held 1.6 s), then the lifter lowers the page again and every layer folds flat
between the pages (slow, visible reset). Frame 1 is mid-opening.

Each layer is a rigid parallel fold: a front panel parallel to the back page and a top panel parallel to the base,
creased at distance d along the base and h up the back page, so for page angle phi its corners are d*b, h*u(phi),
and d*b + h*u(phi). Silhouette tops are cut with alpha maps rasterised at build time. Rigid keyframes + shape keys
free: every panel is a mesh moved by keyed transforms. T1. 8 s (the 7-8 s completion test).
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh, mathutils
from mathutils import Vector, Matrix

FPS, F = 30, 240
c = L.start(fps=FPS, frames=F, seed=1717)
CW = 0.200                                  # card width (along the spine, x)
CD = 0.200                                  # page depth (spine -> edge): every layer folds flat inside the card
PT = 0.0006                                 # card thickness
Z_BASE = 0.020                              # card base page top (on a walnut tray)

# ---------------- timing (program frames) ----------------
OPEN0, OPEN1 = 0, 80
HOLD1 = OPEN1 + 48                          # payoff hold 1.6 s
CLOSE1 = HOLD1 + 88
OFF = 40                                    # frame 1 = mid-opening
assert CLOSE1 < F - 20
def g_of(f): return (f - 1 + OFF) % F
def phi(f):
    g = g_of(f)
    if g < OPEN1: u = g / OPEN1; return math.radians(90) * (u * u * (3 - 2 * u))
    if g < HOLD1: return math.radians(90)
    if g < CLOSE1: u = (g - HOLD1) / (CLOSE1 - HOLD1); return math.radians(90) * (1 - u * u * (3 - 2 * u))
    return 0.0
def loop_state(f): return [phi(f)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
B_DIR = Vector((0, -1, 0))
def u_dir(p): return Vector((0, -math.cos(p), math.sin(p)))

# ---------------- artwork (rasterised colour/alpha maps) ----------------
PAL = {'hedge': '#3F6B3A', 'hedge2': '#2F5530', 'stone': '#B9B2A4', 'stone2': '#8E877A', 'gate': '#4A3424', 'roof': '#A83A2C',
       'tower': '#CFC7B6', 'hill': '#5E7FA0', 'hill2': '#47667F', 'flag': '#E3B341', 'window': '#2A2420'}
def raster(name, w_px, h_px, painter):
    xs = (np.arange(w_px) + 0.5) / w_px; ys = (np.arange(h_px) + 0.5) / h_px
    X, Y = np.meshgrid(xs, ys)                 # row 0 = bottom (crease)
    rgb = np.zeros((h_px, w_px, 3), np.float32); a = np.zeros((h_px, w_px), np.float32)
    painter(X, Y, rgb, a)
    img = bpy.data.images.new(name, w_px, h_px, alpha=True)
    px = np.concatenate([rgb, a[..., None]], axis=2).astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    path = str(c.root / 'cache' / f'{name}.png'); img.filepath_raw = path; img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)
    img = bpy.data.images.load(path); img.colorspace_settings.name = 'sRGB'; img.alpha_mode = 'STRAIGHT'; img.pack()
    return img
def col(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def fill(rgb, a, mask, hexc):
    rgb[mask] = col(hexc); a[mask] = 1.0
def poly_mask(X, Y, P):
    inside = np.zeros_like(X, bool)
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
        inside ^= ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1 + 1e-12) + x1)
    return inside
# layer spec: (name, d, h, extra height e above the top crease, x0, x1, painter)
def paint_hedge(X, Y, rgb, a):
    base = Y < 0.62
    bumps = Y < 0.62 + 0.32 * np.abs(np.sin(X * math.pi * 11)) ** 0.6
    fill(rgb, a, base | bumps, PAL['hedge'])
    fill(rgb, a, (base | bumps) & (np.sin(X * 90 + Y * 40) > 0.6), PAL['hedge2'])
def paint_wall(X, Y, rgb, a):
    body = Y < 0.80
    cren = (Y < 0.97) & (np.mod(X * 18, 1.0) < 0.55)
    fill(rgb, a, body | cren, PAL['stone'])
    brick = (np.mod(Y * 14, 1.0) < 0.08) | (np.mod(X * 30 + 0.5 * np.floor(Y * 14), 1.0) < 0.04)
    fill(rgb, a, (body | cren) & brick, PAL['stone2'])
    gate = poly_mask(X, Y, [(0.44, 0.0), (0.56, 0.0), (0.56, 0.40), (0.50, 0.52), (0.44, 0.40)])
    fill(rgb, a, gate, PAL['gate'])
def paint_towers(X, Y, rgb, a):
    for cx in (0.27, 0.73):
        body = (np.abs(X - cx) < 0.085) & (Y < 0.70)
        fill(rgb, a, body, PAL['tower'])
        fill(rgb, a, body & ((np.mod(Y * 16, 1.0) < 0.07) | (np.mod(X * 40 + 0.5 * np.floor(Y * 16), 1.0) < 0.05)), PAL['stone2'])
        roof = poly_mask(X, Y, [(cx - 0.11, 0.70), (cx + 0.11, 0.70), (cx, 0.95)])
        fill(rgb, a, roof, PAL['roof'])
        win = poly_mask(X, Y, [(cx - 0.02, 0.38), (cx + 0.02, 0.38), (cx + 0.02, 0.50), (cx, 0.54), (cx - 0.02, 0.50)])
        fill(rgb, a, win, PAL['window'])
        pole = (np.abs(X - cx) < 0.004) & (Y > 0.94) & (Y < 1.0)
        fill(rgb, a, pole, PAL['window'])
        flag = poly_mask(X, Y, [(cx + 0.004, 0.99), (cx + 0.06, 0.975), (cx + 0.004, 0.955)])
        fill(rgb, a, flag, PAL['flag'])
    keep = (np.abs(X - 0.5) < 0.17) & (Y < 0.55)
    fill(rgb, a, keep, PAL['tower'])
    fill(rgb, a, keep & (np.mod(Y * 16, 1.0) < 0.07), PAL['stone2'])
def paint_hills(X, Y, rgb, a):
    ridge = 0.55 + 0.25 * np.sin(X * 6.0 + 0.6) + 0.12 * np.sin(X * 15.0 + 1.3)
    fill(rgb, a, Y < ridge, PAL['hill'])
    ridge2 = 0.35 + 0.15 * np.sin(X * 9.0 + 2.0)
    fill(rgb, a, Y < ridge2, PAL['hill2'])
LAYERS = [
    ('Hills',  0.030, 0.100, 0.040, 0.010, 0.190, paint_hills),
    ('Towers', 0.058, 0.074, 0.062, 0.040, 0.160, paint_towers),
    ('Wall',   0.086, 0.046, 0.012, 0.025, 0.175, paint_wall),
    ('Hedge',  0.112, 0.020, 0.012, 0.012, 0.188, paint_hedge),
]
# nesting: closed, every layer lies flat between the pages; a layer must fit under the back page: d + h <= CD
for nm, d, h, e, x0, x1, _ in LAYERS:
    assert d + h + e <= CD + 1e-9, nm

# ---------------- materials ----------------
def paper_mat(name, img=None, hexc='#EFE6D2', alpha=False):
    m, nt, b = L.nodes_mat(f'Card_{name}')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 600.0; ns.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    if img is not None:
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = img; im.interpolation = 'Linear'; im.extension = 'CLIP'
        nt.links.new(tc.outputs['UV'], im.inputs['Vector'])
        mx = L.mix_rgb(nt, 'MULTIPLY', 0.10); nt.links.new(im.outputs['Color'], mx.inputs['A']); nt.links.new(ns.outputs['Color'], mx.inputs['B'])
        nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        if alpha:
            if hasattr(m, 'blend_method'): m.blend_method = 'HASHED'
            nt.links.new(im.outputs['Alpha'], b.inputs['Alpha'])
    else:
        mx = L.mix_rgb(nt, 'MULTIPLY', 0.10); mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(ns.outputs['Color'], mx.inputs['B'])
        nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.05
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.15
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.0002
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
def paint_sky(X, Y, rgb, a):
    top, low = col('#8FB4D6'), col('#F3D9B0')
    t = np.clip(Y, 0, 1)[..., None]
    rgb[:] = low * (1 - t) + top * t; a[:] = 1.0
    sun = np.hypot((X - 0.72) * 1.4, Y - 0.40) < 0.10
    rgb[sun] = col('#F6C56A')
    for cy, cx, s in ((0.78, 0.25, 0.10), (0.70, 0.42, 0.07), (0.86, 0.60, 0.08)):
        cl = (np.hypot((X - cx) / 1.8, Y - cy) < s * 0.45)
        rgb[cl] = col('#F7F1E6')
def paint_ground(X, Y, rgb, a):
    rgb[:] = col('#9DB07A'); a[:] = 1.0
    path = np.abs(X - 0.5) < 0.04 + 0.10 * Y
    rgb[path] = col('#D8C49A')
sky_img = raster('popup_sky', 512, 360, paint_sky)
ground_img = raster('popup_ground', 512, 360, paint_ground)
m_sky = paper_mat('Sky', sky_img); m_ground = paper_mat('Ground', ground_img); m_cover = paper_mat('Cover_Linen', hexc='#2E4A63')
layer_m = {}
for nm, d, h, e, x0, x1, painter in LAYERS:
    hpx = int(360 * (h + e) / 0.10) + 8
    layer_m[nm] = paper_mat(nm, raster(f'popup_{nm.lower()}', 512, hpx, painter), alpha=True)
    layer_m[nm + '_top'] = paper_mat(nm + '_Top', hexc={'Hills': '#47667F', 'Towers': '#8E877A', 'Wall': '#8E877A', 'Hedge': '#2F5530'}[nm])
walnut = L.mat_pbr(c, 'Tray_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Tray_Walnut'), scale=4.0, normal=0.5,
                   tint=L.hex_lin('#3A2418'), rough_mul=1.15)
brass = L.mat_metal('Lifter_Brass', '#C9A055', rough=(0.22, 0.32), aniso=0.2, recess_hex='#5E4520')
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#4A1F22', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
recolour(leather, '#142236', keep=0.25)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06

# ---------------- geometry ----------------
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.6, -0.015)
wall = L.box('Back_Wall', 2.4, 0.03, 1.2, leather); wall.location = (0, 0.22, 0.6)
tray = L.box('Walnut_Tray', CW + 0.050, CD + 0.060, Z_BASE, walnut, bevel=0.003); tray.location = (0, -CD / 2 - 0.010, Z_BASE / 2)
L.engrave_brand(c, tray, (0.0, -CD - 0.040 - 0.0001, Z_BASE / 2), (math.radians(90), 0, 0), size=0.0060, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))
def quad(name, mat, P0, P1, P2, P3, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), thick=PT):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new(p) for p in (P0, P1, P2, P3)]; fc = bm.faces.new(vs)
    for lp, uv in zip(fc.loops, uvs): lp[uvl].uv = uv
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = L.link(name, me, mat)
    if thick: so = ob.modifiers.new('thick', 'SOLIDIFY'); so.thickness = thick; so.offset = -1.0
    return ob
SP = Vector((0, 0, Z_BASE + PT))            # spine line (at x = 0 .. along x)
x_l, x_r = -CW / 2, CW / 2
# base page (ground art up) and its linen cover
base = quad('Page_Base', m_ground, Vector((x_l, -CD, Z_BASE + PT)), Vector((x_r, -CD, Z_BASE + PT)), Vector((x_r, 0, Z_BASE + PT)), Vector((x_l, 0, Z_BASE + PT)),
            uvs=((0, 0), (1, 0), (1, 1), (0, 1)))
# back page: an object hinged on the spine; its local -y axis is the page direction (rotates about x)
hinge = L.empty('Back_Hinge'); hinge.location = SP
back = quad('Page_Back', m_sky, Vector((x_l, 0, 0.0)), Vector((x_r, 0, 0.0)), Vector((x_r, -CD, 0.0)), Vector((x_l, -CD, 0.0)),
            uvs=((0, 0), (1, 0), (1, 1), (0, 1)), thick=0)          # art faces the base when closed, the camera when open
back.parent = hinge
cover = quad('Page_Back_Cover', m_cover, Vector((x_l, -CD, 0.0009)), Vector((x_r, -CD, 0.0009)), Vector((x_r, 0, 0.0009)), Vector((x_l, 0, 0.0009)), thick=0)
cover.parent = hinge
edge = L.box('Page_Back_Edge', CW, CD, 0.0008, L.mat_simple('Card_Edge', '#EFE6D2', 0.85)); edge.parent = hinge; edge.location = (0, -CD / 2, 0.00045)
edge.scale = (0.999, 0.999, 1.0)
# hinge angle: page lies on the base (pointing -y) at phi=0, upright at 90 deg -> rotation about x by +phi... direction u = (0,-cos, sin)
L.bake_transform(hinge, lambda f: (None, (-phi(f), 0, 0), None), 1, F + 1)      # page direction u = (0, -cos phi, sin phi)

# layers: each has a front panel (parallel to the back page) and a top panel (parallel to the base), plus the cut silhouette above
def layer_geom(d, h, e, p):
    b = B_DIR; u = u_dir(p)
    Pb = SP + b * d; Pu = SP + u * h; Q = Pb + u * h
    return Pb, Pu, Q, u
layer_objs = []
for nm, d, h, e, x0, x1, painter in LAYERS:
    xa, xb = -CW / 2 + x0, -CW / 2 + x1
    # build at phi = 90 (open) in world space, then animate per-vertex via a mesh cache (rigid per panel)
    def verts_at(p, d=d, h=h, e=e, xa=xa, xb=xb):
        Pb, Pu, Q, u = layer_geom(d, h, e, p)
        T = Q + u * e
        front = [Vector((xa, Pb.y, Pb.z)), Vector((xb, Pb.y, Pb.z)), Vector((xb, T.y, T.z)), Vector((xa, T.y, T.z))]
        top = [Vector((xa, Q.y, Q.z)), Vector((xb, Q.y, Q.z)), Vector((xb, Pu.y, Pu.z)), Vector((xa, Pu.y, Pu.z))]
        return front, top
    fr0, tp0 = verts_at(math.radians(90))
    fo = quad(f'Layer_{nm}_Front', layer_m[nm], *fr0, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), thick=0)
    to = quad(f'Layer_{nm}_Top', layer_m[nm + '_top'], *tp0, thick=0)
    for ob, idx in ((fo, 0), (to, 1)):
        frames = []
        for f in range(1, F + 2):
            vv = verts_at(phi(f))[idx]
            frames.append(np.array([tuple(v) for v in vv], np.float32))
        L.add_mesh_cache(c, ob, ob.name, frames)          # first: the cache needs the 4 original vertices
        so = ob.modifiers.new('thick', 'SOLIDIFY'); so.thickness = PT; so.offset = 0.0
    layer_objs.append((fo, to))
# brass lifter: an arm on the spine axis behind the card, pushing the back page from behind
lift_piv = L.empty('Lifter'); lift_piv.location = (CW / 2 - 0.020, 0.004, Z_BASE + PT)
arm = L.box('Lifter_Arm', 0.006, 0.090, 0.003, brass, bevel=0.0008); arm.parent = lift_piv; arm.location = (0, -0.045, -0.0035)
knuckle = L.cyl('Lifter_Knuckle', 0.0045, 0.012, 24, brass); knuckle.rotation_euler = (0, math.radians(90), 0); knuckle.parent = lift_piv
for s_ in (-1, 1):
    k2 = L.cyl(f'Hinge_Knuckle_{s_}', 0.0040, 0.020, 24, brass); k2.rotation_euler = (0, math.radians(90), 0)
    k2.location = (s_ * (CW / 2 - 0.050), 0.0035, Z_BASE + PT)
L.bake_transform(lift_piv, lambda f: (None, (-phi(f), 0, 0), None), 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
events = []
for g in range(OPEN0 + 2, OPEN1, 10):
    events.append({'frame': fr(g), 'type': 'paper_rustle', 'intensity': 0.45})
for g, n in ((22, 0), (40, 4), (56, 7), (70, 12)):
    events.append({'frame': fr(g), 'type': 'layer_snap', 'intensity': 0.45, 'pitch': 2 ** (n / 12)})
events.append({'frame': fr(OPEN1), 'type': 'page_stop', 'intensity': 0.55})
events.append({'frame': fr(OPEN1 + 6), 'type': 'castle_chime', 'intensity': 0.7})
for g in range(HOLD1 + 2, CLOSE1, 10):
    events.append({'frame': fr(g), 'type': 'paper_fold', 'intensity': 0.4})
events.append({'frame': fr(CLOSE1), 'type': 'card_close', 'intensity': 0.5})
events.append({'frame': fr(CLOSE1 + 10), 'type': 'lifter_tick', 'intensity': 0.4})
events.append({'frame': fr(F - 4), 'type': 'lifter_tick', 'intensity': 0.4})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(1.1, 0.55), window_loc=(-0.64, -1.2, 0.60), mullions=False,
                    kelvin_key=4800, exposure=0.3, target=(0, -0.05, 0.06))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 2.0, 0.50, L.kelvin(5200), (0.15, -0.55, 0.40), (0, -0.05, 0.06), size_y=0.40)
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.40, 0.25, 0.40), (0, -0.05, 0.06), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
L.camera(c, target=(0.0, -0.050, 0.085), az_deg=-90, el_deg=20, dist=0.40, lens=50, fstop=20.0)
bpy.data.objects['Focus'].location = (0.0, -0.11, 0.05)

L.finish(c, events, {'loop_max_error': err, 'motion': 'pop-up card: hinged page + four parallel-fold layers (rigid panels, exact fold geometry)'},
         skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Card_'))
