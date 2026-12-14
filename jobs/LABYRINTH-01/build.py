"""LABYRINTH-01 - Tilting Maze (satisfy.exe factory job).

A maple maze board with walnut walls sits in an oiled walnut frame on two gimbal axes. Two brass knobs - one on the
front, one on the right side - turn and the board tilts with them. A polished steel ball rolls through the maze:
the board tilts towards the next straight run, the ball accelerates down it, clicks against the wall at the corner,
the board re-tilts, and on to the next run, past drilled holes it must not fall into. At the end the ball drops
into the brass-lined goal hole with a bell (payoff), the board levels, and the ball runs back along the front gutter
and is pushed up through the start hole by a brass plunger (slow, visible reset). The video opens with the ball
mid-run on the longest straight.

The maze is a random spanning tree (seeded); the ball follows its solution. Rolling at 5/7 g sin(tilt) on each run,
starting from rest at each corner. Rigid keyframes only. T1. 10 s.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=2468)
G = 9.81
NX, NY = 6, 8
CELL = 0.030
RB = 0.0068                                  # ball radius
WALL_T, WALL_H = 0.0045, 0.010
FLOOR_Z = 0.0                                # board-local floor
TILT = math.radians(7.0)
ACC = G * math.sin(TILT) * 5.0 / 7.0
TILT_FR = 6                                  # frames to re-tilt between runs

# ---------------- maze ----------------
rng = random.Random(41)
def maze():
    seen = {(0, 0)}; stack = [(0, 0)]; open_ = set()
    while stack:
        x, y = stack[-1]
        nb = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < NX and 0 <= y + dy < NY and (x + dx, y + dy) not in seen]
        if not nb: stack.pop(); continue
        n = rng.choice(nb); open_.add(frozenset(((x, y), n))); seen.add(n); stack.append(n)
    return open_
START, GOAL = (0, 0), (NX - 1, NY - 1)
best = None
for tries in range(60):                       # pick a maze whose solution has a satisfying number of straight runs
    OPEN = maze()
    prev = {START: None}; q = [START]
    while q:
        cur = q.pop(0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (cur[0] + dx, cur[1] + dy)
            if n not in prev and frozenset((cur, n)) in OPEN: prev[n] = cur; q.append(n)
    path = [GOAL]
    while path[-1] != START: path.append(prev[path[-1]])
    path.reverse()
    runs = []
    for a, b in zip(path, path[1:]):
        d = (b[0] - a[0], b[1] - a[1])
        if runs and runs[-1][0] == d: runs[-1][1] += 1
        else: runs.append([d, 1])
    if 9 <= len(runs) <= 11 and len(path) <= 26:
        best = (OPEN, path, runs); break
assert best, 'no maze with 9-11 runs'
OPEN, PATH, RUNS = best
def cxy(cell): return ((cell[0] - (NX - 1) / 2) * CELL, (cell[1] - (NY - 1) / 2) * CELL)

# ---------------- timing ----------------
segs = []                                    # (start cell, end cell, dir, length m, frames)
cell = START
for d, n in RUNS:
    end = (cell[0] + d[0] * n, cell[1] + d[1] * n)
    length = n * CELL
    T = math.sqrt(2 * length / ACC) * FPS
    segs.append((cell, end, d, length, T)); cell = end
RUN_TOTAL = sum(s[4] for s in segs) + TILT_FR * len(segs)
T_DROP = 10                                   # into the goal hole
T_HOLD = 40                                   # payoff: board levels, bell rings
T_RET = F - RUN_TOTAL - T_DROP - T_HOLD - 8   # back along the gutter and up through the start hole
assert T_RET >= 40, (RUN_TOTAL, T_RET)
# program timeline: [tilt k, run k] for each run, drop, hold, return (pop up = last 18 frames)
timeline = []
t = 0.0
for k, s in enumerate(segs):
    timeline.append(('tilt', t, t + TILT_FR, k)); t += TILT_FR
    timeline.append(('run', t, t + s[4], k)); t += s[4]
timeline.append(('drop', t, t + T_DROP, None)); t += T_DROP
timeline.append(('hold', t, t + T_HOLD, None)); t += T_HOLD
timeline.append(('ret', t, F, None))
LONG = max(range(len(segs)), key=lambda k: segs[k][4])
_run_long = [e for e in timeline if e[0] == 'run' and e[3] == LONG][0]
OFF = int(_run_long[1] + _run_long[2]) // 2   # frame 1 = mid-run on the longest straight

def phase(g):
    for e in timeline:
        if e[1] <= g < e[2]: return e
    return timeline[-1]
def tilt_vec(g):
    """Board tilt (about y for x-runs, about x for y-runs): towards the current run's direction."""
    kind, a, b, k = phase(g)
    def tv(k):
        if k is None: return (0.0, 0.0)
        d = segs[k][2]; return (d[0] * TILT, d[1] * TILT)
    if kind == 'tilt':
        u = L.ease_io((g - a) / (b - a)); p = tv(k - 1) if k > 0 else (0.0, 0.0); n = tv(k)
        return (p[0] + (n[0] - p[0]) * u, p[1] + (n[1] - p[1]) * u)
    if kind == 'run': return tv(k)
    if kind == 'drop':
        return tv(len(segs) - 1)
    if kind == 'hold':
        u = L.ease_io(min(1.0, (g - a) / 12)); p = tv(len(segs) - 1)
        return (p[0] * (1 - u), p[1] * (1 - u))
    return (0.0, 0.0)

