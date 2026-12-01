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
import math, json, os, sys, struct, pathlib, hashlib, urllib.request
import numpy as np
try:
    import bpy, bmesh
    from mathutils import Vector, Matrix, Euler
except ImportError:          # outside Blender: the pure-math T1 builders and loop helpers below stay usable (tests, planning)
    bpy = bmesh = Vector = Matrix = Euler = None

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


# =====================================================================================================
# V28: the five remaining named lighting rigs (atlas §20.1). blind-slat sun = rig_blind_sun, single spotlight = rig_theatre_spot.
# Energies are Cycles watts for a subject ~0.2-0.3 m across at ~0.3-0.6 m from the lights; start here, then expose for the hero.
# =====================================================================================================
def _spot(name, energy, loc, target, cone_deg, blend=0.3, radius=0.02, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'SPOT'); d.energy = energy; d.spot_size = math.radians(cone_deg)
    d.spot_blend = blend; d.shadow_soft_size = radius; d.color = color
    o = link(name, d); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def kelvin(k):
    """Approximate linear RGB tint for a colour temperature (1000-12000 K), normalised to max 1."""
    t = k / 100.0
    r = 255 if t <= 66 else 329.698727446 * (t - 60) ** -0.1332047592
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * (t - 60) ** -0.0755148492
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307)
    rgb = [max(0.0, min(255.0, v)) / 255.0 for v in (r, g, b)]
    lin = [(v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    m = max(lin); return tuple(v / m for v in lin)

def rig_leaf_dapple(c, azim_deg=135, elev_deg=35, sun_energy=9.0, leaves=90, gobo_dist=0.35, gobo_size=0.55, seed=7,
                    fill=0.5, exposure=-0.4, target=(0, 0, 0), sway_cycles=0, sway_deg=1.5):
    """Sun (angle 0.6 deg, 5000 K) through an out-of-shot plane of leaf cut-outs: organic dapple on the set.
    sway_cycles must be an INTEGER number of full sways per loop (0 = still) or the loop breaks."""
    c.scene.view_settings.exposure = exposure
    world((0.010, 0.011, 0.012))
    elev, azim = math.radians(elev_deg), math.radians(azim_deg)
    d = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev))).normalized()
    sd = bpy.data.lights.new('Key_Sun_Dapple', 'SUN'); sd.energy = sun_energy; sd.angle = math.radians(0.6); sd.color = kelvin(5000)
    sun = link('Key_Sun_Dapple', sd); sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    leaf_m = mat_simple('Shadow_Leaf', '#20261A', 0.6)
    gobo = empty('Leaf_Gobo'); gobo.location = Vector(target) + d * gobo_dist
    gobo.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    import random; rnd = random.Random(seed)
    for i in range(leaves):
        lw, ll = rnd.uniform(0.018, 0.032), rnd.uniform(0.04, 0.07)
        lf = box(f'Shadow_Leaf_{i}', ll, lw, 0.0008, leaf_m)
        lf.parent = gobo; lf.location = (rnd.uniform(-1, 1) * gobo_size / 2, rnd.uniform(-1, 1) * gobo_size / 2, rnd.uniform(-0.02, 0.02))
        lf.rotation_euler = (0, 0, rnd.uniform(0, math.pi)); lf.visible_camera = False; lf.visible_glossy = False
    if sway_cycles:
        bake_transform(gobo, lambda f: (None, (gobo.rotation_euler[0], gobo.rotation_euler[1],
                       gobo.rotation_euler[2] + math.radians(sway_deg) * math.sin(2 * math.pi * sway_cycles * (f - 1) / c.frames)), None),
                       1, c.frames + 1)
    _area('Fill_Sky', fill, 0.8, kelvin(7500), (-0.3, -0.5, 0.5), target, size_y=0.5)
    return sun

