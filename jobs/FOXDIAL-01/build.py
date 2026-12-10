"""FOXDIAL-01 - Fox Marquetry Dial (satisfy.exe factory job).

A round walnut dial holds a centre disc and five concentric marquetry rings on a charcoal felt bed, inside a brass
rim. Together the six parts carry ONE picture: a low-poly fox head in cherry and teak facets with maple cheeks and
walnut ears, eyes and nose, on a dark walnut field, every facet edged in holly stringing. The video opens with all six
parts spinning at different speeds in alternating directions: the fox is shredded into a whirl of wood. From the
outside in, each ring slows and seats with a soft wooden click and a climbing kalimba note; when the centre seats the
fox is whole (payoff, held 1.5 s, chime). Then the rings ease back into their spin one after another (a gradual
spin-up, no cut). Each part turns whole revolutions per loop, so the picture and the grain repeat exactly.
Rigid keyframes only. T1. 8 s (the 7-8 s completion test).
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 240
c = L.start(fps=FPS, frames=F, seed=9131)

NRING = 6                                   # ring 0 = centre disc, 5 = outer ring
R0, RW, RG = 0.0130, 0.0140, 0.0007         # centre radius, ring width, gap
TT = 0.008
NW = 16                                     # wedges per ring
PERIOD = 360.0 / NW * 4                     # woods cycle every 4 wedges: 90 degrees
radii = [(0.0, R0)] + [(R0 + RG + k * (RW + RG), R0 + RG + k * (RW + RG) + RW) for k in range(NRING - 1)]
R_OUT = radii[-1][1]

# ---------------- motion (per ring: spin -> decelerate -> seat -> hold -> spin up) ----------------
SEAT = {5: 34, 4: 50, 3: 66, 2: 82, 1: 98, 0: 114}        # outer ring seats first
HOLD_END = 160                                            # payoff hold, then spin-up
SPIN = {k: 4 * (2 if k % 2 else 1) * (1 if k % 2 else -1) for k in range(NRING)}   # whole turns (4 periods = 360 deg) per loop: the veneer grain matches too
ACC = 34
def omega0(k):
    t = SEAT[k] - 1
    dist_units = (F - HOLD_END - ACC) + ACC / 2 + t / 2   # frames of full-speed equivalent
    return SPIN[k] * PERIOD / dist_units                  # deg / frame at full speed

def ring_angle(k, f):
    """Continuous angle (deg). 0 (mod 90) when seated; frame 1 mid-spin."""
    w = omega0(k); t = SEAT[k] - 1
    g = (f - 1) % F + 1; cyc = (f - 1) // F
    base = cyc * SPIN[k] * PERIOD
    d_dec = w * t / 2
    if g <= SEAT[k]:                                      # decelerate from full speed to rest at the seat frame
        u = g - 1
        a = -d_dec + w * (u - u * u / (2 * t))
    elif g <= HOLD_END:
        a = 0.0
        v = g - SEAT[k]                                   # the detent: a tiny settle
        if v < 8: a = 0.8 * math.copysign(1, w) * math.sin(math.pi * v / 4) * math.exp(-v / 2)
    else:
        u = g - HOLD_END
        if u <= ACC: a = w * u * u / (2 * ACC)
        else: a = w * ACC / 2 + w * (u - ACC)
    return base + a

def loop_state(f):
    out = []
    for k in range(NRING):
        a = math.radians(ring_angle(k, f))                # full turns: grain and pattern both repeat
        out += [math.sin(a), math.cos(a)]
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-6, err
for k in range(NRING):
    assert abs(math.remainder(ring_angle(k, SEAT[k] + 10), 360.0)) < 1e-9          # whole turns: the picture is not symmetric
    assert abs((ring_angle(k, F) - ring_angle(k, F - 1)) - (ring_angle(k, 2) - ring_angle(k, 1))) < 0.25, k   # speed continuous across the seam

# ---------------- materials ----------------
def tex_nodes(nt, asset, scale, vec):
    tex = L.polyhaven(c, asset)
    if not tex: return None
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(vec, mp.inputs['Vector'])
    oi = nt.nodes.new('ShaderNodeObjectInfo')                       # every tile cut from a different part of the veneer
    rv = nt.nodes.new('ShaderNodeCombineXYZ'); mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = 37.0
    mr2 = nt.nodes.new('ShaderNodeMath'); mr2.operation = 'MULTIPLY'; mr2.inputs[1].default_value = 53.0
    nt.links.new(oi.outputs['Random'], mr.inputs[0]); nt.links.new(oi.outputs['Random'], mr2.inputs[0])
    nt.links.new(mr.outputs[0], rv.inputs['X']); nt.links.new(mr2.outputs[0], rv.inputs['Y'])
    nt.links.new(rv.outputs[0], mp.inputs['Location'])
    out = {}
    for k in ('diff', 'rough', 'nor'):
        if k not in tex: continue
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(tex[k], check_existing=True)
        n.projection = 'BOX'; n.projection_blend = 0.2
        if k != 'diff': n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); out[k] = n
    return out


WOODS = [('white_maple_veneer', '#E3CFA8', '#EFDDBE', 4.0), ('cherry_veneer', '#8A3C20', '#93401F', 4.0),
         ('black_walnut_veneer_01', '#2E1C12', '#3A2418', 5.0), ('teak_veneer', '#C9822F', '#D98A30', 4.0)]

# ---------------- the picture: an original low-poly fox head, rasterised into an index map at build time ----------------
PIC_N = 1024
PIC_R = R_OUT + 0.002                       # the map covers the square [-PIC_R, PIC_R]^2 (board space)
FOX = [  # (colour, polygon in unit coords, y up); 0 walnut, 1 maple, 2 cherry, 3 teak; later polygons paint over earlier
    (2, [(-0.64, 0.22), (-0.50, 0.93), (-0.16, 0.44)]), (2, [(0.64, 0.22), (0.50, 0.93), (0.16, 0.44)]),          # ears
    (0, [(-0.52, 0.36), (-0.47, 0.76), (-0.27, 0.46)]), (0, [(0.52, 0.36), (0.47, 0.76), (0.27, 0.46)]),          # inner ears
    (3, [(-0.64, 0.22), (-0.16, 0.44), (0.0, 0.10)]), (2, [(-0.16, 0.44), (0.16, 0.44), (0.0, 0.10)]),           # forehead facets
    (3, [(0.64, 0.22), (0.16, 0.44), (0.0, 0.10)]),
    (2, [(-0.64, 0.22), (0.0, 0.10), (-0.56, -0.06)]), (2, [(0.64, 0.22), (0.0, 0.10), (0.56, -0.06)]),          # brow facets
    (3, [(-0.56, -0.06), (0.0, 0.10), (-0.14, -0.14)]), (3, [(0.56, -0.06), (0.0, 0.10), (0.14, -0.14)]),
    (2, [(-0.14, -0.14), (0.0, 0.10), (0.14, -0.14), (0.0, -0.58)]),                                            # nose bridge
    (1, [(-0.56, -0.06), (-0.14, -0.14), (0.0, -0.58), (0.0, -0.78)]), (1, [(0.56, -0.06), (0.14, -0.14), (0.0, -0.58), (0.0, -0.78)]),  # cheeks
    (0, [(-0.09, -0.60), (0.09, -0.60), (0.0, -0.76)]),                                                          # nose
    (0, [(-0.40, 0.05), (-0.17, 0.09), (-0.24, -0.02)]), (0, [(0.40, 0.05), (0.17, 0.09), (0.24, -0.02)]),     # eyes
]
def raster_fox():
    u = (np.arange(PIC_N) + 0.5) / PIC_N * 2 - 1
    X, Y = np.meshgrid(u, -u)              # row 0 = top
    X = X * PIC_R / (0.86 * R_OUT); Y = Y * PIC_R / (0.86 * R_OUT)        # the fox fills 86 % of the dial
    idx = np.zeros((PIC_N, PIC_N), np.float32); edge = np.full((PIC_N, PIC_N), 9.0, np.float32)
    for col, poly in FOX:
        P = np.array(poly); inside = np.zeros_like(X, bool)
        for i in range(len(P)):
            (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
            cond = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1 + 1e-12) + x1)
            inside ^= cond
            dx, dy = x2 - x1, y2 - y1; t = np.clip(((X - x1) * dx + (Y - y1) * dy) / (dx * dx + dy * dy), 0, 1)
            edge = np.minimum(edge, np.hypot(X - (x1 + t * dx), Y - (y1 + t * dy)))
        idx[inside] = col
    unit = 0.86 * R_OUT                      # metres per unit
    string = np.clip(1.0 - (edge * unit - 0.00018) / 0.00016, 0, 1)       # 0.4 mm holly line on every facet edge
    img = bpy.data.images.new('Fox_Index_Map', PIC_N, PIC_N, alpha=False)
    px = np.zeros((PIC_N, PIC_N, 4), np.float32)
    px[..., 0] = idx / 3.0; px[..., 1] = string; px[..., 3] = 1.0
    img.pixels.foreach_set(px[::-1].ravel())     # Blender rows run bottom-up
    path = str(c.root / 'cache' / 'fox_index_map.png')
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path); img.colorspace_settings.name = 'Non-Color'; img.pack()   # packed: the blend renders anywhere
    return img
FOX_IMG = raster_fox()

def mat_ring(k):
    """The fox in board space: each ring carries the piece of the picture that lies under it at 0 degrees."""
    m, nt, b = L.nodes_mat(f'Ring_Fox_Marquetry_{k}')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.5 / PIC_R, 0.5 / PIC_R, 1.0)
    mp.inputs['Location'].default_value = (0.5, 0.5, 0.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = FOX_IMG; im.interpolation = 'Closest'; im.extension = 'EXTEND'
    nt.links.new(mp.outputs['Vector'], im.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(im.outputs['Color'], sep.inputs['Color'])
    im2 = nt.nodes.new('ShaderNodeTexImage'); im2.image = FOX_IMG; im2.interpolation = 'Linear'; im2.extension = 'EXTEND'
    nt.links.new(mp.outputs['Vector'], im2.inputs['Vector'])
    sep2 = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(im2.outputs['Color'], sep2.inputs['Color'])
    def mth(op, a=None, bb=None, v1=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    idx = mth('ROUND', mth('MULTIPLY', sep.outputs['Red'], v1=3.0))
    cols = []
    for asset, fb, tint, sc in WOODS:
        tx = tex_nodes(nt, asset, sc, tc.outputs['Object'])
        if tx:
            mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin(tint)
            nt.links.new(tx['diff'].outputs['Color'], mx.inputs['A']); cols.append((mx.outputs['Result'], tx))
        else:
            rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin(fb); cols.append((rgb.outputs[0], None))
    order = [2, 0, 1, 3]                     # index 0 walnut, 1 maple, 2 cherry, 3 teak  ->  WOODS order
    cur = cols[order[0]][0]
    for j in range(1, 4):
        isj = mth('MULTIPLY', mth('GREATER_THAN', idx, v1=j - 0.5), mth('LESS_THAN', idx, v1=j + 0.5))
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(isj, mx.inputs['Factor']); nt.links.new(cur, mx.inputs['A']); nt.links.new(cols[order[j]][0], mx.inputs['B']); cur = mx.outputs['Result']
    ms = nt.nodes.new('ShaderNodeMix'); ms.data_type = 'RGBA'; ms.inputs['B'].default_value = L.hex_lin('#E8DCC2')   # holly stringing
    nt.links.new(sep2.outputs['Green'], ms.inputs['Factor']); nt.links.new(cur, ms.inputs['A'])
    nt.links.new(ms.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.40
    if cols[0][1] and 'nor' in cols[0][1]:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.4
        nt.links.new(cols[0][1]['nor'].outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.25
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.35
    return m

def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])


board_m = L.mat_pbr(c, 'Base_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Base_Walnut'), scale=4.0, normal=0.6,
                    tint=L.hex_lin('#2E1A0F'), rough_mul=1.25)
L.sock(board_m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
felt_m = L.mat_simple('Felt_Charcoal', '#0B0A0C', 0.97, noise_scale=1500, bump_s=0.35, var=0.18)
L.sock(felt_m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.04   # felt is matte: no grazing sheen

# ---------------- set: deep oxblood leather desk fills the frame ----------------
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#22344A', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
recolour(leather, '#142236', keep=0.25)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06
def bump_not_normal(m, strength=0.25):
    """A box-projected tangent-space normal map drew a hard line across the desk; use a bump from the scan instead."""
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None: return
    for l in list(b.inputs['Normal'].links): nt.links.remove(l)
    img = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in n.image.name), None)
    if img is None: return
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0006
    nt.links.new(img.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
bump_not_normal(leather)
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.6, -0.015)
# (no colour field: the leather desk fills the frame; a backdrop poked through the desk as a seam)

BT = 0.020
BASE = 2 * R_OUT + 0.046
base = L.box('Walnut_Base', BASE, BASE + 0.030, BT, board_m, bevel=0.003); base.location = (0, -0.008, BT / 2)
felt = L.box('Felt_Bed', BASE - 0.022, BASE - 0.022, 0.0012, felt_m, bevel=0.0004); felt.location = (0, 0, BT + 0.0006)   # charcoal felt top: the woods read against it
rim = L.cyl('Brass_Rim', R_OUT + 0.0055, 0.0030, 160, L.mat_metal('Rim_Brass', '#C9A055', rough=(0.30, 0.38), aniso=0.4))
rim_cut = L.cyl('Rim_Cut', R_OUT + 0.0040, 0.01, 160)
bo = rim.modifiers.new('cut', 'BOOLEAN'); bo.object = rim_cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
with bpy.context.temp_override(object=rim, active_object=rim):
    bpy.ops.object.modifier_apply(modifier='cut')
bpy.data.objects.remove(rim_cut); rim.location = (0, 0, BT + 0.0015)
L.engrave_brand(c, base, (0.0, -(BASE + 0.030) / 2 - 0.008 + 0.0105, BT), (0, 0, 0), size=0.0050, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))

Z_RING = BT + 0.0012
def annulus(name, r_in, r_out, h, segs=192):
    verts, faces = [], []
    if r_in <= 0:
        verts = [(0, 0, 0), (0, 0, h)]
        for s in range(segs):
            a = 2 * math.pi * s / segs
            verts += [(r_out * math.cos(a), r_out * math.sin(a), 0), (r_out * math.cos(a), r_out * math.sin(a), h)]
        for s in range(segs):
            i0, i1 = 2 + 2 * s, 2 + 2 * ((s + 1) % segs)
            faces += [(0, i1, i0), (1, i0 + 1, i1 + 1), (i0, i1, i1 + 1, i0 + 1)]
    else:
        for s in range(segs):
            a = 2 * math.pi * s / segs; ca, sa = math.cos(a), math.sin(a)
            verts += [(r_in * ca, r_in * sa, 0), (r_out * ca, r_out * sa, 0), (r_out * ca, r_out * sa, h), (r_in * ca, r_in * sa, h)]
        for s in range(segs):
            a, b_ = 4 * s, 4 * ((s + 1) % segs)
            faces += [(a + 3, a + 2, b_ + 2, b_ + 3), (a, b_, b_ + 1, a + 1), (a + 1, b_ + 1, b_ + 2, a + 2), (a, a + 3, b_ + 3, b_)]
    me = L.mesh_from_arrays(name, verts, faces)
    for p in me.polygons: p.use_smooth = False
    return me
rings = []
for k, (ri, ro) in enumerate(radii):
    me = annulus(f'Ring_{k}', ri, ro, TT)
    ob = L.link(f'Ring_{k}', me, mat_ring(k))
    bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0005; bv.segments = 2; bv.limit_method = 'ANGLE'
    L.bake_transform(ob, lambda f, k=k: ((0.0, 0.0, Z_RING), (0.0, 0.0, math.radians(ring_angle(k, f))), None), 1, F + 1)
    rings.append(ob)

# ---------------- events ----------------
NOTES = {5: 0, 4: 2, 3: 4, 2: 7, 1: 9, 0: 12}
events = []
for k in range(NRING):
    pan = 0.0
    events.append({'frame': SEAT[k], 'type': 'ring_seat', 'intensity': 0.65, 'pan': pan})
    events.append({'frame': SEAT[k], 'type': 'ring_note', 'intensity': 0.6, 'pan': pan, 'pitch': 2 ** (NOTES[k] / 12)})
    events.append({'frame': HOLD_END + 2 + 6 * (NRING - 1 - k), 'type': 'spin_up', 'intensity': 0.45, 'pan': 0.0})
for f0 in list(range(1, 30, 9)) + list(range(HOLD_END + 26, F + 1, 9)):
    events.append({'frame': f0, 'type': 'spin_whirr', 'intensity': 0.4, 'pan': 0.0})
events.append({'frame': SEAT[0] + 10, 'type': 'fox_chime', 'intensity': 0.7})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=60.0, window_size=(1.1, 0.55), window_loc=(-0.64, 1.92, 0.37), mullions=False,
                    kelvin_key=4800, exposure=0.9, target=(0, 0, BT))
for _n in ('Bounce_Card',):
    if _n in bpy.data.objects: bpy.data.objects[_n].visible_shadow = False      # its shadow drew a hard line across the desk
L._area('Fill_Front', 1.6, 0.45, L.kelvin(5600), (0.06, -0.55, 0.18), (0.0, -0.10, BT), size_y=0.12)
L._area('Key_Soft_Front', 1.4, 0.40, L.kelvin(5200), (0.0, -0.30, 0.60), (0.0, 0.0, BT), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = False
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.20), (0, 0, BT), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = __import__('math').radians(60)       # its hemisphere edge drew a line across the desk; a narrow spread fades it out
L.camera(c, target=(0.0, -0.010, BT), az_deg=-90, el_deg=72, dist=0.50, lens=75, fstop=16.0)
bpy.data.objects['Focus'].location = (0.0, -0.02, BT)

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed concentric rings carrying one picture (whole revolutions per loop)'})
