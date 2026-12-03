"""POPFLIP-01 - Rainbow Pop-It Flip (satisfy.exe factory job).

A rainbow silicone pop-it (7 colour columns x 6 rows) sits in a thin walnut frame, pinned at its middle between two
walnut rails like a rotisserie. A walnut rolling pin rides along the rails and rolls across the sheet, pressing
every row through with a soft pop (one chord per row, a note climbing per row). It parks past the far end, the frame
flips over on its pins and lands with a soft wooden thunk: the far side is a fresh sheet of raised domes (a real
pop-it is the same on both sides). The pin rolls back, pops every row again, and the frame flips once more: the
sheet is exactly where it started. The membrane is mirror-symmetric about the sheet's mid-plane, so two flips and
two passes are an exact loop that the viewer sees happen, with nothing hidden. Shape key per dome keyed every
frame (DOMES-01 engine); pin and frame keyed. T1.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=8121)
rng = random.Random(31)

P = 0.0225                                    # dome pitch
RD = 0.0082                                   # dome (hole) radius
T = 0.0078                                    # sheet thickness
H = 0.0068                                    # dome height above the sheet face
HM = T / 2 + H                                # membrane apex above the mid-plane (same both ways: symmetric)
NC, NR = 7, 6
COLS = ['#D9434A', '#EC8436', '#EFC443', '#58AE5E', '#34A3B4', '#4777CF', '#8A5EC2']   # one colour per column
COLX = [(i - 3) * P for i in range(NC)]
ROWY = [(j - 2.5) * P for j in range(NR)]
BW = 0.012                                    # walnut frame border
SX, SY = NC * P + 0.014, NR * P + 0.014
FX, FY = SX + 2 * BW, SY + 2 * BW             # frame outer size
BASE_T = 0.015
ZP = BASE_T + FY / 2 + 0.014                  # pivot height: the frame clears the base when it flips
TOP = ZP + T / 2                              # sheet top face (rails are flush with it)
R = 0.016                                     # rolling pin radius
Y_PARK = FY / 2 + R + 0.014                   # parked clear of the flipping frame
RAIL_IN, RAIL_W = FX / 2 + 0.004, 0.026

# ---------------- timeline (frames, cyclic) ----------------
A0, A1 = 290, 370          # pass A: pin rolls near -> far (wraps past 300)
FL1 = (78, 114)            # flip 1 (pin parked far)
B0, B1 = 140, 220          # pass B: pin rolls far -> near
FL2 = (228, 264)           # flip 2 (pin parked near)

def cyc(f): return (f - 1) % F + 1

# travel profile: quick between the park and the sheet, slow and even over the domes (one row every ~8 frames)
_ys = np.linspace(-Y_PARK, Y_PARK, 4001)
_v = np.where(np.abs(_ys) < 0.072, 1.0, 2.9)
_v = np.convolve(_v, np.ones(161) / 161, mode='same'); _v[:80] = 2.9; _v[-80:] = 2.9
_v *= np.clip((Y_PARK - np.abs(_ys)) / 0.022, 0.12, 1.0) ** 0.7          # eases off the stop pegs
_t = np.concatenate([[0.0], np.cumsum(0.5 * (1 / _v[1:] + 1 / _v[:-1]) * np.diff(_ys))]); _t /= _t[-1]
def travel(u):
    return float(np.interp(min(max(u, 0.0), 1.0), _t, _ys))

def pin_y(f):
    g = cyc(f)
    ga = g if g >= A0 else g + F
    if A0 <= ga <= A1: return travel((ga - A0) / (A1 - A0))
    if B0 <= g <= B1: return -travel((g - B0) / (B1 - B0))
    if A1 - F < g < B0: return Y_PARK
    return -Y_PARK

def flip_angle(f):
    """Frame rotation about +X through the pivot; 0 -> pi -> 2pi, with a small landing bounce on the stop."""
    g = cyc(f)
    def one(a, b, base):
        if g < a: return None
        if g <= b: return base + math.pi * L.ease_io((g - a) / (b - a)) ** 1.15
        u = g - b
        if u < 12: return base + math.pi - 0.035 * math.sin(math.pi * u / 6) * math.exp(-u / 4)
        return base + math.pi
    a2 = one(*FL2, math.pi)
    if a2 is not None: return a2
    a1 = one(*FL1, 0.0)
    if a1 is not None: return a1
    return 0.0

def world_y(y_local, f):
    """Where a dome row sits in world y (the flip about X mirrors y when upside down)."""
    return y_local * math.cos(flip_angle(f))

def press_depth(dy):
    """How far the pin's underside reaches below a dome apex at horizontal offset dy (0..1 of H)."""
    if abs(dy) >= R: return 0.0
    return max(0.0, min(1.0, (H - (R - math.sqrt(R * R - dy * dy))) / H))

