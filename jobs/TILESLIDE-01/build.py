"""TILESLIDE-01 - Azulejo Tile Slide (satisfy.exe factory job).

Nine hand-painted azulejo tiles (cobalt on white glaze) slide one by one down a gently tilted walnut tray with
brass lane dividers and seat against a brass gate, bottom row first. Each tile carries one ninth of a cobalt
medallion; the ninth completes it (payoff, held 1.6 s). Then the brass gate drops, all nine slide out of frame
down the slope, the gate swings back up with a latch, and the first tile of the next set is already sliding in.
Sound test: each seat plays the next C-pentatonic note (vibraphone C4..G5), the payoff resolves to a celesta C6.
All motion is rigid and analytic (gravity slide with friction), keyed every frame. T1.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=1203)
TAU = 2 * math.pi

# ---------------- board geometry (board-local: u across, v up the slope, w normal) ----------------
TILT = math.radians(16)
TS, TT, PITCH = 0.042, 0.008, 0.0435      # tile size, thickness, lane/row pitch
COLS = [-PITCH, 0.0, PITCH]
ROW_V = [TS / 2 + 0.001 + PITCH * r for r in range(3)]
V_MED = ROW_V[1]                          # medallion centre (board coords)
V_PARK = 0.36                             # parked up-slope, just out of frame
ACC = 0.35                                # m/s^2 down the slope: felt lanes, gentle tilt -> each slide ~1.4 s, seat at 0.5 m/s
ORDER = [(r, cidx) for r in range(3) for cidx in (0, 1, 2)]
SEAT = [24 + 19 * k for k in range(8)] + [185]   # seats 24..157, then the ninth after a 0.9 s breath (a silent slide)
GATE_DN0, GATE_DN1 = 228, 234
EXIT0 = 234
GATE_UP0, GATE_UP1 = 266, 276

def slide_v(k, g):
    """Tile k's v at loop frame g during its entry (slides from rest at V_PARK and seats at SEAT[k])."""
    vs = ROW_V[ORDER[k][0]]
    d = V_PARK - vs
    T_s = math.sqrt(2 * d / ACC) * FPS                     # frames of slide
    t0 = SEAT[k] - T_s
    if g <= t0: return V_PARK
    if g < SEAT[k]:
        t = (g - t0) / FPS; return V_PARK - 0.5 * ACC * t * t
    u = g - SEAT[k]                                        # tiny rebound off the stop / previous tile
    return vs + 0.0012 * math.sin(math.pi * min(u, 5) / 5) * math.exp(-u / 3)
ENTRY0 = [SEAT[k] - math.sqrt(2 * (V_PARK - ROW_V[ORDER[k][0]]) / ACC) * FPS for k in range(9)]

def tile_v(k, f):
    g = (f - 1) % F + 1
    if g >= EXIT0:                                         # gate open: everything slides out down the slope
        if g >= GATE_UP0: return V_PARK
        t = (g - EXIT0 - 2 * (2 - ORDER[k][0]) * 0) / FPS
        return ROW_V[ORDER[k][0]] - 0.5 * ACC * 3.0 * max(t, 0) ** 2      # gate open: tiles leave faster down the bare end
    if ENTRY0[k] > 0: return slide_v(k, g)
    return slide_v(k, g if g < SEAT[k] + 60 else g)        # (tile 0 starts sliding before frame 1, see wrap below)

def tile_v_wrapped(k, f):
    g = (f - 1) % F + 1
    if ENTRY0[k] <= 0 and g >= GATE_UP0:                   # tile 0 begins its slide in the previous loop
        return slide_v(k, g - F)
    return tile_v(k, f)

for k in range(9):
    assert abs(tile_v_wrapped(k, 1) - tile_v_wrapped(k, F + 1)) < 1e-12
    for f in range(1, F + 1):
        assert tile_v_wrapped(k, f) <= V_PARK + 1e-9

def gate_angle(f):
    g = (f - 1) % F + 1
    if GATE_DN0 <= g < GATE_DN1: return math.radians(95) * L.ease_io((g - GATE_DN0) / (GATE_DN1 - GATE_DN0))
    if GATE_DN1 <= g < GATE_UP0: return math.radians(95)
    if GATE_UP0 <= g < GATE_UP1: return math.radians(95) * (1 - L.ease_io((g - GATE_UP0) / (GATE_UP1 - GATE_UP0)))
    return 0.0