GUTTER_Y = -(NY / 2) * CELL - 0.032           # front gutter (board-level, outside the maze)
def ball_state(g):
    """Ball (x, y, z) in board space and its roll angles."""
    kind, a, b, k = phase(g)
    if kind in ('tilt', 'run'):
        s0, s1, d, length, T = segs[k]
        x0, y0 = cxy(s0)
        if kind == 'tilt': return (x0, y0, FLOOR_Z + RB), (0.0, 0.0)
        u = (g - a) / FPS; s = 0.5 * ACC * u * u
        return (x0 + d[0] * s, y0 + d[1] * s, FLOOR_Z + RB), (d[0] * s / RB, d[1] * s / RB)
    gx, gy = cxy(GOAL)
    if kind == 'drop':
        u = (g - a) / (b - a)
        return (gx, gy, FLOOR_Z + RB - 0.030 * u * u), (0.0, 0.0)
    if kind == 'hold':
        return (gx, gy - 0.0, -0.20), (0.0, 0.0)          # under the board, out of sight
    # return: appears at the right end of the front gutter, rolls left, then is pushed up through the start hole
    sx, sy = cxy(START)
    T_ROLL = T_RET - 22
    u = g - a
    if u < T_ROLL:
        e = L.ease_io(u / T_ROLL)
        xr0, xr1 = (NX / 2) * CELL + 0.020, sx
        x = xr0 + (xr1 - xr0) * e
        return (x, GUTTER_Y, -0.010 + RB), (0.0, -(x - xr0) / RB)
    w = (u - T_ROLL) / 22                                # through the board edge channel and up the start hole
    e = L.ease_io(w)
    y = GUTTER_Y + (sy - GUTTER_Y) * min(1.0, e * 1.6)
    z = -0.010 + RB + (FLOOR_Z - (-0.010)) * max(0.0, (e - 0.55) / 0.45)
    return (sx, y, z), (0.0, 0.0)

def loop_state(f):
    g = (f - 1 + OFF) % F
    (x, y, z), (ra, rb) = ball_state(g); tx, ty = tilt_vec(g)
    return [x, y, z, tx, ty]
err = L.max_loop_error(loop_state, F)
assert err < 1e-6, err

# ---------------- materials ----------------
maple = L.mat_pbr(c, 'Maze_Maple', 'white_maple_veneer', lambda: L.mat_simple('Maze_Maple', '#E3CFA8', 0.5), scale=3.5, normal=0.4,
                  tint=L.hex_lin('#EAD5B2'))
walnut = L.mat_pbr(c, 'Maze_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Maze_Walnut'), scale=4.0, normal=0.5,
                   tint=L.hex_lin('#3A2418'), rough_mul=1.15)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
