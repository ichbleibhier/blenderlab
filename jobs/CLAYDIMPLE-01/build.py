"""CLAYDIMPLE-01 - Porcelain Clay Dimple Table (satisfy.exe factory job).

A disc of soft porcelain clay sits in a brass dish on a walnut table. A rounded brass pestle on a tonearm presses
eight dimples into it, one at a time, in a sunflower (golden-angle) spiral: the dish indexes round, the pestle's
carriage slides out along the arm, the pestle sinks slowly into the clay (low, wet squish) and lifts away with a
soft suction (the answer). The finished spiral of dimples is held (payoff). Then a brass scraper on the right
lowers and the dish makes one slow turn beneath it, smoothing the clay flat again; the pestle starts the next spiral.
Sound test (soft / wet): call-and-answer press and lift from the built clay sounds, a soft payoff bloom, a
distinct smoothing sound on the reset. Clay: analytic dimple/scrape heightfield (PC2, 2-loop warm-up). T1.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=8131)
TAU = 2 * math.pi

R_SAND = 0.132
R_DISH = 0.135
R_TABLE, RIM_W, RIM_H = 0.162, 0.024, 0.008
ZS = 0.032
GRID = 0.0013
RP = 0.0150                               # pestle tip radius
P_MAX = 0.0052                            # dimple depth
PHI_ARM = math.pi / 2                     # pestle arm lies along the back radius (world)
PHI_SCR = 0.0                             # scraper along the right radius (world)
ND = 8
GOLD = math.radians(137.508)
DIM = [(0.0, 0.0)] + [(0.060, TAU * k / 7 + 0.2) for k in range(7)]       # dish-local (r, phi): centre + ring of seven = a flower
CYC, C0 = 22, -4                          # press cycle length, first cycle start (wraps: pestle moving on frame 1)
MOVE, DOWN1, HOLD1, UP1 = 6, 14, 17, 22   # phase ends within a cycle
SCR_DN0, SCR_DN1, SPIN0, SPIN1, SCR_UP1 = 224, 230, 230, 290, 296
Z_UP = 0.016

# dish index angles: dimple k is brought under the arm by turning the dish the short way each time
TH = []
cur = PHI_ARM - DIM[0][1]
for k in range(ND):
    tgt = PHI_ARM - DIM[k][1]
    cur = cur + ((tgt - cur + math.pi) % TAU - math.pi); TH.append(cur)
HALF = math.pi / 7                                                       # after the last press: half a step, so no dimple hides under the arm
TURN = TAU * math.ceil((TH[-1] + HALF - TH[0]) / TAU + 1.0)              # reset spin: >= one full turn, lands on TH[0]

def phase(f):
    """(k, u) press index and frame within its cycle, or None outside the pressing window."""
    g = (f - 1) % F + 1
    t = (g - C0) % F
    k = int(t // CYC)
    if k >= ND: return None
    return k, t - k * CYC

def dish_angle(f):
    g = (f - 1) % F + 1
    ph = phase(f)
    if ph is not None:
        k, u = ph
        prev = TH[k - 1] if k > 0 else TH[0]
        return prev + (TH[k] - prev) * L.ease_io(u / MOVE)
    endp = C0 + ND * CYC
    if SPIN0 <= g <= SPIN1:
        u = (g - SPIN0) / (SPIN1 - SPIN0)
        return TH[-1] + HALF + (TH[0] + TURN - TH[-1] - HALF) * L.ease_io(u)
    if g < SPIN0: return TH[-1] + HALF * L.ease_io((g - endp) / 10)
    return TH[0] + TURN

def pestle(f):
    """(radius along the arm, tip z)."""
    ph = phase(f)
    if ph is None:                                   # parked out over the rim during the payoff and the reset
        g = (f - 1) % F + 1
        R_PARK, endp = 0.122, C0 + ND * CYC
        if g < endp + 10: return DIM[-1][0] + (R_PARK - DIM[-1][0]) * L.ease_io((g - endp) / 10), ZS + Z_UP
        if g < 286: return R_PARK, ZS + Z_UP
        return R_PARK + (DIM[0][0] - R_PARK) * L.ease_io((g - 286) / (F + C0 - 286)), ZS + Z_UP
    k, u = ph
    r0 = DIM[k - 1][0] if k > 0 else DIM[0][0]
    if u < MOVE: return r0 + (DIM[k][0] - r0) * L.ease_io(u / MOVE), ZS + Z_UP
    if u < DOWN1:
        s = (u - MOVE) / (DOWN1 - MOVE); s = 1 - (1 - s) ** 2.2             # slows as the clay resists
        return DIM[k][0], ZS + Z_UP - (Z_UP + P_MAX) * s
    if u < HOLD1: return DIM[k][0], ZS - P_MAX
    s = L.ease_io((u - HOLD1) / (UP1 - HOLD1))
    return DIM[k][0], ZS - P_MAX + (Z_UP + P_MAX) * s

SCR_IN0, SCR_OUT1 = 214, 298
def scr_slide(f):
    """Scraper retracts radially out over the walnut rim when idle (its shadow stays off the clay)."""
    g = (f - 1) % F + 1
    if SCR_IN0 <= g < SCR_DN0: return 1 - L.ease_io((g - SCR_IN0) / (SCR_DN0 - SCR_IN0))
    if SCR_DN0 <= g < SCR_UP1: return 0.0
    if SCR_UP1 <= g < SCR_OUT1: return L.ease_io((g - SCR_UP1) / (SCR_OUT1 - SCR_UP1))
    return 1.0
def scr_drop(f):
    g = (f - 1) % F + 1
    if SCR_DN0 <= g < SCR_DN1: return 1 - L.ease_io((g - SCR_DN0) / (SCR_DN1 - SCR_DN0))
    if SCR_DN1 <= g < SPIN1: return 0.0
    if SPIN1 <= g < SCR_UP1: return L.ease_io((g - SPIN1) / (SCR_UP1 - SPIN1))
    return 1.0

# ---------------- clay heightfield (dish-local) ----------------
n = int(round(2 * R_SAND / GRID)) + 1
xs = np.linspace(-R_SAND, R_SAND, n)
GX, GY = np.meshgrid(xs, xs, indexing='ij')
inside = np.hypot(GX, GY) <= R_SAND
idx = -np.ones(GX.shape, dtype=np.int64); idx[inside] = np.arange(inside.sum())
PX, PY = GX[inside], GY[inside]; PR = np.hypot(PX, PY); PA = np.arctan2(PY, PX)
SCRAPE = 0.00006 * np.cos(TAU * PR / 0.0021)                             # faint scraper lines

def press(h, base, x, y, p):
    """Dimple at depth p, built on the clay as it was when this press began (no stacked ridges)."""
    if p <= 0: return
    d = np.hypot(PX - x, PY - y)
    w = math.sqrt(max(2 * RP * p - p * p, 1e-12))
    m = d < w + 0.0070
    dm = d[m]
    dent = -p + (RP - np.sqrt(np.maximum(RP * RP - dm * dm, 0)))
    bul = 0.16 * p * np.sin(np.pi * np.clip((dm - w) / 0.0070, 0, 1))
    bm = base[m]
    h[m] = np.where(dm < w, np.minimum(bm, dent), bm + bul)

def simulate():
    h = SCRAPE.copy(); out = []
    for loop in range(2):
        for f in range(1, F + 2):
            if loop == 1 and f == F + 1: out.append(out[0].copy()); break
            g = (f - 1) % F + 1
            ph = phase(f)
            if ph is not None:
                k, u = ph
                if u == MOVE: base = h.copy()                       # clay state as this press begins
                r, z = pestle(f)
                p = ZS - z
                if p > 0:
                    rr, phi = DIM[k]
                    press(h, base, rr * math.cos(phi), rr * math.sin(phi), p)
            if SPIN0 < g <= SPIN1 and scr_drop(f) < 0.05:
                a_prev, a_now = dish_angle(f - 1), dish_angle(f)
                rel = (PHI_SCR - PA - a_prev) % TAU
                hit = rel <= (a_now - a_prev) + 1e-9
                h[hit] = SCRAPE[hit]
            if loop == 1: out.append(h.copy())
    return out
H = simulate()
assert len(H) == F + 1 and np.abs(H[0] - H[F]).max() < 1e-9

verts0 = np.stack([PX, PY, ZS + H[0]], 1)
faces = []
for i in range(n - 1):
    for j in range(n - 1):
        a, b, c_, d = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
        if min(a, b, c_, d) >= 0: faces.append((a, b, c_, d))
me = L.mesh_from_arrays('Clay', verts0, faces); L.smooth_mesh(me)

# ---------------- materials ----------------
clay_m = L.mat_pbr(c, 'Clay_Porcelain', 'dense_sand', lambda: L.mat_simple('Clay_Porcelain', '#D8D0C2', 0.55, noise_scale=500, bump_s=0.2, var=0.15),
                   scale=9.0, normal=0.25, rough_mul=0.75)
def pale_sand(m, hexc='#D9D1C3', keep=0.18):
    """Fine pale sand: keep the scan's grain (30 %) over a light ivory base; the scan also drives normal + roughness."""
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.25
pale_sand(clay_m)
cb = clay_m.node_tree.nodes['Principled BSDF']
L.sock(cb, 'Subsurface Weight', 'Subsurface').default_value = 0.12          # porcelain body: a little light gets in
L.sock(cb, 'Subsurface Radius').default_value = (1.0, 0.9, 0.8)
s_ = L.sock(cb, 'Subsurface Scale'); s_ and setattr(s_, 'default_value', 0.002)
L.sock(cb, 'Specular IOR Level', 'Specular').default_value = 0.35            # damp clay: soft sheen
brass = L.mat_metal('Dish_Brass', '#CFA960', rough=(0.16, 0.24), aniso=0.3, recess_hex='#5E4520')
brass_dk = L.mat_metal('Arm_Brass', L.BRASS, rough=(0.22, 0.32), aniso=0.6)
pestle_m = L.mat_metal('Pestle_Brass', '#D2AE64', rough=(0.10, 0.16), aniso=0.0, recess_hex='#5E4520')

