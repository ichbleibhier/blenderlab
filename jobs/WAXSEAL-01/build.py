"""WAXSEAL-01 - Wax Seal Press (satisfy.exe factory job).

Cream cotton cards ride a charcoal felt belt across an oiled walnut tray. Each arrives with a domed blob of deep red
sealing wax. A brass seal on a turned walnut handle comes down, presses the blob and rocks once; the wax spreads into a
round seal with a little frill at its edge. The seal lifts with a sticky pull and leaves the crest standing in the wax:
a beaded rim, a ring and a six-petal rose (payoff, held 1.2 s). Then the belt carries the sealed card away to the left
as the next card, with its fresh blob, slides in under the seal (visible reset), and it happens twice per loop. The
video opens as the seal presses.

The wax is a polar mesh moved through a point cache: a dome that spreads into a flat disc only while the seal is in
contact, its crest relief rising as the seal reaches the bottom of its stroke. Cards are interchangeable: each loop
every card moves one slot to the left, and the one leaving on the left is re-used off-screen on the right with a fresh
dome, so frame N+1 shows exactly what frame 1 shows. Rigid keys + mesh cache. T1. 10 s.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=8686)
rng = random.Random(9)

CARD_W, CARD_D, CARD_T = 0.110, 0.078, 0.0008
PITCH = 0.150                               # card spacing on the belt
TRAY_Z = 0.020
BELT_Z = TRAY_Z + 0.0015
CARD_Z = BELT_Z + CARD_T
R0, H0 = 0.0115, 0.0062                     # fresh blob: radius, height
R1, T1 = 0.0158, 0.0026                     # pressed seal: radius, thickness
RELIEF = 0.0011

# ---------------- timing (program frames) ----------------
DOWN0, CONTACT, BOTTOM = 0, 10, 22          # seal descends, touches the dome, reaches the bottom
ROCK1 = 46                                  # a slow rock while it presses
LIFT0, LIFT1 = 52, 70                       # lifts with a sticky pull
HOLD1 = LIFT1 + 36                          # payoff hold 1.2 s
MOVE0, MOVE1 = HOLD1, HOLD1 + 40           # belt shifts one pitch: sealed card out, fresh card in
HP = 150                                    # two seals per loop: the whole cycle repeats every 150 frames
OFF = 14                                    # frame 1 = the seal pressing into the wax
assert MOVE1 < HP - 2 and F == 2 * HP
def g_of(f): return (f - 1 + OFF) % HP
def seal_z(g):
    """Height of the seal face above the card (m)."""
    up = 0.060
    top_dome = H0
    if g < CONTACT: return up + (top_dome - up) * L.ease_io(g / CONTACT) ** 1.0 if g >= 0 else up
    if g < BOTTOM: u = (g - CONTACT) / (BOTTOM - CONTACT); return top_dome + (T1 - top_dome) * (1 - (1 - u) ** 2)
    if g < LIFT0: return T1
    if g < LIFT1: u = (g - LIFT0) / (LIFT1 - LIFT0); return T1 + (up - T1) * (u * u * (3 - 2 * u))
    return up
def seal_rock(g):
    if BOTTOM <= g < ROCK1:
        u = (g - BOTTOM) / (ROCK1 - BOTTOM); return math.radians(2.2) * math.sin(2 * math.pi * u)
    return 0.0
def press_p(g):
    """How far the centre blob has been pressed (0 dome .. 1 sealed)."""
    if g < CONTACT: return 0.0
    if g < BOTTOM: u = (g - CONTACT) / (BOTTOM - CONTACT); return 1 - (1 - u) ** 2
    return 1.0
def relief_k(g):
    if g < BOTTOM - 4: return 0.0
    if g < BOTTOM + 6: return (g - (BOTTOM - 4)) / 10
    return 1.0
def belt_x(g):
    if g < MOVE0: return 0.0
    if g < MOVE1: u = (g - MOVE0) / (MOVE1 - MOVE0); return -PITCH * (u * u * (3 - 2 * u))
    return -PITCH
# cards: 4 objects, slots -1 (leaving), 0 (under the seal), 1 (waiting), 2 (off-screen right)
NCARD = 4
def card_state(j, f):
    """(x, state) for card object j: state 'dome' / 'press' / 'sealed'. Slot = j - loop index (mod NCARD)."""
    T = f - 1 + OFF
    loop, g = divmod(T, HP)
    slot = (j - loop) % NCARD - 1             # -1 .. 2
    x = slot * PITCH + belt_x(g)
    if slot == 2 and belt_x(g) == 0.0: x = 2 * PITCH
    if slot == -1: state = 'sealed'
    elif slot == 0: state = 'press'
    else: state = 'dome'
    return x, state, g
def loop_state(f):
    out = [seal_z(g_of(f)), seal_rock(g_of(f))]
    xs = sorted((round(card_state(j, f)[0], 9), card_state(j, f)[1]) for j in range(NCARD))
    for x, st in xs: out += [x, {'dome': 0, 'press': press_p(g_of(f)), 'sealed': 1}[st]]
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- wax geometry ----------------
NR, NS = 26, 96
def crest(x, y):
    """Raised crest (0..1): beaded rim, a ring and a six-petal rose; the seal's die is cut in reverse."""
    r = math.hypot(x, y); a = math.atan2(y, x)
    v = 0.0
    if 0.0118 < r < 0.0131: v = 1.0                                         # ring
    bead_r = 0.0143; n = 24
    ab = (round(a / (2 * math.pi / n)) * 2 * math.pi / n)
    if math.hypot(x - bead_r * math.cos(ab), y - bead_r * math.sin(ab)) < 0.0007: v = 1.0
    pr = 0.0085 * abs(math.cos(3 * a)) ** 0.55                              # rose petals
    if r < pr and r > 0.0018: v = max(v, 0.85 * (1 - (r / max(pr, 1e-6)) ** 6))
    if r < 0.0016: v = 1.0                                                  # centre boss
    for k in range(6):                                                      # leaves between petals
        aa = math.radians(30 + 60 * k); lx, ly = 0.0098 * math.cos(aa), 0.0098 * math.sin(aa)
        if math.hypot(x - lx, y - ly) < 0.0012: v = max(v, 0.7)
    return v
