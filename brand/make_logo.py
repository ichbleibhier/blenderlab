"""satisfy.exe avatar: a lowercase 's' rising out of a chrome pin bed, raised pins turning gold (PINART-01 language).
    blender -b --factory-startup --python make_logo.py -- <out.png> [size] [samples]
Circle-safe composition (TikTok / YouTube crop avatars to a circle)."""
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(a[0] if a else 'logo.png'); SIZE = int(a[1]) if len(a) > 1 else 1024; SPP = int(a[2]) if len(a) > 2 else 96
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = SIZE; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.1
sc.render.film_transparent = False

# glyph mask: rasterise a bold 's' by ray casting onto its mesh
cu = bpy.data.curves.new('s', 'FONT'); cu.body = 's'; cu.size = 1.0; cu.offset = 0.0; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
to = bpy.data.objects.new('s', cu); sc.collection.objects.link(to)
dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(to.evaluated_get(dg))
bpy.data.objects.remove(to)
gl = bpy.data.objects.new('glyph', me); sc.collection.objects.link(gl)
xs = np.array([v.co.x for v in me.vertices]); ys = np.array([v.co.y for v in me.vertices])
cx, cy, span = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2, max(np.ptp(xs), np.ptp(ys))
GS = 1.30 / span
gl.scale = (GS,) * 3; gl.location = (-cx * GS, -cy * GS, 0)      # glyph fills most of the badge
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()

N, R = 96, 0.86                      # pin grid inside a circle of radius R (scene units)
pitch = 2 * R / (N - 1)
pts = []
for i in range(N):
    for j in range(N):
        x, y = -R + i * pitch, -R + j * pitch
        if x * x + y * y > R * R: continue
        hit = sc.ray_cast(dg, Vector((x, y, 5)), Vector((0, 0, -1)))[0]
        # soft edge: count neighbour hits for a rounded bevel profile
        h = 0.0
        if hit: h = 0.13

        ripple = 0.006 * math.sin(math.hypot(x, y) * 26)          # faint resting ripple: the bed feels alive
        pts.append((x, y, max(h, 0.0) + ripple + 0.01))
bpy.data.objects.remove(gl)

def mat(name, base, rough, metal=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = base; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m, m.node_tree, b
pin_m, nt, b = mat('pin', (0.8, 0.8, 0.8, 1), 0.09)
geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'], sep.inputs['Vector'])
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.03; mr.inputs['From Max'].default_value = 0.12
nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
ramp = nt.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
e[0].color = (0.60, 0.63, 0.67, 1); e[1].color = (1.0, 0.70, 0.20, 1); e[1].position = 0.80
nt.links.new(mr.outputs['Result'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])

# one pin: shaft + domed head (scene scale: bed radius 0.86)
pr = pitch * 0.36
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=pr * 0.42, radius2=pr * 0.42, depth=0.5)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.25 - pr * 0.3))
hd = bmesh.new(); bmesh.ops.create_uvsphere(hd, u_segments=20, v_segments=10, radius=pr)
bmesh.ops.scale(hd, vec=(1, 1, 0.6), verts=hd.verts); bmesh.ops.translate(hd, verts=hd.verts, vec=(0, 0, -pr * 0.6))
tmp = bpy.data.meshes.new('t'); hd.to_mesh(tmp); hd.free(); bm.from_mesh(tmp)
pme = bpy.data.meshes.new('pin'); bm.to_mesh(pme); bm.free(); pme.polygons.foreach_set('use_smooth', [True] * len(pme.polygons))
pin = bpy.data.objects.new('pin', pme); pme.materials.append(pin_m); sc.collection.objects.link(pin); pin.hide_render = True; pin.location = (9, 9, 9)
cme = bpy.data.meshes.new('cloud'); cme.from_pydata(pts, [], []); cloud = bpy.data.objects.new('cloud', cme); sc.collection.objects.link(cloud)
ng = bpy.data.node_groups.new('inst', 'GeometryNodeTree')
ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput'); oi = ng.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = pin
iop = ng.nodes.new('GeometryNodeInstanceOnPoints'); ng.links.new(gi.outputs[0], iop.inputs['Points']); ng.links.new(oi.outputs['Geometry'], iop.inputs['Instance'])
ng.links.new(iop.outputs['Instances'], go.inputs[0]); cloud.modifiers.new('i', 'NODES').node_group = ng

# black anodised plate with a thin brass bezel ring (reads as a coin/badge inside the circle crop)
plate_m, _, _ = mat('plate', (0.02, 0.022, 0.025, 1), 0.38, 0.6)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=128, radius1=R + 0.06, radius2=R + 0.06, depth=0.04)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.02)); pm = bpy.data.meshes.new('plate'); bm.to_mesh(pm); bm.free()
plate = bpy.data.objects.new('plate', pm); pm.materials.append(plate_m); sc.collection.objects.link(plate)
bpy.ops.mesh.primitive_torus_add(major_radius=R + 0.075, minor_radius=0.022, major_segments=160, minor_segments=16)
ring = bpy.context.active_object; ring_m, _, _ = mat('brass', (0.78, 0.6, 0.3, 1), 0.18); ring.data.materials.append(ring_m)
for p_ in ring.data.polygons: p_.use_smooth = True

# world: near-black warm, spot key + soft fill + rim
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.008, 0.008, 0.009, 1)
def light(kind, name, energy, loc, size=0.5, color=(1, 1, 1), spot=None):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size
    if spot: d.spot_size = math.radians(spot); d.spot_blend = 0.5; d.shadow_soft_size = 0.05
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('SPOT', 'key', 1100, (-3.0, 2.4, 2.4), color=(1.0, 0.88, 0.72), spot=34)
light('AREA', 'fill', 120, (2.5, -2.0, 2.2), size=2.0, color=(0.75, 0.85, 1.0))
light('AREA', 'rim', 260, (0.5, 3.0, 0.8), size=1.0, color=(1.0, 0.8, 0.55))

cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 85; cam_d.sensor_width = 36
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
el = math.radians(80); dist = 5.15
cam.location = (0, -dist * math.cos(el), dist * math.sin(el)); cam.rotation_euler = (Vector((0, 0.03, 0.04)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 5.6; cam_d.dof.focus_distance = dist
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('LOGO_OK', OUT, flush=True)
