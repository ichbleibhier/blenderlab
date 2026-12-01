"""SANDBLOOM-01 — Kinetic Sand Bloom (satisfy.exe factory job, V28 engine).

A puck of ivory kinetic sand sits on a brass iris platter. A brass eight-blade flower cutter on a walnut crossbar
presses straight down through it. When it lifts, the eight brass iris sectors slide outward and the wedges bloom
apart, revealing hidden terracotta and sage rings on every cut face (payoff). The sectors slide home, a brass bell
mould comes down over the wedges, presses, and lifts off a fresh uncut puck (reverse-state loop).
Cut/uncut swaps happen only while a tool fully covers the seams. All motion is analytic (periodic), so frame 301 ==
frame 1. Set: sand on a deep plum seamless sweep (colour field), white marble plinth, engraved maker's mark.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=6174)
M = 0.001

R, H = 46.0, 38.0                       # sand puck (mm)
NW = 8                                  # wedges
PL = (180.0, 180.0, 30.0)               # white marble plinth
PLAT_T = 4.0                            # brass iris platter thickness
Z0 = PL[2] + PLAT_T                     # sand floor
OPEN = 19.0                             # bloom: each sector slides this far outward (mm)

# ---------------- timeline (tau = frame - 1) ----------------
CUT0, CUT1, CUTH, LIFT1 = -18, 16, 22, 46     # cutter descends from out of frame, cuts (16..22 in contact), leaves by 46
BLOOM0, BLOOM1 = 52, 112                       # wedges bloom outward in two steps
HOLD1 = 150                                    # payoff hold ends
CLOSE0, CLOSE1 = 150, 196                      # wedges close
BELL0, BELL1, BELLH, BELL2 = 196, 226, 238, 270  # bell descends, presses, lifts out of frame

def cutter_z(tau):
    """Height of the cutter blade bottom above the sand floor (mm)."""
    t = (tau + 30) % F - 30
    if t < CUT0: return 400.0
    if t < 0: return 400.0 + (H + 6 - 400.0) * L.ease_out((t - CUT0) / (0 - CUT0), 2.0)
    if t < CUT1: return (H + 6) + (0.6 - (H + 6)) * L.ease_io(t / CUT1)
    if t < CUTH: return 0.6
    if t < LIFT1: return 0.6 + (400.0 - 0.6) * L.ease_io((t - CUTH) / (LIFT1 - CUTH)) ** 1.6
    return 400.0

def bloom(tau):
    t = tau % F
    if t < BLOOM0 or t >= CLOSE1: return 0.0
    if t < BLOOM1:   # two-step opening: a first crack, a pause, then the full bloom
        u = (t - BLOOM0) / (BLOOM1 - BLOOM0)
        return OPEN * (0.35 * L.ease_io(u / 0.3) + 0.65 * L.ease_io((u - 0.45) / 0.55))
    if t < CLOSE0: return OPEN
    return OPEN * (1 - L.ease_io((t - CLOSE0) / (CLOSE1 - CLOSE0)))

def bell_z(tau):
    """Height of the bell rim above the platter top (mm); covers the puck when <= 0.5."""
    t = tau % F
    if t < BELL0 or t >= BELL2: return 400.0
    if t < BELL1: return 400.0 + (0.3 - 400.0) * L.ease_io((t - BELL0) / (BELL1 - BELL0)) ** 0.7
    if t < BELLH: return 0.3
    return 0.3 + (400.0 - 0.3) * L.ease_io((t - BELLH) / (BELL2 - BELLH)) ** 1.6

def cut_state(tau):
    """True when the puck is in wedges: swapped while the cutter is fully down, swapped back under the bell."""
    t = tau % F
    return CUT1 <= t < (BELL1 + 6)

def press_squash(tau):
    """Bell press: tiny vertical squash of the fresh puck (mm), released as the bell lifts."""
    t = tau % F
    if BELL1 <= t < BELLH + 6: return 0.0
    return 0.0

# ---------------- meshes ----------------
def wedge_mesh(name, i, seg=24, nz=6):
    a0 = 2 * math.pi * i / NW; a1 = 2 * math.pi * (i + 1) / NW
    verts, faces = [], []
    rings = [0.0] + [R * k / 6 for k in range(1, 7)]
    # grid in (radius, angle) for top and bottom, plus outer arc wall and two cut faces
    def idx(): return len(verts)
    top = {}; bot = {}
    for ri, r in enumerate(rings):
        for ai in range(seg + 1):
            a = a0 + (a1 - a0) * ai / seg
            if ri == 0 and ai > 0:
                top[(ri, ai)] = top[(0, 0)]; bot[(ri, ai)] = bot[(0, 0)]; continue
            top[(ri, ai)] = idx(); verts.append((r * math.cos(a), r * math.sin(a), H))
            bot[(ri, ai)] = idx(); verts.append((r * math.cos(a), r * math.sin(a), 0.0))
    for ri in range(len(rings) - 1):
        for ai in range(seg):
            q = [top[(ri, ai)], top[(ri + 1, ai)], top[(ri + 1, ai + 1)], top[(ri, ai + 1)]]
            faces.append(tuple(dict.fromkeys(q)))
            q = [bot[(ri, ai + 1)], bot[(ri + 1, ai + 1)], bot[(ri + 1, ai)], bot[(ri, ai)]]
            faces.append(tuple(dict.fromkeys(q)))
    # side walls subdivided in z
    def wall(path_top_keys, rev=False):
        cols = []
        for key in path_top_keys:
            x, y, _ = verts[top[key]]
            col = [bot[key]] + [None] * (nz - 1) + [top[key]]
            for k in range(1, nz):
                col[k] = idx(); verts.append((x, y, H * k / nz))
            cols.append(col)
        for j in range(len(cols) - 1):
            for k in range(nz):
                q = (cols[j][k], cols[j + 1][k], cols[j + 1][k + 1], cols[j][k + 1])
                faces.append(q[::-1] if rev else q)
    wall([(len(rings) - 1, ai) for ai in range(seg + 1)])                       # outer arc
    wall([(ri, seg) for ri in range(len(rings))])                               # cut face at a1
    wall([(ri, 0) for ri in range(len(rings))], rev=True)                       # cut face at a0
    v = np.array(verts) * M
    me = L.mesh_from_arrays(name, v, faces)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    L.add_attr(me, 'rest', [0.0] * len(me.vertices)) if False else None
    rest = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    rest.data.foreach_set('vector', co)
    return me

def puck_mesh(name, seg=192, nz=8, nr=8):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=R * M, radius2=R * M, depth=H * M)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, H / 2 * M))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    rest = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); rest.data.foreach_set('vector', co)
    return me

# ---------------- sand material (bands from the stored rest position: rides with every wedge) ----------------
def mat_sand():
    tex = L.polyhaven(c, 'coast_sand_01')
    m, nt, b = L.nodes_mat('Kinetic_Sand')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(at.outputs['Vector'], sep.inputs['Vector'])
    lenr = nt.nodes.new('ShaderNodeVectorMath'); lenr.operation = 'LENGTH'
    cxy = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sep.outputs['X'], cxy.inputs['X']); nt.links.new(sep.outputs['Y'], cxy.inputs['Y'])
    nt.links.new(cxy.outputs['Vector'], lenr.inputs[0])
    wob = nt.nodes.new('ShaderNodeTexNoise'); wob.inputs['Scale'].default_value = 60.0; wob.inputs['Detail'].default_value = 4.0
    nt.links.new(at.outputs['Vector'], wob.inputs['Vector'])
    wm = nt.nodes.new('ShaderNodeMath'); wm.operation = 'MULTIPLY_ADD'; wm.inputs[1].default_value = 0.005; wm.inputs[2].default_value = -0.0025
    nt.links.new(wob.outputs['Fac'], wm.inputs[0])
    rr = nt.nodes.new('ShaderNodeMath'); rr.operation = 'ADD'; nt.links.new(lenr.outputs['Value'], rr.inputs[0]); nt.links.new(wm.outputs[0], rr.inputs[1])
    # radial bands (metres): sage core < 13 mm, terracotta 13-24, ivory 24-31, terracotta 31-36, ivory skin outside
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    rmap = nt.nodes.new('ShaderNodeMapRange'); rmap.inputs['From Min'].default_value = 0.0; rmap.inputs['From Max'].default_value = R * M
    nt.links.new(rr.outputs[0], rmap.inputs['Value']); nt.links.new(rmap.outputs['Result'], ramp.inputs['Fac'])
    stops = [(0.0, '#6F8F7C'), (13 / R, '#B4583A'), (24 / R, '#D9C7A8'), (31 / R, '#B4583A'), (36 / R, '#D9C7A8')]
    cr.elements[0].position = stops[0][0]; cr.elements[0].color = L.hex_lin(stops[0][1])
    cr.elements[1].position = stops[1][0]; cr.elements[1].color = L.hex_lin(stops[1][1])
    for p, h in stops[2:]:
        e = cr.elements.new(p); e.color = L.hex_lin(h)
    # ivory skin on the top 2.5 mm
    skin = nt.nodes.new('ShaderNodeMath'); skin.operation = 'GREATER_THAN'; skin.inputs[1].default_value = (H - 2.5) * M
    nt.links.new(sep.outputs['Z'], skin.inputs[0])
    mix = L.mix_rgb(nt, 'MIX'); mix.inputs['B'].default_value = L.hex_lin('#D9C7A8')
    nt.links.new(ramp.outputs['Color'], mix.inputs['A']); nt.links.new(skin.outputs[0], mix.inputs['Factor'])
    col = mix.outputs['Result']
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9.0, 9.0, 9.0)
    nt.links.new(at.outputs['Vector'], mp.inputs['Vector'])
    if tex:
        def img(path, nc):
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True)
            n.projection = 'BOX'; n.projection_blend = 0.3
            if nc: n.image.colorspace_settings.name = 'Non-Color'
            nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
        d = img(tex['diff'], False)
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(d.outputs['Color'], bw.inputs['Color'])
        gr = nt.nodes.new('ShaderNodeMapRange'); gr.inputs['To Min'].default_value = 0.72; gr.inputs['To Max'].default_value = 1.18
        nt.links.new(bw.outputs['Val'], gr.inputs['Value'])
        mul = L.mix_rgb(nt, 'MULTIPLY', 1.0); nt.links.new(col, mul.inputs['A'])
        gc = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(gr.outputs['Result'], gc.inputs[k]) for k in range(3)]
        nt.links.new(gc.outputs['Color'], mul.inputs['B']); col = mul.outputs['Result']
        if 'nor' in tex:
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.2
            nt.links.new(img(tex['nor'], True).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    # fine grain speckle
    gn = nt.nodes.new('ShaderNodeTexNoise'); gn.inputs['Scale'].default_value = 4000.0; gn.inputs['Detail'].default_value = 2.0
    nt.links.new(at.outputs['Vector'], gn.inputs['Vector'])
    gm = nt.nodes.new('ShaderNodeMapRange'); gm.inputs['To Min'].default_value = 0.86; gm.inputs['To Max'].default_value = 1.1
    nt.links.new(gn.outputs['Fac'], gm.inputs['Value'])
    gc2 = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(gm.outputs['Result'], gc2.inputs[k]) for k in range(3)]
    mul2 = L.mix_rgb(nt, 'MULTIPLY', 1.0); nt.links.new(col, mul2.inputs['A']); nt.links.new(gc2.outputs['Color'], mul2.inputs['B'])
    nt.links.new(mul2.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.86
    s = L.sock(b, 'Specular IOR Level', 'Specular')
    if s: s.default_value = 0.3
    m['imperfect'] = 1          # sand carries its own grain; skip the generic smudge layer
    return m

sand = mat_sand()
brass = L.mat_metal('Brass_Polished', L.BRASS, rough=(0.14, 0.22), aniso=0.0)
brass_b = L.mat_metal('Brass_Brushed', L.BRASS, rough=(0.26, 0.36), aniso=0.6)
walnut = L.mat_pbr(c, 'Walnut_Satin', 'natural_walnut_veneer', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#9A7A62'), normal=0.7)
marble = L.mat_marble_nero('Marble_Bianco', base='#D8D3CA', vein='#8E8981', scale=5.0, rough=(0.14, 0.22), seed=9.0, vein_w=0.006, cloud='#CFCAC0')

# ---------------- objects ----------------
plinth = L.box('Marble_Plinth', PL[0] * M, PL[1] * M, PL[2] * M, marble, bevel=0.002); plinth.location = (0, 0, PL[2] / 2 * M)
L.engrave_brand(c, plinth, (0.040, (-PL[1] / 2 + 12.0) * M, PL[2] * M), (0, 0, 0), size=0.0048, depth=0.0006, style='engraved')
ring = L.cyl('Platter_Ring', (R + OPEN + 12) * M, 2.0 * M, 192, brass_b); ring.location = (0, 0, (PL[2] + 1.0) * M)

puck = L.link('Sand_Puck', puck_mesh('Sand_Puck'), sand); puck.location = (0, 0, Z0 * M)
bv = puck.modifiers.new('soft', 'BEVEL'); bv.width = 0.0014; bv.segments = 3; bv.limit_method = 'ANGLE'
L.visibility(puck, [(f, not cut_state((f - 1) % F)) for f in range(1, F + 2)])
wedges, sectors = [], []
for i in range(NW):
    w = L.link(f'Sand_Wedge_{i}', wedge_mesh(f'Sand_Wedge_{i}', i), sand)
    bv = w.modifiers.new('soft', 'BEVEL'); bv.width = 0.0009; bv.segments = 2; bv.limit_method = 'ANGLE'
    am = math.pi * (2 * i + 1) / NW
    jit = 0.35 * math.sin(3.7 * i)           # sectors open a hair unevenly, like real sand
    L.bake_transform(w, lambda f, am=am, jit=jit: (((bloom((f - 1) % F) * (1 + 0.04 * jit)) * math.cos(am) * M,
                                                     (bloom((f - 1) % F) * (1 + 0.04 * jit)) * math.sin(am) * M, Z0 * M), None, None), 1, F + 1)
    L.visibility(w, [(f, cut_state((f - 1) % F)) for f in range(1, F + 2)])
    wedges.append(w)
    # brass iris sector under each wedge (slides with it)
    import bmesh
    bm = bmesh.new()
    a0 = 2 * math.pi * i / NW + 0.012; a1 = 2 * math.pi * (i + 1) / NW - 0.012
    pts = [(0.0, 0.0)] + [((R + 8) * math.cos(a0 + (a1 - a0) * k / 24), (R + 8) * math.sin(a0 + (a1 - a0) * k / 24)) for k in range(25)]
    vb = [bm.verts.new((x * M, y * M, 0)) for x, y in pts]; vt = [bm.verts.new((x * M, y * M, PLAT_T * M)) for x, y in pts]
    bm.faces.new(vt); bm.faces.new(vb[::-1])
    for k in range(len(pts)):
        k2 = (k + 1) % len(pts); bm.faces.new((vb[k], vb[k2], vt[k2], vt[k]))
    me = bpy.data.meshes.new(f'Iris_Sector_{i}'); bm.to_mesh(me); bm.free()
    sec = L.link(f'Iris_Sector_{i}', me, brass)
    bvs = sec.modifiers.new('bevel', 'BEVEL'); bvs.width = 0.0005; bvs.segments = 2; bvs.limit_method = 'ANGLE'
    L.bake_transform(sec, lambda f, am=am, jit=jit: (((bloom((f - 1) % F) * (1 + 0.04 * jit)) * math.cos(am) * M,
                                                       (bloom((f - 1) % F) * (1 + 0.04 * jit)) * math.sin(am) * M, PL[2] * M), None, None), 1, F + 1)

# flower cutter: 8 radial brass blades on a hub + ring, walnut crossbar on two brass columns (columns stay put)
cutter = L.empty('Cutter')
hub = L.cyl('Cutter_Hub', 7 * M, (H + 10) * M, 48, brass); hub.parent = cutter; hub.location = (0, 0, (H + 10) / 2 * M)
for i in range(NW):
    a = 2 * math.pi * i / NW
    bl = L.box(f'Cutter_Blade_{i}', (R + 2) * M, 0.8 * M, (H + 4) * M, brass, bevel=0.0002)
    bl.parent = cutter; bl.location = ((R + 2) / 2 * math.cos(a) * M, (R + 2) / 2 * math.sin(a) * M, (H + 4) / 2 * M); bl.rotation_euler = (0, 0, a)
cring = L.cyl('Cutter_Ring', (R + 2.5) * M, 6 * M, 192, brass); cring.parent = cutter; cring.location = (0, 0, (H + 1) * M)
cbore = L.cyl('Cutter_Ring_Bore', (R + 1.2) * M, 20 * M, 192); cbore.parent = cutter; cbore.location = (0, 0, (H + 1) * M)
cbore.hide_render = True; cbore.hide_viewport = True
bo = cring.modifiers.new('bore', 'BOOLEAN'); bo.object = cbore
knob = L.sphere('Cutter_Knob', 13 * M, walnut); knob.parent = cutter; knob.location = (0, 0, (H + 22) * M); knob.scale = (1, 1, 0.75)
L.bake_transform(cutter, lambda f: ((0, 0, (Z0 + cutter_z((f - 1) % F)) * M), None, None), 1, F + 1)

# bell mould: polished brass dome that re-forms the puck
import bmesh
prof = [(R + 0.4, 0.0), (R + 3.5, 0.0), (R + 3.5, H + 2), (R + 1.5, H + 8), (30, H + 14), (12, H + 17), (6, H + 30), (0, H + 31),
        (0, H + 0.5), (R + 0.4, H + 0.5)]
seg = 128; v = []; fcs = []
for r_, z_ in prof:
    for j in range(seg):
        a = 2 * math.pi * j / seg; v.append((r_ * math.cos(a) * M, r_ * math.sin(a) * M, z_ * M))
for i in range(len(prof)):
    i2 = (i + 1) % len(prof)
    for j in range(seg):
        fcs.append((i * seg + j, i * seg + (j + 1) % seg, i2 * seg + (j + 1) % seg, i2 * seg + j))
bme = L.mesh_from_arrays('Bell_Mould', v, fcs); L.smooth_mesh(bme)
bm2 = bmesh.new(); bm2.from_mesh(bme); bmesh.ops.remove_doubles(bm2, verts=bm2.verts, dist=1e-7); bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces); bm2.to_mesh(bme); bm2.free()
bell = L.link('Bell_Mould', bme, brass)
bknob = L.sphere('Bell_Knob', 9 * M, walnut); bknob.parent = bell; bknob.location = (0, 0, (H + 36) * M)
L.bake_transform(bell, lambda f: ((0, 0, (Z0 + bell_z((f - 1) % F)) * M), None, None), 1, F + 1)

# sanity: a swap only happens while a tool covers the seams
for tau in range(F):
    if cut_state(tau) != cut_state(tau - 1):
        covered = cutter_z(tau) < 1.0 or bell_z(tau) < 0.5
        assert covered, f'unswapped seam visible at tau {tau}'
def _st(f):
    t = (f - 1) % F
    return [cutter_z(t), bloom(t), bell_z(t), float(cut_state(t))]
err = L.max_loop_error(_st, F); print(f'sandbloom loop error {err}', flush=True); assert err < 1e-9

# ---------------- set, light, camera ----------------
L.rig_window_bounce(c, window_energy=34.0, window_loc=(-0.50, -0.05, 0.42), exposure=-0.45, target=(0, 0, (Z0 + 15) * M))
L._area('Rim_Warm', 4.0, 0.2, L.kelvin(3600), (0.10, 0.34, 0.16), (0, 0, (Z0 + 15) * M))
L.hdri(c, 'music_hall_01', strength=0.2, rot_deg=150, background=(0.05, 0.02, 0.04))
L.color_sweep(c, '#45173C', y_wall=0.40, wash=1.5)
L.camera(c, target=(0.0, -0.004, (Z0 + 12) * M), az_deg=-90, el_deg=57, dist=0.37, lens=75, fstop=11.0)
bpy.data.objects['Focus'].location = (0.0, -0.025, (Z0 + 10) * M)

# ---------------- events ----------------
ev = [{'frame': 1, 'type': 'cutter_glide', 'intensity': 0.35}, {'frame': 6, 'type': 'sand_cut', 'intensity': 0.6},
      {'frame': 12, 'type': 'sand_cut', 'intensity': 0.75}, {'frame': CUT1 + 1, 'type': 'cutter_seat', 'intensity': 0.6},
      {'frame': CUTH + 2, 'type': 'cutter_lift', 'intensity': 0.5},
      {'frame': BLOOM0 + 2, 'type': 'bloom_crack', 'intensity': 0.55}, {'frame': BLOOM0 + 34, 'type': 'bloom_open', 'intensity': 0.7},
      {'frame': BLOOM1, 'type': 'bloom_settle', 'intensity': 0.8},
      {'frame': CLOSE0 + 2, 'type': 'close_glide', 'intensity': 0.6}, {'frame': CLOSE1 - 2, 'type': 'close_meet', 'intensity': 0.55},
      {'frame': BELL1 - 4, 'type': 'bell_press', 'intensity': 0.85}, {'frame': BELLH + 2, 'type': 'bell_release', 'intensity': 0.6},
      {'frame': 280, 'type': 'cutter_glide', 'intensity': 0.3}]
L.finish(c, ev, {'wedges': NW, 'loop_error': err})
