"""PINART-01 — Pin Impression Bed (satisfy.exe factory job).

~1,900 chrome pins in a black anodised plate, walnut frame. Hidden shapes push from below; every pin follows
real 1-D physics (pushed by the support, falls under friction-damped gravity, small bounce, click on impact).
Beats: travelling wave (hook, f1) -> sphere rises into a dome -> rolls across with a rain of pins behind it ->
expanding ripples -> sweeping arm builds a spiral staircase -> staircase collapses in a click cascade.
Pins render as Geometry-Nodes instances on a point cloud whose heights are baked to a point cache.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=4242)

# ---------------- pin grid & support program (mm) ----------------
N, PITCH = 44, 4.0
half = (N - 1) * PITCH / 2
gx, gy = np.meshgrid(np.linspace(-half, half, N), np.linspace(-half, half, N))
X, Y = gx.ravel(), gy.ravel()
REST = 0.6                    # head rest height above plate (mm)
HMAX = 34.0

def sphere_cap(cx, cy, zc, R):
    d2 = (X - cx) ** 2 + (Y - cy) ** 2
    return np.where(d2 < R * R, zc + np.sqrt(np.clip(R * R - d2, 0, None)), -99.0)

def support(t):
    """Periodic (300 frames) so the film loops seamlessly."""
    t = t % F
    S = _support(t)
    if t > 286:                          # the hook wave fades back in under the collapse -> wraps into frame 1
        S = np.maximum(S, _wave(t - F))
    return S

def _wave(t):
    amp = 9.0 * (1 - L.ease_io(max(0.0, (t - 18) / 26))) * L.ease_io(min(1.0, (t + 14) / 14))
    ph = (X + Y) / math.sqrt(2) * (2 * math.pi / 46.0) - t * 0.32
    return amp * np.clip(np.sin(ph), 0, None) ** 1.5

def _support(t):
    """Height (mm) of the hidden pusher under every pin at time t (frames, float)."""
    S = np.full(X.shape, -99.0)
    # A: diagonal travelling wave plate (hook), fades out by f42
    if t < 46:
        S = np.maximum(S, _wave(t))
    R = 42.0
    # B: sphere rises (f28-100) ; C: rolls diagonally (f100-172) ; then sinks (f172-200)
    if 28 <= t < 205:
        if t < 100:
            k = L.ease_out((t - 28) / 72, 2.2); cx, cy, zc = -42, -36, -R + (R - 13) * k + 0.0
            zc = -R - 2 + (R + 2 - 14) * k
        elif t < 172:
            k = L.ease_io((t - 100) / 72); cx, cy, zc = -42 + 86 * k, -36 + 70 * k, -14
        else:
            k = L.ease_io((t - 172) / 30); cx, cy, zc = 44, 34, -14 - (R + 4 - 14) * k
        S = np.maximum(S, sphere_cap(cx, cy, zc, R))
    # D: two expanding ripple rings from the centre (f178-235)
    for t0 in (178.0, 192.0):
        if t0 <= t < t0 + 48:
            rr = (t - t0) * 2.3
            d = np.sqrt(X ** 2 + Y ** 2)
            fade = 1 - (t - t0) / 48
            S = np.maximum(S, 11.0 * fade * np.exp(-((d - rr) / 6.0) ** 2))
    # E: sweeping arm builds a spiral staircase (f222-262), F: arm drops it in reverse (f268-284)
    if 222 <= t < 288:
        theta = (np.arctan2(Y, X) + math.pi) / (2 * math.pi)          # 0..1 around the centre
        r = np.sqrt(X ** 2 + Y ** 2)
        h = 6.0 + 26.0 * theta
        inside = (r < 78) & (r > 6)
        sweep = L.ease_io((t - 222) / 40)                              # arm angle 0..1
        drop = L.ease_io((t - 268) / 16) if t >= 268 else 0.0        # release sweeps back from high to low
        on = inside & (theta <= sweep) & (theta <= 1 - drop)
        S = np.maximum(S, np.where(on, h, -99.0))
    return S

G = 2600.0      # mm/s^2 effective (friction in the holes)
E = 0.28        # bounce restitution
SUB = 8
z = np.full(X.shape, REST); v = np.zeros(X.shape)
heights, events = [], []
prev_S = np.maximum(support(1.0), REST)
for f in range(1 - F, F + 2):        # warm-up period first -> periodic steady state (seamless loop)
    if f == 1: heights, events = [], []
    clicks, rising, cx_acc, cy_acc = 0, 0, 0.0, 0.0
    for s in range(SUB):
        t = (f - 1 + (s + 1) / SUB) % F
        S = np.clip(np.maximum(support(t), REST), REST, HMAX)
        dS = (S - prev_S) * FPS * SUB
        prev_S = S
        dt = 1.0 / (FPS * SUB)
        v = v - G * dt
        z = z + v * dt
        hit = z <= S
        pushed = hit & (dS > 0)
        impact = hit & (v < -140.0) & ~pushed
        clicks += int(impact.sum())
        if impact.any():
            cx_acc += float(X[impact].sum()); cy_acc += float(Y[impact].sum())
        rising += int(pushed.sum())
        # tight holes: a pushed pin rides the support with NO upward momentum (no ballistic launch)
        v = np.where(hit, np.where(impact, -v * E, 0.0), v)
        v = np.minimum(v, 60.0)            # bounce can only lift a pin a fraction of a mm
        z = np.where(hit, S, z)
    heights.append(z.copy())
    if 1 <= f <= F:
        if clicks:
            pan = float(np.clip((cx_acc / clicks) / 90.0, -1, 1))
            events.append({'frame': f, 'type': 'pin_click', 'intensity': float(min(1.0, 0.25 + clicks / 60.0)), 'pan': pan})
            if clicks > 25:
                events.append({'frame': f + 0.5, 'type': 'pin_click', 'intensity': float(min(1.0, clicks / 120.0)), 'pan': -pan * 0.5})
        if rising > 40 and f % 3 == 0:
            events.append({'frame': f, 'type': 'pin_slide', 'intensity': float(min(1.0, rising / 900.0))})
for f in (28, 100):
    events.append({'frame': f, 'type': 'push_rumble', 'intensity': 0.5})
events.append({'frame': 222, 'type': 'arm_start', 'intensity': 0.55})
events.append({'frame': 262, 'type': 'stair_lock', 'intensity': 0.8})

# ---------------- materials ----------------
def mat_pin():
    m, nt, b = L.nodes_mat('Pin_Chrome_to_Gold')
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.004; mr.inputs['From Max'].default_value = 0.030
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].color = L.hex_lin('#D6DADF'); cr.elements[1].position = 1.0; cr.elements[1].color = L.hex_lin('#D9A441')
    e = cr.elements.new(0.55); e.color = L.hex_lin('#E3C27A')
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 1.0
    nz = L.noise(nt, 1400.0, 2.0)
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = 0.10; rm.inputs['To Max'].default_value = 0.18
    nt.links.new(nz.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
    return m

pin_m = mat_pin()
plate_m = L.mat_simple('Plate_Anodised', '#16171A', 0.42, metal=0.6, noise_scale=500, var=0.1)
wal = L.mat_pbr(c, 'Walnut_Satin', 'natural_walnut_veneer', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#9A7A62'))
brass = L.mat_metal('Brass_Plaque', L.BRASS)
L.set_board_and_table(c, board_size=(0.34, 0.30, 0.006), table_z=-0.027)

# ---------------- geometry ----------------
M = 0.001
side = N * PITCH + 2.0
plate = L.box('Plate', side * M, side * M, 0.004, plate_m, bevel=0.0004); plate.location = (0, 0, -0.002)
frame_w, frame_h = 0.014, 0.012
for name, sx, sy, lx, ly in (('Frame_N', side * M + 2 * frame_w, frame_w, 0, (side / 2) * M + frame_w / 2),
                             ('Frame_S', side * M + 2 * frame_w, frame_w, 0, -(side / 2) * M - frame_w / 2),
                             ('Frame_E', frame_w, side * M, (side / 2) * M + frame_w / 2, 0),
                             ('Frame_W', frame_w, side * M, -(side / 2) * M - frame_w / 2, 0)):
    fr = L.box(name, sx, sy, frame_h + 0.004, wal, bevel=0.0015); fr.location = (lx, ly, -0.004 + frame_h / 2 - 0.002)
base = L.box('Base', side * M + 2 * frame_w, side * M + 2 * frame_w, 0.010, wal, bevel=0.001); base.location = (0, 0, -0.016)
plaque = L.box('Plaque', 0.042, 0.0016, 0.008, brass, bevel=0.0004)
plaque.location = (0.0, -(side / 2) * M - frame_w - 0.0007, 0.0)
lbl = L.text('Brand', 'satisfy.exe', 0.0042, 0.0003, L.mat_metal('Brass_Dark', '#7A5C2A'))
lbl.rotation_euler = (math.radians(90), 0, 0); lbl.location = (0.0, -(side / 2) * M - frame_w - 0.0016, 0.0)

# one pin: shaft + domed head, origin at the head top
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.00075, radius2=0.00075, depth=0.045)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.0225 - 0.0012))
head = bmesh.new(); bmesh.ops.create_uvsphere(head, u_segments=16, v_segments=8, radius=0.0017)
bmesh.ops.scale(head, vec=(1, 1, 0.62), verts=head.verts); bmesh.ops.translate(head, verts=head.verts, vec=(0, 0, -0.0011))
me_h = bpy.data.meshes.new('tmp'); head.to_mesh(me_h); head.free(); bm.from_mesh(me_h); bpy.data.meshes.remove(me_h)
pin_me = bpy.data.meshes.new('Pin'); bm.to_mesh(pin_me); bm.free(); L.smooth_mesh(pin_me)
pin = L.link('Pin', pin_me, pin_m); pin.hide_render = True; pin.hide_viewport = True; pin.location = (5, 5, 5)

pts = np.stack([X * M, Y * M, heights[0] * M], 1)
cloud_me = bpy.data.meshes.new('PinCloud'); cloud_me.from_pydata([tuple(p) for p in pts], [], []); cloud_me.update()
cloud = L.link('PinCloud', cloud_me)
L.add_mesh_cache(c, cloud, 'pins', [np.stack([X * M, Y * M, h * M], 1) for h in heights])

ng = bpy.data.node_groups.new('PinInstancer', 'GeometryNodeTree')
ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = pin
iop = ng.nodes.new('GeometryNodeInstanceOnPoints')
ng.links.new(gi.outputs[0], iop.inputs['Points']); ng.links.new(oi.outputs['Geometry'], iop.inputs['Instance'])
ng.links.new(iop.outputs['Instances'], go.inputs[0])
gm = cloud.modifiers.new('pins', 'NODES'); gm.node_group = ng

# ---------------- light & camera ----------------
L.rig_theatre_spot(c, key_loc=(-0.30, 0.22, 0.52), energy=95.0, spot_deg=44, blend=0.45, bounce=0.9, rim=5.0, exposure=-0.4,
                   target=(0.0, 0.0, 0.01))
L.camera(c, target=(0.0, 0.004, 0.010), az_deg=-62, el_deg=42, dist=0.40, lens=70, fstop=8.0)

L.finish(c, events, {'pins': int(N * N), 'physics': 'per-pin 1-D gravity/bounce, 8 substeps/frame, baked'})
