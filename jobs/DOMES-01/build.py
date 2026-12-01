"""DOMES-01 - Coral Dome Sheet & Pocket Roller (satisfy.exe factory job).

A polished brass roller rolls left to right on brass rails across a coral silicone sheet of 135 domes. Every dome it
crosses is pressed flat and snaps through with a soft suction pop, except 37 domes that slip into machined pockets
in the roller, so when it rolls away a raised bullseye (centre dome + two hexagonal rings) stands in a field of
inverted cups (payoff, held 1.2 s). Then the sheet relaxes: the cups spring back up in a ripple from the centre
outward, and the roller rolls in again from the left to press the first column on the loop point.
Deformation: one shape key per dome (up -> flat -> inverted), keyed every frame from analytic functions (T1).
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=7313)
rng = random.Random(41)

# ---------------- dimensions (metres) ----------------
P = 0.0190                       # dome pitch (hex grid)
DY = P * math.sqrt(3) / 2
RD, H_UP, H_INV = 0.0076, 0.0070, 0.0056     # dome radius, height up, depth inverted
T = 0.0075                       # sheet thickness (inverted cups stay inside it)
Z0 = 0.0                         # sheet bottom = tray top
ZS = Z0 + T                      # sheet top
R = 0.0300                       # roller radius (circumference 188 mm > the 162 mm dome sweep: pockets never overlap)
POCKET_R, POCKET_D = 0.0092, 0.0080
COLS, ROWS = range(-4, 5), range(-7, 8)

domes = []
for j in ROWS:
    for i in COLS:
        x = (i + 0.5 * (j & 1) - 0.25) * P
        y = j * DY
        q = i - (j - (j & 1)) // 2                  # odd-r offset -> axial
        dist = (abs(q) + abs(j) + abs(q + j)) // 2
        domes.append({'x': x, 'y': y, 'ring': dist, 'keep': dist in (0, 2, 4)})
assert sum(d['keep'] for d in domes) == 37

# ---------------- roller path (centre x per frame; periodic) ----------------
V = 0.0011                       # 1.1 mm/frame across the sheet: one snapping half-column every ~8.6 frames
X_START = -0.093                 # frame 1: already pressing the first column
G_EXIT, G_OUT, G_IN = 170, 200, 262
X_EXIT = X_START + V * (G_EXIT - 1)
X_FAR = 0.26

def roller_x(f):
    g = (f - 1) % F + 1
    if g <= G_EXIT:
        return X_START + V * (g - 1)
    if g <= G_OUT:                                   # rolls off the end of the sheet and away, speeding up
        u = (g - G_EXIT) / (G_OUT - G_EXIT); a = V * (G_OUT - G_EXIT)
        return X_EXIT + a * u + (X_FAR - X_EXIT - a) * u * u
    if g < G_IN:
        return X_FAR                                 # parked out of frame right (re-enters from the left)
    u = (g - G_IN) / (F + 1 - G_IN); b = V * (F + 1 - G_IN)
    return -X_FAR + (2 * (X_START + X_FAR) - b) * u + (b - (X_START + X_FAR)) * u * u   # rolls in, slowing to V

def roller_angle(f):
    """Rolling without slip about +y; continuous through the pass, reset while parked out of frame."""
    x = roller_x(f)
    return (x - X_START) / R

for f in range(1, F + 1):
    assert abs(roller_x(f + 1) - roller_x(f)) < 0.012 or (f + 1 - 1) % F + 1 == G_IN, f
assert abs(roller_x(1) - roller_x(F + 1)) < 1e-12

# ---------------- per-dome state v: 0 up, 0.5 flat, 1 inverted ----------------
RIPPLE_F0, RIPPLE_V = 224, 0.0036   # frame the centre relaxes, ripple speed (m/frame)
for d in domes:
    d['snap'] = 1 + (d['x'] - X_START) / V + rng.uniform(0.3, 1.6)      # frame the roller centre passes (+ a little hesitation)
    d['restore'] = RIPPLE_F0 + math.hypot(d['x'], d['y']) / RIPPLE_V + rng.uniform(0, 1.2)

def roller_gap(dx):
    """Height of the roller surface above the sheet top at horizontal offset dx from its centre."""
    return R - math.sqrt(R * R - dx * dx) if abs(dx) < R else 1.0

def dome_v(d, f):
    g = (f - 1) % F + 1
    dx = d['x'] - roller_x(f)
    if d['keep']:
        v = 0.0
        if abs(dx) < 0.012 and roller_x(f) < 0.2:      # sits in its pocket: the pocket rim just kisses the dome
            v = 0.06 * (1 - abs(dx) / 0.012) ** 2
        u = (g - d['restore'])                          # tiny sympathetic wobble as the ripple passes
        if 0 <= u < 10: v += -0.06 * math.sin(math.pi * u / 5) * math.exp(-u / 4)
        return v
    s = (g - d['snap']) % F                             # frames since snap
    r = (g - d['restore']) % F                          # frames since restore
    inverted = s < (d['restore'] - d['snap']) % F
    if inverted:
        v = 1.0
        if s < 2: v = 0.5 + 0.6 * (s / 2)              # snap-through
        elif s < 7: v = 1.0 + 0.10 * math.cos(math.pi * (s - 2) / 2.5) * math.exp(-(s - 2) / 2)  # overshoot, settle
        return v
    v = 0.0
    if r < 3: v = 1.0 - (r / 3) ** 1.5 * 1.12        # springs back up
    elif r < 9: v = -0.12 * math.cos(math.pi * (r - 3) / 3) * math.exp(-(r - 3) / 2.2)
    # pressed by the approaching roller (before the snap)
    gap = roller_gap(dx) if dx > -0.0005 else 1.0
    if gap < H_UP and roller_x(f) < 0.2:
        v = max(v, 0.5 * (1 - gap / H_UP))
    return v

for d in domes:
    assert abs(dome_v(d, 1) - dome_v(d, F + 1)) < 1e-9

# ---------------- materials ----------------
def mat_silicone():
    m, nt, b = L.nodes_mat('Silicone_Coral')
    nz = L.noise(nt, 90.0, 4.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.10); mx.inputs['A'].default_value = L.hex_lin('#E8735A')
    nt.links.new(nz.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.35
    L.sock(b, 'Subsurface Radius').default_value = (0.9, 0.35, 0.25)
    s = L.sock(b, 'Subsurface Scale');  s and setattr(s, 'default_value', 0.004)
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.42
    sh = L.sock(b, 'Sheen Weight', 'Sheen'); sh and setattr(sh, 'default_value', 0.15)
    return m

def mat_granite(name='Tray_Black_Granite'):
    m, nt, bs = L.nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 700.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = L.hex_lin('#08090A')
    cr.elements[1].position = 0.70; cr.elements[1].color = L.hex_lin('#1A1C1D')
    e = cr.elements.new(0.93); e.color = L.hex_lin('#323436')
    e = cr.elements.new(0.988); e.color = L.hex_lin('#7E7C78')
    nt.links.new(vo.outputs['Color'], ramp.inputs['Fac'])
    cl = L.noise(nt, 18.0, 4.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.35)
    nt.links.new(ramp.outputs['Color'], mx.inputs['A']); nt.links.new(cl.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.08; rr.inputs['To Max'].default_value = 0.18
    nt.links.new(vo.outputs['Distance'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], bs.inputs['Roughness'])
    L.sock(bs, 'Coat Weight', 'Clearcoat').default_value = 0.45
    return m

sil = mat_silicone()
brass = L.mat_metal('Roller_Brass', '#CFA960', rough=(0.12, 0.20), aniso=0.3, recess_hex='#5E4520')
rail_m = L.mat_metal('Rail_Brass', L.BRASS, rough=(0.20, 0.30), aniso=0.6)
steel = L.mat_metal('Axle_Steel', L.STEEL, rough=(0.14, 0.22), aniso=0.0, recess_hex='#3A3D42')
granite = mat_granite()

# ---------------- set ----------------
field = L.colour_field(c, '#1E4D3A', cam_az_deg=-90, dist=0.55, width=3.0, height=1.8, z0=-0.32, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15
TRAY = (0.46, 0.33, 0.045)
tray = L.box('Tray', *TRAY, granite, bevel=0.0018); tray.location = (0, 0, Z0 - TRAY[2] / 2)

# silicone sheet: rounded slab with one round hole per dome (each dome is its own shape-keyed shell)
SX, SY = 9 * P + 0.012, 15 * DY + 0.014
MARGIN_F = 0.012                 # extra front margin carrying the maker's mark
sheet = L.box('Silicone_Sheet', SX, SY + MARGIN_F, T, sil, bevel=0.0); sheet.location = (0, -MARGIN_F / 2, Z0 + T / 2)
bm = bmesh.new()
for d in domes:
    m = bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=RD, radius2=RD, depth=T * 3)
    bmesh.ops.translate(bm, verts=m['verts'], vec=(d['x'], d['y'], Z0 + T / 2))
cme = bpy.data.meshes.new('Hole_Cutters'); bm.to_mesh(cme); bm.free()
cutters = L.link('Hole_Cutters', cme)
bo = sheet.modifiers.new('holes', 'BOOLEAN'); bo.object = cutters; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
bpy.context.view_layer.objects.active = sheet
with bpy.context.temp_override(object=sheet, active_object=sheet):
    bpy.ops.object.modifier_apply(modifier='holes')
bpy.data.objects.remove(cutters); bpy.data.meshes.remove(cme)
bv = sheet.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0012; bv.segments = 3; bv.limit_method = 'ANGLE'
bv.harden_normals = False
# the sheet is flat: flat shading keeps the boolean's long triangles (holes, deboss) from smearing the shading
for poly in sheet.data.polygons: poly.use_smooth = False

def dome_mesh(name, rings=14, segs=48):
    """Polar disc shell; basis = dome up, shape key 'Inv' = dome inverted (value 0.5 = flat)."""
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
    # rim wall: continue the shell down the hole wall so no gap shows when the cup is inverted
    base = len(verts)
    for s in range(segs):
        a = 2 * math.pi * s / segs
        verts.append((RD * math.cos(a), RD * math.sin(a), -T))
    rb = 1 + (rings - 1) * segs
    for s in range(segs):
        t = (s + 1) % segs
        faces.append((rb + t, base + t, base + s, rb + s))
    me = L.mesh_from_arrays(name, verts, faces); L.smooth_mesh(me)
    return me, rings, segs

def prof(r):
    u = min(1.0, r / RD)
    return (1 - u ** 2.4) ** 0.62               # rounded bubble with a soft fillet at the rim

domes_obj = []
for n, d in enumerate(domes):
    me, rings, segs = dome_mesh(f'Dome_{n}')
    ob = L.link(f'Dome_{n}', me, sil); ob.location = (d['x'], d['y'], ZS)
    co = L.get_points(me)
    rim = np.hypot(co[:, 0], co[:, 1])
    up = co.copy(); top = co[:, 2] > -1e-9
    up[top, 2] = H_UP * np.array([prof(r) for r in rim[top]])
    L.set_points(me, up)
    ob.shape_key_add(name='Basis')
    k = ob.shape_key_add(name='Inv'); k.slider_min = -0.4; k.slider_max = 1.4
    inv = co.copy(); inv[top, 2] = -H_INV * np.array([prof(r) for r in rim[top]])
    # Inv is defined so that value 1 = inverted cup: basis + 1 * (inv - up)
    for i, p in enumerate(inv): k.data[i].co = p
    kb = me.shape_keys.key_blocks['Inv']
    for f in range(1, F + 2):
        kb.value = dome_v(d, f); kb.keyframe_insert('value', frame=f)
    for fc in me.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    domes_obj.append(ob)

# ---------------- roller with machined pockets ----------------
RL = SY + 2 * MARGIN_F + 0.010
def roller_mesh(na=420, ny=300):
    pk = [(d['x'] - X_START) / R for d in domes if d['keep']]
    py = [d['y'] for d in domes if d['keep']]
    verts, faces = [], []
    ys = np.linspace(-RL / 2, RL / 2, ny)
    for y in ys:
        for a in range(na):
            psi = 2 * math.pi * a / na
            depth = 0.0
            for th, yd in zip(pk, py):
                da = (psi - th + math.pi) % (2 * math.pi) - math.pi
                s2 = (R * da) ** 2 + (y - yd) ** 2
                if s2 < (POCKET_R + 0.0008) ** 2:
                    s = math.sqrt(s2)
                    dd = POCKET_D * math.sqrt(max(0.0, 1 - (s / POCKET_R) ** 2)) if s < POCKET_R else 0.0
                    dd = max(dd, 0.0007 * (1 - (s - POCKET_R) / 0.0008) if s >= POCKET_R else 0.0007)   # tiny chamfer
                    depth = max(depth, dd)
            r = R - depth
            verts.append((r * math.sin(psi), y, -r * math.cos(psi)))
    for j in range(ny - 1):
        for a in range(na):
            b = (a + 1) % na
            faces.append((j * na + a, j * na + b, (j + 1) * na + b, (j + 1) * na + a))
    me = L.mesh_from_arrays('Pocket_Roller', verts, faces); L.smooth_mesh(me)
    return me

roller_pivot = L.empty('Roller')
rol = L.link('Pocket_Roller', roller_mesh(), brass, parent=roller_pivot)
for sy in (-1, 1):
    cap = L.cyl(f'Roller_EndCap_{sy}', R - 0.0012, 0.004, 96, brass)
    cap.parent = roller_pivot; cap.rotation_euler = (math.radians(90), 0, 0); cap.location = (0, sy * (RL / 2 + 0.002), 0)
    hub = L.cyl(f'Roller_Hub_{sy}', 0.010, 0.006, 64, steel)
    hub.parent = roller_pivot; hub.rotation_euler = (math.radians(90), 0, 0); hub.location = (0, sy * (RL / 2 + 0.007), 0)
    ax = L.cyl(f'Axle_{sy}', 0.0055, 0.034, 48, steel)
    ax.parent = roller_pivot; ax.rotation_euler = (math.radians(90), 0, 0); ax.location = (0, sy * (RL / 2 + 0.025), 0)
    for k in range(6):                                # six hex socket screws on each end cap
        a = 2 * math.pi * k / 6
        sc = L.cyl(f'Cap_Screw_{sy}_{k}', 0.0016, 0.0012, 16, steel); sc.parent = roller_pivot
        sc.rotation_euler = (math.radians(90), 0, 0); sc.location = (0.019 * math.cos(a), sy * (RL / 2 + 0.0042), 0.019 * math.sin(a))
RAIL_Y = RL / 2 + 0.025
RAIL_TOP = ZS + R - 0.0055
for sy in (-1, 1):
    rail = L.box(f'Rail_{sy}', 0.90, 0.010, RAIL_TOP - Z0, rail_m, bevel=0.0012)
    rail.location = (0, sy * RAIL_Y, Z0 + (RAIL_TOP - Z0) / 2)

# maker's mark: debossed (moulded) into the sheet's front margin, 4.8 mm, refined serif; the cut's shadow carries it
L.engrave_brand(c, sheet, (SX / 2 - 0.038, -SY / 2 - MARGIN_F / 2 + 0.0030, ZS), (0, 0, 0), size=0.0060, depth=0.0007, style='deboss')
L.bake_transform(roller_pivot, lambda f: ((roller_x(f), 0.0, ZS + R), (0.0, roller_angle(f), 0.0), None), 1, F + 1)
for fc in L.fcurves(roller_pivot):                    # the jump while parked out of frame must not interpolate
    for kp in fc.keyframe_points:
        if int(round(kp.co[0])) == G_IN - 1: kp.interpolation = 'CONSTANT'

def loop_state(f):
    return [roller_x(f), math.cos(roller_angle(f)), math.sin(roller_angle(f))] + [dome_v(d, f) for d in domes]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events ----------------
events = []
for d in domes:
    pan = d['x'] / 0.09
    if not d['keep']:
        events.append({'frame': int(round(d['snap'])) % F or F, 'type': 'dome_pop', 'intensity': 0.55 + 0.1 * rng.random(), 'pan': pan})
        events.append({'frame': int(round(d['restore'])) % F or F, 'type': 'dome_spring', 'intensity': 0.5, 'pan': pan})
for f in range(1, G_EXIT, 10):
    events.append({'frame': f, 'type': 'roller_roll', 'intensity': 0.4, 'pan': roller_x(f) / 0.12})
events.append({'frame': 186, 'type': 'pattern_reveal', 'intensity': 0.8})
for f in range(G_IN + 8, F + 1, 10):
    events.append({'frame': f, 'type': 'roller_roll', 'intensity': 0.35, 'pan': roller_x(f) / 0.12})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
TGT = (0.0, 0.010, 0.006)
L.rig_window_bounce(c, window_energy=34.0, window_size=(0.5, 0.35), window_loc=(0.12, 0.50, 0.19), mullions=False, kelvin_key=5000,
                    exposure=-0.35, target=(0, 0, 0))
L._area('Fill_Front', 2.2, 0.45, L.kelvin(5600), (0.06, -0.55, 0.03), (0.0, -0.16, 0.0), size_y=0.12)   # lifts the tray front + rail mark out of black
L._area('Field_Light', 9.0, 0.9, L.kelvin(5200), (0.0, 0.22, -0.06), (0.0, 0.90, -0.30), size_y=0.5)   # faces away from the hero: lights only the green field
L._area('Rim_Warm', 2.5, 0.25, (1.0, 0.80, 0.62), (0.20, 0.42, 0.12), (0, 0, 0.0), size_y=0.10)
L.camera(c, target=TGT, az_deg=-90, el_deg=50, dist=0.47, lens=75, fstop=13.0)
bpy.data.objects['Focus'].location = (0.0, -0.025, ZS)   # focus a touch forward: the front rows and the mark stay crisp

L.finish(c, events, {'loop_max_error': err, 'motion': 'analytic shape keys per dome + rolling roller (keyframes)'})