def rig_softbox_strip(c, key_energy=28.0, key_size=(0.6, 0.45), key_loc=(-0.35, -0.25, 0.45), strip_energy=25.0,
                      strip_size=(0.5, 0.035), strip_loc=(0.25, -0.30, 0.30), kelvin_key=5600, exposure=-0.3, target=(0, 0, 0)):
    """Large soft key + a thin rectangular area light placed where mirror steel / liquid metal REFLECTS it toward camera.
    The strip must be visible in reflections (check a still); otherwise the metal reads flat."""
    c.scene.view_settings.exposure = exposure
    world((0.006, 0.006, 0.007))
    k = _area('Key_Softbox', key_energy, key_size[0], kelvin(kelvin_key), key_loc, target, size_y=key_size[1])
    s = _area('Strip_Reflection', strip_energy, strip_size[0], kelvin(6500), strip_loc, target, size_y=strip_size[1])
    try: s.visible_glossy = True
    except Exception: pass
    _area('Fill_Neg', 0.0, 0.1, (1, 1, 1), (0.4, 0.4, 0.3), target)
    return k

def rig_window_bounce(c, window_energy=55.0, window_size=(0.7, 0.9), window_loc=(-0.55, 0.10, 0.45), mullions=True,
                      bounce_size=(0.35, 0.45), kelvin_key=5200, exposure=-0.35, target=(0, 0, 0)):
    """Window light: big area light behind a window-frame gobo (cross mullions), white bounce card opposite.
    Keep key:fill about 3:1 (measure on the hero) so it never looks clinical."""
    c.scene.view_settings.exposure = exposure
    world((0.010, 0.010, 0.011))
    k = _area('Key_Window', window_energy, window_size[0], kelvin(kelvin_key), window_loc, target, size_y=window_size[1])
    if mullions:
        frame_m = mat_simple('Shadow_Mullion', '#151515', 0.6)
        mid = Vector(window_loc) * 0.55 + Vector(target) * 0.45
        rot = (Vector(target) - Vector(window_loc)).to_track_quat('-Z', 'Y').to_euler()
        for i, (sx, sy) in enumerate(((0.025, window_size[1]), (window_size[0], 0.025))):
            m = box(f'Shadow_Mullion_{i}', sx, sy, 0.004, frame_m); m.location = mid; m.rotation_euler = rot
            m.visible_camera = False; m.visible_glossy = False
    card = box('Bounce_Card', bounce_size[0], 0.004, bounce_size[1], mat_simple('Bounce_White', '#EDEAE4', 0.9))
    card.location = (-window_loc[0] * 0.6, -window_loc[1] * 0.6 - 0.05, 0.12)
    card.rotation_euler = (0, 0, math.atan2(window_loc[1], window_loc[0])); card.visible_camera = False
    return k

def rig_gallery_spot(c, energy=45.0, cone_deg=24, elev_deg=55, spread_deg=70, kelvin_key=3500, exposure=-0.3,
                     target=(0, 0, 0), dist=0.65, plinth_hot_guard=True):
    """Two narrow spots crossing on the subject from high left and high right (museum look) + faint far bounce.
    Watch for hot spots on polished tops: raise roughness locally or lower one spot by 30%."""
    c.scene.view_settings.exposure = exposure
    world((0.004, 0.004, 0.0045))
    out = []
    for side in (-1, 1):
        az = math.radians(-90 + side * spread_deg / 2); el = math.radians(elev_deg)
        loc = Vector(target) + dist * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az) + 0.15, math.sin(el)))
        out.append(_spot(f'Gallery_Spot_{"L" if side < 0 else "R"}', energy * (0.7 if (plinth_hot_guard and side > 0) else 1.0),
                         loc, target, cone_deg, 0.25, 0.015, kelvin(kelvin_key)))
    _area('Far_Bounce', 0.4, 1.0, kelvin(4500), (0, 0.9, 0.4), target)
    return out

def rig_rim_backlight(c, rim_energy=35.0, rim_size=0.18, spread_deg=110, rim_elev_deg=20, fill_energy=1.2,
                      kelvin_rim=3800, exposure=-0.2, target=(0, 0, 0), dist=0.45):
    """Two strong rims behind the subject (glass, honey, chains) + a weak frontal fill so the silhouette keeps detail."""
    c.scene.view_settings.exposure = exposure
    world((0.003, 0.003, 0.0035))
    out = []
    for side in (-1, 1):
        az = math.radians(90 + side * spread_deg / 2); el = math.radians(rim_elev_deg)
        loc = Vector(target) + dist * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
        out.append(_area(f'Rim_{"L" if side < 0 else "R"}', rim_energy, rim_size, kelvin(kelvin_rim), tuple(loc), target))
    _area('Fill_Front_Weak', fill_energy, 0.5, kelvin(5500), (0.05, -0.55, 0.30), target, size_y=0.3)
    return out

