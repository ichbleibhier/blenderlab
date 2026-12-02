"""SPIRALRUN-01 - Glass Marble Spiral Run (satisfy.exe factory job).

Seven tinted glass marbles, one every 0.73 s, roll out of a port at the top of a brass column, down a three-turn
brass spiral track and along a straight brass tray, where each one clicks into a row against the one before it,
in rainbow order. When the seventh lands, the row is held (payoff). Then the brass end-stop flips down and the
whole row rolls off the end into the base (a hidden lift inside the column carries them back up), and the first
marble is already leaving the top port again as the loop wraps.
All motion rigid and analytic (arc-length along the track), keyed every frame. T1.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh
from mathutils import Vector

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=4477)
TAU = 2 * math.pi

MR = 0.0105                              # marble radius
COL_R = 0.016                            # brass column radius
RH = 0.068                               # helix radius (track centreline)
Z_TOP, Z_BOT = 0.262, 0.034              # track bottom heights at the top and the bottom of the spiral
TURNS = 3.0
STR_LEN = 0.160                          # straight tray (toward -x)
TRAY_DROP = 0.004
NM = 7
EXIT = [1 + 22 * k for k in range(NM)]   # frame each marble leaves the top port
D_HELIX = 74                             # frames from the port to the bottom of the spiral
GATE0, GATE1 = 256, 262                  # end stop flips down
GATE_UP0, GATE_UP1 = 280, 288

# ---------------- track path (arc-length parametrised): port chute -> helix -> straight tray ----------------
pts = []
for i in range(25):                                                   # chute from the column port out to the helix
    t = i / 24; r = COL_R - 0.002 + (RH - COL_R + 0.002) * t
    pts.append((0.0, -r, Z_TOP + 0.010 * (1 - t)))
NH = 900
for i in range(1, NH + 1):
    t = i / NH; th = -math.pi / 2 - TURNS * TAU * t
    pts.append((RH * math.cos(th), RH * math.sin(th), Z_TOP - (Z_TOP - Z_BOT) * t))
for i in range(1, 61):
    t = i / 60
    pts.append((-STR_LEN * t, -RH, Z_BOT - TRAY_DROP * t))
PTS = np.array(pts)
SEG = np.linalg.norm(np.diff(PTS, axis=0), axis=1)
ARC = np.concatenate([[0], np.cumsum(SEG)]); LTOT = ARC[-1]
L_HELIX_END = ARC[25 + NH - 1]
def at(s):
    s = min(max(s, 0.0), LTOT)
    i = int(np.searchsorted(ARC, s) - 1); i = max(0, min(i, len(PTS) - 2))
    u = (s - ARC[i]) / max(SEG[i], 1e-12)
    p = PTS[i] + (PTS[i + 1] - PTS[i]) * u
    tng = (PTS[i + 1] - PTS[i]) / max(SEG[i], 1e-12)
    return p, tng
SLOT = [LTOT - 0.0080 - MR - k * (2 * MR + 0.0004) for k in range(NM)]    # rest positions along the tray (against the stop)

V_END = L_HELIX_END / D_HELIX * 1.25                                   # speed at the bottom of the spiral (per frame)
def marble_s(k, g):
    """Arc position of marble k at loop frame g, or None when it is hidden inside the base/column."""
    t = (g - EXIT[k]) % F
    if g >= GATE0 or g < EXIT[k] and (g - EXIT[k]) % F > F - 2:        # (handled below)
        pass
    u = t / D_HELIX
    if t <= D_HELIX:                                                    # gentle start, then rolling faster
        return L_HELIX_END * (0.55 * u * u + 0.45 * u)
    d = SLOT[k] - L_HELIX_END
    T_r = 2 * d / V_END
    if t <= D_HELIX + T_r:                                              # decelerates along the tray to its slot
        tt = t - D_HELIX; return L_HELIX_END + V_END * tt - 0.5 * (V_END / T_r) * tt * tt
    return SLOT[k]

def marble_pos(k, f):
    g = (f - 1) % F + 1
    # after the gate opens the row rolls off the end and drops into the base (hidden)
    if g >= GATE0 + 2 and (g - EXIT[k]) % F >= D_HELIX:
        tt = (g - GATE0 - 2) / FPS
        s = SLOT[k] + 0.5 * 0.9 * tt * tt
        if s > LTOT + 0.010:
            return None
        p, tng = at(min(s, LTOT))
        over = max(0.0, s - LTOT)
        p = p + np.array([-over, 0.0, -2.5 * over])                     # falls into the hole past the end
        return p, s
    if g < EXIT[k] and g < GATE0:                                       # waiting inside the column (hidden)
        return None
    s = marble_s(k, g)
    p, tng = at(s)
    return p, s

def roll_angle(s): return s / MR

# sanity: the spiral never takes a marble past its slot, rows stop in order
for k in range(NM):
    assert SLOT[k] > L_HELIX_END + 0.01

# ---------------- materials ----------------
def glass(name, hexc):
    m, nt, b = L.nodes_mat(name)
    b.inputs['Base Color'].default_value = L.hex_lin(hexc)
    L.sock(b, 'Transmission Weight', 'Transmission').default_value = 0.92
    b.inputs['Roughness'].default_value = 0.03; b.inputs['IOR'].default_value = 1.50
    vo = L.noise(nt, 160.0, 3.0)                                      # tiny trapped bubbles / mould lines
    bp = L.bump(nt, vo.outputs['Fac'], 0.02, 0.0002); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
COLS = ['#C8102E', '#E87722', '#F2C230', '#2E9E5B', '#1F9BB0', '#2453B8', '#6B3FA0']
walnut = L.mat_pbr(c, 'Track_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Track_Walnut'), scale=6.0, normal=0.9,
                   tint=L.hex_lin('#0A0705'), rough_mul=1.8)   # ebonised walnut
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.2
brass = L.mat_metal('Column_Brass', '#C9A04E', rough=(0.18, 0.28), aniso=0.4, recess_hex='#4E3A1A')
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

granite = mat_granite('Desk_Black_Granite')

# ---------------- set ----------------
field = L.colour_field(c, '#0A2350', cam_az_deg=-90, dist=0.45, width=3.0, height=1.8, z0=-0.30, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15
desk = L.box('Desk_Granite', 1.2, 0.8, 0.03, granite, bevel=0.003); desk.location = (0, 0.15, -0.015)
base = L.box('Walnut_Base', 0.27, 0.17, 0.020, walnut, bevel=0.002); base.location = (-0.045, -0.010, 0.010)
col = L.cyl('Brass_Column', COL_R, Z_TOP + 0.040, 96, brass); col.location = (0, 0, (Z_TOP + 0.040) / 2)
cap = L.sphere('Column_Finial', COL_R * 1.15, brass, seg=64, rings=32); cap.location = (0, 0, Z_TOP + 0.042)
port = L.cyl('Port_Ring', MR + 0.0025, 0.006, 48, brass); port.rotation_euler = (math.radians(90), 0, 0); port.location = (0, -COL_R - 0.001, Z_TOP + 0.010 + MR)
L.engrave_brand(c, base, (-0.115, -0.095, 0.0085), (math.radians(90), 0, 0), size=0.0068, depth=0.0005, style='inlay',
                fill_mat=L.mat_metal('Brand_Brass_Inlay', '#C9A055', rough=(0.30, 0.38)))   # flush brass inlay on the base's front face

# track: a walnut U-channel swept along the path (marble rides in the groove)
prof = [(-0.0135, 0.0055), (-0.0128, 0.0012)] + [(0.0108 * math.sin(a), 0.0108 - 0.0108 * math.cos(a))
        for a in np.linspace(-math.pi / 2.4, math.pi / 2.4, 13)] + [(0.0128, 0.0012), (0.0135, 0.0055)]
prof = [(x, z - 0.0005) for x, z in prof]
bm = bmesh.new(); rings = []
up = Vector((0, 0, 1))
for i in range(0, len(PTS), 2):
    p = Vector(PTS[i]); j = min(i + 1, len(PTS) - 1); tng = (Vector(PTS[j]) - Vector(PTS[max(j - 2, 0)])).normalized()
    side = tng.cross(up).normalized(); nrm = side.cross(tng).normalized()
    rings.append([bm.verts.new(p + side * x + nrm * z) for x, z in prof])
for a, b_ in zip(rings, rings[1:]):
    for q in range(len(prof) - 1):
        bm.faces.new((a[q], a[q + 1], b_[q + 1], b_[q]))
tme = bpy.data.meshes.new('Track'); bm.to_mesh(tme); bm.free(); L.smooth_mesh(tme)
track_brass = L.mat_metal('Track_Brass', '#D2AA58', rough=(0.16, 0.24), aniso=0.6, recess_hex='#5E4520')
track = L.link('Brass_Track', tme, track_brass)
sol = track.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = -1
# brass spokes every quarter turn hold the spiral to the column
for q in range(int(TURNS * 4) + 1):
    t = q / (TURNS * 4); th = -math.pi / 2 - TURNS * TAU * t; z = Z_TOP - (Z_TOP - Z_BOT) * t - 0.004
    sp = L.box(f'Spoke_{q}', RH - COL_R, 0.003, 0.003, brass, bevel=0.0004)
    sp.location = ((COL_R + RH) / 2 * math.cos(th), (COL_R + RH) / 2 * math.sin(th), z); sp.rotation_euler = (0, 0, th)
# tray end stop (gate) and the drop hole rim
stop_piv = L.empty('Stop_Pivot'); stop_piv.location = (-STR_LEN - 0.002, -RH, Z_BOT - TRAY_DROP - 0.002)
stop = L.box('End_Stop', 0.003, 0.020, 0.012, brass, bevel=0.0005); stop.parent = stop_piv; stop.location = (0, 0, 0.006)
def stop_angle(f):
    g = (f - 1) % F + 1
    if GATE0 <= g < GATE1: return math.radians(-100) * L.ease_io((g - GATE0) / (GATE1 - GATE0))
    if GATE1 <= g < GATE_UP0: return math.radians(-100)
    if GATE_UP0 <= g < GATE_UP1: return math.radians(-100) * (1 - L.ease_io((g - GATE_UP0) / (GATE_UP1 - GATE_UP0)))
    return 0.0
L.bake_transform(stop_piv, lambda f: (None, (0.0, stop_angle(f), 0.0), None), 1, F + 1)
hole = L.cyl('Drop_Hole_Rim', 0.012, 0.003, 48, brass); hole.location = (-STR_LEN - 0.016, -RH, 0.0205)
hole_in = L.cyl('Drop_Hole', 0.0095, 0.004, 48, L.mat_simple('Hole_Black', '#050505', 0.9)); hole_in.location = (-STR_LEN - 0.016, -RH, 0.0212)

# ---------------- marbles ----------------
marbles = []
for k in range(NM):
    mb = L.sphere(f'Marble_{k}', MR, glass(f'Glass_{k}', COLS[k]), seg=64, rings=32)
    core = L.sphere(f'Marble_Core_{k}', MR * 0.48, L.mat_simple(f'Opal_Core_{k}', COLS[k], 0.35), seg=48, rings=24); core.parent = mb   # coloured opal core: the marble glows its colour
    def tf(f, k=k):
        r = marble_pos(k, f)
        if r is None: return ((0.0, 0.0, Z_TOP - 0.03), (0.0, 0.0, 0.0), None)      # inside the column
        p, s = r
        return ((p[0], p[1], p[2] + MR - 0.0005), (roll_angle(s), 0.3 * roll_angle(s), 0.0), None)
    L.bake_transform(mb, tf, 1, F + 1)
    marbles.append(mb)

def loop_state(f):
    out = [stop_angle(f)]
    for k in range(NM):
        r = marble_pos(k, f)
        out += [0.0, 0.0, 0.0] if r is None else list(r[0])
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events (pan follows the marble) ----------------
events = []
for k in range(NM):
    events.append({'frame': EXIT[k], 'type': 'port_release', 'intensity': 0.45, 'pan': 0.0})
    for t in range(4, D_HELIX, 7):
        p = marble_pos(k, EXIT[k] + t)
        if p: events.append({'frame': EXIT[k] + t, 'type': 'marble_roll', 'intensity': 0.45, 'pan': float(p[0][0] / 0.08)})
    d = SLOT[k] - L_HELIX_END; T_r = 2 * d / V_END
    events.append({'frame': int(round(EXIT[k] + D_HELIX + T_r)), 'type': 'marble_click', 'intensity': 0.7,
                   'pan': float(at(SLOT[k])[0][0] / 0.08)})
events.append({'frame': int(round(EXIT[-1] + D_HELIX + 2 * (SLOT[-1] - L_HELIX_END) / V_END)) + 16, 'type': 'row_chime', 'intensity': 0.7})
events.append({'frame': GATE0 + 1, 'type': 'gate_flip', 'intensity': 0.6, 'pan': -0.8})
for k in range(NM):
    for g in range(GATE0, GATE_UP0 + 20):
        r0, r1 = marble_pos(k, g), marble_pos(k, g + 1)
        if r0 is not None and r1 is None:
            events.append({'frame': g + 1, 'type': 'marble_drop', 'intensity': 0.5, 'pan': -0.9}); break
events.append({'frame': GATE0 + 4, 'type': 'row_roll', 'intensity': 0.55, 'pan': -0.6})
events.append({'frame': GATE_UP1, 'type': 'gate_reset', 'intensity': 0.5, 'pan': -0.8})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(0.6, 0.45), window_loc=(-0.40, -0.15, 0.45), mullions=False,
                    kelvin_key=5000, exposure=0.1, target=(-0.04, 0, 0.12))
L.hdri(c, 'studio_small_09', strength=0.55, rot_deg=40)
bpy.data.objects['Bounce_Card'].visible_glossy = False
bpy.data.objects['Key_Window'].visible_glossy = False      # the polished granite mirrored it as a white blob
L._area('Rim_Cool', 3.0, 0.25, (0.85, 0.92, 1.0), (0.18, 0.30, 0.40), (0, 0, 0.12), size_y=0.10)
bpy.data.objects['Rim_Cool'].visible_glossy = False         # it mirrored in the granite as a white blob
for nm, x in (('Strip_L', -0.26), ('Strip_R', 0.22)):         # tall strips: bright highlight bands down the brass column and spiral
    L._area(nm, 7.0, 0.06, L.kelvin(5600), (x, -0.36, 0.22), (-0.03, 0.0, 0.15), size_y=0.55)
L._area('Strip_Low', 4.0, 0.40, L.kelvin(5200), (-0.05, -0.45, 0.30), (-0.05, 0.0, 0.03), size_y=0.05)   # long low bar: a highlight along the straight tray
bpy.data.objects['Strip_Low'].visible_glossy = True
L.camera(c, target=(-0.042, 0.0, 0.135), az_deg=-90, el_deg=16, dist=0.58, lens=75, fstop=14.0)

L.finish(c, events, {'loop_max_error': err, 'motion': 'rigid keyed marbles along an arc-length track + end stop'})