# ---------------- materials ----------------
def mat_azulejo(name, off_u, off_v):
    """White tin glaze with a hand-painted cobalt medallion sampled at this tile's final place in the 3x3 set."""
    m, nt, b = L.nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'; add.inputs[1].default_value = (off_u, off_v, 0.0)
    nt.links.new(tc.outputs['Object'], add.inputs[0])
    wob = nt.nodes.new('ShaderNodeTexNoise'); wob.inputs['Scale'].default_value = 60.0; wob.inputs['Detail'].default_value = 3.0
    nt.links.new(add.outputs['Vector'], wob.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(add.outputs['Vector'], sep.inputs[0])
    def M(op, a, bb=None, v1=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if hasattr(a, 'bl_idname') or not isinstance(a, (int, float)): nt.links.new(a, n.inputs[0])
        else: n.inputs[0].default_value = a
        if bb is not None:
            if not isinstance(bb, (int, float)): nt.links.new(bb, n.inputs[1])
            else: n.inputs[1].default_value = bb
        return n.outputs[0]
    x, y = sep.outputs['X'], sep.outputs['Y']
    r = M('SQRT', M('ADD', M('MULTIPLY', x, x), M('MULTIPLY', y, y)))
    r = M('ADD', r, M('MULTIPLY', M('SUBTRACT', wob.outputs['Fac'], 0.5), 0.0030))     # brush wobble
    th = M('ARCTAN2', y, x)
    def band(val, centre, half, soft=0.0007):
        d = M('ABSOLUTE', M('SUBTRACT', val, centre))
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
        mr.inputs['From Min'].default_value = half + soft; mr.inputs['From Max'].default_value = half
        nt.links.new(d, mr.inputs['Value']); return mr.outputs['Result']
    def below(val, edge, soft=0.0008):
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
        mr.inputs['From Min'].default_value = edge + soft; mr.inputs['From Max'].default_value = edge - soft
        if isinstance(edge, (int, float)):
            nt.links.new(val, mr.inputs['Value']); return mr.outputs['Result']
    # petals: r < 0.046 * (0.45 + 0.55 |cos 4 theta|), outside the centre ring
    c4 = M('ABSOLUTE', M('COSINE', M('MULTIPLY', th, 4.0)))
    lim = M('MULTIPLY', M('ADD', M('MULTIPLY', c4, 0.55), 0.45), 0.047)
    pet = M('SUBTRACT', lim, r)                                     # > 0 inside the petal outline
    mrp = nt.nodes.new('ShaderNodeMapRange'); mrp.interpolation_type = 'SMOOTHSTEP'
    mrp.inputs['From Min'].default_value = -0.0006; mrp.inputs['From Max'].default_value = 0.0006
    nt.links.new(pet, mrp.inputs['Value'])
    petal_fill = mrp.outputs['Result']                               # pale cobalt wash inside the petals (own colour below)
    petal_line = band(pet, 0.0, 0.0009)                            # dark outline
    ring1 = band(r, 0.061, 0.0021)
    ring2 = band(r, 0.017, 0.0016)
    core = below(r, 0.009)
    dots_r = band(r, 0.0675, 0.0024)
    dots_a = M('POWER', M('ABSOLUTE', M('COSINE', M('MULTIPLY', th, 8.0))), 6.0)
    dots = M('MULTIPLY', dots_r, M('GREATER_THAN', dots_a, 0.55))
    corner_r = M('SQRT', M('ADD', M('MULTIPLY', M('SUBTRACT', M('ABSOLUTE', x), 0.0653), M('SUBTRACT', M('ABSOLUTE', x), 0.0653)),
                                  M('MULTIPLY', M('SUBTRACT', M('ABSOLUTE', y), 0.0653), M('SUBTRACT', M('ABSOLUTE', y), 0.0653))))
    corners = band(corner_r, 0.016, 0.0025)
    mask = M('MULTIPLY', petal_line, 1.0)
    for part in (ring1, ring2, core, dots, corners):
        mask = M('MAXIMUM', mask, part)
    mask = M('MINIMUM', mask, 1.0)
    # hand-painted cobalt: density varies with the brush load (noise), the wash is a lighter cobalt
    load = nt.nodes.new('ShaderNodeTexNoise'); load.inputs['Scale'].default_value = 90.0; load.inputs['Detail'].default_value = 4.0
    nt.links.new(add.outputs['Vector'], load.inputs['Vector'])
    dens = M('ADD', M('MULTIPLY', load.outputs['Fac'], 0.40), 0.80)
    wash = nt.nodes.new('ShaderNodeMix'); wash.data_type = 'RGBA'
    wash.inputs['A'].default_value = L.hex_lin('#F3EFE4'); wash.inputs['B'].default_value = L.hex_lin('#8FA9DA')
    nt.links.new(M('MULTIPLY', petal_fill, dens), wash.inputs['Factor'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(wash.outputs['Result'], mix.inputs['A']); mix.inputs['B'].default_value = L.hex_lin('#1C3A8E')
    nt.links.new(M('MINIMUM', M('MULTIPLY', mask, dens), 1.0), mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.12
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.8
    cr = L.sock(b, 'Coat Roughness', 'Clearcoat Roughness'); cr.default_value = 0.04
    # glaze waviness + fine crazing in the bump
    wv = nt.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 140.0; nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 260.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    cz = nt.nodes.new('ShaderNodeMapRange'); cz.inputs['From Min'].default_value = 0.0; cz.inputs['From Max'].default_value = 0.025
    cz.inputs['To Min'].default_value = 0.0; cz.inputs['To Max'].default_value = 1.0; nt.links.new(vo.outputs['Distance'], cz.inputs['Value'])
    h = M('ADD', M('MULTIPLY', wv.outputs['Fac'], 0.6), M('MULTIPLY', cz.outputs['Result'], 0.15))
    bp = L.bump(nt, h, 0.12, 0.0004); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

walnut = L.mat_pbr(c, 'Tray_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Tray_Walnut'), scale=5.0, normal=0.5,
                   tint=L.hex_lin('#4A3426'), rough_mul=2.0)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.2
brass = L.mat_metal('Lane_Brass', L.BRASS, rough=(0.20, 0.30), aniso=0.5)
felt = L.mat_simple('Lane_Felt', '#20262E', 0.92, noise_scale=900, bump_s=0.3, var=0.25)
L.sock(felt.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.08

# ---------------- set ----------------
field = L.colour_field(c, '#22324A', cam_az_deg=-90, dist=0.70, width=3.0, height=1.8, z0=-0.30, curve_r=0.35, wash=0.0)
desk = L.box('Desk_Walnut', 1.4, 1.2, 0.03, walnut, bevel=0.003); desk.location = (0, 0.2, -0.015)

board = L.empty('Board'); board.location = (0, -0.035, 0.012); board.rotation_euler = (TILT, 0, 0)
TW, TL = 3 * PITCH + 0.026, 0.62
floor_ = L.box('Tray_Floor', TW - 0.016, TL, 0.004, felt, bevel=0.0008); floor_.parent = board; floor_.location = (0, TL / 2 - 0.02, -0.002)
for sx in (-1, 1):
    side = L.box(f'Tray_Side_{sx}', 0.008, TL, 0.016, walnut, bevel=0.0012); side.parent = board; side.location = (sx * (TW / 2 - 0.004), TL / 2 - 0.02, 0.004)
for sx in (-0.5, 0.5):
    lane = L.box(f'Lane_Divider_{sx}', 0.0016, TL - 0.02, 0.0045, brass, bevel=0.0003); lane.parent = board; lane.location = (sx * PITCH, TL / 2 - 0.01, 0.00225)
legs = L.box('Tray_Stand', TW - 0.02, 0.012, 0.16, walnut, bevel=0.0015); legs.location = (0, 0.40, 0.06)
gate_piv = L.empty('Gate_Pivot', parent=board); gate_piv.location = (0, -0.0035, 0.0)
gate = L.box('Brass_Gate', 3 * PITCH + 0.004, 0.005, 0.012, brass, bevel=0.0008); gate.parent = gate_piv; gate.location = (0, 0, 0.006)
for sx in (-1, 1):
    hinge = L.cyl(f'Gate_Hinge_{sx}', 0.0035, 0.008, 32, brass); hinge.parent = board
    hinge.rotation_euler = (0, math.radians(90), 0); hinge.location = (sx * (TW / 2 - 0.004), -0.0035, 0.0)
L.bake_transform(gate_piv, lambda f: (None, (-gate_angle(f), 0.0, 0.0), None), 1, F + 1)
L.engrave_brand(c, desk, (0.052, -0.062, 0.0), (0, 0, 0), size=0.0050, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#E6DAC3', 0.5))

tiles = []
for k, (row, col) in enumerate(ORDER):
    m = mat_azulejo(f'Azulejo_{k}', COLS[col], ROW_V[row] - V_MED)
    t = L.box(f'Tile_{k}', TS, TS, TT, m, bevel=0.0012, segments=3); t.parent = board
    t.rotation_euler = (0, 0, math.radians((k * 37) % 7 - 3) * 0.0)
    L.bake_transform(t, lambda f, k=k, col=col: ((COLS[col], tile_v_wrapped(k, f), TT / 2 + 0.0005), None, None), 1, F + 1)
    for fc in L.fcurves(t):                                   # the jump back up-slope happens out of frame
        for kp in fc.keyframe_points:
            if int(round(kp.co[0])) == GATE_UP0 - 1: kp.interpolation = 'CONSTANT'
    tiles.append(t)

def loop_state(f):
    return [gate_angle(f)] + [tile_v_wrapped(k, f) for k in range(9)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events (pan follows the lane) ----------------
events = []
for k, (row, col) in enumerate(ORDER):
    pan = COLS[col] / PITCH * 0.55
    e0 = ENTRY0[k] % F or F
    if k < 8: events.append({'frame': round(e0 + 8) % F or F, 'type': 'tile_slide', 'intensity': 0.45, 'pan': pan})   # the ninth slides in silence
    events.append({'frame': SEAT[k], 'type': 'tile_seat', 'intensity': 0.7, 'pan': pan})
events.append({'frame': SEAT[-1] + 3, 'type': 'medallion_complete', 'intensity': 0.8})
events.append({'frame': GATE_DN0 + 2, 'type': 'gate_drop', 'intensity': 0.55})
events.append({'frame': EXIT0 + 4, 'type': 'tiles_exit', 'intensity': 0.6})
events.append({'frame': 254, 'type': 'tiles_exit', 'intensity': 0.4})
events.append({'frame': GATE_UP0 - 1, 'type': 'gate_rise', 'intensity': 0.45})
for fs in (281, 293, 6):                         # the next set's first tile is already sliding in across the loop point
    events.append({'frame': fs, 'type': 'tile_slide', 'intensity': 0.45, 'pan': COLS[0] / PITCH * 0.55})
events.append({'frame': GATE_UP1, 'type': 'gate_latch', 'intensity': 0.55})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (DOMES/POPRING recipe) ----------------
L.rig_window_bounce(c, window_energy=95.0, window_size=(0.6, 0.35), window_loc=(-0.35, 0.80, 0.30), mullions=False,
                    kelvin_key=5000, exposure=-0.1, target=(0, 0.02, 0.03))
L._area('Fill_Front', 2.5, 0.45, L.kelvin(5600), (0.10, -0.60, 0.30), (0.0, 0.0, 0.03), size_y=0.15)
L._area('Rim_Warm', 2.5, 0.25, (1.0, 0.80, 0.62), (0.30, 0.50, 0.20), (0, 0.05, 0.03), size_y=0.10)
L.hdri(c, 'studio_small_09', strength=0.15, rot_deg=60)     # real reflections in the glaze
L.camera(c, target=(0.0, 0.075, 0.032), az_deg=-90, el_deg=62, dist=0.37, lens=75, fstop=11.0)

L.finish(c, events, {'loop_max_error': err, 'motion': 'rigid keyed gravity slides + gate'})