RIGS = {'blind-slat sun': 'rig_blind_sun', 'single spotlight': 'rig_theatre_spot', 'leaf dapple': 'rig_leaf_dapple',
        'softbox + shaped strip': 'rig_softbox_strip', 'window + bounce card': 'rig_window_bounce',
        'gallery spot': 'rig_gallery_spot', 'rim + backlight': 'rig_rim_backlight'}


# =====================================================================================================
# V28: loop helpers + cheapest T1 builders. Each has a PURE-MATH core (no bpy; unit-tested) and, where useful, a thin
# bpy wrapper. Convention: loop length N frames; frame f in 1..N; state(f = N+1) == state(f = 1) exactly.
# =====================================================================================================
def loop_phase(f, n):
    """0..1 phase of frame f in an N-frame loop (frame 1 -> 0, frame N+1 -> 0 again)."""
    return ((f - 1) % n) / float(n)

def max_loop_error(state_fn, n):
    """max |state(N+1) - state(1)| over a flat list of numbers. Use it in every build: assert it is ~0."""
    a, b = state_fn(1), state_fn(n + 1)
    return max(abs(x - y) for x, y in zip(a, b)) if a else 0.0

# ---- pendulum wave (format 10.1): N0+i full swings per loop -> realigns exactly at the loop point
def pendulum_wave_angles(f, n_frames, count=18, base_cycles=20, amp_deg=22.0):
    """Angle (deg) of each pendulum at frame f. Pendulum i makes base_cycles+i full swings per loop."""
    t = (f - 1) / float(n_frames)
    return [amp_deg * math.cos(2 * math.pi * (base_cycles + i) * t) for i in range(count)]

def pendulum_lengths(n_frames, fps, count=18, base_cycles=20, g=9.81):
    """Physical string length (m) for each period, so motion and length agree (T = 2*pi*sqrt(L/g))."""
    dur = n_frames / float(fps)
    return [g * (dur / (base_cycles + i) / (2 * math.pi)) ** 2 for i in range(count)]

# ---- polyrhythm arms (format 9.3): arm i turns k_i whole revolutions per loop; events where it crosses the light line
def polyrhythm_events(n_frames, cycles=(3, 4, 5, 6, 7), line_angle=0.0, kind='chime'):
    """Event list (frame, arm, type) whenever an arm passes line_angle. Integer cycles -> exact loop."""
    ev = []
    for i, k in enumerate(cycles):
        for j in range(k):
            fr = 1 + (j + (line_angle / (2 * math.pi)) % 1.0) * n_frames / k
            ev.append({'frame': round(fr, 3), 'arm': i, 'type': f'{kind}_{i}', 'intensity': 0.6 + 0.08 * i})
    return sorted(ev, key=lambda e: e['frame'])

def polyrhythm_angle(f, n_frames, k):
    return 2 * math.pi * k * (f - 1) / float(n_frames)

# ---- marble on a path with energy-correct speed (formats 6.1, 13.x): rolling solid sphere, v = sqrt(10/7 g dh)
def polyline_lengths(pts):
    s = [0.0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + math.dist(a, b))
    return s

