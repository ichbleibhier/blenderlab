"""SANDTABLE-01 - Kinetic Sand Table Rose (satisfy.exe factory job).

A walnut sand table, its sand raked into fine concentric rings. A polished steel ball (moved by a hidden magnet
under the dish, like a Sisyphus table) ploughs a five-petal rose through the rings, one petal at a time, pushing
up soft berms either side of its groove. The finished rose is held (payoff). Then a brass comb on the table's rim
lowers into the sand and the sand dish makes one slow turn under it, combing the rose back into fine rings, the
comb lifts and the ball sets off on the first petal again (loop).
Sand: analytic plough/comb heightfield, simulated forward over two loops (steady state) into one PC2 point cache
(frames 1..301). Rigid parts keyed. No physics, no handlers.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=4411)
TAU = 2 * math.pi

# ---------------- dimensions (metres) ----------------
R_SAND = 0.132                       # sand surface radius (tucked 3 mm under the brass dish lip)
R_DISH = 0.135                       # brass dish lip
R_TABLE, RIM_W, RIM_H = 0.162, 0.024, 0.008   # walnut rim: outer radius, width, height above the sand
ZS = 0.032                           # flat sand level
GRID = 0.0013
BALL_R, GROOVE_D = 0.009, 0.0030
GROOVE_W = math.sqrt(2 * BALL_R * GROOVE_D - GROOVE_D ** 2)     # 5.3 mm half-width
BERM_W, BERM_H = 0.0070, 0.0014
TINE_P, TINE_H = 0.0050, 0.00045      # comb: tine pitch, ring amplitude
COMB_R0 = 0.014                      # comb starts 14 mm from the centre (the ball parks there)
A_ROSE, K_ROSE = 0.110, 5

# ---------------- timeline ----------------
D0, D1 = -2, 178                     # ball draws the rose (starts at the centre 3 frames before frame 1)
COMB_DOWN0, COMB_DOWN1 = 222, 230
SPIN0, SPIN1 = 230, 290              # dish turns once under the comb
COMB_UP0, COMB_UP1 = 290, 296

def rose_xy(s):
    """Point on the rose at path parameter s in [0,1] (starts and ends at the centre)."""
    th = math.pi / (2 * K_ROSE) + math.pi * s
    r = A_ROSE * math.cos(K_ROSE * th)
    return r * math.cos(th + math.pi / 2), r * math.sin(th + math.pi / 2)

# arc-length table so the ball moves at a steady, readable speed (slower in and out of the turns at the tips)
SS = np.linspace(0, 1, 6001)
P = np.array([rose_xy(s) for s in SS]); seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
ARC = np.concatenate([[0], np.cumsum(seg)]); LEN = ARC[-1]
def s_of_u(u):
    return float(np.interp(u * LEN, ARC, SS))

def draw_u(f):
    g = (f - 1) % F + 1
    t = (g - D0) % F
    if t > D1 - D0: return None
    u = t / (D1 - D0)
    return u - math.sin(TAU * u * K_ROSE) / (TAU * K_ROSE) * 0.25      # eases a touch at each petal tip/centre

def ball_xy(f):
    u = draw_u(f)
    return (0.0, 0.0) if u is None else rose_xy(s_of_u(u))

def spin(f):
    g = (f - 1) % F + 1
    if g < SPIN0 or g > SPIN1: return 0.0
    u = (g - SPIN0) / (SPIN1 - SPIN0)
    return TAU * (u - math.sin(TAU * u) / TAU)

def comb_drop(f):
    g = (f - 1) % F + 1
    if COMB_DOWN0 <= g < COMB_DOWN1: return 1 - L.ease_io((g - COMB_DOWN0) / (COMB_DOWN1 - COMB_DOWN0))
    if COMB_DOWN1 <= g < COMB_UP0: return 0.0
    if COMB_UP0 <= g < COMB_UP1: return L.ease_io((g - COMB_UP0) / (COMB_UP1 - COMB_UP0))
    return 1.0
COMB_LIFT = 0.010
PHI_COMB = math.pi / 2               # the comb lies along the back radius (+y, world)

# ---------------- sand heightfield (dish-local coordinates) ----------------
n = int(round(2 * R_SAND / GRID)) + 1
xs = np.linspace(-R_SAND, R_SAND, n)
GX, GY = np.meshgrid(xs, xs, indexing='ij')
inside = np.hypot(GX, GY) <= R_SAND
idx = -np.ones(GX.shape, dtype=np.int64); idx[inside] = np.arange(inside.sum())
PX, PY = GX[inside], GY[inside]; PR = np.hypot(PX, PY); PA = np.arctan2(PY, PX)
RINGS = TINE_H * np.cos(TAU * PR / TINE_P) * L.smooth(COMB_R0 - 0.002, COMB_R0 + 0.004, PR)

def plough(h, x, y):
    d = np.hypot(PX - x, PY - y)
    m = d < GROOVE_W + BERM_W
    dm = d[m]
    prof = np.where(dm < GROOVE_W, -GROOVE_D + (BALL_R - np.sqrt(np.maximum(BALL_R ** 2 - dm ** 2, 0))),
                    BERM_H * np.sin(np.pi * np.clip((dm - GROOVE_W) / BERM_W, 0, 1)))
    # blend over the outer berm so the plough never leaves a hard step in the old texture
    wgt = 1 - L.smooth(GROOVE_W + 0.6 * BERM_W, GROOVE_W + BERM_W, dm)
    h[m] = h[m] * (1 - wgt) + prof * wgt

def simulate():
    h = RINGS.copy(); out = []
    combed_upto = None
    for loop in range(2):
        for f in range(1, F + 2):
            if loop == 1 and f == F + 1: out.append(out[0].copy()); break
            g = (f - 1) % F + 1
            u0, u1 = draw_u(f - 1), draw_u(f)
            if u1 is not None:                                  # the ball ploughs along its path this frame
                ua = u0 if u0 is not None else 0.0
                steps = 6
                for k in range(1, steps + 1):
                    uu = ua + (u1 - ua) * k / steps
                    x, y = rose_xy(s_of_u(uu)); plough(h, x, y)
            if SPIN0 < g <= SPIN1:                              # comb passes the points it has swept this frame
                a_prev, a_now = spin(f - 1), spin(f)
                rel = (PHI_COMB - PA - a_prev) % TAU            # dish angle still to turn before the comb reaches the point
                hit = rel <= (a_now - a_prev) + 1e-9
                sel = hit & (PR >= COMB_R0 - 0.002)
                h[sel] = RINGS[sel]
            if loop == 1: out.append(h.copy())
    return out
H = simulate()
assert len(H) == F + 1 and np.abs(H[0] - H[F]).max() < 1e-9

# mesh (dish-local), faces only where all four corners are inside the sand disc
verts0 = np.stack([PX, PY, ZS + H[0]], 1)
faces = []
for i in range(n - 1):
    for j in range(n - 1):
        a, b, c_, d = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
        if min(a, b, c_, d) >= 0: faces.append((a, b, c_, d))
me = L.mesh_from_arrays('Sand', verts0, faces); L.smooth_mesh(me)

# ---------------- materials ----------------
sand_m = L.mat_pbr(c, 'Sand_Fine', 'dense_sand', lambda: L.mat_simple('Sand_Fine', '#D6C4A2', 0.9, noise_scale=900, bump_s=0.4, var=0.2),
                   scale=7.0, tint=L.hex_lin('#FFF6E6'), normal=0.6)
def pale_sand(m, hexc='#EDE3D1', keep=0.30):
    """Fine pale sand: keep the scan's grain (30 %) over a light ivory base; the scan also drives normal + roughness."""
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.25
pale_sand(sand_m)
walnut = L.mat_pbr(c, 'Table_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Table_Walnut'), scale=5.0, normal=0.5,
                   tint=L.hex_lin('#5E4231'), rough_mul=1.4)
