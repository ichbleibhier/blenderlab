"""HEXCUBE-01 - Tumbling Blocks Marquetry (satisfy.exe factory job, 8 s test length).

A dark oiled walnut board holds 35 hexagonal marquetry tiles in hex pockets. Each tile is three rhombi of real
veneer - pale maple, red cherry, dark walnut - divided by fine holly stringing, so every tile reads as a little cube.
Fourteen tiles sit turned the wrong way, so the board is a jumble of light and dark. The video opens mid-cascade:
a diagonal wave of tiles spinning on their brass pins. Then one by one each wrong tile pops up, turns 120 degrees
and drops into its pocket with a wooden click and a kalimba note, until every cube faces the same way and the
board becomes a perfect field of tumbling blocks (payoff, held 1.5 s, chime). A double cascade then spins the
same tiles twice more (another 240 degrees) and the solve begins again. Every wrong tile turns exactly 360
degrees per loop. Rigid keyframes only. T1.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, bmesh

FPS, F = 30, 240                              # 8 s: completion test vs 10 s
c = L.start(fps=FPS, frames=F, seed=5120)
rng = random.Random(11)

R = 0.0200                                    # tile pitch circumradius (pointy-top hexes)
GAP = 0.0011
RT = R - GAP / 2                              # tile circumradius
TT = 0.008
NC, NR = 5, 7
DX, DY = math.sqrt(3) * R, 1.5 * R
tiles = []
for j in range(NR):
    for i in range(NC):
        x = (i - (NC - 1) / 2) * DX + (DX / 2 if j % 2 else 0.0) - DX / 4
        y = (j - (NR - 1) / 2) * DY
        tiles.append({'i': i, 'j': j, 'x': x, 'y': y})
BORDER = 0.018
BX = NC * DX + DX / 2 + 2 * BORDER
BY = (NR - 1) * DY + 2 * R + 2 * BORDER
BT = 0.022
TOP = BT + 0.0012 + TT                        # tile tops (tiles rest on a 1.2 mm felt bed)

# fourteen wrong tiles, two per row
wrong = []
for j in range(NR):
    cand = [t for t in tiles if t['j'] == j]
    rng.shuffle(cand); wrong += cand[:2]
wid = {id(t) for t in wrong}
for t in tiles: t['wrong'] = id(t) in wid
order = sorted(wrong, key=lambda t: (t['j'] * 7 + (t['i'] * 3 if t['j'] % 2 else (4 - t['i']) * 3)) % 29)

UP, TURN, DN = 4, 9, 5
DUR = UP + TURN + DN
H_LIFT = TT + 0.003
SOLVE0, SOLVE_DT = 30, 8
for k, t in enumerate(order): t['solve'] = SOLVE0 + SOLVE_DT * k
LAST = SOLVE0 + SOLVE_DT * (len(order) - 1) + DUR
PAYOFF = LAST + 1
WAVE_A = PAYOFF + 44                          # 1.47 s hold of the perfect field
for t in wrong:
    d = t['i'] + (NR - 1 - t['j'])            # diagonal from the top-left
    t['A'] = WAVE_A + 3 * d
    t['B'] = t['A'] + 21                      # each tile spins twice in a row: 240 degrees
assert max(t['B'] for t in wrong) - F + DUR < SOLVE0, max(t['B'] for t in wrong)

def turnq(u):
    v = u - UP
    if v <= 0: return 0.0
    if v < TURN: return L.ease_io(v / TURN)
    return 1.0

def lift(u):
    if u <= 0: return 0.0
    if u < UP: return H_LIFT * L.ease_io(u / UP)
    if u < UP + TURN: return H_LIFT
    v = u - UP - TURN
    if v < DN: return H_LIFT * (1 - (v / DN) ** 2)
    w = v - DN
    return 0.0007 * math.sin(math.pi * w / 3) * math.exp(-w / 1.5) if w < 3 else 0.0

for t in wrong:
    t['E'] = sorted(((e - 1) % F) + 1 for e in (t['solve'], t['A'], t['B']))
    t['C'] = 0.0

def tile_raw(t, f):
    return sum(turnq(f - e) + turnq(f - e + F) for e in t['E'])

for t in wrong:
    t['C'] = -120.0 * round(tile_raw(t, t['solve'] + DUR + 2))     # exactly 0 deg right after its solve

def tile_angle(t, f):
    if not t['wrong']: return 0.0
    return t['C'] + 120.0 * tile_raw(t, f)

def tile_z(t, f):
    if not t['wrong']: return 0.0
    return sum(lift(f - e) + lift(f - e + F) for e in t['E'])

def loop_state(f):
    out = []
    for t in tiles:
        a = math.radians(tile_angle(t, f))
        out += [math.sin(a), math.cos(a), tile_z(t, f)]
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
for t in wrong:
    assert abs(math.remainder(tile_angle(t, PAYOFF + 5), 360.0)) < 1e-6
    assert abs(math.remainder(tile_angle(t, 1) - 240.0, 360.0)) < 1e-6 or tile_z(t, 1) > 0, (t['i'], t['j'], tile_angle(t, 1))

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


def mat_tile():
    """Three rhombi (maple top, cherry left, walnut right) split by holly stringing, in the tile's object space."""
    m, nt, b = L.nodes_mat('Tile_Tumbling_Block')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    def mth(op, a=None, bb=None, v1=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    ang = mth('ARCTAN2', sep.outputs['Y'], sep.outputs['X'])
    sh = mth('SUBTRACT', ang, v1=math.radians(30))
    md = mth('FLOORED_MODULO', sh, v1=2 * math.pi)
    sec = mth('FLOOR', mth('DIVIDE', md, v1=2 * math.pi / 3))
    in_sec = mth('FLOORED_MODULO', md, v1=2 * math.pi / 3)
    edge_ang = mth('MINIMUM', in_sec, mth('SUBTRACT', mth('MULTIPLY', in_sec, v1=-1.0), v1=-2 * math.pi / 3))
    rr = nt.nodes.new('ShaderNodeVectorMath'); rr.operation = 'LENGTH'
    cxy = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sep.outputs['X'], cxy.inputs['X']); nt.links.new(sep.outputs['Y'], cxy.inputs['Y'])
    nt.links.new(cxy.outputs[0], rr.inputs[0])
    edist = mth('MULTIPLY', edge_ang, rr.outputs['Value'])
    strg = nt.nodes.new('ShaderNodeMapRange'); strg.interpolation_type = 'SMOOTHSTEP'
    strg.inputs['From Min'].default_value = 0.00045; strg.inputs['From Max'].default_value = 0.00025
    nt.links.new(edist, strg.inputs['Value'])
    is0 = mth('LESS_THAN', sec, v1=0.5)
    is1 = mth('MULTIPLY', mth('GREATER_THAN', sec, v1=0.5), mth('LESS_THAN', sec, v1=1.5))
    maple = tex_nodes(nt, 'white_maple_veneer', 3.5, tc.outputs['Object'])
    cherry = tex_nodes(nt, 'cherry_veneer', 4.0, tc.outputs['Object'])
    walnut = tex_nodes(nt, 'black_walnut_veneer_01', 5.0, tc.outputs['Object'])
    def colour(texs, fallback, tint):
        if texs:
            mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin(tint)
            nt.links.new(texs['diff'].outputs['Color'], mx.inputs['A']); return mx.outputs['Result']
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin(fallback); return rgb.outputs[0]
    c_top = colour(maple, '#E3CFA8', '#EAD5B2')
    c_left = colour(cherry, '#7E4028', '#96583A')
    c_right = colour(walnut, '#3A2418', '#4A2E1E')
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'
    nt.links.new(is1, m1.inputs['Factor']); nt.links.new(c_right, m1.inputs['A']); nt.links.new(c_left, m1.inputs['B'])
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'
    nt.links.new(is0, m2.inputs['Factor']); nt.links.new(m1.outputs['Result'], m2.inputs['A']); nt.links.new(c_top, m2.inputs['B'])
    m3 = nt.nodes.new('ShaderNodeMix'); m3.data_type = 'RGBA'; m3.inputs['B'].default_value = L.hex_lin('#E8DCC2')
    nt.links.new(strg.outputs['Result'], m3.inputs['Factor']); nt.links.new(m2.outputs['Result'], m3.inputs['A'])
    nt.links.new(m3.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.40
    if maple and 'nor' in maple:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.45
        nt.links.new(maple['nor'].outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.25
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.35
    return m

tile_m = mat_tile()
board_m = L.mat_pbr(c, 'Board_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Board_Walnut'), scale=4.0, normal=0.6,
                    tint=L.hex_lin('#2E1A0F'), rough_mul=1.25)
L.sock(board_m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3
brass = L.mat_metal('Pivot_Brass', '#C9A055', rough=(0.30, 0.38), aniso=0.0, recess_hex='#5E4520')

def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])


