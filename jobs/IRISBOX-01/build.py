"""IRISBOX-01 - Walnut Iris Box (satisfy.exe factory job).

A round oiled-walnut box with a brass lever on its rim. Its lid is a mechanical iris: eight thin maple blades under a
walnut top ring. The lever swings, the drive ring turns, and the blades swirl back into the rim - the aperture opens
from a pinpoint to the full 80 mm and shows what the box keeps: a struck brass medallion with a rose, a ring and a
beaded rim (payoff, held 1.3 s). Then the lever swings back and the blades swirl shut over it (visible reset); twice per loop.
The video opens with the iris half open, swirling.

Each blade is a disc of radius RB whose centre rides a circle of radius D(phi) at angle a_i + SWIRL*phi; the aperture
radius is D - RB. Each blade is tilted along its direction of travel (leading edge up), so every blade lies over the
next one wherever they overlap - the way real iris leaves stack. Rigid keyframes only. T1. 10 s.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, bmesh, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=5353)
NB = 8
R_OPEN = 0.040                              # aperture when fully open (= top ring inner radius)
RB = 0.024                                  # blade disc radius
D_CLOSED, D_OPEN = 0.020, RB + R_OPEN + 0.0015          # closed: every blade covers the centre (4 mm overlap)
SWIRL = math.radians(70)                    # blades sweep round as they open
TILT = math.radians(3.2)
BOX_R, BOX_H = 0.098, 0.050
Z_TOP = BOX_H

# ---------------- timing (program frames) ----------------
HP = 150                                    # two full open/close cycles per loop
OPEN0, OPEN1 = 0, 46
HOLD1 = OPEN1 + 40                          # payoff hold 1.3 s
CLOSE1 = HOLD1 + 50
OFF = 23                                    # frame 1 = half open, swirling
def g_of(f): return (f - 1 + OFF) % HP
def open_k(f):
    g = g_of(f)
    if g < OPEN1: u = g / OPEN1; return u * u * (3 - 2 * u)
    if g < HOLD1: return 1.0
    if g < CLOSE1: u = (g - HOLD1) / (CLOSE1 - HOLD1); return 1 - u * u * (3 - 2 * u)
    return 0.0
def blade_pose(i, k):
    D = D_CLOSED + (D_OPEN - D_CLOSED) * k
    a = 2 * math.pi * i / NB + SWIRL * k
    return D * math.cos(a), D * math.sin(a), a
def loop_state(f): return [open_k(f)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
# closed: the centre is covered by every blade; open: the aperture is at least R_OPEN
assert D_CLOSED < RB and D_OPEN - RB >= R_OPEN - 1e-9
assert D_OPEN + RB <= BOX_R - 0.008, 'open blades must stay inside the box walls'
# closed: no gap anywhere inside the aperture (sampled)
for rr in [R_OPEN * q / 20 for q in range(21)]:
    for aa in [2 * math.pi * q / 64 for q in range(64)]:
        px, py = rr * math.cos(aa), rr * math.sin(aa)
        assert any(math.hypot(px - D_CLOSED * math.cos(2 * math.pi * i / NB), py - D_CLOSED * math.sin(2 * math.pi * i / NB)) < RB for i in range(NB)), (rr, aa)

# ---------------- materials ----------------
walnut = L.mat_pbr(c, 'Box_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Box_Walnut'), scale=4.0, normal=0.5,
                   tint=L.hex_lin('#3A2418'), rough_mul=1.15)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
maple = L.mat_pbr(c, 'Blade_Maple', 'white_maple_veneer', lambda: L.mat_simple('Blade_Maple', '#E3CFA8', 0.5), scale=6.0, normal=0.4,
                  tint=L.hex_lin('#EAD5B2'))
brass = L.mat_metal('Iris_Brass', '#C9A055', rough=(0.20, 0.30), aniso=0.0, recess_hex='#5E4520')
felt_m = L.mat_simple('Box_Felt', '#151417', 0.97, noise_scale=1500, bump_s=0.35, var=0.18)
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
def ring(name, r_in, r_out, h, mat, z, segs=160, smooth=True):
    verts, faces = [], []
    for s in range(segs):
        a = 2 * math.pi * s / segs; ca, sa = math.cos(a), math.sin(a)
        verts += [(r_in * ca, r_in * sa, 0), (r_out * ca, r_out * sa, 0), (r_out * ca, r_out * sa, h), (r_in * ca, r_in * sa, h)]
    for s in range(segs):
        a0, b0 = 4 * s, 4 * ((s + 1) % segs)
        faces += [(a0 + 3, a0 + 2, b0 + 2, b0 + 3), (a0, b0, b0 + 1, a0 + 1), (a0 + 1, b0 + 1, b0 + 2, a0 + 2), (a0, a0 + 3, b0 + 3, b0)]
    me = L.mesh_from_arrays(name, verts, faces)
    if smooth: L.smooth_mesh(me)
    ob = L.link(name, me, mat); ob.location = (0, 0, z)
    bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0012; bv.segments = 3; bv.limit_method = 'ANGLE'
    return ob
body = ring('Box_Body', BOX_R - 0.008, BOX_R, BOX_H - 0.012, walnut, 0.0)
floor = L.cyl('Box_Floor', BOX_R - 0.007, 0.010, 128, walnut); floor.location = (0, 0, 0.005)
bed = L.cyl('Box_Felt_Bed', BOX_R - 0.009, 0.002, 128, felt_m); bed.location = (0, 0, 0.011)
# the medallion: struck brass with the crest in relief (displaced grid)
def crest(x, y):
    r = math.hypot(x, y); a = math.atan2(y, x); v = 0.0
    if 0.0255 < r < 0.0285: v = 1.0
    n = 32; ab = round(a / (2 * math.pi / n)) * 2 * math.pi / n
    if math.hypot(x - 0.0310 * math.cos(ab), y - 0.0310 * math.sin(ab)) < 0.0013: v = 1.0
    pr = 0.0190 * abs(math.cos(3 * a)) ** 0.55
    if 0.0036 < r < pr: v = max(v, 0.85 * (1 - (r / max(pr, 1e-6)) ** 6))
    if r < 0.0032: v = 1.0
    for k in range(6):
        aa = math.radians(30 + 60 * k)
        if math.hypot(x - 0.0215 * math.cos(aa), y - 0.0215 * math.sin(aa)) < 0.0024: v = max(v, 0.7)
    return v
MED_R = 0.0345; RES = 150
verts = []; faces = []
for j in range(RES):
    for i in range(RES):
        x = -MED_R + 2 * MED_R * i / (RES - 1); y = -MED_R + 2 * MED_R * j / (RES - 1)
        rr = math.hypot(x, y)
        if rr > MED_R:
            s_ = MED_R / rr; x, y = x * s_, y * s_
        z = 0.0009 * crest(x, y) - 0.0015 * max(0.0, (rr - (MED_R - 0.002)) / 0.002) ** 2 * (rr <= MED_R)
        verts.append((x, y, z))
for j in range(RES - 1):
    for i in range(RES - 1):
        a = j * RES + i; faces.append((a, a + 1, a + RES + 1, a + RES))
me = L.mesh_from_arrays('Medallion', verts, faces); L.smooth_mesh(me)
med_brass = L.mat_metal('Medallion_Brass_Satin', '#D2AA5E', rough=(0.42, 0.55), aniso=0.0, recess_hex='#6A4E22')
med = L.link('Medallion', me, med_brass); med.location = (0, 0, BOX_H - 0.0185)
plinth = L.cyl('Medallion_Plinth', MED_R + 0.004, BOX_H - 0.0185 - 0.012, 96, walnut); plinth.location = (0, 0, 0.012 + (BOX_H - 0.0185 - 0.012) / 2)
so = med.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.003; so.offset = -1
# blades: discs, tilted along their direction of travel; centres ride a circle (the drive ring's pins)
Z_BL = BOX_H - 0.0145                      # tilted blades stay under the top ring (lowest point of the ring: BOX_H - 0.0095)
blades = []
for i in range(NB):
    piv = L.empty(f'Blade_Pivot_{i}')
    b = L.cyl(f'Blade_{i}', RB, 0.0012, 96, maple); b.parent = piv
    tilt = L.empty(f'Blade_Tilt_{i}'); tilt.parent = piv; b.parent = tilt
    tilt.rotation_euler = (TILT, 0, 0)                        # about the blade's radial (local x) axis: leading edge (+y local) up
    def tf(f, i=i):
        x, y, a = blade_pose(i, open_k(f))
        return ((x, y, Z_BL), (0, 0, a), None)
    L.bake_transform(piv, tf, 1, F + 1)
    blades.append(piv)
top = ring('Top_Ring', R_OPEN, BOX_R, 0.010, walnut, BOX_H - 0.010 + 0.0005, segs=256, smooth=False)   # flat: the inlay boolean leaves clean normals
inlay = ring('Top_Ring_Brass_Inlay', R_OPEN + 0.003, R_OPEN + 0.0045, 0.0004, brass, BOX_H + 0.0005 - 0.0002)
L.engrave_brand(c, top, (0.0, -(R_OPEN + BOX_R) / 2 - 0.004, BOX_H + 0.0005), (0, 0, 0), size=0.0052, depth=0.0004, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))
# the lever on the rim: swings 40 degrees as the iris opens
lev = L.empty('Lever'); lev.location = (BOX_R + 0.001, 0.0, BOX_H - 0.016)
arm = L.box('Lever_Arm', 0.034, 0.006, 0.004, brass, bevel=0.001); arm.parent = lev; arm.location = (0.016, 0, 0)
knob = L.sphere('Lever_Knob', 0.0055, walnut, seg=24, rings=12); knob.parent = lev; knob.location = (0.034, 0, 0)
slot = L.box('Lever_Slot', 0.006, 0.050, 0.008, L.mat_simple('Slot_Dark', '#0B0908', 0.9)); slot.location = (BOX_R - 0.0015, 0.0, BOX_H - 0.016)
slot.rotation_euler = (0, 0, 0)
L.bake_transform(lev, lambda f: ((BOX_R * math.cos(math.radians(-25) + math.radians(40) * open_k(f)) * 1.0,
                                  BOX_R * math.sin(math.radians(-25) + math.radians(40) * open_k(f)), BOX_H - 0.016),
                                 (0, 0, math.radians(-25) + math.radians(40) * open_k(f)), None), 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
events = []
for h0 in (0, HP):
    for g in range(OPEN0 + 2, OPEN1, 8):
        events.append({'frame': fr(h0 + g), 'type': 'blade_slide', 'intensity': 0.4})
    events.append({'frame': fr(h0 + OPEN1), 'type': 'iris_stop', 'intensity': 0.55})
    events.append({'frame': fr(h0 + OPEN1 + 6), 'type': 'reveal_chime', 'intensity': 0.7})
    for g in range(HOLD1 + 2, CLOSE1, 8):
        events.append({'frame': fr(h0 + g), 'type': 'blade_close', 'intensity': 0.35})
    events.append({'frame': fr(h0 + CLOSE1), 'type': 'iris_shut', 'intensity': 0.55})
    events.append({'frame': fr(h0 + HP - 3), 'type': 'lever_tick', 'intensity': 0.4})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(1.1, 0.55), window_loc=(-0.64, 1.92, 0.37), mullions=False,
                    kelvin_key=4800, exposure=0.5, target=(0, 0, BOX_H))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 1.8, 0.40, L.kelvin(5200), (0.0, -0.30, 0.55), (0.0, 0.0, BOX_H), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = True
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.25), (0, 0, BOX_H), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
L._area('Display_Light', 4.5, 0.16, L.kelvin(4600), (0.0, -0.05, BOX_H + 0.30), (0.0, 0.0, BOX_H - 0.02), size_y=0.16)   # a soft display light over the box
bpy.data.objects['Display_Light'].visible_glossy = True
L.camera(c, target=(0.0, -0.008, BOX_H - 0.010), az_deg=-90, el_deg=62, dist=0.36, lens=60, fstop=16.0)
bpy.data.objects['Focus'].location = (0.0, 0.0, BOX_H - 0.012)

L.finish(c, events, {'loop_max_error': err, 'motion': 'mechanical iris: 8 tilted disc blades on a swirling carrier, lever on the rim'})
