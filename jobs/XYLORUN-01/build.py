"""XYLORUN-01 - Xylophone Ball Run (satisfy.exe factory job).

A walnut backboard on a leather desk. On the left a walnut Archimedes screw with a brass flight turns steadily;
balls ride up it between two brass guide rods. At the top each ball rolls off onto a staircase of seven maple
xylophone bars and bounces down them - one bar per bounce, a seven-note pentatonic phrase - and lands on a brass
rail that runs back to the left. The seven balls are glazed beech in rainbow colours, released 0.8 s apart, so their
phrases overlap as a round. On the rail they queue against a brass escapement in the order they came: when the
last one lands the rail holds a rainbow (payoff, held 1.3 s). Then the escapement lets them go one at a time into
the screw, which lifts each back to the top - the next round has already begun (slow, visible reset).

Ballistic bounces (restitution ~0.8), rolling on the rail at 5/7 g sin(a), a FIFO queue on the rail simulated over
two cycles, and a screw that rises exactly one pitch per turn. Rigid keyframes only. T1. 10 s.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, bmesh, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=8128)
G = 9.81
R = 0.0085                                  # ball radius
NB = 7                                      # balls (= bars)
Y_PLANE = -0.030                            # ball centre plane in front of the backboard

# ---------------- layout (x right, z up; metres) ----------------
X_L = -0.105                                # screw axis
BAR_X = [-0.062 + 0.033 * k for k in range(NB)]
BAR_TOP = [0.440 - 0.040 * k for k in range(NB)]
BAR_LEN = 0.028
RAIL_X0, RAIL_Z0 = 0.178, 0.168             # rail right end (ball centre height there = RAIL_Z0 + R)
RAIL_X1, RAIL_Z1 = -0.074, 0.140            # rail left end at the escapement
SLOPE = math.atan2(RAIL_Z0 - RAIL_Z1, RAIL_X0 - RAIL_X1)
ACC = G * math.sin(SLOPE) * 5.0 / 7.0
Z_B = RAIL_Z1 + R                           # ball centre entering the screw
N_SCREW = 27                                # screw turns per loop
UP_FRAMES = 36
PITCH = None
RISE = None
Z_T = None
def _screw_geo():
    global PITCH, RISE, Z_T
    Z_T = 0.462
    RISE = (Z_T - Z_B) / UP_FRAMES          # metres per frame
    PITCH = RISE * F / N_SCREW              # the flight advances one pitch per turn
_screw_geo()

# ---------------- timing ----------------
DT = 24                                     # frames between balls
OFF = 64                                    # frame 1 = program frame 64: three balls bouncing at once
REL0 = 10                                   # first release from the screw top
T_DROP, T_BOUNCE, T_RAIL = 5, 8, 10         # flight frames: top->bar0, bar->bar, bar6->rail
ESC0 = 266                                  # escapement starts letting balls go
ESC_ROLL = F + REL0 - UP_FRAMES - ESC0      # frames from the escapement to the screw bottom (8)
assert ESC_ROLL >= 6, ESC_ROLL
def rel(k): return REL0 + DT * k
def land_rail(k): return rel(k) + T_DROP + T_BOUNCE * (NB - 1) + T_RAIL
def esc(k): return ESC0 + DT * k

def ballistic(p0, p1, T, t):
    """Position t frames into a T-frame flight from p0 to p1 under gravity."""
    s = T / FPS; u = t / FPS
    vx = (p1[0] - p0[0]) / s; vz = (p1[1] - p0[1] + 0.5 * G * s * s) / s
    return p0[0] + vx * u, p0[1] + vz * u - 0.5 * G * u * u
def flight_pts():
    pts = [(X_L, Z_T)] + [(BAR_X[k], BAR_TOP[k] + R) for k in range(NB)] + [(RAIL_X0 - 0.010, RAIL_Z0 + R - 0.010 * math.tan(SLOPE))]
    Ts = [T_DROP] + [T_BOUNCE] * (NB - 1) + [T_RAIL]
    return pts, Ts
PTS, TS = flight_pts()
LAND_X = PTS[-1][0]
def rail_z(x): return RAIL_Z1 + R + (x - RAIL_X1) * math.tan(SLOPE)
def slot_x(i): return RAIL_X1 + R + 0.0012 + i * (2 * R + 0.0004)

# landing speed along the rail (horizontal part of the incoming flight)
VX_IN = (PTS[-1][0] - PTS[-2][0]) / (T_RAIL / FPS)

# ---------------- queue simulation (FIFO on the rail) ----------------
def events_abs(cyc):
    return [(land_rail(k) + cyc * F, esc(k) + cyc * F, k) for k in range(NB)]
EV = events_abs(-1) + events_abs(0) + events_abs(1)
def queue_index(k, t, a_k):
    """Slot of ball k (arrived at a_k) at absolute time t = balls that arrived earlier and are still on the rail."""
    return sum(1 for a, e, j in EV if a < a_k and a <= t < e)

SHIFT = 8
def rail_x(k, t, a_k, e_k):
    """x of ball k on the rail at absolute time t (a_k <= t < e_k)."""
    # landing roll: from LAND_X with speed VX_IN (leftwards), accelerating down the slope, until it reaches its slot
    tgt0 = slot_x(queue_index(k, a_k, a_k))
    v0 = abs(VX_IN); dist = LAND_X - tgt0
    t_roll = (-v0 + math.sqrt(v0 * v0 + 2 * ACC * dist)) / ACC * FPS
    u = t - a_k
    if u < t_roll:
        s = v0 * (u / FPS) + 0.5 * ACC * (u / FPS) ** 2
        return LAND_X - s
    # settled: follow slot changes (the ball ahead leaves -> roll forward one slot over SHIFT frames)
    # rebuild from the list of departure times of balls ahead
    deps = sorted(e for a, e, j in EV if a < a_k and e > a_k and e < e_k)
    idx0 = queue_index(k, a_k, a_k)
    x = slot_x(idx0)
    for n, d in enumerate(deps):
        if t < d: break
        w = min(1.0, (t - d) / SHIFT)
        x = slot_x(idx0 - n) + (slot_x(idx0 - n - 1) - slot_x(idx0 - n)) * L.ease_io(w)
    return x

def ball_state(k, f):
    """(x, z, roll angle) of ball k at frame f."""
    T = (f - 1 + OFF) % F                    # program time; frame 1 = mid-round (OFF)
    # find this ball's cycle: release times rel(k) + n F
    for n in (-1, 0, 1):
        r0 = rel(k) + n * F                  # release from the top
        e0 = esc(k) + (n - 1) * F            # the escape that fed this release
        a0 = land_rail(k) + n * F
        e1 = esc(k) + n * F
        if e0 <= T < e0 + ESC_ROLL:          # rolling off the rail end into the screw bottom
            u = L.ease_io((T - e0) / ESC_ROLL)
            x0 = slot_x(0)
            return x0 + (X_L - x0) * u, rail_z(x0) + (Z_B - rail_z(x0)) * u, 0.0
        if e0 + ESC_ROLL <= T < r0:         # riding up the screw
            return X_L, Z_B + RISE * (T - e0 - ESC_ROLL), 0.0
        if r0 <= T < a0:                     # flight: top -> bars -> rail
            t = T - r0
            for i, Tseg in enumerate(TS):
                if t < Tseg:
                    x, z = ballistic(PTS[i], PTS[i + 1], Tseg, t)
                    return x, z, 0.0
                t -= Tseg
        if a0 <= T < e1:                     # on the rail
            x = rail_x(k, T, a0, e1)
            return x, rail_z(x), (LAND_X - x) / R
    raise RuntimeError((k, f))

def loop_state(f):
    out = []
    for k in range(NB):
        x, z, a = ball_state(k, f); out += [x, z, math.cos(a), math.sin(a)]
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-6, err
# no two balls overlap on the rail, and the payoff rail holds all seven in order
for f in range(1, F + 1):
    xs = sorted((ball_state(k, f)[0], ball_state(k, f)[1]) for k in range(NB))
    for (x1, z1), (x2, z2) in zip(xs, xs[1:]):
        if abs(z1 - rail_z(x1)) < 1e-6 and abs(z2 - rail_z(x2)) < 1e-6:
            assert math.hypot(x2 - x1, z2 - z1) >= 2 * R - 1e-6, (f, x1, x2)
PAY0 = land_rail(NB - 1) + 8
assert ESC0 - PAY0 >= 35, ESC0 - PAY0

# ---------------- materials ----------------
walnut = L.mat_pbr(c, 'Board_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Board_Walnut'), scale=3.0, normal=0.5,
                   tint=L.hex_lin('#3A2418'), rough_mul=1.2)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
rosewood = L.mat_pbr(c, 'Bar_Rosewood', 'cherry_veneer', lambda: L.mat_simple('Bar_Rosewood', '#6A2A1A', 0.4), scale=6.0, normal=0.4,
                     tint=L.hex_lin('#4E1E12'), rough_mul=0.9)
maple = L.mat_pbr(c, 'Screw_Maple', 'white_maple_veneer', lambda: L.mat_simple('Screw_Maple', '#E3CFA8', 0.5), scale=6.0, normal=0.4,
                  tint=L.hex_lin('#EAD5B2'))
brass = L.mat_metal('Run_Brass', '#C9A055', rough=(0.22, 0.32), aniso=0.2, recess_hex='#5E4520')
COLS = ['#B3141C', '#D9561A', '#E6A812', '#1F7F34', '#1466A8', '#26318F', '#5E237E']
def glazed(name, hexc):
    m, nt, b = L.nodes_mat(f'Ball_Glazed_{name}')
    tc = nt.nodes.new('ShaderNodeTexCoord'); ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 220.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mx = L.mix_rgb(nt, 'MULTIPLY', 0.12); mx.inputs['A'].default_value = L.hex_lin(hexc)
    nt.links.new(ns.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.30
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.5
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08; bp.inputs['Distance'].default_value = 0.0002
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#22344A', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
recolour(leather, '#142236', keep=0.25)
def bump_not_normal(m, strength=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None: return
    for l in list(b.inputs['Normal'].links): nt.links.remove(l)
    img = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name), None)
    if img is None: return
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0006
    nt.links.new(img.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
bump_not_normal(leather)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06

# ---------------- geometry ----------------
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.6, -0.015)
board_m = L.mat_pbr(c, 'Board_Walnut_Dark', 'black_walnut_veneer_01', lambda: L.mat_simple('Board_Walnut_Dark', '#1C110B', 0.6), scale=3.0, normal=0.5,
                    tint=L.hex_lin('#1E120B'), rough_mul=1.3)          # dark oiled walnut: the balls and maple bars read against it
L.sock(board_m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.2
board = L.box('Backboard', 0.40, 0.024, 0.80, board_m, bevel=0.003); board.location = (0.035, 0.012, 0.40)
foot = L.box('Board_Foot', 0.42, 0.11, 0.030, walnut, bevel=0.003); foot.location = (0.035, -0.035, 0.015)
L.engrave_brand(c, board, (0.150, -0.0001, 0.105), (math.radians(90), 0, 0), size=0.0070, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))      # holly inlay in the walnut board
# bars on brass pins
for k in range(NB):
    bar = L.box(f'Bar_{k}', BAR_LEN, 0.044, 0.007, maple, bevel=0.0012)
    bar.location = (BAR_X[k], Y_PLANE + 0.004, BAR_TOP[k] - 0.0035)
    for s_ in (-1, 1):
        pin = L.cyl(f'Bar_Pin_{k}_{s_}', 0.0014, 0.050, 12, brass); pin.rotation_euler = (math.radians(90), 0, 0)
        pin.location = (BAR_X[k] + s_ * 0.009, -0.002, BAR_TOP[k] - 0.0035)
# the rail: two brass rods the balls roll on, on brass standoffs
rail_len = math.hypot(RAIL_X0 - RAIL_X1, RAIL_Z0 - RAIL_Z1) + 0.02
for s_ in (-1, 1):
    rod = L.cyl(f'Rail_Rod_{s_}', 0.0018, rail_len, 16, brass)
    mx_ = (RAIL_X0 + RAIL_X1) / 2; mz_ = (RAIL_Z0 + RAIL_Z1) / 2 + R - 0.0075
    rod.location = (mx_, Y_PLANE + s_ * 0.0062, mz_)
    d = mathutils.Vector((RAIL_X0 - RAIL_X1, 0, RAIL_Z0 - RAIL_Z1)).normalized()
    rod.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
for x in (RAIL_X1 + 0.02, (RAIL_X0 + RAIL_X1) / 2, RAIL_X0 - 0.02):
    st = L.cyl('Rail_Standoff', 0.0022, 0.040, 12, brass); st.rotation_euler = (math.radians(90), 0, 0)
    st.location = (x, -0.010, rail_z(x) - 0.0075)
# escapement: a small brass lever that rocks to let one ball through
esc_piv = L.empty('Escapement'); esc_piv.location = (RAIL_X1 - 0.001, Y_PLANE + 0.012, RAIL_Z1 + 0.004)
lever = L.box('Escapement_Lever', 0.003, 0.004, 0.026, brass, bevel=0.0006); lever.parent = esc_piv; lever.location = (0, 0, 0.010)
def esc_tf(f):
    T = (f - 1 + OFF) % F; a = 0.0
    for n in (-1, 0, 1):
        for k in range(NB):
            u = T - (esc(k) + n * F)
            if -2 <= u < 8: a = max(a, math.sin(math.pi * (u + 2) / 10))
    return (None, (0, math.radians(-35) * a, 0), None)
L.bake_transform(esc_piv, esc_tf, 1, F + 1)
# the screw: maple core, brass flight (helical ribbon), two brass guide rods in front
core = L.cyl('Screw_Core', 0.0105, Z_T - Z_B + 0.07, 48, maple); core.location = (X_L, Y_PLANE + 0.004, (Z_T + Z_B) / 2)
screw = L.empty('Screw_Turn'); screw.location = (X_L, Y_PLANE + 0.004, 0)
bm = bmesh.new()
z0, z1 = Z_B - 0.03, Z_T + 0.02
n = int((z1 - z0) / PITCH * 64)
prev = None
for i in range(n + 1):
    a = 2 * math.pi * i / 64; z = z0 + PITCH * i / 64
    vi = bm.verts.new((0.0105 * math.cos(a), 0.0105 * math.sin(a), z)); vo = bm.verts.new((0.0215 * math.cos(a), 0.0215 * math.sin(a), z - 0.004))
    if prev: bm.faces.new((prev[0], prev[1], vo, vi))
    prev = (vi, vo)
me = bpy.data.meshes.new('Screw_Flight'); bm.to_mesh(me); bm.free(); L.smooth_mesh(me)
flight = L.link('Screw_Flight', me, brass); flight.parent = screw
so = flight.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.0016
L.bake_transform(screw, lambda f: (None, (0, 0, -2 * math.pi * ((N_SCREW * (f - 1 + OFF)) % F) / F), None), 1, F + 1)   # wrapped: frame 1 and frame N+1 get identical keys
for s_ in (-1, 1):
    g = L.cyl(f'Guide_Rod_{s_}', 0.0015, Z_T - Z_B + 0.03, 12, brass); g.location = (X_L + s_ * 0.0115, Y_PLANE - 0.017, (Z_T + Z_B) / 2)
for zz in (Z_B - 0.035, Z_T + 0.025):
    cap = L.cyl('Screw_Bearing', 0.026, 0.008, 48, walnut); cap.location = (X_L, Y_PLANE + 0.004, zz)
# balls
balls = []
for k in range(NB):
    ob = L.sphere(f'Ball_{k}', R, glazed(str(k), COLS[k]), seg=40, rings=20)
    L.bake_transform(ob, lambda f, k=k: ((ball_state(k, f)[0], Y_PLANE, ball_state(k, f)[1]), (0, -ball_state(k, f)[2], 0), None), 1, F + 1)

# ---------------- events ----------------
def fr(T): return int(round(T - OFF)) % F + 1
PHRASE = [0, 2, 4, 7, 4, 9, 12]             # pentatonic, consonant when the phrases overlap
events = []
for k in range(NB):
    t = rel(k) + T_DROP
    for i in range(NB):
        tt = t + i * T_BOUNCE
        pan = BAR_X[i] / 0.15
        events.append({'frame': fr(tt), 'type': 'bar_note', 'intensity': 0.55, 'pan': pan, 'pitch': 2 ** (PHRASE[i] / 12)})
        events.append({'frame': fr(tt), 'type': 'bar_knock', 'intensity': 0.45, 'pan': pan})
    events.append({'frame': fr(land_rail(k)), 'type': 'rail_land', 'intensity': 0.5, 'pan': 0.8})
    events.append({'frame': fr(land_rail(k) + 14), 'type': 'ball_clack', 'intensity': 0.5, 'pan': -0.2})
    events.append({'frame': fr(esc(k)), 'type': 'escape_tick', 'intensity': 0.5, 'pan': -0.6})
    events.append({'frame': fr(esc(k) + ESC_ROLL + 4), 'type': 'screw_lift', 'intensity': 0.35, 'pan': -0.7})
events.append({'frame': fr(PAY0), 'type': 'rainbow_chime', 'intensity': 0.7})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(1.1, 0.55), window_loc=(-0.64, -1.2, 0.60), mullions=False,
                    kelvin_key=4800, exposure=0.3, target=(0.035, 0, 0.28))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 3.0, 0.50, L.kelvin(5200), (0.10, -0.55, 0.55), (0.03, 0.0, 0.28), size_y=0.40)
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.40, -0.10, 0.60), (0.03, 0, 0.28), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
L.camera(c, target=(0.022, 0.0, 0.300), az_deg=-90, el_deg=5, dist=0.52, lens=50, fstop=11.0)
bpy.data.objects['Focus'].location = (0.035, Y_PLANE, 0.30)

L.finish(c, events, {'loop_max_error': err, 'motion': 'ballistic bounces, rolling on an incline, FIFO rail queue, screw lift'},
         skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Ball_Glazed'))