def marble_path_positions(pts, n_frames, fps, v0=0.15, g=9.81, rolling=True, lift_frames=0):
    """Positions along a polyline (metres) using energy conservation for speed (with an optional lift section at
    the end that carries the marble back to the start at constant speed: conveyor loop). Returns (positions, spin_rad).
    `scale` = physical descent time / time available for descent. Keep it within 0.9-1.1 by changing the track length,
    drop height or lift_frames: never time-warp gravity by more than 10 % (it reads floaty or frantic)."""
    s = polyline_lengths(pts); total = s[-1]; z0 = pts[0][2]
    k = 10.0 / 7.0 if rolling else 2.0                      # v^2 = v0^2 + k*g*dh (rolling solid sphere: 10/7)
    def speed(z):
        return math.sqrt(max(v0 * v0 + k * g * (z0 - z), 1e-8))
    # integrate time along the path
    ts = [0.0]
    for i in range(1, len(pts)):
        za, zb = pts[i - 1][2], pts[i][2]
        va, vb = speed(za), speed(zb)
        ts.append(ts[-1] + (s[i] - s[i - 1]) / max(0.5 * (va + vb), 1e-6))
    descent_frames = n_frames - lift_frames
    scale = ts[-1] / (descent_frames / float(fps))          # >1 means we must speed playback; report it
    out = []
    for f in range(1, n_frames + 2):
        fi = (f - 1) % n_frames
        if fi < descent_frames:
            t = fi / float(fps) * scale
            j = max(i for i in range(len(ts)) if ts[i] <= t) if t < ts[-1] else len(ts) - 2
            j = min(j, len(ts) - 2); u = (t - ts[j]) / max(ts[j + 1] - ts[j], 1e-9)
            p = [pts[j][a] + (pts[j + 1][a] - pts[j][a]) * u for a in range(3)]
        else:
            u = (fi - descent_frames) / float(lift_frames)
            p = [pts[-1][a] + (pts[0][a] - pts[-1][a]) * u for a in range(3)]
        out.append(tuple(p))
    return out, scale

# ---- extrusion press (formats 2.3, 15.3): profile extruded at constant speed, cut every `period` frames (conveyor loop)
def extrusion_lengths(f, n_frames, cuts=3, max_len=0.06):
    """Length of the currently extruding piece; resets to 0 at each cut. cuts must divide the loop evenly."""
    period = n_frames / float(cuts)
    return max_len * (((f - 1) % period) / period)

def extrusion_mesh(profile, length, rings=12):
    """Verts/faces for a straight extrusion of a closed 2D profile [(x, y), ...] along -Z by `length`."""
    n = len(profile); verts = []; faces = []
    for r in range(rings + 1):
        z = -length * r / rings
        verts += [(x, y, z) for x, y in profile]
    for r in range(rings):
        for i in range(n):
            a, b = r * n + i, r * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range(n - 1, -1, -1))); faces.append(tuple(rings * n + i for i in range(n)))
    return verts, faces

# ---- clay emboss via displacement (format 2.1): heightfield grid pressed by a stamp, then healed (reverse-state)
def stamp_depth_profile(f, n_frames, press=(0.10, 0.35), hold=0.15, heal=(0.60, 0.95), depth=0.004):
    """Stamp depth (m) over the loop: press in, hold, lift (imprint stays), heal back to flat by the loop point."""
    t = loop_phase(f, n_frames)
    def sm(a, b, x):
        x = min(max((x - a) / (b - a), 0.0), 1.0); return x * x * (3 - 2 * x)
    pressed = sm(press[0], press[1], t)
    healed = sm(heal[0], heal[1], t)
    return depth * pressed * (1.0 - healed)

def emboss_heights(grid_xy, stamp_fn, depth):
    """Height offsets for each (x, y): -depth * stamp_fn(x, y) with stamp_fn in 0..1 (1 = raised die feature)."""
    return [-depth * max(0.0, min(1.0, stamp_fn(x, y))) for x, y in grid_xy]

def rosette_stamp(x, y, petals=8, r0=0.02, width=0.0025):
    """Guilloche-like rosette die feature (0..1), an original motif: rings modulated by petals."""
    r = math.hypot(x, y); a = math.atan2(y, x)
    rr = r0 * (1 + 0.18 * math.cos(petals * a))
    return math.exp(-((r - rr) / width) ** 2) + 0.6 * math.exp(-((r - 0.55 * rr) / (0.8 * width)) ** 2)

# ---- pin field (format 2.6): pins follow a heightfield that moves through the field; periodic in the loop
def pin_field_heights(f, n_frames, xs, ys, shape_fn, travel=(-0.12, 0.12), lift=0.03):
    """Height of each pin at frame f while a hidden shape passes under the field along x and returns (periodic)."""
    t = loop_phase(f, n_frames)
    cx = travel[0] + (travel[1] - travel[0]) * (0.5 - 0.5 * math.cos(2 * math.pi * t))
    return [lift * max(0.0, min(1.0, shape_fn(x - cx, y))) for x in xs for y in ys]

