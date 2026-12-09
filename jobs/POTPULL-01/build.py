"""POTPULL-01 - Pulling the Walls (satisfy.exe factory job). Seamless 10 s loop.

Wet buff stoneware spinning on a slip-smeared wheel. A walnut kidney rib outside and a sponge on a walnut stick
inside pinch the wall and travel up together: the clay rises ahead of them in a rolling collar and the wall comes
out taller and thinner behind them. Three pulls, each higher (the video opens mid-pull). Then the sponge rides up
the inside and swells the cylinder into a round-bellied vase under the outside rib (payoff, glossy and held). A
brass bell press squashes the vase back into the thick opened ring the first pull starts from: frame 301 ==
frame 1. Analytic lathe profile per frame -> point cache (THROW-01 engine). Exactly 10 wheel turns.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import numpy as np
import bpy, bmesh

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=2207)
M = 0.001
RPM = 60.0
NO, NL, NI, NF, NA = 120, 10, 86, 18, 160

def lerp(a, b, k): return a + (b - a) * k
def sstep(a, b, x): return L.smooth(a, b, x)

# ---------------- clay state ----------------
RI = 30.0                                   # inner radius (mm) - the inside sponge holds it
ZF = 10.0                                   # floor thickness
PULLS = [(-14, 46, 50.0, 80.0, 21.0, 14.0), (66, 116, 80.0, 106.0, 14.0, 9.5), (136, 186, 106.0, 128.0, 9.5, 7.0)]
BEL0, BEL1 = 196, 232                       # sponge swells the belly
T_BELL0, T_BELL1, T_SQ1, T_UP1 = 264, 276, 290, 300
BELLY = lambda u: 19.0 * np.exp(-((u - 0.42) / 0.24) ** 2) - 6.0 * np.exp(-((u - 0.90) / 0.08) ** 2)

def pull_state(t):
    """H, wall-thickness fn(z), contact height zc (None if no pull), collar amplitude, rings, belly progress."""
    H, w_lo, w_hi, zc, col = PULLS[0][2], PULLS[0][4], PULLS[0][4], None, 0.0
    rings = 0.0
    for k, (a, b, H0, H1, w0, w1) in enumerate(PULLS):
        if t < a:
            break
        s = min(1.0, (t - a) / (b - a)); s = L.ease_io(s) if s < 1 else 1.0
        H = lerp(H0, H1, s); w_lo, w_hi = w1, w0
        rings = 0.035 * (k + s)                  # throwing lines, faint
        if s < 1.0:
            zc = 4.0 + s * (H - 6.0); col = 2.6 * math.sin(math.pi * min(1, s * 1.15))
        else:
            w_hi = w1
    bp = L.ease_io((t - BEL0) / (BEL1 - BEL0)) if t >= BEL0 else 0.0
    return H, w_lo, w_hi, zc, col, rings, bp

def build_profile(t):
    H, w_lo, w_hi, zc, col, rings, bp = pull_state(t)
    u = np.linspace(0, 1, NO); z = u * H
    if zc is None:
        w = np.full(NO, w_lo)
        coll = np.zeros(NO)
    else:
        w = w_lo + (w_hi - w_lo) * np.array([sstep(zc - 2.0, zc + 7.0, zz) for zz in z])
        coll = col * np.exp(-((z - (zc + 6.0)) / 5.0) ** 2)           # the rolling collar just above the rib
    # the sponge swell: below the travelling sponge the belly is formed
    zs = bp * H
    belly = BELLY(u) * np.array([sstep(zs + 8, zs - 4, zz) for zz in z]) if bp > 0 else np.zeros(NO)
    belly = belly * min(1.0, bp * 1.6) if bp > 0 else belly
    ri = RI + belly
    foot = 1.5 * np.exp(-(z / 4.0) ** 2)                               # slight flare where the wall meets the wheel
    ro = ri + w + coll + foot + rings * (np.sin(2 * np.pi * z / 8.0) + 0.4 * np.sin(2 * np.pi * z / 3.1 + 1.1)) * sstep(0.04, 0.12, 0.5)
    lip_c = (ro[-1] + ri[-1]) / 2; lip_r = max((ro[-1] - ri[-1]) / 2, 0.01)
    a = np.linspace(0, np.pi, NL + 2)[1:-1]
    lip = np.stack([lip_c + lip_r * np.cos(a), H + lip_r * 0.8 * np.sin(a)], 1)
    zi = np.linspace(H, ZF, NI)
    inner = np.stack([np.interp(zi, z, ri), zi], 1)
    fl = np.stack([np.linspace(inner[-1, 0], 0.0, NF), np.full(NF, ZF)], 1)
    return np.concatenate([np.stack([ro, z], 1), lip, inner, fl]), H, ro, ri, zc, bp

def state(t):
    if t < T_BELL1:
        p = build_profile(min(t, T_BELL0 - 1))
        return p
    k = L.ease_io((t - T_BELL1) / (T_SQ1 - T_BELL1))
    A = build_profile(T_BELL0 - 1); B = build_profile(t - F if t >= T_SQ1 else -10.0 + 0 * t)
    if t >= T_SQ1: B = build_profile(t - F)
    pa, pb = A[0], B[0]
    return pa + (pb - pa) * k, lerp(A[1], B[1], k), A[2] + (B[2] - A[2]) * k, A[3] + (B[3] - A[3]) * k, None, 0.0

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
assert np.abs(lathe(S[0][0]) - lathe(S[F][0])).max() < 1e-9
me = L.mesh_from_arrays('Clay', lathe(S[0][0]), faces); L.smooth_mesh(me)
L.add_attr(me, 'inner', np.repeat(np.concatenate([np.zeros(NO), np.full(NL, 0.5), np.ones(NI + NF)]), NA))
grid_uv(me, NA, True, 0.7, 0.03)

# ---------------- materials (THROW-01 photographic targets) ----------------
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
        hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 0.70; hsv.inputs['Value'].default_value = 0.98
        nt.links.new(d.outputs['Color'], hsv.inputs['Color'])
        tint = L.mix_rgb(nt, 'MULTIPLY', 1.0); tint.inputs['B'].default_value = L.hex_lin('#E6CDB4')   # buff stoneware, a touch warmer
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
    b.inputs['Base Color'].default_value = L.hex_lin('#7E8287'); b.inputs['Metallic'].default_value = 1.0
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
brass = L.mat_metal('Satin_Brass', L.BRASS, rough=(0.22, 0.30), aniso=0.2)
walnut = L.mat_pbr(c, 'Walnut_Satin', 'natural_walnut_veneer', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#9A7A62'))
wheel_m = mat_spun_aluminium(clay_m)
pan_m = mat_slip('Pan_Plastic', '#4E5054', 0.55, '#9A8676', 0.12, 0.2, 0.0, 0.6)
wall_m = L.mat_pbr(c, 'Studio_Wall', 'beige_wall_001', lambda: L.mat_simple('Studio_Wall', '#163236', 0.8), scale=1.5, tint=L.hex_lin('#164A4F'))   # deep teal plaster: warm clay against a cool wall
_wb = wall_m.node_tree.nodes['Principled BSDF']
L.sock(_wb, 'Specular IOR Level', 'Specular').default_value = 0.0                      # matte plaster: no HDRI sheen
sponge_m = L.mat_simple('Sponge_Wet', '#C9A66B', 0.85, noise_scale=900, bump_s=0.8, var=0.3)
rib_wood = L.mat_pbr(c, 'Rib_Walnut', 'black_walnut_veneer_01', L.mat_wood_proc, scale=8.0, tint=L.hex_lin('#7A5A44'), rough_mul=0.9)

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
L.box('Back_Wall', 2.6, 0.02, 1.6, wall_m).location = (0, 0.95, 0.3)
L.box('Bench', 1.6, 1.2, 0.03, L.mat_simple('Bench', '#2E2926', 0.7, noise_scale=30, var=0.2)).location = (0, 0.1, -0.08)
turns = lambda f: -2 * math.pi * RPM / 60.0 * (f - 1) / FPS
L.bake_transform(spin, lambda f: (None, (0, 0, turns(f)), None), 1, F + 1)

# --- outside rib: a walnut kidney rib, its edge pressed against the wall at the contact height ---
def kidney(w=0.062, h=0.034, n=48):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x = 0.5 * w * math.cos(a); z = 0.5 * h * math.sin(a) * (1 - 0.25 * math.cos(a)) - 0.004 * math.cos(2 * a)
        pts.append((x, z))
    return pts
bm = bmesh.new()
pts = kidney()
vf = [bm.verts.new((x + 0.031, -0.0016, z)) for x, z in pts]
vb = [bm.verts.new((x + 0.031, 0.0016, z)) for x, z in pts]
bm.faces.new(vf); bm.faces.new(list(reversed(vb)))
for i in range(len(pts)):
    j = (i + 1) % len(pts); bm.faces.new((vf[i], vf[j], vb[j], vb[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
rme = bpy.data.meshes.new('Rib'); bm.to_mesh(rme); bm.free()
rib_c = L.empty('Rib_Carrier')
rib = L.link('Kidney_Rib', rme, rib_wood, parent=rib_c)
rbv = rib.modifiers.new('bevel', 'BEVEL'); rbv.width = 0.0012; rbv.segments = 3
L.engrave_brand(c, rib, (0.0175, -0.0016, -0.0050), (math.radians(90), 0, 0), size=0.0038, depth=0.0004, style='engraved',
                parent=rib_c)                                                          # the potter's mark, cut into the rib's face
arm = L.cyl('Rib_Arm', 0.004, 0.16, 32, brass); arm.parent = rib_c; arm.rotation_euler = (0, math.radians(-35), 0); arm.location = (0.062 + 0.045, 0, 0.065)

# --- inside sponge on a walnut stick ---
sp_c = L.empty('Sponge_Carrier')
sponge = L.sphere('Sponge', 0.0085, sponge_m); sponge.parent = sp_c; sponge.scale = (1.0, 1.0, 0.8)
stick = L.cyl('Sponge_Stick', 0.0035, 0.22, 32, walnut); stick.parent = sp_c; stick.location = (-0.004, 0, 0.115); stick.rotation_euler = (0, math.radians(-4), 0)

def tools(f):
    t = float(f)
    prof, H, ro, ri, zc, bp = S[f - 1]
    z = np.linspace(0, H, NO)
    away_rib = ((0.18, -0.02, 0.20), None, None); away_sp = ((0.0, 0.0, 0.34), None, None)
    tt = t if t < 250 else t - F
    st = pull_state(tt)
    if st[3] is not None and tt < BEL0:
        zc_ = st[3]; r_o = float(np.interp(zc_, np.linspace(0, st[0], NO), build_profile(tt)[2]))
        r_i = RI
        return (((r_o * M, 0, zc_ * M), None, None), (((r_i - 8.0) * M, 0, (zc_ + 1.0) * M), None, None))
    REST1 = 258                                                         # the rib rests on the finished belly through the hold
    if BEL1 <= tt < REST1 + 6:
        pr = build_profile(BEL1); zz = np.linspace(0, pr[1], NO); kmax = int(np.argmax(pr[2][:int(NO * 0.8)]))
        zb, rb = float(zz[kmax]), float(pr[2][kmax])
        k = 1.0 if tt < REST1 else max(0.0, 1 - (tt - REST1) / 6)
        rib_tf = ((lerp(0.18, rb * M + 0.0005, k), lerp(-0.02, 0, k), lerp(0.20, zb * M, k)), None, None)
        return rib_tf, away_sp
    if BEL0 - 10 <= tt < BEL1:
        zs = min(max(st[6], 0.0), 1.0) * st[0]
        pr = build_profile(tt); zz = np.linspace(0, st[0], NO)
        r_o = float(np.interp(max(zs, 4.0), zz, pr[2])); r_i = float(np.interp(max(zs, 4.0), zz, pr[3]))
        k = 1.0 if BEL0 <= tt <= BEL1 else max(0.0, 1 - abs(tt - (BEL0 if tt < BEL0 else BEL1)) / 10)
        rib_tf = ((lerp(0.18, r_o * M + 0.0005, k), lerp(-0.02, 0, k), lerp(0.20, max(zs, 4.0) * M, k)), None, None)
        sp_tf = ((lerp(0.0, (r_i - 8.0) * M, k), 0, lerp(0.34, (max(zs, 4.0) + 1.0) * M, k)), None, None)
        return rib_tf, sp_tf
    # between pulls: tools lift away and come back to the foot
    nxt = [p for p in PULLS if p[0] > tt]
    prv = [p for p in PULLS if p[1] <= tt]
    if nxt and nxt[0][0] - tt < 12:
        k = 1 - (nxt[0][0] - tt) / 12
        r_o = (RI + nxt[0][4]) * M
        return (((lerp(0.18, r_o, k), lerp(-0.02, 0, k), lerp(0.20, 0.004, k)), None, None),
                ((lerp(0.0, (RI - 8.0) * M, k), 0, lerp(0.34, 0.005, k)), None, None))
    if prv and tt - prv[-1][1] < 12:
        k = (tt - prv[-1][1]) / 12
        Hp = prv[-1][3]; r_o = (RI + prv[-1][5]) * M
        return (((lerp(r_o, 0.18, k), lerp(0, -0.02, k), lerp((Hp - 2) * M, 0.20, k)), None, None),
                ((lerp((RI - 8.0) * M, 0.0, k), 0, lerp((Hp - 1) * M, 0.34, k)), None, None))
    return away_rib, away_sp
TOOLS = [tools(f) for f in range(1, F + 2)]
L.bake_transform(rib_c, lambda f: TOOLS[f - 1][0], 1, F + 1)
L.bake_transform(sp_c, lambda f: TOOLS[f - 1][1], 1, F + 1)

# --- brass bell press (THROW-01 reset) ---
bell = L.empty('Bell')
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=0.068)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.0005], context='VERTS')
bme = bpy.data.meshes.new('Bell'); bm.to_mesh(bme); bm.free(); L.smooth_mesh(bme)
shell = L.link('Bell_Shell', bme, brass, parent=bell)
sol = shell.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.003
knob = L.cyl('Bell_Knob', 0.012, 0.03, 48, walnut); knob.location = (0, 0, 0.079); knob.parent = bell
def bell_tf(f):
    t = float(f)
    if t < T_BELL0: return ((0.0, 0, 0.42), None, None)
    if t < T_BELL1:
        k = L.ease_out((t - T_BELL0) / (T_BELL1 - T_BELL0), 2.4); return ((0, 0, lerp(0.42, (S[T_BELL1 - 1][1] + 1) * M, k)), None, None)
    H = S[f - 1][1]
    if t < T_SQ1: return ((0, 0, (H + 1) * M), None, None)
    k = L.ease_io((t - T_SQ1) / (T_UP1 - T_SQ1))
    return ((lerp(0, 0.18, k), 0, lerp((H + 1) * M, 0.42, k)), None, None)
L.bake_transform(bell, bell_tf, 1, F + 1)

c.scene.render.use_motion_blur = False          # blur at frame 1 sampled before the first key and broke the seam

# ---------------- light: HDRI studio + soft key + kicker (THROW-01, photoreal 7, "Great lighting") ----------------
L.hdri(c, 'brown_photostudio_02', strength=0.55, rot_deg=40, background=(0.02, 0.018, 0.016))
c.scene.view_settings.exposure = -0.95
L._area('Softbox_Key', 46.0, 0.7, (1.0, 0.94, 0.86), (-0.50, -0.38, 0.38), (0, 0, 0.06), size_y=0.9)
L._area('Kicker', 7.0, 0.06, (1.0, 0.82, 0.62), (0.32, 0.34, 0.24), (0, 0, 0.07), size_y=0.5)
L.camera(c, target=(0.024, 0.0, 0.066), az_deg=-76, el_deg=15, dist=0.41, lens=85, fstop=10.0)

# ---------------- events ----------------
ev = []
for (a, b, *_r) in PULLS:
    for f0 in range(max(1, a + 2), b, 6):
        ev.append({'frame': f0, 'type': 'clay_pull', 'intensity': 0.55})
    if a >= 1: ev.append({'frame': a, 'type': 'rib_on', 'intensity': 0.55})
    ev.append({'frame': b + 2, 'type': 'rib_off', 'intensity': 0.45})
for f0 in range(BEL0 + 2, BEL1, 6):
    ev.append({'frame': f0, 'type': 'belly_swell', 'intensity': 0.55})
ev.append({'frame': BEL1 + 2, 'type': 'vase_chime', 'intensity': 0.7})
ev.append({'frame': T_BELL1, 'type': 'bell_land', 'intensity': 0.7})
ev += [{'frame': f, 'type': 'clay_squash', 'intensity': 0.7} for f in range(T_BELL1 + 2, T_SQ1, 5)]
ev.append({'frame': T_SQ1 + 3, 'type': 'bell_lift', 'intensity': 0.4})
ev = [e for e in ev if 1 <= e['frame'] <= F]
L.finish(c, ev, skip=('Slat', 'Shadow', 'Etch', 'Burn', 'Wet_Stoneware'), extra_assets={'deformation': 'analytic lathe profile (three pulls, belly swell, bell squash) baked to PC2; seamless loop'})