def crossing(y_local, a, b, sign):
    """First frame in [a, b) at which the pin centre passes the dome (world)."""
    for g in range(a, b):
        f = (g - 1) % F + 1
        if sign * (pin_y(f) - world_y(y_local, f)) >= 0: return g
    raise AssertionError('no crossing')

domes = []
for j in range(NR):
    for i in range(NC):
        d = {'i': i, 'j': j, 'x': COLX[i], 'y': ROWY[j]}
        d['tA'] = crossing(d['y'], A0, A1 + 1, +1)                 # may be > F (wraps)
        d['tB'] = crossing(d['y'], B0, B1 + 1, -1)
        domes.append(d)

def snap(u, frm, to):
    """Value u frames after the snap-through from 'frm' to 'to', with a small rubbery overshoot."""
    if u < 1: return frm + (to - frm) * 0.85
    if u < 2: return to + (to - frm) * 0.08
    if u < 9: return to + (to - frm) * 0.08 * math.cos(math.pi * (u - 2) / 2.5) * math.exp(-(u - 2) / 2)
    return to

def dome_value(d, f):
    """Shape-key value: 0 = membrane bulging to local +Z, 1 = to local -Z (0.5 = flat). One cycle on pass A's axis."""
    g = cyc(f)
    gA = g if g >= A0 else g + F
    tA, tB = d['tA'], d['tB'] + F
    pd = press_depth(pin_y(f) - world_y(d['y'], f)) ** 1.3
    if gA < tA: return 0.5 * pd                                   # pin rolling onto it: squashed toward flat
    if gA < tA + 12: return snap(gA - tA, 0.5, 1.0)                # snaps through
    if gA < tB: return 1.0 - 0.5 * pd                             # flipped over: the pin squashes the other side
    if gA < tB + 12: return snap(gA - tB, 0.5, 0.0)
    return 0.0

for d in domes:
    assert d['tA'] + 12 < d['tB'] + F and d['tB'] + 12 < A0 + F - 40
    assert abs(dome_value(d, 1) - dome_value(d, F + 1)) < 1e-9

