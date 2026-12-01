"""GRATE-01 — Pasta Grate Press (satisfy.exe factory job, V28 engine).

A polished-steel screw press (brass T-handle, walnut crossbar) drives a brass platen down onto a cube of saffron
pasta dough sitting on a brass 6x6 grid die. In three pulses the dough squashes and 36 square strands grow out
under the die (volume conserved: strand length = 2.25 x the press depth). At full length they hang for 1.3 s
(payoff), a brass knife sweeps across under the die and the cut bundle drops out of frame. The screw winds back
up, a fresh cube slides in from the left and pushes the pressed slab off the right edge (hand-off loop).
Dough and strands are point caches; strands carry a stored rest coordinate, so the texture rides with the dough.
Set: saffron dough on an emerald seamless sweep (colour field), gilt maker's mark in the walnut crossbar.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=2718)
M = 0.001
G = 9810.0

# ---------------- layout (mm) ----------------
ZG = 0.0                                   # die top surface (scene is built around the die; floor is far below frame)
DIE_T = 6.0
NH, HOLE, PITCH = 6, 6.0, 9.0              # 6x6 holes, 6 mm square, 9 mm pitch
CUBE = 54.0                                # cube footprint
H0, H1 = 48.0, 12.0                        # cube height before / after
RATIO = (CUBE * CUBE) / (NH * NH * HOLE * HOLE)      # 2.25
LMAX = RATIO * (H0 - H1)                   # 81 mm
X_OFF = 150.0                              # off-frame distance for the hand-off
SCREW_PITCH = 8.0

# ---------------- timeline (tau = frame - 1) ----------------
# press depth d(t) in three pulses, then hold, cut, wind up, hand-off
P = [(-2, 0.0), (52, 12.0), (68, 12.0), (124, 24.0), (140, 24.0), (196, 36.0)]
T_CUT0, T_CUT1 = 236, 244                  # knife sweep
T_UP0, T_UP1 = 246, 266                    # platen winds back up
T_SWAP, T_PUSH1 = 268, 292                 # fresh cube pushes the slab out
T_DOWN0 = 286                              # platen comes down onto the fresh cube (contact at tau -2)

def depth(tau):
    t = (tau + 10) % F - 10
    if t < P[0][0]: return 0.0
    for (t0, d0), (t1, d1) in zip(P, P[1:]):
        if t0 <= t <= t1: return d0 + (d1 - d0) * L.ease_io((t - t0) / (t1 - t0)) if t1 > t0 else d1
    if t < T_SWAP: return 36.0
    return 0.0

def strand_len(tau):
    t = tau % F
    if T_CUT0 + 3 <= t: return 0.0                      # cut: the bundle becomes the falling piece
    if t < P[0][0] + F and t > T_CUT0 + 3: return 0.0
    return RATIO * depth(tau)

def platen_gap(tau):
    """Platen bottom above the cube top (mm): 0 while pressing."""
    t = (tau + 10) % F - 10
    if t <= 196: return 0.0
    if t < T_UP0: return 0.0
    if t < T_UP1: return 42.0 * L.ease_io((t - T_UP0) / (T_UP1 - T_UP0))
    if t < T_DOWN0: return 42.0
    # descend toward the fresh cube (height H0) and touch it at tau 298 (= -2)
    return 42.0 * (1 - L.ease_io((t - T_DOWN0) / (F - 2 - T_DOWN0)))

def platen_z(tau):
    """Platen bottom z: cube top (H0 - depth) + gap. During wind-up the cube is the pressed slab (H1)."""
    t = tau % F
    top = H0 - depth(tau)
    if T_SWAP <= t: top = H0
    return ZG + top + platen_gap(tau)

def cube_x(tau):
    t = tau % F
    if t < T_SWAP: return 0.0
    if t < T_PUSH1: return -X_OFF + X_OFF * L.ease_io((t - T_SWAP) / (T_PUSH1 - T_SWAP))
    return 0.0

def slab_x(tau):     # the pushed-out pressed slab (visible only during the hand-off)
    t = tau % F
    if t < T_SWAP: return None
    u = (t - T_SWAP) / (T_PUSH1 - T_SWAP)
    # pushed at the cube's speed while in contact, then slides off the die edge
    return max(0.0, cube_x(tau) + CUBE) if u <= 1 else None

# ---------------- dough cube (point cache) ----------------
NX = 18; NZ = 14
def cube_grid():
    """Box surface vertices with rest coordinates; returns verts (rest), faces, and per-vertex normalized coords."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=NX - 1, use_grid_fill=True)
    me = bpy.data.meshes.new('Dough_Cube'); bm.to_mesh(me); bm.free()
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)   # in [-0.5, 0.5]
    return me, co