# ---------------- set (SANDTABLE-01 table, desk and light: lighting 9/10) ----------------
walnut = L.mat_pbr(c, 'Table_Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Table_Walnut'), scale=5.0, normal=0.5,
                   tint=L.hex_lin('#5E4231'), rough_mul=1.4)
brass = L.mat_metal('Dish_Brass', '#CFA960', rough=(0.16, 0.24), aniso=0.3, recess_hex='#5E4520')
brass_dk = L.mat_metal('Comb_Brass', L.BRASS, rough=(0.22, 0.32), aniso=0.6)


# ---------------- set ----------------
field = L.colour_field(c, '#123A40', cam_az_deg=-90, dist=0.55, width=3.0, height=1.8, z0=-0.32, curve_r=0.35, wash=0.0)
L.sock(field.data.materials[0].node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.15

# the table stands on a leather-topped desk dyed deep teal: the colour field is a real material, not a studio sweep
leather = L.mat_pbr(c, 'Desk_Leather_Teal', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather_Teal', '#1F5A63', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
DESK_HEX = '#072429'
desk = L.box('Desk_Top', 1.4, 1.1, 0.03, leather, bevel=0.003); desk.location = (0, 0.18, -0.015)
pale_sand(leather, DESK_HEX, keep=0.25)   # same trick: real leather grain over a true deep-teal dye
L.sock(leather.node_tree.nodes['Principled BSDF'], 'Specular IOR Level', 'Specular').default_value = 0.06   # matte aniline leather: no grazing glare from the back window
table = L.cyl('Table_Base', R_TABLE, ZS - 0.004, 192, walnut); table.location = (0, 0, (ZS - 0.004) / 2)
bvt = table.modifiers.new('bevel', 'BEVEL'); bvt.width = 0.002; bvt.segments = 3; bvt.limit_method = 'ANGLE'
# walnut rim ring (static), proud of the sand
import bmesh
bm = bmesh.new()
ro = bmesh.ops.create_cone(bm, cap_ends=True, segments=192, radius1=R_TABLE, radius2=R_TABLE, depth=RIM_H + 0.010)
rme = bpy.data.meshes.new('Rim'); bm.to_mesh(rme); bm.free()
rim = L.link('Table_Rim', rme, walnut); rim.location = (0, 0, ZS + RIM_H / 2 - 0.005)
hole = L.cyl('Rim_Hole', R_TABLE - RIM_W, RIM_H + 0.03, 192, None); hole.location = rim.location; hole.hide_render = True; hole.hide_viewport = True
bo = rim.modifiers.new('hole', 'BOOLEAN'); bo.object = hole; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
bvr = rim.modifiers.new('bevel', 'BEVEL'); bvr.width = 0.0015; bvr.segments = 3; bvr.limit_method = 'ANGLE'
for poly in rme.polygons: poly.use_smooth = abs(poly.normal.z) < 0.5      # smooth walls, flat top: booleans can't smear it
L.engrave_brand(c, rim, (0.0, -(R_TABLE - RIM_W / 2), ZS + RIM_H), (0, 0, 0), size=0.0062, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#E6DAC3', 0.5))   # pale holly inlay: reads on dark walnut in any light

dish = L.empty('Clay_Dish')
clay = L.link('Clay', me, clay_m, parent=dish)
L.add_mesh_cache(c, clay, 'clay', [np.stack([PX, PY, ZS + h], 1) for h in H])
sub = L.subsurf(clay, render=1, view=0)
lip = L.cyl('Dish_Lip', R_DISH + 0.004, 0.006, 192, brass); lip.parent = dish; lip.location = (0, 0, ZS + 0.0005)
lip_hole = L.cyl('Dish_Lip_Hole', R_SAND - 0.003, 0.02, 192, None); lip_hole.parent = dish; lip_hole.location = lip.location
lip_hole.hide_render = True; lip_hole.hide_viewport = True
bl = lip.modifiers.new('hole', 'BOOLEAN'); bl.object = lip_hole; bl.operation = 'DIFFERENCE'; bl.solver = 'EXACT'
floor = L.cyl('Dish_Floor', R_DISH, 0.004, 192, brass); floor.parent = dish; floor.location = (0, 0, ZS - 0.008)
L.bake_transform(dish, lambda f: (None, (0.0, 0.0, dish_angle(f)), None), 1, F + 1)

# tonearm (static, back radius) with a sliding carriage and the pestle
Z_BEAM = ZS + 0.070
POST_Y = 0.172
post = L.cyl('Arm_Post', 0.008, Z_BEAM + 0.008, 64, brass_dk); post.location = (0, POST_Y, (Z_BEAM + 0.008) / 2)
cap = L.cyl('Arm_Pivot_Cap', 0.011, 0.010, 64, brass); cap.location = (0, POST_Y, Z_BEAM + 0.010)
beam = L.box('Arm_Beam', 0.012, POST_Y - 0.010, 0.010, brass_dk, bevel=0.001); beam.location = (0, POST_Y / 2 + 0.003, Z_BEAM)
car = L.empty('Carriage')
blk = L.box('Carriage_Block', 0.020, 0.018, 0.016, brass_dk, bevel=0.0012); blk.parent = car; blk.location = (0, 0, Z_BEAM)
pst = L.empty('Pestle', parent=car)
rod = L.cyl('Pestle_Rod', 0.0035, 0.070, 48, brass_dk); rod.parent = pst; rod.location = (0, 0, 0.035 + RP)
tip = L.sphere('Pestle_Tip', RP, pestle_m, seg=64, rings=32); tip.parent = pst; tip.location = (0, 0, RP)
L.bake_transform(car, lambda f: ((0.0, pestle(f)[0], 0.0), None, None), 1, F + 1)
L.bake_transform(pst, lambda f: ((0.0, 0.0, pestle(f)[1]), None, None), 1, F + 1)

# brass scraper on the right radius, on a post at the rim
scr = L.empty('Scraper')
SL = R_SAND - 0.010
blade = L.box('Scraper_Blade', SL, 0.0016, 0.012, brass_dk, bevel=0.0004); blade.parent = scr; blade.location = (0.010 + SL / 2, 0, 0.006)
sbar = L.box('Scraper_Bar', SL + 0.03, 0.008, 0.007, brass_dk, bevel=0.0008); sbar.parent = scr; sbar.location = (0.010 + SL / 2 + 0.015, 0, 0.0155)
spost = L.cyl('Scraper_Post', 0.006, 0.030, 48, brass_dk); spost.location = (R_TABLE - RIM_W / 2, 0, ZS + RIM_H + 0.012)
L.bake_transform(scr, lambda f: ((0.135 * scr_slide(f), 0.0, ZS - 0.0002 + 0.008 * scr_drop(f)), None, None), 1, F + 1)

def loop_state(f):
    r, z = pestle(f)
    return [math.cos(dish_angle(f)), math.sin(dish_angle(f)), r, z, scr_drop(f), scr_slide(f)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err

# ---------------- events (pan follows the pestle / dimple) ----------------
events = []
for k in range(ND):
    s0 = C0 + k * CYC
    pan = 0.0
    def fr(x): return int(round(x - 1)) % F + 1
    events.append({'frame': fr(s0 + MOVE + 3), 'type': 'clay_press', 'intensity': 0.75, 'pan': pan})
    events.append({'frame': fr(s0 + HOLD1 + 1), 'type': 'clay_lift', 'intensity': 0.6, 'pan': pan})
    events.append({'frame': fr(s0 + 1), 'type': 'carriage_glide', 'intensity': 0.35, 'pan': pan})
last_lift = C0 + (ND - 1) * CYC + HOLD1 + 1
events.append({'frame': int(last_lift + 24), 'type': 'spiral_bloom', 'intensity': 0.7})   # after a breath: the last lift has decayed
events.append({'frame': SCR_IN0 + 4, 'type': 'scraper_slide', 'intensity': 0.4, 'pan': 0.6})
events.append({'frame': SCR_DN1, 'type': 'scraper_down', 'intensity': 0.5, 'pan': 0.5})
for f in range(SPIN0 + 2, SPIN1, 8):
    events.append({'frame': f, 'type': 'clay_smooth', 'intensity': 0.55, 'pan': 0.45})
events.append({'frame': SCR_UP1, 'type': 'scraper_up', 'intensity': 0.4, 'pan': 0.5})
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera (SANDTABLE-01) ----------------
L.rig_window_bounce(c, window_energy=95.0, window_size=(0.6, 0.30), window_loc=(-0.35, 1.05, 0.19), mullions=False,
                    kelvin_key=4800, exposure=1.05, target=(0, 0, ZS))
L._area('Fill_Front', 1.8, 0.45, L.kelvin(5600), (0.06, -0.55, 0.06), (0.0, -0.12, ZS), size_y=0.12)
L._area('Field_Light', 0.35, 0.9, L.kelvin(5200), (0.0, 0.25, -0.06), (0.0, 0.90, -0.30), size_y=0.5)
L._area('Rim_Warm', 2.5, 0.25, (1.0, 0.80, 0.62), (0.25, 0.42, 0.14), (0, 0, ZS), size_y=0.10)
L.camera(c, target=(0.0, 0.012, ZS), az_deg=-90, el_deg=62, dist=0.60, lens=75, fstop=13.0)
bpy.data.objects['Focus'].location = (0.0, -0.01, ZS)


L.finish(c, events, {'loop_max_error': err, 'motion': 'dimple/scrape clay heightfield (PC2, 2-loop warm-up) + keyed dish, pestle, scraper'})