# ---------------- materials ----------------
def mat_silicone(name, hexc):
    m, nt, b = L.nodes_mat(name)
    nz = L.noise(nt, 90.0, 4.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.08); mx.inputs['A'].default_value = L.hex_lin(hexc)
    nt.links.new(nz.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.46
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.30
    L.sock(b, 'Subsurface Radius').default_value = (0.8, 0.45, 0.30)
    s = L.sock(b, 'Subsurface Scale');  s and setattr(s, 'default_value', 0.003)
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.40
    sh = L.sock(b, 'Sheen Weight', 'Sheen'); sh and setattr(sh, 'default_value', 0.12)
    return m

def mat_rainbow_sheet():
    """The flat sheet: colour by object-space X in seven constant bands (it flips about X, so the bands never move)."""
    m, nt, b = L.nodes_mat('Silicone_Rainbow_Sheet')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -SX / 2; mr.inputs['From Max'].default_value = SX / 2
    nt.links.new(sep.outputs['X'], mr.inputs['Value'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    edges = [0.0] + [(0.007 + (i + 0.5) * P) / SX for i in range(NC - 1)]
    cr.elements[0].position = 0.0; cr.elements[0].color = L.hex_lin(COLS[0])
    cr.elements[1].position = edges[1]; cr.elements[1].color = L.hex_lin(COLS[1])
    for i in range(2, NC):
        e = cr.elements.new(edges[i]); e.color = L.hex_lin(COLS[i])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    nz = L.noise(nt, 90.0, 4.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.08)
    nt.links.new(ramp.outputs['Color'], mx.inputs['A']); nt.links.new(nz.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.46
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.30
    L.sock(b, 'Subsurface Radius').default_value = (0.8, 0.45, 0.30)
    s = L.sock(b, 'Subsurface Scale');  s and setattr(s, 'default_value', 0.003)
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.40
    return m

def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])

sil = [mat_silicone(f'Silicone_{i}', h) for i, h in enumerate(COLS)]
sheet_m = mat_rainbow_sheet()
walnut = L.mat_pbr(c, 'Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Walnut'), scale=4.0, normal=0.7,
                   tint=L.hex_lin('#2E1C11'), rough_mul=1.1)
pin_wood = L.mat_pbr(c, 'Pin_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Pin_Walnut'), scale=3.0, normal=0.4,
                     tint=L.hex_lin('#6A4A36'), rough_mul=1.2)
brass = L.mat_metal('Pin_Brass', '#C9A055', rough=(0.28, 0.38), aniso=0.3, recess_hex='#5E4520')

