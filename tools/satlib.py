"""satlib — shared, tested building blocks for satisfy.exe factory scenes (Blender 4.2 LTS .. 5.x).

Every job's build.py does:
    import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
    import satlib as L
    ctx = L.start(fps=30, frames=300)          # parses --out/--assets, resets scene, render defaults
    ... build ...
    L.finish(ctx, events)                      # writes events.json + assets.json, saves scene.blend, prints BUILD_OK
Units: metres in Blender. Keep all per-frame deformation in point caches (write_pc2 + add_mesh_cache) or
keyframes: no Python handlers or drivers (renders must work headless with --factory-startup).
"""
import bpy, bmesh, math, json, os, sys, struct, pathlib, hashlib, urllib.request
import numpy as np
from mathutils import Vector, Matrix

# ---------------- context ----------------
class Ctx:
    pass

def _arg(argv, name, default):
    return argv[argv.index(name) + 1] if name in argv else default

def start(fps=30, frames=300, seed=1729, exposure=0.0, res=(1080, 1920)):
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    c = Ctx()
    c.out = pathlib.Path(os.path.abspath(_arg(argv, '--out', 'scene.blend')))
    c.root = c.out.parent
    c.assets = pathlib.Path(os.path.abspath(_arg(argv, '--assets', str(c.root / 'assets'))))
    c.textures = _arg(argv, '--textures', 'auto')
    for d in (c.root, c.root / 'cache', c.assets):
        d.mkdir(parents=True, exist_ok=True)
    c.fps, c.frames = fps, frames
    c.asset_log = {}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    sc.render.fps = fps
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.cycles.seed = seed
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = exposure
    c.scene = sc
    return c

def finish(c, events, extra_assets=None, imperfections=True, skip=('Slat', 'Shadow', 'Etch', 'Burn')):
    if imperfections:
        for m in bpy.data.materials:
            if m.use_nodes and not any(s in m.name for s in skip):
                add_imperfections(m)
    events = sorted(events, key=lambda e: e['frame'])
    (c.root / 'events.json').write_text(json.dumps({'fps': c.fps, 'frames': c.frames, 'events': events}, indent=1))
    info = {'textures': c.asset_log, 'blender': bpy.app.version_string}
    if extra_assets:
        info.update(extra_assets)
    (c.root / 'assets.json').write_text(json.dumps(info, indent=1))
    c.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(c.out))
    print(f'BUILD_OK blender={bpy.app.version_string} out={c.out}')

# ---------------- maths ----------------
def hex_lin(h, a=1.0):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [a]

def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)

def ease_out(t, p=2.0):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** p

# ---------------- mesh / cache ----------------
def mesh_from_arrays(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    return me

def smooth_mesh(me):
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))

def get_points(me):
    a = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)

def set_points(me, pts_m):
    me.vertices.foreach_set('co', np.asarray(pts_m, np.float32).ravel()); me.update()

def add_attr(me, name, values, kind='FLOAT'):
    a = me.attributes.new(name, kind, 'POINT')
    a.data.foreach_set('value', np.asarray(values, np.float32))

def write_pc2(path, frames_pts_m):
    n = frames_pts_m[0].shape[0]
    with open(path, 'wb') as f:
        f.write(b'POINTCACHE2\0' + struct.pack('<iiffi', 1, n, 1.0, 1.0, len(frames_pts_m)))
        for p in frames_pts_m:
            f.write(np.asarray(p, '<f4').tobytes())

def add_mesh_cache(c, ob, name, frames_pts_m):
    """Bake per-frame vertex positions (list of (N,3) metres, frame 1..) into cache/<name>.pc2."""
    write_pc2(c.root / 'cache' / f'{name}.pc2', frames_pts_m)
    m = ob.modifiers.new('cache', 'MESH_CACHE'); m.cache_format = 'PC2'
    m.filepath = f'//cache/{name}.pc2'; m.frame_start = 1.0
    return m

# ---------------- objects ----------------
def link(name, data, mat=None, parent=None):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    if mat is not None and data is not None and hasattr(data, 'materials'): data.materials.append(mat)
    if parent: o.parent = parent
    return o

