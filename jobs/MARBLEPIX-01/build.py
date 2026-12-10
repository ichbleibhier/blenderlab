"""MARBLEPIX-01 - Marble Mosaic Board (satisfy.exe factory job).

An oiled walnut board leans back at 35 degrees on a slate-blue leather desk. Nine maple rails divide it into nine
grooves, closed at the bottom by an engraved brass gate bar. The video opens as the gate has just dropped: all 108
glass marbles are rolling out of the board together. The gate rises with a click. Then, row by row from the bottom,
marbles roll in from above the frame, run down their grooves and clack onto the stack, each row a quick ripple from
left to right with a rising note, until the last marble lands and the board shows a picture: a red tulip with a
yellow heart and green leaves on milk-white glass above a cobalt band (payoff, held 1.7 s). Then the gate drops
again. Marbles roll without slipping on the incline (rolling-sphere acceleration 5/7 g sin a), so speeds read true.
Rigid keyframes only. T1. 10 s.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=9021)
rng = random.Random(21)

NC, NR = 9, 12
RM = 0.0060                                 # marble radius
PITCH = 0.0136                              # groove pitch
TILT = math.radians(35)
ACC = 9.81 * math.sin(TILT) * 5.0 / 7.0     # rolling sphere on an incline
FLOOR = 0.0030                              # groove floor above the board face (marble centre at FLOOR + RM)
Y_GATE = 0.0                                # board-local y of the gate face (marbles rest on it)
Y_TOP = Y_GATE + 2 * RM * NR + 0.060        # the grooves run on past the top edge of the frame
Y_ENTER = Y_TOP + 0.020                     # where an incoming marble starts (off frame)
V_IN = 0.35                                 # m/s as it comes in
BW = NC * PITCH + 0.026
Y0 = -0.032                                 # board bottom edge (local y)
Y_EDGE = Y0                                 # end of the groove bed (the board's foot)
BL = 0.36
PIC = [                                     # top row first; '.' milk glass, R ruby, Y amber, G emerald, B cobalt
    ".........",
    "..R.R.R..",
    "..RRRRR..",
    "..RRYRR..",
    "..RRRRR..",
    "...RRR...",
    "....G....",
    ".GG.G....",
    "..GGG.GG.",
    "....GGG..",
    "....G....",
    "BBBBBBBBB",
]
assert len(PIC) == NR and all(len(r) == NC for r in PIC)

# ---------------- timing (program frames) ----------------
EXIT_LEN = 16                               # gate down: everything rolls out
GATE_UP0, GATE_UP1 = 14, 20
ROW0, ROW_DT, RIPPLE = 24, 17, 1.0          # row k lands from ROW0 + k ROW_DT, column j RIPPLE frames later
GATE_DN0 = F - 8                            # gate drops at the end of the hold
OFF = F - 8 + 5                             # frame 1 = 5 frames after the gate drops: the whole picture rolling out
LAST = ROW0 + (NR - 1) * ROW_DT + (NC - 1) * RIPPLE
assert GATE_DN0 - LAST >= 45, GATE_DN0 - LAST

def stop_y(row): return Y_GATE + RM + 2 * RM * row
def land_g(row, col): return ROW0 + row * ROW_DT + col * RIPPLE

def fall_time(row):
    d = Y_ENTER - stop_y(row)
    return (-V_IN + math.sqrt(V_IN ** 2 + 2 * ACC * d)) / ACC * FPS     # frames from entry to landing

def marble_s(row, col, g):
    """Distance travelled down the groove since entry (m), and the board-local y; None before entry."""
    L_ = land_g(row, col); T = fall_time(row)
    if g >= GATE_DN0 or g < EXIT_LEN:       # on the stack, then rolling out with the gate down
        t0 = GATE_DN0 if g >= GATE_DN0 else GATE_DN0 - F
        t = max(0.0, (g - t0) / FPS)
        s_out = 0.5 * ACC * t * t
        return stop_y(row) - s_out
    if g < L_ - T: return None
    if g < L_:
        t = (g - (L_ - T)) / FPS
        return Y_ENTER - (V_IN * t + 0.5 * ACC * t * t)
    w = g - L_                              # clack: a 0.6 mm rebound that dies in a few frames
    return stop_y(row) + (0.0006 * abs(math.sin(math.pi * w / 3)) * math.exp(-w / 2.2) if w < 8 else 0.0)

HIDE = (0.0, 0.40, 0.0)                     # parked out of sight (below the desk) when not on the board
def marble_state(row, col, f):
    g = (f - 1 + OFF) % F
    y = marble_s(row, col, g)
    x = (col - (NC - 1) / 2) * PITCH
    if y is None: return HIDE, 0.0
    roll = -(Y_ENTER - y) / RM if g >= EXIT_LEN and g < GATE_DN0 else -(Y_ENTER - stop_y(row) + (stop_y(row) - y)) / RM
    z = FLOOR + RM
    if y < Y_EDGE:                          # off the end of the groove bed: falls freely into the catch trough
        d = stop_y(row) - Y_EDGE            # distance rolled when it reached the edge
        t_e = math.sqrt(2 * d / ACC); v = ACC * t_e
        t_now = math.sqrt(2 * (stop_y(row) - y) / ACC)    # time since the gate dropped, from the incline law
        tau = t_now - t_e
        y = Y_EDGE - v * tau - 0.5 * 9.81 * math.sin(TILT) * tau * tau
        z = FLOOR + RM - 0.5 * 9.81 * math.cos(TILT) * tau * tau
        if tau > 0.16: return HIDE, roll    # below the trough rim by now
    return (x, y, z), roll

def gate_h(f):
    """Gate bar height above the floor (m): down while the board empties, up otherwise."""
    g = (f - 1 + OFF) % F
    if g >= GATE_DN0: return 0.0075 * (1 - L.ease_io(min(1.0, (g - GATE_DN0) / 4.0)))
    if g < GATE_UP0: return 0.0
    if g < GATE_UP1: return 0.0075 * L.ease_io((g - GATE_UP0) / (GATE_UP1 - GATE_UP0))
    return 0.0075

def loop_state(f):
    out = [gate_h(f)]
    for r in range(NR):
        for cc in range(NC):
            p, a = marble_state(r, cc, f); out += list(p) + [math.cos(a), math.sin(a)]
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
# no marble may pass through the closed gate or through the marble below it
for f in range(1, F + 1):
    g = (f - 1 + OFF) % F
    for cc in range(NC):
        ys = [marble_state(r, cc, f)[0][1] for r in range(NR)]
        for r in range(NR):
            if ys[r] > 0.3: continue
            if EXIT_LEN <= g < GATE_DN0: assert ys[r] >= stop_y(0) - 1e-6, (f, r, cc)
            if r > 0 and ys[r - 1] < 0.3: assert ys[r] - ys[r - 1] >= 2 * RM - 1e-6, (f, r, cc, ys[r] - ys[r - 1])

# ---------------- materials ----------------
GLASS = {'.': ('#EDEBE4', True), 'R': ('#C0142C', False), 'Y': ('#F2A516', False), 'G': ('#139448', False), 'B': ('#1B3FB8', False)}
def mat_marble(key, hexc, milky):
    m, nt, b = L.nodes_mat(f'Marble_Glass_{key}')
    b.inputs['Base Color'].default_value = L.hex_lin(hexc)
    L.sock(b, 'Transmission Weight', 'Transmission').default_value = 0.55 if milky else 0.55
    if not milky:                                               # dense coloured glass: the colour fills the whole marble
        L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.45
        try: b.inputs['Subsurface Radius'].default_value = (0.003, 0.003, 0.003)
        except Exception: pass
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.6
    b.inputs['Roughness'].default_value = 0.02; b.inputs['IOR'].default_value = 1.50
    if milky:                                                   # opal milk glass: light scatters inside
        L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.6
        try: b.inputs['Subsurface Radius'].default_value = (0.004, 0.004, 0.0035)
        except Exception: pass
    # a faint internal swirl so each marble catches light differently
    tc = nt.nodes.new('ShaderNodeTexCoord'); ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 160.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mx = L.mix_rgb(nt, 'MULTIPLY', 0.25); mx.inputs['A'].default_value = L.hex_lin(hexc)
    nt.links.new(ns.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    return m
marble_m = {k: mat_marble({'.': 'Milk', 'R': 'Ruby', 'Y': 'Amber', 'G': 'Emerald', 'B': 'Cobalt'}[k], *v) for k, v in GLASS.items()}

walnut = L.mat_pbr(c, 'Board_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Board_Walnut'), scale=4.0, normal=0.6,
                   tint=L.hex_lin('#2E1A0F'), rough_mul=1.25)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
maple = L.mat_pbr(c, 'Rail_Maple', 'white_maple_veneer', lambda: L.mat_simple('Rail_Maple', '#E3CFA8', 0.5), scale=6.0, normal=0.4,
                  tint=L.hex_lin('#EAD5B2'))
brass = L.mat_metal('Gate_Brass', '#C9A055', rough=(0.22, 0.32), aniso=0.0, recess_hex='#5E4520')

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
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.60, -0.015)

# ---------------- board (local frame: x across, y up the slope, z out of the face) ----------------
board = L.empty('Board')
BOARD_T = 0.016
slab = L.box('Board_Slab', BW, BL, BOARD_T, walnut, bevel=0.002); slab.parent = board; slab.location = (0, Y0 + BL / 2, -BOARD_T / 2)
groove_floor = L.box('Groove_Bed', NC * PITCH, BL, FLOOR, walnut, bevel=0.0004); groove_floor.parent = board
groove_floor.location = (0, Y0 + BL / 2, FLOOR / 2)
for k in range(NC + 1):
    x = (k - NC / 2) * PITCH
    rl = L.box(f'Rail_{k}', 0.0016, BL, FLOOR + 0.0050, maple, bevel=0.0004); rl.parent = board
    rl.location = (x, Y0 + BL / 2, (FLOOR + 0.0050) / 2)
gate = L.empty('Gate'); gate.parent = board
gbar = L.box('Gate_Bar', NC * PITCH + 0.010, 0.0070, 0.0075, brass, bevel=0.0012); gbar.parent = gate; gbar.location = (0, 0, -0.0075 / 2)
L.bake_transform(gate, lambda f: ((0, Y_GATE - 0.0035, FLOOR + gate_h(f)), None, None), 1, F + 1)
# the board leans back at TILT (rotate the board frame about x); its bottom back edge rests on the desk
board.rotation_euler = (TILT, 0, 0)
board.location = (0, 0, BOARD_T * math.cos(TILT) - Y0 * math.sin(TILT))
bpy.context.view_layer.update()
# catch trough at the foot of the board: marbles roll off the edge into it, hidden by its front wall
TR_W, TR_D, TR_H = BW + 0.012, 0.050, 0.026
foot = board.matrix_world @ mathutils.Vector((0, Y0, 0))
tr_y = foot.y - TR_D / 2 - 0.002
for nm, sx, sy, sz, x, y, z in (('Trough_Front', TR_W, 0.008, TR_H, 0, tr_y - TR_D / 2 + 0.004, TR_H / 2),
                                ('Trough_Base', TR_W, TR_D, 0.006, 0, tr_y, 0.003),
                                ('Trough_End_L', 0.008, TR_D, TR_H, -TR_W / 2 + 0.004, tr_y, TR_H / 2),
                                ('Trough_End_R', 0.008, TR_D, TR_H, TR_W / 2 - 0.004, tr_y, TR_H / 2)):
    o = L.box(nm, sx, sy, sz, walnut, bevel=0.0015); o.location = (x, y, z)
felt_m = L.mat_simple('Trough_Felt', '#0B0A0C', 0.97, noise_scale=1500, bump_s=0.35, var=0.18)
fb = L.box('Trough_Felt', TR_W - 0.016, TR_D - 0.012, 0.002, felt_m); fb.location = (0, tr_y + 0.002, 0.007)
bpy.context.view_layer.update()
_gw = gate.matrix_world @ mathutils.Vector((0.0, 0.0, 0.0))          # centre of the bar's top face
L.engrave_brand(c, gbar, tuple(_gw), (TILT, 0, 0), size=0.0050, depth=0.0004, style='engraved', parent=gate)

for r in range(NR):
    key_row = PIC[NR - 1 - r]
    for cc in range(NC):
        k = key_row[cc]
        ob = L.sphere(f'Marble_{r}_{cc}', RM, marble_m[k], seg=32, rings=16)
        piv = L.empty(f'Marble_Pivot_{r}_{cc}'); piv.parent = board; ob.parent = piv
        ob.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))   # each swirl faces its own way
        L.bake_transform(piv, lambda f, r=r, cc=cc: (marble_state(r, cc, f)[0], (marble_state(r, cc, f)[1], 0, 0), None), 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
NOTES = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26]
events = []
for r in range(NR):
    for cc in range(NC):
        L_ = land_g(r, cc); pan = (cc - (NC - 1) / 2) / ((NC - 1) / 2) * 0.7
        events.append({'frame': fr(L_), 'type': 'marble_clack', 'intensity': 0.55, 'pan': pan})
        if cc % 3 == 0: events.append({'frame': fr(L_ - fall_time(r) + 1), 'type': 'marble_roll', 'intensity': 0.35, 'pan': pan})
    events.append({'frame': fr(land_g(r, NC - 1) + 1), 'type': 'row_note', 'intensity': 0.5, 'pitch': 2 ** (NOTES[r] / 12)})
events.append({'frame': fr(LAST + 12), 'type': 'picture_chime', 'intensity': 0.7})
events.append({'frame': fr(GATE_DN0), 'type': 'gate_click', 'intensity': 0.6})
events.append({'frame': fr(GATE_DN0 - 8), 'type': 'lever_tick', 'intensity': 0.45})
events.append({'frame': fr(GATE_DN0 + 3), 'type': 'roll_out', 'intensity': 0.65})
events.append({'frame': fr(GATE_UP1), 'type': 'gate_click', 'intensity': 0.5})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.hdri(c, 'studio_small_09', strength=0.35, background=(0.004, 0.005, 0.008))
L.rig_window_bounce(c, window_energy=70.0, window_size=(1.1, 0.55), window_loc=(-0.64, 1.92, 0.37), mullions=False,
                    kelvin_key=4800, exposure=0.4, target=(0, 0.05, 0.05))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 4.5, 0.40, L.kelvin(5200), (0.0, -0.35, 0.40), (0.0, 0.05, 0.06), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = True
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.25), (0, 0.05, 0.05), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
c.scene.cycles.transmission_bounces = 10; c.scene.cycles.max_bounces = 14
MID = tuple(board.matrix_world @ mathutils.Vector((0.0, Y_GATE + RM * NR - 0.004, FLOOR + RM)))
L.camera(c, target=MID, az_deg=-90, el_deg=90 - math.degrees(TILT) + 8, dist=0.37, lens=75, fstop=16.0)
bpy.data.objects['Focus'].location = MID

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed marbles rolling on an incline (5/7 g sin a), gate bar keyed'},
         skip=('Slat', 'Shadow', 'Etch', 'Burn'))