EDGE_NOISE = [rng.uniform(-1, 1) for _ in range(NS)]
def smooth_noise(s):
    a = 2 * math.pi * s / NS                                               # low-frequency, irregular spread (wax, not a bottle cap)
    return 0.55 * math.sin(3 * a + 0.7) + 0.30 * math.sin(5 * a + 2.1) + 0.15 * math.sin(11 * a + 4.0) + 0.12 * EDGE_NOISE[s % NS]
def wax_points(p, rk):
    """Vertices of the wax mesh for press amount p (0..1) and crest strength rk."""
    pts = []
    for i in range(NR + 1):
        q = i / NR                                                         # 0 centre .. 1 edge
        for s in range(NS):
            a = 2 * math.pi * s / NS
            r_d = R0 * q; z_d = H0 * max(0.0, 1 - q * q) ** 0.65            # dome
            frill = 1 + 0.045 * smooth_noise(s) * q ** 4
            r_p = R1 * q * frill
            edge = max(0.0, (q - 0.86) / 0.14)
            z_p = T1 * (1 - edge ** 2.2)                                    # flat disc with a rounded, frilled edge
            x_p, y_p = r_p * math.cos(a), r_p * math.sin(a)
            z_p += RELIEF * rk * crest(x_p, y_p) * (1 - edge)
            r = r_d + (r_p - r_d) * p; z = z_d + (z_p - z_d) * p
            pts.append((r * math.cos(a), r * math.sin(a), z))
    return pts
def wax_faces():
    faces = []
    for i in range(NR):
        for s in range(NS):
            a = i * NS + s; b = i * NS + (s + 1) % NS
            faces.append((a, b, b + NS, a + NS))
    return faces
SEALED_PTS = np.array(wax_points(1.0, 1.0), np.float32)
DOME_PTS = np.array(wax_points(0.0, 0.0), np.float32)

# ---------------- materials ----------------
def mat_wax():
    m, nt, b = L.nodes_mat('Sealing_Wax_Red')
    tc = nt.nodes.new('ShaderNodeTexCoord'); ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 900.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mx = L.mix_rgb(nt, 'MULTIPLY', 0.18); mx.inputs['A'].default_value = L.hex_lin('#6A0A10'); nt.links.new(ns.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.28
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.25
    try: b.inputs['Subsurface Radius'].default_value = (0.002, 0.0006, 0.0004)
    except Exception: pass
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.3
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.0002
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
wax_m = mat_wax()
card_m = L.mat_simple('Card_Cotton', '#EFE6D2', 0.85, noise_scale=700, bump_s=0.15, var=0.08)
walnut = L.mat_pbr(c, 'Tray_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Tray_Walnut'), scale=4.0, normal=0.5,
                   tint=L.hex_lin('#3A2418'), rough_mul=1.15)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
felt_m = L.mat_simple('Belt_Felt', '#151417', 0.97, noise_scale=1500, bump_s=0.35, var=0.18)
L.sock(felt_m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.04
brass = L.mat_metal('Seal_Brass', '#C9A055', rough=(0.20, 0.30), aniso=0.0, recess_hex='#5E4520')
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

# ---------------- objects ----------------
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.6, -0.015)
tray = L.box('Walnut_Tray', 0.52, 0.12, TRAY_Z, walnut, bevel=0.003); tray.location = (0.05, 0, TRAY_Z / 2)
for s_ in (-1, 1):
    rail = L.box(f'Tray_Rail_{s_}', 0.52, 0.010, 0.008, walnut, bevel=0.002); rail.location = (0.05, s_ * 0.055, TRAY_Z + 0.004)
