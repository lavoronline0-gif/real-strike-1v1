# Anteprima di oggetti di scena (Cycles): propview.py out.png WxH "ex,ey,ez" "tx,ty,tz" fov key[:x,y,z,yaw[,r,g,b]] ...
import bpy, numpy as np, json, sys, math
from mathutils import Vector as V
out, size, eye, tgt, fov, *items = sys.argv[1:]; w, h = map(int, size.split('x')); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
L_ = bpy.data.lights.new('s', 'SUN'); L_.energy = 4; O_ = bpy.data.objects.new('s', L_); O_.rotation_euler = (.9, .2, .5); sc.collection.objects.link(O_)
b = lambda x, y, z: (x, -z, y); C = {}
def mat(m, tint):
    k = (m['name'], m['c'], tint)
    if k in C: return C[k]
    q = bpy.data.materials.new(m['name']); q.use_nodes = True; nt = q.node_tree; p = nt.nodes['Principled BSDF']; I = lambda f, nc: (lambda n: (setattr(n, 'image', bpy.data.images.load(f, check_existing=True)), m.get('mask') and setattr(n.image, 'alpha_mode', 'CHANNEL_PACKED'), nc and setattr(n.image.colorspace_settings, 'name', 'Non-Color'), n)[-1])(nt.nodes.new('ShaderNodeTexImage'))
    if m['c']:
        t = I(m['c'], 0); x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.inputs[7].default_value = (*tint, 1); nt.links.new(t.outputs[0], x.inputs[6]); nt.links.new(x.outputs[2], p.inputs['Base Color']); m['alpha'] and nt.links.new(t.outputs[1], p.inputs['Alpha'])
    else: p.inputs['Base Color'].default_value = (*m['col'], 1)
    if m['rm']: t = I(m['rm'], 1); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], p.inputs['Roughness']); nt.links.new(s.outputs[2], p.inputs['Metallic'])
    if m['n']: t = I(m['n'], 1); s = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], s.inputs[1]); nt.links.new(s.outputs[0], p.inputs['Normal'])
    C[k] = q; return q
for it in items:
    key, _, a = it.partition(':'); a = [float(x) for x in a.split(',')] if a else []; a += [0] * (4 - len(a)); tint = tuple(a[4:7]) if len(a) > 6 else (1, 1, 1); z = np.load(f'/opt/build/props/{key}.npz'); P, N, U, I, M = (z[k] for k in ('P', 'N', 'UV', 'I', 'M')); ms = json.loads(str(z['mats'])); c, s = math.cos(a[3]), math.sin(a[3]); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); P = P @ R.T + a[:3]; N = N @ R.T
    me = bpy.data.meshes.new(key); me.from_pydata([b(*p) for p in P.tolist()], [], I.tolist()); uv = me.uv_layers.new().data; L = np.array([l.vertex_index for l in me.loops]); uv.foreach_set('uv', np.column_stack([U[L, 0], 1 - U[L, 1]]).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); [me.materials.append(mat(m, tint)) for m in ms]; me.polygons.foreach_set('material_index', M.astype(np.int32)); me.normals_split_custom_set([b(*n) for n in N[L].tolist()]); o = bpy.data.objects.new(key, me); sc.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.data.materials.new('g'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .12, .12, 1); g.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .5; bpy.context.active_object.data.materials.append(g)
im = np.load('/opt/assets-src/hdri/kloofendal_48d_partly_cloudy_puresky.npy')[::4, ::4]; im = np.minimum(im, 60); e = bpy.data.images.new('sky', im.shape[1], im.shape[0], float_buffer=True, alpha=False); e.colorspace_settings.name = 'Non-Color'; e.pixels.foreach_set(np.dstack([im[::-1], np.ones(im.shape[:2])]).astype(np.float32).ravel()); e.pack(); wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = e; nt.links.new(t.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 1.6
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.angle = math.radians(float(fov)); E, T = V(b(*map(float, eye.split(',')))), V(b(*map(float, tgt.split(',')))); cam.location = E; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (T - E).to_track_quat('-Z', 'Y'); sc.collection.objects.link(cam); sc.camera = cam; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
