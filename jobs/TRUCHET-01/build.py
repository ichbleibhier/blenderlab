"""TRUCHET-01 - Marquetry Truchet Turn (satisfy.exe factory job).

A walnut board holds 24 square maple tiles (4 x 6). Each tile is marquetry: a walnut ribbon inlaid as two quarter
arcs (a Truchet tile), edged with fine brass stringing. Half the tiles sit a quarter-turn wrong, so the ribbons
wander. One by one, each wrong tile lifts a hair, turns 90 degrees on its pivot and drops into place with a soft
wooden click and a kalimba note, climbing a scale, until the ribbons close into a perfect field of rings (payoff,
held 1.5 s, chime). Then a diagonal wave sweeps the board and the same twelve tiles turn another quarter in a
cascade of clicks: the rings unravel into a new meander, and the next solve begins.
Each tile is 180-degree symmetric, so a tile that has turned twice (180 degrees) looks exactly as it started:
the loop runs forward, never reversed. Rigid keyframes only. T1.
"""
import sys, pathlib, math, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=4412)
rng = random.Random(5)

NC, NR = 4, 6
S = 0.040                                     # tile size
GAP = 0.0009
PITCH = S + GAP
TT = 0.008                                    # tile thickness
BORDER = 0.020
BX, BY, BT = NC * PITCH + 2 * BORDER, NR * PITCH + 2 * BORDER, 0.022
TOP = BT                                      # tile tops flush with the board top
W_RIB = 0.0058                                # walnut ribbon width
W_STR = 0.0007                               # brass stringing
TILEX = [(i - (NC - 1) / 2) * PITCH for i in range(NC)]
TILEY = [(j - (NR - 1) / 2) * PITCH for j in range(NR)]

tiles = []
for j in range(NR):
    for i in range(NC):
        tiles.append({'i': i, 'j': j, 'x': TILEX[i], 'y': TILEY[j], 'target': 90.0 * ((i + j) % 2)})
# twelve wrong tiles, spread out (no more than 3 per row)
wrong = []
for j in range(NR):
    cand = [t for t in tiles if t['j'] == j]
    rng.shuffle(cand); wrong += cand[:2]
wrong_ids = {id(t) for t in wrong}
for t in tiles: t['wrong'] = id(t) in wrong_ids
# solve order: a wandering path that touches every part of the board
order = sorted(wrong, key=lambda t: (t['j'] * 7 + (t['i'] * 5 if t['j'] % 2 else (3 - t['i']) * 5)) % 23)
SOLVE0, SOLVE_DT = 0, 14
TURN = 8                                      # frames per quarter turn
for k, t in enumerate(order):
    t['solve'] = SOLVE0 + SOLVE_DT * k
LAST = SOLVE0 + SOLVE_DT * (len(order) - 1) + 4 + 8 + 5
PAYOFF = LAST + 2
WAVE0 = PAYOFF + 46                           # 1.5 s hold, then the diagonal wave
for t in wrong:
    d = t['i'] + (NR - 1 - t['j'])            # diagonal from the top-left corner
    t['scramble'] = WAVE0 + 6 * d + (2 if t['i'] % 2 else 0)
assert max(t['scramble'] for t in wrong) + 17 < F - 14, max(t['scramble'] for t in wrong)

UP, DN = 4, 5                                 # frames to rise clear of the neighbours / to drop back in
H_LIFT = TT + 0.003                           # the tile pops up on its pivot pin, clear of the board, turns, drops
DUR = UP + TURN + DN

def quarter(u):
    """Progress 0..1 of a quarter turn u frames after the tile starts to rise (turns only while lifted)."""
    v = u - UP
    if v <= 0: return 0.0
    if v < TURN: return L.ease_io(v / TURN)
    return 1.0

def lift(u):
    if u <= 0: return 0.0
    if u < UP: return H_LIFT * L.ease_io(u / UP)
    if u < UP + TURN: return H_LIFT
    v = u - UP - TURN
    if v < DN: return H_LIFT * (1 - (v / DN) ** 2)                # falls back into its pocket
    w = v - DN
    if w < 6: return 0.0007 * math.sin(math.pi * w / 3) * math.exp(-w / 1.5) if w < 3 else 0.0
    return 0.0

def tile_angle(t, f):
    """Degrees; continuous over the loop (a wrong tile turns 180 degrees per loop: identical by symmetry)."""
    g = (f - 1) % F + 1
    if not t['wrong']: return t['target']
    a = t['target'] + 90.0
    a += 90.0 * quarter(g - t['solve'])
    a += 90.0 * quarter(g - t['scramble'])
    return a

