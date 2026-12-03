"""MIURA-01 - Miura-ori Fold Press (satisfy.exe factory job).

A sheet of heavy coral paper, pre-creased in the Miura-ori map fold, lies in a small walnut press: its left edge is
clipped to a fixed walnut bar, its right edge to a walnut bar that slides on two brass guide rods. The bar steps in
six detents; with each step the whole sheet folds a little further along its zig-zag creases (both directions at
once, as a real Miura fold does), with a soft papery slide and a tock as the detent catches. When the sheet is a
compact chevron block a brass hook drops over the bar (latch). Hold. The hook lifts, the sheet springs open with a
quick papery flutter, pushes its bar back, and settles almost flat: ready for the next fold.
Geometry is exact rigid origami: every facet is a congruent planar parallelogram at every frame
(Miura-ori with one fold parameter). Mesh keyed through a point cache. T1.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=6201)

NI, NJ = 16, 10                 # facets along x (zig-zag direction) and y
A, B = 0.0115, 0.0135           # facet sides (zig-zag edge, straight edge)
GAM = math.radians(62.0)        # facet angle
PSI_REST, PSI_MAX = 0.16, 0.93 * GAM
BASE_T = 0.016
FELT_T = 0.0015
Z0 = BASE_T + FELT_T + 0.0003   # paper sits on a felt bed

def dims(psi):
    Ly = B * math.cos(psi); Hz = B * math.sin(psi)
    Dy = A * math.cos(GAM) / math.cos(psi)
    Lx = math.sqrt(max(A * A - Dy * Dy, 0.0))
    return Lx, Ly, Dy, Hz

# ---------------- timeline ----------------
STEPS = 7
STEP0, STEP_F, STEP_MOVE = 0, 30, 23           # each detent: 23 frames moving, 7 resting
LATCH = STEP0 + STEP_F * (STEPS - 1) + STEP_MOVE + 3     # hook drops just after the last step lands
RELEASE = LATCH + 44                           # 1.5 s hold of the folded block
SPRING = 9                                     # frames to spring open
SETTLE_END = RELEASE + SPRING + 24
assert SETTLE_END <= F - 8

def psi_of(f):
    g = (f - 1) % F + 1
    if g < RELEASE:
        u = 0.0
        for k in range(STEPS):
            s = STEP0 + STEP_F * k
            if g >= s + STEP_MOVE: u = k + 1
            elif g >= s: u = k + L.ease_io((g - s) / STEP_MOVE); break
            else: break
        # fold progress is even in "how compact the sheet is" (x length), not in angle
        x_rest, x_max = dims(PSI_REST)[0], dims(PSI_MAX)[0]
        target = x_rest + (x_max - x_rest) * (u / STEPS)
        lo, hi = 0.0, PSI_MAX
        for _ in range(60):
            mid = (lo + hi) / 2
            if dims(mid)[0] > target: lo = mid
            else: hi = mid
        return (lo + hi) / 2
    v = g - RELEASE
    if v < SPRING:                              # springs open fast (paper memory)
        t = v / SPRING
        return PSI_MAX + (PSI_REST - 0.05 - PSI_MAX) * (1 - (1 - t) ** 2.2)
    w = v - SPRING                              # small papery flutter back to rest
    return PSI_REST - 0.05 * math.cos(math.pi * min(w, 24) / 8) * math.exp(-w / 6) if w < 24 else PSI_REST

def sheet_points(psi):
    Lx, Ly, Dy, Hz = dims(psi)
    pts = np.zeros(((NI + 1) * (NJ + 1), 3))
    k = 0
    for j in range(NJ + 1):
        for i in range(NI + 1):
            pts[k] = (i * Lx, j * Ly + (i % 2) * Dy, (j % 2) * Hz); k += 1
    pts[:, 1] -= (NJ * Ly + Dy) / 2
    return pts, NI * Lx

X_LEFT = -dims(PSI_REST)[0] * NI / 2            # the clipped left edge never moves

def frame_points(f):
    pts, w = sheet_points(psi_of(f))
    pts[:, 0] += X_LEFT; pts[:, 2] += Z0
    return pts, X_LEFT + w

def loop_state(f):
    return [psi_of(f)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
# rigid-origami check: every facet keeps its side lengths at every frame
for f in (1, 60, 120, 170, RELEASE + 4, 280):
    p, _ = frame_points(f)
    e1 = np.linalg.norm(p[1] - p[0]); e2 = np.linalg.norm(p[NI + 1] - p[0])
    assert abs(e1 - A) < 1e-9 and abs(e2 - B) < 1e-9, (f, e1, e2)

faces = []
for j in range(NJ):
    for i in range(NI):
        a = j * (NI + 1) + i
        faces.append((a, a + 1, a + NI + 2, a + NI + 1))
p0, _ = frame_points(1)
me = L.mesh_from_arrays('Miura_Sheet', p0, faces)
for poly in me.polygons: poly.use_smooth = False

# ---------------- materials ----------------
def mat_paper():
    m, nt, b = L.nodes_mat('Paper_Coral')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0; nz.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mx = L.mix_rgb(nt, 'MULTIPLY', 0.10); mx.inputs['A'].default_value = L.hex_lin('#EA8566')
    nt.links.new(nz.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    fib = nt.nodes.new('ShaderNodeTexWave'); fib.inputs['Scale'].default_value = 260.0; fib.inputs['Distortion'].default_value = 18.0
    fib.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], fib.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12; bump.inputs['Distance'].default_value = 0.0002
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
    nt.links.new(nz.outputs['Fac'], ad.inputs[0]); nt.links.new(fib.outputs['Fac'], ad.inputs[1])
    nt.links.new(ad.outputs[0], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.78
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.12
    L.sock(b, 'Subsurface Radius').default_value = (1.0, 0.5, 0.35)
    s = L.sock(b, 'Subsurface Scale');  s and setattr(s, 'default_value', 0.0008)
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.30
    sh = L.sock(b, 'Sheen Weight', 'Sheen'); sh and setattr(sh, 'default_value', 0.25)
    return m

def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])

paper = mat_paper()
walnut = L.mat_pbr(c, 'Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Walnut'), scale=4.0, normal=0.6,
                   tint=L.hex_lin('#2E1A0F'), rough_mul=1.25)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
brass = L.mat_metal('Press_Brass', '#C9A055', rough=(0.30, 0.40), aniso=0.3, recess_hex='#5E4520')

# ---------------- set: green leather desk fills the frame ----------------
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#1E3A2A', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
recolour(leather, '#12261A', keep=0.25)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06
desk = L.box('Desk_Top', 1.6, 1.6, 0.03, leather, bevel=0.003); desk.location = (0.30, 0.0, -0.015)
field = L.colour_field(c, '#12261A', cam_az_deg=180, dist=0.80, width=3.0, height=1.8, z0=-0.32, curve_r=0.35, wash=0.0)

W_FLAT = dims(PSI_REST)[0] * NI
Y_FLAT = NJ * B * math.cos(PSI_REST) + dims(PSI_REST)[2]
BAR_W, BAR_H = 0.016, 0.020
BASE_X = W_FLAT + 2 * BAR_W + 0.060
base = L.box('Walnut_Base', BASE_X, Y_FLAT + 0.070, BASE_T, walnut, bevel=0.002)
base.location = (X_LEFT + W_FLAT / 2 - 0.010, 0, BASE_T / 2)
felt = L.box('Felt_Bed', W_FLAT + 0.004, Y_FLAT + 0.030, FELT_T, L.mat_simple('Felt_Charcoal', '#1D1C20', 0.95, noise_scale=1500, bump_s=0.35, var=0.18), bevel=0.0004)
felt.location = (X_LEFT + W_FLAT / 2, 0, BASE_T + FELT_T / 2)
fixed = L.box('Fixed_Bar', BAR_W, Y_FLAT + 0.040, BAR_H, walnut, bevel=0.0015)
fixed.location = (X_LEFT - BAR_W / 2 - 0.0006, 0, BASE_T + BAR_H / 2)
RODS_Y = Y_FLAT / 2 + 0.010
X_RIGHT_END = X_LEFT + W_FLAT + BAR_W + 0.030
for sy in (-1, 1):
    rod = L.cyl(f'Guide_Rod_{sy}', 0.0024, X_RIGHT_END - X_LEFT, 32, brass); rod.rotation_euler = (0, math.radians(90), 0)
    rod.location = ((X_LEFT + X_RIGHT_END) / 2, sy * RODS_Y, BASE_T + BAR_H * 0.55)
post = L.box('End_Post', 0.012, Y_FLAT + 0.040, BAR_H + 0.006, walnut, bevel=0.0015)
post.location = (X_RIGHT_END + 0.006, 0, BASE_T + (BAR_H + 0.006) / 2)
L.engrave_brand(c, base, (X_LEFT - BAR_W - 0.020, 0.0, BASE_T), (0, 0, math.radians(-90)), size=0.0050, depth=0.0005,
                style='inlay', fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))   # near margin, reads left to right

slider = L.empty('Slider')
sb = L.box('Slider_Bar', BAR_W, Y_FLAT + 0.040, BAR_H, walnut, bevel=0.0015); sb.parent = slider; sb.location = (BAR_W / 2 + 0.0006, 0, BAR_H / 2)
for sy in (-1, 1):
    bush = L.cyl(f'Slider_Bush_{sy}', 0.0042, BAR_W + 0.004, 32, brass); bush.rotation_euler = (0, math.radians(90), 0)
    bush.parent = slider; bush.location = (BAR_W / 2 + 0.0006, sy * RODS_Y, BAR_H * 0.55)
for side, obj in ((-1, None), (1, slider)):
    clip = L.box(f'Clip_{side}', 0.010, 0.016, 0.003, brass, bevel=0.0006)
    if obj: clip.parent = obj; clip.location = (-0.002, 0, BAR_H * 0.0 + 0.0028)
    else: clip.location = (X_LEFT + 0.002, 0, Z0 + 0.0028)

# latch hook: hinged on a small brass post in front of where the folded bar comes to rest
X_FOLDED = X_LEFT + dims(PSI_MAX)[0] * NI
hook_p = L.empty('Hook_Pivot'); hook_p.location = (X_FOLDED + BAR_W + 0.012, -(Y_FLAT / 2 + 0.024), BASE_T + BAR_H + 0.006)
hp_post = L.cyl('Hook_Post', 0.0035, BAR_H + 0.006, 24, brass); hp_post.location = (hook_p.location.x, hook_p.location.y, BASE_T + (BAR_H + 0.006) / 2)
arm = L.box('Hook_Arm', 0.026, 0.004, 0.004, brass, bevel=0.0008); arm.parent = hook_p; arm.location = (-0.013, 0, 0.0)
tip = L.box('Hook_Tip', 0.004, 0.004, 0.008, brass, bevel=0.0008); tip.parent = hook_p; tip.location = (-0.024, 0, -0.004)
def hook_angle(f):
    g = (f - 1) % F + 1
    UPA = math.radians(-70)
    if LATCH - 3 <= g < LATCH: return UPA * (1 - L.ease_io((g - (LATCH - 3)) / 3))
    if LATCH <= g < RELEASE - 2:
        u = g - LATCH
        return math.radians(4) * math.sin(math.pi * u / 3) * math.exp(-u / 2) if u < 8 else 0.0
    if RELEASE - 2 <= g < RELEASE + 3: return UPA * L.ease_io((g - (RELEASE - 2)) / 5)
    return UPA
L.bake_transform(hook_p, lambda f: (None, (0.0, hook_angle(f), 0.0), None), 1, F + 1)
hook_p.rotation_mode = 'XYZ'

sheet = L.link('Miura_Sheet', me, paper)
L.add_mesh_cache(c, sheet, 'miura', [frame_points(f)[0] for f in range(1, F + 2)])   # cache first, then thickness
so = sheet.modifiers.new('paper', 'SOLIDIFY'); so.thickness = 0.00035; so.offset = 0.0
L.bake_transform(slider, lambda f: ((frame_points(f)[1], 0.0, BASE_T), None, None), 1, F + 1)

# ---------------- events ----------------
events = []
for k in range(STEPS):
    s = STEP0 + STEP_F * k
    for du in (1, 9, 16):                                  # the paper whispers the whole way through each step
        events.append({'frame': s + du, 'type': 'fold_slide', 'intensity': 0.5})
    events.append({'frame': s + STEP_MOVE, 'type': 'detent', 'intensity': 0.55, 'pitch': 2 ** ([0, 2, 4, 7, 9, 12, 14][k] / 12)})
events.append({'frame': LATCH, 'type': 'latch', 'intensity': 0.7})
events.append({'frame': LATCH + 10, 'type': 'block_chime', 'intensity': 0.6})
events.append({'frame': RELEASE - 1, 'type': 'unlatch', 'intensity': 0.5})
events.append({'frame': RELEASE + 1, 'type': 'spring_open', 'intensity': 0.7})
events.append({'frame': RELEASE + SPRING + 2, 'type': 'paper_settle', 'intensity': 0.45})
events.append({'frame': RELEASE + SPRING + 20, 'type': 'paper_settle', 'intensity': 0.35})        # last flutter lies down
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=80.0, window_size=(0.6, 0.30), window_loc=(0.95, 0.45, 0.22), mullions=False,
                    kelvin_key=4800, exposure=0.9, target=(0, 0, BASE_T))
L._area('Fill_Front', 1.6, 0.45, L.kelvin(5600), (-0.55, -0.06, 0.18), (-0.10, 0.0, BASE_T), size_y=0.12)
L._area('Key_Soft_Front', 1.2, 0.40, L.kelvin(5200), (-0.30, 0.0, 0.60), (0.0, 0.0, BASE_T), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = False
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.42, -0.25, 0.20), (0, 0, BASE_T), size_y=0.10)
CX = X_LEFT + W_FLAT / 2 - 0.012
L.camera(c, target=(CX, 0.0, BASE_T + 0.006), az_deg=180, el_deg=56, dist=0.39, lens=75, fstop=14.0)
bpy.data.objects['Focus'].location = (CX - 0.03, 0.0, BASE_T + 0.006)

L.finish(c, events, {'loop_max_error': err, 'motion': 'rigid-origami Miura sheet (point cache) + keyed slider and latch'})
