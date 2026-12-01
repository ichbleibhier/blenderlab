"""THREAD-01 - Gold Nuts on Lead Screws (satisfy.exe factory job).

A blued-steel magnet bar hangs at the top of frame holding five gold (TiN-coated steel) hex nuts. It releases them
one at a time: each nut drops onto its coarse six-start steel lead screw, spins down the thread (thread-locked:
rotation follows height exactly) and seats on a steel washer with a clunk. Each nut carries one engraved segment of
a wave on its two front flats; when the fifth nut seats, the five segments join into one continuous wave across the
row (payoff, held 1.7 s). The magnet then comes down through its bores onto the nuts and lifts all five, spinning
them back up the threads and up to its park height, where it releases the first nut again as the loop wraps.
Everything is rigid analytic motion (T1): per-frame keyframes, no physics, no handlers.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy
from mathutils import Vector

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=5151)

# ---------------- dimensions (metres) ----------------
PITCH_X = 0.040
XS = [(k - 2) * PITCH_X for k in range(5)]
BLOCK_TOP = 0.030
WASHER_T = 0.0018
SCREW_R, THREAD_D = 0.0100, 0.0016
SCREW_TOP = 0.190
LEAD, STARTS = 0.072, 6                        # high-lead (back-drivable) thread: nuts spin down under gravity
NUT_AF, NUT_T = 0.032, 0.016                  # across flats, thickness
NUT_R = NUT_AF / math.sqrt(3)                 # corner radius (18.5 mm < PITCH_X / 2: spinning nuts never touch)
Z_SEAT = BLOCK_TOP + WASHER_T + NUT_T / 2     # nut centre when seated
Z_TIP = SCREW_TOP + NUT_T / 2                 # nut centre when its bottom meets the screw tip
BAR_H = 0.024
Z_PARK = 0.225                                # nut centre while hanging under the parked magnet
DROP = 3                                      # free fall park -> tip: sqrt(2*0.027/9.81) = 0.074 s
LANDS = [1, 29, 57, 85, 113]                  # frame each nut lands on its screw tip
SPIN = 60                                     # frames to spin down (2.2 turns, 13 deg/frame)
SEATS = [l + SPIN for l in LANDS]             # last seat 173 -> payoff hold to 222
MAG_IN, MAG_TOUCH, LIFT0, LIFT1, MAG_PARK = 222, 238, 244, 282, 292

def ease_io(t): return L.ease_io(t)

def theta_of(z):
    """Thread lock: right-hand thread; angle 0 (a corner pointing at the camera) when seated."""
    return 2 * math.pi * (z - Z_SEAT) / LEAD

def lift_z(g):
    """Nut centre height while the magnet lifts all five (same for all)."""
    if g <= LIFT0: return Z_SEAT
    if g <= LIFT1:
        u = (g - LIFT0) / (LIFT1 - LIFT0)
        a, v = 0.25, 1.0 / (1.0 - 0.125)                   # ease in over the first quarter, then constant speed
        u = v * u * u / (2 * a) if u < a else v * a / 2 + v * (u - a)
        return Z_SEAT + (Z_TIP - Z_SEAT) * u
    if g <= MAG_PARK:
        u = (g - LIFT1) / (MAG_PARK - LIFT1)
        v0 = (Z_TIP - Z_SEAT) * (1.0 / 0.875) / (LIFT1 - LIFT0) * (MAG_PARK - LIFT1) / (Z_PARK - Z_TIP)   # match exit speed
        s = v0 * u + (3 - 2 * v0) * u * u + (v0 - 2) * u ** 3                             # Hermite: speed v0 -> 0
        return Z_TIP + (Z_PARK - Z_TIP) * s
    return Z_PARK

def nut_z(k, f):
    """Height of nut k at frame f (1..301), periodic with period F."""
    g = (f - 1) % F + 1
    if LIFT0 <= g <= MAG_PARK:
        return lift_z(g)
    u = (g - LANDS[k]) % F                                     # frames since landing (0..299)
    if u >= F - DROP:                                          # released by the magnet, falling to the tip
        s = (u - (F - DROP)) / DROP
        return Z_PARK - (Z_PARK - Z_TIP) * s * s
    if g > MAG_PARK or g < LANDS[k]:
        return Z_PARK                                          # hanging under the parked magnet
    if u <= SPIN:
        s = u / SPIN
        catch = min(1.0, u / 3.0)                              # threads catch over 3 frames
        z = Z_TIP - (Z_TIP - Z_SEAT) * s
        return z + 0.0006 * (1 - catch) * math.sin(math.pi * catch)
    if u <= SPIN + 6:                                          # seat bounce, decaying
        s = (u - SPIN) / 6.0
        return Z_SEAT + 0.0004 * math.sin(math.pi * s) * (1 - s)
    return Z_SEAT

def nut_theta(k, f):
    return theta_of(min(nut_z(k, f), Z_TIP))

def mag_bottom(f):
    g = (f - 1) % F + 1
    park = Z_PARK + NUT_T / 2
    touch = Z_SEAT + NUT_T / 2
    if g < MAG_IN or g > MAG_PARK: return park
    if g < MAG_TOUCH:
        s = ease_io((g - MAG_IN) / (MAG_TOUCH - MAG_IN))
        return park + (touch - park) * s
    if g <= LIFT0: return touch
    return lift_z(g) + NUT_T / 2

# sanity: periodic, nuts never below the washer, magnet always on top of the nuts it carries
for k in range(5):
    assert abs(nut_z(k, 1) - nut_z(k, F + 1)) < 1e-12
    for f in range(1, F + 2):
        assert nut_z(k, f) >= Z_SEAT - 1e-9
        assert mag_bottom(f) >= nut_z(k, f) + NUT_T / 2 - 1e-9, (k, f)
    for f in range(1, F + 1):
        assert abs(nut_z(k, f + 1) - nut_z(k, f)) < 0.06, (k, f)        # fastest: last free-fall frame (49 mm)

# ---------------- materials ----------------
gold = L.mat_metal('Nut_Gold_TiN', '#D9B160', rough=(0.10, 0.17), aniso=0.2, recess_hex='#6B5226')
steel = L.mat_metal('Screw_Steel', '#A4A9AF', rough=(0.22, 0.30), aniso=0.0, recess_hex='#3A3D42')
washer_m = L.mat_metal('Washer_Steel', '#C4C8CC', rough=(0.22, 0.30), aniso=0.6, recess_hex='#4A4D52')
groove_m = L.mat_simple('Etch_Groove', '#0B0805', 0.85, metal=0.0)
L.sock(groove_m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.08
def mat_granite(name='Plinth_Black_Granite'):
    """Polished black granite: dark grains with grey feldspar and sparse pale mica specks (Voronoi cells, ~1 mm),
    faint cloudy variation, high polish with slightly duller grains."""
    m, nt, bs = L.nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1100.0; vo.inputs['Randomness'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = L.hex_lin('#08090B')
    cr.elements[1].position = 0.72; cr.elements[1].color = L.hex_lin('#131417')
    e = cr.elements.new(0.95); e.color = L.hex_lin('#24252A')
    e = cr.elements.new(0.993); e.color = L.hex_lin('#6A6864')
    nt.links.new(vo.outputs['Color'], ramp.inputs['Fac'])
    cl = L.noise(nt, 18.0, 4.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.35)
    nt.links.new(ramp.outputs['Color'], mx.inputs['A']); nt.links.new(cl.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.07; rr.inputs['To Max'].default_value = 0.16
    nt.links.new(vo.outputs['Distance'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], bs.inputs['Roughness'])
    co = L.sock(bs, 'Coat Weight', 'Clearcoat'); co.default_value = 0.5
    return m
granite = mat_granite()
mag_m = L.mat_simple('Magnet_Blued_Steel', '#1B2230', 0.26, metal=0.9, noise_scale=300, var=0.18)
rod_m = L.mat_metal('Rod_Chrome', L.CHROME, rough=(0.05, 0.09), aniso=0.0, recess_hex='#5A5D62')
brass = L.mat_metal('Magnet_Caps_Brass', L.BRASS, rough=(0.18, 0.26))

# ---------------- set: deep-blue colour field + tall black granite plinth ----------------
field = L.colour_field(c, '#08244E', cam_az_deg=-90, dist=0.45, width=3.0, height=1.8, z0=-0.14, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15   # matte paper: no grey sheen
PL_W, PL_D, PL_B = 0.270, 0.110, -0.14
plinth = L.box('Plinth', PL_W, PL_D, BLOCK_TOP - PL_B, granite, bevel=0.0015)
plinth.location = (0, 0, (BLOCK_TOP + PL_B) / 2)
# maker's mark: gilt-engraved into the granite plinth's front face, bottom right (4.5 mm, refined serif, gold-leaf fill)
L.engrave_brand(c, plinth, (0.066, -PL_D / 2, 0.006), (math.radians(90), 0, 0), size=0.0045, depth=0.0004, style='gilt')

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
            d = abs(ph - 0.5) * 2.0
            r = SCREW_R - THREAD_D * L.smooth(0.42, 0.78, d)
            tip = (SCREW_TOP - z) / 0.0025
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

CORNER0 = -90.0   # a corner points at the camera (-y) at rotation 0

def nut_mesh():
    """Hex nut with a round bore and 30-degree chamfered top/bottom rims (the circular bearing face of a real nut)."""
    per, ri, ch = 10, SCREW_R + 0.0004, 0.0012
    outer = []
    for s in range(6):
        a0, a1 = math.radians(CORNER0 + 60 * s), math.radians(CORNER0 + 60 * (s + 1))
        p0 = (NUT_R * math.cos(a0), NUT_R * math.sin(a0)); p1 = (NUT_R * math.cos(a1), NUT_R * math.sin(a1))
        for t in range(per):
            u = t / per; outer.append((p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u))
    m = len(outer)
    rc = NUT_AF / 2 * 0.97                                   # chamfer circle
    def chamf(x, y):
        r = math.hypot(x, y)
        if r <= rc: return 0.0
        return min(ch, (r - rc) * math.tan(math.radians(30)))
    h = NUT_T / 2
    rings = []
    for z, sgn in ((-h, 1), (h, -1)):
        rings.append([(x, y, z + sgn * chamf(x, y)) for x, y in outer])
    mid = []
    for i in range(m):
        a = math.atan2(outer[i][1], outer[i][0]); mid.append((rc * math.cos(a), rc * math.sin(a)))
    inner = [(ri * math.cos(math.atan2(y, x)), ri * math.sin(math.atan2(y, x))) for x, y in outer]
    verts = rings[0] + rings[1] + [(x, y, -h) for x, y in mid] + [(x, y, h) for x, y in mid] + \
            [(x, y, -h) for x, y in inner] + [(x, y, h) for x, y in inner]
    OB, OT, MB, MT, IB, IT = 0, m, 2 * m, 3 * m, 4 * m, 5 * m
    faces = []
    for i in range(m):
        j = (i + 1) % m
        faces.append((OB + i, OB + j, OT + j, OT + i))      # outer wall
        faces.append((IB + j, IB + i, IT + i, IT + j))      # bore
        faces.append((OT + i, OT + j, MT + j, MT + i))      # top chamfer
        faces.append((MT + i, MT + j, IT + j, IT + i))      # top face
        faces.append((OB + j, OB + i, MB + i, MB + j))      # bottom chamfer
        faces.append((MB + j, MB + i, IB + i, IB + j))      # bottom face
    return L.mesh_from_arrays('Hex_Nut', verts, faces)

WAVE_A, WAVE_P, GROOVE_W = 0.0050, 3.0 * PITCH_X, 0.0030

def wave_z(xw):
    return WAVE_A * math.cos(2 * math.pi * xw / WAVE_P)

def groove_mesh(k):
    """Engraved wave segment on nut k's two front flats (nut-local coords, seated pose): the segments of all five
    nuts form one continuous wave across the row only when every nut is seated at rotation 0."""
    n = 60
    half = NUT_AF / 2 - 0.0009
    verts, faces = [], []
    for i in range(n + 1):
        x = -half + 2 * half * i / n
        y = -NUT_R + abs(x) / math.sqrt(3) - 0.00006         # just proud of the flat (engraving drawn as a dark inlay)
        zc = wave_z(XS[k] + x)
        verts += [(x, y, zc - GROOVE_W / 2), (x, y, zc + GROOVE_W / 2)]
    for i in range(n):
        a = 2 * i; faces.append((a, a + 2, a + 3, a + 1))
    return L.mesh_from_arrays(f'Wave_Groove_{k}', verts, faces)

smesh = screw_mesh()
nmesh = nut_mesh()
nuts = []
for k, x in enumerate(XS):
    s = L.link(f'Screw_{k}', smesh, steel); s.location = (x, 0, 0)
    w = L.cyl(f'Washer_{k}', 0.0170, WASHER_T, 64, washer_m); w.location = (x, 0, BLOCK_TOP + WASHER_T / 2)
    n = L.link(f'Nut_{k}', nmesh, gold)
    bv = n.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0005; bv.segments = 2; bv.limit_method = 'ANGLE'
    g = L.link(f'Groove_{k}', groove_mesh(k), groove_m, parent=n)
    nuts.append(n)

# ---------------- magnet: blued bar with five bores (screws pass through), brass caps, chrome lift rod ----------------
mag = L.empty('Magnet')
bar = L.box('Magnet_Bar', 0.214, 0.044, BAR_H, mag_m, bevel=0.0015); bar.parent = mag; bar.location = (0, 0, BAR_H / 2)
for k, x in enumerate(XS):
    cut = L.cyl(f'Magnet_Bore_{k}', SCREW_R + 0.0022, BAR_H * 3, 48, None); cut.location = (x, 0, 0)
    cut.hide_render = True; cut.display_type = 'WIRE'
    bo = bar.modifiers.new(f'bore_{k}', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    ring = L.cyl(f'Pole_Ring_{k}', SCREW_R + 0.0045, 0.0012, 48, brass); ring.parent = mag; ring.location = (x, 0, BAR_H + 0.0006)
    cutr = L.cyl(f'Pole_Ring_Bore_{k}', SCREW_R + 0.0022, 0.01, 48, None); cutr.location = (x, 0, BAR_H)
    cutr.hide_render = True; cutr.display_type = 'WIRE'; cutr.parent = mag
    bo2 = ring.modifiers.new('bore', 'BOOLEAN'); bo2.object = cutr; bo2.operation = 'DIFFERENCE'; bo2.solver = 'EXACT'
    cut.parent = mag
for sx in (-1, 1):
    cap = L.box(f'Magnet_Cap_{sx}', 0.010, 0.046, BAR_H + 0.002, brass, bevel=0.001); cap.parent = mag; cap.location = (sx * 0.112, 0, BAR_H / 2)
rod = L.cyl('Lift_Rod', 0.0055, 0.60, 48, rod_m); rod.parent = mag; rod.location = (0, 0, BAR_H + 0.30)
collar = L.cyl('Rod_Collar', 0.011, 0.012, 48, brass); collar.parent = mag; collar.location = (0, 0, BAR_H + 0.006)

# ---------------- animation (baked keyframes, frame 1..301) ----------------
for k, n in enumerate(nuts):
    L.bake_transform(n, lambda f, k=k: ((XS[k], 0.0, nut_z(k, f)), (0.0, 0.0, nut_theta(k, f)), None), 1, F + 1)
L.bake_transform(mag, lambda f: ((0.0, 0.0, mag_bottom(f)), None, None), 1, F + 1)

def loop_state(f):
    out = []
    for k in range(5):
        out += [nut_z(k, f), math.cos(nut_theta(k, f)), math.sin(nut_theta(k, f))]
    return out + [mag_bottom(f)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events (sound) ----------------
events = []
for k in range(5):
    pan = XS[k] / 0.10
    events.append({'frame': (LANDS[k] - DROP - 1) % F + 1, 'type': 'magnet_release', 'intensity': 0.5, 'pan': pan})
    events.append({'frame': LANDS[k], 'type': 'nut_land', 'intensity': 0.7, 'pan': pan})
    for j in range(2, SPIN - 4, 9):
        events.append({'frame': LANDS[k] + j, 'type': 'thread_run', 'intensity': 0.45, 'pan': pan})
    events.append({'frame': SEATS[k], 'type': 'nut_seat', 'intensity': 0.8 + 0.04 * k, 'pan': pan})
events.append({'frame': SEATS[4] + 4, 'type': 'wave_complete', 'intensity': 0.8})
events.append({'frame': MAG_TOUCH, 'type': 'magnet_contact', 'intensity': 0.9})
for f in range(LIFT0 + 2, LIFT1, 8):
    events.append({'frame': f, 'type': 'spin_up', 'intensity': 0.5})
events.append({'frame': LIFT1, 'type': 'thread_exit', 'intensity': 0.5})
events.append({'frame': MAG_PARK, 'type': 'magnet_park', 'intensity': 0.5})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
TGT = (0.0, 0.0, 0.128)
L.rig_softbox_strip(c, key_energy=9.0, key_size=(0.55, 0.40), key_loc=(-0.32, -0.34, 0.46), strip_energy=34.0,
                    strip_size=(0.60, 0.045), strip_loc=(0.0, -0.52, 0.06), kelvin_key=5200, exposure=-0.25, target=(0, 0, 0.06))
# the nuts sit corner-forward, so their two front flats face 30 deg either side of the camera axis: two low strips at
# azimuth -150 / -30 deg put a clean gold highlight band on every flat (and on the payoff wave).
for nm, az in (('Strip_Flat_L', -150.0), ('Strip_Flat_R', -30.0)):
    a = math.radians(az)
    L._area(nm, 12.0, 0.50, L.kelvin(5000), (0.42 * math.cos(a), 0.42 * math.sin(a), 0.075), (0, 0, 0.045), size_y=0.05)
L.hdri(c, 'studio_small_09', strength=0.18, rot_deg=40)   # scanned studio HDRI: real reflections in the gold and steel (camera sees the field)
L._area('Rim_Cool', 3.5, 0.30, (0.80, 0.88, 1.0), (0.18, 0.40, 0.30), (0, 0, 0.10), size_y=0.12)
L.camera(c, target=TGT, az_deg=-90, el_deg=13, dist=0.476, lens=70, fstop=7.1)
foc = bpy.data.objects['Focus']; foc.location = (0, -0.012, 0.11)

L.finish(c, events, {'loop_max_error': err, 'motion': 'thread-locked analytic keyframes (lead 36 mm, 6 starts)'})
