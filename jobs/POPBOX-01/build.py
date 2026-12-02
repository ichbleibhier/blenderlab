"""POPBOX-01 - Pop-It Music Box (satisfy.exe factory job).

A coral silicone pop-it (7 x 7 domes) lies on a black granite tray. A brass carriage with seven felt-tipped
hammers steps down the sheet row by row, like the comb of a music box reading its drum: on each row the hammers
strike left to right in a quick arpeggio, each column its own pentatonic note, and every struck dome snaps through
with a soft pop. After seven rows the carriage glides back off the sheet and the cups form a heart (payoff, held
1.5 s). Then the cups spring back up in a ripple from the centre, climbing a scale, and the carriage glides in to
the first row again. Shape key per dome keyed every frame (DOMES-01 engine); carriage and hammers keyed. T1.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=7707)
rng = random.Random(23)

P = 0.0225                                    # dome pitch (square grid)
RD, H_UP, H_INV = 0.0082, 0.0074, 0.0058
T = 0.0078
Z0, ZS = 0.0, 0.0078
NC = NR = 7
HEART = ["..XX.XX..",][0]
PATTERN = [".XX.XX.",
           "XXXXXXX",
           "XXXXXXX",
           "XXXXXXX",
           ".XXXXX.",
           "..XXX..",
           "...X..."]
NOTES = [0, 2, 4, 7, 9, 12, 14]               # semitones above C5 per column (C D E G A C D)
COLX = [(i - 3) * P for i in range(NC)]
ROWY = [(3 - j) * P for j in range(NR)]       # row 0 is the far row

ROW0, ROW_F = 8, 22                           # carriage reaches row j at ROW0 + ROW_F*j
STRIKE0, STRIKE_DT = 1, 3                     # arpeggio: column i strikes at arrive + 1 + 3i (never machine-gun fast)
PARK_Y = ROWY[0] + 0.050                      # parked behind the far row (off the sheet)
OUT0, OUT1 = ROW0 + ROW_F * NR - 4, ROW0 + ROW_F * NR + 14     # glide back after the last row (reveal)
IN0 = 250                                     # slow glide in to row 0 (wraps past frame 300)

domes = []
for j in range(NR):
    for i in range(NC):
        domes.append({'i': i, 'j': j, 'x': COLX[i], 'y': ROWY[j], 'keep': PATTERN[j][i] == '.'})
for d in domes:
    d['strike'] = None if d['keep'] else ROW0 + ROW_F * d['j'] + STRIKE0 + STRIKE_DT * d['i']
    d['restore'] = 212 + math.hypot(d['x'], d['y']) / 0.0026 + rng.uniform(0, 1.0)   # unhurried ripple (no machine-gun pops)

def carriage_y(f):
    g = (f - 1) % F + 1
    if g >= IN0 or g < ROW0:                                      # glide in from the park to row 0
        t = (g - IN0) % F; tot = (ROW0 - IN0) % F
        return PARK_Y + (ROWY[0] - PARK_Y) * L.ease_io(t / tot)
    if g < OUT0:
        j = min(int((g - ROW0) // ROW_F), NR - 1)
        u = (g - ROW0) - ROW_F * j
        y = ROWY[j]
        if j < NR - 1 and u >= ROW_F - 5:                        # step to the next row
            y = ROWY[j] + (ROWY[j + 1] - ROWY[j]) * L.ease_io((u - (ROW_F - 5)) / 5)
        return y
    if g < OUT1:
        return ROWY[-1] + (PARK_Y - ROWY[-1]) * L.ease_io((g - OUT0) / (OUT1 - OUT0))
    return PARK_Y

HAM_UP = 0.010                                                   # felt tip clearance above a dome top
def hammer_drop(d_strike, g):
    """Felt-tip height above the sheet top for a hammer that strikes at frame d_strike."""
    if d_strike is None: return H_UP + HAM_UP
    u = (g - d_strike) % F
    if u < 3: return H_UP + HAM_UP - (H_UP + HAM_UP + 0.0005) * L.ease_io(u / 3) ** 1.5      # down
    if u < 4: return -0.0005
    if u < 9: return -0.0005 + (H_UP + HAM_UP + 0.0005) * L.ease_io((u - 4) / 5)             # up
    return H_UP + HAM_UP

def hammer_z(i, f):
    g = (f - 1) % F + 1
    for j in range(NR):
        s = ROW0 + ROW_F * j + STRIKE0 + STRIKE_DT * i
        if PATTERN[j][i] == 'X' and -1 <= g - s < 10:
            return ZS + hammer_drop(s, g)
    return ZS + H_UP + HAM_UP

def dome_v(d, f):
    g = (f - 1) % F + 1
    if d['keep']:
        u = g - d['restore']
        return -0.06 * math.sin(math.pi * u / 5) * math.exp(-u / 4) if 0 <= u < 10 else 0.0
    s = (g - d['strike']) % F
    r = (g - d['restore']) % F
    if s < (d['restore'] - d['strike']) % F:
        if s < 2: return 0.25 + 0.35 * s                         # pressed flat by the felt, snaps through
        if s < 3: return 1.08
        if s < 8: return 1.0 + 0.08 * math.cos(math.pi * (s - 3) / 2.5) * math.exp(-(s - 3) / 2)
        return 1.0
    if r < 3: return 1.0 - (r / 3) ** 1.5 * 1.12
    if r < 9: return -0.12 * math.cos(math.pi * (r - 3) / 3) * math.exp(-(r - 3) / 2.2)
    # the felt tip arriving just before the snap
    u = (g - d['strike']) % F
    if u >= F - 2: return 0.12 * (u - (F - 3))
    return 0.0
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
brass = L.mat_metal('Carriage_Brass', '#CFA960', rough=(0.12, 0.20), aniso=0.3, recess_hex='#5E4520')
rail_m = L.mat_metal('Rail_Brass', L.BRASS, rough=(0.20, 0.30), aniso=0.6)
steel = L.mat_metal('Axle_Steel', L.STEEL, rough=(0.14, 0.22), aniso=0.0, recess_hex='#3A3D42')
granite = mat_granite()


sil = mat_silicone()
brass = L.mat_metal('Carriage_Brass', '#CFA960', rough=(0.12, 0.20), aniso=0.3, recess_hex='#5E4520')
rail_m = L.mat_metal('Rail_Brass', L.BRASS, rough=(0.20, 0.30), aniso=0.6)
steel = L.mat_metal('Rod_Steel', L.STEEL, rough=(0.14, 0.22), aniso=0.0, recess_hex='#3A3D42')
felt = L.mat_simple('Hammer_Felt', '#3A2E2A', 0.95, noise_scale=1200, bump_s=0.4, var=0.25)
granite = mat_granite()

# ---------------- set (DOMES-01: black granite tray, deep green field) ----------------
field = L.colour_field(c, '#1E4D3A', cam_az_deg=-90, dist=0.55, width=3.0, height=1.8, z0=-0.32, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15
TRAY = (0.40, 0.29, 0.045)
tray = L.box('Tray', *TRAY, granite, bevel=0.0018); tray.location = (0, -0.005, Z0 - TRAY[2] / 2)

SX, SY = NC * P + 0.014, NR * P + 0.014
MARGIN_F = 0.012
sheet = L.box('Silicone_Sheet', SX, SY + MARGIN_F, T, sil, bevel=0.0); sheet.location = (0, -MARGIN_F / 2, Z0 + T / 2)
bm = bmesh.new()
for d in domes:
    m_ = bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=RD, radius2=RD, depth=T * 3)
    bmesh.ops.translate(bm, verts=m_['verts'], vec=(d['x'], d['y'], Z0 + T / 2))
cme = bpy.data.meshes.new('Hole_Cutters'); bm.to_mesh(cme); bm.free()
cutters = L.link('Hole_Cutters', cme)
bo = sheet.modifiers.new('holes', 'BOOLEAN'); bo.object = cutters; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
bpy.context.view_layer.objects.active = sheet
with bpy.context.temp_override(object=sheet, active_object=sheet):
    bpy.ops.object.modifier_apply(modifier='holes')
bpy.data.objects.remove(cutters); bpy.data.meshes.remove(cme)
for poly in sheet.data.polygons: poly.use_smooth = False
bvs = sheet.modifiers.new('bevel', 'BEVEL'); bvs.width = 0.0012; bvs.segments = 3; bvs.limit_method = 'ANGLE'
L.engrave_brand(c, sheet, (SX / 2 - 0.026, -SY / 2 - MARGIN_F / 2 + 0.0030, ZS), (0, 0, 0), size=0.0058, depth=0.0007, style='deboss')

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


# ---------------- brass rails and the hammer carriage ----------------
RAIL_X = SX / 2 + 0.016
RAIL_TOP = ZS + 0.010                          # low rails: the carriage stands on posts
for sx in (-1, 1):
    rail = L.box(f'Rail_{sx}', 0.009, SY + 0.11, RAIL_TOP - Z0, rail_m, bevel=0.0012)
    rail.location = (sx * RAIL_X, 0.025, Z0 + (RAIL_TOP - Z0) / 2)
car = L.empty('Carriage')
BAR_Z = ZS + H_UP + HAM_UP + 0.034
bar = L.box('Carriage_Bar', 2 * RAIL_X + 0.016, 0.016, 0.012, brass, bevel=0.0012); bar.parent = car; bar.location = (0, 0, BAR_Z)
for sx in (-1, 1):
    shoe = L.cyl(f'Carriage_Post_{sx}', 0.0045, BAR_Z - RAIL_TOP + 0.004, 32, brass); shoe.parent = car
    foot = L.box(f'Carriage_Shoe_{sx}', 0.014, 0.024, 0.006, brass, bevel=0.001); foot.parent = car; foot.location = (sx * RAIL_X, 0, RAIL_TOP + 0.003)
    shoe.location = (sx * RAIL_X, 0, (BAR_Z + RAIL_TOP) / 2)
hammers = []
for i, x in enumerate(COLX):
    hp = L.empty(f'Hammer_{i}', parent=car)
    head = L.cyl(f'Hammer_Head_{i}', 0.0068, 0.014, 48, brass); head.parent = hp; head.location = (x, 0, 0.007 + 0.003)
    tip = L.cyl(f'Hammer_Felt_{i}', 0.0072, 0.003, 48, felt); tip.parent = hp; tip.location = (x, 0, 0.0015)
    rod = L.cyl(f'Hammer_Rod_{i}', 0.0018, 0.040, 24, steel); rod.parent = hp; rod.location = (x, 0, 0.017 + 0.020)
    L.bake_transform(hp, lambda f, i=i: ((0.0, 0.0, hammer_z(i, f)), None, None), 1, F + 1)
    hammers.append(hp)
L.bake_transform(car, lambda f: ((0.0, carriage_y(f), 0.0), None, None), 1, F + 1)

def loop_state(f):
    return [carriage_y(f)] + [hammer_z(i, f) for i in range(NC)] + [dome_v(d, f) for d in domes]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events (pan follows the column; each column its own note) ----------------
events = []
for d in domes:
    pan = d['x'] / (3 * P) * 0.7
    if d['strike'] is not None:
        events.append({'frame': d['strike'] + 1, 'type': 'dome_pop', 'intensity': 0.6, 'pan': pan})
        events.append({'frame': d['strike'] + 1, 'type': 'hammer_note', 'intensity': 0.6, 'pan': pan, 'pitch': 2 ** (NOTES[d['i']] / 12)})
        events.append({'frame': int(round(d['restore'])) % F or F, 'type': 'dome_return', 'intensity': 0.5, 'pan': pan})
for j in range(NR - 1):
    events.append({'frame': ROW0 + ROW_F * j + ROW_F - 4, 'type': 'carriage_step', 'intensity': 0.35})
events.append({'frame': OUT0 + 2, 'type': 'carriage_glide', 'intensity': 0.45})
events.append({'frame': OUT1 + 4, 'type': 'heart_chime', 'intensity': 0.7})
for fg in (236, IN0 + 2, IN0 + 18, IN0 + 34, IN0 + 48):          # the slow glide home is a continuous soft slide
    events.append({'frame': fg, 'type': 'carriage_return', 'intensity': 0.45})
events.append({'frame': ROW0 - 2, 'type': 'carriage_step', 'intensity': 0.5})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (DOMES-01 recipe) ----------------
L.rig_window_bounce(c, window_energy=34.0, window_size=(0.5, 0.35), window_loc=(0.12, 0.50, 0.19), mullions=False, kelvin_key=5000,
                    exposure=-0.35, target=(0, 0, 0))
L._area('Fill_Front', 2.2, 0.45, L.kelvin(5600), (0.06, -0.55, 0.03), (0.0, -0.16, 0.0), size_y=0.12)   # lifts the tray front + rail mark out of black
L._area('Field_Light', 9.0, 0.9, L.kelvin(5200), (0.0, 0.22, -0.06), (0.0, 0.90, -0.30), size_y=0.5)   # faces away from the hero: lights only the green field
L._area('Rim_Warm', 2.5, 0.25, (1.0, 0.80, 0.62), (0.20, 0.42, 0.12), (0, 0, 0.0), size_y=0.10)
TGT = (0.0, 0.012, ZS + 0.01)
L.camera(c, target=TGT, az_deg=-90, el_deg=52, dist=0.40, lens=75, fstop=13.0)
bpy.data.objects['Focus'].location = (0.0, -0.01, ZS)

L.finish(c, events, {'loop_max_error': err, 'motion': 'shape key per dome + keyed carriage and hammers'})
