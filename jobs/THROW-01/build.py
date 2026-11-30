"""THROW-01 v2 — Jiggered Vase (satisfy.exe factory job). Seamless 10 s loop.

Wet buff stoneware spinning on a slip-smeared wheel. A polished brass plunger opens the lump (hook, f1), then a
mirror-polished stainless PROFILE TEMPLATE (brass rivets, etched satisfy.exe) slides in on brass rails and presses
the spinning clay into a vase while the scraped excess curls off its edge toward the camera. The template retracts
to reveal the glossy form, a brass loop tool trims a groove (second curl), and a brass bell-press squashes the vase
back into the starting lump: frame 301 == frame 1. Lathe profile per frame -> point cache. Exactly 10 wheel turns.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=909)
M = 0.001
RPM = 60.0
NO, NL, NI, NF, NA = 120, 10, 86, 18, 160
HV = 126.0                                            # final vase height (mm)

def lerp(a, b, k): return a + (b - a) * k

def vase_r(u):                                        # template edge / final vase radius vs normalised height
    u = np.asarray(u, float)
    return 27 + 21 * np.exp(-((u - 0.36) / 0.24) ** 2) - 8 * np.exp(-((u - 0.84) / 0.09) ** 2) + 4 * L.smooth(0.9, 1.0, u)

def lump_r(u):
    u = np.asarray(u, float)
    return 50 - 9 * u ** 1.6

# ---------------- clay state ----------------
T_OPEN1, T_FORM0, T_FORM1, T_RET1 = 62, 80, 200, 218
T_TRIM0, T_TRIM1 = 220, 258
T_BELL0, T_BELL1, T_SQ1, T_UP1 = 262, 276, 290, 300
ZG = 0.60

def core(t):
    """Base (pre-squash) state: H, zf, outer radius fn(u), wall, rings, groove."""
    ko = L.ease_io((t + 8) / (T_OPEN1 + 8))           # opening already under way at frame 1
    kf = L.ease_io((t - T_FORM0) / (T_FORM1 - T_FORM0))
    H = lerp(58.0, HV, kf)
    Ro = lambda u, kf=kf: lerp(lump_r(u), vase_r(u), kf)
    zf = lerp(58.0, 10.0, L.ease_out(ko, 2.2))
    w = lerp(lerp(50.0, 15.0, ko), 7.0, kf)
    rings = 0.18 * kf
    groove = 2.2 * L.ease_out((t - T_TRIM0) / (T_TRIM1 - T_TRIM0 - 8), 2) if t >= T_TRIM0 else 0.0
    return H, zf, Ro, w, rings, groove

def build_profile(H, zf, Ro, w, rings, groove):
    u = np.linspace(0, 1, NO); z = u * H
    ro = Ro(u) + rings * (np.sin(2 * np.pi * z / 8.5) + 0.4 * np.sin(2 * np.pi * z / 3.3 + 1.1)) * L.smooth(0.04, 0.12, u) \
         - groove * np.exp(-((u - ZG) * H / 2.4) ** 4)
    wall = np.minimum(w, ro)
    ri = np.clip(ro - wall, 0, None)
    lip_c = (ro[-1] + ri[-1]) / 2; lip_r = max((ro[-1] - ri[-1]) / 2, 0.01)
    a = np.linspace(0, np.pi, NL + 2)[1:-1]
    lip = np.stack([lip_c + lip_r * np.cos(a), H + lip_r * 0.8 * np.sin(a)], 1)
    zi = np.linspace(H, max(zf, 0.01), NI)
    inner = np.stack([np.interp(zi, z, ri), zi], 1)
    fl = np.stack([np.linspace(inner[-1, 0], 0.0, NF), np.full(NF, max(zf, 0.01))], 1)
    return np.concatenate([np.stack([ro, z], 1), lip, inner, fl])

def state(t):
    """Profile array, height, outer radius fn, groove depth."""
    if t < T_BELL1:
        H, zf, Ro, w, rg, g = core(min(t, T_BELL0 - 1))
        return build_profile(H, zf, Ro, w, rg, g), H, Ro, g
    # squash with the bell: vase (t=T_BELL0-1) -> starting lump (t-300 -> frame 0)
    k = L.ease_io((t - T_BELL1) / (T_SQ1 - T_BELL1))
    A = core(T_BELL0 - 1); B = core(t - F if t >= T_SQ1 else 0.0)
    pa, pb = build_profile(*A), build_profile(*B)
    H = lerp(A[0], B[0], k)
    Ro = lambda u, k=k: lerp(A[2](u), B[2](u), k)
    return pa + (pb - pa) * k, H, Ro, A[5] * (1 - k)

NP = NO + NL + NI + NF
TH = np.linspace(0, 2 * np.pi, NA, endpoint=False)
wob = 1 + 0.003 * np.sin(3 * TH + 0.7) + 0.0018 * np.sin(7 * TH + 2.1)

def lathe(prof):
    r = prof[:, 0][:, None] * wob[None, :]; z = prof[:, 1][:, None] * np.ones((1, NA))
    return np.stack([r * np.cos(TH)[None, :], r * np.sin(TH)[None, :], z], -1).reshape(-1, 3) * M

faces = [(i * NA + j, i * NA + (j + 1) % NA, (i + 1) * NA + (j + 1) % NA, (i + 1) * NA + j) for i in range(NP - 1) for j in range(NA)]

def grid_uv(me, ncols, wrap, su, sv):
    """Per-corner UVs for a row-major grid mesh (ncols verts per row). Wrap seam gets u=1 (no smear)."""
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        js = [me.loops[li].vertex_index % ncols for li in poly.loop_indices]
        seam = wrap and (max(js) == ncols - 1 and min(js) == 0)
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index; i, j = divmod(vi, ncols)
            u = (ncols if (seam and j == 0) else j) / ncols
            uv.data[li].uv = (u * su, i * sv)
S = [state(float(f)) for f in range(1, F + 2)]
me = L.mesh_from_arrays('Clay', lathe(S[0][0]), faces); L.smooth_mesh(me)
L.add_attr(me, 'inner', np.repeat(np.concatenate([np.zeros(NO), np.full(NL, 0.5), np.ones(NI + NF)]), NA))
grid_uv(me, NA, True, 0.7, 0.03)        # stretched around the pot: horizontal throwing streaks        # ~ real proportions: circumference vs profile length

# ---------------- materials (photographic targets) ----------------
def mat_wet_stoneware():
    """Scanned CC0 clay (Poly Haven clay_plaster) on stable UVs, darkened and wet: coat film + low roughness."""
    tex = L.polyhaven(c, 'clay_plaster')
    m, nt, b = L.nodes_mat('Wet_Stoneware')
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(uvn.outputs['UV'], mp.inputs['Vector'])
    def img(key, non_color):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(tex[key], check_existing=True)
        if non_color: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'inner'
    if tex:
        d = img('diff', False)
        hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 0.55; hsv.inputs['Value'].default_value = 0.62
        nt.links.new(d.outputs['Color'], hsv.inputs['Color'])
        tint = L.mix_rgb(nt, 'MULTIPLY', 1.0); tint.inputs['B'].default_value = L.hex_lin('#BCAEA2')
        nt.links.new(hsv.outputs['Color'], tint.inputs['A'])
        col_out = tint.outputs['Result']
    else:
        nz = L.noise(nt, 140.0, 6.0); tint = L.mix_rgb(nt, 'MULTIPLY', 0.22); tint.inputs['A'].default_value = L.hex_lin('#6A5242')
        nt.links.new(nz.outputs['Color'], tint.inputs['B']); col_out = tint.outputs['Result']
    dk = L.mix_rgb(nt, 'MULTIPLY', 0.45); dk.inputs['B'].default_value = L.hex_lin('#4E3D33')
    nt.links.new(col_out, dk.inputs['A']); nt.links.new(at.outputs['Fac'], dk.inputs['Factor'])
    nt.links.new(dk.outputs['Result'], b.inputs['Base Color'])
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = 0.30; rm.inputs['To Max'].default_value = 0.62
    if tex and 'rough' in tex:
        nt.links.new(img('rough', True).outputs['Color'], rm.inputs['Value'])
    else:
        rm.inputs['Value'].default_value = 0.5
    wet = nt.nodes.new('ShaderNodeTexNoise'); wet.inputs['Scale'].default_value = 9.0; wet.inputs['Detail'].default_value = 6.0
    wet.inputs['Distortion'].default_value = 3.0; nt.links.new(mp.outputs['Vector'], wet.inputs['Vector'])
    wm = nt.nodes.new('ShaderNodeMapRange'); wm.inputs['From Min'].default_value = 0.52; wm.inputs['From Max'].default_value = 0.62
    nt.links.new(wet.outputs['Fac'], wm.inputs['Value'])
    rmix = nt.nodes.new('ShaderNodeMix'); rmix.data_type = 'FLOAT'; rmix.inputs['B'].default_value = 0.16
    nt.links.new(rm.outputs['Result'], rmix.inputs['A']); nt.links.new(wm.outputs['Result'], rmix.inputs['Factor'])
    nt.links.new(rmix.outputs['Result'], b.inputs['Roughness'])
    if tex and 'nor' in tex:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.5; nm.uv_map = 'UVMap'
        nt.links.new(img('nor', True).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    for names, val in ((('Coat Weight', 'Clearcoat'), 0.12), (('Coat Roughness', 'Clearcoat Roughness'), 0.18),
                       (('Subsurface Weight', 'Subsurface'), 0.05), (('Specular IOR Level', 'Specular'), 0.5)):
        s = L.sock(b, *names)
        if s: s.default_value = val
    s = L.sock(b, 'Subsurface Radius')
    if s: s.default_value = (1.0, 0.5, 0.35)
    s = L.sock(b, 'Subsurface Scale')
    if s: s.default_value = 0.0012
    return m

def mat_spun_aluminium(clay_mat):
    """Lathe-turned aluminium wheel head: radial anisotropic highlights, machined rings, scratches,
    plus real wet clay smears (mixes the actual clay shader in a noisy band)."""
    m, nt, b = L.nodes_mat('Wheel_Spun_Aluminium')
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    b.inputs['Base Color'].default_value = L.hex_lin('#B9BDC2'); b.inputs['Metallic'].default_value = 1.0
    tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'
    nt.links.new(tg.outputs['Tangent'], b.inputs['Tangent'])
    a = L.sock(b, 'Anisotropic')
    if a: a.default_value = 0.85
    tc = nt.nodes.new('ShaderNodeTexCoord')
    rings = nt.nodes.new('ShaderNodeTexWave'); rings.wave_type = 'RINGS'; rings.inputs['Scale'].default_value = 600.0
    rings.inputs['Distortion'].default_value = 0.4; nt.links.new(tc.outputs['Object'], rings.inputs['Vector'])
    scr = L.noise(nt, 900.0, 10.0)
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.16; rr.inputs['To Max'].default_value = 0.34
    nt.links.new(scr.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    nt.links.new(rings.outputs['Fac'], add.inputs[0]); nt.links.new(scr.outputs['Fac'], add.inputs[1])
    bp = L.bump(nt, add.outputs[0], 0.08, 0.00006); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # wet slip smears: radius band x streaky noise -> mix in the clay shader
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], ln.inputs[0])
    band = nt.nodes.new('ShaderNodeMapRange'); band.inputs['From Min'].default_value = 0.068; band.inputs['From Max'].default_value = 0.045
    nt.links.new(ln.outputs['Value'], band.inputs['Value'])
    mpn = nt.nodes.new('ShaderNodeMapping'); mpn.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs['Object'], mpn.inputs['Vector'])
    sm = nt.nodes.new('ShaderNodeTexNoise'); sm.inputs['Scale'].default_value = 55.0; sm.inputs['Detail'].default_value = 9.0
    sm.inputs['Distortion'].default_value = 2.5; nt.links.new(mpn.outputs['Vector'], sm.inputs['Vector'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(band.outputs['Result'], mul.inputs[0]); nt.links.new(sm.outputs['Fac'], mul.inputs[1])
    th = nt.nodes.new('ShaderNodeMapRange'); th.inputs['From Min'].default_value = 0.40; th.inputs['From Max'].default_value = 0.47
    nt.links.new(mul.outputs[0], th.inputs['Value'])
    grp = clay_mat.node_tree
    slip = nt.nodes.new('ShaderNodeBsdfPrincipled')
    slip.inputs['Base Color'].default_value = L.hex_lin('#5A4436'); slip.inputs['Roughness'].default_value = 0.18
    s = L.sock(slip, 'Coat Weight', 'Clearcoat')
    if s: s.default_value = 0.5
    ms = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(th.outputs['Result'], ms.inputs['Fac']); nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(slip.outputs[0], ms.inputs[2])
    slipb = L.bump(nt, mul.outputs[0], 0.6, 0.0006); nt.links.new(slipb.outputs['Normal'], slip.inputs['Normal'])
    slip.inputs['Base Color'].default_value = L.hex_lin('#4F4239'); slip.inputs['Roughness'].default_value = 0.22
    nt.links.new(ms.outputs[0], out.inputs['Surface'])
    return m

def mat_slip(name, hexc, rough, slip_hex, r0, r1, metal, slip_amt=0.85):
    """Metal/plastic with wet-slip smears concentrated in a radius band (object space)."""
    m, nt, b = L.nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], ln.inputs[0])
    band = nt.nodes.new('ShaderNodeMapRange'); band.inputs['From Min'].default_value = r1; band.inputs['From Max'].default_value = r0
    nt.links.new(ln.outputs['Value'], band.inputs['Value'])
    nz = L.noise(nt, 70.0, 6.0)
    msk = nt.nodes.new('ShaderNodeMath'); msk.operation = 'MULTIPLY'
    nt.links.new(band.outputs['Result'], msk.inputs[0]); nt.links.new(nz.outputs['Fac'], msk.inputs[1])
    thr = nt.nodes.new('ShaderNodeMapRange'); thr.inputs['From Min'].default_value = 0.28; thr.inputs['From Max'].default_value = 0.42
    nt.links.new(msk.outputs[0], thr.inputs['Value'])
    amt = nt.nodes.new('ShaderNodeMath'); amt.operation = 'MULTIPLY'; amt.inputs[1].default_value = slip_amt
    nt.links.new(thr.outputs['Result'], amt.inputs[0])
    mx = L.mix_rgb(nt, 'MIX'); mx.inputs['A'].default_value = L.hex_lin(hexc); mx.inputs['B'].default_value = L.hex_lin(slip_hex)
    nt.links.new(amt.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    met = nt.nodes.new('ShaderNodeMapRange'); met.inputs['To Min'].default_value = metal; met.inputs['To Max'].default_value = 0.0
    nt.links.new(amt.outputs[0], met.inputs['Value']); nt.links.new(met.outputs['Result'], b.inputs['Metallic'])
    ro = nt.nodes.new('ShaderNodeMapRange'); ro.inputs['To Min'].default_value = rough; ro.inputs['To Max'].default_value = 0.2
    nt.links.new(amt.outputs[0], ro.inputs['Value']); nt.links.new(ro.outputs['Result'], b.inputs['Roughness'])
    return m

clay_m = mat_wet_stoneware()
mirror = L.mat_simple('Stainless_Mirror', '#E4E6E8', 0.045, metal=1.0)
brass = L.mat_metal('Polished_Brass', L.BRASS, rough=(0.08, 0.14), aniso=0.2)
etch = L.mat_simple('Etched_Steel', '#6C7075', 0.55, metal=1.0)
walnut = L.mat_pbr(c, 'Walnut_Satin', 'natural_walnut_veneer', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#9A7A62'))
wheel_m = mat_spun_aluminium(clay_m)
pan_m = mat_slip('Pan_Plastic', '#4E5054', 0.55, '#9A8676', 0.12, 0.2, 0.0, 0.6)
wall_m = L.mat_pbr(c, 'Studio_Wall', 'beige_wall_001', lambda: L.mat_simple('Studio_Wall', '#5E5248', 0.8), scale=1.5, tint=L.hex_lin('#6E6052'))

# ---------------- scene objects ----------------
spin = L.empty('Spin')
clay = L.link('Clay', me, clay_m, parent=spin)
L.add_mesh_cache(c, clay, 'clay', [lathe(s[0]) for s in S])      # cache BEFORE subsurf
L.subsurf(clay, 1)
wheel = L.cyl('Wheel_Head', 0.105, 0.016, 192, wheel_m, smooth=False); wheel.location = (0, 0, -0.008); wheel.parent = spin
wb = wheel.modifiers.new('bevel', 'BEVEL'); wb.width = 0.0012; wb.segments = 3; wb.limit_method = 'ANGLE'
for p_ in wheel.data.polygons: p_.use_smooth = abs(p_.normal.z) < 0.5
for k in range(3):
    bolt = L.cyl(f'Bolt_{k}', 0.0042, 0.0014, 24, brass); bolt.parent = spin
    a = k * 2 * math.pi / 3; bolt.location = (0.09 * math.cos(a), 0.09 * math.sin(a), 0.0007)
pan = L.cyl('Splash_Pan', 0.20, 0.05, 160, pan_m); pan.location = (0, 0, -0.041)
pan_in = L.cyl('Pan_Inner', 0.185, 0.05, 160, L.mat_simple('Pan_Shadow', '#1A1A1C', 0.6)); pan_in.location = (0, 0, -0.036)
L.box('Back_Wall', 1.6, 0.02, 1.0, wall_m).location = (0, 0.5, 0.2)
L.box('Bench', 1.6, 1.2, 0.03, L.mat_simple('Bench', '#2E2926', 0.7, noise_scale=30, var=0.2)).location = (0, 0.1, -0.08)
turns = lambda f: -2 * math.pi * RPM / 60.0 * (f - 1) / FPS      # clockwise: clay at +x moves toward the camera
L.bake_transform(spin, lambda f: (None, (0, 0, turns(f)), None), 1, F + 1)

# --- profile template (hero tool): plate in the xz plane whose edge follows vase_r ---
zs = np.linspace(-2.0, HV + 6, 90)
edge = vase_r(np.clip(zs / HV, 0, 1))
outer_x = 82.0
poly = [(edge[i], zs[i]) for i in range(len(zs))] + [(outer_x, zs[-1]), (outer_x, zs[0])]
bm = bmesh.new()
vf = [bm.verts.new((x * M, -0.00125, z * M)) for x, z in poly]
vb = [bm.verts.new((x * M, 0.00125, z * M)) for x, z in poly]
bm.faces.new(vf); bm.faces.new(list(reversed(vb)))
n = len(poly)
for i in range(n):
    j = (i + 1) % n
    bm.faces.new((vf[i], vf[j], vb[j], vb[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
tme = bpy.data.meshes.new('Template'); bm.to_mesh(tme); bm.free()
carrier = L.empty('Template_Carrier')
template = L.link('Template', tme, mirror, parent=carrier)
bv = template.modifiers.new('bevel', 'BEVEL'); bv.width = 0.0004; bv.segments = 2; bv.limit_method = 'ANGLE'
for (rx, rz) in ((72, 14), (72, 116), (60, 64)):
    rv = L.cyl('Rivet', 0.0024, 0.0035, 24, brass); rv.rotation_euler = (math.radians(90), 0, 0)
    rv.location = (rx * M, 0, rz * M); rv.parent = carrier
lab = L.text('Template_Etch', 'satisfy.exe', 0.0050, 0.0002, etch)
lab.rotation_euler = (math.radians(90), 0, 0); lab.location = (66 * M, -0.00135, 40 * M); lab.parent = carrier
blk = L.box('Carrier_Block', 0.022, 0.026, 0.13, walnut, bevel=0.0015); blk.location = (0.092, 0, 0.063); blk.parent = carrier

def contact_gap(t):
    prof, H, Ro, g = state(t)
    z = np.linspace(0, min(H, HV), 200)
    return float(max(0.0, np.max(Ro(z / H) - vase_r(z / HV))))

def template_offset(f):
    t = float(f)
    if t < T_FORM0 - 18: return 95.0
    if t < T_FORM0:
        return lerp(95.0, contact_gap(T_FORM0), L.ease_io((t - (T_FORM0 - 18)) / 18))
    if t <= T_FORM1:
        return contact_gap(t)
    if t < T_RET1: return lerp(0.0, 95.0, L.ease_io((t - T_FORM1) / (T_RET1 - T_FORM1)))
    return 95.0
L.bake_transform(carrier, lambda f: ((template_offset(f) * M, 0, 0), None, None), 1, F + 1)

# --- brass plunger (opening) ---
plunger = L.empty('Plunger')
rod = L.cyl('Plunger_Rod', 0.0085, 0.11, 48, brass); rod.location = (0, 0, 0.055 + 0.0085); rod.parent = plunger
tip = L.sphere('Plunger_Tip', 0.0085, brass); tip.location = (0, 0, 0.0085); tip.parent = plunger
hd = L.cyl('Plunger_Handle', 0.013, 0.08, 48, walnut); hd.location = (0, 0, 0.15); hd.parent = plunger
def plunger_tf(f):
    t = float(f)
    if t >= 290: t = t - F
    if t <= T_OPEN1:
        H, zf, Ro, w, rg, g = core(t)
        ko = L.ease_io((t + 8) / (T_OPEN1 + 8))
        x = lerp(0, 9, L.ease_io(max(0, (ko - 0.6) / 0.4)))
        z = (max(zf, 10) + 0.3) * M
        if t < -2:                          # loop: descend from above into the frame-1 pose
            z = lerp(0.30, z, L.ease_out((t + 10) / 8, 2))
        return ((x * M, 0, z), None, None)
    if t < T_OPEN1 + 16:
        k = L.ease_io((t - T_OPEN1) / 16); return ((0.009 * (1 - k), 0, lerp(0.0103, 0.30, k)), None, None)
    return ((0.0, 0, 0.30), None, None)
L.bake_transform(plunger, plunger_tf, 1, F + 1)

# --- brass bell press (squashes the vase back into the lump for the loop) ---
bell = L.empty('Bell')
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=0.064)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.0005], context='VERTS')
bme = bpy.data.meshes.new('Bell'); bm.to_mesh(bme); bm.free(); L.smooth_mesh(bme)
shell = L.link('Bell_Shell', bme, brass, parent=bell)
sol = shell.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.003
knob = L.cyl('Bell_Knob', 0.012, 0.03, 48, walnut); knob.location = (0, 0, 0.075); knob.parent = bell
def bell_tf(f):
    t = float(f)
    if t < T_BELL0: return ((0.0, 0, 0.40), None, None)
    if t < T_BELL1:
        k = L.ease_out((t - T_BELL0) / (T_BELL1 - T_BELL0), 2.4); return ((0, 0, lerp(0.40, (HV + 1) * M - 0.0, k)), None, None)
    prof, H, Ro, g = S[f - 1]
    if t < T_SQ1: return ((0, 0, (H + 1) * M), None, None)
    k = L.ease_io((t - T_SQ1) / (T_UP1 - T_SQ1))
    return ((lerp(0, 0.18, k), 0, lerp((H + 1) * M, 0.40, k)), None, None)
L.bake_transform(bell, bell_tf, 1, F + 1)

# --- brass trim loop tool ---
trim = L.empty('Trim_Tool')
bpy.ops.mesh.primitive_torus_add(major_radius=0.0045, minor_radius=0.0007, major_segments=40, minor_segments=10)
tl = bpy.context.active_object; tl.name = 'Trim_Loop'; tl.data.materials.append(brass); tl.parent = trim
tl.rotation_euler = (0, math.radians(90), 0)
th_ = L.cyl('Trim_Handle', 0.0055, 0.12, 40, walnut); th_.parent = trim
th_.rotation_euler = (0, math.radians(68), 0); th_.location = (0.06 * math.sin(math.radians(68)), 0, 0.06 * math.cos(math.radians(68)) + 0.004)
def trim_tf(f):
    t = float(f); prof, H, Ro, g = S[f - 1]
    if T_TRIM0 - 6 <= t < T_TRIM1 + 4:
        r = float(vase_r(ZG)) - g + 0.5; return ((r * M, 0, ZG * HV * M), None, None)
    return ((0.4, -0.2, 0.3), None, None)
L.bake_transform(trim, trim_tf, 1, F + 1)

# --- clay curls: scraped excess off the template edge, then the trim ribbon ---
NS = 200
def coil(P0, L_mm, rc0, drop_t=None):
    s = np.linspace(0, 1, NS) * max(L_mm, 0.01)
    rc = rc0 + s * 0.025
    phi = s / rc
    cen = np.stack([P0[0] + 0.10 * s + rc * 0.3 * (1 - np.cos(phi)), P0[1] - rc * np.sin(phi),
                    P0[2] + rc * (1 - np.cos(phi)) * 0.6 - 0.0005 * s ** 2], 1)
    if drop_t is not None:
        cen[:, 2] -= 0.5 * 9810 * 0.4 * drop_t ** 2; cen[:, 0] += 40 * drop_t
    tang = np.gradient(cen, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-9
    side = np.cross(tang, np.array([0.0, 0, 1])); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    nrm = np.cross(side, tang)
    wdt, thk = 2.4, 0.65
    return np.stack([cen + side * wdt + nrm * thk, cen - side * wdt + nrm * thk, cen - side * wdt - nrm * thk,
                     cen + side * wdt - nrm * thk], 1).reshape(-1, 3) * M
rf = [(i * 4 + q, i * 4 + (q + 1) % 4, (i + 1) * 4 + (q + 1) % 4, (i + 1) * 4 + q) for i in range(NS - 1) for q in range(4)]

def curl_scrape(f):
    t = float(f)
    zc = 0.36 * HV * L.ease_io((t - T_FORM0) / (T_FORM1 - T_FORM0)) + 20
    prof, H, Ro, g = S[f - 1]
    P0 = (float(vase_r(min(zc / HV, 1))) + 0.5, -1.4, min(zc, H - 4))
    Lm = 0.0 if t < T_FORM0 + 8 else min(150.0, (t - T_FORM0 - 8) * 1.6)
    return coil(P0, Lm, 5.5, (t - (T_FORM1 + 2)) / FPS if t > T_FORM1 + 2 else None)
def curl_trim(f):
    t = float(f)
    P0 = (float(vase_r(ZG)) - 1.5, -0.8, ZG * HV)
    Lm = 0.0 if t < T_TRIM0 + 2 else min(170.0, (t - T_TRIM0 - 2) * 4.4)
    return coil(P0, Lm, 6.5, (t - (T_TRIM1 + 4)) / FPS if t > T_TRIM1 + 4 else None)
for nm, fn, keys in (('Curl_Scrape', curl_scrape, [(1, False), (T_FORM0 + 8, True), (T_FORM1 + 26, False)]),
                     ('Curl_Trim', curl_trim, [(1, False), (T_TRIM0 + 2, True), (T_TRIM1 + 26, False)])):
    cme = L.mesh_from_arrays(nm, fn(1), rf); L.smooth_mesh(cme); L.add_attr(cme, 'inner', np.zeros(NS * 4))
    grid_uv(cme, 4, True, 0.1, 0.004)
    co = L.link(nm, cme, clay_m)
    L.add_mesh_cache(c, co, nm.lower(), [fn(f) for f in range(1, F + 2)])
    L.visibility(co, keys)

c.scene.render.use_motion_blur = True
c.scene.render.motion_blur_shutter = 0.4

# ---------------- light: HDRI studio + soft key + kicker + reflection strip ----------------
L.hdri(c, 'brown_photostudio_02', strength=0.55, rot_deg=40, background=(0.02, 0.018, 0.016))
c.scene.view_settings.exposure = -0.95
L._area('Softbox_Key', 26.0, 0.7, (1.0, 0.94, 0.86), (-0.50, -0.38, 0.38), (0, 0, 0.06), size_y=0.9)
L._area('Kicker', 7.0, 0.06, (1.0, 0.82, 0.62), (0.32, 0.34, 0.24), (0, 0, 0.07), size_y=0.5)
L._area('Strip_Reflect', 1.2, 0.05, (1, 1, 1), (0.10, -0.40, 0.16), (0.04, 0, 0.06), size_y=0.45)
L.camera(c, target=(0.012, 0.0, 0.066), az_deg=-76, el_deg=14, dist=0.44, lens=85, fstop=10.0)

# ---------------- events ----------------
ev = [{'frame': 1, 'type': 'clay_press', 'intensity': 0.6}]
ev += [{'frame': f, 'type': 'clay_press', 'intensity': 0.5} for f in range(5, T_OPEN1, 6)]
ev += [{'frame': T_FORM0, 'type': 'tool_tap', 'intensity': 0.6}]
ev += [{'frame': f, 'type': 'template_glide', 'intensity': 0.55} for f in range(T_FORM0 + 2, T_FORM1, 4)]
ev += [{'frame': f, 'type': 'curl_peel', 'intensity': 0.5} for f in range(T_FORM0 + 10, T_FORM1, 5)]
ev += [{'frame': T_FORM1 + 2, 'type': 'slide', 'intensity': 0.5}, {'frame': T_TRIM0, 'type': 'tool_tap', 'intensity': 0.5}]
ev += [{'frame': f, 'type': 'curl_peel', 'intensity': 0.6} for f in range(T_TRIM0 + 3, T_TRIM1, 3)]
ev += [{'frame': T_BELL1, 'type': 'bell_land', 'intensity': 0.7}]
ev += [{'frame': f, 'type': 'clay_press', 'intensity': 0.7} for f in range(T_BELL1 + 2, T_SQ1, 4)]
ev += [{'frame': T_SQ1 + 2, 'type': 'slide', 'intensity': 0.4}]
L.finish(c, ev, skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Wet_Stoneware'), extra_assets={'deformation': 'analytic lathe profile (open, template press, trim, bell squash) baked to PC2; seamless loop'})
