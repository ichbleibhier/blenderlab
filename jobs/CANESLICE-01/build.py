"""CANESLICE-01 - Millefiori Cane Slicer (satisfy.exe factory job).

A long polymer-clay millefiori cane (mint skin, a marigold six-petal flower with a plum centre and cream outlines
hidden inside) lies on a walnut cradle. A steel blade on a walnut lever comes down and slices a 4 mm coin off its
end; the coin tips forward onto a navy felt belt and lands face up, showing the flower; the belt steps the row
toward the camera, the cane slides forward 4 mm, and the blade comes down again. After five slices the row of five
flowers and the cane's own cut end are held (payoff). Then the belt carries the row away out of frame and the
blade starts the next slice as the loop wraps.
All motion is rigid (keyed every frame): the cane is uniform along its length, so it slides back 4 mm at each cut
while a slice object takes the place of its end (hidden under the blade). T1, no deformation, no handlers.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=6203)
TAU = 2 * math.pi

# ---------------- dimensions (metres) ----------------
R = 0.018                   # cane radius
T = 0.0042                  # slice thickness
CANE_L = 0.20
BLADE_Y = 0.040             # cut plane
P_ROW = 0.046               # belt step = row pitch
BELT_W = 0.086
NS = 5                      # slices per loop
CUT = [6 + 34 * k for k in range(NS)]      # frame the blade passes through the cane (slice appears)

# ---------------- choreography ----------------
PIV_X, PIV_Z = 0.062, 0.062
PSI_UP, PSI_DN = math.radians(-74), math.radians(43)   # parked nearly upright beside the cane: nothing hides the cut face
def blade_psi(f):
    g = (f - 1) % F + 1
    for ck in CUT:
        for off in (0, F, -F):
            u = g - (ck + off)
            if -10 <= u < 3: return PSI_UP + (PSI_DN - PSI_UP) * L.ease_io((u + 10) / 13) ** 1.3
            if 3 <= u < 15: return PSI_DN + (PSI_UP - PSI_DN) * L.ease_io((u - 3) / 12)
    return PSI_UP
def cane_front(f):
    """y of the cane's front face: at BLADE_Y right after a cut, slid forward to BLADE_Y - T before the next."""
    g = (f - 1) % F + 1
    last = max([ck for ck in CUT if ck <= g] + [CUT[-1] - F])
    nxt = min([ck for ck in CUT if ck > g] + [CUT[0] + F])
    a0 = (CUT[-1] + 24) if last == CUT[-1] else last + 18            # after the last slice: slide after the reset
    if last == CUT[-1] or last == CUT[-1] - F:
        a0 = 270 if g >= CUT[-1] else 270 - F
    u = (g - a0) / 8.0
    return BLADE_Y - T * L.ease_io(u)
def tip(u):
    """Slice tip angle u frames after its cut: waits for the blade, falls like a domino, lands with a soft bounce."""
    if u < 4: return 0.0
    if u < 13: s = (u - 4) / 9; return (math.pi / 2) * s * s
    if u < 18: return math.pi / 2 - 0.05 * math.sin(math.pi * (u - 13) / 5) * math.exp(-(u - 13) / 3)
    return math.pi / 2
def belt(g):
    """Belt travel (m) at loop frame g (relative within one loop)."""
    b = 0.0
    for ck in CUT:
        b += P_ROW * L.ease_io((g - (ck + 16)) / 10)
    b += 0.32 * L.ease_io((g - 218) / 46)
    return b
LAND = [ck + 13 for ck in CUT]
HIDE = 268                                  # slices are out of frame by now

# ---------------- cane cross-section (millefiori flower) ----------------
def ellipse(cx, cy, a, b, rot, n=48):
    return [(cx + a * math.cos(t) * math.cos(rot) - b * math.sin(t) * math.sin(rot),
             cy + a * math.cos(t) * math.sin(rot) + b * math.sin(t) * math.cos(rot)) for t in np.linspace(0, TAU, n, endpoint=False)]
