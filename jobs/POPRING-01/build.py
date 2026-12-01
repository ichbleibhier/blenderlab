"""POPRING-01 - Marigold Pop-It Turntable (satisfy.exe factory job).

A round marigold silicone pop-it (91 domes in five rings around a centre dome) sits on a walnut turntable. Five
small brass follower wheels hang from a brass bridge, one over each ring. The turntable makes one slow turn: each
wheel rides over its ring and presses every dome through with a soft suction pop, like a music box playing the
sheet, except where a wheel lifts over the domes of a three-arm spiral. When the turn ends the followers lift
and the raised pinwheel stands in a field of cups (payoff, held 1.4 s). Then the cups spring back up in a ripple
from the centre outward, the followers drop onto the sheet and the turntable starts its next turn (loop).
Deformation: one shape key per dome keyed every frame from analytic functions; rigid parts keyed (T1).
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=9127)
rng = random.Random(77)
TAU = 2 * math.pi

# ---------------- dimensions (metres) ----------------
RD, H_UP, H_INV = 0.0076, 0.0070, 0.0056
T = 0.0075                                  # sheet thickness
RS = 0.118                                  # sheet radius
RING = 0.019                                # ring spacing
TT_R, TT_H = 0.136, 0.018                   # walnut turntable
BEARING = 0.006                             # brass bearing ring under the turntable
Z_TT = BEARING + TT_H                       # turntable top (tray top = 0)
Z0, ZS = Z_TT, Z_TT + T                     # sheet bottom / top
RW, WW = 0.0095, 0.0060                     # follower wheel radius / width
PHI_P = math.pi / 2                         # followers sit at the back of the sheet (+y), away from the camera
LIFT_IDLE = 0.012

def wrap(a): return (a + math.pi) % TAU - math.pi

# domes: centre + rings 1..5 with 6k domes each (quarter-step offset so no dome rests under a follower)
domes = [{'r': 0.0, 'phi': 0.0, 'ring': 0}]
for k in range(1, 6):
    for i in range(6 * k):
        domes.append({'r': k * RING, 'phi': TAU * (i + 0.25) / (6 * k), 'ring': k})
# three-arm spiral (pinwheel): a dome is kept when it lies within ~14 mm of arc of one of three arms that twist
# 40 deg per ring outward
ARMS, TWIST, ARM_W = 3, math.radians(40), 0.014
for d in domes:
    d['keep'] = d['ring'] == 0 or min(abs(wrap(d['phi'] - (j * TAU / ARMS + TWIST * d['ring']))) * d['r'] for j in range(ARMS)) < ARM_W
NKEEP = sum(d['keep'] for d in domes)

# ---------------- turntable: one eased turn per loop (S0 .. S1), at rest otherwise ----------------
S0, S1 = -8, 186                            # frame window of the turn (S0 wraps to 292)
def turn_u(f):
    g = (f - 1) % F + 1
    u = ((g - S0) % F) / (S1 - S0)
    return min(u, 1.0)
def theta(f):
    u = turn_u(f)
    return TAU * (u - math.sin(TAU * u) / TAU * 0.55)        # gentle start/stop, never reverses
for f in range(1, F + 1):
    assert theta(f + 1) >= theta(f) - 1e-12 or turn_u(f + 1) < turn_u(f)

def follower_drop(f):
    """Idle lift of all followers: they rise after the turn and drop back onto the sheet just before the next."""
    g = (f - 1) % F + 1
    if 190 <= g < 200: return LIFT_IDLE * L.ease_io((g - 190) / 10)
    if 200 <= g < 284: return LIFT_IDLE
    if 284 <= g < 292: return LIFT_IDLE * (1 - L.ease_io((g - 284) / 8))
    return 0.0

def arc_to_follower(d, f):
    """Arc length (m) from dome d to its follower along the direction of travel (positive = still approaching)."""
    return d['r'] * wrap(PHI_P - (d['phi'] + theta(f)))

KEEP_CLEAR = RD + RW * 0.6 + 0.003
def follower_lift(k, f):
    lift = follower_drop(f)
    for d in domes:
        if d['ring'] == k and d['keep']:
            s = abs(arc_to_follower(d, f))
            if s < KEEP_CLEAR + 0.006:
                lift = max(lift, (H_UP + 0.0012) * (1 - L.ease_io((s - KEEP_CLEAR) / 0.006)) if s > KEEP_CLEAR else H_UP + 0.0012)
    return lift

def wheel_gap(dx, lift):
    return lift + (RW - math.sqrt(RW * RW - dx * dx) if abs(dx) < RW else 1.0)

# snap / restore frames per dome
RIPPLE_F0, RIPPLE_V = 232, 0.0040
for d in domes:
    d['snap'] = None
    if d['ring'] and not d['keep']:
        prev = arc_to_follower(d, S0 + 1)
        for f in range(S0 + 2, S1 + 1):
            cur = arc_to_follower(d, f)
            if prev > 0 >= cur and turn_u(f) < 1.0:
                d['snap'] = f - cur / (cur - prev) * 0 + rng.uniform(0.2, 1.2); break
            prev = cur
        assert d['snap'] is not None, d
    d['restore'] = RIPPLE_F0 + d['r'] / RIPPLE_V + rng.uniform(0, 1.0)

def dome_v(d, f):
    g = (f - 1) % F + 1
    if d['keep']:
        v = 0.0
        u = g - d['restore']
        if 0 <= u < 10: v = -0.06 * math.sin(math.pi * u / 5) * math.exp(-u / 4)
        return v
    s = (g - d['snap']) % F
    r = (g - d['restore']) % F
    if s < (d['restore'] - d['snap']) % F:
        if s < 2: return 0.5 + 0.6 * (s / 2)
        if s < 7: return 1.0 + 0.10 * math.cos(math.pi * (s - 2) / 2.5) * math.exp(-(s - 2) / 2)
        return 1.0
    v = 0.0
    if r < 3: v = 1.0 - (r / 3) ** 1.5 * 1.12
    elif r < 9: v = -0.12 * math.cos(math.pi * (r - 3) / 3) * math.exp(-(r - 3) / 2.2)
    a = arc_to_follower(d, f)
    if a > -0.0005 and turn_u(f) < 1.0:
        gap = wheel_gap(a, follower_lift(d['ring'], f))
        if gap < H_UP: v = max(v, 0.5 * (1 - gap / H_UP))
    return v

for d in domes:
    assert abs(dome_v(d, 1) - dome_v(d, F + 1)) < 1e-9

# ---------------- materials ----------------
def mat_silicone(hexc):
    m, nt, b = L.nodes_mat('Silicone_Marigold')
    nz = L.noise(nt, 90.0, 4.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.10); mx.inputs['A'].default_value = L.hex_lin(hexc)
    nt.links.new(nz.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.35
    L.sock(b, 'Subsurface Radius').default_value = (0.9, 0.55, 0.25)
    s = L.sock(b, 'Subsurface Scale'); s and setattr(s, 'default_value', 0.004)
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.42
    sh = L.sock(b, 'Sheen Weight', 'Sheen'); sh and setattr(sh, 'default_value', 0.15)
    return m

def mat_granite(name='Tray_Black_Granite'):
    m, nt, bs = L.nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1100.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = L.hex_lin('#08090A')
    cr.elements[1].position = 0.72; cr.elements[1].color = L.hex_lin('#131417')
    e = cr.elements.new(0.95); e.color = L.hex_lin('#24252A')
    e = cr.elements.new(0.993); e.color = L.hex_lin('#6A6864')
    nt.links.new(vo.outputs['Color'], ramp.inputs['Fac'])
    cl = L.noise(nt, 18.0, 4.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.35)
    nt.links.new(ramp.outputs['Color'], mx.inputs['A']); nt.links.new(cl.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.08; rr.inputs['To Max'].default_value = 0.18
    nt.links.new(vo.outputs['Distance'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], bs.inputs['Roughness'])
    L.sock(bs, 'Coat Weight', 'Clearcoat').default_value = 0.45
    return m

sil = mat_silicone('#F2A93B')
walnut = L.mat_pbr(c, 'Turntable_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Turntable_Walnut'), scale=5.0, normal=0.5,
                   tint=L.hex_lin('#B89A84'), rough_mul=1.8)
brass = L.mat_metal('Follower_Brass', '#CFA960', rough=(0.14, 0.22), aniso=0.3, recess_hex='#5E4520')
brass_dk = L.mat_metal('Bridge_Brass', L.BRASS, rough=(0.22, 0.32), aniso=0.6)
steel = L.mat_metal('Axle_Steel', L.STEEL, rough=(0.14, 0.22), aniso=0.0, recess_hex='#3A3D42')
granite = mat_granite()

# ---------------- set ----------------
field = L.colour_field(c, '#1E3F66', cam_az_deg=-90, dist=0.55, width=3.0, height=1.8, z0=-0.32, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15
TRAY = (0.46, 0.42, 0.045)
tray = L.box('Tray', *TRAY, granite, bevel=0.0018); tray.location = (0, 0.03, -TRAY[2] / 2)
bear = L.cyl('Bearing_Ring', 0.060, BEARING, 96, brass_dk); bear.location = (0, 0, BEARING / 2)

table = L.empty('Turntable')                                   # everything that turns is parented here
tt = L.cyl('Turntable_Walnut', TT_R, TT_H, 192, walnut, parent=table) if False else L.cyl('Turntable_Walnut', TT_R, TT_H, 192, walnut)
tt.parent = table; tt.location = (0, 0, BEARING + TT_H / 2)
bv = tt.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0015; bv.segments = 3; bv.limit_method = 'ANGLE'

# silicone disc with one hole per dome
import bmesh
sheet = L.cyl('Silicone_Sheet', RS, T, 192, sil, smooth=False); sheet.parent = table; sheet.location = (0, 0, Z0 + T / 2)
bm = bmesh.new()
for d in domes:
    m_ = bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=RD, radius2=RD, depth=T * 3)
    bmesh.ops.translate(bm, verts=m_['verts'], vec=(d['r'] * math.cos(d['phi']), d['r'] * math.sin(d['phi']), 0.0))
cme = bpy.data.meshes.new('Hole_Cutters'); bm.to_mesh(cme); bm.free()
cutters = L.link('Hole_Cutters', cme); cutters.location = sheet.location
bo = sheet.modifiers.new('holes', 'BOOLEAN'); bo.object = cutters; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
bpy.context.view_layer.objects.active = sheet
with bpy.context.temp_override(object=sheet, active_object=sheet):
    bpy.ops.object.modifier_apply(modifier='holes')
bpy.data.objects.remove(cutters); bpy.data.meshes.remove(cme)
for poly in sheet.data.polygons: poly.use_smooth = False
bvs = sheet.modifiers.new('bevel', 'BEVEL'); bvs.width = 0.0012; bvs.segments = 3; bvs.limit_method = 'ANGLE'
L.engrave_brand(c, sheet, (0.0, -0.1105, ZS), (0, 0, 0), size=0.0055, depth=0.0007, style='deboss', parent=table)

def dome_mesh(name, rings=14, segs=48):
    verts, faces = [(0.0, 0.0, 0.0)], []
    for k in range(1, rings + 1):
        r = RD * (k / rings) ** 0.85
        for s in range(segs):
            a = TAU * s / segs; verts.append((r * math.cos(a), r * math.sin(a), 0.0))
    for s in range(segs): faces.append((0, 1 + s, 1 + (s + 1) % segs))
    for k in range(1, rings):
        b0, b1 = 1 + (k - 1) * segs, 1 + k * segs
        for s in range(segs):
            t = (s + 1) % segs; faces.append((b0 + s, b1 + s, b1 + t, b0 + t))
    base = len(verts)
    for s in range(segs):
        a = TAU * s / segs; verts.append((RD * math.cos(a), RD * math.sin(a), -T))
    rb = 1 + (rings - 1) * segs
    for s in range(segs):
        t = (s + 1) % segs; faces.append((rb + t, base + t, base + s, rb + s))
    me = L.mesh_from_arrays(name, verts, faces); L.smooth_mesh(me)
    return me

def prof(r):
    u = min(1.0, r / RD)
    return (1 - u ** 2.4) ** 0.62

for n, d in enumerate(domes):
    me = dome_mesh(f'Dome_{n}')
    ob = L.link(f'Dome_{n}', me, sil, parent=table); ob.location = (d['r'] * math.cos(d['phi']), d['r'] * math.sin(d['phi']), ZS)
    co = L.get_points(me); rim = np.hypot(co[:, 0], co[:, 1]); top = co[:, 2] > -1e-9
    up = co.copy(); up[top, 2] = H_UP * np.array([prof(r) for r in rim[top]]); L.set_points(me, up)
    ob.shape_key_add(name='Basis')
    k = ob.shape_key_add(name='Inv'); k.slider_min = -0.4; k.slider_max = 1.4
    inv = co.copy(); inv[top, 2] = -H_INV * np.array([prof(r) for r in rim[top]])
    for i, p in enumerate(inv): k.data[i].co = p
    kb = me.shape_keys.key_blocks['Inv']
    for f in range(1, F + 2):
        kb.value = dome_v(d, f); kb.keyframe_insert('value', frame=f)
    for fc in me.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

L.bake_transform(table, lambda f: (None, (0.0, 0.0, theta(f)), None), 1, F + 1)
for fc in L.fcurves(table):                                    # the 360 -> 0 wrap happens at rest: no interpolation
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'
        if turn_u(int(round(kp.co[0])) + 1) < turn_u(int(round(kp.co[0]))): kp.interpolation = 'CONSTANT'

# ---------------- brass tonearm with five follower wheels ----------------
# The followers hang from a brass arm that pivots on a post behind the turntable, like a record player's tonearm:
# it swings in over the sheet for the turn and out to the side (off the sheet) for the payoff.
Z_BEAM = ZS + 0.062
POST_Y = 0.170
ARM_OUT = math.radians(50)
def arm_angle(f):
    g = (f - 1) % F + 1
    if 201 <= g < 219: return ARM_OUT * L.ease_io((g - 201) / 18)
    if 219 <= g < 262: return ARM_OUT
    if 262 <= g < 280: return ARM_OUT * (1 - L.ease_io((g - 262) / 18))
    return 0.0
post = L.cyl('Arm_Post', 0.008, Z_BEAM + 0.008, 64, brass_dk); post.location = (0, POST_Y, (Z_BEAM + 0.008) / 2)
foot = L.cyl('Arm_Foot', 0.020, 0.006, 64, brass_dk); foot.location = (0, POST_Y, 0.003)
pivot = L.cyl('Arm_Pivot_Cap', 0.011, 0.010, 64, brass); pivot.location = (0, POST_Y, Z_BEAM + 0.010)
arm = L.empty('Tonearm'); arm.location = (0, POST_Y, 0)
beam = L.box('Arm_Beam', 0.012, POST_Y - 0.004, 0.012, brass_dk, bevel=0.001); beam.parent = arm; beam.location = (0, -(POST_Y / 2 - 0.006), Z_BEAM)
followers = []
for k in range(1, 6):
    y = k * RING
    sleeve = L.cyl(f'Sleeve_{k}', 0.0045, 0.016, 48, brass_dk); sleeve.parent = arm; sleeve.location = (0, y - POST_Y, Z_BEAM - 0.012)
    fo = L.empty(f'Follower_{k}', parent=arm)
    rod = L.cyl(f'Plunger_{k}', 0.0022, 0.060, 32, steel); rod.parent = fo; rod.location = (0, 0, RW + 0.030)
    for sx in (-1, 1):
        prong = L.box(f'Fork_{k}_{sx}', 0.004, 0.0015, RW + 0.006, brass, bevel=0.0004)
        prong.parent = fo; prong.location = (0, sx * (WW / 2 + 0.0012), RW / 2 + 0.003)
    cap = L.box(f'Fork_Top_{k}', 0.006, WW + 0.0055, 0.003, brass, bevel=0.0004); cap.parent = fo; cap.location = (0, 0, RW + 0.0075)
    wh = L.cyl(f'Wheel_{k}', RW, WW, 64, brass)
    whp = L.empty(f'Wheel_Pivot_{k}', parent=fo)
    wh.parent = whp; wh.rotation_euler = (math.radians(90), 0, 0)
    L.bake_transform(fo, lambda f, k=k, y=y: ((0.0, y - POST_Y, ZS + RW + follower_lift(k, f)), None, None), 1, F + 1)
    L.bake_transform(whp, lambda f, k=k: (None, (0.0, k * RING * theta(f) / RW % TAU, 0.0), None), 1, F + 1)
    followers.append(fo)
for f in range(1, F + 1):
    assert arm_angle(f) == 0.0 or follower_drop(f) >= LIFT_IDLE - 1e-9, f      # the arm only swings with the wheels lifted
L.bake_transform(arm, lambda f: (None, (0.0, 0.0, arm_angle(f)), None), 1, F + 1)

def loop_state(f):
    return [math.cos(theta(f)), math.sin(theta(f)), arm_angle(f)] + [follower_lift(k, f) for k in range(1, 6)] + [dome_v(d, f) for d in domes]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events ----------------
events = []
for d in domes:
    pan = -math.cos(d['phi'] + 0.0) * 0.0
    if d['snap'] is not None:
        events.append({'frame': int(round(d['snap'])) % F or F, 'type': 'dome_pop', 'intensity': 0.5 + 0.08 * d['ring'] / 5 + 0.1 * rng.random(), 'pan': 0.15})
        events.append({'frame': int(round(d['restore'])) % F or F, 'type': 'dome_spring', 'intensity': 0.5, 'pan': 0.0})
events.append({'frame': 196, 'type': 'followers_lift', 'intensity': 0.5})
events.append({'frame': 199, 'type': 'spiral_reveal', 'intensity': 0.8})
events.append({'frame': 291, 'type': 'followers_drop', 'intensity': 0.5})
events.append({'frame': 217, 'type': 'arm_swing', 'intensity': 0.4})
events.append({'frame': 279, 'type': 'arm_swing', 'intensity': 0.4})
for f in range(1, S1 - 6, 16):
    events.append({'frame': f, 'type': 'turntable_hum', 'intensity': 0.35})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (DOMES-01 recipe: low back window, front fill, field-only light, warm rim) ----------------
L.rig_window_bounce(c, window_energy=26.0, window_size=(0.5, 0.30), window_loc=(0.12, 0.56, 0.12), mullions=False,
                    kelvin_key=5000, exposure=-0.45, target=(0, 0, 0))
L._area('Fill_Front', 2.2, 0.45, L.kelvin(5600), (0.06, -0.55, 0.05), (0.0, -0.12, 0.0), size_y=0.12)
L._area('Field_Light', 9.0, 0.9, L.kelvin(5200), (0.0, 0.25, -0.06), (0.0, 0.90, -0.30), size_y=0.5)
L._area('Rim_Warm', 2.5, 0.25, (1.0, 0.80, 0.62), (0.22, 0.42, 0.12), (0, 0, 0.0), size_y=0.10)
TGT = (0.0, 0.018, ZS)
L.camera(c, target=TGT, az_deg=-90, el_deg=58, dist=0.56, lens=75, fstop=13.0)
bpy.data.objects['Focus'].location = (0.0, -0.01, ZS)

L.finish(c, events, {'loop_max_error': err, 'kept_domes': NKEEP, 'domes': len(domes),
                     'motion': 'analytic shape keys per dome + keyed turntable and followers'})
print('KEEP', NKEEP, 'of', len(domes), flush=True)
