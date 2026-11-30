"""GALTON-01 — Walnut Galton Board (satisfy.exe factory job). Seamless 10 s loop.

A tilted walnut board with a lattice of polished brass pins. 60 chrome bearings trickle from a brass hopper, bounce
left/right pin by pin (readable speed: about 4 frames per row on the tilted board) and stack in 11 walnut-walled bins.
Payoff: the stacks rise exactly to an inlaid brass bell curve. Reset beat: a brass gate rod lifts, the stacks roll down
into the drain slot and vanish, the rod drops back. Analytic, deterministic paths; everything is a function of loop
time, so frame 301 == frame 1. Ball centres are baked to a point cache and instanced with Geometry Nodes.
'satisfy.exe' is engraved (dark fill) into a brass plate on the walnut header.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=1618)
M = 0.001
OFFSET = 55                         # frame 1 = cascade already flowing, some balls stacked (hook)
TILT = math.radians(24)             # board tilt from horizontal

# ---------------- board layout (board-local mm: x across, y up the slope, z out of the board) ----------------
RB = 3.9                            # ball radius
PX = 10.0                           # bin / lattice pitch
NROW = 10
DY = 9.5                            # row spacing
NB = 11                             # bins
Y_BIN0 = -118.0                     # bin floor (gate rod contact line)
Y_BINTOP = -10.0                    # top of the bin walls
Y_ROW0 = 86.0                       # first peg row
Y_REL = Y_ROW0 + 12.0               # release point under the hopper
PEG_R = 1.25
BOARD_W, BOARD_Y0, BOARD_Y1 = 150.0, -142.0, 140.0
COUNTS = [0, 1, 3, 6, 10, 11, 10, 6, 3, 1, 0]     # 51 balls -> bell shape (sigma 1.8 bins)
NBALL = sum(COUNTS)
REL0, REL_DT = 0.0, 3.4             # releases every 3.4 frames (~9/s): balls never overlap in the stream
ROWF = 4.2                          # frames per row
GATE_UP, GATE_OPEN, GATE_DOWN = 252.0, 258.0, 289.0

rng = np.random.default_rng(2026)
bins = np.array([b for b, n in enumerate(COUNTS) for _ in range(n)], int)
rng.shuffle(bins)
paths = []
for b in bins:
    moves = np.array([1] * b + [0] * (NROW - b)); rng.shuffle(moves)
    paths.append(moves)
rel = REL0 + REL_DT * np.arange(NBALL)

def bin_x(b):
    return (b - (NB - 1) / 2) * PX

def row_y(j):
    return Y_ROW0 - j * DY

# stack slot in arrival order within each bin
slot = np.zeros(NBALL, int); seen = {}
for i in np.argsort(rel + 0.0, kind='stable'):
    slot[i] = seen.get(bins[i], 0); seen[bins[i]] = slot[i] + 1

def ball_pos(i, tau):
    """Board-local centre (mm) of ball i at loop time tau in [0, F). Returns (x, y, z, state)."""
    t = tau - rel[i]
    hidden = (0.0, Y_REL + 30.0, -20.0, 'hidden')
    if t < 0:
        return hidden
    # hopper drop to the first peg
    t_drop = 6.0
    x = 0.0
    if t < t_drop:
        k = (t / t_drop) ** 2
        return (0.0, Y_REL - (Y_REL - (row_y(0) + PEG_R + RB)) * k, RB, 'fall')
    t -= t_drop
    xs = [0.0]
    for m in paths[i]:
        xs.append(xs[-1] + (PX / 2 if m else -PX / 2))
    if t < NROW * ROWF:
        j = int(t // ROWF); s = (t - j * ROWF) / ROWF
        x0, x1 = xs[j], xs[j + 1]
        dx = x1 - x0
        # leave the peg sideways (fast), drop onto the next one (accelerating); small hop off each peg
        xx = x0 + dx * math.sin(min(1.0, s * 1.25) * math.pi / 2)
        yy = row_y(j) + PEG_R + RB - DY * (s ** 1.3) + 0.8 * math.sin(math.pi * min(1.0, s * 1.6)) * (1 - s)
        return (xx, yy, RB, 'pegs')
    t -= NROW * ROWF
    # free fall down the bin to the top of its stack
    y_exit = row_y(NROW - 1) - DY + PEG_R + RB
    y_rest = Y_BIN0 + RB + slot[i] * 2 * RB
    g = 0.42                                         # mm/frame^2 (effective, tilted board)
    v0 = 1.6
    tf = (-v0 + math.sqrt(v0 * v0 + 2 * g * (y_exit - y_rest))) / g
    xb = xs[-1]
    if t < tf:
        return (xb, y_exit - v0 * t - 0.5 * g * t * t, RB, 'bin')
    t_land = rel[i] + t_drop + NROW * ROWF + tf
    # settle bounce
    ts = t - tf
    yb = y_rest + 0.6 * abs(math.sin(ts * 1.1)) * math.exp(-ts * 0.9) if ts < 6 else y_rest
    if tau < GATE_OPEN:
        return (xb, yb, RB, 'stack')
    # gate opened: the stack rolls down into the drain slot and drops out of sight
    td = tau - GATE_OPEN - slot[i] * 0.9
    if td < 0:
        return (xb, yb, RB, 'stack')
    y = y_rest - 0.5 * 0.55 * td * td - 0.4 * td
    if y > Y_BIN0 - RB - 2:
        return (xb, y, RB, 'drain')
    over = (Y_BIN0 - RB - 2) - y
    z = RB - over * 1.4                              # drops through the slot (below the board surface)
    if z < -14:
        return hidden
    return (xb, y, z, 'drain')

def landing_tau(i):
    t_drop = 6.0
    y_exit = row_y(NROW - 1) - DY + PEG_R + RB
    y_rest = Y_BIN0 + RB + slot[i] * 2 * RB
    g, v0 = 0.42, 1.6
    tf = (-v0 + math.sqrt(v0 * v0 + 2 * g * (y_exit - y_rest))) / g
    return rel[i] + t_drop + NROW * ROWF + tf

def _recount():
    seen_ = {}
    for i_ in range(NBALL):
        slot[i_] = seen_.get(bins[i_], 0); seen_[bins[i_]] = slot[i_] + 1

DEBUG = False
def _in_hopper(p):
    return p[3] == 'fall' and p[1] > Y_REL - 4.0          # still inside the brass hopper cone (not visible)

def _clear(i):
    """True if ball i never comes closer than a diameter to the 3 balls released before it."""
    for tt in np.arange(rel[i], rel[i] + 75.0, 0.5):
        pi = ball_pos(i, tt)
        if pi[3] in ('hidden', 'stack') or _in_hopper(pi): continue
        for j in range(max(0, i - 3), i):
            pj = ball_pos(j, tt)
            if pj[3] == 'hidden' or _in_hopper(pj): continue
            lim = 2 * RB - 0.7 if (pj[3] == 'stack' and pi[3] in ('bin', 'stack')) else 2 * RB - 0.1   # resting contact on a stack is allowed
            if math.dist(pi[:3], pj[:3]) < lim:
                if DEBUG: print('conflict', i, j, round(tt - rel[i], 1), pi, pj, flush=True)
                return False
    return True

# collision-free stream: re-draw each ball's left/right sequence (and if needed swap its bin with a later ball)
for i in range(NBALL):
    ok = False
    for attempt in range(400):
        if attempt and attempt % 40 == 0 and i < NBALL - 1:
            k = int(rng.integers(i + 1, NBALL)); bins[i], bins[k] = bins[k], bins[i]; _recount()
        mv = np.array([1] * bins[i] + [0] * (NROW - bins[i])); rng.shuffle(mv); paths[i] = mv
        if _clear(i):
            ok = True; break
    if not ok:
        DEBUG = True; _clear(i)
    assert ok, f'no collision-free path for ball {i}'

LAND = np.array([landing_tau(i) for i in range(NBALL)])
assert LAND.max() < GATE_UP - 6, LAND.max()
print('last landing tau', LAND.max(), flush=True)

# ---------------- bake ball centres ----------------
def tau_of(f):
    return (f - 1 + OFFSET) % F

def local_to_world(p):
    x, y, z = p
    ct, st = math.cos(TILT), math.sin(TILT)
    return np.array([x * M, (y * ct - z * st) * M, (y * st + z * ct) * M + BASEZ])

BASEZ = (-BOARD_Y0 + 10) * M * math.sin(TILT) + 12 * M * math.cos(TILT) - 0.0003   # footer's lower back edge rests on the desk
frames_pts = []
events = []
prev_state = [None] * NBALL
prev_x = [None] * NBALL
for f in range(1, F + 2):
    tau = tau_of(f)
    pts = []
    for i in range(NBALL):
        x, y, z, st = ball_pos(i, tau)
        pts.append(local_to_world((x, y, z)))
        if f <= F:
            if st == 'pegs' and prev_state[i] == 'pegs' and prev_x[i] is not None and int((tau - rel[i] - 6.0) // ROWF) != int((tau - 1 - rel[i] - 6.0) // ROWF):
                events.append({'frame': float(f), 'type': 'peg_tick', 'intensity': 0.35, 'pan': float(np.clip(x / 60, -1, 1))})
            if st == 'stack' and prev_state[i] == 'bin':
                events.append({'frame': float(f), 'type': 'stack_land', 'intensity': 0.55, 'pan': float(np.clip(x / 60, -1, 1))})
        prev_state[i] = st; prev_x[i] = x
    frames_pts.append(np.array(pts))
_P = np.array(frames_pts)                                      # overlap check: visible balls must never interpenetrate
_min = 1e9
for _f in range(F):
    q = _P[_f]; vis = np.array([(lambda p_: p_[3] != 'hidden' and not _in_hopper(p_))(ball_pos(i_, tau_of(_f + 1))) for i_ in range(NBALL)])
    idx = np.where(vis)[0]
    for _i in idx:
        d = np.linalg.norm(q[idx] - q[_i], axis=1); d[idx == _i] = 1e9
        _min = min(_min, float(d.min()))
print(f'min ball spacing {_min / M:.2f} mm (diameter {2 * RB} mm)', flush=True)
def evf(tau_frame):
    return float((tau_frame - OFFSET) % F + 1)
events.append({'frame': evf(GATE_UP), 'type': 'gate_lift', 'intensity': 0.6})
events.append({'frame': evf(GATE_OPEN + 4), 'type': 'drain_roll', 'intensity': 0.7})
events.append({'frame': evf(GATE_OPEN + 14), 'type': 'drain_roll', 'intensity': 0.55})
events.append({'frame': evf(GATE_DOWN + 8), 'type': 'gate_drop', 'intensity': 0.7})
events.append({'frame': evf(LAND.max() + 2), 'type': 'curve_full', 'intensity': 0.5})

# ---------------- materials ----------------
chrome = L.mat_simple('Chrome_Ball', '#E4E6E8', 0.04, metal=1.0)
brass = L.mat_metal('Brass_Polished', '#C8A15A', rough=(0.12, 0.22), aniso=0.2, recess_hex='#4A3820')
brass_s = L.mat_metal('Brass_Satin', '#C8A15A', rough=(0.28, 0.38), aniso=0.2, recess_hex='#4A3820')
engr = L.mat_simple('Engraving_Black', '#15120E', 0.6)
walnut = L.mat_pbr(c, 'Walnut_Board', 'natural_walnut_veneer', L.mat_wood_proc, scale=5.0, tint=L.hex_lin('#7A4E34'), normal=0.8)
walnut_d = L.mat_pbr(c, 'Walnut_Dark', 'natural_walnut_veneer', L.mat_wood_proc, scale=7.0, tint=L.hex_lin('#5E3E2A'), normal=0.8)
slotm = L.mat_simple('Slot_Black', '#0A0908', 0.8)
desk = L.mat_pbr(c, 'Leather_Desk', 'brown_leather', lambda: L.mat_simple('Leather_Desk', '#1E1612', 0.55, noise_scale=600, bump_s=0.3, var=0.3),
                 scale=9.0, tint=L.hex_lin('#4A3024'), normal=0.5)
desk_w = L.mat_pbr(c, 'Walnut_Desk', 'natural_walnut_veneer', L.mat_wood_proc, scale=2.5, tint=L.hex_lin('#5A3C2A'), normal=0.8)

# ---------------- geometry (built in board-local space under a tilted parent) ----------------
board = L.empty('Board_Root')
board.location = (0, 0, BASEZ); board.rotation_euler = (TILT, 0, 0)
def part(o):
    o.parent = board; return o
# main board in two pieces with the drain slot between them
SLOT_Y0, SLOT_Y1 = Y_BIN0 - 2 * RB - 3.0, Y_BIN0 - 0.5
TH = 12.0
up = part(L.box('Board_Main', BOARD_W * M, (BOARD_Y1 - SLOT_Y1) * M, TH * M, walnut, bevel=0.0012))
up.location = (0, (BOARD_Y1 + SLOT_Y1) / 2 * M, -TH / 2 * M)
lo = part(L.box('Board_Lip', BOARD_W * M, (SLOT_Y0 - BOARD_Y0) * M, TH * M, walnut, bevel=0.0012))
lo.location = (0, (SLOT_Y0 + BOARD_Y0) / 2 * M, -TH / 2 * M)
sb = part(L.box('Slot_Floor', BOARD_W * M, (SLOT_Y1 - SLOT_Y0 + 4) * M, 2 * M, slotm)); sb.location = (0, (SLOT_Y0 + SLOT_Y1) / 2 * M, -(TH + 1) * M)
# raised side rails + header
RW, RHt = 10.0, 9.0
for sx in (-1, 1):
    r = part(L.box(f'Rail_{sx}', RW * M, (BOARD_Y1 - BOARD_Y0) * M, (TH + RHt) * M, walnut_d, bevel=0.0012))
    r.location = (sx * (BOARD_W / 2 + RW / 2) * M, (BOARD_Y1 + BOARD_Y0) / 2 * M, (RHt - TH) / 2 * M)
hd = part(L.box('Header', (BOARD_W + 2 * RW) * M, 22 * M, (TH + RHt) * M, walnut_d, bevel=0.0012))
hd.location = (0, (BOARD_Y1 + 11) * M, (RHt - TH) / 2 * M)
ft = part(L.box('Footer', (BOARD_W + 2 * RW) * M, 10 * M, (TH + RHt) * M, walnut_d, bevel=0.0012))
ft.location = (0, (BOARD_Y0 - 5) * M, (RHt - TH) / 2 * M)
# brand plate on the header
pl = part(L.box('Brand_Plate', 0.074, 0.0130, 0.0012, brass_s, bevel=0.0003)); pl.location = (0, (BOARD_Y1 + 11) * M, RHt * M + 0.0006)
lbl = part(L.text('Brand', 'satisfy.exe', 0.0088, 0.0003, engr)); lbl.location = (0, (BOARD_Y1 + 11) * M - 0.0002, RHt * M + 0.00125)
for sx in (-1, 1):
    s_ = part(L.cyl(f'Plate_Screw_{sx}', 0.0010, 0.0004, 16, brass)); s_.location = (sx * 0.0335, (BOARD_Y1 + 11) * M, RHt * M + 0.0013)

# hopper: brass funnel cup at the top centre (balls emerge from under its lip)
hop = part(L.cyl('Hopper', 0.013, 0.014, 64, brass, r2=0.006)); hop.location = (0, (Y_REL + 3) * M, 0.007)   # balls spawn hidden inside
hop.rotation_euler = (math.radians(-90), 0, 0)
hcap = part(L.box('Hopper_Bridge', 0.040, 0.010, 0.006, walnut_d, bevel=0.001)); hcap.location = (0, (Y_REL + 13) * M, 0.003)

# brass pins: full staggered lattice (only the triangle is ever hit, the rest frames it)
pin_me = None
pins = []
for j in range(NROW):
    y = row_y(j)
    off = (j % 2) * PX / 2
    for k in range(-8, 9):
        x = k * PX + (PX / 2 if (j % 2) else 0.0)
        x = (k - j / 2) * PX if False else x
        if abs(x) > BOARD_W / 2 - 6: continue
        pins.append((x, y))
# make the hit-triangle exact: row j pegs at (k - j/2)*PX (k=0..j) coincide with the lattice above
pm = bmesh.new()
for (x, y) in pins:
    bmesh.ops.create_cone(pm, cap_ends=True, segments=20, radius1=PEG_R * M, radius2=PEG_R * M, depth=7.0 * M,
                          matrix=__import__('mathutils').Matrix.Translation((x * M, y * M, 3.5 * M)))
    bmesh.ops.create_cone(pm, cap_ends=True, segments=20, radius1=PEG_R * 1.35 * M, radius2=PEG_R * 1.1 * M, depth=1.0 * M,
                          matrix=__import__('mathutils').Matrix.Translation((x * M, y * M, 7.2 * M)))
pme = bpy.data.meshes.new('Pins'); pm.to_mesh(pme); pm.free(); L.smooth_mesh(pme)
part(L.link('Pins', pme, brass))

# bin walls (walnut fins) between bins
for b in range(NB + 1):
    x = (b - NB / 2) * PX
    if abs(x) > BOARD_W / 2: continue
    w = part(L.box(f'Bin_Wall_{b}', 1.6 * M, (Y_BINTOP - Y_BIN0 + 2) * M, 8.5 * M, walnut_d, bevel=0.0003))
    w.location = (x * M, (Y_BINTOP + Y_BIN0) / 2 * M, 4.25 * M)
    cp = part(L.cyl(f'Bin_Cap_{b}', 1.3 * M, 1.0 * M, 16, brass)); cp.location = (x * M, Y_BINTOP * M, 8.6 * M)

# brass bell-curve inlay: wire following the expected stack tops
curve_pts = []
sig = 1.8
for xx in np.linspace(-(NB / 2) * PX + 1, (NB / 2) * PX - 1, 140):
    bi = xx / PX
    h = 11.0 * math.exp(-0.5 * (bi / sig) ** 2) * 2 * RB
    curve_pts.append((xx * M, (Y_BIN0 + h + 0.8) * M, 0.0))      # inlaid: wire sits mostly below the surface
cu = bpy.data.curves.new('BellCurve', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.75 * M; cu.bevel_resolution = 3
sp = cu.splines.new('POLY'); sp.points.add(len(curve_pts) - 1)
for p, q in zip(sp.points, curve_pts): p.co = (*q, 1)
bc = bpy.data.objects.new('BellCurve', cu); bpy.context.scene.collection.objects.link(bc); bc.data.materials.append(brass); part(bc)

# gate rod: brass rod across the bin mouths, lifts on two posts at the rails
gate = L.empty('Gate'); part(gate)
rod = L.cyl('Gate_Rod', 1.6 * M, (BOARD_W + 4) * M, 32, brass); rod.parent = gate; rod.rotation_euler = (0, math.radians(90), 0)
for sx in (-1, 1):
    kn = L.sphere(f'Gate_Knob_{sx}', 2.6 * M, brass); kn.parent = gate; kn.location = (sx * (BOARD_W / 2 + 3) * M, 0, 0)
    post = part(L.cyl(f'Gate_Post_{sx}', 2.2 * M, 26 * M, 24, brass_s)); post.location = (sx * (BOARD_W / 2 + 5) * M, (Y_BIN0 - 1.6) * M, 13 * M)
def gate_z(tau):
    up_ = L.ease_io((tau - GATE_UP) / 8.0) if tau < GATE_DOWN else 1 - L.ease_io((tau - GATE_DOWN) / 7.0)
    return 1.6 + up_ * 14.0
for f in range(1, F + 2):
    gate.location = (0, (Y_BIN0 - 1.6) * M, gate_z(tau_of(f)) * M); gate.keyframe_insert('location', frame=f)
L.set_interp(gate, 'LINEAR')

# desk
dk = L.box('Desk', 1.6, 1.6, 0.04, desk_w, bevel=0.002); dk.location = (0, 0.3, -0.0215)
bl = L.box('Blotter', 0.42, 0.62, 0.003, desk, bevel=0.0012, segments=3); bl.location = (0, 0.05, -0.0015)
# brass kickstand behind the board
from mathutils import Vector
for sx in (-1, 1):
    top = local_to_world((sx * 55.0, BOARD_Y1 - 40.0, -TH - 1.0))
    bot = np.array([sx * 0.062, top[1] + 0.075, 0.0])
    d = top - bot; ln = float(np.linalg.norm(d))
    lg = L.cyl(f'Stand_{sx}', 0.0028, ln, 24, brass_s); lg.location = tuple((top + bot) / 2)
    lg.rotation_euler = Vector(tuple(d)).to_track_quat('Z', 'Y').to_euler()
    ftp = L.cyl(f'Stand_Foot_{sx}', 0.0055, 0.003, 24, brass_s); ftp.location = (bot[0], bot[1], 0.0015)

# ---------------- balls: point cache + instancing ----------------
ball = L.sphere('Ball', RB * M, chrome, seg=48, rings=24); ball.hide_render = True; ball.hide_viewport = True; ball.location = (5, 5, 5)
cme = bpy.data.meshes.new('BallCloud'); cme.from_pydata([tuple(p) for p in frames_pts[0]], [], []); cme.update()
cloud = L.link('BallCloud', cme)
L.add_mesh_cache(c, cloud, 'balls', frames_pts)
ng = bpy.data.node_groups.new('BallInstancer', 'GeometryNodeTree')
ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = ball
iop = ng.nodes.new('GeometryNodeInstanceOnPoints')
ng.links.new(gi.outputs[0], iop.inputs['Points']); ng.links.new(oi.outputs['Geometry'], iop.inputs['Instance'])
ng.links.new(iop.outputs['Instances'], go.inputs[0])
gm = cloud.modifiers.new('balls', 'NODES'); gm.node_group = ng

# ---------------- light & camera ----------------
CEN = local_to_world((0, -5, 0))
L.rig_theatre_spot(c, key_loc=(-0.26, -0.16, 0.66), energy=110.0, spot_deg=42, blend=0.5, bounce=0.8, rim=3.0, exposure=-0.45,
                   target=tuple(CEN), dark_world=0.004)
L.hdri(c, 'music_hall_01', strength=0.40, rot_deg=320)
bpy.data.objects['Rim_Cool'].visible_glossy = False
L.camera(c, target=tuple(CEN), az_deg=-90, el_deg=63, dist=0.43, lens=70, fstop=8.0)

L.finish(c, events, {'balls': NBALL, 'loop': 'analytic paths, gate drain inside one period'})
