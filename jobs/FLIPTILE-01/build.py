"""FLIPTILE-01 — Flip-Tile Field (satisfy.exe factory job). Seamless 10 s loop.

135 two-faced tiles (book-matched walnut on one face, brushed brass on the other) sit on polished steel axles in a
walnut tray lined with black felt. Hidden programs flip the whole field in sequence, like PINART-01's pin waves but
rigid and precise: a diagonal sweep to brass (hook, frame 1), a ripple from the centre back to walnut, a spiral that
winds in to brass, then row-by-row cascade back to walnut. Each flip is a 180-degree half-turn with a tiny settle; every
tile makes exactly 4 half-turns per loop (2 full turns, always the same direction), so frame 301 == frame 1.
'satisfy.exe' is engraved (dark fill) into a brass plate set in the tray's front rail.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=5150)
M = 0.001
NX, NY = 9, 15
P = 22.0                                  # pitch (mm)
TS, TT = 20.2, 3.2                        # tile size, thickness (mm)
AXZ = 11.0                                # axle height above felt (mm)
OFFSET = 262                              # frame 1 = the diagonal sweep is already running (hook)
DUR = 13                                  # frames per half-turn

ix, iy = np.meshgrid(np.arange(NX), np.arange(NY))
ix, iy = ix.ravel(), iy.ravel()
X = (ix - (NX - 1) / 2) * P
Y = (iy - (NY - 1) / 2) * P
R = np.sqrt(X ** 2 + Y ** 2)
TH = (np.arctan2(Y, X) + math.pi) / (2 * math.pi)

# ---------------- programs: start time of each tile's flip (loop time tau, frames) ----------------
def rank(v):
    v = np.asarray(v, float); return (v - v.min()) / (v.max() - v.min())
PROGS = [
    (0.0, 60.0, rank(X * 0.55 - Y)),                                 # diagonal sweep (front-left -> back-right)
    (78.0, 48.0, rank(R)),                                            # ripple from the centre
    (148.0, 66.0, rank(1 - (R / R.max()) * 0.75 + TH * 0.25)),        # spiral winding inward
    (232.0, 44.0, rank(-Y + 0.0001 * X)),                             # row cascade from the back to the front
]
STARTS = np.stack([t0 + span * r for t0, span, r in PROGS], 1)      # (N, 4)
assert (np.diff(np.concatenate([STARTS, STARTS[:, :1] + F], 1), axis=1) > DUR + 2).all()

def ease(x):
    x = np.clip(x, 0.0, 1.0)
    base = x * x * x * (x * (6 * x - 15) + 10)
    return base + 0.10 * np.sin(np.pi * x) ** 2 * (x - 0.35)         # quick start, gentle settle into the stop

def angle(tau):
    """Cumulative angle (rad) of every tile at unwrapped loop time tau."""
    k, t = divmod(tau, F)
    a = 4 * k * math.pi
    for j in range(4):
        a = a + math.pi * ease((t - STARTS[:, j]) / DUR)
    return a

# ---------------- materials ----------------
def tile_walnut():
    tex = L.polyhaven(c, 'natural_walnut_veneer')
    if not tex:
        return L.mat_wood_proc('Tile_Walnut')
    m, nt, b = L.nodes_mat('Tile_Walnut')
    tc = nt.nodes.new('ShaderNodeTexCoord'); oi = nt.nodes.new('ShaderNodeObjectInfo')
    off = nt.nodes.new('ShaderNodeVectorMath'); off.operation = 'MULTIPLY_ADD'
    off.inputs[1].default_value = (3.1, 1.7, 0.0)                    # per-tile random offset: no repeated grain
    nt.links.new(oi.outputs['Random'], off.inputs[2]); nt.links.new(tc.outputs['Object'], off.inputs[0])
    off.inputs[0].default_value = (0, 0, 0)
    sc_ = nt.nodes.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; sc_.inputs['Scale'].default_value = 9.0
    nt.links.new(tc.outputs['Object'], sc_.inputs[0])
    add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'
    rnd = nt.nodes.new('ShaderNodeCombineXYZ')
    mr1 = nt.nodes.new('ShaderNodeMath'); mr1.operation = 'MULTIPLY'; mr1.inputs[1].default_value = 3.1
    mr2 = nt.nodes.new('ShaderNodeMath'); mr2.operation = 'MULTIPLY'; mr2.inputs[1].default_value = 7.3
    nt.links.new(oi.outputs['Random'], mr1.inputs[0]); nt.links.new(oi.outputs['Random'], mr2.inputs[0])
    nt.links.new(mr1.outputs[0], rnd.inputs['X']); nt.links.new(mr2.outputs[0], rnd.inputs['Y'])
    nt.links.new(sc_.outputs['Vector'], add.inputs[0]); nt.links.new(rnd.outputs['Vector'], add.inputs[1])
    nt.nodes.remove(off)
    def img(path, nc):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True)
        n.projection = 'BOX'; n.projection_blend = 0.2
        if nc: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(add.outputs['Vector'], n.inputs['Vector']); return n
    d = img(tex['diff'], False)
    mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin('#9A6844')
    nt.links.new(d.outputs['Color'], mx.inputs['A']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    if 'rough' in tex:
        r = img(tex['rough'], True)
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 0.7
        nt.links.new(r.outputs['Color'], mm.inputs[0]); nt.links.new(mm.outputs[0], b.inputs['Roughness'])
    if 'nor' in tex:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
        nt.links.new(img(tex['nor'], True).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    s = L.sock(b, 'Coat Weight', 'Clearcoat')
    if s: s.default_value = 0.25                                     # oiled satin finish
    return m

def tile_brass():
    m, nt, b = L.nodes_mat('Tile_Brass')
    b.inputs['Metallic'].default_value = 1.0
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = L.hex_lin('#C8924A')
    ramp.color_ramp.elements[1].color = L.hex_lin('#D6A85E')                # slight per-tile alloy/patina variation
    nt.links.new(oi.outputs['Random'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'UV_MAP' if False else 'RADIAL'; tg.axis = 'X'
    nt.links.new(tg.outputs['Tangent'], b.inputs['Tangent'])
    a = L.sock(b, 'Anisotropic')
    if a: a.default_value = 0.55
    # handling smudges and micro-roughness, offset per tile (Object Info random) so no two tiles share a pattern
    tc = nt.nodes.new('ShaderNodeTexCoord'); va = nt.nodes.new('ShaderNodeVectorMath'); va.operation = 'ADD'
    cx = nt.nodes.new('ShaderNodeCombineXYZ'); mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = 13.7
    nt.links.new(oi.outputs['Random'], mr.inputs[0]); nt.links.new(mr.outputs[0], cx.inputs['X']); nt.links.new(mr.outputs[0], cx.inputs['Y'])
    nt.links.new(tc.outputs['Object'], va.inputs[0]); nt.links.new(cx.outputs['Vector'], va.inputs[1])
    sm = nt.nodes.new('ShaderNodeTexNoise'); sm.inputs['Scale'].default_value = 60.0; sm.inputs['Detail'].default_value = 3.0
    nt.links.new(va.outputs['Vector'], sm.inputs['Vector'])
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = 0.45; rm.inputs['From Max'].default_value = 0.85
    rm.inputs['To Min'].default_value = 0.21; rm.inputs['To Max'].default_value = 0.28
    nt.links.new(sm.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
    mn = nt.nodes.new('ShaderNodeTexNoise'); mn.inputs['Scale'].default_value = 2200.0; mn.inputs['Detail'].default_value = 4.0
    nt.links.new(va.outputs['Vector'], mn.inputs['Vector'])
    bp = L.bump(nt, mn.outputs['Fac'], 0.04, 0.0002); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

walnut_t = tile_walnut()
brass_t = tile_brass()
edge = L.mat_simple('Tile_Edge', '#2A1E16', 0.5, noise_scale=300, var=0.2)
steel = L.mat_metal('Axle_Steel', '#C2C6CB', rough=(0.12, 0.2), aniso=0.6, recess_hex='#505256')
felt = L.mat_simple('Felt_Black', '#121212', 0.95, noise_scale=1500, bump_s=0.3, var=0.25)
brass_p = L.mat_metal('Brass_Plate', '#C8A15A', rough=(0.30, 0.40), aniso=0.2, recess_hex='#4A3820')
engr = L.mat_simple('Engraving_Black', '#15120E', 0.6)
walnut = L.mat_pbr(c, 'Walnut_Tray', 'natural_walnut_veneer', L.mat_wood_proc, scale=6.0, tint=L.hex_lin('#8A5C3E'), normal=0.8)

# ---------------- tray ----------------
W_in, H_in = NX * P + 2.0, NY * P + 2.0
RW, RH = 16.0, 22.0                                  # rail width, height (mm)
desk_m = L.mat_pbr(c, 'Walnut_Desk', 'natural_walnut_veneer', L.mat_wood_proc, scale=2.5, tint=L.hex_lin('#5A3C2A'), normal=0.8)
tb = L.box('Desk', 1.6, 1.6, 0.04, desk_m, bevel=0.002); tb.location = (0, 0.2, -0.0215)
leather = L.mat_pbr(c, 'Leather_Blotter', 'brown_leather', lambda: L.mat_simple('Leather_Blotter', '#1E1612', 0.55, noise_scale=600, bump_s=0.3, var=0.3),
                    scale=9.0, tint=L.hex_lin('#4A3024'), normal=0.5)
bl = L.box('Blotter', 0.42, 0.62, 0.003, leather, bevel=0.0012, segments=3); bl.location = (0, 0.03, -0.0015)
base = L.box('Tray_Base', (W_in + 2 * RW) * M, (H_in + 2 * RW) * M, 0.008, walnut, bevel=0.0015); base.location = (0, 0, 0.004)
fl = L.box('Felt', W_in * M, H_in * M, 0.0015, felt); fl.location = (0, 0, 0.00875)
FZ = 0.0095                                         # felt surface
for name, sx, sy, lx, ly in (('Rail_N', W_in + 2 * RW, RW, 0, H_in / 2 + RW / 2), ('Rail_S', W_in + 2 * RW, RW, 0, -H_in / 2 - RW / 2),
                             ('Rail_E', RW, H_in, W_in / 2 + RW / 2, 0), ('Rail_W', RW, H_in, -W_in / 2 - RW / 2, 0)):
    r = L.box(name, sx * M, sy * M, RH * M, walnut, bevel=0.0018, segments=4); r.location = (lx * M, ly * M, 0.008 + RH * M / 2)
# brass plate inset in the front rail top + engraved brand
TOPZ = 0.008 + RH * M
pl = L.box('Brand_Plate', 0.080, 0.0122, 0.0012, brass_p, bevel=0.0003); pl.location = (0, (-H_in / 2 - RW / 2) * M, TOPZ + 0.0002)
lbl = L.text('Brand', 'satisfy.exe', 0.0090, 0.0003, engr); lbl.location = (0, (-H_in / 2 - RW / 2) * M - 0.0002, TOPZ + 0.00072)
for sx in (-1, 1):
    s_ = L.cyl(f'Plate_Screw_{sx}', 0.0010, 0.0004, 16, brass_p); s_.location = (sx * 0.0355, (-H_in / 2 - RW / 2) * M, TOPZ + 0.0009)

# axles: one polished steel rod per row, through both side rails, with small brass bushings
AZ = FZ + AXZ * M
for j in range(NY):
    y = (j - (NY - 1) / 2) * P * M
    ax = L.cyl(f'Axle_{j}', 0.0011, (W_in + RW) * M, 24, steel); ax.rotation_euler = (0, math.radians(90), 0); ax.location = (0, y, AZ)
    for sx in (-1, 1):
        bu = L.cyl(f'Bush_{j}_{sx}', 0.0022, 0.0016, 24, brass_p); bu.rotation_euler = (0, math.radians(90), 0)
        bu.location = (sx * (W_in / 2 - 0.4) * M, y, AZ)

# ---------------- tiles ----------------
def tile_mesh():
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(TS * M, TS * M, TT * M), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.00045, segments=2, affect='EDGES')
    me = bpy.data.meshes.new('Tile'); bm.to_mesh(me); bm.free()
    me.materials.append(walnut_t); me.materials.append(brass_t); me.materials.append(edge)
    for p in me.polygons:
        n = p.normal
        p.material_index = 0 if n.z > 0.9 else (1 if n.z < -0.9 else 2)
        p.use_smooth = abs(n.z) < 0.9
    return me
tme = tile_mesh()
tiles = []
rng = np.random.default_rng(7)
for i in range(len(X)):
    t = L.link(f'Tile_{i:03d}', tme.copy() if False else tme)
    t.location = (X[i] * M, Y[i] * M, AZ)
    t.rotation_euler = (0, 0, float(rng.normal(0, 0.004)))        # hand-fitted: tiny yaw variation
    tiles.append(t)

# ---------------- animation ----------------
for f in range(1, F + 2):
    a = angle(f - 1 + OFFSET)
    for i, t in enumerate(tiles):
        t.rotation_euler[0] = float(a[i]); t.keyframe_insert('rotation_euler', index=0, frame=f)
for t in tiles:
    L.set_interp(t, 'LINEAR')

# ---------------- events ----------------
events = []
for j, (t0, span, _) in enumerate(PROGS):
    lands = STARTS[:, j] + DUR * 0.8                              # tile seats against the stop
    for fl_ in range(int(t0), int(t0 + span + DUR + 2)):
        sel = (lands >= fl_) & (lands < fl_ + 1)
        n = int(sel.sum())
        if n:
            f = (fl_ - OFFSET) % F + 1
            pan = float(np.clip(X[sel].mean() / 100.0, -1, 1))
            events.append({'frame': float(f), 'type': f'tap_{j}', 'intensity': float(min(1.0, 0.35 + n / 10)), 'pan': pan})
    f = (int(t0) - OFFSET) % F + 1
    events.append({'frame': float(f), 'type': 'sweep', 'intensity': 0.5})

# ---------------- light, camera ----------------
L.rig_theatre_spot(c, key_loc=(-0.38, 0.30, 0.62), energy=110.0, spot_deg=46, blend=0.5, bounce=0.8, rim=4.0, exposure=-0.5,
                   target=(0, 0, 0.01), dark_world=0.004)
L.hdri(c, 'music_hall_01', strength=0.40, rot_deg=320)
bpy.data.objects['Rim_Cool'].visible_glossy = False         # its reflection made a blown square on the stone
L.camera(c, target=(0, 0.004, 0.012), az_deg=-90, el_deg=58, dist=0.60, lens=70, fstop=8.0)

L.finish(c, events, skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Tile_'), extra_assets={'tiles': int(len(X)), 'loop': '4 half-turns per tile per loop, same direction'})
