"""GLASSFIT-01 - Stained Glass Light Table (satisfy.exe factory job).

A walnut light table with an opal diffuser holds an empty lead-came window: a round medallion (a centre, two rings of
eight) inside a rectangle split into eight corner pieces. The cells glow white. The video opens as the finished panel
lifts apart in a quick spiral burst. Then the 25 pieces of hand-rolled cathedral glass (amber, ruby, violet, cobalt,
emerald, pale aqua and straw) float back in from the centre outward and settle into their cells with a glassy set and a
climbing glass chime, until the last one seats and the backlight swells: one glowing stained-glass window (payoff, held
1.5 s). Rigid keyframes only. T1. 8 s (the 7-8 s completion test).
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, bmesh, mathutils

FPS, F = 30, 240
c = L.start(fps=FPS, frames=F, seed=4410)
rng = random.Random(11)

# ---------------- panel layout (metres) ----------------
HX, HY = 0.074, 0.104                       # half size of the window (inside the border came)
R0, R1, R2 = 0.019, 0.041, 0.065            # centre disc, ring 1, ring 2 outer radii
G = 0.0016                                  # half came width: glass stops this far from every lead line
TT = 0.0030                                 # glass thickness
BW = 0.020                                  # walnut frame width around the diffuser
FX, FY, FT = HX + BW + 0.0015, HY + BW + 0.0015, 0.034
TOP = FT                                    # diffuser surface
q = math.pi / 4
pieces = [('C', 0.0, R0, None, None, 'amber')]  # (name, r0, r1, a0, a1, glass); ring 1 is offset half a petal from ring 2
for k in range(8): pieces.append((f'A{k}', R0, R1, k * q + q / 2, (k + 1) * q + q / 2, 'ruby' if k % 2 == 0 else 'violet'))
for k in range(8): pieces.append((f'B{k}', R1, R2, k * q, (k + 1) * q, 'cobalt' if k % 2 == 0 else 'emerald'))
for k in range(8): pieces.append((f'O{k}', R2, 9.0, k * q + q / 2, (k + 1) * q + q / 2, 'aqua' if k % 2 == 0 else 'straw'))

def rect_r(t, hx=HX - G, hy=HY - G):
    cx, sy = abs(math.cos(t)), abs(math.sin(t))
    return min(hx / cx if cx > 1e-9 else 1e9, hy / sy if sy > 1e-9 else 1e9)

def outline(p, n=72):
    nm, r0, r1, a0, a1, _ = p
    if a0 is None:
        return [((r1 - G) * math.cos(2 * math.pi * i / n), (r1 - G) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    def rmin(t): return max(r0 + G, G / max(math.sin(t - a0), 1e-9), G / max(math.sin(a1 - t), 1e-9))
    def rmax(t): return min(r1 - G, rect_r(t))
    def ok(t): return rmin(t) <= rmax(t)
    mid = (a0 + a1) / 2
    def edge(lo, hi):                                   # bisection between a bad angle and a good one
        for _ in range(60):
            m = (lo + hi) / 2
            if ok(m): hi = m
            else: lo = m
        return hi
    tl, th = edge(a0 + 1e-6, mid), edge(a1 - 1e-6, mid)
    ts = [tl + (th - tl) * (0.5 - 0.5 * math.cos(math.pi * i / n)) for i in range(n + 1)]
    for cx in (1, -1):                                   # keep the rectangle corners sharp
        for cy in (1, -1):
            tc = math.atan2(cy * (HY - G), cx * (HX - G))
            for off in (0.0, 2 * math.pi, -2 * math.pi):
                if tl < tc + off < th: ts.append(tc + off)
    ts.sort()
    top = [(rmax(t) * math.cos(t), rmax(t) * math.sin(t)) for t in ts]
    bot = [(rmin(t) * math.cos(t), rmin(t) * math.sin(t)) for t in reversed(ts)]
    return top + bot

def centroid(pts):
    return sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)

# ---------------- motion ----------------
EXIT_DT, EXIT_LEN = 1.0, 15                 # spiral burst: pieces leave centre-first, one frame apart
LAND0, LAND_DT, FLY = 42, 6, 20             # assembly: centre first, then rings, then the corners
OFF = 11                                    # frame 1 = program frame 6: the burst is already in full swing
order = list(range(len(pieces)))
info = []
for k, p in enumerate(pieces):
    pts = outline(p); cx, cy = centroid(pts)
    ang = math.atan2(cy, cx) if k else rng.uniform(0, 2 * math.pi)
    d = (math.cos(ang), math.sin(ang))
    info.append({'pts': pts, 'c': (cx, cy), 'dir': d, 'exit': EXIT_DT * k, 'land': LAND0 + LAND_DT * k, 'spin': rng.uniform(-1, 1)})
LAST = info[-1]['land']
GLOW0, GLOW1 = LAST + 10, LAST + 24
PEAK = 2.2                                  # backlight swell at the payoff
assert info[0]['land'] - FLY > info[0]['exit'] + EXIT_LEN, 'centre re-enters before it has left'
assert F - LAST > 40, 'payoff hold too short'

def away(u, d, spin):
    """Offset of a piece u in [0, 1] of the way out (0 = seated, 1 = gone): rises, drifts out, tilts."""
    s = u * u * (3 - 2 * u)
    lift = 0.095 * s ** 0.8
    drift = 0.20 * s ** 1.4
    tilt = math.radians(28) * s
    return (d[0] * drift, d[1] * drift, lift), (-d[1] * tilt, d[0] * tilt, spin * math.radians(40) * s)

def piece_state(k, f):
    g = ((f - 1 + OFF) % F)                 # program frame 0..F-1
    it = info[k]
    e0 = it['exit']; l1 = it['land']; l0 = l1 - FLY
    if g < e0: u = 0.0
    elif g < e0 + EXIT_LEN: u = (g - e0) / EXIT_LEN
    elif g < l0: u = 1.0
    elif g < l1: u = 1.0 - (g - l0) / FLY
    else: u = 0.0
    (dx, dy, dz), rot = away(u, it['dir'], it['spin'])
    w = g - l1                                # settle: a 0.4 mm glassy bounce as it seats
    if 0 <= w < 6: dz += 0.0004 * math.sin(math.pi * w / 3) * math.exp(-w / 2)
    return (dx, dy, dz), rot

def loop_state(f):
    out = []
    for k in range(len(pieces)):
        a, b = piece_state(k, f); out += list(a) + list(b)
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

def glow(f):
    g = ((f - 1 + OFF) % F)
    if g < GLOW0: return 1.0
    if g < GLOW1: return 1.0 + (PEAK - 1.0) * L.ease_io((g - GLOW0) / (GLOW1 - GLOW0))
    return PEAK - (PEAK - 1.0) * L.ease_io(min(1.0, (g - GLOW1 - (F - 1 - GLOW1 - 6)) / 6.0)) if g > F - 7 else PEAK
assert abs(glow(1) - glow(F + 1)) < 1e-9

# ---------------- materials ----------------
GLASS = {'amber': '#E8961C', 'ruby': '#B3132E', 'violet': '#6B2E99', 'cobalt': '#1D43B5',
         'emerald': '#178A4C', 'aqua': '#BFE6E2', 'straw': '#F4E3A6'}
def mat_glass(name, hexc):
    m, nt, b = L.nodes_mat(f'Glass_{name}')
    col = L.hex_lin(hexc)
    oi = nt.nodes.new('ShaderNodeObjectInfo')                       # each sheet a slightly different batch
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Color'].default_value = col
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.88; mr.inputs['To Max'].default_value = 1.10
    nt.links.new(oi.outputs['Random'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], hs.inputs['Value'])
    # streaky hand-rolled density: darker swirls in the sheet
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 38.0; ns.inputs['Detail'].default_value = 6.0
    ns.inputs['Distortion'].default_value = 1.2
    smp = nt.nodes.new('ShaderNodeMapping'); smp.inputs['Scale'].default_value = (1.0, 5.0, 1.0)   # rolled streaks run one way
    nt.links.new(tc.outputs['Object'], smp.inputs['Vector']); nt.links.new(smp.outputs['Vector'], ns.inputs['Vector'])
    st = nt.nodes.new('ShaderNodeMix'); st.data_type = 'RGBA'; st.blend_type = 'MULTIPLY'
    fr_ = nt.nodes.new('ShaderNodeMapRange'); fr_.inputs['From Min'].default_value = 0.35; fr_.inputs['From Max'].default_value = 0.65; fr_.inputs['To Max'].default_value = 0.75
    nt.links.new(ns.outputs['Fac'], fr_.inputs['Value']); nt.links.new(fr_.outputs['Result'], st.inputs['Factor'])
    nt.links.new(hs.outputs['Color'], st.inputs['A']); st.inputs['B'].default_value = (col[0] * 0.6, col[1] * 0.6, col[2] * 0.6, 1)
    nt.links.new(st.outputs['Result'], b.inputs['Base Color'])
    L.sock(b, 'Transmission Weight', 'Transmission').default_value = 1.0
    b.inputs['Roughness'].default_value = 0.06; b.inputs['IOR'].default_value = 1.52
    # cathedral texture: a rippled, hammered surface
    bn = nt.nodes.new('ShaderNodeTexNoise'); bn.inputs['Scale'].default_value = 90.0; bn.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], bn.inputs['Vector'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 260.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])                     # seeds: tiny trapped bubbles
    sd = nt.nodes.new('ShaderNodeMapRange'); sd.inputs['From Min'].default_value = 0.0; sd.inputs['From Max'].default_value = 0.06
    sd.inputs['To Min'].default_value = 1.0; sd.inputs['To Max'].default_value = 0.0; nt.links.new(vo.outputs['Distance'], sd.inputs['Value'])
    hm = nt.nodes.new('ShaderNodeMath'); hm.operation = 'ADD'; nt.links.new(bn.outputs['Fac'], hm.inputs[0])
    sm = nt.nodes.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'; sm.inputs[1].default_value = -0.0; nt.links.new(sd.outputs['Result'], sm.inputs[0])
    nt.links.new(sm.outputs[0], hm.inputs[1])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.55; bp.inputs['Distance'].default_value = 0.0004
    nt.links.new(hm.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
glass_m = {k: mat_glass(k, v) for k, v in GLASS.items()}

lead = L.mat_metal('Lead_Came', '#6E7072', rough=(0.50, 0.66), aniso=0.0, recess_hex='#1C1D1E')
solder = L.mat_metal('Solder_Joint', '#9A9C9E', rough=(0.18, 0.26), aniso=0.0, recess_hex='#3A3B3C')
walnut = L.mat_pbr(c, 'Frame_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Frame_Walnut'), scale=4.0, normal=0.6,
                   tint=L.hex_lin('#2E1A0F'), rough_mul=1.25)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3

# opal diffuser: white acrylic lit from inside the table (the backlight swells at the payoff)
dm, dnt, db = L.nodes_mat('Diffuser_Opal')
db.inputs['Base Color'].default_value = L.hex_lin('#F2EEE6'); db.inputs['Roughness'].default_value = 0.35
L.sock(db, 'Emission Color', 'Emission').default_value = L.hex_lin('#FFF1DC')
es = L.sock(db, 'Emission Strength')
BASE_E = 0.9
for f in range(1, F + 2):
    es.default_value = BASE_E * glow(f); es.keyframe_insert('default_value', frame=f)

# ---------------- objects ----------------
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#1B2A26', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
recolour(leather, '#13201C', keep=0.25)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06
def bump_not_normal(m, strength=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None: return
    for l in list(b.inputs['Normal'].links): nt.links.remove(l)
    img = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name), None)
    if img is None: return
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0006
    nt.links.new(img.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
bump_not_normal(leather)
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.60, -0.015)

# walnut frame around a recessed diffuser
for nm, sx, sy, x, y in (('Frame_L', BW, 2 * FY, -(FX - BW / 2), 0), ('Frame_R', BW, 2 * FY, FX - BW / 2, 0),
                         ('Frame_B', 2 * FX - 2 * BW, BW, 0, -(FY - BW / 2)), ('Frame_T', 2 * FX - 2 * BW, BW, 0, FY - BW / 2)):
    o = L.box(nm, sx, sy, FT + 0.004, walnut, bevel=0.0025); o.location = (x, y, (FT + 0.004) / 2)
base = L.box('Table_Body', 2 * FX - 2 * BW + 0.002, 2 * FY - 2 * BW + 0.002, FT - 0.004, walnut, bevel=0.001); base.location = (0, 0, (FT - 0.004) / 2)
diff = L.box('Diffuser', 2 * FX - 2 * BW, 2 * FY - 2 * BW, 0.004, dm, bevel=0.0004); diff.location = (0, 0, FT - 0.002)
L.engrave_brand(c, bpy.data.objects['Frame_B'], (0.0, -(FY - BW / 2), FT + 0.004), (0, 0, 0), size=0.0050, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))

# lead came: round-topped strips along every lead line
CAME_R = 0.0019
def came_curve(name, polys, closed=False):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = CAME_R; cu.bevel_resolution = 3
    cu.use_fill_caps = True
    for pts in polys:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, (x, y) in enumerate(pts): sp.points[i].co = (x, y, TOP + TT * 0.55, 1)
        sp.use_cyclic_u = closed
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(lead)
    o.scale = (1, 1, 1)
    return o
circ = lambda r, n=160: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
came_curve('Came_Rings', [circ(R0), circ(R1), circ(R2)], closed=True)
came_curve('Came_Border', [[(-HX, -HY), (HX, -HY), (HX, HY), (-HX, HY)]], closed=True)
spokes = []
for k in range(8):
    a = k * q + q / 2; spokes.append([(R0 * math.cos(a), R0 * math.sin(a)), (R1 * math.cos(a), R1 * math.sin(a))])
    a = k * q; spokes.append([(R1 * math.cos(a), R1 * math.sin(a)), (R2 * math.cos(a), R2 * math.sin(a))])
    a = k * q + q / 2; rr = rect_r(a, HX, HY); spokes.append([(R2 * math.cos(a), R2 * math.sin(a)), (rr * math.cos(a), rr * math.sin(a))])
came_curve('Came_Spokes', spokes)
# flatten the came a little (real came is a low H-section with a rounded face)
for nm in ('Came_Rings', 'Came_Border', 'Came_Spokes'):
    o = bpy.data.objects[nm]; o.scale = (1, 1, 0.7); o.location = (0, 0, (TOP + TT * 0.55) * 0.3)
# solder joints where lead lines meet
joints = []
for k in range(8):
    for r, a in ((R0, k * q + q / 2), (R1, k * q + q / 2), (R1, k * q), (R2, k * q), (R2, k * q + q / 2)):
        joints.append((r * math.cos(a), r * math.sin(a)))
    a = k * q + q / 2; rr = rect_r(a, HX, HY); joints.append((rr * math.cos(a), rr * math.sin(a)))
for n, (x, y) in enumerate(joints):
    s = L.sphere(f'Solder_{n}', 0.0032, solder, seg=24, rings=12); s.scale = (1, 1, 0.42); s.location = (x, y, TOP + TT * 0.55 + 0.0002)

# glass pieces (each its own pivot at its seat)
for k, p in enumerate(pieces):
    it = info[k]; cx, cy = it['c']
    pts = [(x - cx, y - cy) for x, y in it['pts']]
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0.0)) for x, y in pts]
    bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    me = bpy.data.meshes.new(f'Glass_{p[0]}'); bm.to_mesh(me); bm.free()
    ob = L.link(f'Glass_{p[0]}', me, glass_m[p[5]])
    so = ob.modifiers.new('thick', 'SOLIDIFY'); so.thickness = TT; so.offset = 1.0
    bv = ob.modifiers.new('edge', 'BEVEL'); bv.width = 0.0006; bv.segments = 2; bv.limit_method = 'ANGLE'
    piv = L.empty(f'Glass_Pivot_{p[0]}'); ob.parent = piv; ob.location = (0, 0, 0)
    L.bake_transform(piv, lambda f, k=k, cx=cx, cy=cy: ((cx + piece_state(k, f)[0][0], cy + piece_state(k, f)[0][1], TOP + piece_state(k, f)[0][2]),
                                                          piece_state(k, f)[1], None), 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
NOTES = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]
events = []
for k, it in enumerate(info):
    pan = max(-1.0, min(1.0, it['c'][0] / 0.08))
    events.append({'frame': fr(it['land']), 'type': 'glass_set', 'intensity': 0.6, 'pan': pan})
    ring = 0 if k == 0 else (1 if k <= 8 else (2 if k <= 16 else 3))
    step = [0, 2, 5, 8][ring] + ((k - 1) % 8) // 3 if k else 0
    events.append({'frame': fr(it['land']), 'type': 'glass_note', 'intensity': 0.5, 'pan': pan, 'pitch': 2 ** (NOTES[min(step, 10)] / 12)})
for k in range(0, len(info), 2):
    events.append({'frame': fr(info[k]['exit'] + 1), 'type': 'lift_tink', 'intensity': 0.45, 'pan': max(-1, min(1, info[k]['c'][0] / 0.08))})
events.append({'frame': fr(GLOW0 + 2), 'type': 'window_chime', 'intensity': 0.7})
events.append({'frame': fr(F - 3), 'type': 'burst_whoosh', 'intensity': 0.5})
events.append({'frame': fr(info[0]['land'] - FLY + 2), 'type': 'fly_in', 'intensity': 0.45})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=26.0, window_size=(1.1, 0.55), window_loc=(-0.64, 1.92, 0.37), mullions=False,
                    kelvin_key=4800, exposure=0.0, target=(0, 0, TOP))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 0.5, 0.40, L.kelvin(5200), (0.0, -0.30, 0.60), (0.0, 0.0, TOP), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = False
L._area('Rim_Warm', 0.9, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.20), (0, 0, TOP), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
c.scene.cycles.transmission_bounces = 12; c.scene.cycles.max_bounces = 16
try: c.scene.view_settings.look = 'AgX - Medium High Contrast'          # deeper room, the window glows
except TypeError: pass
L.camera(c, target=(0.0, -0.004, TOP), az_deg=-90, el_deg=74, dist=0.43, lens=75, fstop=16.0)
bpy.data.objects['Focus'].location = (0.0, -0.02, TOP)

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed glass pieces: spiral burst out, then float back in centre-first'},
         skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Diffuser', 'Glass_'))
