# Render di controllo: python shot.py out.png file.blend|glb texdir az el [zoom] [hdr]  (assegna <texdir>/<mat>_{color,normal,orm|rough,metal}.*)
import bpy, sys, math, os, glob
from mathutils import Vector as V
out, f, td, az, el = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]); Z = float(sys.argv[6]) if len(sys.argv) > 6 else 1; hdr = sys.argv[7] if len(sys.argv) > 7 else '/opt/assets-src/hdri/mono.hdr'
if f.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=f, load_ui=False, use_scripts=False)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f)
sc = bpy.context.scene; ONE = os.environ.get('SET'); hide = os.environ.get('HIDE', '').split(',')
def tex(nt, p, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p); t.image.colorspace_settings.name = cs; return t.outputs[0]
def mk(n):
    g = lambda s: (glob.glob(f'{td}/{n}_{s}.*') or [None])[0]
    if not g('color'): return None
    m = bpy.data.materials.new('PV_' + n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links; L.new(tex(nt, g('color'), 'sRGB'), b.inputs['Base Color'])
    if g('normal'): nm = nt.nodes.new('ShaderNodeNormalMap'); L.new(tex(nt, g('normal'), 'Non-Color'), nm.inputs[1]); L.new(nm.outputs[0], b.inputs['Normal'])
    if g('orm'): s = nt.nodes.new('ShaderNodeSeparateColor'); L.new(tex(nt, g('orm'), 'Non-Color'), s.inputs[0]); L.new(s.outputs[1], b.inputs['Roughness']); L.new(s.outputs[2], b.inputs['Metallic'])
    else:
        if g('rough'): L.new(tex(nt, g('rough'), 'Non-Color'), b.inputs['Roughness'])
        if g('metal'): L.new(tex(nt, g('metal'), 'Non-Color'), b.inputs['Metallic'])
    return m
cache = {}
for o in list(sc.objects):
    if o.type in ('LIGHT', 'CAMERA') or o.name in hide: bpy.data.objects.remove(o); continue
    if o.type == 'MESH':
        for i, m in enumerate(o.data.materials):
            n = ONE or m.name.split('.')[0]
            if n not in cache: cache[n] = mk(n)
            if cache[n]: o.data.materials[i] = cache[n]
bpy.context.view_layer.update(); pts = [o.matrix_world @ v.co for o in sc.objects if o.type == 'MESH' for v in list(o.data.vertices)[::7]]; mn = V([min(p[i] for p in pts) for i in range(3)]); mx = V([max(p[i] for p in pts) for i in range(3)]); c = (mn + mx) / 2; r = (mx - mn).length / 2
if os.environ.get('TGT'): c = V([float(x) for x in os.environ['TGT'].split(',')])
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground'); e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(hdr); nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(os.environ.get('EXP', '1'))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.lens = 60; W, H = int(os.environ.get('W', 900)), int(os.environ.get('H', 420)); a, b = math.radians(az), math.radians(el); d = V((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))); dist = r / math.tan(math.atan(18 / 60)) / Z; co.location = c + d * dist; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.clip_start = 0.01
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', 20)); sc.cycles.max_bounces = 4; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100; sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
