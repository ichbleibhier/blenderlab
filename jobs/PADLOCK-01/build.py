"""PADLOCK-01 - Brass Combination Padlock (satisfy.exe factory job).

A heavy brass four-wheel combination padlock stands on a walnut desk. One wheel at a time, the knurled brass
wheels tick detent by detent onto their digits (2-5-8-0), each final step seating with a firmer click; when the
fourth wheel lands, the steel shackle springs up and swings open a little (payoff, held 1.6 s). Then the shackle
swings back and is pressed home with a solid clack, and all four wheels scramble under a soft whir to new digits,
the first wheel already ticking as the loop wraps.
Sound test (precise mechanism): layered real recordings (metal tick body + a quiet thread-whir texture under every
rotation), a latch + bell on the shackle, a distinct magnet clack on the reset. All motion rigid and keyed. T1.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=2580)
TAU = 2 * math.pi
STEP = TAU / 10

# ---------------- dimensions ----------------
BW, BD, BH = 0.066, 0.026, 0.074          # body
WR, WW, WGAP = 0.0098, 0.0094, 0.0016     # wheel radius, width, gap
WX = [(-1.5 + i) * (WW + WGAP) for i in range(4)]
WZ = 0.024                                # wheel axis height
WY = -BD / 2 + WR - 0.0030                # wheel axis depth: the front of the wheel stands 3 mm proud of the face
SH_R, SH_IN, SH_H = 0.0042, 0.034, 0.046  # shackle rod radius, inner width, height above body

# ---------------- combination choreography ----------------
START = [7, 1, 3, 6]                      # scrambled digits shown at the loop point
TARGET = [2, 5, 8, 0]
STEP_F = 6                                # frames per detent (5 ticks per second: readable)
def steps_needed(a, b): return (b - a) % 10 or 10
SEQ = []                                  # (wheel, start_frame, n_steps)
t = 0                                     # wheel 1 is already mid-detent on frame 1 (hook)
for w in range(4):
    n = steps_needed(START[w], TARGET[w]); SEQ.append((w, t, n)); t += n * STEP_F + 10
UNLOCK = t + 4                            # shackle pops (after a 0.5 s breath following the last seat)
assert UNLOCK < 200, UNLOCK
CLOSE0, CLOSE1 = 212, 226                 # shackle swings back and is pressed home
SCR0, SCR1 = 232, 284                     # wheels scramble back to START (each a different number of steps)
SCR_STEPS = [steps_needed(TARGET[w], START[w]) + 10 for w in range(4)]

def detent(u):
    """Angle progress within one detent: fast snap with a tiny settle (0..1)."""
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    s = min(u / 0.55, 1.0); s = s * s * (3 - 2 * s)
    return s + 0.05 * math.sin(math.pi * max(u - 0.55, 0) / 0.45) * (u > 0.55)

def wheel_digit_pos(w, f):
    """Continuous digit position of wheel w (digit index, increases as it ticks)."""
    g = (f - 1) % F + 1
    _, s0, n = SEQ[w]
    pos = START[w]
    if g >= s0:
        k = min(int((g - s0) // STEP_F), n)
        pos = START[w] + k + (detent(((g - s0) % STEP_F) / STEP_F) if k < n else 0.0)
    if g >= SCR0:                                           # scramble: steady whir through SCR_STEPS digits
        u = min((g - SCR0) / (SCR1 - SCR0), 1.0); u = u * u * (3 - 2 * u)
        pos = START[w] + n + SCR_STEPS[w] * u
    return pos
def wheel_angle(w, f):
    return -STEP * wheel_digit_pos(w, f)
for w in range(4):
    assert abs(((wheel_digit_pos(w, F + 1) - wheel_digit_pos(w, 1)) % 10)) < 1e-9 or abs((wheel_digit_pos(w, F + 1) - wheel_digit_pos(w, 1)) % 10 - 10) < 1e-9

def shackle(f):
    """(lift m, swing rad) of the shackle."""
    g = (f - 1) % F + 1
    if UNLOCK <= g < CLOSE0:
        u = g - UNLOCK
        lift = 0.011 * min(u / 3.0, 1.0) + 0.0012 * math.sin(math.pi * min(u, 8) / 8) * math.exp(-u / 4)
        swing = math.radians(28) * L.ease_io((u - 4) / 14)
        return lift, swing
    if CLOSE0 <= g < CLOSE1:
        u = (g - CLOSE0) / (CLOSE1 - CLOSE0)
        swing = math.radians(28) * (1 - L.ease_io(min(u / 0.6, 1)))
        lift = 0.011 * (1 - L.ease_io(max((u - 0.55) / 0.45, 0)))
        return lift, swing
    return 0.0, 0.0

# ---------------- materials ----------------
brass = L.mat_metal('Lock_Brass', '#C9A04E', rough=(0.20, 0.32), aniso=0.25, recess_hex='#4E3A1A')
brass_knurl = L.mat_metal('Wheel_Brass', '#C8A255', rough=(0.24, 0.36), aniso=0.0, recess_hex='#4A3618')
steel = L.mat_metal('Shackle_Steel', '#D3D7DC', rough=(0.10, 0.18), aniso=0.6, recess_hex='#3A3D42')
digit_m = L.mat_simple('Etch_Digit_Black', '#16110A', 0.6, metal=0.2)
walnut = L.mat_pbr(c, 'Desk_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Desk_Walnut'), scale=4.0, normal=0.5,
                   tint=L.hex_lin('#3A281C'), rough_mul=1.6)
L.sock(walnut.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.25

def mat_granite(name='Tray_Black_Granite'):
    m, nt, bs = L.nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1100.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = L.hex_lin('#08090A')
    cr.elements[1].position = 0.72; cr.elements[1].color = L.hex_lin('#131417')
    e = cr.elements.new(0.95); e.color = L.hex_lin('#24252A')
    e = cr.elements.new(0.993); e.color = L.hex_lin('#6A6864')
    nt.links.new(vo.outputs['Color'], ramp.inputs['Fac'])
    cl = L.noise(nt, 18.0, 4.0); mx = L.mix_rgb(nt, 'MULTIPLY', 0.35)
    nt.links.new(ramp.outputs['Color'], mx.inputs['A']); nt.links.new(cl.outputs['Color'], mx.inputs['B'])
    nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.08; rr.inputs['To Max'].default_value = 0.18
    nt.links.new(vo.outputs['Distance'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], bs.inputs['Roughness'])
    L.sock(bs, 'Coat Weight', 'Clearcoat').default_value = 0.45
    return m

granite = mat_granite('Desk_Black_Granite')

# knurl: fine ridges around each wheel (bump from a wave texture along the wheel's angle)
nt = brass_knurl.node_tree; bsdf = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'X'
wv.inputs['Scale'].default_value = 0.0; wv.inputs['Distortion'].default_value = 0.0
grad = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], grad.inputs[0])
at = nt.nodes.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; nt.links.new(grad.outputs['Y'], at.inputs[0]); nt.links.new(grad.outputs['X'], at.inputs[1])   # wheel-local: z is the axle
sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 60.0
nt.links.new(at.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], sn.inputs[0])
bk = L.bump(nt, sn.outputs[0], 0.35, 0.0002)
if not bsdf.inputs['Normal'].is_linked: nt.links.new(bk.outputs['Normal'], bsdf.inputs['Normal'])

# ---------------- set ----------------
field = L.colour_field(c, '#0A2350', cam_az_deg=-90, dist=0.45, width=3.0, height=1.8, z0=-0.30, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15
desk = L.box('Desk_Granite', 1.2, 0.8, 0.03, granite, bevel=0.003); desk.location = (0, 0.15, -0.015)

# body with a recessed channel for the wheels
body = L.box('Lock_Body', BW, BD, BH, brass, bevel=0.0035, segments=4); body.location = (0, 0, BH / 2)
chan = L.box('Wheel_Channel', 4 * (WW + WGAP) + 0.001, BD, 2 * WR + 0.003, None); chan.location = (0, WY + 0.0, WZ)
chan.location = (0, -BD / 2 + 0.0035 - BD / 2 + 0.0035, WZ)
chan.location = (0, -BD + 0.0062, WZ)
chan.hide_render = True; chan.hide_viewport = True
bo = body.modifiers.new('channel', 'BOOLEAN'); bo.object = chan; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
body.modifiers.move(len(body.modifiers) - 1, 0)
idx = L.box('Index_Line_L', 0.0016, 0.0006, 0.007, digit_m); idx.location = (WX[0] - WW / 2 - 0.004, -BD / 2 - 0.0002, WZ)
idx2 = L.box('Index_Line_R', 0.0016, 0.0006, 0.007, digit_m); idx2.location = (WX[3] + WW / 2 + 0.004, -BD / 2 - 0.0002, WZ)
L.engrave_brand(c, body, (0.0, -BD / 2, 0.056), (math.radians(90), 0, 0), size=0.0042, depth=0.0003, style='engraved')

wheels = []
for w, x in enumerate(WX):
    piv = L.empty(f'Wheel_{w}'); piv.location = (x, WY, WZ)
    rim = L.cyl(f'Wheel_Rim_{w}', WR, WW, 120, brass_knurl); rim.parent = piv; rim.rotation_euler = (0, math.radians(90), 0)
    bvw = rim.modifiers.new('bevel', 'BEVEL'); bvw.width = 0.0006; bvw.segments = 2; bvw.limit_method = 'ANGLE'
    for d in range(10):
        phi = STEP * d
        tx = L.text(f'Digit_{w}_{d}', str(d), 0.0052, 0.0002, digit_m)
        tx.parent = piv
        tx.location = (0.0, -(WR + 0.00005) * math.cos(phi), -(WR + 0.00005) * math.sin(phi))
        tx.rotation_euler = (math.radians(90) + phi, 0, 0)
    L.bake_transform(piv, lambda f, w=w: (None, (wheel_angle(w, f), 0.0, 0.0), None), 1, F + 1)
    wheels.append(piv)

# shackle: U of two legs + half torus, pivoting on the long (left) leg
sh = L.empty('Shackle'); sh.location = (-SH_IN / 2 - SH_R, 0, BH)
legL = L.cyl('Shackle_Leg_L', SH_R, SH_H + 0.020, 64, steel); legL.parent = sh; legL.location = (0, 0, (SH_H + 0.020) / 2 - 0.020)
legR = L.cyl('Shackle_Leg_R', SH_R, SH_H + 0.004, 64, steel); legR.parent = sh; legR.location = (SH_IN + 2 * SH_R, 0, (SH_H + 0.004) / 2 - 0.004)
bm = bmesh.new()
RT = SH_IN / 2 + SH_R
for i in range(49):
    a = math.pi * i / 48
    cx, cz = -RT * math.cos(a), RT * math.sin(a)
    for j in range(32):
        b = TAU * j / 32
        r = RT + SH_R * math.cos(b)
        bm.verts.new((-r * math.cos(a), SH_R * math.sin(b), r * math.sin(a)))
bm.verts.ensure_lookup_table()
for i in range(48):
    for j in range(32):
        a0, a1 = i * 32 + j, i * 32 + (j + 1) % 32
        bm.faces.new((bm.verts[a0], bm.verts[a1], bm.verts[a1 + 32], bm.verts[a0 + 32]))
me = bpy.data.meshes.new('Shackle_Bow'); bm.to_mesh(me); bm.free(); L.smooth_mesh(me)
bow = L.link('Shackle_Bow', me, steel, parent=sh); bow.location = (RT, 0, SH_H)
def sh_tf(f):
    lift, swing = shackle(f)
    return ((-SH_IN / 2 - SH_R, 0.0, BH + lift), (0.0, 0.0, swing), None)
L.bake_transform(sh, sh_tf, 1, F + 1)

def loop_state(f):
    return [math.cos(wheel_angle(w, f)) for w in range(4)] + [math.sin(wheel_angle(w, f)) for w in range(4)] + list(shackle(f))
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events (pan follows the wheel) ----------------
events = []
for w, s0, n in SEQ:
    pan = WX[w] / 0.016 * 0.5
    for k in range(n):
        typ = 'wheel_seat' if k == n - 1 else 'wheel_tick'
        events.append({'frame': s0 + k * STEP_F + 2, 'type': typ, 'intensity': 0.55 if typ == 'wheel_tick' else 0.75, 'pan': pan})
    if w < 2:                                   # one 3 s soft whir per early wheel: a continuous bed that has died away before the pop
        events.append({'frame': s0, 'type': 'wheel_whir', 'intensity': 0.5, 'pan': pan})
events.append({'frame': UNLOCK, 'type': 'shackle_pop', 'intensity': 0.85, 'pan': -0.15})
events.append({'frame': UNLOCK + 6, 'type': 'unlock_bell', 'intensity': 0.6})
events.append({'frame': UNLOCK + 9, 'type': 'shackle_swing', 'intensity': 0.4, 'pan': -0.2})
events.append({'frame': UNLOCK + 34, 'type': 'hold_shimmer', 'intensity': 0.45})
events.append({'frame': UNLOCK + 56, 'type': 'hold_shimmer', 'intensity': 0.40})
events.append({'frame': CLOSE0 + 1, 'type': 'shackle_swing', 'intensity': 0.4, 'pan': -0.2})
events.append({'frame': CLOSE1 - 2, 'type': 'shackle_close', 'intensity': 0.9, 'pan': -0.1})
for f in range(SCR0, SCR1, 9): events.append({'frame': f, 'type': 'scramble_whir', 'intensity': 0.5})
for f in range(SCR0 + 2, SCR1 - 6, 4): events.append({'frame': f, 'type': 'scramble_tick', 'intensity': 0.35, 'pan': ((f // 4) % 4 - 1.5) / 3})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=55.0, window_size=(0.6, 0.45), window_loc=(-0.40, -0.10, 0.40), mullions=False,
                    kelvin_key=5000, exposure=-0.5, target=(0, 0, 0.05))
L.hdri(c, 'studio_small_09', strength=0.35, rot_deg=150)
bpy.data.objects['Bounce_Card'].visible_glossy = False     # the polished granite mirrored it as a white blob
L._area('Strip_Reflection', 6.0, 0.45, L.kelvin(6000), (-0.16, -0.42, 0.13), (0, 0, 0.05), size_y=0.04)
L._area('Rim_Cool', 3.5, 0.25, (0.85, 0.92, 1.0), (0.20, 0.30, 0.34), (0, 0, 0.07), size_y=0.10)
L.camera(c, target=(0.0, 0.0, 0.070), az_deg=-90, el_deg=12, dist=0.29, lens=85, fstop=9.0)

L.finish(c, events, {'loop_max_error': err, 'motion': 'rigid keyed detent wheels + shackle'})
print('UNLOCK', UNLOCK, 'SEQ', SEQ, flush=True)
