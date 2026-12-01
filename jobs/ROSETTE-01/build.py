"""ROSETTE-01 — Rosette Stamp & Healing Roller (satisfy.exe factory job, V28 engine).

A mirror-steel guilloche die on a walnut handle presses four rosettes into a slab of terracotta stoneware
(2x2 tile), lifts out of frame for the payoff, then a walnut rolling pin on brass rails heals the clay flat
while the die comes back down onto rosette A. Reverse-state loop: frame 301 == frame 1 exactly.
Clay = heightfield point cache (plastic: each imprint keeps its deepest press until the roller passes).
Set: terracotta on a deep-teal seamless sweep (colour field), black marble plinth, gilt maker's mark.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=2911)
M = 0.001

# ---------------- dimensions (mm) ----------------
SX = SY = 120.0; SZ = 20.0           # clay slab
BOARD = (150.0, 140.0, 8.0)          # walnut bat under the clay
PL = (200.0, 200.0, 36.0)            # black marble plinth
Z_PL = PL[2]                         # plinth top (sweep floor at 0)
Z_TOP = Z_PL + BOARD[2] + SZ         # clay top surface (mm)
R_DIE, RELIEF = 24.5, 1.2            # die radius, relief height
D_MAX = 1.45                         # die tip depth at full press (flat face kisses 0.25 mm)
PITCH = 52.0
POS = {'A': (-26.0, -26.0), 'B': (26.0, -26.0), 'C': (-26.0, 26.0), 'D': (26.0, 26.0)}
R_ROLL = 18.0

def rosette_n(x, y):
    """Die feature 0..1 (original guilloche rosette, 8 petals) in die-local mm."""
    r = np.hypot(x, y); a = np.arctan2(y, x)
    rr = 18.0 * (1 + 0.18 * np.cos(8 * a))
    v = np.exp(-((r - rr) / 1.6) ** 2) + 0.85 * np.exp(-((r - 0.55 * rr) / 1.3) ** 2) + 0.7 * np.exp(-(r / 2.2) ** 2)
    return np.clip(v, 0, 1) * (r < R_DIE - 1.0)

# ---------------- die schedule: (tau, rosette, d mm) ; d<0 = above the clay, tau = frame-1 (may be negative) -----
KEYS = [(-38, 'A', -320), (-22, 'A', -40), (-6, 'A', 0.0), (16, 'A', D_MAX), (22, 'A', D_MAX), (34, 'A', -12),
        (46, 'B', -12), (54, 'B', 0.0), (72, 'B', D_MAX), (76, 'B', D_MAX), (88, 'B', -12),
        (100, 'C', -12), (110, 'C', 0.0), (136, 'C', D_MAX), (142, 'C', D_MAX), (154, 'C', -12),
        (166, 'D', -12), (174, 'D', 0.0), (192, 'D', D_MAX), (196, 'D', D_MAX), (226, 'D', -320), (262, 'A', -320)]

def die_state(tau):
    """(x, y, d) of the die face centre at loop time tau (periodic, 300)."""
    t = (tau + 38) % F - 38
    for (t0, k0, d0), (t1, k1, d1) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            u = L.ease_io((t - t0) / (t1 - t0))
            (x0, y0), (x1, y1) = POS[k0], POS[k1]
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, d0 + (d1 - d0) * u
    k = KEYS[-1]; return (*POS[k[1]], k[2])

# roller: x of the contact line (mm) over the loop; parks off-frame left, rolls through, leaves right, jumps back hidden
def roller_x(tau):
    t = tau % F
    if t < 244 or t > 293: return -175.0
    return -175.0 + 350.0 * L.ease_io((t - 244) / 49.0) if t <= 293 else -175.0

# ---------------- clay heightfield ----------------
RES = 160
xs = np.linspace(-SX / 2, SX / 2, RES); ys = np.linspace(-SY / 2, SY / 2, RES)
GX, GY = np.meshgrid(xs, ys, indexing='ij'); GX, GY = GX.ravel(), GY.ravel()
rng = np.random.default_rng(5)
edge = (np.abs(GX) > SX / 2 - 0.1) | (np.abs(GY) > SY / 2 - 0.1)
# hand-cut sides: smooth low-frequency waviness (+-0.5 mm), never per-vertex noise (that reads as vertical streaks)
JX = np.where(edge, 0.5 * np.sin(GY * 0.11 + 1.3) * np.sin(GY * 0.047), 0.0); JY = np.where(edge, 0.5 * np.sin(GX * 0.093 + 0.4) * np.sin(GX * 0.051 + 2.0), 0.0)
SHAPE = {k: rosette_n(GX - p[0], GY - p[1]) for k, p in POS.items()}
RAD = {k: np.hypot(GX - p[0], GY - p[1]) for k, p in POS.items()}

def depth_field(tau_end):
    """Clay depth (mm, + = down) at loop time tau_end, integrating plastic imprint since the last heal."""
    # each rosette keeps the deepest die tip depth reached at it since the roller last passed (plastic clay)
    hist = {k: 0.0 for k in POS}
    t0 = -38
    for t in np.arange(t0, tau_end + 1e-6, 0.5):
        x, y, d = die_state(t)
        for k, p in POS.items():
            if abs(x - p[0]) < 1e-6 and abs(y - p[1]) < 1e-6:
                hist[k] = max(hist[k], d)
    dz = np.zeros(GX.shape)
    for k in POS:
        d = hist[k]
        if d <= 0: continue
        under = RAD[k] < R_DIE
        inside = np.clip(d - RELIEF * (1 - SHAPE[k]), 0, None) * under
        bulge = -0.28 * d * np.exp(-((RAD[k] - R_DIE - 1.6) / 1.8) ** 2) * (RAD[k] >= R_DIE - 0.5)
        dz += inside + bulge
    return dz, hist

frames = []; base = np.stack([GX + JX, GY + JY, np.full(GX.shape, Z_TOP)], 1)
for f in range(1, F + 2):
    tau = (f - 1) % F
    xr = roller_x(tau)
    if 244 <= tau <= 293:                         # during the heal pass, imprints exist ahead of the line only
        dz, _ = depth_field(min(tau, 243))
        dz = dz * L.smooth(xr - 2.0, xr + 7.0, GX)
    elif tau > 293:
        dz = np.zeros(GX.shape)
    else:
        dz, _ = depth_field(tau)
        if tau < 34:                              # A's press started at tau=-6 of this same loop (after the heal)
            pass
    p = base.copy(); p[:, 2] -= dz
    # the die starts pressing A before the loop point: tau in (294, 300] must show A's start
    if tau > 293:
        x, y, d = die_state(tau)
        if d > 0:
            k = 'A'; p[:, 2] -= np.clip(d - RELIEF * (1 - SHAPE[k]), 0, None) * (RAD[k] < R_DIE)
    frames.append(p * M)
err = float(np.abs(frames[-1] - frames[0]).max())
print(f'clay cache loop error {err:.3e} m', flush=True)
assert err < 1e-9, err

verts = [tuple(v) for v in base * M]
faces = [(i * RES + j, (i + 1) * RES + j, (i + 1) * RES + j + 1, i * RES + j + 1) for i in range(RES - 1) for j in range(RES - 1)]
me = L.mesh_from_arrays('Clay_Slab', verts, faces); L.smooth_mesh(me)
uv = me.uv_layers.new(name='UVMap')
uvs = np.zeros((len(me.loops), 2)); vi = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', vi)
uvs[:, 0] = (GX[vi] + SX / 2) / 400.0; uvs[:, 1] = (GY[vi] + SY / 2) / 400.0
uv.data.foreach_set('uv', uvs.ravel())

# ---------------- materials ----------------
def mat_clay():
    tex = L.polyhaven(c, 'clay_plaster')
    m, nt, b = L.nodes_mat('Clay_Terracotta')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if tex:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (4.0, 4.0, 4.0)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        def img(path, nc):
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True)
            n.projection = 'BOX'; n.projection_blend = 0.25      # top: XY (the slab only moves in z), sides: stable
            if nc: n.image.colorspace_settings.name = 'Non-Color'
            nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
        d = img(tex['diff'], False)
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.55
        nt.links.new(d.outputs['Color'], hs.inputs['Color'])
        mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin('#E39C6E')
        nt.links.new(hs.outputs['Color'], mx.inputs['A']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        if 'nor' in tex:
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.45
            nt.links.new(img(tex['nor'], True).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    else:
        b.inputs['Base Color'].default_value = L.hex_lin('#B07A55')
    # satin clay with patchy damp streaks (roughness 0.45-0.75)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 30.0; nz.inputs['Detail'].default_value = 4.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = 0.35; rm.inputs['From Max'].default_value = 0.7
    rm.inputs['To Min'].default_value = 0.46; rm.inputs['To Max'].default_value = 0.76
    nt.links.new(nz.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
    s = L.sock(b, 'Subsurface Weight', 'Subsurface')
    if s: s.default_value = 0.06
    r = L.sock(b, 'Subsurface Radius')
    if r: r.default_value = (0.002, 0.0008, 0.0005)
    return m

clay_m = mat_clay()
steel = L.mat_metal('Die_Mirror_Steel', '#C8CCD0', rough=(0.05, 0.09), aniso=0.4, recess_hex='#6A6E72')
brass = L.mat_metal('Brass_Polished', L.BRASS, rough=(0.16, 0.24), aniso=0.0)
walnut = L.mat_pbr(c, 'Walnut_Satin', 'natural_walnut_veneer', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#9A7A62'), normal=0.7)
marble = L.mat_marble_nero('Marble_Nero', scale=7.0)

clay = L.link('Clay_Slab', me, clay_m)
L.add_mesh_cache(c, clay, 'clay', frames)
sol = clay.modifiers.new('thickness', 'SOLIDIFY'); sol.thickness = SZ * M; sol.offset = -1; sol.use_even_offset = True
bv = clay.modifiers.new('soft_edge', 'BEVEL'); bv.width = 0.0012; bv.segments = 3; bv.limit_method = 'ANGLE'
L.subsurf(clay, render=1)

board = L.box('Walnut_Bat', BOARD[0] * M, BOARD[1] * M, BOARD[2] * M, walnut, bevel=0.0015)
board.location = (0, 0, (Z_PL + BOARD[2] / 2) * M)
plinth = L.box('Marble_Plinth', PL[0] * M, PL[1] * M, PL[2] * M, marble, bevel=0.002)
plinth.location = (0, 0, PL[2] / 2 * M)
L.engrave_brand(c, board, (0.0, (-BOARD[1] / 2 + 6.0) * M, (Z_PL + BOARD[2]) * M), (0, 0, 0), size=0.0050, depth=0.0005, style='gilt')

# rails for the roller: low brass bars on the marble; the roller rides on 38 mm brass wheels (body touches the clay)
Y_RAIL = BOARD[1] / 2 + 9.0
R_WHEEL = R_ROLL + (Z_TOP - Z_PL - 6.0)          # wheel radius so the wheel rim sits on a 6 mm rail
for s in (-1, 1):
    r = L.box(f'Rail_{s}', 300 * M, 6 * M, 6 * M, brass, bevel=0.0008); r.location = (0, s * Y_RAIL * M, (Z_PL + 3) * M)

# ---------------- die (mirror steel rosette face, walnut handle, brass ferrule) ----------------
rings, segs = 70, 180
dv = [(0.0, 0.0, -RELIEF * float(rosette_n(np.array(0.0), np.array(0.0))) * M)]
for i in range(1, rings + 1):
    r = R_DIE * i / rings
    for j in range(segs):
        a = 2 * math.pi * j / segs; x, y = r * math.cos(a), r * math.sin(a)
        dv.append((x * M, y * M, -RELIEF * float(rosette_n(np.array(x), np.array(y))) * M))
df = [(0, 1 + j, 1 + (j + 1) % segs) for j in range(segs)]
for i in range(rings - 1):
    a0, a1 = 1 + i * segs, 1 + (i + 1) * segs
    df += [(a0 + j, a0 + (j + 1) % segs, a1 + (j + 1) % segs, a1 + j) for j in range(segs)]
# side wall up 22 mm and a cap
top0 = len(dv)
for j in range(segs):
    a = 2 * math.pi * j / segs; dv.append((R_DIE * M * math.cos(a), R_DIE * M * math.sin(a), 0.022))
a1 = 1 + (rings - 1) * segs
df += [(a1 + j, a1 + (j + 1) % segs, top0 + (j + 1) % segs, top0 + j) for j in range(segs)]
df.append(tuple(top0 + j for j in range(segs - 1, -1, -1)))
die_me = L.mesh_from_arrays('Die', dv, df); L.smooth_mesh(die_me)
die = L.link('Die', die_me, steel)
try:
    bpy.context.view_layer.objects.active = die; die.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
except Exception:
    pass
fer = L.cyl('Die_Ferrule', 15 * M, 10 * M, 64, brass); fer.parent = die; fer.location = (0, 0, 0.027)
hd = L.cyl('Die_Handle', 13 * M, 95 * M, 64, walnut, r2=11 * M); hd.parent = die; hd.location = (0, 0, 0.032 + 0.0475)
knob = L.sphere('Die_Knob', 14 * M, walnut); knob.parent = die; knob.location = (0, 0, 0.13); knob.scale = (1, 1, 0.7)

def die_tf(f):
    x, y, d = die_state((f - 1) % F)
    return ((x * M, y * M, (Z_TOP - d + RELIEF) * M), None, None)
L.bake_transform(die, die_tf, 1, F + 1)

# ---------------- roller ----------------
roller = L.empty('Roller')
body = L.cyl('Roller_Body', R_ROLL * M, 2 * (Y_RAIL - 8) * M, 96, walnut); body.parent = roller; body.rotation_euler = (math.radians(90), 0, 0)
for s in (-1, 1):
    cap = L.cyl(f'Roller_Wheel_{s}', R_WHEEL * M, 7 * M, 128, brass); cap.parent = roller
    hub = L.cyl(f'Roller_Hub_{s}', 9 * M, 9 * M, 48, steel); hub.parent = roller
    hub.rotation_euler = (math.radians(90), 0, 0); hub.location = (0, s * (Y_RAIL + 1.5) * M, 0)
    cap.rotation_euler = (math.radians(90), 0, 0); cap.location = (0, s * Y_RAIL * M, 0)
    ax = L.cyl(f'Roller_Axle_{s}', 4 * M, 16 * M, 32, steel); ax.parent = roller
    ax.rotation_euler = (math.radians(90), 0, 0); ax.location = (0, s * (Y_RAIL + 12) * M, 0)
L.bake_transform(roller, lambda f: ((roller_x((f - 1) % F) * M, 0, (Z_TOP + R_ROLL) * M),
                                    (0, roller_x((f - 1) % F) / R_WHEEL, 0), None), 1, F + 1)

# ---------------- set, light, camera ----------------
L.rig_blind_sun(c, azim_deg=172, elev_deg=12, sun_energy=19.0, slat_rot_deg=30, fill=0.45, rim=3.5, card=0.4, exposure=-0.25,
                target=(0, 0, Z_TOP * M))
L.hdri(c, 'music_hall_01', strength=0.18, rot_deg=200, background=(0.02, 0.05, 0.055))
L._spot('Hero_Pool', 9.0, (0.06, -0.22, 0.42), (0, 0, Z_TOP * M), 24, blend=0.6, radius=0.04, color=L.kelvin(4300))   # soft pool on the tile only
L.color_sweep(c, '#04857C', y_wall=0.42, wash=3.5)
cam = L.camera(c, target=(0.0, -0.004, Z_TOP * M - 0.006), az_deg=-90, el_deg=47, dist=0.37, lens=70, fstop=11.0)
bpy.data.objects['Focus'].location = (0.0, -0.030, (Z_PL + BOARD[2] + 6) * M)   # focus between tile and maker's mark

# ---------------- events ----------------
ev = []
for k, (tc_, tl) in {'A': (-6, 22), 'B': (54, 76), 'C': (110, 142), 'D': (174, 196)}.items():
    ev.append({'frame': (tc_ % F) + 1, 'type': 'clay_press', 'intensity': 0.75 if k != 'C' else 0.9})
    ev.append({'frame': tl + 3, 'type': 'die_release', 'intensity': 0.6})
ev += [{'frame': 215, 'type': 'payoff_thock', 'intensity': 0.7},
       {'frame': 252, 'type': 'roller_roll', 'intensity': 0.6}, {'frame': 266, 'type': 'roller_roll', 'intensity': 0.75},
       {'frame': 280, 'type': 'roller_roll', 'intensity': 0.5}, {'frame': 289, 'type': 'rail_stop', 'intensity': 0.4}]
L.finish(c, ev, {'clay_grid': RES, 'loop_error_m': err})
