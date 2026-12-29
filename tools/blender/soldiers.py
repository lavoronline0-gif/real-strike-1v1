# Soldati Rocketbox: pulizia ossa facciali, atlante unico, export GLB; braccia in prima persona suddivise.
import bpy, sys, math, os, glob, numpy as np
from mathutils import Matrix, Vector as V
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bakelib
S = {'m1': 'Military_Male_01', 'm3': 'Military_Male_03', 'm4': 'Military_Male_04', 'f1': 'Military_Female_01', 'f2': 'Military_Female_02'}
OUT = '/opt/build/chr/'; key = sys.argv[1]; name = S[key]; D = '/opt/assets-src/rb/models/' + name + '/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=D + name + '.fbx')
sc = bpy.context.scene; arm = next(o for o in sc.objects if o.type == 'ARMATURE'); mesh = next(o for o in sc.objects if o.type == 'MESH')
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
# scala 1:1 in metri applicata a scheletro e mesh
bpy.context.view_layer.update(); arm.animation_data_clear(); 
for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# ossa del volto -> pesi alla testa
head = 'Bip01 Head'; face = [b.name for b in arm.data.bones if b.name.startswith('Bip01 ') and any(b.parent_recursive and p.name == head for p in b.parent_recursive)]
vg = mesh.vertex_groups; hi = vg[head].index if head in vg else vg.new(name=head).index; fi = {vg[n].index for n in face if n in vg}
for v in mesh.data.vertices:
    w = sum(g.weight for g in v.groups if g.group in fi)
    if w > 0: vg[hi].add([v.index], w, 'ADD')
for n in face:
    if n in vg: vg.remove(vg[n])
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for n in face:
    b = arm.data.edit_bones.get(n)
    if b: arm.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode='OBJECT'); print('BONES', len(arm.data.bones), 'face', len(face))
# --- atlante 2048: body(0,0,1024,1024) head(0,1024) helmet(1024,1024) equip(1024,0,1024,512) extra(1024,512,1024,512)
A = 2048; ats = {k: Image.new('RGB', (A, A), c) for k, c in (('color', (60, 60, 60)), ('normal', (128, 128, 255)), ('spec', (30, 30, 30)))}; slots = {}
for m in mesh.data.materials:
    b = m.name.split('.')[0]; t = b.split('_', 1)[1]; r = {'body': (0, 0, 1024, 1024), 'head': (0, 1024, 1024, 1024), 'helmet': (1024, 1024, 1024, 1024), 'equipment': (1024, 0, 1024, 512)}.get(t, (1024, 512, 1024, 512)); slots[m.name] = r
    for k, pat in (('color', '_color*.tga'), ('normal', '_normal.tga'), ('spec', '_specular.tga')):
        f = glob.glob(D + b + pat)
        if f: ats[k].paste(Image.open(f[0]).convert('RGB').resize(r[2:], Image.LANCZOS), r[:2])
uv = mesh.data.uv_layers[0]; uv.name = 'UVMap'
for p in mesh.data.polygons:
    r = slots[mesh.data.materials[p.material_index].name]
    for li in p.loop_indices: u, w = uv.data[li].uv; u, w = u % 1.0 if not 0 <= u <= 1 else u, w % 1.0 if not 0 <= w <= 1 else w; uv.data[li].uv = ((r[0] + u * r[2]) / A, 1 - (r[1] + (1 - w) * r[3]) / A)