L.engrave_brand(c, bpy.data.objects['Tray_Rail_-1'], (0.0, -0.055, TRAY_Z + 0.008), (0, 0, 0), size=0.0050, depth=0.0004, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))      # on top of the front rail, near the focus plane
belt = L.box('Felt_Belt', 0.50, 0.096, 0.0015, felt_m, bevel=0.0004); belt.location = (0.05, 0, TRAY_Z + 0.00075)
cards = []
for j in range(NCARD):
    piv = L.empty(f'Card_{j}')
    cd = L.box(f'Card_{j}_Paper', CARD_W, CARD_D, CARD_T, card_m, bevel=0.0002); cd.parent = piv; cd.location = (0, 0, -CARD_T / 2)
    me = L.mesh_from_arrays(f'Wax_{j}', DOME_PTS.tolist(), wax_faces()); L.smooth_mesh(me)
    wx = L.link(f'Wax_{j}', me, wax_m); wx.parent = piv; wx.location = (0, 0, 0.00005)
    frames = []
    for f in range(1, F + 2):
        x, st, g = card_state(j, f)
        if st == 'dome': frames.append(DOME_PTS)
        elif st == 'sealed': frames.append(SEALED_PTS)
        else: frames.append(np.array(wax_points(press_p(g), relief_k(g)), np.float32))
    L.add_mesh_cache(c, wx, f'Wax_{j}', frames)
    L.bake_transform(piv, lambda f, j=j: ((card_state(j, f)[0], 0.0, CARD_Z), None, None), 1, F + 1)
    cards.append(piv)
# the seal: brass die with a turned walnut handle, on a brass guide column (it only moves straight down and up)
seal = L.empty('Seal'); seal.location = (0, 0, CARD_Z)
die = L.cyl('Seal_Die', R1 + 0.0010, 0.010, 64, brass); die.parent = seal; die.location = (0, 0, 0.005)
neck = L.cyl('Seal_Neck', 0.0060, 0.016, 32, brass, r2=0.0090); neck.parent = seal; neck.location = (0, 0, 0.018)
handle = L.cyl('Seal_Handle', 0.0105, 0.070, 48, walnut, r2=0.0075); handle.parent = seal; handle.location = (0, 0, 0.061)
knob = L.sphere('Seal_Knob', 0.0115, walnut, seg=32, rings=16); knob.parent = seal; knob.location = (0, 0, 0.098); knob.scale = (1, 1, 0.8)
col = L.cyl('Guide_Column', 0.0045, 0.20, 24, brass); col.location = (0.0, 0.050, CARD_Z + 0.10)
arm = L.box('Guide_Arm', 0.008, 0.050, 0.006, brass, bevel=0.001); arm.parent = seal; arm.location = (0, 0.025, 0.040)
L.bake_transform(seal, lambda f: ((0, 0, CARD_Z + seal_z(g_of(f))), (seal_rock(g_of(f)), 0, 0), None), 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
HALVES = (0, HP)
events = []
for h0 in HALVES:
    events += [{'frame': fr(h0 + CONTACT), 'type': 'wax_touch', 'intensity': 0.5},
               {'frame': fr(h0 + CONTACT + 4), 'type': 'wax_press', 'intensity': 0.65},
               {'frame': fr(h0 + BOTTOM), 'type': 'seal_bottom', 'intensity': 0.55},
               {'frame': fr(h0 + BOTTOM + 12), 'type': 'wax_press', 'intensity': 0.40},
               {'frame': fr(h0 + LIFT0 + 2), 'type': 'wax_lift', 'intensity': 0.7},
               {'frame': fr(h0 + LIFT1 + 4), 'type': 'seal_chime', 'intensity': 0.7}]
    for g in range(MOVE0 + 3, MOVE1, 12):
        events.append({'frame': fr(h0 + g), 'type': 'card_slide', 'intensity': 0.45, 'pan': -0.3})
    events.append({'frame': fr(h0 + MOVE1), 'type': 'belt_stop', 'intensity': 0.5})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(1.1, 0.55), window_loc=(-0.64, 1.92, 0.37), mullions=False,
                    kelvin_key=4800, exposure=0.5, target=(0, 0, CARD_Z))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 1.6, 0.40, L.kelvin(5200), (0.0, -0.30, 0.50), (0.0, 0.0, CARD_Z), size_y=0.30)
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.25), (0, 0, CARD_Z), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
L.camera(c, target=(0.0, -0.012, CARD_Z + 0.012), az_deg=-90, el_deg=58, dist=0.19, lens=60, fstop=22.0)
bpy.data.objects['Focus'].location = (0.0, 0.0, CARD_Z + 0.003)

L.finish(c, events, {'loop_max_error': err, 'motion': 'seal pressed into wax (point-cached dome -> crest), belt conveyor of interchangeable cards'},
         skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Sealing_Wax'))
