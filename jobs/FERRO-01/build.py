"""FERRO-01 — Ferrofluid Crown (satisfy.exe factory job, V28 engine).

A mirror-steel magnet on a brass quill comes down over a polished brass dish of ferrofluid. Spikes rise
ring by ring in a hex lattice, the spike field follows the magnet across the dish and chases it round a full
circle; at the lowest point the whole pool stands up as a crown of spikes (payoff). The quill pulls away, the
spikes melt into a mirror-flat pool with one soft ripple, and the magnet comes back down (reverse-state loop).
Fluid = heightfield point cache driven by a field model with a first-order lag (3 warm-up periods -> exact loop).
Set: black ferrofluid on a coral seamless sweep (colour field), white marble plinth, engraved maker's mark.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=8128)
M = 0.001

PL = (170.0, 170.0, 32.0)            # white marble plinth (mm)
R_OUT, R_IN, DISH_H, FLOOR = 62.0, 56.0, 12.0, 3.0
Z_DISH = PL[2]                        # dish base on the plinth
Z0 = Z_DISH + FLOOR + 4.0             # fluid rest level (4 mm deep pool)
LAT, RB, AMAX = 9.5, 5.0, 15.0        # hex lattice pitch, spike base radius, max spike height (mm)

def mag_state(tau):
    """Magnet bottom (x, y, gap above Z0) over the loop (mm). Periodic in 300."""
    t = tau % F
    e = L.ease_io
    if t < 40:  return 0.0, 0.0, 25.0 + (18.0 - 25.0) * e(t / 40)
    if t < 100: u = e((t - 40) / 60); return 28.0 * u, 0.0, 18.0
    if t < 170:
        a = 2 * math.pi * e((t - 100) / 70); return 28.0 * math.cos(a), 28.0 * math.sin(a), 18.0
    if t < 200: u = e((t - 170) / 30); return 28.0 * (1 - u), 0.0, 18.0 + (11.0 - 18.0) * u
    if t < 240: return 0.0, 0.0, 11.0
    if t < 262: return 0.0, 0.0, 11.0 + (70.0 - 11.0) * e((t - 240) / 22)
    return 0.0, 0.0, 70.0 + (25.0 - 70.0) * L.ease_out((t - 262) / 38, 1.6)

# polar grid for the pool surface
NR, NS = 96, 288
rr = np.concatenate([[0.0], np.linspace(R_IN / NR, R_IN - 0.15, NR)])
pts = [(0.0, 0.0)] + [(r * math.cos(2 * math.pi * j / NS), r * math.sin(2 * math.pi * j / NS)) for r in rr[1:] for j in range(NS)]
PX = np.array([p[0] for p in pts]); PY = np.array([p[1] for p in pts]); PR = np.hypot(PX, PY)
faces = [(0, 1 + j, 1 + (j + 1) % NS) for j in range(NS)]
for i in range(NR - 1):
    a0, a1 = 1 + i * NS, 1 + (i + 1) * NS
    faces += [(a0 + j, a0 + (j + 1) % NS, a1 + (j + 1) % NS, a1 + j) for j in range(NS)]

# hex lattice of spike sites
sites = []
for i in range(-9, 10):
    for j in range(-9, 10):
        x = LAT * (i + 0.5 * j); y = LAT * j * math.sqrt(3) / 2
        if math.hypot(x, y) < R_IN - 5.0: sites.append((x, y))
SX = np.array([s[0] for s in sites]); SY = np.array([s[1] for s in sites]); NSITE = len(sites)
# precompute each surface point's nearest-site contributions (each spike only touches points within RB)
near = []
for k in range(NSITE):
    d = np.hypot(PX - SX[k], PY - SY[k]); idx = np.nonzero(d < RB)[0]
    near.append((idx, (1 - d[idx] / RB)))
meniscus_w = (PR < R_IN) * (1 - L.smooth(R_IN - 3.0, R_IN, PR))     # fluid pins at the wall

def target_amp(t):
    mx, my, gap = mag_state(t)
    d2 = (SX - mx) ** 2 + (SY - my) ** 2 + gap ** 2
    B = (21.0 ** 2) / d2                                  # 1.0 directly under the magnet at an 18 mm gap
    return np.clip((B - 0.32) / (1.35 - 0.32), 0, 1) ** 0.8

# first-order lag, three warm-up periods so the state is periodic
TC = 3.5
amp = np.zeros(NSITE); A = []
for f in range(-2 * F, F + 1):
    for s in range(4):
        tt = f + s / 4.0
        amp += (target_amp(tt) - amp) * (0.25 / TC)
    if f >= 0: A.append(amp.copy())          # A[0] = frame 1 (tau 0), A[300] = frame 301
spk_err = float(np.abs(A[-1] - A[0]).max())

def surface(i):
    tau = i
    a = A[i]
    h = np.zeros(PX.shape)
    for k in np.nonzero(a > 1e-4)[0]:
        idx, w = near[k]
        h[idx] = np.maximum(h[idx], AMAX * a[k] * w ** 1.7)
    mx, my, gap = mag_state(tau)
    mound = 1.6 * np.exp(-((PX - mx) ** 2 + (PY - my) ** 2) / 22.0 ** 2) * min(1.0, (25.0 / gap) ** 2)
    h = h + mound
    # volume: spikes draw fluid from the pool -> lower the base so mean height stays ~0
    h = h - h.mean() * 0.9
    # relaxation ripple after the collapse (tau 244..299), fully gone by the loop point
    if 244 <= tau < 300:
        u = tau - 244
        w = math.exp(-u / 16.0) * (1 - L.ease_io((u - 34) / 20.0) if u > 34 else math.exp(-u / 16.0))
        h = h + 0.55 * w * np.sin(PR * 0.42 - u * 0.55) * np.exp(-PR / 60.0)
    return h * meniscus_w + 0.9 * (1 - meniscus_w) * (PR > R_IN - 3.0)    # small meniscus climb at the wall

frames = []
for i in range(F + 1):
    frames.append(np.stack([PX, PY, Z0 + surface(i)], 1) * M)
err = float(np.abs(frames[-1] - frames[0]).max())
print(f'ferro cache loop error {err:.3e} m (spike state {spk_err:.2e})', flush=True)
assert err < 1e-8, err

me = L.mesh_from_arrays('Ferrofluid', [tuple(p) for p in frames[0]], faces); L.smooth_mesh(me)
fluid_m, nt, b = L.nodes_mat('Ferrofluid_Black')
b.inputs['Base Color'].default_value = L.hex_lin('#060607'); b.inputs['Metallic'].default_value = 0.25
b.inputs['Roughness'].default_value = 0.06
s_ = L.sock(b, 'Specular IOR Level', 'Specular')
if s_: s_.default_value = 0.4
fluid = L.link('Ferrofluid', me, fluid_m)
L.add_mesh_cache(c, fluid, 'ferro', frames)
L.subsurf(fluid, render=1)

# ---------------- props ----------------
brass = L.mat_metal('Brass_Dish', L.BRASS, rough=(0.12, 0.2), aniso=0.0)
steel = L.mat_metal('Magnet_Mirror_Steel', '#C8CCD0', rough=(0.04, 0.08), aniso=0.3, recess_hex='#6A6E72')
marble = L.mat_marble_nero('Marble_Bianco', base='#D8D3CA', vein='#8E8981', scale=5.0, rough=(0.14, 0.22), seed=3.0, vein_w=0.006, cloud='#CFCAC0')
walnut = L.mat_pbr(c, 'Walnut_Satin', 'natural_walnut_veneer', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#9A7A62'), normal=0.7)

plinth = L.box('Marble_Plinth', PL[0] * M, PL[1] * M, PL[2] * M, marble, bevel=0.002); plinth.location = (0, 0, PL[2] / 2 * M)
# dish: lathe profile (outer wall, rolled lip, inner wall, floor)
prof = [(0.0, FLOOR), (R_IN - 1.5, FLOOR), (R_IN, FLOOR + 1.5), (R_IN, DISH_H - 0.8), (R_IN + 0.8, DISH_H), (R_OUT - 1.2, DISH_H),
        (R_OUT, DISH_H - 1.2), (R_OUT, 2.0), (R_OUT - 2.0, 0.0), (0.0, 0.0)]
dv, df = [], []; seg = 192
for (r, z) in prof:
    for j in range(seg):
        a = 2 * math.pi * j / seg; dv.append((r * math.cos(a) * M, r * math.sin(a) * M, (Z_DISH + z) * M))
for i in range(len(prof) - 1):
    for j in range(seg):
        a0, a1 = i * seg, (i + 1) * seg
        df.append((a0 + j, a0 + (j + 1) % seg, a1 + (j + 1) % seg, a1 + j))
dme = L.mesh_from_arrays('Brass_Dish', dv, df); L.smooth_mesh(dme)
dish = L.link('Brass_Dish', dme, brass)
try:
    bpy.context.view_layer.objects.active = dish; dish.select_set(True); bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception: pass
L.subsurf(dish, render=1)
L.engrave_brand(c, plinth, (0.030, (-PL[1] / 2 + 13.0) * M, PL[2] * M), (0, 0, 0), size=0.0048, depth=0.0006, style='engraved')

magnet = L.empty('Magnet')
mg = L.cyl('Magnet_Body', 9 * M, 22 * M, 96, steel); mg.parent = magnet; mg.location = (0, 0, 0.011)
ring = L.cyl('Magnet_Collar', 10.5 * M, 4 * M, 96, brass); ring.parent = magnet; ring.location = (0, 0, 0.024)
quill = L.cyl('Brass_Quill', 3.5 * M, 0.40, 48, brass); quill.parent = magnet; quill.location = (0, 0, 0.026 + 0.20)
ebony = L.mat_simple('Ebony_Grip', '#1E1611', 0.38, noise_scale=400, bump_s=0.15, var=0.25)
knurl = L.cyl('Quill_Grip', 5.5 * M, 14 * M, 48, ebony); knurl.parent = magnet; knurl.location = (0, 0, 0.045)
L.bake_transform(magnet, lambda f: ((mag_state((f - 1) % F)[0] * M, mag_state((f - 1) % F)[1] * M,
                                     (Z0 + mag_state((f - 1) % F)[2]) * M), None, None), 1, F + 1)

# ---------------- set, light, camera ----------------
L.rig_softbox_strip(c, key_energy=9.0, key_loc=(-0.30, -0.28, 0.42), strip_energy=20.0, strip_size=(0.45, 0.03),
                    strip_loc=(0.22, -0.32, 0.20), exposure=-1.0, target=(0, 0, Z0 * M))
L._area('Rim_Back', 6.0, 0.25, L.kelvin(4200), (0.05, 0.35, 0.16), (0, 0, Z0 * M))
L.hdri(c, 'music_hall_01', strength=0.25, rot_deg=120, background=(0.35, 0.16, 0.11))
L.color_sweep(c, '#B8664F', y_wall=0.40, wash=3.0, wash_loc=(0.0, -0.2, 0.5))
L.camera(c, target=(0.0, -0.006, (Z0 + 4) * M), az_deg=-90, el_deg=40, dist=0.37, lens=85, fstop=14.0)
bpy.data.objects['Focus'].location = (0.0, -0.032, (Z0 + 2) * M)   # keep the maker's mark and the crown sharp

# ---------------- events ----------------
ev = []
prev = A[0] > 0.15
for i in range(1, F + 1):
    cur = A[i] > 0.15
    born = int((cur & ~prev).sum()); died = int((~cur & prev).sum())
    if born: ev.append({'frame': i + 1, 'type': 'spike_rise', 'intensity': float(min(1.0, 0.35 + born / 12.0)), 'pan': 0.0})
    if died and i >= 240: ev.append({'frame': i + 1, 'type': 'spike_melt', 'intensity': float(min(1.0, 0.3 + died / 20.0))})
    prev = cur
ev += [{'frame': 1, 'type': 'quill_slide', 'intensity': 0.45}, {'frame': 41, 'type': 'quill_slide', 'intensity': 0.5}, {'frame': 101, 'type': 'quill_slide', 'intensity': 0.55},
       {'frame': 136, 'type': 'quill_slide', 'intensity': 0.5}, {'frame': 171, 'type': 'quill_slide', 'intensity': 0.5},
       {'frame': 200, 'type': 'crown_lock', 'intensity': 0.8}, {'frame': 246, 'type': 'pool_ripple', 'intensity': 0.6}, {'frame': 275, 'type': 'pool_ripple', 'intensity': 0.3}]
L.finish(c, ev, {'spike_sites': NSITE, 'loop_error_m': err})
