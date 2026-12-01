"""SORTER-01 — Three-Tube Coin Sorter (satisfy.exe factory job, V28 engine).

Copper, brass and nickel-steel coins slide one by one along a polished brass ramp with three holes of increasing
size. Each coin rides over the holes that are too small for it and drops through the one that fits, into its own
open brass column on a marble base. The three columns rise together and the last coin of each lands flush with its brass
rim (payoff). A brass gate slides out under the tubes, all three columns drop into the base, the gate slides back
and the next coin is already on the ramp (conveyor / hand-off loop; every motion is a periodic function of time).
Set: warm metals on an ink-blue seamless sweep (colour field), black marble plinth, engraved maker's mark.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy
from mathutils import Matrix, Euler

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=3141)
M = 0.001
G = 9810.0                                      # mm/s^2

# ---------------- layout (mm) ----------------
PL = (190.0, 110.0, 10.0)                        # walnut plinth
BASE = (170.0, 62.0, 28.0)                       # white marble base
ZB = PL[2] + BASE[2] - 2.0                       # gate top = column floor (2 mm under the marble top)
TH = 4.0                                         # coin thickness
NPER = 12                                        # coins per tube
TUBE_H = NPER * TH                               # rim height above the gate: last coin lands flush
ZR = ZB + TUBE_H                                 # rim top
X_T = (-40.0, 0.0, 40.0)                         # tube centres
R_COIN = (9.0, 11.0, 13.0)                       # copper, brass, nickel
R_HOLE = (9.6, 11.6, 13.6)
R_TUBE_IN = R_HOLE
WALL = 1.4
RAMP_Z = ZR + 0.3                                # ramp underside sits just above the rims
RAMP_T = 2.0
COIN_Z_RAMP = RAMP_Z + RAMP_T + TH / 2           # coin centre while sliding on the ramp
X_IN = -150.0                                    # coins enter from out of frame left
V = 5.5                                          # mm per frame on the ramp (165 mm/s)
GAP = 5                                          # frames between coins (27.5 mm >= largest coin)
FALL_V = 6.0                                     # mm per frame inside the tube (air cushion)
T_OPEN, T_DROP, T_CLOSE0, T_CLOSE1 = 248, 254, 266, 276

rng = random.Random(7)
seq = [0] * NPER + [1] * NPER + [2] * NPER
rng.shuffle(seq)
while seq[-1] != 2:                              # the last coin overall is a big one (longest ride, most doubt)
    rng.shuffle(seq)
N = len(seq)
starts = [-14 + GAP * k for k in range(N)]       # tau at which coin k is at X_IN (coin 0 already on the ramp at f1)
count = [0, 0, 0]; slot = []
for t in seq:
    slot.append(count[t]); count[t] += 1

def coin_state(k, tau):
    """(x, z, tilt_rad, visible) of coin k at loop time tau in [0, 300)."""
    t = seq[k]; s0 = starts[k]
    x_hole = X_T[t]
    t_slide = (x_hole - X_IN) / V
    z_land = ZB + TH * slot[k] + TH / 2
    t_fall = (COIN_Z_RAMP - 2.0 - z_land) / FALL_V
    t_land = t_slide + 2 + t_fall
    def motion(u):
        if u <= t_slide:
            return X_IN + V * u, COIN_Z_RAMP, 0.0, True
        if u <= t_slide + 2:                      # centred over its hole: tips and starts to drop
            w = (u - t_slide) / 2.0
            return x_hole, COIN_Z_RAMP - 2.0 * w * w, math.radians(6.0) * math.sin(math.pi * w), True
        if u <= t_land:                           # air-cushioned fall inside the tube
            return x_hole, COIN_Z_RAMP - 2.0 - FALL_V * (u - t_slide - 2), 0.0, True
        v = u - t_land                            # landed: small settling wobble
        return x_hole, z_land, math.radians(3.0) * math.exp(-v / 2.6) * math.sin(2 * math.pi * v / 4.0), True
    if s0 < 0 and tau >= s0 + F:                  # next cycle's first coins are already on the ramp
        return motion(tau - (s0 + F))
    if tau >= T_DROP:                             # gate open: every landed coin falls into the base
        dt = (tau - T_DROP) / FPS
        return x_hole, z_land - 0.5 * G * dt * dt, 0.0, tau < T_CLOSE0
    u = tau - s0
    if u < 0:
        return X_IN, COIN_Z_RAMP, 0.0, False      # parked out of frame, hidden
    return motion(u)

# coins that would still be on the ramp when the gate opens would be wrong: check timing
last_land = max(starts[k] + (X_T[seq[k]] - X_IN) / V + 2 + (COIN_Z_RAMP - 2.0 - (ZB + TH * slot[k] + TH / 2)) / FALL_V for k in range(N))
print(f'coins {N}, last landing tau {last_land:.1f}, gate opens {T_OPEN}', flush=True)
assert last_land < T_OPEN - 35

err = max(abs(a - b) for k in range(N) for a, b in zip(coin_state(k, 0), coin_state(k, F % F)))
def _st(f):
    out = []
    for k in range(N):
        x, z, t_, v = coin_state(k, (f - 1) % F); out += [x, z, t_, float(v)]
    return out
loop_err = L.max_loop_error(_st, F); print(f'coin loop error {loop_err}', flush=True); assert loop_err < 1e-9
# collision check on the ramp: consecutive coins never overlap
for k in range(N - 1):
    for tau in np.arange(0, F, 0.5):
        a, b_ = coin_state(k, tau), coin_state(k + 1, tau)
        if a[3] and b_[3] and abs(a[1] - COIN_Z_RAMP) < 0.1 and abs(b_[1] - COIN_Z_RAMP) < 0.1:
            assert a[0] - b_[0] >= R_COIN[seq[k]] + R_COIN[seq[k + 1]] - 0.5, (k, tau, a[0] - b_[0])

def gate_y(tau):
    if tau < T_OPEN or tau >= T_CLOSE1: return 0.0
    if tau < T_DROP: return 42.0 * L.ease_io((tau - T_OPEN) / (T_DROP - T_OPEN))
    if tau < T_CLOSE0: return 42.0
    return 42.0 * (1 - L.ease_io((tau - T_CLOSE0) / (T_CLOSE1 - T_CLOSE0)))

# ---------------- materials ----------------
def coin_mat(name, hexc, rough, recess):
    return L.mat_metal(name, hexc, rough=rough, aniso=0.0, recess_hex=recess)
coin_m = [coin_mat('Coin_Copper', '#B8693A', (0.18, 0.28), '#4A2410'), coin_mat('Coin_Brass', '#C9A45C', (0.14, 0.24), '#5A4422'),
          coin_mat('Coin_Nickel', '#C4C8CC', (0.10, 0.18), '#55595D')]
brass = L.mat_metal('Brass_Ramp', L.BRASS, rough=(0.10, 0.18), aniso=0.0)
walnut = L.mat_pbr(c, 'Walnut_Satin', 'natural_walnut_veneer', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#9A7A62'), normal=0.7)
marble = L.mat_marble_nero('Marble_Bianco', base='#D8D3CA', vein='#8E8981', scale=5.0, rough=(0.14, 0.22), seed=5.0, vein_w=0.006, cloud='#CFCAC0')
# ---------------- coin mesh: lathe profile with raised rim and a domed field ----------------
def coin_mesh(name, r):
    prof = [(0.0, 0.25), (r * 0.55, 0.20), (r - 1.4, 0.05), (r - 1.2, 0.5), (r - 0.4, 0.5), (r, 0.3), (r, -0.3), (r - 0.4, -0.5),
            (r - 1.2, -0.5), (r - 1.4, -0.05), (r * 0.55, -0.20), (0.0, -0.25)]
    prof = [(a, z * TH / 1.0) for a, z in prof]
    seg = 96; v = []; f = []
    for (a, z) in prof:
        for j in range(seg):
            ang = 2 * math.pi * j / seg; v.append((a * math.cos(ang) * M, a * math.sin(ang) * M, z * M))
    for i in range(len(prof) - 1):
        for j in range(seg):
            a0, a1 = i * seg, (i + 1) * seg
            f.append((a0 + j, a0 + (j + 1) % seg, a1 + (j + 1) % seg, a1 + j))
    me = L.mesh_from_arrays(name, v, f); L.smooth_mesh(me)
    return me
coin_me = [coin_mesh('CoinMesh_%d' % i, R_COIN[i]) for i in range(3)]

coins = []
for k in range(N):
    o = L.link(f'Coin_{k:02d}', coin_me[seq[k]], coin_m[seq[k]])
    o.rotation_euler = (0, 0, rng.uniform(0, 2 * math.pi))
    coins.append(o)
    def fn(f, k=k, spin=o.rotation_euler[2]):
        x, z, tilt, vis = coin_state(k, (f - 1) % F)
        return ((x * M, 0.0, z * M), (0.0, tilt, spin), None)
    L.bake_transform(o, fn, 1, F + 1)
    L.visibility(o, [(f, coin_state(k, (f - 1) % F)[3]) for f in range(1, F + 2)])

# ---------------- apparatus ----------------
plinth = L.box('Walnut_Plinth', PL[0] * M, PL[1] * M, PL[2] * M, walnut, bevel=0.002); plinth.location = (0, 0, PL[2] / 2 * M)
base = L.box('Marble_Base', BASE[0] * M, BASE[1] * M, BASE[2] * M, marble, bevel=0.0015); base.location = (0, 0, (PL[2] + BASE[2] / 2) * M)
for i, x in enumerate(X_T):                      # bores through the marble top into the drop shafts
    bc = L.cyl(f'Base_Bore_{i}', (R_TUBE_IN[i] + 0.2) * M, 80 * M, 96); bc.location = (x * M, 0, ZB * M)
    bc.hide_render = True; bc.hide_viewport = True
    bo = base.modifiers.new(f'bore{i}', 'BOOLEAN'); bo.object = bc
gslot = L.box('Gate_Slot', 156 * M, 120 * M, 2.6 * M); gslot.location = (0, 42 * M, (ZB - 1.0) * M)
gslot.hide_render = True; gslot.hide_viewport = True
bo = base.modifiers.new('slot', 'BOOLEAN'); bo.object = gslot
L.engrave_brand(c, base, (0.0, -BASE[1] / 2 * M, (PL[2] + BASE[2] * 0.42) * M), (math.radians(90), 0, 0), size=0.0048, depth=0.0005, style='engraved')
for i, x in enumerate(X_T):
    # open column cage: four brass rods + rim ring + foot ring, so every coin in the stack stays visible
    rc = R_TUBE_IN[i] + 1.1
    for j in range(4):
        a_ = math.radians(45 + 90 * j)
        rod = L.cyl(f'Cage_Rod_{i}_{j}', 1.1 * M, TUBE_H * M, 24, brass)
        rod.location = ((x + rc * math.cos(a_)) * M, rc * math.sin(a_) * M, (ZB + TUBE_H / 2) * M)
    for nm, z in (('Rim', ZR - 1.2), ('Foot', ZB + 2 + 1.2)):
        ring = L.cyl(f'Cage_{nm}_{i}', (rc + 1.6) * M, 2.4 * M, 96, brass); ring.location = (x * M, 0, z * M)
        bo = ring.modifiers.new('bore', 'BOOLEAN'); bore = L.cyl(f'Cage_{nm}_Bore_{i}', (R_TUBE_IN[i] + 0.2) * M, 10 * M, 96)
        bore.location = ring.location; bore.hide_render = True; bore.hide_viewport = True; bo.object = bore
# ramp: brass plate with three holes, walnut side rails; runs out of frame left
ramp = L.box('Brass_Ramp', 260 * M, 34 * M, RAMP_T * M, brass, bevel=0.0004); ramp.location = (-60 * M, 0, (RAMP_Z + RAMP_T / 2) * M)
for i, x in enumerate(X_T):
    hc = L.cyl(f'Ramp_Hole_{i}', R_HOLE[i] * M, 10 * M, 96); hc.location = (x * M, 0, RAMP_Z * M); hc.hide_render = True; hc.hide_viewport = True
    bo = ramp.modifiers.new(f'hole{i}', 'BOOLEAN'); bo.object = hc
for s in (-1, 1):
    rail = L.box(f'Ramp_Rail_{s}', 260 * M, 4 * M, 4.5 * M, walnut, bevel=0.0008); rail.location = (-60 * M, s * 17 * M, (RAMP_Z + 2.25) * M)
for x in (-80.0, 62.0):
    for s in (-1, 1):
        post = L.cyl(f'Ramp_Post_{x}_{s}', 2.5 * M, (RAMP_Z - ZB) * M, 32, brass); post.location = (x * M, s * 17 * M, ((RAMP_Z + ZB) / 2) * M)
# gate: brass slide plate visible in a slot along the base top, with a turned knob
gate = L.empty('Gate')
gate_m = L.mat_metal('Brass_Brushed', L.BRASS, rough=(0.28, 0.38), aniso=0.6)
gp = L.box('Gate_Plate', 150 * M, 40 * M, 2.0 * M, gate_m, bevel=0.0004); gp.parent = gate
L.bake_transform(gate, lambda f: ((0, gate_y((f - 1) % F) * M, (ZB - 1.0) * M), None, None), 1, F + 1)

# ---------------- set, light, camera ----------------
L.rig_gallery_spot(c, energy=30.0, cone_deg=30, elev_deg=24, spread_deg=80, exposure=-0.6, target=(0, 0, (ZB + 20) * M), dist=0.6)
L._area('Rim_Warm', 5.0, 0.2, L.kelvin(3400), (0.06, 0.32, 0.18), (0, 0, (ZB + 20) * M))
L.hdri(c, 'music_hall_01', strength=0.35, rot_deg=200, background=(0.02, 0.03, 0.06))
L.color_sweep(c, '#0A36A8', y_wall=0.36, wash=3.0, wash_loc=(0.0, -0.1, 0.45))
L.camera(c, target=(0.0, 0.004, (ZB + 22) * M), az_deg=-90, el_deg=40, dist=0.31, lens=70, fstop=10.0)

# ---------------- events ----------------
ev = [{'frame': 1, 'type': 'coin_slide', 'intensity': 0.4}]
for k in range(N):
    t = seq[k]; t_slide = (X_T[t] - X_IN) / V
    z_land = ZB + TH * slot[k] + TH / 2
    t_land = t_slide + 2 + (COIN_Z_RAMP - 2.0 - z_land) / FALL_V
    for j in range(t):                       # rides over each smaller hole: a tiny rim tick
        tt = starts[k] + (X_T[j] - X_IN) / V
        ev.append({'frame': (tt % F) + 1, 'type': 'hole_tick', 'intensity': 0.35, 'pan': X_T[j] / 60})
    ev.append({'frame': ((starts[k] + t_slide) % F) + 1, 'type': 'coin_drop', 'intensity': 0.5, 'pan': X_T[t] / 60})
    ev.append({'frame': ((starts[k] + t_land) % F) + 1, 'type': ['land_copper', 'land_brass', 'land_nickel'][t],
               'intensity': 0.55 + 0.03 * slot[k], 'pan': X_T[t] / 60})
ev += [{'frame': last_land + 4, 'type': 'columns_full', 'intensity': 0.8}, {'frame': T_OPEN + 1, 'type': 'gate_slide', 'intensity': 0.6},
       {'frame': T_DROP + 4, 'type': 'columns_drop', 'intensity': 0.85}, {'frame': T_CLOSE0 + 1, 'type': 'gate_slide', 'intensity': 0.5},
       {'frame': T_CLOSE1, 'type': 'gate_lock', 'intensity': 0.5}]
L.finish(c, ev, {'coins': N, 'last_landing_tau': last_land})