brass = L.mat_metal('Maze_Brass', '#C9A055', rough=(0.22, 0.32), aniso=0.2, recess_hex='#5E4520')
steel = L.mat_metal('Ball_Steel', '#D4D7DA', rough=(0.04, 0.08), aniso=0.0, recess_hex='#5A5E62')
hole_m = L.mat_simple('Hole_Dark', '#060505', 0.9)
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#22344A', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
recolour(leather, '#142236', keep=0.25)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06
def bump_not_normal(m, strength=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None: return
    for l in list(b.inputs['Normal'].links): nt.links.remove(l)
    img = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name), None)
    if img is None: return
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0006
    nt.links.new(img.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
bump_not_normal(leather)

# ---------------- objects ----------------
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.6, -0.015)
BZ = 0.075                                   # board pivot height
BW, BD = NX * CELL, NY * CELL
frame_w = 0.026
for nm, sx, sy, x, y in (('Frame_L', frame_w, BD + 2 * frame_w + 0.06, -(BW / 2 + 0.008 + frame_w / 2), -0.015),
                         ('Frame_R', frame_w, BD + 2 * frame_w + 0.06, (BW / 2 + 0.008 + frame_w / 2), -0.015),
                         ('Frame_B', BW + 2 * frame_w + 0.016, frame_w, 0, (BD / 2 + 0.008 + frame_w / 2)),
                         ('Frame_F', BW + 2 * frame_w + 0.016, frame_w, 0, -(BD / 2 + 0.008 + frame_w / 2) - 0.06)):
    hh = BZ + 0.012 - (0.0012 if nm in ('Frame_B', 'Frame_F') else 0.0)          # 1.2 mm lower: no coplanar tops where they overlap
    o = L.box(nm, sx, sy, hh, walnut, bevel=0.003); o.location = (x, y, hh / 2)
L.engrave_brand(c, bpy.data.objects['Frame_F'], (0.050, -(BD / 2 + 0.008 + frame_w / 2) - 0.06, BZ + 0.012 - 0.0012), (0, 0, 0),
                size=0.0068, depth=0.0005, style='inlay', fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))   # on the front rail's top face
gutter = L.box('Return_Gutter', BW + 0.030, 0.022, 0.006, walnut, bevel=0.0015); gutter.location = (0, GUTTER_Y, BZ - 0.010 - 0.003)
for s_ in (-1, 1):
    lip = L.box(f'Gutter_Lip_{s_}', BW + 0.030, 0.003, 0.010, walnut, bevel=0.0008); lip.location = (0, GUTTER_Y + s_ * 0.0115, BZ - 0.010 + 0.002)

gim = L.empty('Gimbal_X'); gim.location = (0, 0, BZ)
board = L.empty('Board'); board.parent = gim
floor = L.box('Maze_Floor', BW + 0.012, BD + 0.012, 0.008, maple, bevel=0.0015); floor.parent = board; floor.location = (0, 0, -0.004)
def wall(name, x, y, sx, sy):
    w = L.box(name, sx, sy, WALL_H, walnut, bevel=0.0008); w.parent = board; w.location = (x, y, WALL_H / 2)
k = 0
for i in range(NX + 1):
    for j in range(NY):
        a, b = (i - 1, j), (i, j)
        if i in (0, NX) or frozenset((a, b)) not in OPEN:
            x = (i - NX / 2) * CELL; y = (j - (NY - 1) / 2) * CELL
            wall(f'Wall_V_{k}', x, y, WALL_T, CELL + WALL_T); k += 1
for j in range(NY + 1):
    for i in range(NX):
        a, b = (i, j - 1), (i, j)
        if j in (0, NY) or frozenset((a, b)) not in OPEN:
            x = (i - (NX - 1) / 2) * CELL; y = (j - NY / 2) * CELL
            wall(f'Wall_H_{k}', x, y, CELL + WALL_T, WALL_T); k += 1
# holes: goal (brass-lined), start, and decoy holes beside the path (the ball passes them)
def hole(name, x, y, r, lined=False):
    h = L.cyl(name, r, 0.0012, 32, hole_m); h.parent = board; h.location = (x, y, 0.0002)
    if lined:
        rim = L.cyl(name + '_Rim', r + 0.0018, 0.0010, 32, brass); rim.parent = board; rim.location = (x, y, 0.0001)
gx, gy = cxy(GOAL); sx_, sy_ = cxy(START)
hole('Goal_Hole', gx, gy, 0.0092, lined=True); hole('Start_Hole', sx_, sy_, 0.0085, lined=True)
on_path = set(PATH)
cands = []
for idx_, (a, b) in enumerate(zip(PATH, PATH[1:])):
    d = (b[0] - a[0], b[1] - a[1]); perp = (-d[1], d[0])
    if 2 <= idx_ <= len(PATH) - 4 and idx_ % 3 == 1:
        x, y = cxy(b); cands.append((x + perp[0] * CELL * 0.30, y + perp[1] * CELL * 0.30))
for n, (x, y) in enumerate(cands[:7]):
    hole(f'Trap_Hole_{n}', x, y, 0.0060)
