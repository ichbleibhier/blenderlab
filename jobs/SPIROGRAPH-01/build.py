"""SPIROGRAPH-01 - Spirograph Scroll (satisfy.exe factory job).

A strip of cream cotton paper runs between two walnut rollers on an oak drawing table. On it sits a walnut ring with
96 internal teeth; a maple gear with 60 teeth rolls inside it, pushed round by a brass arm on a centre pivot. A
deep-blue ink pen stands in one of the gear's holes. The video opens with the rig lowering onto fresh paper as the last
drawing rolls away. Then the arm drives the gear round five times; the pen draws a continuous line that closes into
an eight-petal rosette (payoff, held 1.5 s). The rig lifts on its hinge and the rollers wind the paper on by one page,
carrying the drawing away and bringing blank paper in (reset). Every revolution ends with a soft tick and a note.

The ink is an exact reveal: at build time the pen path is sampled and rasterised into a draw-time map (the moment the
pen first passed each point); the shader shows ink where that time is already past. Rigid keys + keyed shader values.
T1. 10 s.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=6262)

T_RING, T_GEAR = 96, 42
MOD = 0.0010                                # tooth module (m per tooth of radius*2/teeth)
R_RING = T_RING * MOD                       # pitch radius of the ring's internal teeth (0.096 m)
R_GEAR = T_GEAR * MOD                       # 0.060 m
D_PEN = 0.034                               # pen hole offset from the gear centre
TURNS = T_GEAR // math.gcd(T_RING, T_GEAR)  # arm turns until the curve closes (7)
PETALS = T_RING // math.gcd(T_RING, T_GEAR) # (16)
PAPER_Z = 0.020                             # paper top surface
PAGE = 0.33                                 # paper advance per loop (the old drawing ends up under the far roller)

# ---------------- timing (program frames) ----------------
SCROLL0, SCROLL1 = 0, 34                    # paper winds on by one page
LOWER0, LOWER1 = 26, 40                     # rig lowers onto the new page
DRAW0 = 42
DRAW1 = DRAW0 + 26 * TURNS                  # 26 frames per arm turn
LIFT0, LIFT1 = None, None                   # set below: the rig swings up right after the last turn
OFF = 14                                    # frame 1 = program frame 14: paper rolling, rig coming down
LIFT0, LIFT1 = DRAW1 + 4, DRAW1 + 24
assert F - LIFT1 >= 45

def g_of(f): return (f - 1 + OFF) % F
def theta_of(g):
    """Arm angle (rad): eases in and out of the five turns."""
    if g <= DRAW0: return 0.0
    if g >= DRAW1: return TURNS * 2 * math.pi
    u = (g - DRAW0) / (DRAW1 - DRAW0)
    e = u - math.sin(2 * math.pi * u) / (2 * math.pi) * 0.18          # gentle ease at both ends, never stops mid-way
    return TURNS * 2 * math.pi * e
def gear_centre(th): return ((R_RING - R_GEAR) * math.cos(th), (R_RING - R_GEAR) * math.sin(th))
def gear_spin(th): return -th * (R_RING - R_GEAR) / R_GEAR         # rolls without slipping inside the ring
def pen_xy(th):
    cx, cy = gear_centre(th); a = gear_spin(th)
    return cx + D_PEN * math.cos(a), cy + D_PEN * math.sin(a)
def draw_s(f):
    """Fraction of the line drawn (0..1); the finished drawing is shown until the paper carries it away."""
    g = g_of(f)
    if g < DRAW0: return 1.0 if g < SCROLL1 else 0.0
    return theta_of(g) / (TURNS * 2 * math.pi)
def scroll(f):
    """Paper offset (m) along +y: the current page slides right by PAGE, then everything snaps back with a blank page."""
    g = g_of(f)
    if g < SCROLL1: return PAGE * L.ease_io((g - SCROLL0) / (SCROLL1 - SCROLL0))
    return 0.0
def rig_lift(f):
    g = g_of(f)
    if g >= LIFT0: return L.ease_io(min(1.0, (g - LIFT0) / (LIFT1 - LIFT0)))
    if g < LOWER0: return 1.0
    if g < LOWER1: return 1.0 - L.ease_io((g - LOWER0) / (LOWER1 - LOWER0))
    return 0.0

def loop_state(f):
    th = theta_of(g_of(f))
    return [draw_s(f) if g_of(f) >= SCROLL1 else 1.0, scroll(f) % PAGE, rig_lift(f), math.cos(th), math.sin(th), math.cos(gear_spin(th)), math.sin(gear_spin(th))]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
assert abs(gear_spin(TURNS * 2 * math.pi) % (2 * math.pi)) < 1e-9 or abs(gear_spin(TURNS * 2 * math.pi) % (2 * math.pi) - 2 * math.pi) < 1e-9

# ---------------- the draw-time map ----------------
MAP_N = 2048
MAP_R = 0.094                               # covers [-MAP_R, MAP_R]^2 around the ring centre
INK_W = 0.00085                             # half width of the ink line
def raster_drawtime():
    n = 60000
    ths = np.linspace(0.0, TURNS * 2 * math.pi, n)
    cx = (R_RING - R_GEAR) * np.cos(ths); cy = (R_RING - R_GEAR) * np.sin(ths)
    a = -ths * (R_RING - R_GEAR) / R_GEAR
    px = cx + D_PEN * np.cos(a); py = cy + D_PEN * np.sin(a)
    t = ths / (TURNS * 2 * math.pi)
    tm = np.full((MAP_N, MAP_N), 2.0, np.float32)
    pxs = MAP_R * 2 / MAP_N
    rad = int(math.ceil(INK_W / pxs)) + 1
    ix = ((px + MAP_R) / pxs).astype(np.int64); iy = ((py + MAP_R) / pxs).astype(np.int64)
    for dy in range(-rad, rad + 1):
        for dx in range(-rad, rad + 1):
            jx = ix + dx; jy = iy + dy
            cxp = (jx + 0.5) * pxs - MAP_R; cyp = (jy + 0.5) * pxs - MAP_R
            ok = (np.hypot(cxp - px, cyp - py) <= INK_W) & (jx >= 0) & (jx < MAP_N) & (jy >= 0) & (jy < MAP_N)
            np.minimum.at(tm, (jy[ok], jx[ok]), t[ok].astype(np.float32))
    hi = np.floor(np.clip(tm, 0, 1) * 255.0) / 255.0
    lo = np.clip(tm * 255.0 - np.floor(tm * 255.0), 0, 1)
    ink = (tm <= 1.0).astype(np.float32)
    img = bpy.data.images.new('Spiro_DrawTime', MAP_N, MAP_N, alpha=False)
    pix = np.zeros((MAP_N, MAP_N, 4), np.float32)
    pix[..., 0] = hi; pix[..., 1] = lo; pix[..., 2] = ink; pix[..., 3] = 1.0
    img.pixels.foreach_set(pix.ravel())          # row 0 = y min (Blender's bottom row)
    path = str(c.root / 'cache' / 'spiro_drawtime.png')
    img.filepath_raw = path; img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)
    img = bpy.data.images.load(path); img.colorspace_settings.name = 'Non-Color'; img.pack()
    return img
DT_IMG = raster_drawtime()

# ---------------- materials ----------------
def mat_paper():
    m, nt, b = L.nodes_mat('Paper_Cotton_Ink')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs['Vector'])
    def mth(op, a=None, bb=None, v0=None, v1=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        elif v0 is not None: n.inputs[0].default_value = v0
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    def val(name, fn):
        v = nt.nodes.new('ShaderNodeValue'); v.name = v.label = name
        for f in range(1, F + 2):
            v.outputs[0].default_value = fn(f); v.outputs[0].keyframe_insert('default_value', frame=f)
        return v.outputs[0]
    S = val('draw_s', draw_s); OX = val('scroll', scroll)
    u = mth('SUBTRACT', sx.outputs['Y'], OX)                      # paper coordinate along the strip: moves with the paper
    v = sx.outputs['X']
    cm = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(mth('ADD', mth('MULTIPLY', v, v1=0.5 / MAP_R), v1=0.5), cm.inputs['X'])
    nt.links.new(mth('ADD', mth('MULTIPLY', u, v1=0.5 / MAP_R), v1=0.5), cm.inputs['Y'])
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = DT_IMG; im.interpolation = 'Closest'; im.extension = 'CLIP'
    nt.links.new(cm.outputs[0], im.inputs['Vector'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(im.outputs['Color'], sp.inputs['Color'])
    tdraw = mth('ADD', sp.outputs['Red'], mth('DIVIDE', sp.outputs['Green'], v1=255.0))
    ink = mth('MULTIPLY', mth('GREATER_THAN', sp.outputs['Blue'], v1=0.5), mth('LESS_THAN', tdraw, bb=mth('ADD', S, v1=1e-5)))
    # cotton fibre texture, periodic along the strip so the page snap-back is invisible
    per = 2 * math.pi / PAGE
    cc = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(mth('MULTIPLY', mth('COSINE', mth('MULTIPLY', u, v1=per)), v1=PAGE / (2 * math.pi)), cc.inputs['X'])
    nt.links.new(mth('MULTIPLY', mth('SINE', mth('MULTIPLY', u, v1=per)), v1=PAGE / (2 * math.pi)), cc.inputs['Y'])
    nt.links.new(v, cc.inputs['Z'])
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 420.0; ns.inputs['Detail'].default_value = 10.0
    nt.links.new(cc.outputs[0], ns.inputs['Vector'])
    paper_c = L.mix_rgb(nt, 'MULTIPLY', 0.10); paper_c.inputs['A'].default_value = L.hex_lin('#EFE6D2')
    nt.links.new(ns.outputs['Color'], paper_c.inputs['B'])
    inkc = nt.nodes.new('ShaderNodeRGB'); inkc.outputs[0].default_value = L.hex_lin('#16255E')
    # ink soaks a little unevenly into the cotton
    inkv = L.mix_rgb(nt, 'MULTIPLY', 0.25); nt.links.new(inkc.outputs[0], inkv.inputs['A']); nt.links.new(ns.outputs['Color'], inkv.inputs['B'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(ink, mx.inputs['Factor']); nt.links.new(paper_c.outputs['Result'], mx.inputs['A']); nt.links.new(inkv.outputs['Result'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    nt.links.new(mth('ADD', mth('MULTIPLY', ink, v1=-0.35), v1=0.85), b.inputs['Roughness'])     # wet ink has a slight sheen
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.0003
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    L.sock(b, 'Subsurface Weight', 'Subsurface').default_value = 0.08
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.2
    return m

def tex_wood(name, asset, tint, fb, scale=4.0):
    m = L.mat_pbr(c, name, asset, lambda: L.mat_simple(name, fb, 0.5), scale=scale, normal=0.5, tint=L.hex_lin(tint), rough_mul=1.15)
    L.sock(m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
    return m
walnut = tex_wood('Walnut_Oiled', 'black_walnut_veneer_01', '#3A2418', '#3A2418')
maple = tex_wood('Maple_Gear', 'white_maple_veneer', '#EAD5B2', '#E3CFA8', scale=5.0)
oak = tex_wood('Table_Oak', 'natural_walnut_veneer', '#8A6A48', '#7A5A3A', scale=2.5)
brass = L.mat_metal('Arm_Brass', '#C9A055', rough=(0.22, 0.32), aniso=0.3, recess_hex='#5E4520')

# ---------------- geometry ----------------
def gear_outline(teeth, r_pitch, internal=False, tooth_h=0.0016, n_per=8):
    pts = []
    for k in range(teeth * n_per):
        a = 2 * math.pi * k / (teeth * n_per)
        w = math.cos(teeth * a)                                     # smooth involute-ish profile, good enough at this scale
        r = r_pitch + (tooth_h / 2) * (1 if w > 0 else -1) * min(1.0, abs(w) * 2.2)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts
def slab_from_outline(name, outer, holes, thick, mat):
    bm = bmesh.new()
    def loop(pts):
        return [bm.verts.new((x, y, 0.0)) for x, y in pts]
    vo = loop(outer)
    edges = [bm.edges.new((vo[i], vo[(i + 1) % len(vo)])) for i in range(len(vo))]
    for h in holes:
        vh = loop(h); edges += [bm.edges.new((vh[i], vh[(i + 1) % len(vh)])) for i in range(len(vh))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = L.link(name, me, mat)
    so = ob.modifiers.new('thick', 'SOLIDIFY'); so.thickness = thick; so.offset = 1.0
    bv = ob.modifiers.new('edge', 'BEVEL'); bv.width = 0.0003; bv.segments = 1; bv.limit_method = 'ANGLE'
    return ob
circ = lambda r, n=96, cx=0.0, cy=0.0: [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

# table and paper strip between two rollers
table = L.box('Drawing_Table', 1.6, 1.6, 0.03, oak, bevel=0.003); table.location = (0, 0.25, -0.015)
STRIP_W = 0.24
paper_m = mat_paper()
bpy.ops.mesh.primitive_plane_add(size=1.0); paper = bpy.context.active_object; paper.name = 'Paper_Strip'
paper.scale = (STRIP_W, 0.46, 1.0); bpy.ops.object.transform_apply(scale=True)
paper.location = (0, 0, PAPER_Z); paper.data.materials.append(paper_m)
bed = L.box('Paper_Bed', STRIP_W + 0.02, 0.48, PAPER_Z - 0.0005, walnut, bevel=0.002); bed.location = (0, 0, (PAPER_Z - 0.0005) / 2)
rollers = []
L.engrave_brand(c, bed, (STRIP_W / 2 + 0.005, -0.150, PAPER_Z - 0.0005), (0, 0, math.radians(90)), size=0.0050, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))      # holly inlay in the bed's right border, reads upward
for nm, y in (('Roller_Near', -0.255), ('Roller_Far', 0.255)):
    rp = L.empty(f'{nm}_Pivot'); rp.location = (0, y, PAPER_Z + 0.004)
    core = L.cyl(f'{nm}_Paper', 0.016, STRIP_W, 64, L.mat_simple('Paper_Roll', '#E9DFCA', 0.85, noise_scale=900, bump_s=0.15, var=0.08))
    core.rotation_euler = (0, math.radians(90), 0); core.parent = rp
    for s_ in (-1, 1):
        cap = L.cyl(f'{nm}_Cap_{s_}', 0.020, 0.010, 48, walnut); cap.rotation_euler = (0, math.radians(90), 0)
        cap.location = (s_ * (STRIP_W / 2 + 0.005), 0, 0); cap.parent = rp
    rollers.append(rp)
R_ROLL = 0.016
for rp in rollers:
    L.bake_transform(rp, lambda f: (None, (-scroll(f) / R_ROLL, 0, 0), None), 1, F + 1)    # winds exactly with the paper

# the rig: ring pinned through the paper, gear, arm, pen; hinged so it lifts for the paper change
rig = L.empty('Rig')
ring = slab_from_outline('Ring_Walnut', circ(0.122, 160), [gear_outline(T_RING, R_RING, internal=True)], 0.004, walnut)
ring.parent = rig; ring.location = (0, 0, 0.0002)
for k in range(3):
    a = math.radians(90 + 120 * k); pin = L.cyl(f'Ring_Pin_{k}', 0.0028, 0.0050, 24, brass); pin.parent = rig
    pin.location = (0.112 * math.cos(a), 0.112 * math.sin(a), 0.0045)
holes = [circ(0.0038, 32, 0.0, 0.0)]
for k, rr in enumerate((0.010, 0.016, 0.022, 0.028, 0.034)):
    a = math.radians(-40 * k); holes.append(circ(0.0021, 24, rr * math.cos(a), rr * math.sin(a)))
gear_piv = L.empty('Gear_Pivot'); gear_piv.parent = rig
gear = slab_from_outline('Gear_Maple', gear_outline(T_GEAR, R_GEAR), holes, 0.0032, maple); gear.parent = gear_piv
gear.rotation_euler = (0, 0, 0.0)
# pen sits in the D_PEN hole (rotate the gear so that hole lies at angle 0 of the gear frame)
gear.rotation_euler = (0, 0, math.radians(40 * 4))
pen = L.empty('Pen'); pen.parent = gear_piv; pen.location = (D_PEN, 0, 0)
barrel = L.cyl('Pen_Barrel', 0.0042, 0.085, 32, L.mat_simple('Pen_Black_Lacquer', '#0D0E12', 0.25, coat=0.6)); barrel.parent = pen; barrel.location = (0, 0, 0.0475)
band = L.cyl('Pen_Band', 0.0044, 0.006, 32, brass); band.parent = pen; band.location = (0, 0, 0.012)
tip = L.cyl('Pen_Tip', 0.0012, 0.006, 16, L.mat_simple('Pen_Felt_Tip', '#16255E', 0.6), r2=0.0004); tip.parent = pen; tip.location = (0, 0, 0.0028)
pivot = L.cyl('Arm_Pivot', 0.0065, 0.016, 40, brass); pivot.parent = rig; pivot.location = (0, 0, 0.008)
arm = L.empty('Arm'); arm.parent = rig
bar = L.box('Arm_Bar', R_RING - R_GEAR + 0.008, 0.0060, 0.0028, brass, bevel=0.0008); bar.parent = arm
bar.location = ((R_RING - R_GEAR) / 2, 0, 0.0115)
boss = L.cyl('Arm_Boss', 0.0050, 0.008, 32, brass); boss.parent = arm; boss.location = (R_RING - R_GEAR, 0, 0.0075)
# hinge: the rig is a lid hinged at the far side of the paper; it swings up and back to show the drawing
HINGE_Y = 0.132
hinge = L.empty('Rig_Hinge'); hinge.location = (0, HINGE_Y, PAPER_Z + 0.002)
rig.parent = hinge; rig.location = (0, -HINGE_Y, 0.0)
for s_ in (-1, 1):
    kn = L.cyl(f'Hinge_Knuckle_{s_}', 0.0045, 0.030, 32, brass); kn.rotation_euler = (0, math.radians(90), 0)
    kn.location = (s_ * 0.060, HINGE_Y, PAPER_Z + 0.004)
    leaf = L.box(f'Hinge_Leaf_{s_}', 0.026, 0.012, 0.0015, brass, bevel=0.0004); leaf.parent = rig
    leaf.location = (s_ * 0.060, HINGE_Y - 0.006 - 0.0, 0.0045)
arm_link = L.box('Rig_Spine', 0.010, HINGE_Y - 0.112, 0.004, walnut, bevel=0.001); arm_link.parent = rig
arm_link.location = (0, 0.112 + (HINGE_Y - 0.112) / 2, 0.002)
def rig_tf(f):
    u = rig_lift(f)
    return (None, (math.radians(-78) * u, 0, 0), None)
L.bake_transform(hinge, rig_tf, 1, F + 1)
def arm_tf(f):
    th = theta_of(g_of(f)); return (None, (0, 0, th), None)
L.bake_transform(arm, arm_tf, 1, F + 1)
def gear_tf(f):
    th = theta_of(g_of(f)); cx, cy = gear_centre(th)
    return ((cx, cy, 0.0004), (0, 0, gear_spin(th)), None)
L.bake_transform(gear_piv, gear_tf, 1, F + 1)

# ---------------- events ----------------
def fr(g): return int(round(g - OFF)) % F + 1
NOTES = [0, 2, 4, 7, 9, 12, 14]
events = []
for k in range(TURNS):
    gk = DRAW0 + 26 * (k + 1)
    events.append({'frame': fr(gk), 'type': 'turn_note', 'intensity': 0.55, 'pitch': 2 ** (NOTES[k] / 12)})
    for j in range(8):
        events.append({'frame': fr(DRAW0 + 26 * k + 3.25 * j + 2), 'type': 'gear_tick', 'intensity': 0.35, 'pan': 0.2 * math.cos(j)})
    for j in range(2):
        events.append({'frame': fr(DRAW0 + 26 * k + 13 * j + 4), 'type': 'pen_scratch', 'intensity': 0.5, 'pan': 0.0})
events.append({'frame': fr(DRAW0), 'type': 'pen_touch', 'intensity': 0.5})
events.append({'frame': fr(LIFT1 + 2), 'type': 'rosette_chime', 'intensity': 0.7})
events.append({'frame': fr(LIFT0), 'type': 'rig_lift', 'intensity': 0.5})
events.append({'frame': fr(F - 10), 'type': 'roller_click', 'intensity': 0.45})
for j in range(6):
    events.append({'frame': fr(SCROLL0 + 2 + 6 * j), 'type': 'paper_roll', 'intensity': 0.45})
events.append({'frame': fr(LOWER1), 'type': 'rig_down', 'intensity': 0.55})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(1.1, 0.55), window_loc=(-0.64, 1.92, 0.37), mullions=False,
                    kelvin_key=4800, exposure=0.6, target=(0, 0, PAPER_Z))
if 'Bounce_Card' in bpy.data.objects: bpy.data.objects['Bounce_Card'].visible_shadow = False
L._area('Key_Soft_Front', 1.6, 0.40, L.kelvin(5200), (0.0, -0.30, 0.60), (0.0, 0.0, PAPER_Z), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = False
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.20), (0, 0, PAPER_Z), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = math.radians(60)
L.camera(c, target=(0.0, 0.0, PAPER_Z), az_deg=-90, el_deg=80, dist=0.60, lens=50, fstop=14.0)
bpy.data.objects['Focus'].location = (0.0, -0.02, PAPER_Z)

L.finish(c, events, {'loop_max_error': err, 'motion': 'spirograph kinematics (hypotrochoid), keyed rig and paper scroll; ink = draw-time map'},
         skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Paper_Cotton'))