# ---- precision fit (format 5.x): approach, doubt, exact seat, conveyor out; key-pose curve in metres
def precision_drop_z(f, n_frames, z_start=0.06, z_gate=0.012, z_seat=0.0, doubt=(0.25, 0.38), seat=(0.38, 0.55), exit_=(0.80, 1.0)):
    """Vertical position of the part: descends to just above the gate, hesitates (doubt), seats with ease-out, then
    leaves with the conveyor (z back to start by the loop point)."""
    t = loop_phase(f, n_frames)
    def sm(a, b, x):
        x = min(max((x - a) / (b - a), 0.0), 1.0); return x * x * (3 - 2 * x)
    if t < doubt[0]: return z_start + (z_gate - z_start) * sm(0, doubt[0], t)
    if t < seat[0]: return z_gate + 0.0008 * math.sin(2 * math.pi * 2 * (t - doubt[0]) / (doubt[1] - doubt[0]))
    if t < exit_[0]: return z_gate + (z_seat - z_gate) * sm(seat[0], seat[1], t)
    return z_seat + (z_start - z_seat) * sm(exit_[0], exit_[1], t)

# ---- thin bpy wrappers (Blender only) -----------------------------------------------------------------
def build_pendulum_wave(c, count=18, base_cycles=20, spacing=0.012, bob_r=0.0045, top_z=0.16, bob_mat=None, string_mat=None):
    """Pendulum wave on a bar: string length is shown at a fixed visual scale (true periods are in the motion);
    returns the pivot empties. Loop is exact by construction (integer cycles)."""
    bob_mat = bob_mat or mat_metal('Steel_Bob', '#C8CCD0', rough=(0.05, 0.10), aniso=0.0)
    string_mat = string_mat or mat_simple('String', '#D8D2C4', 0.7)
    pivots = []
    for i in range(count):
        L = 0.11 - 0.035 * i / max(count - 1, 1)
        pv = empty(f'Pivot_{i}'); pv.location = ((i - (count - 1) / 2) * spacing, 0, top_z)
        s = cyl(f'String_{i}', 0.0004, L, 8, string_mat); s.parent = pv; s.location = (0, 0, -L / 2)
        b = sphere(f'Bob_{i}', bob_r, bob_mat); b.parent = pv; b.location = (0, 0, -L)
        pivots.append(pv)
    def fn(i):
        return lambda f: (None, (math.radians(pendulum_wave_angles(f, c.frames, count, base_cycles)[i]), 0, 0), None)
    for i, pv in enumerate(pivots):
        bake_transform(pv, fn(i), 1, c.frames + 1)
    return pivots

def build_emboss_slab(c, size=(0.12, 0.12, 0.02), res=160, stamp_fn=rosette_stamp, depth=0.004, mat=None, name='Clay_Slab'):
    """Heightfield clay slab embossed by stamp_fn through a point cache (press -> hold -> lift -> heal). Returns the object."""
    sx, sy, sz = size
    xs = [-sx / 2 + sx * i / (res - 1) for i in range(res)]; ys = [-sy / 2 + sy * j / (res - 1) for j in range(res)]
    verts = [(x, y, sz / 2) for x in xs for y in ys]
    faces = [(i * res + j, (i + 1) * res + j, (i + 1) * res + j + 1, i * res + j + 1) for i in range(res - 1) for j in range(res - 1)]
    me = mesh_from_arrays(name, verts, faces); smooth_mesh(me)
    ob = link(name, me, mat)
    base = np.array(verts, dtype=np.float32)
    shape = np.array(emboss_heights([(x, y) for x, y, _ in verts], stamp_fn, 1.0), dtype=np.float32)
    frames = []
    for f in range(1, c.frames + 2):
        p = base.copy(); p[:, 2] += shape * stamp_depth_profile(f, c.frames, depth=depth) / 1.0
        frames.append(p)
    add_mesh_cache(c, ob, name, frames)
    sol = ob.modifiers.new('thickness', 'SOLIDIFY'); sol.thickness = sz; sol.offset = -1
    return ob


# =====================================================================================================
# Crafted brand mark (user rule 2026-11-30: "no cheap glowy text, make it fancy, engraved"). See organic-branding.md.
# Use this for every "satisfy.exe" mark: never emissive, floating, overlay or plaque text.
# =====================================================================================================
BRAND_FONTS = (  # refined faces available on the user's Windows PC first, then Linux fallbacks; Bfont only as a last resort
    r'C:\Windows\Fonts\constan.ttf', r'C:\Windows\Fonts\georgia.ttf', r'C:\Windows\Fonts\pala.ttf', r'C:\Windows\Fonts\bahnschrift.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf', '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',
    '/usr/share/fonts/dejavu/DejaVuSerif.ttf')

