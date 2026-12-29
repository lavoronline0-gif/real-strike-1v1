# Albero leggero ricavato da un modello CC0 da 2 milioni di triangoli: ciuffi di foglie resi in atlante (colore/alfa/normali) e montati su tronco e rami ridotti.
import bpy, numpy as np, json, math, sys, os
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt
from scipy.spatial import cKDTree
sys.path.insert(0, '/home/user/real-strike-1v1/tools/blender'); CAT = json.load(open('/opt/assets-src/catalog.json')); OUT, TD = '/opt/build/props/', '/opt/build/veh/'
def imgs(m):
    r = {}
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': f = os.path.realpath(bpy.path.abspath(n.image.filepath)); r['n' if '_nor' in f else 'rm' if '_arm' in f or 'rough' in f else 'a' if 'alpha' in f or 'mask' in f else 'c'] = f
    return r
def arrays(o, mi=None):
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); T = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get('loops', T); M = np.empty(n, np.int32); me.loop_triangles.foreach_get('material_index', M); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.uv.foreach_get('vector', uv); T = T.reshape(-1, 3); T = T if mi is None else T[M == mi]; return co.reshape(-1, 3)[vi[T]], uv.reshape(-1, 2)[T]
def main(src='tree_small_02', key='tree1', ncards=104, size=1.02, seed=3):
    rng = np.random.default_rng(seed); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=CAT[src]['file']); o = next(x for x in bpy.context.scene.objects if x.type == 'MESH'); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); names = [m.name for m in o.data.materials]; li = next(i for i, n in enumerate(names) if 'leaves' in n); L = imgs(o.data.materials[li]); print(names, L)
    P, U = arrays(o, li); C = P.mean(1); lo, hi = C.min(0), C.max(0); ctr = (lo + hi) / 2; print('foglie', len(P), lo.round(2), hi.round(2))
    # tronco e rami ridotti
    W = []; stuff = [i for i in range(len(names)) if i != li]
    for i, n in zip(stuff, [None] * 9):
        p, u = arrays(o, i); me = bpy.data.meshes.new('t'); v, inv = np.unique(np.round(p.reshape(-1, 3), 4), axis=0, return_inverse=True); f = inv.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; me.from_pydata(v.tolist(), [], f.tolist()); q = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(q); bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); bpy.context.view_layer.objects.active = q; tgt = 620 if 'trunk' in names[i] else 900
        if 'trunk' not in names[i]:  # tiene solo i rami più grossi
            import bmesh; bm = bmesh.new(); bm.from_mesh(me); isl = []; seen = set()
            for s in bm.verts:
                if s.index in seen: continue
                st = [s]; seen.add(s.index); g = []
                while st:
                    a = st.pop(); g.append(a)
                    for e in a.link_edges:
                        b = e.other_vert(a)
                        if b.index not in seen: seen.add(b.index); st.append(b)
                isl.append((sum(f.calc_area() for f in {f for a in g for f in a.link_faces}), g))
            isl.sort(key=lambda t: -t[0]); keep = {a for _, g in isl[:46] for a in g}; bmesh.ops.delete(bm, geom=[a for a in bm.verts if a not in keep], context='VERTS'); bm.to_mesh(me); bm.free(); print('rami', len(isl))
        d = q.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tgt / max(1, len(me.polygons))); bpy.ops.object.modifier_apply(modifier='d'); me = q.data; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update(); me.calc_loop_triangles(); V = np.array([x.co for x in me.vertices]); Nn = np.array([x.normal for x in me.vertices]); F = np.array([t.vertices for t in me.loop_triangles]); W.append((V, Nn, F, imgs(o.data.materials[i]))); print(names[i], len(F))
    # ciuffi: quattro viste dall'esterno della chioma
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 32; sc.render.film_transparent = True; n = 512; sc.render.resolution_x = sc.render.resolution_y = n; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.image_settings.color_mode = 'RGBA'
    mt = bpy.data.materials.new('l'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); N = nt.nodes.new; out = N('ShaderNodeOutputMaterial'); mix = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); em = N('ShaderNodeEmission'); nt.links.new(mix.outputs[0], out.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); ci = N('ShaderNodeTexImage'); ci.image = bpy.data.images.load(L['c'])
    if 'a' in L: ai = N('ShaderNodeTexImage'); ai.image = bpy.data.images.load(L['a']); ai.image.colorspace_settings.name = 'Non-Color'; nt.links.new(ai.outputs[0], mix.inputs[0])
    else: nt.links.new(ci.outputs[1], mix.inputs[0]) if ci.image.depth == 32 else setattr(mix.inputs[0], 'default_value', 1)
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .16; ao.samples = 6; nt.links.new(ci.outputs[0], ao.inputs['Color']); geo = N('ShaderNodeNewGeometry'); vt = N('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'; vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'; nt.links.new(geo.outputs['Normal'], vt.inputs[0]); ma = N('ShaderNodeVectorMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = (.5, .5, .5); ma.inputs[2].default_value = (.5, .5, .5); nt.links.new(vt.outputs[0], ma.inputs[0]); atlasC, atlasN = np.zeros((n * 2, n * 2, 4), np.float32), np.ones((n * 2, n * 2, 3), np.float32) * .5
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.10; cam.data.clip_end = 20; sc.collection.objects.link(cam); sc.camera = cam; from mathutils import Vector as Vv
    for k in range(4):
        a = k * 1.57 + .5; d = np.array([math.cos(a), math.sin(a), .25 + .2 * k]); d /= np.linalg.norm(d); t = ((C - ctr) @ d); cand = C[(t > np.percentile(t, 90)) & (t < np.percentile(t, 97))]; c0 = cand[rng.integers(len(cand))]; up = np.array([0, 0, 1.]); r = np.cross(up, d); r /= np.linalg.norm(r); u2 = np.cross(d, r); x, y, z = (C - c0) @ r, (C - c0) @ u2, (C - c0) @ d; rad = np.hypot(x, y * 1.05) + .06 * np.sin(np.arctan2(y, x) * 5 + k); q = np.floor(C / .036).astype(np.int64); hs = ((q[:, 0] * 73856093) ^ (q[:, 1] * 19349663) ^ (q[:, 2] * 83492791)) % 1000 / 1000.; e = np.clip((rad - .30) / .23, 0, 1); m = (hs > e * e * (3 - 2 * e)) & (np.abs(z) < .66); p, u = P[m], U[m]; me = bpy.data.meshes.new('l'); me.from_pydata(p.reshape(-1, 3).tolist(), [], np.arange(len(p) * 3).reshape(-1, 3).tolist()); me.uv_layers.new().data.foreach_set('uv', u.ravel()); me.materials.append(mt); ob = bpy.data.objects.new('l', me); sc.collection.objects.link(ob); cam.location = Vv(c0 + d * 5); cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Vv(d).to_track_quat('Z', 'Y'); R = {}
        for ch, s in (('c', ao.outputs[0]), ('n', ma.outputs[0])):
            nt.links.new(s, em.inputs[0]); sc.cycles.samples = 32 if ch == 'c' else 16; sc.render.filepath = f'/opt/build/leaf_{ch}.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(sc.render.filepath); im.colorspace_settings.name = 'Non-Color'; b = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(b); R[ch] = b.reshape(n, n, 4)[::-1]; bpy.data.images.remove(im)
        al = R['c'][..., 3]; ok = al > .3; cc = R['c'][..., :3] / np.maximum(al, .02)[..., None]; nn = R['n'][..., :3] / np.maximum(R['n'][..., 3], .02)[..., None]; ix = edt(~ok, return_distances=False, return_indices=True); cc = cc[ix[0], ix[1]]; nn = nn[ix[0], ix[1]]; Y, X = (k // 2) * n, (k % 2) * n; atlasC[Y:Y + n, X:X + n] = np.dstack([cc, np.clip(al * 1.25, 0, 1)]); atlasN[Y:Y + n, X:X + n] = nn; print('ciuffo', k, m.sum(), 'copertura', round(float(al.mean()), 3)); bpy.data.objects.remove(ob)
    A8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); c = atlasC.copy(); c[..., :3] = np.clip(c[..., :3] * 1.15, 0, 1) ** (1 / 2.2); Image.fromarray(A8(c), 'RGBA').save(TD + key + '_c.png'); nn = atlasN * 2 - 1; nn[..., 2] = np.abs(nn[..., 2]); nn[..., :2] *= .6; Image.fromarray(A8(np.dstack([nn[..., 0] * .5 + .5, nn[..., 1] * .5 + .5, np.ones(nn.shape[:2])]))).save(TD + key + '_n.png'); Image.new('RGB', (4, 4), (255, 150, 0)).save(TD + key + '_rm.png')
    # carte orientate verso l'esterno con normali sferiche
    toy = lambda a: np.column_stack([a[..., 0].ravel(), a[..., 2].ravel(), -a[..., 1].ravel()]); S = C[rng.choice(len(C), 9000, replace=False)]; pick = [S[0]]; dd = np.linalg.norm(S - S[0], axis=1)
    for _ in range(ncards - 1): j = int(dd.argmax()); pick.append(S[j]); dd = np.minimum(dd, np.linalg.norm(S - S[j], axis=1))
    PP, NN, UU, II, MM = [], [], [], [], []; base = 0; ce = ctr - np.array([0, 0, (hi[2] - lo[2]) * .18])
    for i, p in enumerate(pick):
        d = p - ce; d /= np.linalg.norm(d) + 1e-9; d2 = d + rng.normal(0, .42, 3); d2 /= np.linalg.norm(d2); r = np.cross([0, 0, 1.], d2); r /= np.linalg.norm(r) + 1e-9; u = np.cross(d2, r); a = rng.uniform(-.7, .7); r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a); s = size * rng.uniform(.82, 1.12) / 2; q = i % 4; ux, uy = (q % 2) * .5, (q // 2) * .5; c = p - d * .16
        for y in (-1, 0, 1):
            for x in (-1, 0, 1): b = (abs(x) + abs(y)) * .11 * s; w = c + r * x * s + u * y * s - d2 * b; PP.append(w); g = (w - ce) / np.linalg.norm(w - ce) * .75 + d2 * .35 + np.array([0, 0, .12]); NN.append(g / np.linalg.norm(g)); UU.append((ux + .5 * (.015 + .97 * (x + 1) / 2), uy + .5 * (.015 + .97 * (1 - y) / 2)))
        for y in range(2):
            for x in range(2): k = base + y * 3 + x; II += [[k, k + 1, k + 4], [k, k + 4, k + 3]]; MM += [0, 0]
        base += 9
    mats = [dict(name=key + '_leaves', c=TD + key + '_c.png', n=TD + key + '_n.png', rm=TD + key + '_rm.png', alpha=True, col=[.2, .3, .1], rough=.6, metal=0.)]
    for V, Nn, F, im in W:
        h = np.arctan2(V[:, 1], V[:, 0]); uv = np.column_stack([(h / (2 * math.pi) + .5) * .98 + .01, (V[:, 2] * .42) % .98]); uv = np.column_stack([np.clip((V[:, 0] + V[:, 1]) * .5 % .96, 0, 1), np.clip(V[:, 2] / 4.6 * .96, 0, 1)]); PP += V.tolist(); NN += Nn.tolist(); UU += uv.tolist(); II += (F + base).tolist(); MM += [len(mats)] * len(F); base += len(V); mats.append(dict(name=key + '_bark' + str(len(mats)), c=im.get('c'), n=im.get('n'), rm=im.get('rm'), alpha=False, col=[.2, .15, .1], rough=.9, metal=0.))
    P3, N3 = toy(np.array(PP)), toy(np.array(NN)); g0 = P3[:, 1].min(); P3[:, 1] -= g0; np.savez_compressed(OUT + key + '.npz', P=P3.astype(np.float32), N=N3.astype(np.float32), UV=np.array(UU, np.float32), I=np.array(II, np.int32), M=np.array(MM, np.int32), mats=json.dumps(mats), px=1024); print('ALBERO', key, len(II), P3.min(0).round(2), P3.max(0).round(2))
main()