cube_me, U = cube_grid()
def cube_pts(d, x_off=0.0, wobble=0.0):
    h = H0 - d
    sq = d / (H0 - H1)                                     # 0..1 squash amount
    zn = U[:, 2] + 0.5                                     # 0 bottom .. 1 top
    bul = (1 + 0.075 * sq * np.sin(np.pi * zn) ** 1.2)     # barrel bulge, bottom stays on the die footprint
    x = U[:, 0] * CUBE * bul + x_off
    y = U[:, 1] * CUBE * bul
    z = ZG + zn * h + wobble * np.sin(np.pi * zn) * np.sin(U[:, 0] * 6.0)
    # soft hand-made top edge
    return np.stack([x, y, z], 1)
rest = cube_pts(0.0)
rest_attr = cube_me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); rest_attr.data.foreach_set('vector', (rest * M).ravel())
L.set_points(cube_me, rest * M)
frames = []
for f in range(1, F + 2):
    tau = (f - 1) % F
    d = depth(tau) if tau < T_SWAP else 0.0
    frames.append(cube_pts(d, cube_x(tau)) * M)
cube_err = float(np.abs(frames[-1] - frames[0]).max())

# ---------------- strands (point cache, material rings) ----------------
prof = []                                   # rounded square 6 mm, 16 verts
for k in range(16):
    a = 2 * math.pi * (k + 0.5) / 16
    cx, cy = math.cos(a), math.sin(a)
    s = max(abs(cx), abs(cy)); px, py = cx / s, cy / s
    prof.append((0.47 * HOLE * (0.82 * px + 0.18 * cx), 0.47 * HOLE * (0.82 * py + 0.18 * cy)))
MR = list(np.concatenate([[0.0, 0.4, 1.0, 1.8], np.arange(3.0, LMAX + 6.0, 1.5)]))   # material coordinate from the tip
centres = [((i - (NH - 1) / 2) * PITCH, (j - (NH - 1) / 2) * PITCH) for i in range(NH) for j in range(NH)]
sv, sf, srest = [], [], []
for (cx, cy) in centres:
    base = len(sv)
    for mj in MR:
        tip = min(1.0, (mj + 0.2) / 2.0) ** 0.5          # rounded tip
        for (px, py) in prof:
            sv.append((cx + px * tip, cy + py * tip, 0.0)); srest.append((cx + px, cy + py, -mj))
    nP = len(prof)
    for r in range(len(MR) - 1):
        for k in range(nP):
            a = base + r * nP + k; b = base + r * nP + (k + 1) % nP
            sf.append((a, b, b + nP, a + nP))
    sf.append(tuple(base + k for k in range(nP)))       # tip cap
SV = np.array(sv); SR = np.array(srest); MRV = -SR[:, 2]
rng = np.random.default_rng(11)
NPV = len(MR) * len(prof)
LF = np.repeat(1.0 + rng.uniform(-0.045, 0.045, len(centres)), NPV)            # strand length factor
LX = np.repeat(rng.normal(0, 0.035, len(centres)), NPV); LY = np.repeat(rng.normal(0, 0.035, len(centres)), NPV)
def strand_pts(Lc):
    ext = np.clip(Lc * LF - MRV, 0.0, None)                # how far below the die each ring is
    z = ZG - DIE_T - ext
    lean = (ext / LMAX) ** 2 * LMAX                         # gentle curve, grows with length
    p = SV.copy(); p[:, 2] = z
    out = ext > 0
    p[:, 0] = np.where(out, SV[:, 0] + LX * lean, SR[:, 0]); p[:, 1] = np.where(out, SV[:, 1] + LY * lean, SR[:, 1])
    return p
