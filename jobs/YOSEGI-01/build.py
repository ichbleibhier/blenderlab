"""YOSEGI-01 - Yosegi Secret Box (satisfy.exe factory job).

A Japanese secret box (himitsu-bako) covered in yosegi marquetry - herringbone and checker bands of real maple,
cherry, walnut and teak veneer - sits on a slate-blue leather desk. The video opens as its lid glides shut over the
open box. Then the box is opened again, move by move, each move a precise wooden click: the right end panel
slides back, the front panel slides right, the lid nudges left to unlock, and finally glides open to reveal a
maple-lined compartment with the maker's mark gilt-engraved into its walnut floor (payoff, held 1.6 s). Then the
lid glides shut, the lock, front and end panels slide home one after another, and the moves begin again.
Rigid keyframes only (5 parts). T1.
"""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
import satlib as L
import bpy

FPS, F = 30, 300
c = L.start(fps=FPS, frames=F, seed=7342)

HX, HY, H = 0.060, 0.040, 0.065            # outer half-sizes (x, y) and height
T = 0.006                                  # panel thickness
LID_OPEN = 0.073

# ---------------- program (P = program frame; frame 1 is set mid lid-close: the most active moment) ----------------
MOVES = {                                  # name: (start, end, axis-part, delta)
    'end_back':   (0, 16),   'front_right': (26, 42),  'lid_unlock': (54, 62),  'lid_open': (76, 116),
    'lid_close':  (172, 208), 'lid_lock':   (220, 226), 'front_home': (240, 254), 'end_home': (266, 282)}
P_SHIFT = 188                              # frame 1 == P 189 (lid half-way shut: the most active moment)
def P(f): return (f - 1 + P_SHIFT) % F + 1 - 1   # 0..299

def prog(name, p):
    a, b = MOVES[name]
    if p <= a: return 0.0
    if p >= b: return 1.0
    return L.ease_io((p - a) / (b - a))

def end_y(f):
    p = P(f); return 0.012 * (prog('end_back', p) - prog('end_home', p))
def front_x(f):
    p = P(f); return 0.012 * (prog('front_right', p) - prog('front_home', p))
def lid_x(f):
    p = P(f)
    return (-0.003 * prog('lid_unlock', p) + (LID_OPEN + 0.003) * prog('lid_open', p)
            - (LID_OPEN + 0.003) * prog('lid_close', p) + 0.003 * prog('lid_lock', p))

def loop_state(f): return [end_y(f), front_x(f), lid_x(f)]
err = L.max_loop_error(loop_state, F)
assert err < 1e-9, err
for f in range(1, F + 1):                  # never two parts moving through each other
    assert not (front_x(f) > 1e-6 and end_y(f) < 0.0119), f     # the front only moves once the end panel is out of the way
    assert not (abs(lid_x(f)) > 0.0031 and front_x(f) < 0.0119), f   # the lid only travels once the front is shifted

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


WOODS = {'maple': ('white_maple_veneer', '#E3CFA8', '#EAD5B2', 4.0), 'cherry': ('cherry_veneer', '#8E4A2E', '#9A5C3E', 4.0),
         'walnut': ('black_walnut_veneer_01', '#3A2418', '#4A2E1E', 5.0), 'teak': ('teak_veneer', '#B08A4E', '#C49A5A', 4.0)}