brass = L.mat_metal('Dish_Brass', '#CFA960', rough=(0.16, 0.24), aniso=0.3, recess_hex='#5E4520')
brass_dk = L.mat_metal('Comb_Brass', L.BRASS, rough=(0.22, 0.32), aniso=0.6)
ball_m = L.mat_metal('Ball_Steel', '#D8DCE0', rough=(0.03, 0.06), aniso=0.0, recess_hex='#5A5D62')

# ---------------- set ----------------
field = L.colour_field(c, '#123A40', cam_az_deg=-90, dist=0.55, width=3.0, height=1.8, z0=-0.32, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15

# the table stands on a leather-topped desk dyed deep teal: the colour field is a real material, not a studio sweep
leather = L.mat_pbr(c, 'Desk_Leather_Teal', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather_Teal', '#1F5A63', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
DESK_HEX = '#072429'
desk = L.box('Desk_Top', 1.4, 1.1, 0.03, leather, bevel=0.003); desk.location = (0, 0.18, -0.015)
pale_sand(leather, DESK_HEX, keep=0.25)   # same trick: real leather grain over a true deep-teal dye
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06   # matte aniline leather: no grazing glare from the back window
table = L.cyl('Table_Base', R_TABLE, ZS - 0.004, 192, walnut); table.location = (0, 0, (ZS - 0.004) / 2)
bvt = table.modifiers.new('bevel', 'BEVEL'); bvt.width = 0.002; bvt.segments = 3; bvt.limit_method = 'ANGLE'
# walnut rim ring (static), proud of the sand
import bmesh
bm = bmesh.new()
ro = bmesh.ops.create_cone(bm, cap_ends=True, segments=192, radius1=R_TABLE, radius2=R_TABLE, depth=RIM_H + 0.010)
rme = bpy.data.meshes.new('Rim'); bm.to_mesh(rme); bm.free()
rim = L.link('Table_Rim', rme, walnut); rim.location = (0, 0, ZS + RIM_H / 2 - 0.005)
hole = L.cyl('Rim_Hole', R_TABLE - RIM_W, RIM_H + 0.03, 192, None); hole.location = rim.location; hole.hide_render = True; hole.hide_viewport = True
bo = rim.modifiers.new('hole', 'BOOLEAN'); bo.object = hole; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
bvr = rim.modifiers.new('bevel', 'BEVEL'); bvr.width = 0.0015; bvr.segments = 3; bvr.limit_method = 'ANGLE'
for poly in rme.polygons: poly.use_smooth = abs(poly.normal.z) < 0.5      # smooth walls, flat top: booleans can't smear it
L.engrave_brand(c, rim, (0.0, -(R_TABLE - RIM_W / 2), ZS + RIM_H), (0, 0, 0), size=0.0062, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#E6DAC3', 0.5))   # pale holly inlay: reads on dark walnut in any light

dish = L.empty('Sand_Dish')                                     # rotating insert: sand + brass dish
sand = L.link('Sand', me, sand_m, parent=dish)
L.add_mesh_cache(c, sand, 'sand', [np.stack([PX, PY, ZS + h], 1) for h in H])
sub = L.subsurf(sand, render=1, view=0)
lip = L.cyl('Dish_Lip', R_DISH + 0.004, 0.006, 192, brass); lip.parent = dish; lip.location = (0, 0, ZS + 0.0005)
lip_hole = L.cyl('Dish_Lip_Hole', R_SAND - 0.003, 0.02, 192, None); lip_hole.parent = dish; lip_hole.location = lip.location
lip_hole.hide_render = True; lip_hole.hide_viewport = True
bl = lip.modifiers.new('hole', 'BOOLEAN'); bl.object = lip_hole; bl.operation = 'DIFFERENCE'; bl.solver = 'EXACT'
floor = L.cyl('Dish_Floor', R_DISH, 0.004, 192, brass); floor.parent = dish; floor.location = (0, 0, ZS - 0.008)
L.bake_transform(dish, lambda f: (None, (0.0, 0.0, spin(f)), None), 1, F + 1)

# ball (dish is at rest whenever the ball moves, so dish-local == world while drawing; it sits at the centre otherwise)
ball = L.sphere('Steel_Ball', BALL_R, ball_m, seg=96, rings=48)
L.bake_transform(ball, lambda f: ((*ball_xy(f), ZS - GROOVE_D + BALL_R), None, None), 1, F + 1)

# brass comb on a bracket bolted to the static rim at the back
comb = L.empty('Comb')
CL = R_SAND - COMB_R0 + 0.006
bar = L.box('Comb_Bar', 0.008, CL, 0.007, brass_dk, bevel=0.0008); bar.parent = comb; bar.location = (0, COMB_R0 + CL / 2 - 0.003, 0.0105)
ntine = int((R_SAND - COMB_R0) / TINE_P) + 1
for k in range(ntine):
    t = L.box(f'Comb_Tine_{k}', 0.0016, 0.0018, 0.0090, brass_dk, bevel=0.0003); t.parent = comb
    t.location = (0, COMB_R0 + k * TINE_P + TINE_P / 2, 0.0030)
arm = L.box('Comb_Arm', 0.008, 0.008, 0.030, brass_dk, bevel=0.0008); arm.parent = comb; arm.location = (0, R_TABLE - RIM_W / 2, 0.022)
L.bake_transform(comb, lambda f: ((0.0, 0.0, ZS - 0.0012 + COMB_LIFT * comb_drop(f)), None, None), 1, F + 1)
hinge = L.cyl('Comb_Hinge_Post', 0.006, 0.016, 48, brass_dk); hinge.location = (0, R_TABLE - RIM_W / 2, ZS + RIM_H + 0.008)

def loop_state(f):
    x, y = ball_xy(f)
    return [x, y, math.cos(spin(f)), math.sin(spin(f)), comb_drop(f)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events ----------------
events = []
for f in range(1, D1 + 1, 6):
    u = draw_u(f)
    if u is not None:
        events.append({'frame': f, 'type': 'sand_plough', 'intensity': 0.45, 'pan': ball_xy(f)[0] / 0.11})
for p in range(K_ROSE):
    fr = int(round(D0 + (p + 0.5) / K_ROSE * (D1 - D0)))
    if 1 <= fr <= F: events.append({'frame': fr, 'type': 'petal_tip', 'intensity': 0.5})
events.append({'frame': D1 + 2, 'type': 'rose_complete', 'intensity': 0.7})
events.append({'frame': COMB_DOWN1, 'type': 'comb_down', 'intensity': 0.5})
for f in range(SPIN0 + 4, SPIN1, 7):
    events.append({'frame': f, 'type': 'comb_rake', 'intensity': 0.5})
events.append({'frame': COMB_UP1, 'type': 'comb_up', 'intensity': 0.4})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (DOMES-01 recipe: low raking back window, front fill, field light, warm rim) ----------------
L.rig_window_bounce(c, window_energy=95.0, window_size=(0.6, 0.30), window_loc=(-0.35, 1.05, 0.19), mullions=False,
                    kelvin_key=4800, exposure=1.05, target=(0, 0, ZS))
L._area('Fill_Front', 1.8, 0.45, L.kelvin(5600), (0.06, -0.55, 0.06), (0.0, -0.12, ZS), size_y=0.12)
L._area('Field_Light', 0.35, 0.9, L.kelvin(5200), (0.0, 0.25, -0.06), (0.0, 0.90, -0.30), size_y=0.5)
L._area('Rim_Warm', 2.5, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.14), (0, 0, ZS), size_y=0.10)
L.camera(c, target=(0.0, 0.012, ZS), az_deg=-90, el_deg=62, dist=0.60, lens=75, fstop=13.0)
bpy.data.objects['Focus'].location = (0.0, -0.01, ZS)

L.finish(c, events, {'loop_max_error': err, 'motion': 'plough/comb sand heightfield (PC2, 2-loop warm-up) + keyed ball, dish, comb'})
