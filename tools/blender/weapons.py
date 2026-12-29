# Prepara le armi: orientamento (+Y avanti in Blender = -Z in three.js), scala in metri, parti separate, AO, export GLB.
# uso: python weapons.py <arma> [side]   (side = render ortografico di controllo con griglia 5 cm)
import bpy, sys, math, os, numpy as np
from mathutils import Matrix, Vector as V
A = '/opt/assets-src/'; OUT = '/opt/build/wpn/'
which = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else 'export'

def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def imp(p):
    if p.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=p, load_ui=False, use_scripts=False)
    elif p.endswith(('.glb', '.gltf')): bpy.ops.import_scene.gltf(filepath=p)
    else: bpy.ops.import_scene.fbx(filepath=p)
def meshes(): return [o for o in bpy.context.scene.objects if o.type == 'MESH']
def bake_xform(M):  # applica la trasformazione globale ai vertici, senza gerarchie
    bpy.context.view_layer.update(); ms = meshes(); W = {o: M @ o.matrix_world.copy() for o in ms}
    for o in ms: o.parent = None
    for o in ms:
        if o.data.users > 1: o.data = o.data.copy()
        o.modifiers.clear() if not len(o.modifiers) else None
        o.data.transform(W[o]); o.matrix_world = Matrix.Identity(4)
        if W[o].determinant() < 0: o.data.flip_normals()
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = objs[0]; o.name = name; o.data.name = name; return o
def pivot(o, p): p = V(p); o.data.transform(Matrix.Translation(-p)); o.location = p
def by(*names): return [o for o in meshes() if o.name in names]
def rm(*names):
    for o in list(meshes()):
        if o.name in names: bpy.data.objects.remove(o)
def onemat(name):
    m = bpy.data.materials.new(name)
    for o in meshes(): o.data.materials.clear(); o.data.materials.append(m)
def bbox(objs):
    bpy.context.view_layer.update(); c = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]; return V([min(v[i] for v in c) for i in range(3)]), V([max(v[i] for v in c) for i in range(3)])
def split_x(o, test, name):  # separa le facce che soddisfano test(centro) in un nuovo oggetto
    import bmesh
    n = o.copy(); n.data = o.data.copy(); bpy.context.collection.objects.link(n); n.name = name
    for ob, keep in ((o, False), (n, True)):
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if bool(test(f.calc_center_median())) != keep], context='FACES'); bm.to_mesh(ob.data); bm.free()
    return n
RZ90 = Matrix.Rotation(math.pi / 2, 4, 'Z')

def pivots(d):
    for n, p in d.items():
        for o in by(n): pivot(o, p)
def m4a1():
    reset(); imp(A + 'm/m4a1-assault-rifle/m4a1_0/M4A1/M4A1.fbx'); bake_xform(Matrix.Translation(V((0.0005, 0.075, 0.075))))
    onemat('m4a1'); join(by('Base', 'Barrel', 'Stock', 'Sight', 'Sight_2', 'Switch1', 'Switch2', 'Firemode_Selector', 'Ejector_Lid'), 'body')
    for a, b in (('Magazine', 'mag'), ('Charging_Handle', 'charge'), ('Trigger', 'trigger'), ('Ejector_2', 'bolt')): by(a)[0].name = b
    pivots({'mag': (0, 0.125, 0.045), 'charge': (0, -0.030, 0.117), 'trigger': (0, 0.055, 0.045), 'bolt': (0.006, 0.116, 0.099)})
def ak47():
    reset(); imp(A + 'm/ak/ak_0/GLTF/AK.gltf'); rm('Magazine', 'Bullet', 'BulletBox', 'BulletFired'); bake_xform(Matrix.Translation(V((0, 0, 0))) @ RZ90)
    by('Magazine.001')[0].name = 'mag'; by('Bolt')[0].name = 'bolt'; by('Trigger')[0].name = 'trigger'; join(by('AK', 'Lock'), 'body'); pivots({'mag': (0, 0.262, 0.070), 'trigger': (0, 0.055, 0.062), 'bolt': (0, 0.200, 0.113)})
