"""SUNBURST-01 - Sunburst Marquetry (satisfy.exe factory job).

A walnut tray lined with charcoal felt holds 24 square tiles that together carry one picture: a parquetry
sunburst - 24 rays of pale maple and dark walnut around a cherry medallion, edged with holly stringing. Fourteen
tiles sit turned the wrong way, so the rays are broken. The video opens mid-cascade, tiles spinning on their brass
pins. Then one by one each wrong tile pops up, turns a quarter and drops into its pocket with a wooden click and a
climbing note, until the rays run unbroken from the medallion to the edge (payoff, held 1.5 s, chime). A diagonal
cascade then spins the same tiles three quarters around and the board breaks up again. Each wrong tile turns
exactly 360 degrees per loop. The picture lives in board space (tile position + tile-local coordinates), so every
tile carries its true piece of it. Rigid keyframes only. T1.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, mathutils

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=6611)
rng = random.Random(21)

NC, NR = 4, 6
S = 0.040; GAP = 0.0009; PITCH = S + GAP; TT = 0.008
BORDER = 0.020
BX, BY, BT = NC * PITCH + 2 * BORDER, NR * PITCH + 2 * BORDER, 0.022
TOP = BT + 0.0012 + TT
tiles = []
for j in range(NR):
    for i in range(NC):
        tiles.append({'i': i, 'j': j, 'x': (i - (NC - 1) / 2) * PITCH, 'y': (j - (NR - 1) / 2) * PITCH})
wrong = []
for j in range(NR):
    cand = [t for t in tiles if t['j'] == j]
    rng.shuffle(cand); wrong += cand[:2 if j in (0, 5) else 3]
wrong = wrong[:14]
wid = {id(t) for t in wrong}
for t in tiles: t['wrong'] = id(t) in wid
order = sorted(wrong, key=lambda t: (t['j'] * 7 + (t['i'] * 3 if t['j'] % 2 else (3 - t['i']) * 3)) % 29)

UP, TURN, DN = 4, 9, 5
DUR = UP + TURN + DN
SPIN_TURN = 16                                # the cascade spin: three quarters in 16 frames
H_LIFT = TT + 0.003
SOLVE0, SOLVE_DT = 44, 13
for k, t in enumerate(order): t['solve'] = SOLVE0 + SOLVE_DT * k
LAST = SOLVE0 + SOLVE_DT * (len(order) - 1) + DUR
PAYOFF = LAST + 1
WAVE = PAYOFF + 46
for t in wrong:
    d = t['i'] + (NR - 1 - t['j'])
    t['A'] = WAVE + 5 * d
assert max(t['A'] for t in wrong) + UP + SPIN_TURN + DN - F < SOLVE0, max(t['A'] for t in wrong)

def turnq(u, turn):
    v = u - UP
    if v <= 0: return 0.0
    if v < turn: return L.ease_io(v / turn)
    return 1.0

def lift(u, turn):
    if u <= 0: return 0.0
    if u < UP: return H_LIFT * L.ease_io(u / UP)
    if u < UP + turn: return H_LIFT
    v = u - UP - turn
    if v < DN: return H_LIFT * (1 - (v / DN) ** 2)
    w = v - DN
    return 0.0007 * math.sin(math.pi * w / 3) * math.exp(-w / 1.5) if w < 3 else 0.0

def raw(t, f):
    s = 90.0 * (turnq(f - t['solve'], TURN) + turnq(f - t['solve'] + F, TURN))
    s += 270.0 * (turnq(f - t['A'], SPIN_TURN) + turnq(f - t['A'] + F, SPIN_TURN))
    return s
for t in wrong:
    t['C'] = 0.0
    t['C'] = -raw(t, t['solve'] + DUR + 2)          # exactly 0 deg right after its solve

def tile_angle(t, f):
    return 0.0 if not t['wrong'] else t['C'] + raw(t, f)

def tile_z(t, f):
    if not t['wrong']: return 0.0
    return (lift(f - t['solve'], TURN) + lift(f - t['solve'] + F, TURN) +
            lift(f - t['A'], SPIN_TURN) + lift(f - t['A'] + F, SPIN_TURN))

def loop_state(f):
    out = []
    for t in tiles:
        a = math.radians(tile_angle(t, f)); out += [math.sin(a), math.cos(a), tile_z(t, f)]
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
for t in wrong:
    assert abs(math.remainder(tile_angle(t, PAYOFF + 5), 360.0)) < 1e-6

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



NRAY = 24
R_MED = 0.028                                  # cherry medallion radius
def mat_sunburst():
    """One sunburst in board space: board xy = tile location + tile-local xy (rotates with the tile)."""
    m, nt, b = L.nodes_mat('Tile_Sunburst')
    tc = nt.nodes.new('ShaderNodeTexCoord'); oi = nt.nodes.new('ShaderNodeObjectInfo')
    sl = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sl.inputs['Vector'])
    so = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(oi.outputs['Location'], so.inputs['Vector'])
    def mth(op, a=None, bb=None, v1=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    gx = mth('ADD', so.outputs['X'], sl.outputs['X']); gy = mth('ADD', so.outputs['Y'], sl.outputs['Y'])
    ang = mth('ARCTAN2', gy, gx)
    cxy = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(gx, cxy.inputs['X']); nt.links.new(gy, cxy.inputs['Y'])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(cxy.outputs[0], ln.inputs[0]); r = ln.outputs['Value']
    wa = 2 * math.pi / NRAY
    am = mth('FLOORED_MODULO', ang, v1=2 * math.pi)
    ray = mth('FLOORED_MODULO', mth('FLOOR', mth('DIVIDE', am, v1=wa)), v1=2.0)                 # 0 maple / 1 walnut
    inw = mth('FLOORED_MODULO', am, v1=wa)
    edist = mth('MULTIPLY', mth('MINIMUM', inw, mth('SUBTRACT', mth('MULTIPLY', inw, v1=-1.0), v1=-wa)), r)
    med = mth('LESS_THAN', r, v1=R_MED)
    ring = mth('ABSOLUTE', mth('SUBTRACT', r, v1=R_MED))
    s1 = nt.nodes.new('ShaderNodeMapRange'); s1.interpolation_type = 'SMOOTHSTEP'
    s1.inputs['From Min'].default_value = 0.00042; s1.inputs['From Max'].default_value = 0.00024
    nt.links.new(mth('MAXIMUM', mth('MULTIPLY', edist, mth('SUBTRACT', v1=0.0, a=med) if False else mth('SUBTRACT', mth('MULTIPLY', med, v1=-1.0), v1=-1.0)), v1=0.0), s1.inputs['Value'])
    s2 = nt.nodes.new('ShaderNodeMapRange'); s2.interpolation_type = 'SMOOTHSTEP'
    s2.inputs['From Min'].default_value = 0.0009; s2.inputs['From Max'].default_value = 0.0006
    nt.links.new(ring, s2.inputs['Value'])
    strg = mth('MAXIMUM', mth('MULTIPLY', s1.outputs['Result'], mth('SUBTRACT', mth('MULTIPLY', med, v1=-1.0), v1=-1.0)), s2.outputs['Result'])
    cols = {}
    for nm, asset, fb, tint, sc in (('maple', 'white_maple_veneer', '#E3CFA8', '#EAD5B2', 3.5), ('walnut', 'black_walnut_veneer_01', '#3A2418', '#4A2E1E', 4.5),
                                    ('cherry', 'cherry_veneer', '#8E4A2E', '#96583A', 4.0)):
        tx = tex_nodes(nt, asset, sc, tc.outputs['Object'])
        if tx:
            mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin(tint)
            nt.links.new(tx['diff'].outputs['Color'], mx.inputs['A']); cols[nm] = (mx.outputs['Result'], tx)
        else:
            rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin(fb); cols[nm] = (rgb.outputs[0], None)
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'
    nt.links.new(ray, m1.inputs['Factor']); nt.links.new(cols['maple'][0], m1.inputs['A']); nt.links.new(cols['walnut'][0], m1.inputs['B'])
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'
    nt.links.new(med, m2.inputs['Factor']); nt.links.new(m1.outputs['Result'], m2.inputs['A']); nt.links.new(cols['cherry'][0], m2.inputs['B'])
    m3 = nt.nodes.new('ShaderNodeMix'); m3.data_type = 'RGBA'; m3.inputs['B'].default_value = L.hex_lin('#E8DCC2')
    nt.links.new(strg, m3.inputs['Factor']); nt.links.new(m2.outputs['Result'], m3.inputs['A'])
    nt.links.new(m3.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.40
    if cols['maple'][1] and 'nor' in cols['maple'][1]:
        nm_ = nt.nodes.new('ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value = 0.4
        nt.links.new(cols['maple'][1]['nor'].outputs['Color'], nm_.inputs['Color']); nt.links.new(nm_.outputs['Normal'], b.inputs['Normal'])
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.25
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.35
    return m

tile_m = mat_sunburst()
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



# ---------------- set: slate-blue leather desk (TRUCHET-01) ----------------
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
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.60, -0.015)

board = L.box('Walnut_Board', BX, BY, BT, board_m, bevel=0.0025); board.location = (0, 0, BT / 2)
felt_m = L.mat_simple('Felt_Charcoal', '#0B0A0C', 0.97, noise_scale=1500, bump_s=0.35, var=0.18)
L.sock(felt_m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.04
felt = L.box('Felt_Bed', NC * PITCH + 0.010, NR * PITCH + 0.010, 0.0012, felt_m, bevel=0.0004); felt.location = (0, 0, BT + 0.0006)
L.engrave_brand(c, board, (0.0, -BY / 2 + 0.0080, BT), (0, 0, 0), size=0.0050, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))

for n, t in enumerate(tiles):
    ob = L.box(f'Tile_{n}', S, S, TT, tile_m, bevel=0.0006)
    piv = L.empty(f'Tile_Pivot_{n}')
    ob.parent = piv; ob.location = (0, 0, -TT / 2)
    pn = L.cyl(f'Tile_Pin_{n}', 0.0021, 0.016, 24, brass); pn.parent = piv; pn.location = (0, 0, -TT - 0.008 + 0.0005)
    L.bake_transform(piv, lambda f, t=t: ((t['x'], t['y'], TOP + tile_z(t, f)), (0.0, 0.0, math.radians(tile_angle(t, f))), None), 1, F + 1)

# ---------------- events ----------------
NOTES = [-5, -3, 0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26]
def fr(x): return (x - 1) % F + 1
events = []
for k, t in enumerate(order):
    pan = t['x'] / 0.06 * 0.6
    events.append({'frame': fr(t['solve'] + 1), 'type': 'tile_turn', 'intensity': 0.4, 'pan': pan})
    events.append({'frame': fr(t['solve'] + DUR), 'type': 'tile_click', 'intensity': 0.65, 'pan': pan})
    events.append({'frame': fr(t['solve'] + DUR), 'type': 'tile_note', 'intensity': 0.6, 'pan': pan, 'pitch': 2 ** (NOTES[k] / 12)})
events.append({'frame': fr(PAYOFF + 9), 'type': 'sun_chime', 'intensity': 0.7})
events.append({'frame': fr(WAVE - 2), 'type': 'wave_start', 'intensity': 0.55})
for t in wrong:
    events.append({'frame': fr(t['A'] + UP + SPIN_TURN + DN), 'type': 'cascade_click', 'intensity': 0.5, 'pan': t['x'] / 0.06 * 0.6})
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

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed tile pivots (quarter turns + three-quarter cascade spin, 360 per loop)'})