# knobs: front knob turns with the x-tilt, side knob with the y-tilt (geared 1:6)
knob_m = walnut
for nm, loc, rot in (('Knob_Front', (0, -(BD / 2 + 0.008 + frame_w) - 0.06 - 0.012, BZ - 0.004), (math.radians(90), 0, 0)),
                     ('Knob_Side', ((BW / 2 + 0.008 + frame_w) + 0.012, -0.015, BZ - 0.004), (0, math.radians(90), 0))):
    kp = L.empty(nm); kp.location = loc; kp.rotation_euler = rot
    kn = L.cyl(nm + '_Wood', 0.0125, 0.018, 48, knob_m); kn.parent = kp
    ring = L.cyl(nm + '_Brass', 0.0128, 0.004, 48, brass); ring.parent = kp; ring.location = (0, 0, -0.008)
    for q in range(8):                                                  # grip flutes, so the turning reads
        fl = L.box(f'{nm}_Flute_{q}', 0.0016, 0.0016, 0.017, brass); fl.parent = kp
        a = 2 * math.pi * q / 8; fl.location = (0.0125 * math.cos(a), 0.0125 * math.sin(a), 0)
def gim_tf(f):
    g = (f - 1 + OFF) % F; tx, ty = tilt_vec(g)
    return (None, (-ty, tx, 0), None)
L.bake_transform(gim, gim_tf, 1, F + 1)
L.bake_transform(bpy.data.objects['Knob_Front'], lambda f: (None, (math.radians(90), 0, 6 * tilt_vec((f - 1 + OFF) % F)[0]), None), 1, F + 1)
L.bake_transform(bpy.data.objects['Knob_Side'], lambda f: (None, (0, math.radians(90), 6 * tilt_vec((f - 1 + OFF) % F)[1]), None), 1, F + 1)
ball = L.sphere('Steel_Ball', RB, steel, seg=48, rings=24); ball.parent = board
def ball_tf(f):
    g = (f - 1 + OFF) % F; (x, y, z), (ra, rb) = ball_state(g)
    return ((x, y, z), (-rb, ra, 0), None)
L.bake_transform(ball, ball_tf, 1, F + 1)
plunger = L.cyl('Start_Plunger', 0.0040, 0.030, 24, brass); plunger.parent = board
def plunger_tf(f):
    g = (f - 1 + OFF) % F; kind, a, b, _ = phase(g)
    up = 0.0
    if kind == 'ret':
        u = (g - a) / (b - a); up = max(0.0, (u - 0.70) / 0.30)
    return ((sx_, sy_, -0.018 + 0.016 * math.sin(math.pi * min(1.0, up))), None, None)
L.bake_transform(plunger, plunger_tf, 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
NOTES = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]
events = []
for e in timeline:
    kind, a, b, k = e
    if kind == 'tilt':
        events.append({'frame': fr(a + 1), 'type': 'knob_turn', 'intensity': 0.35, 'pan': 0.3})
    if kind == 'run':
        events.append({'frame': fr(a + 2), 'type': 'ball_roll', 'intensity': 0.45, 'pan': 0.0})
        events.append({'frame': fr(b), 'type': 'wall_click', 'intensity': 0.6, 'pan': 0.0})
        events.append({'frame': fr(b), 'type': 'corner_note', 'intensity': 0.45, 'pan': 0.0, 'pitch': 2 ** (NOTES[min(k, 10)] / 12)})
    if kind == 'drop':
        events.append({'frame': fr(a + 6), 'type': 'goal_drop', 'intensity': 0.6})
        events.append({'frame': fr(a + 12), 'type': 'goal_bell', 'intensity': 0.7})
    if kind == 'ret':
        for j, du in enumerate(range(2, int(b - a) - 22, 12)):
            events.append({'frame': fr(a + du), 'type': 'gutter_roll', 'intensity': 0.42, 'pan': 0.6 - 0.25 * j})
        events.append({'frame': fr(b - 8), 'type': 'plunger_pop', 'intensity': 0.5, 'pan': -0.5})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(1.1, 0.55), window_loc=(-0.64, 1.92, 0.37), mullions=False,
                    kelvin_key=4800, exposure=0.6, target=(0, 0, BZ))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 1.6, 0.40, L.kelvin(5200), (0.0, -0.30, 0.60), (0.0, 0.0, BZ), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = True
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.25), (0, 0, BZ), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
L.camera(c, target=(0.0, -0.040, BZ), az_deg=-90, el_deg=64, dist=0.46, lens=60, fstop=14.0)
bpy.data.objects['Focus'].location = (0.0, -0.02, BZ)

L.finish(c, events, {'loop_max_error': err, 'maze_runs': len(RUNS), 'path_cells': len(PATH),
                     'motion': 'tilting maze; ball rolls each straight run from rest at 5/7 g sin(tilt)'})