def sr762():
    reset(); imp(sorted(__import__('glob').glob(A + 'm/bolt_action_rifle_7_62/2k/*.gltf'))[0]); bake_xform(Matrix.Translation(V((0, 0.345, 0))) @ RZ90); P = 'bolt_action_rifle_7_62'
    rm(P + '_bullet_54mm'); by(P + '_bolt_a')[0].name = 'bolt'; by(P + '_bolt_b')[0].name = 'boltb'; by(P + '_trigger')[0].name = 'trigger'; join(by(P, P + '_wrap'), 'body'); by(P + '_scope')[0].name = 'scope'; pivots({'bolt': (0, 0.131, 0.051), 'boltb': (0, 0.131, 0.051), 'trigger': (0, 0.055, 0.002)})
def p9():
    reset(); imp(sorted(__import__('glob').glob(A + 'm/service_pistol/2k/*.gltf'))[0]); P = 'service_pistol_'; keep = {P + 'pistol_a': 'body', P + 'slide_a': 'slide', P + 'hammer_a': 'hammer', P + 'trigger_a': 'trigger', P + 'magazine_loaded': 'mag'}
    rm(*[o.name for o in meshes() if o.name not in keep]); bake_xform(RZ90)
    for a, b in keep.items(): by(a)[0].name = b
    by('mag')[0].data.transform(Matrix.Translation(V((0, 0.0995, 0)))); pivots({'hammer': (0, -0.029, 0.049), 'trigger': (0, 0.051, 0.036), 'mag': (0, 0, 0.05)})
def m1911():
    reset(); imp(A + 'm/pistol-5/pistol_godotfiles_1/Pistol/GLTF/Pistol.gltf'); rm('Pistol_Magazine'); bake_xform(RZ90); P = 'Pistol_'
    sl = by(P + 'Slide')[0]; top = sorted([v.co for v in sl.data.vertices], key=lambda c: c.y); a = math.radians(30.75)
    R = Matrix.Rotation(a, 4, 'X')
    for o in meshes(): o.data.transform(R)
    g = bbox(by(P + 'Trigger')); T = Matrix.Translation(V((0, 0.052 - (g[0].y + g[1].y) / 2, 0.028 - (g[0].z + g[1].z) / 2)))
    for o in meshes(): o.data.transform(T)
    by(P + 'Frame')[0].name = 'body'; join(by(P + 'Slide', P + 'Slide4'), 'slide'); by(P + 'Barrel')[0].name = 'barrel'; by(P + 'Hammer')[0].name = 'hammer'; by(P + 'Magazine.001')[0].name = 'mag'; by(P + 'Trigger')[0].name = 'trigger'
    h = bbox(by('hammer')); pivots({'hammer': (0, (h[0].y + h[1].y) / 2 + 0.004, h[0].z + 0.003), 'trigger': (0, 0.056, 0.040), 'mag': (0, 0, 0.03)})
def ksr29():
    reset(); imp(A + 'm/sniper-rifle-ksr-29/ksr-29.blend'); rm('Plane', 'Cube.007', 'Cube.010', 'Cube.011', 'Cube.012')
    for o in meshes():
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            try: bpy.ops.object.modifier_apply(modifier=m.name)
            except Exception as e: print('mod', o.name, m.name, e)
    bake_xform(Matrix.Translation(V((0, 0.285, 0.045))) @ Matrix.Scale(1.42 / 9.812, 4) @ RZ90); onemat('ksr29'); by('Cube')[0].name = 'body'; by('Cube.001')[0].name = 'bipod'; by('Cube.003')[0].name = 'scope'; by('Cube.004')[0].name = 'mag'
    b = by('bipod')[0]; H = V((0, 0.440, 0.052)); b.data.transform(Matrix.Translation(H) @ Matrix.Rotation(math.radians(86), 4, 'X') @ Matrix.Translation(-H)); pivots({'mag': (0, 0.18, 0.05)})
