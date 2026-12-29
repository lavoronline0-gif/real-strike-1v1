# Utilità condivise: materiali procedurali, unwrap e bake (colore, normali, AO/ruvidità/metallo).
import bpy, math, os, numpy as np
from mathutils import Matrix, Vector as V

def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def N(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t); n.location = loc
    for k, v in kw.items(): setattr(n, k, v)
    return n
def mathn(nt, op, a, b=None, clamp=False):
    n = N(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n.outputs[0]
def mixc(nt, f, a, b, blend='MIX'):
    n = N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type=blend)
    for s, x in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(x, (int, float)): s.default_value = x
        elif isinstance(x, (tuple, list)): s.default_value = (*x[:3], 1)
        else: nt.links.new(x, s)
    return n.outputs[2]
def ramp(nt, fac, stops):
    n = N(nt, 'ShaderNodeValToRGB'); nt.links.new(fac, n.inputs[0]); e = n.color_ramp.elements
    while len(e) < len(stops): e.new(0.5)
    for i, (p, c) in enumerate(stops): e[i].position = p; e[i].color = (*((c,) * 3 if isinstance(c, (int, float)) else c), 1)
    return n.outputs[0]
def noise(nt, scale, detail=6, rough=0.55, vec=None, dist=0.0):
    n = N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist
    if vec is None: vec = N(nt, 'ShaderNodeTexCoord').outputs['Object']
    nt.links.new(vec, n.inputs['Vector']); return n.outputs['Fac'] if 'Fac' in n.outputs else n.outputs[0]
def objvec(nt, scale=(1, 1, 1)):
    m = N(nt, 'ShaderNodeMapping'); m.inputs['Scale'].default_value = scale; nt.links.new(N(nt, 'ShaderNodeTexCoord').outputs['Object'], m.inputs[0]); return m.outputs[0]