def empty(name, parent=None):
    return link(name, None, parent=parent)

def cyl(name, r, depth, verts=48, mat=None, r2=None, smooth=True):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth: smooth_mesh(me)
    return link(name, me, mat)

def box(name, sx, sy, sz, mat=None, bevel=0.0, segments=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(name, me, mat)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = segments; b.limit_method = 'ANGLE'
    return o

def sphere(name, r, mat=None, seg=48, rings=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); smooth_mesh(me)
    return link(name, me, mat)

def text(name, body, size, depth, mat, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = depth / 2
    cu.align_x = align; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    return link(name, me, mat)

def subsurf(o, render=1, view=0):
    m = o.modifiers.new('subsurf', 'SUBSURF'); m.levels = view; m.render_levels = render
    return m

def fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action: return []
    try:
        return list(ad.action.fcurves)
    except AttributeError:   # Blender 5 layered actions
        out = []
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out

def set_interp(o, kind='LINEAR'):
    for fc in fcurves(o):
        for kp in fc.keyframe_points: kp.interpolation = kind

def bake_transform(o, fn, f0, f1, interp='LINEAR'):
    """fn(frame) -> (location tuple | None, rotation_euler tuple | None, scale | None); keys every frame."""
    for f in range(f0, f1 + 1):
        loc, rot, scl = fn(f)
        if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
        if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
        if scl is not None: o.scale = scl; o.keyframe_insert('scale', frame=f)
    set_interp(o, interp)

def visibility(o, keys):
    """keys: list of (frame, visible)."""
    for f, v in keys:
        o.hide_render = not v; o.hide_viewport = not v
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    set_interp(o, 'CONSTANT')

# ---------------- materials ----------------
def nodes_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    return m, nt, b

def sock(b, *names):
    for n in names:
        if n in b.inputs: return b.inputs[n]
    return None

def noise(nt, scale, detail=6.0, coord='Object'):
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs[coord], nz.inputs['Vector'])
    return nz

def bump(nt, height, strength, distance):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = distance; nt.links.new(height, b.inputs['Height'])
    return b

def mix_rgb(nt, mode='MIX', fac=0.5):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    m.inputs['Factor'].default_value = fac
    return m

def mat_simple(name, hexc, rough, metal=0.0, noise_scale=None, bump_s=0.0, var=0.0, coat=0.0):
    m, nt, b = nodes_mat(name)
    b.inputs['Metallic'].default_value = metal
    if coat:
        s = sock(b, 'Coat Weight', 'Clearcoat')
        if s: s.default_value = coat
    if noise_scale:
        nz = noise(nt, noise_scale, 8.0)
        mx = mix_rgb(nt, 'MULTIPLY', var); mx.inputs['A'].default_value = hex_lin(hexc)
        nt.links.new(nz.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
        rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = max(0.0, rough - 0.06); rm.inputs['To Max'].default_value = rough + 0.06
        nt.links.new(nz.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
        if bump_s:
            bp = bump(nt, nz.outputs['Fac'], bump_s, 0.0004); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    else:
        b.inputs['Base Color'].default_value = hex_lin(hexc); b.inputs['Roughness'].default_value = rough
    return m

def mat_metal(name, hexc='#C9A45C', rough=(0.27, 0.36), aniso=0.5, recess_hex='#5A4422'):
    """Brushed metal with AO-darkened recesses (patina) and subtle roughness breakup."""
    m, nt, b = nodes_mat(name)
    base = hex_lin(hexc)
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.002; ao.inputs['Color'].default_value = base
    mx = mix_rgb(nt, 'MIX'); mx.inputs['B'].default_value = hex_lin(recess_hex)
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(ao.outputs['AO'], inv.inputs[1]); nt.links.new(inv.outputs[0], mx.inputs['Factor'])
    nt.links.new(ao.outputs['Color'], mx.inputs['A']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 1.0
    nz = noise(nt, 900.0, 2.0)
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = rough[0]; rm.inputs['To Max'].default_value = rough[1]
    nt.links.new(nz.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
    a = sock(b, 'Anisotropic')
    if a: a.default_value = aniso
    return m

BRASS, COPPER, STEEL, CHROME = '#C9A45C', '#B87333', '#B9BEC4', '#D8DCE0'

def mat_wood_proc(name='Walnut_Satin', dark='#3B2A1E', light='#5E4634', scale=60.0):
    m, nt, b = nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'; w.bands_direction = 'Z'
    w.inputs['Scale'].default_value = scale; w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = hex_lin(dark); r.color_ramp.elements[1].color = hex_lin(light)
    nt.links.new(w.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.44
    return m

def polyhaven(c, asset, res='2k'):
    """Download a CC0 Poly Haven texture set (md5-checked, cached in c.assets). Returns dict or None."""
    if c.textures == 'off':
        return None
    UA = {'User-Agent': 'satisfy-factory/1.0'}
    try:
        with urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{asset}', headers=UA), timeout=20) as r:
            files = json.load(r)
        out = {}
        for key, mapname in (('diff', 'Diffuse'), ('rough', 'Rough'), ('nor', 'nor_gl')):
            entry = files.get(mapname, {}).get(res, {}).get('jpg') or files.get(mapname, {}).get(res, {}).get('png')
            if not entry: continue
            dst = c.assets / f'{asset}_{key}_{res}.{entry["url"].rsplit(".", 1)[1]}'
            if not dst.exists():
                with urllib.request.urlopen(urllib.request.Request(entry['url'], headers=UA), timeout=90) as r:
                    data = r.read()
                if entry.get('md5') and hashlib.md5(data).hexdigest() != entry['md5']:
                    raise ValueError('md5 mismatch')
                tmp = dst.with_suffix('.part'); tmp.write_bytes(data); tmp.replace(dst)
            out[key] = str(dst)
        if 'diff' in out:
            c.asset_log[asset] = {'source': f'https://polyhaven.com/a/{asset}', 'license': 'CC0', 'files': [pathlib.Path(v).name for v in out.values()]}
            return out
    except Exception as e:
        print(f'[textures] Poly Haven {asset} unavailable ({e}); procedural fallback')
    c.asset_log[asset] = 'unavailable - procedural fallback used'
    return None

def mat_pbr(c, name, asset, fallback, scale=4.0, tint=None, normal=0.6, rough_mul=None):
    tex = polyhaven(c, asset)
    if not tex:
        return fallback()
    m, nt, b = nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(path, non_color):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True)
        n.projection = 'BOX'; n.projection_blend = 0.2        # every face gets its own projection: no side stretching
        if non_color: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    d = img(tex['diff'], False)
    if tint:
        mx = mix_rgb(nt, 'MULTIPLY', 1.0); mx.inputs['B'].default_value = tint
        nt.links.new(d.outputs['Color'], mx.inputs['A']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs['Color'], b.inputs['Base Color'])
    if 'rough' in tex:
        r = img(tex['rough'], True)
        if rough_mul:
            mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
            nt.links.new(r.outputs['Color'], mm.inputs[0]); nt.links.new(mm.outputs[0], b.inputs['Roughness'])
        else:
            nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
    if 'nor' in tex:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal
        nt.links.new(img(tex['nor'], True).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def set_board_and_table(c, board_size=(0.30, 0.20, 0.006), board_asset='smooth_concrete_floor', table_asset='beige_wall_001',
                        board_tint='#4A4E55', table_z=-0.006):
    """Honed dark work board on a warm limestone-like table (tested look from STRATA-01)."""
    slate = mat_pbr(c, 'Board', board_asset, lambda: mat_simple('Board', '#3A3F44', 0.6, noise_scale=90, bump_s=0.25, var=0.25),
                    scale=3.0, tint=hex_lin(board_tint))
    lime = mat_pbr(c, 'Table', table_asset, lambda: mat_simple('Table', '#B9AE9C', 0.72, noise_scale=40, bump_s=0.2, var=0.3), scale=2.0)
    table = box('Table', 1.6, 1.2, 0.04, lime); table.location = (0, 0.15, table_z - 0.02)
    board = None
    if board_size:
        board = box('Board', *board_size, slate, bevel=0.0012); board.location = (0.0, 0.0, table_z + board_size[2] / 2)
    return board, table

# ---------------- lighting rigs ----------------
def world(color=(0.012, 0.011, 0.010), strength=1.0):
    w = bpy.data.worlds.new('World'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (*color, 1); bg.inputs['Strength'].default_value = strength
    return w

def _area(name, energy, size, color, loc, target, size_y=None, hide_cam=True):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.color = color
    if size_y: d.shape = 'RECTANGLE'; d.size = size; d.size_y = size_y
    else: d.size = size
    o = link(name, d); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    try: o.visible_camera = not hide_cam
    except Exception: pass
    return o

def rig_blind_sun(c, azim_deg=148, elev_deg=13, sun_energy=14.0, slat_rot_deg=30, spacing=0.0125, slat_w=0.0062,
                  fill=0.35, rim=2.5, card=0.8, warm=(1.0, 0.86, 0.70), exposure=-0.55, target=(0, 0, 0)):
    """Tested STRATA-01 rig: low warm sun raking through blind slats (diagonal stripes), weak cool fill, warm rim.
    The sun is aimed with to_track_quat (hand-written Euler angles pointed it the wrong way once)."""
    c.scene.view_settings.exposure = exposure
    world()
    elev, azim = math.radians(elev_deg), math.radians(azim_deg)
    d = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev))).normalized()  # to sun
    sd = bpy.data.lights.new('Key_Sun', 'SUN'); sd.energy = sun_energy; sd.angle = math.radians(1.2); sd.color = warm
    sun = link('Key_Sun', sd); sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    steel = mat_simple('Slat_Black', '#1C1D1F', 0.5)
    h = d.cross(Vector((0, 0, 1))).normalized(); h = Matrix.Rotation(math.radians(slat_rot_deg), 3, d) @ h
    v = h.cross(d).normalized(); rot = Matrix((h, v, d)).transposed().to_4x4()
    p0 = Vector(target) + d * 0.45
    for i in range(-30, 31):
        s = box(f'Slat_{i}', 1.2, slat_w, 0.003, steel)
        s.matrix_world = Matrix.Translation(p0 + v * (i * spacing)) @ rot
        s.visible_camera = False; s.visible_glossy = False
    _area('Fill_Cool', fill, 0.6, (0.82, 0.88, 1.0), (0.25, -0.45, 0.45), target, size_y=0.4)
    _area('Rim_Warm', rim, 0.25, (1.0, 0.78, 0.55), (-0.30, 0.35, 0.20), target)
    _area('Reflection_Card', card, 0.5, (1, 1, 1), (0.05, -0.10, 0.42), target, size_y=0.12)
    return sun

def rig_theatre_spot(c, key_loc=(-0.25, 0.18, 0.55), energy=60.0, spot_deg=38, blend=0.35, warm=(1.0, 0.84, 0.66),
                     bounce=0.6, rim=4.0, exposure=-0.3, target=(0, 0, 0), dark_world=0.004):
    """Hard theatrical spot from high left-back with a soft warm bounce: dark falloff, sparkling metal."""
    c.scene.view_settings.exposure = exposure
    world((dark_world,) * 3)
    sd = bpy.data.lights.new('Key_Spot', 'SPOT'); sd.energy = energy; sd.spot_size = math.radians(spot_deg)
    sd.spot_blend = blend; sd.shadow_soft_size = 0.012; sd.color = warm
    k = link('Key_Spot', sd); k.location = key_loc
    k.rotation_euler = (Vector(target) - Vector(key_loc)).to_track_quat('-Z', 'Y').to_euler()
    _area('Bounce_Warm', bounce, 0.8, (1.0, 0.85, 0.7), (0.3, -0.5, 0.15), target, size_y=0.3)
    _area('Rim_Cool', rim, 0.15, (0.75, 0.85, 1.0), (0.05, 0.45, 0.18), target)
    return k

# ---------------- camera ----------------
def camera(c, target=(0, 0, 0.01), az_deg=-58, el_deg=41, dist=0.37, lens=70, fstop=11.0, shift_y=0.0):
    d = bpy.data.cameras.new('Camera'); d.lens = lens; d.sensor_fit = 'HORIZONTAL'; d.sensor_width = 36
    d.clip_start = 0.01; d.clip_end = 10; d.shift_y = shift_y
    d.dof.use_dof = True; d.dof.aperture_fstop = fstop
    cam = link('Camera', d); c.scene.camera = cam
    az, el = math.radians(az_deg), math.radians(el_deg)
    t = Vector(target)
    cam.location = t + dist * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    f = empty('Focus'); f.location = t; d.dof.focus_object = f
    return cam

def hdri(c, asset='brown_photostudio_02', strength=0.6, rot_deg=0.0, res='2k', background=None):
    """Poly Haven CC0 HDRI as world light (realistic reflections). Falls back to a dim warm world.
    background: optional (r,g,b) to show behind the scene instead of the HDRI (light still comes from the HDRI)."""
    w = world()
    path = None
    if c.textures != 'off':
        UA = {'User-Agent': 'satisfy-factory/1.0'}
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{asset}', headers=UA), timeout=20) as r:
                files = json.load(r)
            e = files['hdri'][res]['hdr']
            dst = c.assets / f'{asset}_{res}.hdr'
            if not dst.exists():
                with urllib.request.urlopen(urllib.request.Request(e['url'], headers=UA), timeout=120) as r:
                    data = r.read()
                if e.get('md5') and hashlib.md5(data).hexdigest() != e['md5']:
                    raise ValueError('md5 mismatch')
                tmp = dst.with_suffix('.part'); tmp.write_bytes(data); tmp.replace(dst)
            path = str(dst)
            c.asset_log[asset] = {'source': f'https://polyhaven.com/a/{asset}', 'license': 'CC0', 'files': [dst.name]}
        except Exception as ex:
            print(f'[hdri] {asset} unavailable ({ex}); dim world fallback')
            c.asset_log[asset] = 'unavailable - fallback world'
    if not path:
        return w
    nt = w.node_tree; bg = nt.nodes['Background']; out = nt.nodes['World Output']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot_deg))
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    if background is not None:
        lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
        bg2 = nt.nodes.new('ShaderNodeBackground'); bg2.inputs['Color'].default_value = (*background, 1)
        nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
        nt.links.new(bg.outputs['Background'], mix.inputs[1]); nt.links.new(bg2.outputs['Background'], mix.inputs[2])
        nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return w


def _src(nt, sock_):
    """Return the output socket feeding sock_, or a Value node output holding its constant."""
    if sock_.is_linked:
        return sock_.links[0].from_socket
    v = nt.nodes.new('ShaderNodeValue'); v.outputs[0].default_value = float(sock_.default_value) if not hasattr(sock_.default_value, '__len__') else 0.5
    return v.outputs[0]

def add_imperfections(m, smudge=0.10, dust=0.22, micro=0.035):
    """Real-world wear on any Principled material: fingerprint/handling smudges (roughness), fine dust specks
    (base colour), patchy micro roughness and micro-bump. Subtle by design: it breaks CG perfection, not the look."""
    nt = m.node_tree
    bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
    if not bs or m.get('imperfect'): return
    m['imperfect'] = 1
    tc = nt.nodes.new('ShaderNodeTexCoord')
    is_metal = bs[0].inputs['Metallic'].is_linked or bs[0].inputs['Metallic'].default_value > 0.5
    # smudges: large soft blobs (fingerprints / handling marks) -> roughness up
    sm = nt.nodes.new('ShaderNodeTexNoise'); sm.inputs['Scale'].default_value = 28.0; sm.inputs['Detail'].default_value = 3.0
    sm.inputs['Distortion'].default_value = 1.2; nt.links.new(tc.outputs['Object'], sm.inputs['Vector'])
    smr = nt.nodes.new('ShaderNodeMapRange'); smr.inputs['From Min'].default_value = 0.5; smr.inputs['From Max'].default_value = 0.75
    smr.inputs['To Min'].default_value = 0.0; smr.inputs['To Max'].default_value = smudge * (1.6 if is_metal else 0.8)
    nt.links.new(sm.outputs['Fac'], smr.inputs['Value'])
    # fine dust specks
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 900.0
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    vm = nt.nodes.new('ShaderNodeMapRange'); vm.inputs['From Min'].default_value = 0.0; vm.inputs['From Max'].default_value = 0.09
    vm.inputs['To Min'].default_value = dust; vm.inputs['To Max'].default_value = 0.0
    nt.links.new(vo.outputs['Distance'], vm.inputs['Value'])
    for b in bs:
        # roughness = original + smudge + dust
        r_in = b.inputs['Roughness']; src = _src(nt, r_in)
        a1 = nt.nodes.new('ShaderNodeMath'); a1.operation = 'ADD'; a1.use_clamp = True
        nt.links.new(src, a1.inputs[0]); nt.links.new(smr.outputs['Result'], a1.inputs[1])
        a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'ADD'; a2.use_clamp = True
        nt.links.new(a1.outputs[0], a2.inputs[0]); nt.links.new(vm.outputs['Result'], a2.inputs[1])
        nt.links.new(a2.outputs[0], r_in)
        # dust specks lighten base colour slightly
        bc = b.inputs['Base Color']
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'
        mx.inputs['B'].default_value = (0.62, 0.60, 0.57, 1)
        if bc.is_linked: nt.links.new(bc.links[0].from_socket, mx.inputs['A'])
        else: mx.inputs['A'].default_value = bc.default_value
        nt.links.new(vm.outputs['Result'], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], bc)
        # micro bump (only where no normal map/bump is already wired)
        if not b.inputs['Normal'].is_linked:
            mn = nt.nodes.new('ShaderNodeTexNoise'); mn.inputs['Scale'].default_value = 1800.0; mn.inputs['Detail'].default_value = 6.0
            nt.links.new(tc.outputs['Object'], mn.inputs['Vector'])
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = micro; bp.inputs['Distance'].default_value = 0.0002
            nt.links.new(mn.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

def photo_set(c, bench_asset='oak_wood_planks', backdrop_asset='beige_wall_001', bench_z=0.006, cam_az_deg=-40,
              backdrop_dist=0.45, hdri_asset='brown_photostudio_02', hdri_strength=0.25):
    """Beautiful-by-default photographic set (lesson from PLANE-01): real oak-plank workbench (scanned, box-projected),
    warm plaster backdrop facing the camera and washed with warm light (no black void), soft HDRI for natural
    reflections. Every new job should start from this, then add its own key rig (e.g. rig_blind_sun)."""
    bench = box('Workbench', 1.6, 1.2, 0.04, mat_pbr(c, 'Oak_Workbench', bench_asset,
                lambda: mat_wood_proc('Oak_Workbench', '#7A5E43', '#A07E5C', 40), scale=1.6), bevel=0.002)
    bench.location = (0, 0.15, bench_z - 0.02)
    az = math.radians(cam_az_deg)
    back = Vector((-math.cos(az), -math.sin(az), 0)) * backdrop_dist
    wall = box('Backdrop', 0.02, 1.8, 1.2, mat_pbr(c, 'Backdrop', backdrop_asset,
               lambda: mat_simple('Backdrop', '#6A5C50', 0.8), scale=1.5, tint=hex_lin('#7A6A5C')))
    wall.location = (back.x, back.y, 0.3); wall.rotation_euler = (0, 0, az)
    _area('Backdrop_Wash', 6.0, 0.5, (1.0, 0.86, 0.70), (0.05, -0.15, 0.30), (back.x, back.y, 0.18), size_y=0.3)
    hdri(c, hdri_asset, strength=hdri_strength, rot_deg=60, background=(0.012, 0.011, 0.010))
    return bench, wall

PHOTO_CAMERA = dict(lens=75, fstop=6.3)      # photographic defaults: mild telephoto, real depth of field
