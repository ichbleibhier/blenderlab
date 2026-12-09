"""SWAPROSE-01 - Compass Rose Swap (satisfy.exe factory job).

A walnut tray lined with charcoal felt holds 24 square marquetry tiles that together carry one picture: a compass
rose - an eight-point star in golden teak and dark walnut (long points) and cherry and walnut (short points), each
point split light and dark along its axis, inside a walnut ring on a pale maple field. Seven pairs of tiles have traded places, so the
star is broken. The video opens in a burst: all seven pairs flying across each other. Then, pair by pair, the two
tiles lift, cross (one rides over the other) and drop into each other's pockets with a soft wooden click and a
note climbing a scale, until the rose is whole (payoff, held 1.5 s, chime). Then all seven pairs trade back in a
quick staggered burst. Rigid keyframes only. T1.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy, mathutils

FPS, F = 30, 240
c = L.start(fps=FPS, frames=F, seed=7120)
rng = random.Random(8)

NC, NR = 4, 6
S = 0.040; GAP = 0.0009; PITCH = S + GAP; TT = 0.008
BORDER = 0.020
BX, BY, BT = NC * PITCH + 2 * BORDER, NR * PITCH + 2 * BORDER, 0.022
TOP = BT + 0.0012 + TT
tiles = []
for j in range(NR):
    for i in range(NC):
        tiles.append({'i': i, 'j': j, 'x': (i - (NC - 1) / 2) * PITCH, 'y': (j - (NR - 1) / 2) * PITCH, 'pair': None})
idx = {(t['i'], t['j']): t for t in tiles}
PAIRS = [((1, 2), (2, 3)), ((2, 2), (1, 3)), ((1, 1), (2, 4)), ((2, 1), (0, 3)), ((3, 2), (1, 4)), ((0, 2), (2, 0)), ((1, 0), (3, 4))]
for a, b in PAIRS:
    ta, tb = idx[a], idx[b]; ta['pair'] = tb; tb['pair'] = ta
SWAP = 22                                       # frames per swap
SOLVE0, SOLVE_DT = 30, 20
for k, (a, b) in enumerate(PAIRS):
    for p in (idx[a], idx[b]): p['solve'] = SOLVE0 + SOLVE_DT * k; p['k'] = k
LAST = SOLVE0 + SOLVE_DT * (len(PAIRS) - 1) + SWAP
PAYOFF = LAST + 1
BURST = PAYOFF + 44
for k, (a, b) in enumerate(PAIRS):
    for p in (idx[a], idx[b]): p["shuffle"] = BURST + 4 * k
assert max(t['shuffle'] for t in tiles if t['pair']) + SWAP - F < SOLVE0 - 4

def swap_pos(t, u, frm, to, high):
    """Position u frames into a swap from frm (x, y) to to; the 'high' tile rides over the other."""
    if u <= 0: return frm[0], frm[1], 0.0
    if u >= SWAP:
        w = u - SWAP
        return to[0], to[1], (0.0007 * math.sin(math.pi * w / 3) * math.exp(-w / 1.5) if w < 3 else 0.0)
    k = L.ease_io(u / SWAP)
    hmax = (TT + 0.004) + (0.010 if high else 0.0)
    z = hmax * math.sin(math.pi * min(1.0, u / SWAP)) ** 0.6
    return frm[0] + (to[0] - frm[0]) * k, frm[1] + (to[1] - frm[1]) * k, z

def tile_pos(t, f):
    g = (f - 1) % F + 1
    home = (t['x'], t['y'])
    if t['pair'] is None: return home[0], home[1], 0.0
    away = (t['pair']['x'], t['pair']['y'])
    high = t['i'] + t['j'] * 10 < t['pair']['i'] + t['pair']['j'] * 10
    s0, s1 = t['solve'], t['shuffle']
    gg = g if g >= s0 - 2 else g + F            # program axis starts just before this tile's solve
    if gg < s1:
        return swap_pos(t, gg - s0, away, home, high)
    return swap_pos(t, gg - s1, home, away, high)

def loop_state(f):
    out = []
    for t in tiles: out += list(tile_pos(t, f))
    return out
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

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




R_IN, L_LONG, L_SHORT = 0.030, 0.078, 0.054
def mat_rose():
    """Compass rose in board space (tile location + tile-local xy): each tile carries its true piece."""
    m, nt, b = L.nodes_mat('Tile_Compass_Rose')
    tc = nt.nodes.new('ShaderNodeTexCoord'); oi = nt.nodes.new('ShaderNodeObjectInfo')
    sl = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sl.inputs['Vector'])
    so = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(oi.outputs['Location'], so.inputs['Vector'])
    def mth(op, a=None, bb=None, v1=None, v0=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        elif v0 is not None: n.inputs[0].default_value = v0
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    # the HOME position of the piece this tile carries is baked per tile as a custom property 'hx','hy'
    ax = nt.nodes.new('ShaderNodeAttribute'); ax.attribute_type = 'OBJECT'; ax.attribute_name = 'hx'
    ay = nt.nodes.new('ShaderNodeAttribute'); ay.attribute_type = 'OBJECT'; ay.attribute_name = 'hy'
    gx = mth('ADD', ax.outputs['Fac'], sl.outputs['X']); gy = mth('ADD', ay.outputs['Fac'], sl.outputs['Y'])
    cxy = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(gx, cxy.inputs['X']); nt.links.new(gy, cxy.inputs['Y'])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(cxy.outputs[0], ln.inputs[0]); r = ln.outputs['Value']
    a = mth('FLOORED_MODULO', mth('SUBTRACT', mth('ARCTAN2', gy, gx), v1=math.pi / 2), v1=2 * math.pi)   # 0 = north
    q = math.pi / 4
    kf = mth('FLOOR', mth('ADD', mth('DIVIDE', a, v1=q), v1=0.5))
    kk = mth('FLOORED_MODULO', kf, v1=8.0)
    dl = mth('SUBTRACT', a, mth('MULTIPLY', kf, v1=q))                   # signed offset from the point axis
    is_long = mth('LESS_THAN', mth('FLOORED_MODULO', kk, v1=2.0), v1=0.5)
    Lk = mth('ADD', mth('MULTIPLY', is_long, v1=L_LONG - L_SHORT), v1=L_SHORT)
    px = mth('MULTIPLY', r, mth('COSINE', dl)); py = mth('MULTIPLY', r, mth('ABSOLUTE', mth('SINE', dl)))
    vx, vy = R_IN * math.cos(math.pi / 8), R_IN * math.sin(math.pi / 8)
    # cross((V - T), (P - T)) > 0  ->  inside the point
    cr = mth('SUBTRACT', mth('MULTIPLY', mth('SUBTRACT', v0=vx, bb=Lk), py),
             mth('MULTIPLY', mth('SUBTRACT', v0=vy, v1=0.0) if False else nt.nodes.new('ShaderNodeValue').outputs[0], mth('SUBTRACT', px, Lk)))
    vyn = cr.links[0].from_node if False else None
    # (patch the constant vy into the Value node above)
    for n in nt.nodes:
        if n.type == 'VALUE' and abs(n.outputs[0].default_value) < 1e-12: n.outputs[0].default_value = vy
    inside = mth('MAXIMUM', mth('GREATER_THAN', cr, v1=0.0), mth('LESS_THAN', r, v1=R_IN * 0.9))
    light = mth('GREATER_THAN', dl, v1=0.0)
    edge_cr = mth('ABSOLUTE', cr)
    ringd = mth('ABSOLUTE', mth('SUBTRACT', r, v1=0.081))
    in_ring = mth('LESS_THAN', ringd, v1=0.0028)
    cols = {}
    for nm, asset, fb, tint, sc in (('maple', 'white_maple_veneer', '#E3CFA8', '#EAD5B2', 3.5), ('walnut', 'black_walnut_veneer_01', '#3A2418', '#4A2E1E', 4.5),
                                    ('cherry', 'cherry_veneer', '#8E4A2E', '#96583A', 4.0), ('teak', 'teak_veneer', '#B08A4E', '#C9A060', 7.0)):
        tx = tex_nodes(nt, asset, sc, tc.outputs['Object'])
        if tx:
            mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin(tint)
            nt.links.new(tx['diff'].outputs['Color'], mx.inputs['A']); cols[nm] = (mx.outputs['Result'], tx)
        else:
            rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin(fb); cols[nm] = (rgb.outputs[0], None)
    def mix(fac, A, Bc):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(fac, mx.inputs['Factor']); nt.links.new(A, mx.inputs['A']); nt.links.new(Bc, mx.inputs['B']); return mx.outputs['Result']
    long_col = mix(light, cols['walnut'][0], cols['teak'][0])
    short_col = mix(light, cols['walnut'][0], cols['cherry'][0])
    star = mix(is_long, short_col, long_col)
    field = mix(in_ring, cols['maple'][0], cols['walnut'][0])
    col = mix(inside, field, star)
    # holly stringing along the point edges and the axis line
    s1 = nt.nodes.new('ShaderNodeMapRange'); s1.interpolation_type = 'SMOOTHSTEP'
    s1.inputs['From Min'].default_value = 0.000020; s1.inputs['From Max'].default_value = 0.000008
    nt.links.new(edge_cr, s1.inputs['Value'])
    axd = mth('MULTIPLY', mth('ABSOLUTE', mth('SINE', dl)), r)
    s2 = nt.nodes.new('ShaderNodeMapRange'); s2.interpolation_type = 'SMOOTHSTEP'
    s2.inputs['From Min'].default_value = 0.00040; s2.inputs['From Max'].default_value = 0.00022
    nt.links.new(axd, s2.inputs['Value'])
    strg = mth('MAXIMUM', mth('MULTIPLY', s1.outputs['Result'], mth('LESS_THAN', r, bb=Lk)), mth('MULTIPLY', s2.outputs['Result'], inside))
    holly = nt.nodes.new('ShaderNodeRGB'); holly.outputs[0].default_value = L.hex_lin('#E8DCC2')
    col = mix(strg, col, holly.outputs[0])
    nt.links.new(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.40
    if cols['maple'][1] and 'nor' in cols['maple'][1]:
        nm_ = nt.nodes.new('ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value = 0.4
        nt.links.new(cols['maple'][1]['nor'].outputs['Color'], nm_.inputs['Color']); nt.links.new(nm_.outputs['Normal'], b.inputs['Normal'])
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.25
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.35
    return m

tile_m = mat_rose()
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
    ob['hx'] = t['x']; ob['hy'] = t['y']                        # the piece of the rose this tile carries
    piv = L.empty(f'Tile_Pivot_{n}')
    ob.parent = piv; ob.location = (0, 0, -TT / 2)
    L.bake_transform(piv, lambda f, t=t: ((tile_pos(t, f)[0], tile_pos(t, f)[1], TOP + tile_pos(t, f)[2]), None, None), 1, F + 1)

# ---------------- events ----------------
NOTES = [0, 2, 4, 7, 9, 12, 14]
def fr(x): return (x - 1) % F + 1
events = []
for k, (a, b) in enumerate(PAIRS):
    s = SOLVE0 + SOLVE_DT * k; pan = (idx[a]['x'] + idx[b]['x']) / 0.12
    events.append({'frame': fr(s + 1), 'type': 'tile_lift', 'intensity': 0.45, 'pan': pan})
    events.append({'frame': fr(s + SWAP), 'type': 'tile_click', 'intensity': 0.65, 'pan': pan})
    events.append({'frame': fr(s + SWAP), 'type': 'tile_note', 'intensity': 0.6, 'pan': pan, 'pitch': 2 ** (NOTES[k] / 12)})
    events.append({'frame': fr(s + SWAP + 2), 'type': 'tile_click', 'intensity': 0.5, 'pan': -pan})
    events.append({'frame': fr(BURST + 4 * k + SWAP), 'type': 'cascade_click', 'intensity': 0.5, 'pan': pan})
events.append({'frame': fr(PAYOFF + 9), 'type': 'rose_chime', 'intensity': 0.7})
events.append({'frame': fr(BURST - 2), 'type': 'wave_start', 'intensity': 0.55})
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

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed tile swaps (seven disjoint pairs, solved in turn, re-swapped in a burst)'})
