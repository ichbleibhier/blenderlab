"""GIMBAL-01 — Nested Gimbal (satisfy.exe factory job). Seamless 10 s loop.

Four nested flat-band rings (polished brass, satin steel, brass, blued steel) hang in each other on visible brass
pivot pins, carried by a brass yoke on a walnut plinth with a black-marble cap. A mirror-chrome core spins in the
middle. The rings fold through choreographed half-turns (one move every 0.5-1 s), lock flat into concentric circles
three times per loop (detent click) and end in a staggered full-turn cascade. Every ring turns an integer number
of full turns per loop, so frame 301 == frame 1. Rigid analytic motion, keyed every frame.
'satisfy.exe' is engraved (dark fill) into a brass plate on the plinth front.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh
from mathutils import Vector

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=9091)
M = 0.001
OFFSET = 236                        # frame 1 lands inside the full-turn cascade (hook on frame 1)
CZ = 0.118                          # gimbal centre height (m)

# ---------------- choreography (loop time tau in frames, degrees) ----------------
# (start, ring, delta_deg, duration). Rings: 0=A outer (X axis), 1=B (Z), 2=C (X), 3=D inner (Z)
MOVES = [
    (0, 3, 180, 26), (14, 2, 180, 26), (28, 1, 180, 26), (42, 0, 180, 26),          # fold outward -> flat at 68
    (92, 0, 90, 30), (92, 1, 90, 30),                                                 # open into a 3-D cage
    (122, 2, 90, 30), (122, 3, -90, 30),
    (152, 0, 90, 30), (152, 1, 90, 30),
    (184, 2, 90, 30), (184, 3, -90, 30),                                               # -> flat again at 214
    (226, 3, 360, 40), (234, 2, 360, 40), (242, 1, 360, 40), (250, 0, 360, 40),       # cascade -> flat at 290
]
LOCKS = [68, 214, 290]
TOT = [0.0] * 4
for s, r, d, n in MOVES:
    TOT[r] += d
assert all(abs(t % 360) < 1e-9 for t in TOT), TOT

def ease(x):
    """Smooth start, slight overshoot settle at the end (a seated detent, not a robotic stop)."""
    x = min(max(x, 0.0), 1.0)
    base = x * x * x * (x * (6 * x - 15) + 10)
    return base + 0.12 * math.sin(math.pi * x) ** 2 * (x - 0.5)      # tiny anticipation + settle, C1 at both ends

def angle(r, tau):
    a = 0.0
    if tau >= F: return TOT[r] + angle(r, tau - F)
    for s, rr, d, n in MOVES:
        if rr == r:
            a += d * ease((tau - s) / n)
    return a

def tau_of(f):
    return (f - 1 + OFFSET) % F

def tau_cont(f):
    return f - 1 + OFFSET                # continuous (unwrapped) loop time: angles never jump at the wrap

# ---------------- materials ----------------
def mat_brass(name, rough=(0.10, 0.20)):
    return L.mat_metal(name, '#C8A15A', rough=rough, aniso=0.25, recess_hex='#4A3820')
brass_a = mat_brass('Brass_Polished')
brass_c = mat_brass('Brass_Satin', rough=(0.20, 0.30))
steel = L.mat_metal('Steel_Satin', '#B4B8BD', rough=(0.16, 0.26), aniso=0.5, recess_hex='#4A4C50')
blued = L.mat_metal('Steel_Blued', '#3B4A66', rough=(0.14, 0.22), aniso=0.4, recess_hex='#1A2030')
chrome = L.mat_simple('Chrome_Core', '#E8EAEC', 0.03, metal=1.0)
engr = L.mat_simple('Engraving_Black', '#15120E', 0.6)
walnut = L.mat_pbr(c, 'Walnut', 'natural_walnut_veneer', L.mat_wood_proc, scale=6.0, tint=L.hex_lin('#8A6A52'), normal=0.8)
marble = L.mat_pbr(c, 'Marble_Nero', 'marble_01', lambda: L.mat_simple('Marble_Nero', '#1C1C1E', 0.12, noise_scale=30, var=0.3),
                   scale=1.6, tint=L.hex_lin('#45454B'), normal=0.15, rough_mul=0.3)
table = L.mat_pbr(c, 'Table_Stone', 'granite_tile', lambda: L.mat_simple('Table_Stone', '#2B2A29', 0.3, noise_scale=40, var=0.3),
                  scale=1.2, tint=L.hex_lin('#4A4642'), normal=0.2, rough_mul=0.5)

# ---------------- geometry helpers ----------------
def band_ring(name, R, tr, w, mat, seg=192, ch=0.0005):
    """Flat band ring in the XZ plane (axis = Y): radius R (centre of band), radial thickness tr, axial width w."""
    r0, r1, h = R - tr / 2, R + tr / 2, w / 2
    prof = [(r0 + ch, -h), (r1 - ch, -h), (r1, -h + ch), (r1, h - ch), (r1 - ch, h), (r0 + ch, h), (r0, h - ch), (r0, -h + ch)]
    verts, faces = [], []
    P = len(prof)
    for j in range(seg):
        a = 2 * math.pi * j / seg
        for (r, y) in prof:
            verts.append((r * math.cos(a), y, r * math.sin(a)))
    for j in range(seg):
        k = (j + 1) % seg
        for i in range(P):
            i2 = (i + 1) % P
            faces.append((j * P + i, j * P + i2, k * P + i2, k * P + i))
    me = L.mesh_from_arrays(name, verts, faces); L.smooth_mesh(me)
    o = L.link(name, me, mat)
    wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True
    return o

def pin(name, axis, r_in, r_out, rad, mat, parent, collar_r):
    """Pivot pin along +/-axis ('X' or 'Z') spanning radius r_in..r_out (both sides), with collars."""
    for sgn in (-1, 1):
        L_ = r_out - r_in
        p = L.cyl(f'{name}_{sgn}', rad, L_, 32, mat); p.parent = parent
        mid = sgn * (r_in + r_out) / 2
        if axis == 'X':
            p.rotation_euler = (0, math.radians(90), 0); p.location = (mid, 0, 0)
        else:
            p.location = (0, 0, mid)
        col = L.cyl(f'{name}_collar_{sgn}', rad * 1.9, 0.0018, 32, mat); col.parent = parent
        cpos = sgn * collar_r
        if axis == 'X':
            col.rotation_euler = (0, math.radians(90), 0); col.location = (cpos, 0, 0)
        else:
            col.location = (0, 0, cpos)

# ---------------- set ----------------
tb = L.box('Table', 1.4, 1.2, 0.04, table, bevel=0.002); tb.location = (0, 0.25, -0.02)
plinth = L.box('Plinth', 0.215, 0.120, 0.030, walnut, bevel=0.0025, segments=4); plinth.location = (0, 0, 0.015)
cap = L.box('Plinth_Cap', 0.200, 0.106, 0.008, marble, bevel=0.0012); cap.location = (0, 0, 0.034)
TOPZ = 0.038

# brand plate on the plinth front (-Y face), engraved with dark fill
plate = L.box('Brand_Plate', 0.074, 0.0016, 0.0170, brass_c, bevel=0.0004); plate.location = (0, -0.060 - 0.0008, 0.015)
for sx in (-1, 1):
    sc_ = L.cyl(f'Plate_Screw_{sx}', 0.0011, 0.0006, 16, brass_a); sc_.rotation_euler = (math.radians(90), 0, 0)
    sc_.location = (sx * 0.0335, -0.0618, 0.015)
lbl = L.text('Brand', 'satisfy.exe', 0.0092, 0.0003, engr)
lbl.rotation_euler = (math.radians(90), 0, 0); lbl.location = (0, -0.06155, 0.0148)

# ---------------- gimbal ----------------
RA, RB, RC, RD = 0.074, 0.0615, 0.0495, 0.0380
TR, W = 0.0052, 0.0080
root = L.empty('Gimbal_Root'); root.location = (0, 0, CZ)

# yoke: two posts from the cap to the A pivots, joined by a low arc bar
YX = RA + 0.0125
for sx in (-1, 1):
    post = L.cyl(f'Yoke_Post_{sx}', 0.0042, CZ - TOPZ - 0.010, 40, brass_c); post.location = (sx * YX, 0, (CZ + TOPZ - 0.010) / 2 + 0.005 - 0.005)
    post.location.z = TOPZ + (CZ - TOPZ - 0.010) / 2
    foot = L.cyl(f'Yoke_Foot_{sx}', 0.0085, 0.006, 40, brass_c); foot.location = (sx * YX, 0, TOPZ + 0.003)
    boss = L.cyl(f'Yoke_Boss_{sx}', 0.0072, 0.010, 40, brass_c); boss.rotation_euler = (0, math.radians(90), 0)
    boss.location = (sx * YX, 0, CZ)
    knob = L.sphere(f'Yoke_Knob_{sx}', 0.0040, brass_a); knob.location = (sx * (YX + 0.0058), 0, CZ); knob.scale = (0.6, 1, 1)

ringA = band_ring('Ring_A', RA, TR, W, brass_a); ringA.parent = root
ringB = band_ring('Ring_B', RB, TR, W, steel); ringB.parent = ringA
ringC = band_ring('Ring_C', RC, TR, W, brass_c); ringC.parent = ringB
ringD = band_ring('Ring_D', RD, TR, W, blued); ringD.parent = ringC
core = L.sphere('Core', 0.0225, chrome, seg=96, rings=48); core.parent = ringD
pin('Pin_A', 'X', RA - TR / 2, YX - 0.005, 0.0022, brass_a, ringA, RA + TR / 2 + 0.0009)          # A rides in the yoke
pin('Pin_B', 'Z', RB - TR / 2, RA - TR / 2 + 0.0004, 0.0019, steel, ringB, RB + TR / 2 + 0.0009)
pin('Pin_C', 'X', RC - TR / 2, RB - TR / 2 + 0.0004, 0.0017, brass_c, ringC, RC + TR / 2 + 0.0009)
pin('Pin_D', 'Z', RD - TR / 2, RC - TR / 2 + 0.0004, 0.0015, blued, ringD, RD + TR / 2 + 0.0009)
pin('Pin_Core', 'X', 0.020, RD - TR / 2 + 0.0004, 0.0013, steel, core, 0.0234)

# engraved degree scale on ring A's front face (dark-filled ticks every 10 deg, long every 30 deg)
for k in range(36):
    a = 2 * math.pi * k / 36
    ln = 0.0026 if k % 3 == 0 else 0.0014
    t = L.box(f'Tick_{k}', 0.0007, 0.00025, ln, engr); t.parent = ringA
    rr = RA - TR / 2 + 0.0004 + ln / 2
    t.location = (rr * math.cos(a), -W / 2 - 0.00005, rr * math.sin(a)); t.rotation_euler = (0, -a + math.pi / 2, 0)
    t2 = t.copy(); bpy.context.scene.collection.objects.link(t2); t2.parent = ringA
    t2.location = (rr * math.cos(a), W / 2 + 0.00005, rr * math.sin(a))

# ---------------- animation ----------------
axes = [(ringA, 0), (ringB, 2), (ringC, 0), (ringD, 2)]
for f in range(1, F + 2):
    tau = tau_cont(f)
    for i, (ob, ax) in enumerate(axes):
        e = [0.0, 0.0, 0.0]; e[ax] = math.radians(angle(i, tau)); ob.rotation_euler = e
        ob.keyframe_insert('rotation_euler', frame=f)
    core.rotation_euler = (2 * math.pi * 2 * tau / F, 0, 0); core.keyframe_insert('rotation_euler', frame=f)
for ob in [o for o, _ in axes] + [core]:
    L.set_interp(ob, 'LINEAR')

# ---------------- events (sound) ----------------
events = []
def add(tau_frame, typ, inten, pan=0.0):
    f = (tau_frame - OFFSET) % F + 1
    events.append({'frame': float(f), 'type': typ, 'intensity': inten, 'pan': pan})
PAN = [0.0, -0.3, 0.3, -0.15]
for s, r, d, n in MOVES:
    add(s, f'swing_{r}', 0.45 if abs(d) < 360 else 0.6, PAN[r])
    add(s + n * 0.72, f'seat_{r}', 0.5, PAN[r])                   # pin detent as the ring seats
for lk in LOCKS:
    add(lk + 1, 'lock', 0.8)

# ---------------- light, camera ----------------
k = L.rig_theatre_spot(c, key_loc=(-0.42, -0.30, 0.62), energy=55.0, spot_deg=34, blend=0.5, bounce=0.5, rim=3.0,
                       exposure=-0.2, target=(0, 0, CZ), dark_world=0.004)
L.hdri(c, 'music_hall_01', strength=0.55, rot_deg=200)        # theatre_spot resets the world; restore the HDRI
L.camera(c, target=(0, 0, CZ - 0.020), az_deg=-90, el_deg=9, dist=0.53, lens=85, fstop=4.0)

L.finish(c, events, {'rings': 4, 'loop': 'integer full turns per ring, keyed every frame'})