spec = np.asarray(ats['spec'].convert('L'), np.float32) / 255; rough = np.clip(0.94 - spec * 0.85, 0.28, 0.95); nr = np.asarray(ats['normal'], np.uint8).copy(); nr[..., 2] = (rough * 255).astype(np.uint8)
ats['color'].save(f'{OUT}{key}_color.png'); Image.fromarray(nr).save(f'{OUT}{key}_nr.png'); print('ATLAS', {k: v for k, v in slots.items()})
mat = bpy.data.materials.new('soldier'); raw = {p.index: mesh.data.materials[p.material_index].name.split('_', 1)[1].split('.')[0] for p in mesh.data.polygons}
if key == 'm4':  # braccia in prima persona: parte della mesh pesata su braccio/avambraccio/mano, texture a piena risoluzione
    import bmesh
    am = mesh.copy(); am.data = mesh.data.copy(); am.name = 'arms'; bpy.context.collection.objects.link(am); gi = {g.index: g.name for g in am.vertex_groups}; ok = set()
    for v in am.data.vertices:
        d = sum(g.weight for g in v.groups if any(k in gi[g.group] for k in ('UpperArm', 'Forearm', 'Hand', 'Finger')))
        if d > 0.5: ok.add(v.index)
    keepf = {p.index for p in am.data.polygons if raw[p.index] == 'body' and all(v in ok for v in p.vertices)}
    bm = bmesh.new(); bm.from_mesh(am.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keepf], context='FACES')
    ul = bm.loops.layers.uv.active; us = [l[ul].uv.copy() for f in bm.faces for l in f.loops]; u0, u1 = min(u.x for u in us), max(u.x for u in us); w0, w1 = min(u.y for u in us), max(u.y for u in us); print('UVRANGE', u0, u1, w0, w1, 'faces', len(bm.faces))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(am.data); bm.free(); am.data.materials.clear(); am.data.materials.append(bpy.data.materials.new('arms'))
    # ritaglio dalla texture originale 2048
    bx = lambda s, k: Image.open(glob.glob(D + 'sm005_body' + k)[0]).convert('RGB')
    f = 2.0; x0, x1 = u0 * f, u1 * f; y0, y1 = 1 - (1 - w1) * f, 1 - (1 - w0) * f; y0, y1 = (1 - w1) * f, (1 - w0) * f; pad = 0.004; x0, x1, y0, y1 = max(0, x0 - pad), min(1, x1 + pad), max(0, y0 - pad), min(1, y1 + pad); px = [int(x0 * 2048), int(y0 * 2048), int(x1 * 2048), int(y1 * 2048)]; print('CROP', px)
    c = bx(0, '_color*.tga').crop(px); n = bx(0, '_normal.tga').crop(px); s = bx(0, '_specular.tga').convert('L').crop(px); T = (1536, int(1536 * c.size[1] / c.size[0]) // 4 * 4) if c.size[0] > 1536 else c.size; c.save(OUT + 'arms_color.png'); ro = np.clip(0.95 - np.asarray(s, np.float32) / 255 * 0.8, 0.35, 0.95); na = np.asarray(n, np.uint8).copy(); na[..., 2] = (ro * 255).astype(np.uint8); Image.fromarray(na).save(OUT + 'arms_nr.png'); print('ARMTEX', c.size)
    U = am.data.uv_layers[0]
    for l in U.data: u, w = l.uv; bu, bv = u * 2, (1 - w) * 2; l.uv = ((bu * 2048 - px[0]) / (px[2] - px[0]), 1 - (bv * 2048 - px[1]) / (px[3] - px[1]))
    am.modifiers.clear(); sd = am.modifiers.new('s', 'SUBSURF'); sd.levels = sd.render_levels = 1; sd.boundary_smooth = 'PRESERVE_CORNERS'; bpy.ops.object.select_all(action='DESELECT'); am.select_set(True); bpy.context.view_layer.objects.active = am; bpy.ops.object.modifier_apply(modifier='s'); md = am.modifiers.new('a', 'ARMATURE'); md.object = arm
    for p in am.data.polygons: p.use_smooth = True
    print('ARMTRIS', bakelib.tris(am))
mesh.data.materials.clear(); mesh.data.materials.append(mat)
for p in mesh.data.polygons: p.use_smooth = True
mesh.name = 'soldier'
def exp(path, objs):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='NONE', export_skins=True, export_animations=False, export_yup=True, export_def_bones=False, export_rest_position_armature=True, export_influence_nb=4)
exp(f'{OUT}{key}.glb', [arm, mesh])
if key == 'm4': exp(f'{OUT}arms.glb', [arm, am])
bpy.data.objects.remove(am) if key == 'm4' else None
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}{key}.blend'); print('OK', key, bakelib.tris(mesh), os.path.getsize(f'{OUT}{key}.glb') // 1024, 'KB', 'altezza', round(mesh.dimensions.z, 3))
