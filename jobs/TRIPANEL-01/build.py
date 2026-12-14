"""TRIPANEL-01 - Three-Picture Marquetry Sign (satisfy.exe factory job).

Ten tall triangular prisms stand side by side in an oiled walnut frame, like a roadside trivision sign made by a
cabinetmaker. Each prism face is a strip of marquetry (maple, cherry, teak and walnut with holly stringing), so the
three faces of all ten prisms carry three whole pictures: a mountain sunrise, a sailboat, and a low-poly fox. Under
the prisms a brass rack slides from left to right; as its teeth pass each prism's brass pinion, that prism turns 120
degrees with a wooden click, so every picture change is a wave across the sign. Between waves the rack drops off the
pinions and slides back. The video opens mid-wave. Each picture holds about 1.5 s.

Each prism turns exactly 360 degrees per loop (3 x 120), so the loop closes. The pictures are index maps rasterised
at build time and packed into the blend. Rigid keyframes only. T1. 10 s.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=3030)

NP = 10                                     # prisms
W = 0.026                                   # face width
RC = W / math.sqrt(3)                       # circumradius
PITCH = W + 0.0010                          # 1 mm between faces; neighbours turn nearly together, so corners clear (asserted below)
H = 0.34                                    # face height
Z0 = 0.060                                  # bottom of the faces
XS = [(i - (NP - 1) / 2) * PITCH for i in range(NP)]
APO = W / (2 * math.sqrt(3))                # apothem (face distance from the axis)

# ---------------- timing (program frames) ----------------
TURN = 12                                   # frames for one prism's 120 deg turn
STAG = 3.0                                  # frames between neighbours (the wave)
WAVE = TURN + STAG * (NP - 1)               # 39
WAVES = [0, 100, 200]                       # wave starts; picture k is held after wave k
OFF = 18                                    # frame 1 = program frame 18: mid-wave
def g_of(f): return (f - 1 + OFF) % F
def prism_angle(i, f):
    """Cumulative angle (rad): +120 deg per wave, eased, staggered along the sign."""
    T = f - 1 + OFF
    cyc, g = divmod(T, F)
    a = 3 * cyc
    for w0 in WAVES:
        s = w0 + STAG * i
        if g >= s + TURN: a += 1
        elif g > s:
            u = (g - s) / TURN
            e = u * u * (3 - 2 * u)
            a += e + 0.035 * math.sin(math.pi * min(1.0, u * 1.4)) * 0      # (no overshoot: wood on a pinion)
    return a * 2 * math.pi / 3
def loop_state(f):
    out = []
    for i in range(NP):
        a = prism_angle(i, f); out += [math.cos(a), math.sin(a)]
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
for i in range(NP):
    assert abs(prism_angle(i, 1 + F) - prism_angle(i, 1) - 2 * math.pi) < 1e-9
def _tri(cx, a):
    return [(cx + RC * math.cos(a + math.radians(-150 + 120 * j)), RC * math.sin(a + math.radians(-150 + 120 * j))) for j in range(3)]
def _apart(A, B):
    for P in (A, B):
        for i in range(3):
            (x1, y1), (x2, y2) = P[i], P[(i + 1) % 3]; nx, ny = y2 - y1, x1 - x2
            pa = [nx * x + ny * y for x, y in A]; pb = [nx * x + ny * y for x, y in B]
            if max(pa) < min(pb) or max(pb) < min(pa): return True
    return False
for f10 in range(10, (F + 1) * 10, 2):                 # neighbouring prisms never touch (checked every 0.2 frame)
    f = f10 / 10
    for i in range(NP - 1):
        assert _apart(_tri(0.0, prism_angle(i, f)), _tri(PITCH, prism_angle(i + 1, f))), (f, i)

def rack_state(f):
    """Rack x offset and lift (0 engaged, 1 dropped): drives a wave left->right, drops, returns."""
    g = g_of(f)
    span = XS[-1] - XS[0] + 2 * PITCH
    for w0 in WAVES:
        if w0 - 6 <= g < w0 + WAVE + 6:
            u = min(1.0, max(0.0, (g - w0) / WAVE))
            return XS[0] - PITCH + span * u, 0.0
    # between waves: drop, slide back, rise (continuous with the strokes above)
    prev = max([w for w in WAVES if w + WAVE + 6 <= g] or [WAVES[-1] - F])
    nxt = min([w for w in WAVES if w - 6 > g] or [WAVES[0] + F])
    a0, a1 = prev + WAVE + 6, nxt - 6
    u = (g - a0) / (a1 - a0) if g >= a0 else (g + F - a0) / (a1 - a0)
    x = XS[0] - PITCH + span * (1 - L.ease_io(u))
    lift = min(1.0, min(u, 1 - u) * 6)
    return x, lift
def loop_rack(f):
    x, l = rack_state(f); return [x, l]
err2 = L.max_loop_error(loop_rack, F)
assert err2 < 1e-6, err2

# ---------------- the three pictures (unit coords: x -1..1 across the sign, y 0..1 up) ----------------
PIC_W, PIC_H = 1024, 1280
ASPECT = (NP * PITCH) / H
def tri(*p): return list(p)
SUNRISE = [  # 0 walnut, 1 maple, 2 cherry, 3 teak
    (1, [(-1, 0), (1, 0), (1, 1), (-1, 1)]),                                              # sky
    (3, 'circle', (0.25, 0.62, 0.20)),                                                    # sun
    (0, [(-1, 0.30), (-0.45, 0.70), (0.05, 0.36), (0.40, 0.58), (1, 0.28), (1, 0), (-1, 0)]),   # mountains
    (1, [(-0.58, 0.58), (-0.45, 0.70), (-0.33, 0.58), (-0.42, 0.61), (-0.48, 0.57)]),        # snow cap
    (2, [(-1, 0.0), (1, 0.0), (1, 0.22), (0.3, 0.17), (-0.4, 0.24), (-1, 0.18)]),          # foreground
]
SAILBOAT = [
    (1, [(-1, 0), (1, 0), (1, 1), (-1, 1)]),                                              # sky
    (0, [(-1, 0), (1, 0), (1, 0.30), (-1, 0.30)]),                                        # sea
    (2, [(-0.62, 0.36), (0.62, 0.36), (0.42, 0.24), (-0.42, 0.24)]),                     # hull
    (3, [(-0.05, 0.40), (-0.05, 0.92), (-0.58, 0.42)]),                                  # mainsail
    (2, [(0.05, 0.40), (0.05, 0.86), (0.46, 0.42)]),                                     # jib
    (0, [(-0.03, 0.36), (0.03, 0.36), (0.03, 0.95), (-0.03, 0.95)]),                     # mast
    (3, 'circle', (0.62, 0.80, 0.10)),                                                    # sun
]
FOX = [
    (0, [(-1, 0), (1, 0), (1, 1), (-1, 1)]),
    (2, [(-0.64, 0.61), (-0.50, 0.965), (-0.16, 0.72)]), (2, [(0.64, 0.61), (0.50, 0.965), (0.16, 0.72)]),
    (0, [(-0.52, 0.68), (-0.47, 0.88), (-0.27, 0.73)]), (0, [(0.52, 0.68), (0.47, 0.88), (0.27, 0.73)]),
    (3, [(-0.64, 0.61), (-0.16, 0.72), (0.0, 0.55)]), (2, [(-0.16, 0.72), (0.16, 0.72), (0.0, 0.55)]),
    (3, [(0.64, 0.61), (0.16, 0.72), (0.0, 0.55)]),
    (2, [(-0.64, 0.61), (0.0, 0.55), (-0.56, 0.47)]), (2, [(0.64, 0.61), (0.0, 0.55), (0.56, 0.47)]),
    (3, [(-0.56, 0.47), (0.0, 0.55), (-0.14, 0.43)]), (3, [(0.56, 0.47), (0.0, 0.55), (0.14, 0.43)]),
    (2, [(-0.14, 0.43), (0.0, 0.55), (0.14, 0.43), (0.0, 0.21)]),
    (1, [(-0.56, 0.47), (-0.14, 0.43), (0.0, 0.21), (0.0, 0.11)]), (1, [(0.56, 0.47), (0.14, 0.43), (0.0, 0.21), (0.0, 0.11)]),
    (0, [(-0.09, 0.20), (0.09, 0.20), (0.0, 0.12)]),
    (0, [(-0.40, 0.525), (-0.17, 0.545), (-0.24, 0.49)]), (0, [(0.40, 0.525), (0.17, 0.545), (0.24, 0.49)]),
]
def raster(name, shapes):
    xs = (np.arange(PIC_W) + 0.5) / PIC_W * 2 - 1
    ys = (np.arange(PIC_H) + 0.5) / PIC_H
    X, Y = np.meshgrid(xs, ys)                 # row 0 = bottom
    Xa = X * ASPECT                            # so circles stay round on the sign
    idx = np.zeros(X.shape, np.float32); edge = np.full(X.shape, 9.0, np.float32)
    for col, *geo in shapes:
        if geo[0] == 'circle':
            cx, cy, r = geo[1]; d = np.hypot(Xa - cx * ASPECT, (Y - cy) * 2.0)
            inside = d < r * 2
            edge = np.minimum(edge, np.abs(np.hypot((Xa - cx * ASPECT), (Y - cy) * 2) - r * 2) / 2)
        else:
            P = np.array(geo[0]); inside = np.zeros_like(X, bool)
            for i in range(len(P)):
                (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
                cond = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1 + 1e-12) + x1)
                inside ^= cond
                if not (abs(x1) == 1 and abs(x2) == 1) and not (y1 == y2 and y1 in (0, 1)):
                    dx, dy = (x2 - x1) * ASPECT, (y2 - y1) * 2; t = np.clip(((Xa - x1 * ASPECT) * dx + ((Y - y1) * 2) * dy) / (dx * dx + dy * dy + 1e-12), 0, 1)
                    edge = np.minimum(edge, np.hypot(Xa - (x1 * ASPECT + t * dx), (Y - y1) * 2 - t * dy) / 2)
        idx[inside] = col
    unit = H                                   # 1 unit of y = H metres; edge measured in half-y units
    string = np.clip(1.0 - (edge * unit - 0.00020) / 0.00016, 0, 1)
    img = bpy.data.images.new(name, PIC_W, PIC_H, alpha=False)
    px = np.zeros((PIC_H, PIC_W, 4), np.float32); px[..., 0] = idx / 3.0; px[..., 1] = string; px[..., 3] = 1.0
    img.pixels.foreach_set(px.ravel())
    path = str(c.root / 'cache' / f'{name}.png'); img.filepath_raw = path; img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)
    img = bpy.data.images.load(path); img.colorspace_settings.name = 'Non-Color'; img.pack()
    return img
PICS = [raster('pic_sunrise', SUNRISE), raster('pic_fox', FOX), raster('pic_sailboat', SAILBOAT)]   # by face: +120 deg brings face 2, then face 1, to the front

# ---------------- materials ----------------
def tex_nodes(nt, asset, scale, vec):
    tex = L.polyhaven(c, asset)
    if not tex: return None
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(vec, mp.inputs['Vector'])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    rv = nt.nodes.new('ShaderNodeCombineXYZ'); mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = 37.0
    nt.links.new(oi.outputs['Random'], mr.inputs[0]); nt.links.new(mr.outputs[0], rv.inputs['X']); nt.links.new(rv.outputs[0], mp.inputs['Location'])
    out = {}
    for k in ('diff', 'nor'):
        if k not in tex: continue
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(tex[k], check_existing=True)
        n.projection = 'BOX'; n.projection_blend = 0.2
        if k != 'diff': n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); out[k] = n
    return out
WOODS = [('black_walnut_veneer_01', '#2E1C12', '#3A2418', 5.0), ('white_maple_veneer', '#E3CFA8', '#EFDDBE', 4.0),
         ('cherry_veneer', '#8A3C20', '#93401F', 4.0), ('teak_veneer', '#C9822F', '#D98A30', 4.0)]
def mat_face(k):
    """Picture k on a prism face: x from the prism index (custom prop 'pi') and the face UV, y from UV."""
    m, nt, b = L.nodes_mat(f'Face_Marquetry_{k}')
    tc = nt.nodes.new('ShaderNodeTexCoord'); uv = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], uv.inputs['Vector'])
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'pi'
    def mth(op, a=None, bb=None, v1=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    px = mth('DIVIDE', mth('ADD', at.outputs['Fac'], uv.outputs['X']), v1=float(NP))
    cm = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(px, cm.inputs['X']); nt.links.new(uv.outputs['Y'], cm.inputs['Y'])
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = PICS[k]; im.interpolation = 'Closest'; im.extension = 'EXTEND'
    nt.links.new(cm.outputs[0], im.inputs['Vector'])
    im2 = nt.nodes.new('ShaderNodeTexImage'); im2.image = PICS[k]; im2.interpolation = 'Linear'; im2.extension = 'EXTEND'
    nt.links.new(cm.outputs[0], im2.inputs['Vector'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(im.outputs['Color'], sp.inputs['Color'])
    sp2 = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(im2.outputs['Color'], sp2.inputs['Color'])
    idx = mth('ROUND', mth('MULTIPLY', sp.outputs['Red'], v1=3.0))
    cols = []
    for asset, fb, tint, sc in WOODS:
        tx = tex_nodes(nt, asset, sc, tc.outputs['Object'])
        if tx:
            mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin(tint)
            nt.links.new(tx['diff'].outputs['Color'], mx.inputs['A']); cols.append((mx.outputs['Result'], tx))
        else:
            rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin(fb); cols.append((rgb.outputs[0], None))
    cur = cols[0][0]
    for j in range(1, 4):
        isj = mth('MULTIPLY', mth('GREATER_THAN', idx, v1=j - 0.5), mth('LESS_THAN', idx, v1=j + 0.5))
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(isj, mx.inputs['Factor']); nt.links.new(cur, mx.inputs['A']); nt.links.new(cols[j][0], mx.inputs['B']); cur = mx.outputs['Result']
    ms = nt.nodes.new('ShaderNodeMix'); ms.data_type = 'RGBA'; ms.inputs['B'].default_value = L.hex_lin('#E8DCC2')
    nt.links.new(sp2.outputs['Green'], ms.inputs['Factor']); nt.links.new(cur, ms.inputs['A'])
    nt.links.new(ms.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.2
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.3
    return m
face_m = [mat_face(k) for k in range(3)]
walnut = L.mat_pbr(c, 'Frame_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Frame_Walnut'), scale=4.0, normal=0.5,
                   tint=L.hex_lin('#2E1A0F'), rough_mul=1.2)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
brass = L.mat_metal('Sign_Brass', '#C9A055', rough=(0.22, 0.32), aniso=0.2, recess_hex='#5E4520')
endgrain = L.mat_simple('Prism_End_Grain', '#5A3A24', 0.7, noise_scale=900, bump_s=0.3, var=0.25)

# ---------------- set ----------------
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#22344A', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
recolour(leather, '#142236', keep=0.25)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06
def bump_not_normal(m, strength=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None: return
    for l in list(b.inputs['Normal'].links): nt.links.remove(l)
    img = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name), None)
    if img is None: return
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0006
    nt.links.new(img.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
bump_not_normal(leather)
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.6, -0.015)
wall = L.box('Back_Wall', 2.4, 0.03, 1.2, leather); wall.location = (0, 0.30, 0.6)

# frame: base, top, sides; brass rack and pinions under the prisms
FW = NP * PITCH + 0.030
base = L.box('Frame_Base', FW + 0.020, 0.070, Z0 - 0.012, walnut, bevel=0.003); base.location = (0, 0, (Z0 - 0.012) / 2)
top = L.box('Frame_Top', FW + 0.020, 0.070, 0.022, walnut, bevel=0.003); top.location = (0, 0, Z0 + H + 0.010 + 0.011)
for s_ in (-1, 1):
    side = L.box(f'Frame_Side_{s_}', 0.016, 0.070, H + 0.040, walnut, bevel=0.003); side.location = (s_ * (FW / 2 + 0.002), 0, Z0 + H / 2 + 0.006)
L.engrave_brand(c, base, (0.0, -0.0351, (Z0 - 0.012) / 2), (math.radians(90), 0, 0), size=0.0070, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))

def prism_mesh(i):
    """Three rectangular faces (UV 0..1 across and up), plus end caps; face k normal at angle 90 + 120 k (face 0 to -y)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    corners = [(RC * math.cos(math.radians(-90 - 60 + 120 * j)), RC * math.sin(math.radians(-90 - 60 + 120 * j))) for j in range(3)]
    # face k spans corner k -> corner k+1 (face 0 faces -y)
    for k in range(3):
        (x1, y1), (x2, y2) = corners[k], corners[(k + 1) % 3]
        vs = [bm.verts.new((x1, y1, 0)), bm.verts.new((x2, y2, 0)), bm.verts.new((x2, y2, H)), bm.verts.new((x1, y1, H))]
        fc = bm.faces.new(vs); fc.material_index = k
        for lp, uvv in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = uvv
    for z, order in ((0.0, (2, 1, 0)), (H, (0, 1, 2))):
        vs = [bm.verts.new((corners[j][0], corners[j][1], z)) for j in order]
        fc = bm.faces.new(vs); fc.material_index = 3
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f'Prism_{i}'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    return me
prisms = []
for i in range(NP):
    ob = L.link(f'Prism_{i}', prism_mesh(i))
    for m in face_m + [endgrain]: ob.data.materials.append(m)
    ob['pi'] = float(i)
    bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0005; bv.segments = 2; bv.limit_method = 'ANGLE'
    ob.location = (XS[i], 0, Z0)
    # face 0 must face the camera at angle 0 with the picture reading left to right: UV x runs corner k -> k+1;
    # for face 0 (normal -y) that is left -> right as seen from -y.
    L.bake_transform(ob, lambda f, i=i: (None, (0, 0, prism_angle(i, f)), None), 1, F + 1)
    pin = L.cyl(f'Pinion_{i}', 0.0085, 0.006, 24, brass); pin.location = (XS[i], 0, Z0 - 0.009)
    L.bake_transform(pin, lambda f, i=i: (None, (0, 0, prism_angle(i, f)), None), 1, F + 1)
    for z in (Z0 - 0.002, Z0 + H + 0.002):
        bush = L.cyl(f'Bush_{i}_{z:.3f}', 0.0030, 0.004, 16, brass); bush.location = (XS[i], 0, z)