# ---------------- set (SANDTABLE-01 desk and light: lighting 9/10) ----------------
field = L.colour_field(c, '#123A40', cam_az_deg=-90, dist=0.70, width=3.0, height=1.8, z0=-0.32, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15
leather = L.mat_pbr(c, 'Desk_Leather_Teal', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather_Teal', '#1F5A63', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
recolour(leather, '#072429', keep=0.25)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06
desk = L.box('Desk_Top', 1.6, 1.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.30, -0.015)

# one solid walnut block: the frame is pinned across a deep well cut into it, the pin rolls on its top
BX, BY = FX + 2 * 0.034, 2 * Y_PARK + 0.074
base = L.box('Walnut_Block', BX, BY, TOP, walnut, bevel=0.0025)
base.location = (0, 0, TOP / 2)
WX, WY = FX + 0.006, FY + 0.008                                    # the frame's sweep (radius FY/2) fits inside
well = L.box('Well_Cut', WX, WY, 2 * (TOP - (ZP - FY / 2 - 0.008)), None)
well.location = (0, 0, TOP)
bo = base.modifiers.new('well', 'BOOLEAN'); bo.object = well; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
with bpy.context.temp_override(object=base, active_object=base):
    bpy.ops.object.modifier_apply(modifier='well')
bpy.data.objects.remove(well)
for poly in base.data.polygons: poly.use_smooth = False
felt_m = L.mat_simple('Well_Felt', '#1B1A1F', 0.95, noise_scale=1500, bump_s=0.3, var=0.2)
floor = L.box('Well_Felt_Floor', WX - 0.001, WY - 0.001, 0.002, felt_m); floor.location = (0, 0, ZP - FY / 2 - 0.008 + 0.001)
for sx in (-1, 1):
    for sy in (-1, 1):
        st = L.cyl(f'Pin_Stop_{sx}_{sy}', 0.0032, 0.007, 24, brass)            # brass stop pegs the pin parks against
        st.location = (sx * (WX / 2 + 0.017), sy * (Y_PARK + R + 0.005), TOP + 0.0035)
L.engrave_brand(c, base, (0.020, -BY / 2 + 0.0110, TOP), (0, 0, 0), size=0.0060, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))     # pale holly inlay set flush into the top's front margin

# ---------------- the flipping frame + sheet ----------------
flip = L.empty('Flipper'); flip.location = (0, 0, ZP)
frame_o = L.box('Frame_Walnut', FX, FY, T, walnut, bevel=0.0012)
cut = L.box('Frame_Cut', SX, SY, T * 3, None)
bo = frame_o.modifiers.new('win', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
with bpy.context.temp_override(object=frame_o, active_object=frame_o):
    bpy.ops.object.modifier_apply(modifier='win')
bpy.data.objects.remove(cut)
frame_o.parent = flip
for sx in (-1, 1):
    pv = L.cyl(f'Pivot_Pin_{sx}', 0.0028, 0.014, 24, brass); pv.rotation_euler = (0, math.radians(90), 0)
    pv.parent = flip; pv.location = (sx * (FX / 2 + 0.004), 0, 0)

sheet = L.box('Silicone_Sheet', SX, SY, T, sheet_m, bevel=0.0)
bm = bmesh.new()
for d in domes:
    m_ = bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=RD, radius2=RD, depth=T * 3)
    bmesh.ops.translate(bm, verts=m_['verts'], vec=(d['x'], d['y'], 0))
cme = bpy.data.meshes.new('Hole_Cutters'); bm.to_mesh(cme); bm.free()
cutters = L.link('Hole_Cutters', cme)
bo = sheet.modifiers.new('holes', 'BOOLEAN'); bo.object = cutters; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
with bpy.context.temp_override(object=sheet, active_object=sheet):
    bpy.ops.object.modifier_apply(modifier='holes')
bpy.data.objects.remove(cutters); bpy.data.meshes.remove(cme)
for poly in sheet.data.polygons: poly.use_smooth = False
bvs = sheet.modifiers.new('bevel', 'BEVEL'); bvs.width = 0.0010; bvs.segments = 3; bvs.limit_method = 'ANGLE'
sheet.parent = flip

def prof(r):
    u = min(1.0, r / RD)
    return (1 - u ** 2.4) ** 0.62

def membrane(name, rings=14, segs=48):
    verts, faces = [(0.0, 0.0, 0.0)], []
    for k in range(1, rings + 1):
        r = RD * (k / rings) ** 0.85
        for s in range(segs):
            a = 2 * math.pi * s / segs
            verts.append((r * math.cos(a), r * math.sin(a), 0.0))
    for s in range(segs):
        faces.append((0, 1 + s, 1 + (s + 1) % segs))
    for k in range(1, rings):
        b0, b1 = 1 + (k - 1) * segs, 1 + k * segs
        for s in range(segs):
            t = (s + 1) % segs
            faces.append((b0 + s, b1 + s, b1 + t, b0 + t))
    me = L.mesh_from_arrays(name, verts, faces); L.smooth_mesh(me)
    return me

for n, d in enumerate(domes):
    me = membrane(f'Dome_{n}')
    ob = L.link(f'Dome_{n}', me, sil[d['i']]); ob.parent = flip; ob.location = (d['x'], d['y'], 0)
    co = L.get_points(me); r_ = np.hypot(co[:, 0], co[:, 1]); pr = np.array([prof(r) for r in r_])
    up = co.copy(); up[:, 2] = HM * pr
    L.set_points(me, up)
    ob.shape_key_add(name='Basis')
    k = ob.shape_key_add(name='Inv'); k.slider_min = -0.4; k.slider_max = 1.4
    inv = co.copy(); inv[:, 2] = -HM * pr                        # exact mirror: flipped + inverted == upright + raised
    for i, p in enumerate(inv): k.data[i].co = p
    kb = me.shape_keys.key_blocks['Inv']
    for f in range(1, F + 2):
        kb.value = dome_value(d, f); kb.keyframe_insert('value', frame=f)
    for fc in me.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    so = ob.modifiers.new('wall', 'SOLIDIFY'); so.thickness = 0.0011; so.offset = 0.0

L.bake_transform(flip, lambda f: (None, (flip_angle(f), 0.0, 0.0), None), 1, F + 1)

# ---------------- the rolling pin ----------------
pin = L.empty('Rolling_Pin')
body = L.cyl('Pin_Body', R, BX - 0.010, 96, pin_wood); body.rotation_euler = (0, math.radians(90), 0); body.parent = pin
bvp = body.modifiers.new('bevel', 'BEVEL'); bvp.width = 0.0025; bvp.segments = 4; bvp.limit_method = 'ANGLE'
for sx in (-1, 1):
    ring = L.cyl(f'Pin_Ferrule_{sx}', R * 0.62, 0.006, 64, brass); ring.rotation_euler = (0, math.radians(90), 0)
    ring.parent = pin; ring.location = (sx * (BX / 2 - 0.002), 0, 0)
    hdl = L.cyl(f'Pin_Handle_{sx}', R * 0.55, 0.050, 64, pin_wood, r2=R * 0.45); hdl.rotation_euler = (0, math.radians(90 * sx), 0)
    hdl.parent = pin; hdl.location = (sx * (BX / 2 + 0.026), 0, 0)
L.bake_transform(pin, lambda f: ((0.0, pin_y(f), TOP + R), (-(pin_y(f) + Y_PARK) / R, 0.0, 0.0), None), 1, F + 1)

def loop_state(f):
    a = flip_angle(f)
    return [pin_y(f), math.sin(a), math.cos(a)] + [dome_value(d, f) for d in domes]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events ----------------
events = []
for d in domes:
    pan = d['x'] / (3 * P) * 0.6
    for t in (d['tA'], d['tB']):
        fr = (t - 1) % F + 1
        events.append({'frame': fr, 'type': 'dome_pop', 'intensity': 0.6, 'pan': pan})
for j in range(NR):                       # one soft tuned note per row, climbing as the pin travels
    dj = [d for d in domes if d['j'] == j][0]
    for t, step in ((dj['tA'], j), (dj['tB'], NR - 1 - j)):
        events.append({'frame': (t - 1) % F + 1, 'type': 'row_note', 'intensity': 0.55, 'pan': 0.0, 'pitch': 2 ** ([0, 2, 4, 7, 9, 12][step] / 12)})
for a in (A0, B0):
    for k in range(0, A1 - A0, 8):
        fr = (a + k - 1) % F + 1
        events.append({'frame': fr, 'type': 'pin_roll', 'intensity': 0.5, 'pan': 0.0})
for (a, b), land in ((FL1, 'flip_land'), (FL2, 'reset_land')):
    for k, du in enumerate((2, 13, 22)):                                         # the whole swing is heard, not just its start
        events.append({'frame': a + du, 'type': 'flip_swing', 'intensity': 0.45 + 0.1 * k})
    events.append({'frame': b, 'type': land, 'intensity': 0.7})
events.append({'frame': FL1[1] + 4, 'type': 'fresh_chime', 'intensity': 0.6})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (SANDTABLE-01 recipe) ----------------
L.rig_window_bounce(c, window_energy=95.0, window_size=(0.6, 0.30), window_loc=(-0.35, 1.05, 0.30), mullions=False,
                    kelvin_key=4800, exposure=1.05, target=(0, 0, ZP))
L._area('Fill_Front', 1.8, 0.45, L.kelvin(5600), (0.06, -0.55, 0.16), (0.0, -0.12, ZP), size_y=0.12)
L._area('Field_Light', 0.35, 0.9, L.kelvin(5200), (0.0, 0.40, 0.04), (0.0, 1.00, -0.30), size_y=0.5)
L._area('Key_Soft_Front', 1.6, 0.40, L.kelvin(5200), (0.0, -0.30, 0.60), (0.0, 0.0, TOP), size_y=0.30)   # soft top-front key: lifts the silicone out of its own dome shadows
bpy.data.objects['Key_Soft_Front'].visible_glossy = False
L._area('Rim_Warm', 2.5, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.24), (0, 0, ZP), size_y=0.10)
L.camera(c, target=(0.0, -0.004, TOP), az_deg=-90, el_deg=72, dist=0.50, lens=75, fstop=16.0)
bpy.data.objects['Focus'].location = (0.0, -0.045, TOP)

L.finish(c, events, {'loop_max_error': err, 'motion': 'shape key per dome + keyed flip frame and rolling pin'})
