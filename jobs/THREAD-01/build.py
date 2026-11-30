"""THREAD-01 - Gold Nuts on Lead Screws (satisfy.exe factory job).

Five gold (TiN-coated steel) hex nuts drop one by one onto five coarse six-start steel lead screws, spin down the
threads under gravity (thread-locked: rotation follows height exactly) and seat on steel washers with a clunk.
When the last one seats, all five flats face the camera and their engraved lines join into one continuous line
that catches the strip light (payoff). A dark magnet bar comes down, and lifting it spins all five nuts back up
the threads together and out of frame (reset beat); the first nut is already falling again as the loop wraps.
Everything is rigid analytic motion (T1): per-frame keyframes, no physics, no handlers.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=5151)

# ---------------- dimensions (metres) ----------------
PITCH_X = 0.046
XS = [(k - 2) * PITCH_X for k in range(5)]
BLOCK_TOP = 0.030
WASHER_T = 0.0016
SCREW_R, THREAD_D = 0.0100, 0.0016
SCREW_TOP = 0.130
LEAD, STARTS = 0.036, 6
NUT_AF, NUT_T = 0.032, 0.016                  # across flats, thickness
NUT_R = NUT_AF / math.sqrt(3)                 # corner radius
Z_SEAT = BLOCK_TOP + WASHER_T + NUT_T / 2      # nut centre when seated
Z_TIP = SCREW_TOP + NUT_T / 2                  # nut centre when its bottom meets the screw tip
Z_PARK = 0.455                                 # above frame (held by the magnet)
LANDS = [1, 31, 61, 91, 121]                   # frame each nut lands on its screw tip
SPIN = 46                                      # frames to spin down (2.1 mm/frame, ~21 deg/frame: no strobing)
DROP = 8                                       # free-fall frames from park to tip
MAG_IN, MAG_TOUCH, LIFT0, LIFT1, MAG_OUT = 212, 230, 238, 284, 293

def ease_io(t): return L.ease_io(t)

def theta_of(z):
    """Thread lock: right-hand thread, angle 0 (a flat facing the camera) when seated."""
    return 2 * math.pi * (z - Z_SEAT) / LEAD

def lift_z(f):
    """Nut centre height while the magnet lifts (same for all five)."""
    if f < LIFT0: return Z_SEAT
    if f <= LIFT1:
        u = (f - LIFT0) / (LIFT1 - LIFT0)
        u = u - 0.08 * math.sin(math.pi * u) * (1 - u)        # gentle start, constant-feeling middle
        return Z_SEAT + (Z_TIP - Z_SEAT) * u
    u = min(1.0, (f - LIFT1) / (MAG_OUT - LIFT1))
    return Z_TIP + (Z_PARK - Z_TIP) * (u * u)                  # off the thread: accelerates up out of frame

def nut_z(k, f):
    """Height of nut k at frame f (1..301), periodic with period F."""
    g = (f - 1) % F + 1
    if g >= LIFT0 and g < MAG_OUT + 1:
        return lift_z(g)
    if g >= MAG_OUT:
        return Z_PARK
    u = (g - LANDS[k]) % F                                     # frames since landing (0..299)
    if u >= F - DROP:                                          # falling from the magnet to the tip
        s = (u - (F - DROP)) / DROP
        return Z_PARK - (Z_PARK - Z_TIP) * s * s
    if u <= SPIN:
        s = u / SPIN
        s = s + 0.06 * (1 - s) * s * (s - 0.5) * 0               # constant speed after the catch
        catch = min(1.0, u / 3.0)                               # threads catch over 3 frames
        z = Z_TIP - (Z_TIP - Z_SEAT) * s
        return z + 0.0006 * (1 - catch) * math.sin(math.pi * catch)
    if u <= SPIN + 6:                                          # seat bounce, decaying
        s = (u - SPIN) / 6.0
        return Z_SEAT + 0.0004 * math.sin(math.pi * s) * (1 - s)
    if g < LANDS[k]:                                           # still parked (lifted last loop, not yet dropped)
        return Z_PARK
    return Z_SEAT

def mag_z(f):
    """Magnet bar bottom face height."""
    g = (f - 1) % F + 1
    top_contact = Z_SEAT + NUT_T / 2
    if g < MAG_IN or g >= MAG_OUT: return Z_PARK + NUT_T / 2
    if g < MAG_TOUCH:
        s = ease_io((g - MAG_IN) / (MAG_TOUCH - MAG_IN)); s = 1 - (1 - s) ** 1.4
        return Z_PARK + NUT_T / 2 + (top_contact - Z_PARK - NUT_T / 2) * s
    if g < LIFT0: return top_contact
    return lift_z(g) + NUT_T / 2

# sanity: periodic, no tunnelling into the washer, parked nuts only out of frame
for k in range(5):
    assert abs(nut_z(k, 1) - nut_z(k, F + 1)) < 1e-12
    for f in range(1, F + 2):
        assert nut_z(k, f) >= Z_SEAT - 1e-9

# ---------------- materials ----------------
gold = L.mat_metal('Nut_Gold_TiN', '#D9B160', rough=(0.10, 0.17), aniso=0.2, recess_hex='#6B5226')
steel = L.mat_metal('Screw_Steel', '#B9BEC4', rough=(0.16, 0.24), aniso=0.0, recess_hex='#3A3D42')
washer_m = L.mat_metal('Washer_Steel', '#C4C8CC', rough=(0.22, 0.30), aniso=0.6, recess_hex='#4A4D52')
groove_m = L.mat_simple('Etch_Groove', '#1A140C', 0.55, metal=0.3)
granite = L.mat_simple('Plinth_Black_Granite', '#17181B', 0.22, noise_scale=420, bump_s=0.05, var=0.35, coat=0.3)
mag_m = L.mat_simple('Magnet_Blued_Steel', '#22262E', 0.32, metal=0.85, noise_scale=300, var=0.15)
brass = L.mat_metal('Magnet_Caps_Brass', L.BRASS)
mark_m = L.mat_simple('Etch_Mark', '#9C9284', 0.5, metal=0.2)

# ---------------- set: deep-blue colour field + black granite plinth ----------------
L.colour_field(c, '#1E3A5F', cam_az_deg=-90, dist=0.42, width=2.2, height=1.2, z0=0.0, curve_r=0.30, wash=7.0)
plinth = L.box('Plinth', 0.262, 0.070, BLOCK_TOP, granite, bevel=0.0012); plinth.location = (0, 0, BLOCK_TOP / 2)
mark = L.text('Etch_Brand', 'satisfy.exe', 0.0042, 0.0002, mark_m)
mark.rotation_euler = (math.radians(90), 0, 0); mark.location = (0.098, -0.0351, 0.0085)

# ---------------- lead screw mesh (shared) ----------------
def screw_mesh():
    seg, step = 96, 0.00025
    z0 = BLOCK_TOP - 0.004
    zs = np.arange(z0, SCREW_TOP + 1e-9, step)
    verts, faces = [], []
    for z in zs:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ph = ((z / LEAD - a / (2 * math.pi)) * STARTS) % 1.0
            d = abs(ph - 0.5) * 2.0                              # 0 at the crest centre, 1 at the root
            r = SCREW_R - THREAD_D * L.smooth(0.42, 0.78, d)
            tip = (SCREW_TOP - z) / 0.0025                       # 2.5 mm chamfer at the tip
            if tip < 1.0: r = min(r, SCREW_R - THREAD_D - 0.0008 + (THREAD_D + 0.0008) * max(tip, 0.0) ** 0.7)
            verts.append((r * math.cos(a), r * math.sin(a), z))
    n = len(zs)
    for j in range(n - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    verts.append((0, 0, SCREW_TOP)); ci = len(verts) - 1
    top = (n - 1) * seg
    for i in range(seg):
        faces.append((top + i, top + (i + 1) % seg, ci))
    me = L.mesh_from_arrays('Lead_Screw', verts, faces); L.smooth_mesh(me)
    return me

def nut_mesh():
    """Hex nut with a round bore, 8 samples per hex side so the bevel and shading stay clean."""
    per, ri = 8, SCREW_R + 0.0004
    outer = []
    for s in range(6):
        a0, a1 = math.radians(60 * s), math.radians(60 * (s + 1))
        p0 = (NUT_R * math.cos(a0), NUT_R * math.sin(a0)); p1 = (NUT_R * math.cos(a1), NUT_R * math.sin(a1))
        for t in range(per):
            u = t / per; outer.append((p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u))
    m = len(outer)
    inner = []
    for i in range(m):
        a = math.atan2(outer[i][1], outer[i][0]); inner.append((ri * math.cos(a), ri * math.sin(a)))
    h = NUT_T / 2
    verts = [(x, y, -h) for x, y in outer] + [(x, y, h) for x, y in outer] + [(x, y, -h) for x, y in inner] + [(x, y, h) for x, y in inner]
    OB, OT, IB, IT = 0, m, 2 * m, 3 * m
    faces = []
    for i in range(m):
        j = (i + 1) % m
        faces.append((OB + i, OB + j, OT + j, OT + i))      # outer wall
        faces.append((IB + j, IB + i, IT + i, IT + j))      # bore
        faces.append((OT + i, OT + j, IT + j, IT + i))      # top face
        faces.append((OB + j, OB + i, IB + i, IB + j))      # bottom face
    me = L.mesh_from_arrays('Hex_Nut', verts, faces)
    return me

smesh = screw_mesh()
nmesh = nut_mesh()
nuts = []
for k, x in enumerate(XS):
    s = L.link(f'Screw_{k}', smesh, steel); s.location = (x, 0, 0)
    w = L.cyl(f'Washer_{k}', 0.0175, WASHER_T, 64, washer_m); w.location = (x, 0, BLOCK_TOP + WASHER_T / 2)
    hole = L.cyl(f'Washer_Bore_{k}', SCREW_R + 0.0006, WASHER_T + 0.0002, 48, steel); hole.location = w.location
    n = L.link(f'Nut_{k}', nmesh, gold)
    bv = n.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0007; bv.segments = 3; bv.limit_method = 'ANGLE'
    # engraved alignment line on the camera-facing flat (y = -AF/2)
    g = L.box(f'Groove_{k}', 0.0150, 0.0003, 0.0009, groove_m); g.parent = n; g.location = (0, -NUT_AF / 2 - 0.00005, 0.0)
    nuts.append(n)

# magnet bar with brass caps
mag = L.empty('Magnet')
bar = L.box('Magnet_Bar', 0.240, 0.040, 0.022, mag_m, bevel=0.0015); bar.parent = mag; bar.location = (0, 0, 0.011)
for sx in (-1, 1):
    cap = L.box(f'Magnet_Cap_{sx}', 0.010, 0.042, 0.024, brass, bevel=0.001); cap.parent = mag; cap.location = (sx * 0.125, 0, 0.011)

# ---------------- animation (baked keyframes, frame 1..301) ----------------
for k, n in enumerate(nuts):
    L.bake_transform(n, lambda f, k=k: ((XS[k], 0.0, nut_z(k, f)), (0.0, 0.0, theta_of(min(nut_z(k, f), Z_TIP))), None), 1, F + 1)
L.bake_transform(mag, lambda f: ((0.0, 0.0, mag_z(f)), None, None), 1, F + 1)

def loop_state(f):
    out = []
    for k in range(5):
        z = nut_z(k, f); out += [z, theta_of(min(z, Z_TIP)) % (2 * math.pi)]
    return out + [mag_z(f)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events (sound) ----------------
events = []
for k in range(5):
    for lf in (LANDS[k], LANDS[k] + F):
        if lf <= F:
            events.append({'frame': lf, 'type': 'nut_land', 'intensity': 0.7, 'pan': XS[k] / 0.12})
            events.append({'frame': lf + 2, 'type': 'nut_spin', 'intensity': 0.5, 'pan': XS[k] / 0.12})
            events.append({'frame': lf + SPIN, 'type': 'nut_seat', 'intensity': 0.8 + 0.04 * k, 'pan': XS[k] / 0.12})
            events.append({'frame': lf + SPIN + 3, 'type': 'seat_settle', 'intensity': 0.4, 'pan': XS[k] / 0.12})
events.append({'frame': LANDS[4] + SPIN + 5, 'type': 'line_align', 'intensity': 0.7})
events.append({'frame': MAG_TOUCH, 'type': 'magnet_contact', 'intensity': 0.9})
for f in range(LIFT0, LIFT1, 12):
    events.append({'frame': f, 'type': 'spin_up', 'intensity': 0.6})
events.append({'frame': LIFT1, 'type': 'thread_exit', 'intensity': 0.5})

# ---------------- light & camera ----------------
TGT = (0.0, 0.0, 0.082)
L.rig_softbox_strip(c, key_energy=30.0, key_size=(0.55, 0.40), key_loc=(-0.30, -0.32, 0.42), strip_energy=40.0,
                    strip_size=(0.60, 0.04), strip_loc=(0.0, -0.50, 0.035), kelvin_key=5200, exposure=-0.2, target=TGT)
L.camera(c, target=TGT, az_deg=-90, el_deg=11, dist=0.50, lens=70, fstop=7.1)

L.finish(c, events, {'loop_max_error': err, 'motion': 'thread-locked analytic keyframes (lead 36 mm, 6 starts)'})