# ---------------- set: deep teal leather desk fills the frame ----------------
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#1F4A4E', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
recolour(leather, '#0D2A2E', keep=0.25)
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
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.60, -0.015)
# (no colour field: the leather desk fills the frame; a backdrop poked through the desk as a seam)

board = L.box('Walnut_Board', BX, BY, BT, board_m, bevel=0.0025); board.location = (0, 0, BT / 2)
# tiles rest on the oiled board like pieces on a game board (35 hex pocket booleans proved unreliable)
FELT_T = 0.0012
felt = L.box('Felt_Bed', BX - 2 * 0.012, BY - 2 * 0.016, FELT_T, L.mat_simple('Felt_Charcoal', '#1B1A1E', 0.95, noise_scale=1500, bump_s=0.35, var=0.18), bevel=0.0004)
felt.location = (0, 0.002, BT + FELT_T / 2)                     # charcoal felt bed inside a walnut rim
L.engrave_brand(c, board, (0.006, -BY / 2 + 0.0075, BT), (0, 0, 0), size=0.0050, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))

import mathutils
for n, t in enumerate(tiles):
    ob = L.cyl(f'Tile_{n}', RT, TT, 6, tile_m, smooth=False)
    ob.data.transform(mathutils.Matrix.Rotation(math.radians(30), 4, 'Z'))
    bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0006; bv.segments = 2; bv.limit_method = 'ANGLE'
    piv = L.empty(f'Tile_Pivot_{n}')
    ob.parent = piv; ob.location = (0, 0, -TT / 2)
    pn = L.cyl(f'Tile_Pin_{n}', 0.0021, 0.016, 24, brass); pn.parent = piv; pn.location = (0, 0, -TT - 0.008 + 0.0005)
    L.bake_transform(piv, lambda f, t=t: ((t['x'], t['y'], TOP + tile_z(t, f)), (0.0, 0.0, math.radians(tile_angle(t, f))), None), 1, F + 1)