def brand_font(c=None):
    for p in BRAND_FONTS:
        if os.path.exists(p):
            try:
                f = bpy.data.fonts.load(p, check_existing=True)
                if c is not None: c.asset_log['brand_font'] = os.path.basename(p)
                return f
            except Exception:
                pass
    if c is not None: c.asset_log['brand_font'] = 'Bfont (no refined system font found)'
    return None

def brand_text(name, body, size, thickness, mat=None, font=None, tracking=0.04, bevel=0.0):
    """Mesh text centred on its origin, letters in local XY, `thickness` total along local Z (centred)."""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.extrude = thickness / 2
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.space_character = 1.0 + tracking
    if font is not None: cu.font = font
    if bevel: cu.bevel_depth = bevel; cu.bevel_resolution = 2
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    # font meshes come out with unwelded caps/sides (non-manifold): weld them, or an EXACT boolean cutter
    # deletes the target's whole surface (found 2026-11-30: the engraved walnut bat lost its top face)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(size, 0.001) * 1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return link(name, me, mat)

BRAND_STYLES = ('engraved', 'gilt', 'deboss', 'inlay', 'raised')

def engrave_brand(c, target, loc, rot, size=0.0035, depth=0.0003, style='engraved', fill_mat=None, body='satisfy.exe',
                  tracking=0.04, parent=None):
    """Cut/stamp/cast the brand into a real part.
    target: the object whose surface carries the mark (boolean DIFFERENCE, EXACT solver) - not used for 'raised'.
    loc, rot: world location ON the surface and Euler rotation whose local +Z is the surface's outward normal
              (letters read along local +X). size: cap-ish height in metres (2.5-5 mm typical). depth: cut depth.
    style: engraved (dark oxidised fill), gilt (gold-leaf fill), deboss (no fill: shadow carries it, for clay/leather),
           inlay (flush brass), raised (cast letters with bevelled edges, target's own material).
    Returns (cutter_or_letters, fill_or_None)."""
    assert style in BRAND_STYLES, style
    font = brand_font(c)
    Mx = Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()
    nrm = (Euler(rot).to_matrix() @ Vector((0, 0, 1))).normalized()
    if style == 'raised':
        mat = target.active_material if target is not None and target.active_material else fill_mat
        t = brand_text('Brand_Raised', body, size, depth, mat, font, tracking, bevel=depth * 0.25)
        t.matrix_world = Matrix.Translation(nrm * (depth / 2)) @ Mx
        if parent: t.parent = parent; t.matrix_parent_inverse = parent.matrix_world.inverted()
        return t, None
    cut = brand_text('Brand_Cutter', body, size, depth * 2, None, font, tracking, bevel=depth * 0.22)   # V-ish walls
    cut.matrix_world = Mx
    cut.hide_render = True; cut.hide_viewport = True; cut.display_type = 'WIRE'
    bo = target.modifiers.new('brand_engrave', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cut
    try:
        bo.solver = 'EXACT'
        bo.use_self = True; bo.use_hole_tolerant = True   # glyphs touch/overlap: without these EXACT deletes the surface
    except Exception: pass
    if parent: cut.parent = parent; cut.matrix_parent_inverse = parent.matrix_world.inverted()
    if style == 'deboss':
        return cut, None
    if fill_mat is None:
        fill_mat = {'engraved': lambda: mat_simple('Etch_Brand_Fill', '#1A140C', 0.5, metal=0.2),
                    'gilt': lambda: mat_metal('Etch_Brand_Gilt', '#D4AF5A', rough=(0.24, 0.34), aniso=0.0, recess_hex='#8A6A2A'),
                    'inlay': lambda: mat_metal('Etch_Brand_Inlay', BRASS, rough=(0.18, 0.26), aniso=0.0)}[style]()
    recess = {'engraved': 0.35, 'gilt': 0.15, 'inlay': 0.02}[style] * depth
    ft = max(depth - recess - depth * 0.05, depth * 0.3)
    fill = brand_text('Brand_Fill', body, size * 0.985, ft, fill_mat, font, tracking)
    fill.matrix_world = Matrix.Translation(-nrm * (recess + ft / 2)) @ Mx
    if parent: fill.parent = parent; fill.matrix_parent_inverse = parent.matrix_world.inverted()
    return cut, fill


# =====================================================================================================
# Colour-field set (2026-11-30 directive: "brown-on-brown" was rejected; the hero needs a real colour field behind it).
# A seamless curved sweep (floor -> cove -> wall) in one saturated, dark colour, with scanned plaster micro-texture,
# washed by a soft pool of light. The hero sits on its own plinth (stone / walnut) on the sweep. HDRI stays for
# reflections only (camera rays see the sweep). Added for the 2026-11-30 afternoon-v28 run; existing jobs don't use it.
# =====================================================================================================
def color_sweep(c, hexc='#1F5A63', y_wall=0.42, z_floor=0.0, width=2.2, height=1.2, radius=0.22, front=-0.9,
                asset='painted_plaster_wall', tex_scale=2.5, rough=0.82, wash=4.0, wash_loc=(0.0, -0.25, 0.55), segs=24, neutral=False):
    """Returns the sweep object. Floor runs from y=front to the cove, the wall rises at y=y_wall.
    neutral=True: the scanned plaster contributes luminance only (its own warm cast would pull cool hues toward olive)."""
    xs = (-width / 2, width / 2)
    prof = [(front, z_floor), (y_wall - radius, z_floor)]
    for i in range(1, segs + 1):
        a = (math.pi / 2) * i / segs
        prof.append((y_wall - radius + radius * math.sin(a), z_floor + radius - radius * math.cos(a)))
    prof.append((y_wall, z_floor + height))
    verts, faces = [], []
    for y, z in prof:
        verts += [(xs[0], y, z), (xs[1], y, z)]
    for i in range(len(prof) - 1):
        a = 2 * i; faces.append((a, a + 1, a + 3, a + 2))
    me = mesh_from_arrays('Sweep', verts, faces); smooth_mesh(me)
    sol = None
    m = mat_pbr(c, 'Sweep_Colour', asset, lambda: mat_simple('Sweep_Colour', hexc, rough, noise_scale=60, bump_s=0.15, var=0.12),
                scale=tex_scale, tint=hex_lin(hexc), normal=0.35, rough_mul=None)
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    if neutral:
        nt = m.node_tree
        imgs = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name != 'Non-Color']
        for im in imgs:
            for lk in list(im.outputs['Color'].links):
                bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(im.outputs['Color'], bw.inputs['Color'])
                rg = nt.nodes.new('ShaderNodeMapRange'); rg.inputs['From Min'].default_value = 0.2; rg.inputs['From Max'].default_value = 0.9
                rg.inputs['To Min'].default_value = 0.75; rg.inputs['To Max'].default_value = 1.1
                nt.links.new(bw.outputs['Val'], rg.inputs['Value']); nt.links.new(rg.outputs['Result'], lk.to_socket)
    if b.inputs['Roughness'].is_linked:
        nt = m.node_tree; src = b.inputs['Roughness'].links[0].from_socket
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough - 0.08; mr.inputs['To Max'].default_value = min(1.0, rough + 0.08)
        nt.links.new(src, mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    s = sock(b, 'Specular IOR Level', 'Specular')
    if s: s.default_value = 0.04 if neutral else 0.25          # neutral: no grey specular veil over the colour
    ob = link('Sweep', me, m)
    if wash:
        _area('Sweep_Wash', wash, 0.9, (1.0, 0.95, 0.9), wash_loc, (0.0, y_wall, z_floor + 0.12), size_y=0.6)
    return ob

def mat_marble_nero(name='Marble_Nero', base='#121315', vein='#5E5B56', scale=6.0, rough=(0.10, 0.18), seed=0.0, vein_w=0.004, cloud='#26282B'):
    """Polished Nero Marquina-style black marble, procedural (no tile seams): warped fine white veins, faint cloudy
    depth, polished roughness with slight breakup. Object coordinates (3-D, so no projection stretching)."""
    m, nt, b = nodes_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed, seed * 0.7, seed * 0.3)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    warp = nt.nodes.new('ShaderNodeTexNoise'); warp.inputs['Scale'].default_value = scale * 0.6; warp.inputs['Detail'].default_value = 8.0
    nt.links.new(mp.outputs['Vector'], warp.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'VECTOR'; mix.inputs['Factor'].default_value = 0.35
    nt.links.new(mp.outputs['Vector'], mix.inputs[4]); nt.links.new(warp.outputs['Color'], mix.inputs[5])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 2.2; wv.inputs['Detail'].default_value = 6.0
    wv.inputs['Detail Scale'].default_value = 1.5
    nt.links.new(mix.outputs[1], wv.inputs['Vector'])
    vr = nt.nodes.new('ShaderNodeValToRGB'); cr = vr.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (1, 1, 1, 1); cr.elements[1].position = vein_w; cr.elements[1].color = (0, 0, 0, 1)
    nt.links.new(wv.outputs['Fac'], vr.inputs['Fac'])
    cl = nt.nodes.new('ShaderNodeTexNoise'); cl.inputs['Scale'].default_value = scale * 1.5; cl.inputs['Detail'].default_value = 4.0
    nt.links.new(mp.outputs['Vector'], cl.inputs['Vector'])
    base_mix = mix_rgb(nt, 'MIX'); base_mix.inputs['A'].default_value = hex_lin(base); base_mix.inputs['B'].default_value = hex_lin(cloud)
    nt.links.new(cl.outputs['Fac'], base_mix.inputs['Factor'])
    vmix = mix_rgb(nt, 'MIX'); vmix.inputs['B'].default_value = hex_lin(vein)
    nt.links.new(base_mix.outputs['Result'], vmix.inputs['A']); nt.links.new(vr.outputs['Color'], vmix.inputs['Factor'])
    nt.links.new(vmix.outputs['Result'], b.inputs['Base Color'])
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = rough[0]; rm.inputs['To Max'].default_value = rough[1]
    nt.links.new(cl.outputs['Fac'], rm.inputs['Value']); nt.links.new(rm.outputs['Result'], b.inputs['Roughness'])
    return m


# =====================================================================================================
# Colour field backdrop (visual-appeal-rules: warm glossy hero on a flat, saturated cool field). Added for the
# 2026-11-30 evening run after GALTON/FLIPTILE/GIMBAL were rejected for brown-on-brown. Existing jobs don't use it.
# =====================================================================================================
def colour_field(c, hexc, cam_az_deg=-90, dist=0.55, width=2.0, height=1.4, z0=-0.03, curve_r=0.25, wash=4.0, rough=0.85):
    """Seamless curved cyclorama (floor sweeping up into a wall) in one saturated colour, placed behind the subject as
    seen from a camera at azimuth cam_az_deg. Keep it out of focus (DOF) so it reads as a calm colour field."""
    m = mat_simple('Field_' + hexc.strip('#'), hexc, rough, noise_scale=6, var=0.06)
    az = math.radians(cam_az_deg)
    back = Vector((-math.cos(az), -math.sin(az), 0))          # direction away from the camera
    side = Vector((-back.y, back.x, 0))
    verts, faces = [], []
    prof = []
    for k in range(9):                                          # floor -> quarter circle -> wall, along `back`
        a = math.pi / 2 * k / 8
        prof.append((dist + curve_r * math.sin(a), z0 + curve_r * (1 - math.cos(a))))
    prof = [(-0.4, z0)] + prof + [(dist + curve_r, z0 + height)]
    for (u, z) in prof:
        for s in (-width / 2, width / 2):
            p = back * u + side * s
            verts.append((p.x, p.y, z))
    for i in range(len(prof) - 1):
        a, b = 2 * i, 2 * i + 1
        faces.append((a, b, b + 2, a + 2))
    me = mesh_from_arrays('Colour_Field', verts, faces); smooth_mesh(me)
    ob = link('Colour_Field', me, m)
    tgt = back * (dist + curve_r) + Vector((0, 0, z0 + 0.25))
    _area('Field_Wash', wash, 0.9, (1.0, 0.97, 0.92), tuple(back * 0.05 + Vector((0, 0, 0.6))), tuple(tgt), size_y=0.6)
    return ob