sframes = [strand_pts(strand_len((f - 1) % F)) * M for f in range(1, F + 2)]
str_err = float(np.abs(sframes[-1] - sframes[0]).max())
print(f'loop error cube {cube_err:.2e} m, strands {str_err:.2e} m, Lmax {LMAX:.1f} mm', flush=True)
assert cube_err < 1e-9 and str_err < 1e-9

# ---------------- materials ----------------
def mat_dough():
    m, nt, b = L.nodes_mat('Pasta_Dough')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rest'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60.0; nz.inputs['Detail'].default_value = 3.0
    nt.links.new(at.outputs['Vector'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.3; cr.elements[0].color = L.hex_lin('#EBC46A'); cr.elements[1].position = 0.75; cr.elements[1].color = L.hex_lin('#F3D586')
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    # semolina specks
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1400.0; nt.links.new(at.outputs['Vector'], vo.inputs['Vector'])
    vm = nt.nodes.new('ShaderNodeMapRange'); vm.inputs['From Min'].default_value = 0.0; vm.inputs['From Max'].default_value = 0.12
    vm.inputs['To Min'].default_value = 0.55; vm.inputs['To Max'].default_value = 0.0; nt.links.new(vo.outputs['Distance'], vm.inputs['Value'])
    mx = L.mix_rgb(nt, 'MIX'); mx.inputs['B'].default_value = L.hex_lin('#FBF4E2')
    nt.links.new(ramp.outputs['Color'], mx.inputs['A']); nt.links.new(vm.outputs['Result'], mx.inputs['Factor'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = 0.55; rm.inputs['To Max'].default_value = 0.78
    nt.links.new(nz.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
    mb = nt.nodes.new('ShaderNodeTexNoise'); mb.inputs['Scale'].default_value = 900.0; mb.inputs['Detail'].default_value = 8.0
    nt.links.new(at.outputs['Vector'], mb.inputs['Vector'])
    bp = L.bump(nt, mb.outputs['Fac'], 0.10, 0.0003); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    s = L.sock(b, 'Subsurface Weight', 'Subsurface')
    if s: s.default_value = 0.25
    r = L.sock(b, 'Subsurface Radius')
    if r: r.default_value = (0.004, 0.0025, 0.0009)
    m['imperfect'] = 1
    return m
dough = mat_dough()
brass = L.mat_metal('Brass_Polished', L.BRASS, rough=(0.13, 0.21), aniso=0.0)
steel = L.mat_metal('Screw_Steel', '#C8CCD0', rough=(0.06, 0.1), aniso=0.5, recess_hex='#5A5E62')
walnut = L.mat_pbr(c, 'Walnut_Satin', 'natural_walnut_veneer', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#9A7A62'), normal=0.7)

# ---------------- objects ----------------
cube = L.link('Dough_Cube', cube_me, dough)
L.add_mesh_cache(c, cube, 'dough', frames)
L.subsurf(cube, render=1)
L.visibility(cube, [(f, True) for f in range(1, F + 2)])

sme = L.mesh_from_arrays('Dough_Strands', SV * M, sf); L.smooth_mesh(sme)
ra = sme.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); ra.data.foreach_set('vector', (SR * M).ravel())
strands = L.link('Dough_Strands', sme, dough)
L.add_mesh_cache(c, strands, 'strands', sframes)

# cut bundle: a static copy at full length that falls away after the knife passes
pme = L.mesh_from_arrays('Cut_Bundle', strand_pts(LMAX) * M, sf); L.smooth_mesh(pme)
ra2 = pme.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); ra2.data.foreach_set('vector', (SR * M).ravel())
bundle = L.link('Cut_Bundle', pme, dough)
def bundle_tf(f):
    t = (f - 1) % F
    dt = max(0.0, (t - (T_CUT0 + 3)) / FPS)
    return ((0.0, 0.0, -0.5 * G * dt * dt * M), (0.0, math.radians(4.0) * min(1.0, dt * 6), 0.0), None)
L.bake_transform(bundle, bundle_tf, 1, F + 1)
L.visibility(bundle, [(f, T_CUT0 + 3 <= (f - 1) % F < T_CUT0 + 16) for f in range(1, F + 2)])

# pushed-out pressed slab (static mesh = the cube at full press)
slab_me = bpy.data.meshes.new('Pressed_Slab'); slab_me.from_pydata([tuple(p) for p in cube_pts(36.0) * M], [], [tuple(p.vertices) for p in cube_me.polygons])
slab_me.update(); L.smooth_mesh(slab_me)
ra3 = slab_me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); ra3.data.foreach_set('vector', (rest * M).ravel())
slab = L.link('Pressed_Slab', slab_me, dough); L.subsurf(slab, render=1)
def slab_x_raw(t):
    return max(0.0, cube_x(t) + 57.0)          # pushed once the fresh cube reaches it
T_EDGE = next(t / 4.0 for t in range(T_SWAP * 4, F * 4) if slab_x_raw(t / 4.0) > 38.0)
def slab_tf(f):
    t = (f - 1) % F
    if t < T_SWAP: return ((0, 0, 0), (0, 0, 0), None)
    x = slab_x_raw(t)
    if t > T_EDGE:                             # past the die edge: keeps sliding, tips and falls out of frame
        dt = (t - T_EDGE) / FPS
        x = slab_x_raw(T_EDGE) + 160.0 * dt
        return ((x * M, 0, -0.5 * G * dt * dt * M), (0, math.radians(min(70.0, 260.0 * dt)), 0), None)
    return ((x * M, 0, 0), (0, 0, 0), None)
L.bake_transform(slab, slab_tf, 1, F + 1)
L.visibility(slab, [(f, T_SWAP <= (f - 1) % F < T_PUSH1 + 4) for f in range(1, F + 2)])

# grid die: brass plate with 36 square holes (boolean with one cutter mesh), on two walnut cheeks
die = L.box('Grid_Die', 70 * M, 70 * M, DIE_T * M, brass, bevel=0.0005); die.location = (0, 0, (ZG - DIE_T / 2) * M)
hb = bmesh.new()
for (cx, cy) in centres:
    bmesh.ops.create_cube(hb, size=1.0, matrix=__import__('mathutils').Matrix.LocRotScale((cx * M, cy * M, (ZG - DIE_T / 2) * M), None, (HOLE * M, HOLE * M, 20 * M)))
hme = bpy.data.meshes.new('Die_Holes'); hb.to_mesh(hme); hb.free()
holes = L.link('Die_Holes', hme); holes.hide_render = True; holes.hide_viewport = True
bo = die.modifiers.new('holes', 'BOOLEAN'); bo.object = holes
brass_b = L.mat_metal('Brass_Brushed', L.BRASS, rough=(0.26, 0.36), aniso=0.6)
for sx in (-1, 1):                                    # the die hangs from the press columns on two brass arms
    arm = L.box(f'Die_Arm_{sx}', 16 * M, 22 * M, 8 * M, brass_b, bevel=0.0008); arm.location = (sx * 42 * M, 0, (ZG - DIE_T / 2 - 1) * M)
    clamp = L.cyl(f'Die_Clamp_{sx}', 8 * M, 14 * M, 48, brass_b); clamp.location = (sx * 48 * M, 0, (ZG - DIE_T / 2 - 1) * M)
# knife: thin brass blade that sweeps from behind the die to the front, just under the die face
knife = L.empty('Knife')
kb = L.box('Knife_Blade', 76 * M, 1.0 * M, 8 * M, brass, bevel=0.0002); kb.parent = knife
kh = L.cyl('Knife_Handle', 4 * M, 40 * M, 24, walnut); kh.parent = knife; kh.rotation_euler = (math.radians(90), 0, 0); kh.location = (0, 0.024, 0)
def knife_tf(f):
    t = (f - 1) % F
    if T_CUT0 <= t < T_CUT1: y = 70.0 - 140.0 * L.ease_io((t - T_CUT0) / (T_CUT1 - T_CUT0))
    elif T_CUT1 <= t < T_CUT1 + 16: y = -70.0 + 140.0 * L.ease_io((t - T_CUT1 - 4) / 12.0)
    else: y = 70.0
    return ((0, y * M, (ZG - DIE_T - 4.5) * M), None, None)
L.bake_transform(knife, knife_tf, 1, F + 1)

# screw press: two brass columns, walnut crossbar, steel screw with brass T-handle, brass platen
Z_BAR = ZG + H0 + 70.0
for s in (-1, 1):
    col = L.cyl(f'Press_Column_{s}', 5 * M, 700 * M, 48, brass_b); col.location = (s * 48 * M, 0, (Z_BAR - 340) * M)
bar = L.box('Walnut_Crossbar', 120 * M, 26 * M, 22 * M, walnut, bevel=0.0018); bar.location = (0, 0, (Z_BAR + 11) * M)
L.engrave_brand(c, bar, (0.0, -13 * M, (Z_BAR + 11) * M), (math.radians(90), 0, 0), size=0.0048, depth=0.0005, style='gilt')
platen = L.empty('Platen')                      # the platen does not turn (swivel joint); the screw and T-handle do
pp = L.box('Platen_Plate', 58 * M, 58 * M, 6 * M, brass, bevel=0.0006); pp.parent = platen; pp.location = (0, 0, 0.003)
sw = L.cyl('Platen_Swivel', 9 * M, 8 * M, 48, brass_b); sw.parent = platen; sw.location = (0, 0, 0.010)
screw_rig = L.empty('Screw_Rig')
screw = L.cyl('Press_Screw', 6 * M, 150 * M, 48, steel); screw.parent = screw_rig; screw.location = (0, 0, 0.089)
th = L.cyl('T_Handle_Bar', 3 * M, 90 * M, 24, brass); th.parent = screw_rig; th.rotation_euler = (0, math.radians(90), 0); th.location = (0, 0, 0.166)
for s_ in (-1, 1):
    kn = L.sphere(f'T_Handle_Knob_{s_}', 6 * M, walnut); kn.parent = screw_rig; kn.location = (s_ * 0.047, 0, 0.166)
def platen_tf(f):
    return ((0, 0, platen_z((f - 1) % F) * M), None, None)
def screw_tf(f):
    z = platen_z((f - 1) % F)
    return ((0, 0, z * M), (0, 0, 2 * math.pi * (z - (ZG + H0)) / SCREW_PITCH), None)   # turns with travel, net zero per loop
L.bake_transform(screw_rig, screw_tf, 1, F + 1)
L.bake_transform(platen, platen_tf, 1, F + 1)
def _st(f):
    t = (f - 1) % F
    return [platen_z(t), cube_x(t), depth(t), strand_len(t)]
lerr = L.max_loop_error(_st, F); assert lerr < 1e-9, lerr

# ---------------- set, light, camera ----------------
L.rig_window_bounce(c, window_energy=55.0, window_loc=(-0.50, -0.20, 0.30), exposure=-0.45, target=(0, 0, -0.02))
L._area('Rim_Warm', 5.0, 0.2, L.kelvin(3600), (0.10, 0.30, 0.05), (0, 0, -0.02))
L.hdri(c, 'music_hall_01', strength=0.25, rot_deg=150, background=(0.02, 0.05, 0.04))
L.color_sweep(c, '#006470', y_wall=0.62, z_floor=-0.30, height=1.6, wash=0.0, neutral=True)
L.camera(c, target=(0.0, 0.0, 0.020), az_deg=-90, el_deg=22, dist=0.33, lens=70, fstop=11.0)
bpy.data.objects['Focus'].location = (0.0, -0.012, -0.005)

# ---------------- events ----------------
ev = [{'frame': 1, 'type': 'dough_press', 'intensity': 0.6}]
for t0 in (68, 140):
    ev.append({'frame': t0 + 1, 'type': 'dough_press', 'intensity': 0.7 + 0.1 * (t0 > 100)})
for t in (12, 30, 84, 102, 156, 176):
    ev.append({'frame': t + 1, 'type': 'strand_grow', 'intensity': 0.5})
ev += [{'frame': 197, 'type': 'press_bottom', 'intensity': 0.8}, {'frame': T_CUT0 + 3, 'type': 'knife_cut', 'intensity': 0.7},
       {'frame': T_CUT0 + 12, 'type': 'bundle_drop', 'intensity': 0.6}, {'frame': T_UP0 + 1, 'type': 'screw_wind', 'intensity': 0.45},
       {'frame': T_SWAP + 4, 'type': 'cube_push', 'intensity': 0.6}, {'frame': T_PUSH1 - 2, 'type': 'slab_drop', 'intensity': 0.6}]
L.finish(c, ev, {'strands': len(centres), 'strand_length_mm': LMAX})