# ---------------- events ----------------
NOTES = [-5, -3, 0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26]
events = []
def fr(x): return (x - 1) % F + 1
for k, t in enumerate(order):
    pan = t['x'] / 0.09 * 0.6
    events.append({'frame': fr(t['solve'] + 1), 'type': 'tile_turn', 'intensity': 0.4, 'pan': pan})
    events.append({'frame': fr(t['solve'] + DUR), 'type': 'tile_click', 'intensity': 0.65, 'pan': pan})
    events.append({'frame': fr(t['solve'] + DUR), 'type': 'tile_note', 'intensity': 0.6, 'pan': pan, 'pitch': 2 ** (NOTES[k] / 12)})
events.append({'frame': fr(PAYOFF + 9), 'type': 'blocks_chime', 'intensity': 0.7})
events.append({'frame': fr(WAVE_A - 2), 'type': 'wave_start', 'intensity': 0.55})
for t in wrong:
    pan = t['x'] / 0.09 * 0.6
    for e in (t['A'], t['B']):
        events.append({'frame': fr(e + DUR), 'type': 'cascade_click', 'intensity': 0.5, 'pan': pan})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (TRUCHET-01: lighting rated "Great lighting") ----------------
L.rig_window_bounce(c, window_energy=150.0, window_size=(1.1, 0.55), window_loc=(-0.64, 1.92, 0.37), mullions=False,
                    kelvin_key=4800, exposure=0.9, target=(0, 0, TOP))
for _n in ('Bounce_Card',):
    if _n in bpy.data.objects: bpy.data.objects[_n].visible_shadow = False      # its shadow drew a hard line across the desk
L._area('Fill_Front', 1.6, 0.45, L.kelvin(5600), (0.06, -0.55, 0.18), (0.0, -0.10, TOP), size_y=0.12)
L._area('Key_Soft_Front', 1.4, 0.40, L.kelvin(5200), (0.0, -0.30, 0.60), (0.0, 0.0, TOP), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = False
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.20), (0, 0, TOP), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = __import__('math').radians(60)       # its hemisphere edge drew a line across the desk; a narrow spread fades it out
L.camera(c, target=(0.0, -0.006, TOP), az_deg=-90, el_deg=70, dist=0.50, lens=75, fstop=16.0)
bpy.data.objects['Focus'].location = (0.0, -0.03, TOP)

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed hex tile pivots (120-degree turns, 360 per loop)'})