def mat_yosegi(name, ua, va, pattern, size_u, size_v, border=0.0035):
    """Yosegi marquetry in the panel's own (u, v) plane: a dark walnut border around a pattern field."""
    m, nt, b = L.nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    u, v = sep.outputs[ua], sep.outputs[va]
    def mth(op, a=None, bb=None, v1=None, v0=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nt.links.new(a, n.inputs[0])
        elif v0 is not None: n.inputs[0].default_value = v0
        if bb is not None: nt.links.new(bb, n.inputs[1])
        elif v1 is not None: n.inputs[1].default_value = v1
        return n.outputs[0]
    if pattern == 'yabane':                 # herringbone chevrons in three woods
        cw, w = 0.009, 0.0042
        col = mth('FLOOR', mth('DIVIDE', u, v1=cw))
        dirn = mth('SUBTRACT', mth('MULTIPLY', mth('FLOORED_MODULO', col, v1=2.0), v1=2.0), v1=1.0)
        um = mth('FLOORED_MODULO', u, v1=cw)
        s = mth('ADD', v, mth('MULTIPLY', dirn, um))
        idx = mth('FLOORED_MODULO', mth('FLOOR', mth('DIVIDE', s, v1=w)), v1=3.0)
    else:                                   # ichimatsu checker split on the diagonal (four woods)
        sq = 0.008
        cu, cv = mth('FLOOR', mth('DIVIDE', u, v1=sq)), mth('FLOOR', mth('DIVIDE', v, v1=sq))
        chk = mth('FLOORED_MODULO', mth('ADD', cu, cv), v1=2.0)
        fu, fv = mth('FLOORED_MODULO', u, v1=sq), mth('FLOORED_MODULO', v, v1=sq)
        diag = mth('GREATER_THAN', fu, fv)
        idx = mth('ADD', mth('MULTIPLY', chk, v1=2.0), diag)                       # 0..3
    au, av = mth('ABSOLUTE', u), mth('ABSOLUTE', v)
    bord = mth('MAXIMUM', mth('GREATER_THAN', au, v1=size_u / 2 - border), mth('GREATER_THAN', av, v1=size_v / 2 - border))
    names = ['maple', 'cherry', 'teak', 'walnut'] if pattern != 'yabane' else ['maple', 'cherry', 'teak']
    cols = []
    for nm in names:
        asset, fb, tint, sc = WOODS[nm]
        tx = tex_nodes(nt, asset, sc, tc.outputs['Object'])
        if tx:
            mx = L.mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = L.hex_lin(tint)
            nt.links.new(tx['diff'].outputs['Color'], mx.inputs['A']); cols.append(mx.outputs['Result'])
        else:
            rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin(fb); cols.append(rgb.outputs[0])
    cur = cols[0]
    for k in range(1, len(cols)):
        isk = mth('MULTIPLY', mth('GREATER_THAN', idx, v1=k - 0.5), mth('LESS_THAN', idx, v1=k + 0.5))
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(isk, mx.inputs['Factor']); nt.links.new(cur, mx.inputs['A']); nt.links.new(cols[k], mx.inputs['B']); cur = mx.outputs['Result']
    asset, fb, tint, sc = WOODS['walnut']
    tw = tex_nodes(nt, asset, sc, tc.outputs['Object'])
    if tw:
        mw = L.mix_rgb(nt, 'MULTIPLY', 1.0); mw.inputs['B'].default_value = L.hex_lin('#3E2618')
        nt.links.new(tw['diff'].outputs['Color'], mw.inputs['A']); wcol = mw.outputs['Result']
    else:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = L.hex_lin('#3A2418'); wcol = rgb.outputs[0]
    mb = nt.nodes.new('ShaderNodeMix'); mb.data_type = 'RGBA'
    nt.links.new(bord, mb.inputs['Factor']); nt.links.new(cur, mb.inputs['A']); nt.links.new(wcol, mb.inputs['B'])
    nt.links.new(mb.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    L.sock(b, 'Coat Weight', 'Clearcoat').default_value = 0.30
    L.sock(b, 'Specular IOR Level', 'Specular').default_value = 0.35
    if tw and 'nor' in tw:
        nm_ = nt.nodes.new('ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value = 0.35
        nt.links.new(tw['nor'].outputs['Color'], nm_.inputs['Color']); nt.links.new(nm_.outputs['Normal'], b.inputs['Normal'])
    return m

def recolour(m, hexc, keep=0.25):
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if b is None or not b.inputs['Base Color'].is_linked: return
    src = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs['Factor'].default_value = keep
    mx.inputs['A'].default_value = L.hex_lin(hexc); nt.links.new(src, mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])


lid_m = mat_yosegi('Yosegi_Lid', 'X', 'Y', 'yabane', 2 * HX, 2 * HY)
front_m = mat_yosegi('Yosegi_Front', 'X', 'Z', 'ichimatsu', 2 * (HX - T), H - 2 * T)
end_m = mat_yosegi('Yosegi_End', 'Y', 'Z', 'yabane', 2 * HY, H - 2 * T)
maple_m = L.mat_pbr(c, 'Lining_Maple', 'white_maple_veneer', lambda: L.mat_simple('Lining_Maple', '#E3CFA8', 0.45), scale=5.0, normal=0.3,
                    tint=L.hex_lin('#E9D2AE'), rough_mul=1.0)
walnut_m = L.mat_pbr(c, 'Walnut', 'black_walnut_veneer_01', lambda: L.mat_wood_proc('Walnut'), scale=5.0, normal=0.5,
                     tint=L.hex_lin('#4A2E1E'), rough_mul=1.1)

# ---------------- set: slate-blue leather desk (TRUCHET-01 "Great lighting") ----------------
leather = L.mat_pbr(c, 'Desk_Leather', 'fabric_leather_02', lambda: L.mat_simple('Desk_Leather', '#22344A', 0.55, noise_scale=300, bump_s=0.2, var=0.2),
                    scale=3.0, normal=0.5, rough_mul=2.2)
recolour(leather, '#0E1828', keep=0.12)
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
desk = L.box('Desk_Top', 2.4, 2.4, 0.03, leather, bevel=0.003); desk.location = (0.6, 0.3, -0.015)
# (no colour field: the leather desk fills the frame; a backdrop poked through the desk as a seam)

# ---------------- the box ----------------
# static: bottom, back panel, left end, maple lining walls, walnut floor with the gilt maker's mark
bottom = L.box('Bottom', 2 * HX, 2 * HY, T, walnut_m, bevel=0.0008); bottom.location = (0, 0, T / 2)
back = L.box('Back_Panel', 2 * (HX - T), T, H - 2 * T, front_m, bevel=0.0006); back.location = (0, HY - T / 2, H / 2)
rend = L.box('Right_End', T, 2 * HY, H - 2 * T, end_m, bevel=0.0006); rend.location = (HX - T / 2, 0, H / 2)
LIN = 0.0025
for nm, sx, sy, loc in (('Lining_Front', 2 * (HX - T) - 2 * LIN, LIN, (0, -HY + T + LIN / 2, H / 2 - T / 2)),
                        ('Lining_Back', 2 * (HX - T) - 2 * LIN, LIN, (0, HY - T - LIN / 2, H / 2 - T / 2)),
                        ('Lining_Left', LIN, 2 * (HY - T), (-HX + T + LIN / 2, 0, H / 2 - T / 2)),
                        ('Lining_Right', LIN, 2 * (HY - T), (HX - T - LIN / 2, 0, H / 2 - T / 2))):
    o = L.box(nm, sx, sy, H - 3 * T, maple_m, bevel=0.0003); o.location = loc
floor = L.box('Floor_Walnut', 2 * (HX - T - LIN), 2 * (HY - T - LIN), 0.004, walnut_m, bevel=0.0004); floor.location = (0, 0, T + 0.002)
L.engrave_brand(c, floor, (-0.005, 0.013, T + 0.004), (0, 0, math.radians(-62)), size=0.0060, depth=0.0005, style='inlay',
                fill_mat=L.mat_simple('Etch_Brand_Holly_Inlay', '#DCCFB4', 0.5))      # holly inlay in the walnut floor: the maker's mark revealed when the lid opens

front = L.box('Front_Panel', 2 * (HX - T), T, H - 2 * T, front_m, bevel=0.0006)
right = L.box('Left_End_Sliding', T, 2 * HY, H - 2 * T, end_m, bevel=0.0006)   # the end facing the camera slides sideways
lid = L.box('Lid', 2 * HX, 2 * HY, T, lid_m, bevel=0.0008)
knob = L.cyl('Lid_Pull', 0.0025, 0.0016, 32, walnut_m); knob.parent = lid; knob.location = (-HX + 0.010, 0, T / 2 + 0.0008)   # a small inset walnut pull
L.bake_transform(front, lambda f: ((front_x(f), -HY + T / 2, H / 2), None, None), 1, F + 1)
L.bake_transform(right, lambda f: ((-HX + T / 2, end_y(f), H / 2), None, None), 1, F + 1)
L.bake_transform(lid, lambda f: ((lid_x(f), 0, H - T / 2), None, None), 1, F + 1)

# ---------------- events ----------------
def fr(p): return (p - P_SHIFT - 1) % F + 1 + 0     # program frame -> video frame
def ev(p, typ, inten=0.6, pan=0.0, **k):
    d = {'frame': (p - P_SHIFT) % F + 1, 'type': typ, 'intensity': inten, 'pan': pan}; d.update(k); return d
events = [ev(MOVES['end_back'][1], 'panel_click', 0.6, 0.5, pitch=1.0),
          ev(MOVES['front_right'][1], 'panel_click', 0.6, 0.2, pitch=2 ** (2 / 12)),
          ev(MOVES['lid_unlock'][1], 'lock_click', 0.6, -0.2),
          ev(MOVES['lid_open'][0] + 2, 'lid_glide', 0.55, 0.0),
          ev(MOVES['lid_open'][0] + 20, 'lid_glide', 0.45, 0.3),
          ev(MOVES['lid_open'][1], 'lid_stop', 0.65, 0.5),
          ev(MOVES['lid_open'][1] + 6, 'reveal_chime', 0.7),
          ev(MOVES['lid_close'][0] + 2, 'close_start', 0.55, 0.3),
          ev(MOVES['lid_close'][0] + 18, 'close_glide', 0.45, 0.0),
          ev(MOVES['lid_close'][1], 'lid_shut', 0.7, -0.2),
          ev(MOVES['lid_lock'][1], 'lock_click', 0.55, -0.2),
          ev(MOVES['front_home'][1], 'panel_click', 0.55, 0.2, pitch=2 ** (-3 / 12)),
          ev(MOVES['end_home'][1], 'panel_click', 0.55, 0.5, pitch=2 ** (-5 / 12)),
          ev(MOVES['end_back'][0] + 1, 'panel_slide', 0.4, 0.5), ev(MOVES['front_right'][0] + 1, 'panel_slide', 0.4, 0.2),
          ev(MOVES['front_home'][0] + 1, 'panel_slide', 0.4, 0.2), ev(MOVES['end_home'][0] + 1, 'panel_slide', 0.4, 0.5)]
events = [e for e in events if 1 <= e['frame'] <= F]

# ---------------- light & camera ----------------
L.rig_window_bounce(c, window_energy=150.0, window_size=(1.1, 0.55), window_loc=(-0.83, 1.56, 0.55), mullions=False,
                    kelvin_key=4800, exposure=0.55, target=(0, 0, H / 2))
for _n in ('Bounce_Card',):
    if _n in bpy.data.objects: bpy.data.objects[_n].visible_shadow = False      # its shadow drew a hard line across the desk
L._area('Fill_Front', 3.2, 0.45, L.kelvin(5600), (-0.40, -0.25, 0.20), (0.0, 0.0, H / 2), size_y=0.12)   # from the camera side: lifts the near end and front panels
L._area('Key_Soft_Top', 2.6, 0.30, L.kelvin(5200), (-0.16, -0.09, 0.50), (-0.02, 0.0, T), size_y=0.20)   # reaches into the open compartment
bpy.data.objects['Key_Soft_Top'].visible_glossy = False
L._area('Rim_Warm', 2.0, 0.25, (1.0, 0.80, 0.62), (0.30, 0.40, 0.25), (0, 0, H / 2), size_y=0.10)
bpy.data.lights['Rim_Warm'].spread = __import__('math').radians(60)       # its hemisphere edge drew a line across the desk; a narrow spread fades it out
L.camera(c, target=(0.030, 0.0, H * 0.40), az_deg=-152, el_deg=46, dist=0.40, lens=75, fstop=14.0)
bpy.data.objects['Focus'].location = (-0.01, 0.0, H * 0.5)

L.finish(c, events, {'loop_max_error': err, 'motion': 'keyed sliding panels and lid'})