rack = L.box('Rack', 0.090, 0.006, 0.005, brass, bevel=0.0008)
def rack_tf(f):
    x, l = rack_state(f)
    return ((x, -0.0105, Z0 - 0.0095 - 0.006 * l), None, None)
L.bake_transform(rack, rack_tf, 1, F + 1)
slot = L.box('Rack_Slot', FW, 0.010, 0.004, L.mat_simple('Slot_Shadow', '#0E0A08', 0.9)); slot.location = (0, -0.0105, Z0 - 0.0175)

# the picture shown after each wave: face index facing the camera = (angle / 120) mod 3; at angle 0, face 0 faces -y.
# The waves advance 0 -> 1 -> 2 -> 0. Check which face is in front after each wave, for the report.
SHOWN = ['sunrise', 'sailboat', 'fox']    # order on screen: before wave 0, after wave 0, after wave 1

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
NOTES = [0, 4, 7]
events = []
for wi, w0 in enumerate(WAVES):
    for i in range(NP):
        events.append({'frame': fr(w0 + STAG * i + TURN), 'type': 'prism_click', 'intensity': 0.5, 'pan': XS[i] / 0.15})
    events.append({'frame': fr(w0), 'type': 'rack_engage', 'intensity': 0.45, 'pan': -0.6})
    events.append({'frame': fr(w0 + WAVE + 4), 'type': 'picture_note', 'intensity': 0.65, 'pitch': 2 ** (NOTES[wi] / 12)})
    events.append({'frame': fr(w0 + WAVE + 30), 'type': 'rack_return', 'intensity': 0.35, 'pan': 0.4})
    events.append({'frame': fr(w0 + WAVE + 9), 'type': 'rack_drop', 'intensity': 0.35, 'pan': 0.6})
    events.append({'frame': fr(w0 + 100 - 14), 'type': 'rack_rise', 'intensity': 0.35, 'pan': -0.6})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(1.1, 0.55), window_loc=(-0.64, -1.2, 0.60), mullions=False,
                    kelvin_key=4800, exposure=0.3, target=(0, 0, Z0 + H / 2))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 2.5, 0.50, L.kelvin(5200), (0.15, -0.60, 0.45), (0, 0, Z0 + H / 2), size_y=0.40)
bpy.data.objects['Key_Soft_Front'].visible_glossy = False
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.40, 0.10, 0.60), (0, 0, Z0 + H / 2), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
L.camera(c, target=(0.0, 0.0, Z0 + H / 2 - 0.02), az_deg=-90, el_deg=6, dist=0.60, lens=50, fstop=11.0)
bpy.data.objects['Focus'].location = (0.0, -APO, Z0 + H / 2)

L.finish(c, events, {'loop_max_error': max(err, err2), 'motion': 'ten prisms on pinions, turned 120 deg by a passing rack (3 waves per loop)'})