def mk2():
    reset(); imp(A + 'm/mk2-grenade/mk2_grenade/mk2_grenade.glb'); bake_xform(Matrix.Scale(0.82, 4))
    for a, b in (('GrenadeBody', 'body'), ('GrenadeTop', 'top'), ('GrenadePin', 'pin'), ('GrenadeRing', 'ring'), ('GrenadeSwitch', 'spoon')): by(a)[0].name = b
    join(by('body', 'top'), 'body'); join(by('pin', 'ring'), 'pin')
def m870():
    bpy.ops.wm.open_mainfile(filepath=OUT + 'm870.blend', load_ui=False, use_scripts=False); onemat('m870'); pivots({'bolt': (0, 0.142, 0.060), 'trigger': (0, 0.062, 0.010), 'pump': (0, 0.395, 0.040)})

globals()[which]()
REN = {'Material': 'mk2', 'AkMaterial': 'ak47', 'Ammunition': 'ak47mag', 'service_pistol': 'p9', 'Pistol': 'm1911', 'bolt_action_rifle_7_62': 'sr762', 'bolt_action_rifle_7_62_accesories': 'sr762acc', 'bolt_action_rifle_7_62_accesories_glass': 'sr762glass'}
for m in bpy.data.materials: m.name = REN.get(m.name.split('.')[0], m.name)
for o in meshes(): c = bbox([o]); print('PART', o.name, 'tris', sum(len(p.vertices) - 2 for p in o.data.polygons), [round(v, 3) for v in c[0]], [round(v, 3) for v in c[1]])

