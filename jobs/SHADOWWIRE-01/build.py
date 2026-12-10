"""SHADOWWIRE-01 - Shadow Bicycle (satisfy.exe factory job).

A tangle of bent brass wire stands on a brass rod over a walnut turntable, in front of a pale plaster wall. A low
sun from the upper left throws its shadow on the wall. While the turntable spins, the shadow is a churning scribble;
the turntable slows, creeps the last few degrees with soft detent ticks, and stops: the shadow on the wall is a clean
line drawing of a bicycle (payoff, held 1.5 s, chime). Then the turntable eases back into its spin and the drawing
dissolves into scribble again.

The sculpture is built from the drawing: every vertex of the drawing on the wall is moved back along the light ray by
its own depth (a smooth 2-D field, so wires that meet in the drawing still meet in 3-D). The projection along the
light is therefore exactly the drawing; from any other angle it is a tangle. Two turns per loop. Rigid keys only. T1.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, mathutils
from mathutils import Vector

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=7373)
rng = random.Random(5)

WALL_Y = 0.17
C = Vector((-0.10, 0.0, 0.185))             # sculpture centre (turntable axis passes through it)
SUN_DIR = Vector((0.75, 0.62, -0.20)).normalized()    # light travels this way: from the left, 50 deg off the wall normal
DEPTH_A = 0.115                             # how far wire points move off the picture plane

# ---------------- the drawing (wall coordinates a: right, b: up; metres) ----------------
S = 1.65
def P2(x, y): return (x * S, y * S)
def circle(cx, cy, r, n=120): return [P2(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
RH, FH, BB = (-0.050, -0.022), (0.050, -0.022), (-0.004, -0.022)
ST, HT, HB = (-0.018, 0.026), (0.030, 0.026), (0.034, 0.012)
LINES = [
    circle(*RH, 0.031), circle(*FH, 0.031),                        # wheels
    circle(*RH, 0.004, 24), circle(*FH, 0.004, 24),                 # hubs
    [P2(*RH), P2(*BB)], [P2(*BB), P2(*ST)], [P2(*ST), P2(*RH)],      # rear triangle
    [P2(*ST), P2(*HT)], [P2(*BB), P2(*HB)], [P2(*HT), P2(*HB)],      # main triangle + head tube
    [P2(*HB), P2(*FH)],                                             # fork
    [P2(*HT), P2(0.028, 0.036), P2(0.040, 0.040), P2(0.046, 0.036)],   # stem + bars
    [P2(-0.029, 0.031), P2(-0.018, 0.026), P2(-0.006, 0.031)],      # saddle
    circle(*BB, 0.008, 40), [P2(*BB), P2(0.003, -0.034)], [P2(0.000, -0.034), P2(0.009, -0.034)],   # chainring, crank, pedal
]
def densify(pts, step=0.0025):
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(1, n + 1)]
    return out
LINES = [densify(l) for l in LINES]

# depth field: smooth but busy, so the wire is a tangle from every other angle
WAVES = [(rng.uniform(40, 85), rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi), rng.uniform(0.5, 1.0)) for _ in range(5)]
def depth(a, b):
    v = sum(w * math.sin(k * (a * math.cos(th) + b * math.sin(th)) + ph) for k, th, ph, w in WAVES)
    return DEPTH_A * v / sum(w for *_, w in WAVES)

# wall point of the drawing centre: C projected along the light onto the wall
t_c = (WALL_Y - C.y) / SUN_DIR.y
QC = C + SUN_DIR * t_c
def to3d(a, b):
    Q = QC + Vector((a, 0.0, b))
    return Q - SUN_DIR * (t_c + depth(a, b))
# check: projecting every sculpture point back along the light lands on its drawing point
for l in LINES:
    for a, b in l[::7]:
        p = to3d(a, b); t = (WALL_Y - p.y) / SUN_DIR.y; q = p + SUN_DIR * t
        assert abs(q.x - (QC.x + a)) < 1e-6 and abs(q.z - (QC.z + b)) < 1e-6       # float32 vectors

# ---------------- turntable motion: two turns per loop, easing into the picture angle ----------------
HOLD0, HOLD1 = 196, 241                     # stopped at the picture (1.5 s)
OFF = 110                                   # frame 1 = mid-spin (program frame 110: fastest)
SPAN = F - (HOLD1 - HOLD0)                  # frames of motion per loop
def turn_angle(T):
    """Cumulative turntable angle (rad) at absolute program time T: two smooth turns, then a 1.5 s stop."""
    k, Tp = divmod(T - HOLD1, F)
    if Tp < SPAN:
        u = Tp / SPAN
        e = u - math.sin(2 * math.pi * u) / (2 * math.pi)            # eases out of the stop and creeps into the next
        return 4 * math.pi * (k + e)
    return 4 * math.pi * (k + 1)
def phi(g): return turn_angle(g) % (4 * math.pi)
def angle(f): return turn_angle(f - 1 + OFF)
def loop_state(f):
    a = angle(f); return [math.cos(a), math.sin(a)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- set ----------------
plaster = L.mat_pbr(c, 'Wall_Plaster', 'clay_plaster', lambda: L.mat_simple('Wall_Plaster', '#D8D0C4', 0.9, noise_scale=150, bump_s=0.2, var=0.1),
                    scale=1.5, normal=0.3, tint=L.hex_lin('#B9C2C8'), rough_mul=1.3)
L.sock(plaster.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.05
wall = L.box('Wall', 1.6, 0.04, 1.2, plaster); wall.location = (0, WALL_Y + 0.02, 0.6)
_b = plaster.node_tree.nodes['Principled BSDF']
if _b.inputs['Base Color'].is_linked:
    _src = _b.inputs['Base Color'].links[0].from_socket
    _mx = plaster.node_tree.nodes.new('ShaderNodeMix'); _mx.data_type = 'RGBA'; _mx.blend_type = 'OVERLAY'; _mx.inputs['Factor'].default_value = 0.55
    _mx.inputs['A'].default_value = L.hex_lin('#C9D6E0'); plaster.node_tree.links.new(_src, _mx.inputs['B']); plaster.node_tree.links.new(_mx.outputs['Result'], _b.inputs['Base Color'])
walnut = L.mat_pbr(c, 'Walnut_Oiled', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Walnut_Oiled'), scale=4.0, normal=0.5,
                   tint=L.hex_lin('#3A2418'), rough_mul=1.15)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
shelf = L.box('Shelf_Walnut', 1.6, 0.70, 0.03, walnut, bevel=0.003); shelf.location = (0, WALL_Y - 0.35, -0.015)
brass = L.mat_metal('Wire_Brass', '#C9A055', rough=(0.20, 0.30), aniso=0.0, recess_hex='#5E4520')
base = L.box('Turntable_Plinth', 0.180, 0.180, 0.024, walnut, bevel=0.0025); base.location = (C.x, 0, 0.012)
L.engrave_brand(c, base, (C.x, -0.0901, 0.012), (math.radians(90), 0, 0), size=0.0068, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))
turn = L.empty('Turntable_Spin'); turn.location = (C.x, 0, 0.024)
platter = L.cyl('Turntable_Platter', 0.078, 0.008, 96, walnut); platter.parent = turn; platter.location = (0, 0, 0.004)
ring = L.cyl('Platter_Brass_Ring', 0.0785, 0.0015, 96, brass); ring.parent = turn; ring.location = (0, 0, 0.0085)
for k in range(36):                                                    # detent pips the ticks come from (every 10 deg)
    a = 2 * math.pi * k / 36; pip = L.cyl(f'Detent_{k}', 0.0018, 0.0015, 12, brass); pip.parent = turn
    pip.location = (0.070 * math.cos(a), 0.070 * math.sin(a), 0.0092)

# the sculpture: wires parented to the turntable (rotates about the vertical axis through C)
sculpt = L.empty('Sculpture'); sculpt.parent = turn; sculpt.location = (0.0, C.y, C.z - 0.024)
def wire(name, pts3, r=0.00085):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts3) - 1)
    for i, p in enumerate(pts3): sp.points[i].co = (p.x - C.x, p.y - C.y, p.z - C.z, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(brass); o.parent = sculpt
    return o
for i, l in enumerate(LINES):
    wire(f'Wire_{i}', [to3d(a, b) for a, b in l], r=0.0011 if i > 3 else 0.0013)
# solder joints where lines meet, and the support rod up to the bottom-bracket joint
for j, (a, b) in enumerate([P2(*RH), P2(*FH), P2(*BB), P2(*ST), P2(*HT), P2(*HB)]):
    p = to3d(a, b); s = L.sphere(f'Solder_{j}', 0.0019, brass, seg=16, rings=8); s.parent = sculpt
    s.location = (p.x - C.x, p.y - C.y, p.z - C.z)
pb = to3d(*P2(*BB)); top_local = Vector((pb.x - C.x, pb.y - C.y, pb.z - C.z))
rod_len = (C.z - 0.024 - 0.008) + top_local.z
rod = L.cyl('Support_Rod', 0.0016, 1.0, 16, brass); rod.parent = sculpt
# rod from the platter centre to the joint: a straight brass rod
r0 = Vector((0, 0, -(C.z - 0.024 - 0.008))); r1 = top_local
mid = (r0 + r1) / 2; dvec = r1 - r0
rod.location = mid; rod.scale = (1, 1, dvec.length)
rod.rotation_euler = dvec.to_track_quat('Z', 'Y').to_euler()
L.bake_transform(turn, lambda f: (None, (0, 0, angle(f)), None), 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
events = []
prev = None
for g in range(F):                                                     # a tick each time a detent passes the pawl
    k = math.floor(turn_angle(g) / (2 * math.pi / 36) + 1e-9)
    if prev is not None and k != prev and (not events or fr(g) - events[-1]['frame'] >= 3 or fr(g) < events[-1]['frame']):
        events.append({'frame': fr(g), 'type': 'detent_tick', 'intensity': 0.45, 'pan': -0.2})
    prev = k
events.append({'frame': fr(HOLD0), 'type': 'stop_click', 'intensity': 0.6, 'pan': -0.2})
events.append({'frame': fr(HOLD0 + 8), 'type': 'shadow_chime', 'intensity': 0.7})
events.append({'frame': fr(HOLD1 + 1), 'type': 'release', 'intensity': 0.5})
for g in range(HOLD1 + 20, F + HOLD0 - 40, 22):
    events.append({'frame': fr(g), 'type': 'bearing_whirr', 'intensity': 0.35})
events = [e for e in events if 1 <= e['frame'] <= F]
events.sort(key=lambda e: e['frame'])

# ---------------- light & camera: a low sun throws the shadow ----------------
L.world(color=(0.020, 0.019, 0.018), strength=1.0)
sd = bpy.data.lights.new('Sun_Low', 'SUN'); sd.energy = 10.0; sd.angle = math.radians(0.10); sd.color = L.kelvin(4300)
sun = L.link('Sun_Low', sd); sun.rotation_euler = SUN_DIR.to_track_quat('-Z', 'Y').to_euler()
L._area('Fill_Soft', 1.0, 0.9, L.kelvin(5600), (0.25, -0.65, 0.40), (0.0, 0.0, 0.18), size_y=0.6)
L._area('Wall_Wash', 0.6, 0.8, L.kelvin(5200), (0.30, -0.20, 0.75), (0.0, WALL_Y, 0.25), size_y=0.4)
c.scene.view_settings.exposure = 0.0
CAM_T = Vector((-0.035, 0.05, 0.19))
L.camera(c, target=tuple(CAM_T), az_deg=-90, el_deg=11, dist=0.74, lens=50, fstop=8.0)
bpy.data.objects['Focus'].location = (0.0, 0.08, 0.18)

L.finish(c, events, {'loop_max_error': err, 'motion': 'turntable keyed (two turns per loop, a hold at the picture angle)'})