def surface(name, base, rough, metal, wear=None, wear_amt=0.0, dirt=0.35, grain=0.0, grain_scale=900, var=0.12, bump=0.12, bump_scale=700, scratch=0.0, edge=0.0025, tint=None, tint_scale=6, tint_amt=0.0):
    """Materiale PBR procedurale con usura sugli spigoli, sporco nelle cavità, grana e graffi."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links
    n1 = noise(nt, 38, 8, 0.62); n2 = noise(nt, 7, 5, 0.5); col = mixc(nt, mathn(nt, 'MULTIPLY', n1, var * 2), base, tuple(c * 0.45 for c in base))
    if tint: col = mixc(nt, ramp(nt, noise(nt, tint_scale, 6, 0.6), [(0.45, 0), (0.62, tint_amt)]), col, tint)
    ao = N(nt, 'ShaderNodeAmbientOcclusion', samples=8); ao.inputs['Distance'].default_value = 0.012; cav = mathn(nt, 'SUBTRACT', 1.0, ao.outputs['AO'], True); col = mixc(nt, mathn(nt, 'MULTIPLY', cav, dirt * 1.6, True), col, (0.018, 0.015, 0.012))
    # spigoli: differenza tra normale smussata e geometrica
    bev = N(nt, 'ShaderNodeBevel', samples=6); bev.inputs['Radius'].default_value = edge; geo = N(nt, 'ShaderNodeNewGeometry'); dot = N(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); L.new(bev.outputs[0], dot.inputs[0]); L.new(geo.outputs['Normal'], dot.inputs[1]); e = mathn(nt, 'SUBTRACT', 1.0, dot.outputs['Value'], True)
    em = mathn(nt, 'MULTIPLY', mathn(nt, 'MULTIPLY', e, 9.0, True), ramp(nt, n1, [(0.38, 0), (0.60, 1)]), True); fw = mathn(nt, 'MULTIPLY', em, wear_amt, True)
    if scratch: 
        s = ramp(nt, noise(nt, 1, 3, 0.8, objvec(nt, (420, 14, 420)), 0.6), [(0.66, 0), (0.70, 1)]); fw = mathn(nt, 'MAXIMUM', fw, mathn(nt, 'MULTIPLY', s, scratch, True))
    if wear: col = mixc(nt, fw, col, wear)
    L.new(col, b.inputs['Base Color'])
    r = mathn(nt, 'ADD', mathn(nt, 'MULTIPLY', mathn(nt, 'SUBTRACT', n2, 0.5), 0.28), rough); r = mathn(nt, 'SUBTRACT', r, mathn(nt, 'MULTIPLY', fw, 0.22)); r = mathn(nt, 'ADD', r, mathn(nt, 'MULTIPLY', cav, 0.25), True); L.new(r, b.inputs['Roughness'])
    if metal in (0, 1) and not (wear and metal == 0 and wear_amt > 0.5): b.inputs['Metallic'].default_value = metal
    else: mm = mixc(nt, fw, (metal,) * 3, (1, 1, 1)); L.new(mm, b.inputs['Metallic'])
    h = noise(nt, bump_scale, 3, 0.6); 
    if grain: h = mathn(nt, 'ADD', h, mathn(nt, 'MULTIPLY', noise(nt, grain_scale, 2, 0.5), grain))
    bp = N(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.0006; L.new(h, bp.inputs['Height']); L.new(bev.outputs[0], bp.inputs['Normal']); L.new(bp.outputs[0], b.inputs['Normal']); return m

def smooth(o, angle=35):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
def bevel(o, w=0.0012, seg=2, angle=40):
    m = o.modifiers.new('bv', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle); m.harden_normals = False; apply(o)
def apply(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
def new(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.validate(); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def box(name, c, s, mat=None, bv=0.0012, seg=2, rot=None):
    x, y, z = [q / 2 for q in s]; vs = [V((a * x, b * y, d * z)) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    if rot: vs = [Matrix.Rotation(rot[1], 3, rot[0]) @ v for v in vs]
    o = new(name, [v + V(c) for v in vs], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)
    if bv: bevel(o, bv, seg)
    return o
def cyl(name, a, b, r, mat=None, seg=24, r2=None, hole=0.0, bv=0.0):
    a, b = V(a), V(b); d = (b - a); L = d.length; q = d.to_track_quat('Z', 'Y').to_matrix(); r2 = r if r2 is None else r2; vs, fs = [], []
    ring = lambda z, R: [a + q @ V((R * math.cos(t * math.tau / seg), R * math.sin(t * math.tau / seg), z)) for t in range(seg)]
    if hole: rows = [ring(0, r), ring(L, r2), ring(L, hole), ring(L - min(L * 0.9, 0.05), hole)]
    else: rows = [ring(0, r), ring(L, r2)]
    for R in rows: vs += R
    for k in range(len(rows) - 1): fs += [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for i in range(seg)]
    fs.append(tuple(reversed(range(seg)))); fs.append(tuple(range((len(rows) - 1) * seg, len(rows) * seg)) if not hole else tuple(range((len(rows) - 1) * seg, len(rows) * seg)))
    o = new(name, vs, fs, mat)
    if bv: bevel(o, bv, 2, 50)
    return o
def loft(name, sections, mat=None, seg=24, p=2.6, cap=True):
    """sections: [(y, zc, w, h, [top_power])] sezioni superellittiche lungo Y"""
    vs, fs = [], []
    for s in sections:
        y, zc, w, h = s[:4]; e = s[4] if len(s) > 4 else p
        for t in range(seg):
            a = t * math.tau / seg; c, sn = math.cos(a), math.sin(a); vs.append((w / 2 * math.copysign(abs(c) ** (2 / e), c), y, zc + h / 2 * math.copysign(abs(sn) ** (2 / e), sn)))
    n = len(sections)
    for k in range(n - 1): fs += [(k * seg + i, (k + 1) * seg + i, (k + 1) * seg + (i + 1) % seg, k * seg + (i + 1) % seg) for i in range(seg)]
    if cap: fs.append(tuple(range(seg))); fs.append(tuple(reversed(range((n - 1) * seg, n * seg))))
    o = new(name, vs, fs, mat); fixn(o); return o
def fixn(o):
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
def cut(o, cutter, op='DIFFERENCE'):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = cutter; m.solver = 'EXACT'; apply(o); bpy.data.objects.remove(cutter)
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = name; objs[0].data.name = name; return objs[0]
def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)

def unwrap(objs, margin=0.004, angle=62):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap'); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=margin, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')

def bake(objs, name, size, out, kinds=('color', 'normal', 'rough', 'metal', 'ao'), samples=4, ao_samples=32, margin=8, device_threads=0):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = False; sc.render.bake.margin = margin; sc.render.bake.use_selected_to_active = False; os.makedirs(out, exist_ok=True); res = {}
    if device_threads: sc.render.threads_mode = 'FIXED'; sc.render.threads = device_threads
    mats = list({m for o in objs for m in o.data.materials if m}); bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for k in kinds:
        img = bpy.data.images.new(name + '_' + k, size, size, alpha=False, float_buffer=False); img.colorspace_settings.name = 'sRGB' if k == 'color' else 'Non-Color'; undo = []
        for m in mats:
            nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.nodes.active = t; undo.append((nt, t))
            if k in ('color', 'rough', 'metal'):
                b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); s = b.inputs[{'color': 'Base Color', 'rough': 'Roughness', 'metal': 'Metallic'}[k]]; em = nt.nodes.new('ShaderNodeEmission'); o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
                if s.is_linked: nt.links.new(s.links[0].from_socket, em.inputs[0])
                else: v = s.default_value; em.inputs[0].default_value = (*v[:3], 1) if hasattr(v, '__len__') else (v, v, v, 1)
                nt.links.new(em.outputs[0], o.inputs[0]); undo.append((nt, em, b, o))
        sc.cycles.samples = ao_samples if k == 'ao' else samples
        bpy.ops.object.bake(type={'color': 'EMIT', 'rough': 'EMIT', 'metal': 'EMIT', 'normal': 'NORMAL', 'ao': 'AO'}[k])
        for u in undo:
            if len(u) == 4: u[0].links.new(u[2].outputs[0], u[3].inputs[0])
            u[0].nodes.remove(u[1])
        img.filepath_raw = f'{out}/{name}_{k}.png'; img.file_format = 'PNG'; img.save(); res[k] = img.filepath_raw; print('BAKED', res[k], flush=True)
    return res
def export(path, objs=None, tangents=False, skins=False, anims=False):
    bpy.ops.object.select_all(action='DESELECT'); os.makedirs(os.path.dirname(path), exist_ok=True)
    for o in (objs or bpy.context.scene.objects): o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_materials='EXPORT', export_image_format='NONE', export_tangents=tangents, export_skins=skins, export_animations=anims, export_yup=True, export_attributes=False)