SHAPES = [('skin', [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(0, TAU, 160, endpoint=False)], 0.00006)]
for j in range(6):
    a = TAU * j / 6 + TAU / 12
    cx, cy = 0.0098 * math.cos(a), 0.0098 * math.sin(a)
    SHAPES.append(('outline', ellipse(cx, cy, 0.0072, 0.0043, a), 0.000030))
    SHAPES.append(('petal', ellipse(cx, cy, 0.0064, 0.0035, a), 0.000020))
SHAPES.append(('outline', ellipse(0, 0, 0.0047, 0.0047, 0, 64), 0.000010))   # layer order: centre, its ring, petals, petal rings, skin
SHAPES.append(('centre', ellipse(0, 0, 0.0040, 0.0040, 0, 64), 0.0))

# hand-made cane: every outline wobbles a little (fixed along the length, so all slices match) and the whole cane
# is squashed ~3 % by the slicing, like real polymer-clay canes
_rng = np.random.default_rng(31)
def handmade(pts, amp=0.00028):
    n = len(pts); ph = _rng.uniform(0, TAU, 3)
    cx = sum(p[0] for p in pts) / n; cz = sum(p[1] for p in pts) / n
    out = []
    for i, (x, z) in enumerate(pts):
        t = TAU * i / n
        w = amp * (0.6 * math.sin(2 * t + ph[0]) + 0.3 * math.sin(3 * t + ph[1]) + 0.25 * math.sin(5 * t + ph[2]))
        dx, dz = x - cx, z - cz; r = math.hypot(dx, dz) or 1.0
        out.append((x + dx / r * w, z + dz / r * w))
    return [(x * 1.015, z * 0.985) for x, z in out]
SHAPES = [(k, handmade(p, 0.00040 if k == 'skin' else 0.00028), r) for k, p, r in SHAPES]

def prism(name, pts, length, recess, mat):
    """Prism along +y from 0 to length (end faces recessed by `recess`, so the mosaic never z-fights)."""
    bm = bmesh.new()
    y0, y1 = recess, length - recess
    v0 = [bm.verts.new((x, y0, z)) for x, z in pts]
    v1 = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0))); bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4      # smooth sides, flat cut faces
    return me