if mode == 'side':
    sc = bpy.context.scene; mn, mx = bbox(meshes()); g = bpy.data.materials.new('grid'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.9, 0.05, 0.02, 1)
    cols = [(0.35, 0.35, 0.37), (0.1, 0.35, 0.7), (0.7, 0.5, 0.05), (0.15, 0.6, 0.2), (0.6, 0.15, 0.6), (0.7, 0.2, 0.1), (0.1, 0.6, 0.6)]
    for i, o in enumerate(meshes()):
        m = bpy.data.materials.new('c%d' % i); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*cols[i % 7], 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.5; o.data.materials.clear(); o.data.materials.append(m)
    def line(a, b, r): bpy.ops.mesh.primitive_cube_add(size=1); q = bpy.context.object; q.scale = [max(abs(a[i] - b[i]), r) for i in range(3)]; q.location = [(a[i] + b[i]) / 2 for i in range(3)]; q.data.materials.append(g)
    y = math.floor(mn.y / 0.05) * 0.05
    while y <= mx.y + 0.05: line((mx.x + 0.03, y, mn.z - 0.01), (mx.x + 0.03, y, mx.z + 0.01), 0.0022 if abs(y) < 1e-6 else 0.0005); y += 0.05
    z = math.floor(mn.z / 0.05) * 0.05
    while z <= mx.z + 0.05: line((mx.x + 0.03, mn.y - 0.01, z), (mx.x + 0.03, mx.y + 0.01, z), 0.0022 if abs(z) < 1e-6 else 0.0005); z += 0.05
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.9
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.type = 'ORTHO'; cam.ortho_scale = (mx.y - mn.y) * 1.05; co.location = (2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2); co.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 6; sc.cycles.max_bounces = 2; sc.render.resolution_x = 1100; sc.render.resolution_y = int(1100 * max(0.18, (mx.z - mn.z + 0.04) / (mx.y - mn.y) / 1.05)); sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT + which + '_side.png'; bpy.ops.render.render(write_still=True)
elif mode == 'finish':
    # estrae le texture, calcola l'occlusione ambientale, compone ORM ed esporta la geometria
    F = OUT + 'final/'; os.makedirs(F, exist_ok=True); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bakelib
    from PIL import Image
    src = {}
    if which == 'm4a1': D = A + 'm/m4a1-assault-rifle/m4a1_0/M4A1/'; import glob as G; t = lambda k: [f for f in G.glob(D + '**/*', recursive=True) if f.endswith(k + '.png')][0]; src['m4a1'] = dict(color=t('Base_Color'), normal=t('Normal'), rough=t('Roughness'), metal=t('Metallic'))
    elif which == 'ksr29': src['ksr29'] = dict(color=A + 'ksrtex/Sniper_KSR_29_Col_3.png', normal=A + 'ksrtex/untitled_n.png', spec=A + 'ksrtex/Sniper_KSR_29_spec.png')
    elif which == 'm870': src['m870'] = {k: OUT + 'tex/m870_%s.png' % k for k in ('color', 'normal', 'rough', 'metal', 'ao')}
    else:
        for m in {m for o in meshes() for m in o.data.materials if m}:
            nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); d = src.setdefault(m.name.split('.')[0], {})
            def up(s):
                q = [l.from_node for l in s.links]; seen = 0
                while q and seen < 20:
                    n = q.pop(0); seen += 1
                    if n.type == 'TEX_IMAGE' and n.image: return n.image
                    q += [l.from_node for i in n.inputs for l in i.links]
            for k, i in (('color', 'Base Color'), ('orm', 'Roughness'), ('normal', 'Normal')):
                im = up(b.inputs[i]) if b else None
                if im: p = f'{F}src_{m.name}_{k}.png'; im.filepath_raw = p; im.file_format = 'PNG'; im.save(); d[k] = p
    need = [o for o in meshes()]; print('SRC', {k: list(v) for k, v in src.items()})
    if which != 'm870' and not (which in ('sr762', 'p9')):
        for o in need:
            u = o.data.uv_layers.active
            print('UV', o.name, u.name if u else None)
        sh = [o for o in need]; r = bakelib.bake(sh, which, 1024, F + 'ao', kinds=('ao',), ao_samples=20, margin=4)
        for d in src.values(): d['ao'] = r['ao']
    for n, d in src.items():
        if 'color' not in d: continue
        c = Image.open(d['color']).convert('RGB'); S = c.size; c.save(f'{F}{n}_color.png')
        if 'normal' in d: Image.open(d['normal']).convert('RGB').save(f'{F}{n}_normal.png')
        g = lambda p: Image.open(p).convert('L').resize(S, Image.LANCZOS)
        if 'orm' in d: a, rr, mm = Image.open(d['orm']).convert('RGB').resize(S, Image.LANCZOS).split()
        else: a = Image.new('L', S, 255); rr = mm = None
        if 'rough' in d: rr = g(d['rough']); mm = g(d['metal'])
        if 'spec' in d:
            sp = np.asarray(g(d['spec']), dtype=np.float32) / 255; rr = Image.fromarray((np.clip(0.78 - sp * 0.62, 0.2, 0.9) * 255).astype(np.uint8)); mm = Image.fromarray((np.clip(0.25 + sp * 1.4, 0, 1) * 255).astype(np.uint8))
            cc = np.asarray(c, dtype=np.float32) / 255; c = Image.fromarray((np.clip(cc * 1.05, 0, 1) * 255).astype(np.uint8)); c.save(f'{F}{n}_color.png')
        if 'ao' in d: a = g(d['ao'])
        Image.merge('RGB', (a, rr, mm)).save(f'{F}{n}_orm.png'); print('TEX', n, S)
    import bmesh
    for o in meshes(): bakelib.smooth(o, 40) if which in ('ksr29',) else None
    bakelib.export(f'{F}{which}.glb', meshes()); print('OK', which, os.path.getsize(f'{F}{which}.glb') // 1024, 'KB')
else:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + which + '.blend')
