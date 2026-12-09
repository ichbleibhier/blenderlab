"""DIALSPIN-01 - Marquetry Spiral Dial (satisfy.exe factory job).

A round walnut dial holds a centre disc and five concentric marquetry rings on a charcoal felt bed. Every ring is
16 wedges of real veneer - maple, cherry, walnut, teak - and each ring's woods are shifted one wedge from its
neighbour's. The video opens with all six parts spinning at different speeds and in alternating directions, a
whirl of wood. From the outside in, each ring slows and seats into alignment with a soft wooden click and a
kalimba note climbing a scale; when the centre disc seats, the wedges line up into a four-armed spiral
(payoff, held 1.5 s, chime). Then the rings spin off again, one after another, and the whirl returns.
Each ring turns a whole number of revolutions per loop (pattern and grain repeat exactly). Rigid keyframes only. T1.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=9031)

NRING = 6                                   # ring 0 = centre disc, 5 = outer ring
R0, RW, RG = 0.0130, 0.0140, 0.0007         # centre radius, ring width, gap
TT = 0.008
NW = 16                                     # wedges per ring
PERIOD = 360.0 / NW * 4                     # woods cycle every 4 wedges: 90 degrees
radii = [(0.0, R0)] + [(R0 + RG + k * (RW + RG), R0 + RG + k * (RW + RG) + RW) for k in range(NRING - 1)]
R_OUT = radii[-1][1]

# ---------------- motion (per ring: spin -> decelerate -> seat -> hold -> spin up) ----------------
SEAT = {5: 46, 4: 66, 3: 86, 2: 106, 1: 126, 0: 146}      # outer ring seats first
HOLD_END = 196                                            # payoff hold, then spin-up
SPIN = {k: 4 * (2 if k % 2 else 1) * (1 if k % 2 else -1) for k in range(NRING)}   # whole turns (4 periods = 360 deg) per loop: the veneer grain matches too
ACC = 40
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
    assert abs(math.remainder(ring_angle(k, SEAT[k] + 10), PERIOD)) < 1e-9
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


WOODS = [('white_maple_veneer', '#E3CFA8', '#EAD5B2', 4.0), ('cherry_veneer', '#8E4A2E', '#96583A', 4.0),
         ('black_walnut_veneer_01', '#3A2418', '#4A2E1E', 5.0), ('teak_veneer', '#B08A4E', '#C49A5A', 4.0)]

def mat_ring(k):
    """16 wedges, woods cycling every 4 wedges, shifted one wedge per ring (aligned rings make a 4-arm spiral)."""
    m, nt, b = L.nodes_mat(f'Ring_Marquetry_{k}')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    def mth(op, a=None, bb=None, v1=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    ang = mth('ARCTAN2', sep.outputs['Y'], sep.outputs['X'])
    wedge = mth('FLOOR', mth('DIVIDE', mth('FLOORED_MODULO', ang, v1=2 * math.pi), v1=2 * math.pi / NW))
    idx = mth('FLOORED_MODULO', mth('ADD', wedge, v1=float(k)), v1=4.0)
    inw = mth('FLOORED_MODULO', mth('FLOORED_MODULO', ang, v1=2 * math.pi), v1=2 * math.pi / NW)
    cxy = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sep.outputs['X'], cxy.inputs['X']); nt.links.new(sep.outputs['Y'], cxy.inputs['Y'])
    rr = nt.nodes.new('ShaderNodeVectorMath'); rr.operation = 'LENGTH'; nt.links.new(cxy.outputs[0], rr.inputs[0])
    e1 = mth('MULTIPLY', inw, rr.outputs['Value'])
    e2 = mth('MULTIPLY', mth('SUBTRACT', mth('MULTIPLY', inw, v1=-1.0), v1=-2 * math.pi / NW), rr.outputs['Value'])
    edist = mth('MINIMUM', e1, e2)
    strg = nt.nodes.new('ShaderNodeMapRange'); strg.interpolation_type = 'SMOOTHSTEP'
    strg.inputs['From Min'].default_value = 0.00040; strg.inputs['From Max'].default_value = 0.00022
    nt.links.new(edist, strg.inputs['Value'])
    cols = []
    for asset, fb, tint, sc in WOODS:
        tx = tex_nodes(nt, asset, sc, tc.outputs['Object'])
        if tx:
            mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin(tint)
            nt.links.new(tx['diff'].outputs['Color'], mx.inputs['A']); cols.append((mx.outputs['Result'], tx))
        else:
            rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin(fb); cols.append((rgb.outputs[0], None))
    cur = cols[0][0]
    for j in range(1, 4):
        isj = mth('MULTIPLY', mth('GREATER_THAN', idx, v1=j - 0.5), mth('LESS_THAN', idx, v1=j + 0.5))
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(isj, mx.inputs['Factor']); nt.links.new(cur, mx.inputs['A']); nt.links.new(cols[j][0], mx.inputs['B']); cur = mx.outputs['Result']
    ms = nt.nodes.new('ShaderNodeMix'); ms.data_type = 'RGBA'; ms.inputs['B'].default_value = L.hex_lin('#E8DCC2')   # holly stringing
    nt.links.new(strg.outputs['Result'], ms.inputs['Factor']); nt.links.new(cur, ms.inputs['A'])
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
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#4A1F22', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
recolour(leather, '#2A1012', keep=0.15)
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
for f0 in list(range(1, 40, 9)) + list(range(HOLD_END + 30, F + 1, 9)):
    events.append({'frame': f0, 'type': 'spin_whirr', 'intensity': 0.4, 'pan': 0.0})
events.append({'frame': SEAT[0] + 10, 'type': 'spiral_chime', 'intensity': 0.7})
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

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed concentric rings (whole revolutions per loop)'})
