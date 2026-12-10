"""SGRAFFITO-01 - Sgraffito Spiral Plate (satisfy.exe factory job).

A leather-hard terracotta plate coated in black slip turns on a cast banding wheel. A steel loop tool on a walnut
handle cuts through the slip and the orange clay shows in the groove. The tool spirals inward from the rim while it
rocks in and out one and a half times per turn, so the seven turns of the line cross each other into a lattice
rosette (payoff, held 1.4 s). Then a wide hake brush loaded with slip touches down and, in one turn of the wheel,
paints the plate black again (reset). The video opens on the brush half way round: half the rosette still showing.

Everything that changes on the plate is touched by a visible tool. The carving is an analytic reveal in the
plate's own coordinates (it turns with the plate); the tool tip follows the same curve. Rigid keyframes + keyed
shader values only. T1. 10 s.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, bmesh, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=5150)
rng = random.Random(3)

REV = F / 7.0                               # frames per wheel turn: exactly 7 turns per loop (~42 rpm)
W = 2 * math.pi / REV
N_PET = 5
RINGS = [(0.0665, 0.0105, 0.0), (0.0665, 0.0105, math.pi),         # (radius, rock amplitude, phase): each pair
         (0.0335, 0.0090, 0.0), (0.0335, 0.0090, math.pi)]         # interlaces into a chain of five petals
HW = 0.00150                                # half width of the cut line
BRUSH0, BRUSH1 = 0.0, REV                   # brush pass: one turn
TOUCH, STEP, LIFT = 6, 7, 8                 # tool touch-down, step between rings, lift-off (frames)
starts = []
g = BRUSH1 + TOUCH
for i in range(len(RINGS)):
    starts.append(g); g += REV + (STEP if i < len(RINGS) - 1 else 0)
CARVE1 = g                                  # tool leaves the clay
OFF = 18                                    # frame 1 = program frame 18: the brush past half way round
assert F - CARVE1 >= 50, F - CARVE1
TH_TOOL, TH_BRUSH = 0.0, math.pi            # tool works on the right (+x), brush on the left
PLATE_R, WELL_R = 0.095, 0.0855
WHEEL_TOP = 0.090
PZ = WHEEL_TOP
WELL_Z = 0.010
FULL = 2 * math.pi

def g_of(f): return (f - 1 + OFF) % F
def alpha_g(g): return W * g
def alpha(f): return W * (f - 1 + OFF)       # plate angle; whole turns per loop, so it closes exactly
def ring_s(i, f):
    g = g_of(f)
    if g < BRUSH1 + TOUCH: return FULL       # last loop's flower, being brushed over
    return min(max(W * (g - starts[i]), 0.0), FULL)
def brush_s(f):
    g = g_of(f)
    if g < BRUSH1 + TOUCH: return min(max(W * (g - BRUSH0), 0.0), FULL)
    return 0.0
def ring_r(i, phi_plate):
    R, A, P = RINGS[i]
    return R + A * math.sin(N_PET * phi_plate + P)
def contact_r(i, g):
    return ring_r(i, TH_TOOL - alpha_g(g))

def tool_state(f):
    """Tool tip (x, y, lift): on the ring while cutting, stepping in between rings, parked up and right otherwise."""
    g = g_of(f)
    park = (0.150, 0.030, 0.070)
    for i, s0 in enumerate(starts):
        if s0 <= g <= s0 + REV: return (contact_r(i, g), 0.0, 0.0)
        if i + 1 < len(starts) and s0 + REV < g < starts[i + 1]:          # lift 2 mm, step in, set down
            u = (g - (s0 + REV)) / STEP; e = L.ease_io(u)
            x0, x1 = contact_r(i, s0 + REV), contact_r(i + 1, starts[i + 1])
            return (x0 + (x1 - x0) * e, 0.0, 0.002 * math.sin(math.pi * u))
    if g > CARVE1:
        u = min(1.0, (g - CARVE1) / LIFT); e = L.ease_io(u)
        x0 = contact_r(len(RINGS) - 1, CARVE1)
        return (x0 + (park[0] - x0) * e, 0.0, park[2] * e)
    if g >= starts[0] - TOUCH:
        u = (g - (starts[0] - TOUCH)) / TOUCH; e = L.ease_io(u)
        x1 = contact_r(0, starts[0])
        return (park[0] + (x1 - park[0]) * e, 0.0, park[2] * (1 - e))
    return park

def brush_state(f):
    """Brush lift (0 = bristles on the plate): lowers just before the pass, lifts just after."""
    g = g_of(f)
    if g >= F - 8: return 1.0 - L.ease_io((g - (F - 8)) / 8.0)
    if g < BRUSH1: return 0.0
    if g < BRUSH1 + 8: return L.ease_io((g - BRUSH1) / 8.0)
    return 1.0

ON = ((-0.004, 0.0, PZ + WELL_Z), (0.0, 0.0, 0.0))
HOVER = ((-0.024, 0.0, PZ + WELL_Z + 0.035), (0.0, math.radians(-10), 0.0))
REST = ((0.046, -0.188, 0.0040), (math.radians(-90), 0.0, 0.0))     # lies flat on the bench in front, mark up
def _lerp(P, Q, e, arc=0.0, u=0.0):
    pos = tuple(P[0][i] + (Q[0][i] - P[0][i]) * e for i in range(3))
    pos = (pos[0], pos[1], pos[2] + arc * math.sin(math.pi * u))
    rot = tuple(P[1][i] + (Q[1][i] - P[1][i]) * e for i in range(3))
    return pos, rot, None
def brush_tf(f):
    g = g_of(f)
    if g < BRUSH1: return ON[0], ON[1], None
    if g < BRUSH1 + 8: u = (g - BRUSH1) / 8; return _lerp(ON, HOVER, L.ease_io(u))
    if g < BRUSH1 + 30: u = (g - BRUSH1 - 8) / 22; return _lerp(HOVER, REST, L.ease_io(u), 0.03, u)
    if g < F - 22: return REST[0], REST[1], None
    if g < F - 8: u = (g - (F - 22)) / 14; return _lerp(REST, HOVER, L.ease_io(u), 0.03, u)
    u = (g - (F - 8)) / 8; return _lerp(HOVER, ON, L.ease_io(u))

def loop_state(f):
    t = tool_state(f)
    return [math.cos(alpha(f)), math.sin(alpha(f)), brush_s(f), brush_state(f)] + [v for t in brush_tf(f)[:2] for v in t] + [ring_s(i, f) for i in range(len(RINGS))] + list(t)
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
# the tool tip must sit on the line exactly where the reveal front is (plate coordinates)
for i, s0 in enumerate(starts):
    for gg in (s0 + 5, s0 + REV / 2):
        f = int(round(gg - OFF + 1)); gq = g_of(f)
        phi_plate = (TH_TOOL - alpha_g(gq)) % FULL
        front = (TH_TOOL - phi_plate - alpha_g(s0)) % FULL
        assert abs(((ring_s(i, f) - front + math.pi) % FULL) - math.pi) < 1e-6, (i, f)
        assert abs(tool_state(f)[0] - ring_r(i, phi_plate)) < 1e-9

# ---------------- materials ----------------
def mat_plate():
    m, nt, b = L.nodes_mat('Plate_Slip_Terracotta')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs['Vector'])
    X, Y, Z = sx.outputs['X'], sx.outputs['Y'], sx.outputs['Z']
    def mth(op, a=None, bb=None, v0=None, v1=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        elif v0 is not None: n.inputs[0].default_value = v0
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    def val(name, keys):
        v = nt.nodes.new('ShaderNodeValue'); v.label = name; v.name = name
        for fr_, x in keys:
            v.outputs[0].default_value = x; v.outputs[0].keyframe_insert('default_value', frame=fr_)
        return v.outputs[0]
    r = mth('SQRT', mth('ADD', mth('MULTIPLY', X, X), mth('MULTIPLY', Y, Y)))
    phi = mth('ARCTAN2', Y, X)
    SB = val('brush_s', [(f, brush_s(f)) for f in range(1, F + 2)])
    # hand-cut irregularity of the line edge
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 900.0; ns.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    hw = mth('ADD', mth('MULTIPLY', mth('SUBTRACT', ns.outputs['Fac'], v1=0.5), v1=0.0007), v1=HW)
    cut = None; depth = None
    for i, (R, A_, P) in enumerate(RINGS):
        Si = val(f'ring_s_{i}', [(f, ring_s(i, f)) for f in range(1, F + 2)])
        rl = mth('ADD', mth('MULTIPLY', mth('SINE', mth('ADD', mth('MULTIPLY', phi, v1=N_PET), v1=P)), v1=A_), v1=R)
        dist = mth('ABSOLUTE', mth('SUBTRACT', r, rl))
        php = mth('FLOORED_MODULO', mth('SUBTRACT', v0=TH_TOOL - alpha_g(starts[i]), bb=phi), v1=FULL)   # sweep since this ring began
        ok = mth('LESS_THAN', php, bb=Si)
        inside = mth('MULTIPLY', mth('LESS_THAN', dist, bb=hw), ok)
        prof = mth('MULTIPLY', mth('SUBTRACT', v0=1.0, bb=mth('POWER', mth('DIVIDE', dist, bb=hw), v1=2.0)), inside)
        # the loop tool pushes a low burr of slip up along both edges of the cut
        rid = mth('MULTIPLY', mth('MULTIPLY', mth('GREATER_THAN', dist, bb=hw), mth('LESS_THAN', dist, bb=mth('MULTIPLY', hw, v1=1.9))), ok)
        ridge = rid if i == 0 else mth('MAXIMUM', ridge, rid)
        cut = inside if cut is None else mth('MAXIMUM', cut, inside)
        depth = prof if depth is None else mth('MAXIMUM', depth, prof)
    # brush pass covers everything it has swept: mod(TH_BRUSH - phi - alpha(BRUSH0), 2 pi) < brush_s
    phb = mth('FLOORED_MODULO', mth('SUBTRACT', v0=TH_BRUSH - alpha_g(BRUSH0), bb=phi), v1=FULL)
    covered = mth('LESS_THAN', phb, bb=SB)
    well = mth('MULTIPLY', mth('LESS_THAN', r, v1=WELL_R), mth('GREATER_THAN', Z, v1=WELL_Z - 0.0006))
    show = mth('MULTIPLY', mth('MULTIPLY', cut, mth('SUBTRACT', v0=1.0, bb=covered)), well)
    dshow = mth('MULTIPLY', mth('MULTIPLY', depth, mth('SUBTRACT', v0=1.0, bb=covered)), well)
    slip_mask = well                                                         # slip only in the well
    # colours
    tex = L.polyhaven(c, 'clay_plaster')
    clay_rgb = nt.nodes.new('ShaderNodeRGB'); clay_rgb.outputs[0].default_value = L.hex_lin('#B4552A')
    clay_col = clay_rgb.outputs[0]
    gn = nt.nodes.new('ShaderNodeTexNoise'); gn.inputs['Scale'].default_value = 260.0; gn.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], gn.inputs['Vector'])
    cv = L.mix_rgb(nt, 'MULTIPLY', 0.35); nt.links.new(clay_col, cv.inputs['A'])
    nt.links.new(gn.outputs['Color'], cv.inputs['B'])
    clay_c = cv.outputs['Result']
    slip_rgb = nt.nodes.new('ShaderNodeRGB'); slip_rgb.outputs[0].default_value = L.hex_lin('#0E0B0A')
    # brush streaks: fine marks running round the plate (stretched along the angle)
    cmb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(mth('MULTIPLY', r, v1=3000.0), cmb.inputs['X']); nt.links.new(mth('MULTIPLY', phi, v1=3.0), cmb.inputs['Y'])
    st = nt.nodes.new('ShaderNodeTexNoise'); st.inputs['Scale'].default_value = 1.0; st.inputs['Detail'].default_value = 4.0
    nt.links.new(cmb.outputs[0], st.inputs['Vector'])
    sv = L.mix_rgb(nt, 'MULTIPLY', 0.45); nt.links.new(slip_rgb.outputs[0], sv.inputs['A']); nt.links.new(st.outputs['Color'], sv.inputs['B'])
    def mix(fac, a, bcol):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(fac, mx.inputs['Factor']); nt.links.new(a, mx.inputs['A']); nt.links.new(bcol, mx.inputs['B']); return mx.outputs['Result']
    groove_clay = L.mix_rgb(nt, 'MULTIPLY', 1.0); nt.links.new(clay_c, groove_clay.inputs['A'])
    groove_clay.inputs['B'].default_value = (0.82, 0.78, 0.76, 1)
    base = mix(slip_mask, clay_c, sv.outputs['Result'])
    col = mix(show, base, groove_clay.outputs['Result'])
    nt.links.new(col, b.inputs['Base Color'])
    rough = mth('ADD', mth('MULTIPLY', slip_mask, v1=-0.08), v1=0.88)    # slip has a soft satin sheen, bare clay is matte
    rough = mth('ADD', rough, mth('MULTIPLY', show, v1=0.18))
    nt.links.new(rough, b.inputs['Roughness'])
    # surface: groove depth + clay grain + brush streaks
    h = mth('ADD', mth('MULTIPLY', dshow, v1=-1.0), mth('MULTIPLY', gn.outputs['Fac'], v1=0.06))
    h = mth('ADD', h, mth('MULTIPLY', mth('MULTIPLY', st.outputs['Fac'], slip_mask), v1=0.10))
    h = mth('ADD', h, mth('MULTIPLY', mth('MULTIPLY', mth('MULTIPLY', ridge, mth('SUBTRACT', v0=1.0, bb=covered)), well), v1=0.22))
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.0007
    nt.links.new(h, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.18
    return m

def lathe(name, prof, seg=160, mat=None):
    bm = bmesh.new(); rings = []
    for k in range(seg):
        a = 2 * math.pi * k / seg; ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) if r > 1e-9 else None for r, z in prof])
    centre = {}
    for j, (r, z) in enumerate(prof):
        if r <= 1e-9: centre[j] = bm.verts.new((0, 0, z))
    for k in range(seg):
        A_, B_ = rings[k], rings[(k + 1) % seg]
        for j in range(len(prof) - 1):
            a0 = A_[j] or centre[j]; a1 = A_[j + 1] or centre[j + 1]; b0 = B_[j] or centre[j]; b1 = B_[j + 1] or centre[j + 1]
            vs = [a0, b0, b1, a1]; uniq = []
            for v in vs:
                if v not in uniq: uniq.append(v)
            if len(uniq) >= 3: bm.faces.new(uniq)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); L.smooth_mesh(me)
    return L.link(name, me, mat)

plate_m = mat_plate()
plate_prof = [(0.0, WELL_Z), (0.030, WELL_Z), (0.060, WELL_Z), (0.080, WELL_Z), (WELL_R - 0.001, WELL_Z + 0.0001), (WELL_R + 0.0015, WELL_Z + 0.0012),
              (0.0895, 0.0132), (0.0925, 0.0141), (0.0948, 0.0130), (0.0952, 0.0105), (0.0935, 0.0040), (0.0905, 0.0006), (0.084, 0.0), (0.0, 0.0)]
plate = lathe('Plate', plate_prof, mat=plate_m)
plate_piv = L.empty('Plate_Turn'); plate.parent = plate_piv; plate.location = (0, 0, 0)

# banding wheel (cast aluminium head, turns with the plate), on a pale plaster bench
alu = L.mat_metal('Wheel_Cast_Aluminium', '#A9ABAD', rough=(0.30, 0.45), aniso=0.6, recess_hex='#4A4B4D')
head = lathe('Wheel_Head', [(0.0, 0.0), (0.105, 0.0), (0.110, 0.003), (0.112, 0.010), (0.108, 0.014), (0.0, 0.014)], mat=alu)
head.parent = plate_piv; head.location = (0, 0, -0.014)
foot = lathe('Wheel_Foot', [(0.0, 0.0), (0.075, 0.0), (0.078, 0.006), (0.030, 0.030), (0.024, 0.074), (0.0, 0.074)], mat=alu)
foot.location = (0, 0, 0.0)
plate_piv.location = (0, 0, PZ)
L.bake_transform(plate_piv, lambda f: (None, (0, 0, alpha(f)), None), 1, F + 1)

bench = L.mat_simple('Bench_Plaster', '#B7B8B6', 0.85, noise_scale=180, bump_s=0.25, var=0.12)     # pale grey plaster bench
L.sock(bench.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.1
top = L.box('Bench_Top', 2.4, 2.4, 0.04, bench, bevel=0.003); top.location = (0, 0.55, -0.02)

# loop tool: walnut handle, brass ferrule, steel ribbon loop; the loop's lower edge is the cutting point
walnut = L.mat_pbr(c, 'Tool_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Tool_Walnut'), scale=6.0, normal=0.5,
                   tint=L.hex_lin('#3A2416'), rough_mul=1.1)
brass = L.mat_metal('Tool_Brass', '#C9A055', rough=(0.22, 0.32), aniso=0.0, recess_hex='#5E4520')
steel = L.mat_metal('Tool_Steel', '#B8BCC0', rough=(0.18, 0.28), aniso=0.3, recess_hex='#40444A')
tool = L.empty('Tool')
TILT = math.radians(34)
hd = L.cyl('Tool_Handle', 0.0065, 0.120, 32, walnut, r2=0.0050)
hd.parent = tool; hd.rotation_euler = (0, math.radians(90) - TILT, 0)
hd.location = (math.cos(TILT) * (0.030 + 0.060), 0, math.sin(TILT) * (0.030 + 0.060))
fe = L.cyl('Tool_Ferrule', 0.0055, 0.018, 32, brass)
fe.parent = tool; fe.rotation_euler = hd.rotation_euler
fe.location = (math.cos(TILT) * 0.024, 0, math.sin(TILT) * 0.024)
shank = L.cyl('Tool_Shank', 0.0013, 0.020, 16, steel)
shank.parent = tool; shank.rotation_euler = hd.rotation_euler
shank.location = (math.cos(TILT) * 0.010, 0, math.sin(TILT) * 0.010 + 0.0008)
bpy.ops.mesh.primitive_torus_add(major_radius=0.0032, minor_radius=0.00055, major_segments=36, minor_segments=10)
lp = bpy.context.active_object; lp.name = 'Tool_Loop'; lp.data.materials.append(steel)
lp.parent = tool; lp.rotation_euler = (math.radians(90), 0, 0); lp.location = (0.0, 0, 0.0032 - 0.0003)
TOOL_Z = PZ + WELL_Z
L.bake_transform(tool, lambda f: ((tool_state(f)[0], tool_state(f)[1], TOOL_Z + tool_state(f)[2]), None, None), 1, F + 1)

# hake brush: wide flat brush of goat hair in a bamboo-and-walnut stock, lying along the radius on the left
brush = L.empty('Brush')
hair = L.mat_simple('Brush_Goat_Hair', '#D9CDB5', 0.75, noise_scale=1800, bump_s=0.5, var=0.25)
_hn = hair.node_tree.nodes
for _n in _hn:
    if _n.type == 'TEX_NOISE':
        _mp = hair.node_tree.nodes.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value = (1.0, 1.0, 0.04)   # strands run down the brush
        _tc = hair.node_tree.nodes.new('ShaderNodeTexCoord')
        hair.node_tree.links.new(_tc.outputs['Object'], _mp.inputs['Vector']); hair.node_tree.links.new(_mp.outputs['Vector'], _n.inputs['Vector'])
wet = L.mat_simple('Brush_Slip_Wet_Tips', '#1A1513', 0.25, noise_scale=1500, bump_s=0.3, var=0.15)
stock = L.box('Brush_Stock', 0.090, 0.007, 0.040, walnut, bevel=0.0020); stock.parent = brush      # flat hake paddle
stock.location = (-0.046, 0, 0.043)
bristles = L.box('Brush_Bristles', 0.086, 0.005, 0.022, hair, bevel=0.0012); bristles.parent = brush; bristles.location = (-0.046, 0, 0.013)
tips = L.box('Brush_Tips_Slip', 0.086, 0.0052, 0.006, wet, bevel=0.0010); tips.parent = brush; tips.location = (-0.046, 0, 0.0028)
L.engrave_brand(c, stock, (-0.046, -0.0036, 0.047), (math.radians(90), 0, 0), size=0.0068, depth=0.0005, style='inlay', parent=brush,
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))
L.bake_transform(brush, brush_tf, 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
NOTES = [0, 4, 7, 12]
events = []
for k, s0 in enumerate(starts):
    events.append({'frame': fr(s0), 'type': 'tool_touch', 'intensity': 0.55, 'pan': 0.4})
    for j in range(4):
        events.append({'frame': fr(s0 + 2 + j * REV / 4), 'type': 'carve_scrape', 'intensity': 0.55, 'pan': 0.35})
    events.append({'frame': fr(s0 + REV - 1), 'type': 'ring_note', 'intensity': 0.55, 'pitch': 2 ** (NOTES[k] / 12)})
events.append({'frame': fr(BRUSH1 + 30), 'type': 'brush_rest', 'intensity': 0.45, 'pan': 0.0})
events.append({'frame': fr(CARVE1 + 1), 'type': 'tool_lift', 'intensity': 0.45, 'pan': 0.4})
events.append({'frame': fr(CARVE1 + 12), 'type': 'plate_chime', 'intensity': 0.7})
events.append({'frame': fr(F - 1), 'type': 'brush_down', 'intensity': 0.6, 'pan': -0.4})
for j in range(4):
    events.append({'frame': fr(BRUSH0 + 2 + j * 10), 'type': 'brush_swish', 'intensity': 0.5, 'pan': -0.4})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L._area('Softbox_Key', 9.0, 0.9, L.kelvin(5200), (-0.35, -0.30, 0.55), (0.0, 0.0, PZ), size_y=0.6)
L._area('Fill_Front', 1.2, 0.6, L.kelvin(5600), (0.15, -0.60, 0.25), (0.0, 0.0, PZ), size_y=0.3)
L._area('Rim_Warm', 4.0, 0.4, (1.0, 0.82, 0.64), (0.30, 0.45, 0.35), (0.0, 0.0, PZ), size_y=0.15)
bpy.data.lights['Rim_Warm'].spread = math.radians(70)
L.world(color=(0.010, 0.010, 0.010), strength=1.0)
L.camera(c, target=(0.010, -0.010, PZ + WELL_Z), az_deg=-90, el_deg=66, dist=0.40, lens=60, fstop=14.0)
bpy.data.objects['Focus'].location = (0.0, -0.02, PZ + WELL_Z)

L.finish(c, events, {'loop_max_error': err, 'motion': 'banding wheel 10 turns/loop; tool and brush keyed; reveal = keyed shader values'},
         skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Plate_Slip'))