def tile_z(t, f):
    g = (f - 1) % F + 1
    if not t['wrong']: return 0.0
    return lift(g - t['solve']) + lift(g - t['scramble'])

def loop_state(f):
    out = []
    for t in tiles:
        a = math.radians(tile_angle(t, f))
        out += [math.sin(2 * a), math.cos(2 * a), tile_z(t, f)]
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

def mat_tile():
    """Maple ground, walnut Truchet ribbon (two quarter arcs), brass stringing - all in the tile's own object space."""
    m, nt, b = L.nodes_mat('Tile_Marquetry')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    def dist_to(cx, cy):
        dx = nt.nodes.new('ShaderNodeMath'); dx.operation = 'SUBTRACT'; dx.inputs[1].default_value = cx
        dy = nt.nodes.new('ShaderNodeMath'); dy.operation = 'SUBTRACT'; dy.inputs[1].default_value = cy
        nt.links.new(sep.outputs['X'], dx.inputs[0]); nt.links.new(sep.outputs['Y'], dy.inputs[0])
        cv = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(dx.outputs[0], cv.inputs['X']); nt.links.new(dy.outputs[0], cv.inputs['Y'])
        ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(cv.outputs[0], ln.inputs[0])
        e = nt.nodes.new('ShaderNodeMath'); e.operation = 'SUBTRACT'; e.inputs[1].default_value = S / 2
        nt.links.new(ln.outputs['Value'], e.inputs[0])
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'ABSOLUTE'; nt.links.new(e.outputs[0], a.inputs[0])
        return a.outputs[0]
    dA, dB = dist_to(-S / 2, -S / 2), dist_to(S / 2, S / 2)
    dmin = nt.nodes.new('ShaderNodeMath'); dmin.operation = 'MINIMUM'; nt.links.new(dA, dmin.inputs[0]); nt.links.new(dB, dmin.inputs[1])
    def band(lo, hi):
        """1 where lo <= dmin < hi (anti-aliased a little)."""
        m1 = nt.nodes.new('ShaderNodeMapRange'); m1.interpolation_type = 'SMOOTHSTEP'
        m1.inputs['From Min'].default_value = hi + 0.00012; m1.inputs['From Max'].default_value = hi - 0.00012
        nt.links.new(dmin.outputs[0], m1.inputs['Value'])
        if lo <= 0: return m1.outputs['Result']
        m2 = nt.nodes.new('ShaderNodeMapRange'); m2.interpolation_type = 'SMOOTHSTEP'
        m2.inputs['From Min'].default_value = lo - 0.00012; m2.inputs['From Max'].default_value = lo + 0.00012
        nt.links.new(dmin.outputs[0], m2.inputs['Value'])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
        nt.links.new(m1.outputs['Result'], mm.inputs[0]); nt.links.new(m2.outputs['Result'], mm.inputs[1]); return mm.outputs[0]
    rib = band(0.0, W_RIB / 2)                                           # walnut ribbon
    strg = band(W_RIB / 2, W_RIB / 2 + W_STR)                            # brass stringing either side
    maple = tex_nodes(nt, 'white_maple_veneer', 3.5, tc.outputs['Object'])
    walnut = tex_nodes(nt, 'black_walnut_veneer_01', 5.0, tc.outputs['Object'])
    def colour(texs, fallback, tint):
        if texs:
            mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin(tint)
            nt.links.new(texs['diff'].outputs['Color'], mx.inputs['A']); return mx.outputs['Result']
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin(fallback); return rgb.outputs[0]
    c_maple = colour(maple, '#E3CFA8', '#E9D3B0')
    c_wal = colour(walnut, '#4A3022', '#5A3A26')
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'
    nt.links.new(rib, m1.inputs['Factor']); nt.links.new(c_maple, m1.inputs['A']); nt.links.new(c_wal, m1.inputs['B'])
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs['B'].default_value = L.hex_lin('#B8914A')
    nt.links.new(strg, m2.inputs['Factor']); nt.links.new(m1.outputs['Result'], m2.inputs['A'])
    nt.links.new(m2.outputs['Result'], b.inputs['Base Color'])
    nt.links.new(strg, b.inputs['Metallic'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.42; rr.inputs['To Max'].default_value = 0.26
    nt.links.new(strg, rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    if maple and 'nor' in maple:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.5
        nt.links.new(maple['nor'].outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.25           # oiled and waxed: a soft sheen
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.35
    return m

tile_m = mat_tile()
board_m = L.mat_pbr(c, 'Board_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Board_Walnut'), scale=4.0, normal=0.6,
                    tint=L.hex_lin('#2E1A0F'), rough_mul=1.25)
L.sock(board_m.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.3   # oiled, not lacquered
brass = L.mat_metal('Pivot_Brass', '#C9A055', rough=(0.30, 0.38), aniso=0.0, recess_hex='#5E4520')

def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])

# ---------------- set: leather desk (slate blue) fills the frame ----------------
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#22344A', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
recolour(leather, '#142236', keep=0.25)
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06
desk = L.box('Desk_Top', 1.6, 1.4, 0.03, leather, bevel=0.003); desk.location = (0, 0.30, -0.015)
field = L.colour_field(c, '#142236', cam_az_deg=-90, dist=0.80, width=3.0, height=1.8, z0=-0.32, curve_r=0.35, wash=0.0)

board = L.box('Walnut_Board', BX, BY, BT, board_m, bevel=0.0025); board.location = (0, 0, BT / 2)
well = L.box('Tile_Well', NC * PITCH + 0.0006, NR * PITCH + 0.0006, 0.019, None); well.location = (0, 0, BT)
bo = board.modifiers.new('well', 'BOOLEAN'); bo.object = well; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
with bpy.context.temp_override(object=board, active_object=board):
    bpy.ops.object.modifier_apply(modifier='well')
bpy.data.objects.remove(well)
for poly in board.data.polygons: poly.use_smooth = False
L.engrave_brand(c, board, (0.006, -BY / 2 + 0.0095, BT), (0, 0, 0), size=0.0050, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#D8CBB0', 0.5))

tile_objs = []
for n, t in enumerate(tiles):
    ob = L.box(f'Tile_{n}', S, S, TT, tile_m, bevel=0.0006)
    piv = L.empty(f'Tile_Pivot_{n}')
    ob.parent = piv; ob.location = (0, 0, -TT / 2)
    pn = L.cyl(f'Tile_Pin_{n}', 0.0021, 0.016, 24, brass); pn.parent = piv; pn.location = (0, 0, -TT - 0.008 + 0.0005)   # brass pivot pin under the tile
    L.bake_transform(piv, lambda f, t=t: ((t['x'], t['y'], TOP + tile_z(t, f)), (0.0, 0.0, math.radians(tile_angle(t, f))), None), 1, F + 1)
    tile_objs.append(piv)

# ---------------- events ----------------
NOTES = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26]
events = []
for k, t in enumerate(order):
    pan = t['x'] / 0.07 * 0.6
    events.append({'frame': t['solve'] + DUR, 'type': 'tile_click', 'intensity': 0.65, 'pan': pan})
    events.append({'frame': t['solve'] + DUR, 'type': 'tile_note', 'intensity': 0.6, 'pan': pan, 'pitch': 2 ** (NOTES[k] / 12)})
    events.append({'frame': t['solve'] + 1, 'type': 'tile_turn', 'intensity': 0.4, 'pan': pan})
events.append({'frame': PAYOFF + 10, 'type': 'rings_chime', 'intensity': 0.7})
events.append({'frame': WAVE0 - 2, 'type': 'wave_start', 'intensity': 0.55})
for t in wrong:
    events.append({'frame': t['scramble'] + 1, 'type': 'tile_turn', 'intensity': 0.3, 'pan': t['x'] / 0.07 * 0.6})
for t in wrong:
    events.append({'frame': t['scramble'] + DUR, 'type': 'cascade_click', 'intensity': 0.5, 'pan': t['x'] / 0.07 * 0.6})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (SANDTABLE-01 window recipe) ----------------
L.rig_window_bounce(c, window_energy=80.0, window_size=(0.6, 0.30), window_loc=(-0.35, 1.05, 0.20), mullions=False,
                    kelvin_key=4800, exposure=0.9, target=(0, 0, TOP))
L._area('Fill_Front', 1.6, 0.45, L.kelvin(5600), (0.06, -0.55, 0.18), (0.0, -0.10, TOP), size_y=0.12)
L._area('Key_Soft_Front', 1.4, 0.40, L.kelvin(5200), (0.0, -0.30, 0.60), (0.0, 0.0, TOP), size_y=0.30)
bpy.data.objects['Key_Soft_Front'].visible_glossy = False
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.20), (0, 0, TOP), size_y=0.10)
L.camera(c, target=(0.0, -0.006, TOP), az_deg=-90, el_deg=70, dist=0.47, lens=75, fstop=16.0)
bpy.data.objects['Focus'].location = (0.0, -0.03, TOP)

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed tile pivots (quarter turns, 180-degree tile symmetry)'})
