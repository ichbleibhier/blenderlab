"""VORTEX-01 — Gravity Well (satisfy.exe factory job). Seamless 10 s loop.

A spun-aluminium gravity-well funnel (lathe rings, radial anisotropic sheen) on brass legs and a walnut base.
A brass twin-rail chute holds a queue of chrome bearings and cat's-eye glass marbles; every second the front ball
is released tangentially and spirals inward — faster and faster, banking as it goes — until it drops through the
centre into a brass drain. Several balls orbit at once. 10 releases per loop, ball kinds cycle with period 10,
so frame 301 == frame 1. Rigid, analytic motion with true rolling rotation (no-slip).
'satisfy.exe' is engraved into the brass rim inlay.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh
from mathutils import Quaternion, Vector

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=2718)
M = 0.001
RB = 7.0                         # ball radius (mm): big enough to read at phone size
R0, RH = 110.0, 13.0             # funnel outer radius of the well, drain hole radius
K = 690.0                        # well depth constant: z(r) = -K (1/r - 1/R0)
ZRIM = 118.0                     # rim height above the base (mm)
RIN = 103.0                      # ball entry radius
T_SPIRAL = 150                   # frames from release to drain
DT_REL = 30                      # one release per second
N_SLOTS = 10                     # 10 releases per loop -> period 300
Q_SLOTS = 4                      # balls waiting in the chute
PHI_E = math.radians(128)        # entry angle on the rim (back-left)

def zf(r):       return -K * (1.0 / r - 1.0 / R0) if r < R0 else 0.0
def dzf(r):      return K / (r * r) if r < R0 else 0.0

# ---------------- orbit (precomputed once, reused by every ball) ----------------
SUB = 8
def orbit_track():
    """Ball centre positions for one spiral (T_SPIRAL frames, SUB substeps) in funnel space (mm)."""
    n = T_SPIRAL * SUB + 1
    u = np.linspace(0, 1, n)
    r = RIN * (RH / RIN) ** (u ** 1.35)                     # slow decay outside, fast plunge near the hole
    w0 = 2 * math.pi / 1.6                                  # rad/s at entry
    w = w0 * (RIN / r) ** 1.5
    w = np.minimum(w, 2 * math.pi * 7.0)                    # cap ~7 rev/s (motion blur handles the rest)
    th = PHI_E + np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2 * (1.0 / (FPS * SUB)))])
    zc = np.array([zf(x) for x in r]) + RB * np.sqrt(1 + np.array([dzf(x) for x in r]) ** 2)
    return np.stack([r * np.cos(th), r * np.sin(th), zc + ZRIM], 1), r
ORB, ORB_R = orbit_track()

# chute line: from the entry point back along -tangent, rising 7 deg
E = np.array([RIN * math.cos(PHI_E), RIN * math.sin(PHI_E), ZRIM + RB])
TAN = np.array([-math.sin(PHI_E), math.cos(PHI_E), 0.0])        # CCW orbit direction at entry
UP = math.tan(math.radians(7))
def chute_pt(s):    # s mm behind the entry point
    return E - TAN * s + np.array([0, 0, UP * s])
SLOT = 2 * RB + 0.3

def ball_state(k, t):
    """Position (mm) of ball slot k at time t (frames). None when hidden (in the drain / hopper)."""
    rel = (k * DT_REL) % F                           # release frame of this slot
    a = (t - 1 - rel) % F                            # frames since release (0..299)
    if a < T_SPIRAL:
        i = min(int(round(a * SUB)), len(ORB) - 1); return ORB[i], 'orbit', a
    if a < T_SPIRAL + 12:                            # falls into the drain
        tt = (a - T_SPIRAL) / FPS; p = ORB[-1].copy(); p[2] -= 0.5 * 9810 * tt * tt; return p, 'drop', a
    w = F - a                                        # frames until next release
    if w <= Q_SLOTS * DT_REL:
        q = w / DT_REL                               # queue position (0 = next out)
        qi = math.floor(q); frac = q - qi
        adv = L.ease_out(min(1.0, (1 - frac) * DT_REL / 9.0), 2) if frac > 0 else 1.0
        s = (qi + 1 - adv) * SLOT if qi < Q_SLOTS else (Q_SLOTS + 6) * SLOT
        if w > (Q_SLOTS - 0.3) * DT_REL:             # roll in from off-frame up the chute
            s = SLOT * (Q_SLOTS + 8 * (w - (Q_SLOTS - 0.3) * DT_REL) / (0.3 * DT_REL)) + Q_SLOTS * 0
        return chute_pt(max(s, 0.0)), 'queue', a
    return None, 'hidden', a

# ---------------- materials ----------------
chrome = L.mat_simple('Chrome_Bearing', '#E6E8EA', 0.035, metal=1.0)
def mat_glass(name, tint):
    m, nt, b = L.nodes_mat(name)
    b.inputs['Base Color'].default_value = L.hex_lin(tint)
    s = L.sock(b, 'Transmission Weight', 'Transmission'); s.default_value = 1.0
    b.inputs['Roughness'].default_value = 0.0; b.inputs['IOR'].default_value = 1.5
    return m
def mat_vane(name, hexc):
    return L.mat_simple(name, hexc, 0.35, coat=0.2)
def mat_spun(name='Spun_Aluminium'):
    m, nt, b = L.nodes_mat(name)
    b.inputs['Base Color'].default_value = L.hex_lin('#3A3D42'); b.inputs['Metallic'].default_value = 1.0
    tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'
    nt.links.new(tg.outputs['Tangent'], b.inputs['Tangent'])
    a = L.sock(b, 'Anisotropic')
    if a: a.default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord')
    rings = nt.nodes.new('ShaderNodeTexWave'); rings.wave_type = 'RINGS'; rings.inputs['Scale'].default_value = 420.0
    rings.inputs['Distortion'].default_value = 0.3; nt.links.new(tc.outputs['Object'], rings.inputs['Vector'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.26; rr.inputs['To Max'].default_value = 0.36
    nz_ = L.noise(nt, 35.0, 4.0); nt.links.new(nz_.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])   # no ring pattern: avoids moire
    return m
spun = mat_spun()
brass = L.mat_metal('Aged_Brass', '#B79A62', rough=(0.14, 0.28), aniso=0.3, recess_hex='#4A3A20')
walnut = L.mat_pbr(c, 'Walnut', 'natural_walnut_veneer', L.mat_wood_proc, scale=5.0, tint=L.hex_lin('#7A5A40'))
blackfill = L.mat_simple('Engraving_Black', '#141210', 0.55)

# ---------------- funnel (lathe) ----------------
prof = []
for r in np.linspace(RH, R0, 160):
    prof.append((r, zf(r)))
for r in np.linspace(R0 + 0.5, R0 + 22.0, 10):
    prof.append((r, 0.0))
prof.append((R0 + 23.0, -1.0)); prof.append((R0 + 23.5, -4.0))
NA = 192
verts, faces = [], []
for (r, z) in prof:
    for j in range(NA):
        a = 2 * math.pi * j / NA
        verts.append((r * math.cos(a) * M, r * math.sin(a) * M, (z + ZRIM) * M))
NP = len(prof)
for i in range(NP - 1):
    for j in range(NA):
        faces.append((i * NA + j, i * NA + (j + 1) % NA, (i + 1) * NA + (j + 1) % NA, (i + 1) * NA + j))
fme = L.mesh_from_arrays('Funnel', verts, faces); L.smooth_mesh(fme)
funnel = L.link('Funnel', fme, spun)
sol = funnel.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.0015; sol.offset = -1
L.subsurf(funnel, 1)

# brass rim inlay with engraved brand (boolean) + dark fill
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=192, radius=0.150)
ring_in = bmesh.new()
ime = bpy.data.meshes.new('Inlay')
inner = [((R0 + 6) * M * math.cos(2 * math.pi * j / 192), (R0 + 6) * M * math.sin(2 * math.pi * j / 192)) for j in range(192)]
outer = [((R0 + 20) * M * math.cos(2 * math.pi * j / 192), (R0 + 20) * M * math.sin(2 * math.pi * j / 192)) for j in range(192)]
iv = [(x, y, (ZRIM + 0.9) * M) for x, y in inner] + [(x, y, (ZRIM + 0.9) * M) for x, y in outer]
iv += [(x, y, (ZRIM - 0.1) * M) for x, y in inner] + [(x, y, (ZRIM - 0.1) * M) for x, y in outer]
f_ = []
for j in range(192):
    k = (j + 1) % 192
    f_.append((j, k, 192 + k, 192 + j)); f_.append((384 + j, 576 + j, 576 + k, 384 + k))
    f_.append((j, 384 + j, 384 + k, k)); f_.append((192 + j, 192 + k, 576 + k, 576 + j))
ime = L.mesh_from_arrays('Rim_Inlay', iv, f_)
inlay = L.link('Rim_Inlay', ime, brass)
bm.free(); ring_in.free()
BR_ANG = math.radians(-62)                       # front of the rim, toward the camera
bx, by = (R0 + 13) * M * math.cos(BR_ANG), (R0 + 13) * M * math.sin(BR_ANG)
eng = L.text('Rim_Engraving', 'satisfy.exe', 0.0075, 0.0014, brass)
eng.rotation_euler = (0, 0, BR_ANG + math.pi / 2); eng.location = (bx, by, (ZRIM + 0.9) * M)
eng.hide_render = True; eng.hide_viewport = True
bo = inlay.modifiers.new('engrave', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = eng
try: bo.solver = 'EXACT'
except Exception: pass
fill = L.text('Engraving_Fill', 'satisfy.exe', 0.0075, 0.0003, blackfill)
fill.rotation_euler = (0, 0, BR_ANG + math.pi / 2); fill.location = (bx, by, (ZRIM + 0.35) * M)

# legs, base, drain
base = L.cyl('Base', (R0 + 35) * M, 0.022, 128, walnut); base.location = (0, 0, 0.011)
bb = base.modifiers.new('bevel', 'BEVEL'); bb.width = 0.002; bb.segments = 3; bb.limit_method = 'ANGLE'
for k in range(3):
    a = math.radians(90 + 120 * k)
    LR_ = (R0 + 13) * M
    leg = L.cyl(f'Leg_{k}', 0.0045, ZRIM * M - 0.02, 32, brass); leg.location = (LR_ * math.cos(a), LR_ * math.sin(a), (ZRIM * M + 0.02) / 2)
    foot = L.cyl(f'Foot_{k}', 0.009, 0.004, 32, brass); foot.location = (LR_ * math.cos(a), LR_ * math.sin(a), 0.024)
ZH = ZRIM + zf(RH)
drain = L.cyl('Drain', 0.016, ZH * M - 0.022, 48, brass); drain.location = (0, 0, 0.022 + (ZH * M - 0.022) / 2)
dcol = L.cyl('Drain_Collar', 0.020, 0.008, 48, brass); dcol.location = (0, 0, (ZH - 6) * M)

# chute: two brass rails + end stop posts
for side in (-1, 1):
    nrm = np.array([math.cos(PHI_E), math.sin(PHI_E), 0]) * side * (RB * 0.8)
    p0 = chute_pt(-2.0) + nrm - np.array([0, 0, RB * 0.75]); p1 = chute_pt(220.0) + nrm - np.array([0, 0, RB * 0.75])
    mid, d = (p0 + p1) / 2, p1 - p0
    rail = L.cyl(f'Chute_Rail_{side}', 0.0016, float(np.linalg.norm(d)) * M, 24, brass)
    rail.location = tuple(mid * M)
    rail.rotation_euler = Vector(tuple(d)).to_track_quat('Z', 'Y').to_euler()
for s in (40.0, 120.0, 200.0):
    p = chute_pt(s)
    post = L.cyl('Chute_Post', 0.003, (p[2] - RB) * M - 0.022, 24, brass); post.location = (p[0] * M, p[1] * M, ((p[2] - RB) * M + 0.022) / 2)

# ---------------- balls: 10 slots, kinds cycle with the loop ----------------
VANES = ['#2F6FD0', '#E08A2E', '#2FA36A', '#D04A5A', '#7A4FC0']
for k in range(N_SLOTS):
    root = L.empty(f'Ball_{k}')
    root.rotation_mode = 'QUATERNION'
    if k % 2 == 0:
        sp = L.sphere(f'Ball_{k}_Chrome', RB * M, chrome, seg=48, rings=24); sp.parent = root
    else:
        col = VANES[(k // 2) % len(VANES)]
        sp = L.sphere(f'Ball_{k}_Glass', RB * M, mat_glass(f'Glass_{k}', '#F4F7F8'), seg=48, rings=24); sp.parent = root
        vm = mat_vane(f'Vane_{k}', col)
        for v in range(3):
            vane = L.sphere(f'Ball_{k}_Vane_{v}', RB * 0.62 * M, vm, seg=24, rings=12); vane.parent = root
            vane.scale = (1.0, 0.07, 1.0); vane.rotation_euler = (0, 0, math.radians(60 * v))
    q = Quaternion((1, 0, 0, 0))
    prev = None
    for f in range(1, F + 2):
        pos, mode, a = ball_state(k, float(f))
        if pos is None:
            root.hide_render = True; root.location = (0, 0, -1)
        else:
            root.hide_render = False; root.location = tuple(pos * M)
            if prev is not None and mode in ('orbit', 'queue'):
                v = (pos - prev)                        # mm per frame
                n = Vector((0, 0, 1))
                if mode == 'orbit':
                    r = math.hypot(pos[0], pos[1]); g = dzf(r)
                    n = Vector((-g * pos[0] / r, -g * pos[1] / r, 1.0)).normalized()
                w = n.cross(Vector(tuple(v))) / RB         # rad per frame, no-slip rolling
                ang = w.length
                if ang > 1e-9:
                    q = Quaternion(w.normalized(), ang) @ q
            root.rotation_quaternion = q
        prev = pos
        root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_quaternion', frame=f)
        root.keyframe_insert('hide_render', frame=f)
        for ch in root.children: ch.hide_render = root.hide_render; ch.keyframe_insert('hide_render', frame=f)
    L.set_interp(root, 'LINEAR')
    for fc in L.fcurves(root):
        if fc.data_path == 'hide_render':
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    for ch in root.children: L.set_interp(ch, 'CONSTANT')

c.scene.render.use_motion_blur = True
c.scene.render.motion_blur_shutter = 0.5

# ---------------- set, light, camera ----------------
# premium set: gilded concert-hall HDRI as blurred background (gold bokeh) + polished black marble surface
L.hdri(c, 'music_hall_01', strength=0.7, rot_deg=200)
def mat_black_marble():
    m, nt, b = L.nodes_mat('Black_Marble')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 12.0
    nz.inputs['Distortion'].default_value = 6.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 1.1; wv.inputs['Distortion'].default_value = 9.0
    wv.inputs['Detail'].default_value = 8.0; nt.links.new(nz.outputs['Color'], wv.inputs['Vector'])
    vr = nt.nodes.new('ShaderNodeValToRGB'); e = vr.color_ramp.elements
    e[0].position = 0.0; e[0].color = L.hex_lin('#0A0A0C'); e[1].position = 0.975; e[1].color = L.hex_lin('#111114')
    v2 = vr.color_ramp.elements.new(0.996); v2.color = L.hex_lin('#7A7672')
    nt.links.new(wv.outputs['Fac'], vr.inputs['Fac']); nt.links.new(vr.outputs['Color'], b.inputs['Base Color'])
    rr = L.noise(nt, 12.0, 4.0); rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = 0.05; rm.inputs['To Max'].default_value = 0.12
    nt.links.new(rr.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
    s = L.sock(b, 'Coat Weight', 'Clearcoat')
    if s: s.default_value = 0.6
    return m
slab = L.box('Marble_Table', 2.4, 2.4, 0.04, mat_black_marble(), bevel=0.002); slab.location = (0, 0, -0.02)
c.scene.view_settings.exposure = -0.55
L._area('Softbox_Key', 30.0, 0.8, (1.0, 0.95, 0.88), (-0.35, -0.25, 0.65), (0, 0, 0.1), size_y=0.6)
L._area('Strip_Rim', 10.0, 0.08, (1.0, 0.85, 0.7), (0.30, 0.40, 0.30), (0, 0, 0.11), size_y=0.7)
L._area('Fill', 3.0, 0.6, (0.85, 0.9, 1.0), (0.45, -0.45, 0.25), (0, 0, 0.1))
L.camera(c, target=(0.0, 0.005, 0.090), az_deg=-60, el_deg=36, dist=0.52, lens=75, fstop=6.3)

# ---------------- events ----------------
ev = []
for k in range(N_SLOTS):
    rel = (k * DT_REL) % F
    f0 = rel + 1
    ev.append({'frame': f0, 'type': 'release', 'intensity': 0.6})
    ev.append({'frame': f0 + 4, 'type': 'queue_click', 'intensity': 0.45})
    for a in range(6, T_SPIRAL, 6):
        r = float(ORB_R[min(a * SUB, len(ORB_R) - 1)])
        ev.append({'frame': (f0 + a - 1) % F + 1, 'type': 'roll', 'intensity': float(min(1.0, 0.25 + 30.0 / r)),
                   'pan': float(np.clip(ORB[min(a * SUB, len(ORB) - 1)][0] / 150.0, -1, 1))})
    ev.append({'frame': (f0 + T_SPIRAL - 1) % F + 1, 'type': 'drop', 'intensity': 0.7})
L.finish(c, ev, {'motion': 'analytic gravity-well orbits with no-slip rolling; 10 releases per loop'})