def mat_clay(name, hexc, rough=0.48):
    m, nt, b = L.nodes_mat(name)
    nz = L.noise(nt, 160.0, 6.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.08); mx.inputs['A'].default_value = L.hex_lin(hexc)
    nt.links.new(nz.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough - 0.06; rr.inputs['To Max'].default_value = rough + 0.08
    nt.links.new(nz.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    # blade-drag marks: very fine streaks across the cut faces (stretched noise along x)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60.0, 2500.0, 2500.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeTexNoise'); st.inputs['Detail'].default_value = 3.0; nt.links.new(mp.outputs['Vector'], st.inputs['Vector'])
    bp = L.bump(nt, st.outputs['Fac'], 0.08, 0.0002); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.08
    L.sock(b, 'Subsurface Radius').default_value = (1.0, 0.6, 0.4)
    s = L.sock(b, 'Subsurface Scale'); s and setattr(s, 'default_value', 0.0015)
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.38
    return m
MATS = {'skin': mat_clay('Clay_Mint', '#86CDB2'), 'outline': mat_clay('Clay_Cream', '#F1E8D6', 0.5),
        'petal': mat_clay('Clay_Marigold', '#EE9F2F'), 'centre': mat_clay('Clay_Plum', '#5A2348', 0.44)}

MESH_CACHE = {}
def section(name, length):
    root = L.empty(name)
    for k, (kind, pts, rec) in enumerate(SHAPES):
        key = (k, round(length, 6))
        if key not in MESH_CACHE: MESH_CACHE[key] = prism(f'{name}_{kind}_{k}', pts, length, rec, MATS[kind])
        ob = L.link(f'{name}_{kind}_{k}', MESH_CACHE[key], MATS[kind] if not MESH_CACHE[key].materials else None, parent=root)
    return root

# ---------------- materials (set) ----------------
def recolour(m, hexc, keep=0.3, spec=0.1):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is not None and b.inputs['Base Color'].is_linked:
        src = b.inputs['Base Color'].links[0].from_socket
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
        mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    if b is not None: L.sock(b, 'Specular IOR Level', 'Specular').default_value = spec
    return m
felt = recolour(L.mat_pbr(c, 'Belt_Felt_Navy', 'velour_velvet', lambda: L.mat_simple('Belt_Felt_Navy', '#1E2D4A', 0.9, noise_scale=800, bump_s=0.3, var=0.25),
                          scale=6.0, normal=0.5, rough_mul=1.5), '#1C2B48', keep=0.3, spec=0.08)
walnut = L.mat_pbr(c, 'Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Walnut'), scale=5.0, normal=0.5,
                   tint=L.hex_lin('#33241A'), rough_mul=2.2)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.18   # oiled, not lacquered: no sheen from the window
steel = L.mat_metal('Blade_Steel', '#C9CDD2', rough=(0.10, 0.18), aniso=0.5, recess_hex='#3A3D42')
brass = L.mat_metal('Brass', L.BRASS, rough=(0.20, 0.30), aniso=0.5)

# ---------------- set: walnut deck, felt belt, colour field far behind ----------------
field = L.colour_field(c, '#1C2B48', cam_az_deg=-90, dist=0.60, width=3.0, height=1.8, z0=-0.30, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15
deck = L.box('Walnut_Deck', 0.60, 0.80, 0.030, walnut, bevel=0.002); deck.location = (0, -0.05, -0.016)
beltob = L.box('Felt_Belt', BELT_W, 0.70, 0.004, felt, bevel=0.001); beltob.location = (0, BLADE_Y - 0.0006 - 0.35, -0.0020)
for sx in (-1, 1):
    g = L.box(f'Belt_Guide_{sx}', 0.006, 0.70, 0.010, brass, bevel=0.0008); g.location = (sx * (BELT_W / 2 + 0.003), BLADE_Y - 0.35, 0.001)
cradle = L.box('Walnut_Cradle', 0.060, 0.18, 0.012, walnut, bevel=0.0012); cradle.location = (0, BLADE_Y + 0.0006 + 0.09, -0.006)
collar = L.cyl('Guide_Collar', R + 0.0045, 0.010, 96, brass); collar.rotation_euler = (math.radians(90), 0, 0); collar.location = (0, BLADE_Y + 0.055, R)
cbore = L.cyl('Guide_Collar_Bore', R + 0.0006, 0.03, 96, None); cbore.rotation_euler = collar.rotation_euler; cbore.location = collar.location
cbore.hide_render = True; cbore.hide_viewport = True
bo = collar.modifiers.new('bore', 'BOOLEAN'); bo.object = cbore; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
cstand = L.box('Collar_Stand', 0.010, 0.010, R - 0.002, brass, bevel=0.0008); cstand.location = (0, BLADE_Y + 0.055, (R - 0.002) / 2 - R - 0.002 + R)
cstand.location = (R + 0.0060, BLADE_Y + 0.055, R / 2)
L.engrave_brand(c, deck, (0.080, -0.004, -0.001), (0, 0, 0), size=0.0050, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#E6DAC3', 0.5))

# ---------------- cane ----------------
cane = section('Cane', CANE_L)
L.bake_transform(cane, lambda f: ((0.0, cane_front(f), R), None, None), 1, F + 1)
for fc in L.fcurves(cane):
    for kp in fc.keyframe_points:
        if int(round(kp.co[0])) + 1 in CUT: kp.interpolation = 'CONSTANT'           # snap back under the blade at the cut

# ---------------- slices ----------------
slices = []
for k in range(NS):
    piv = L.empty(f'Slice_Pivot_{k}')
    sl = section(f'Slice_{k}', T); sl.parent = piv; sl.location = (0.0, 0.0, R)        # local: y 0..T, centre at z=R
    def tf(f, k=k):
        g = (f - 1) % F + 1
        if not (CUT[k] <= g < HIDE): return ((0.0, BLADE_Y - T, 0.0), (0.0, 0.0, 0.0), None)
        u = g - CUT[k]
        yb = 0.0 if g < LAND[k] + 1 else belt(g) - belt(LAND[k])
        return ((0.0, BLADE_Y - T - yb, 0.0), (tip(u), 0.0, 0.0), None)
    L.bake_transform(piv, tf, 1, F + 1)
    for ob in [sl] + list(sl.children):
        L.visibility(ob, [(1, False), (CUT[k], True), (HIDE, False)])
    slices.append(piv)

# ---------------- blade lever ----------------
lever = L.empty('Blade_Lever'); lever.location = (PIV_X, BLADE_Y, PIV_Z)
BL = 0.125
blade = L.box('Blade', BL, 0.0007, 0.030, steel, bevel=0.0002); blade.parent = lever; blade.location = (-BL / 2 - 0.004, 0.0, -0.002)
handle = L.cyl('Lever_Handle', 0.0075, BL + 0.07, 64, walnut); handle.parent = lever; handle.rotation_euler = (0, math.radians(90), 0)
handle.location = (-BL / 2 - 0.035, 0.0, 0.019)
for sx in (-1, 1):
    ch = L.box(f'Blade_Clamp_{sx}', 0.020, 0.004, 0.010, brass, bevel=0.0006); ch.parent = lever; ch.location = (-0.03 - 0.06 * (sx + 1) / 2, 0.0, 0.012)
hub = L.cyl('Lever_Hub', 0.010, 0.016, 64, brass); hub.parent = lever; hub.rotation_euler = (math.radians(90), 0, 0)
post = L.box('Pivot_Post', 0.016, 0.022, PIV_Z + 0.006, brass, bevel=0.001); post.location = (PIV_X + 0.004, BLADE_Y + 0.016, (PIV_Z + 0.006) / 2 - 0.006)
# psi > 0 lowers the blade's free (-x) end; a +y rotation raises it, so the lever turns by -psi
L.bake_transform(lever, lambda f: (None, (0.0, -blade_psi(f), 0.0), None), 1, F + 1)
# the blade edge (local z = -0.017) must clear the cane bottom when down and clear its top when up
edge_dn = PIV_Z - (PIV_X + R) * math.tan(PSI_DN) - 0.017 / math.cos(PSI_DN)
edge_up = PIV_Z + (PIV_X + R) * math.tan(-PSI_UP) - 0.017 / math.cos(PSI_UP)
assert edge_dn < -0.001 and edge_up > 2 * R + 0.004, (edge_dn, edge_up)

def loop_state(f):
    st = [blade_psi(f), cane_front(f)]
    for p in slices:
        pass
    return st
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events ----------------
events = []
for k, ck in enumerate(CUT):
    events.append({'frame': ck - 2, 'type': 'blade_slice', 'intensity': 0.6})
    events.append({'frame': LAND[k], 'type': 'slice_land', 'intensity': 0.6})
    events.append({'frame': ck + 17, 'type': 'belt_step', 'intensity': 0.35})
    if k < NS - 1: events.append({'frame': ck + 20, 'type': 'cane_push', 'intensity': 0.35})
events.append({'frame': 172, 'type': 'row_complete', 'intensity': 0.7})
for f in range(222, 262, 9): events.append({'frame': f, 'type': 'belt_run', 'intensity': 0.45})
events.append({'frame': 272, 'type': 'cane_push', 'intensity': 0.35})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (DOMES-01 recipe) ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(0.6, 0.30), window_loc=(-0.45, 0.75, 0.22), mullions=False,
                    kelvin_key=5000, exposure=-0.2, target=(0, -0.05, 0))
L._area('Fill_Front', 2.5, 0.45, L.kelvin(5600), (0.10, -0.60, 0.20), (0.0, -0.10, 0.0), size_y=0.15)
L._area('Field_Light', 1.0, 0.9, L.kelvin(5200), (0.0, 0.40, -0.06), (0.0, 1.0, -0.30), size_y=0.5)
L._area('Rim_Warm', 2.5, 0.25, (1.0, 0.80, 0.62), (0.30, 0.45, 0.15), (0, 0, 0.0), size_y=0.10)
L.camera(c, target=(0.0, -0.045, 0.012), az_deg=-90, el_deg=55, dist=0.42, lens=75, fstop=11.0)

L.finish(c, events, {'loop_max_error': err, 'motion': 'rigid keyed cane, slices, lever and belt (uniform cane slides back at each cut)'})
