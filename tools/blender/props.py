# Prepara gli oggetti di scena (CC0): unisce le parti, riduce i poligoni conservando i dettagli nelle normal map, salva npz + percorsi texture.
# Uso: props.py i n   (elabora la parte i-esima su n dell'elenco)   |   props.py nome
import bpy, numpy as np, json, os, sys, glob, re, math
OUT = '/opt/build/props/'; CAT = json.load(open('/opt/assets-src/catalog.json'))
# nome -> (triangoli, lato texture nell'atlante, selezione parti)
SPEC = {
 'Barrel_01': (640, 512), 'Barrel_02': (480, 512), 'barrel_03': (480, 512), 'WetFloorSign_01': (228, 256), 'ammo_box': (900, 512), 'medical_box': (900, 512), 'cardboard_box_01': (120, 512), 'cement_bag': (150, 512), 'concrete_road_barrier': (460, 512), 'concrete_road_barrier_02': (520, 512),
 'covered_car': (5200, 1024), 'drill_press_01': (2000, 512), 'exterior_aircon_unit': (1400, 512), 'fire_hydrant': (2600, 512, r'^fire_hydrant(_cap_0\d|_chain)?$'), 'hand_truck': (1500, 512), 'hanging_industrial_lamp': (480, 256), 'industrial_pastic_container': (260, 512), 'industrial_storage_cart': (2600, 512), 'industrial_wall_lamp': (520, 256),
 'korean_fire_extinguisher_01': (600, 256), 'korean_public_payphone_01': (3000, 512), 'ladder_sectioned_01': (800, 512), 'large_iron_gate': (2600, 512), 'metal_jerrycan_green': (560, 256), 'metal_office_desk': (1600, 512), 'metal_tool_chest': (2200, 512), 'metal_trash_can': (1000, 512, r'metal_trash_can(_handle.*|_lid)?$'),
 'mounted_fluorescent_lights': (900, 256, 0), 'old_military_compressor': (2600, 1024), 'old_military_crate': (1700, 512), 'old_tyre': (420, 512), 'overhead_crane_winch': (3600, 1024, r'winch', 'overhead_crane'), 'planter_box_01': (900, 512), 'plastic_crate_01': (900, 512), 'portable_generator': (1800, 512), 'portable_welding_cart': (2200, 512), 'power_box_01': (700, 512), 'propane_tank': (900, 256),
 'rollershutter_door': (552, 512, r'rollershutter_door$'), 'rollershutter_graffiti': (552, 512, r'graffiti', 'rollershutter_door'), 'security_camera_01': (900, 256), 'security_light': (900, 256), 'steel_frame_shelves_03': (2200, 512), 'street_lamp_01': (2600, 512), 'tool_cart': (2600, 512), 'trashbag': (460, 512), 'utility_box_01': (900, 512), 'utility_box_02': (1200, 512),
 'water_manhole_cover': (260, 512), 'wooden_crate_01': (1200, 512), 'wooden_crate_02': (1200, 512), 'wooden_military_crate': (1150, 512), 'wooden_picnic_table': (1500, 512), 'worn_metal_rack': (1500, 512), 'rusted_wheel_rim_01': (900, 256), 'medical_box': (1200, 512), 'caged_hanging_light': (1500, 256), 'flood_lights': (2600, 512, r'floor_double_a'), 'portable_searchlight': (1300, 256), 'vintage_radio_transceiver': (2200, 512), 'old_gas_mask': (1200, 256),
 'namaqualand_boulder_02': (1300, 512), 'namaqualand_boulder_04': (1400, 512), 'rock_moss_set_01': (3000, 1024), 'modular_street_seating': (2600, 512), 'potted_plant_01': (3200, 512), 'pachira_aquatica_01': (5200, 1024, 0), 'grass_medium_01': (1600, 512), 'grass_bermuda_01': (941, 256), 'weed_plant_02': (2200, 512), 'shrub_02': (7000, 1024), 'shrub_03': (640, 512), 'shrub_04': (520, 512),
}
KITS = {'modular_factory_facade': (r'window|door|cornice|crown|dado|base|pier', 700, 1024), 'modular_urban_apartments_facade': (r'window|door|cornice|crown|dado|base|pier|object', 800, 1024), 'modular_chainlink_fence': (r'post|corner|gate|door', 700, 512), 'modular_industrial_pipes_01': (r'.', 420, 512), 'modular_fire_escape': (r'.', 1500, 512), 'modular_airduct_circular_01': (r'.', 420, 512), 'modular_airduct_rectangular_01': (r'.', 420, 512), 'modular_pipes': (r'.', 420, 512), 'modular_electricity_poles': (r'.', 1400, 512), 'modular_electric_cables': (r'.', 420, 512)}
def imgpath(sock, depth=0):
    if not sock.is_linked or depth > 6: return None
    n = sock.links[0].from_node
    if n.type == 'TEX_IMAGE': return os.path.realpath(bpy.path.abspath(n.image.filepath))
    for i in n.inputs:
        r = imgpath(i, depth + 1)
        if r: return r
def matinfo(m):
    d = dict(name=m.name, c=None, n=None, rm=None, alpha=False, col=[.5, .5, .5], rough=.6, metal=0.)
    b = next((n for n in (m.node_tree.nodes if m.node_tree else []) if n.type == 'BSDF_PRINCIPLED'), None)
    if b: d.update(c=imgpath(b.inputs['Base Color']), n=imgpath(b.inputs['Normal']), rm=imgpath(b.inputs['Roughness']), alpha=bool(b.inputs['Alpha'].is_linked), col=[float(x) for x in b.inputs['Base Color'].default_value[:3]], rough=float(b.inputs['Roughness'].default_value), metal=float(b.inputs['Metallic'].default_value), metaltex=bool(b.inputs['Metallic'].is_linked))
    return d
def extract(o, key, px):
    me = o.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('loops', T); mi = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('material_index', mi)
    nl = len(me.loops); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); cn = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); uv = np.zeros(nl * 2, np.float32)
    if me.uv_layers.active: me.uv_layers.active.uv.foreach_get('vector', uv)
    uv = uv.reshape(-1, 2); p = co[vi]; m3 = np.repeat(mi, 3); q = np.column_stack([np.round(p[T] * 1e4), np.round(cn[T] * 60), np.round(uv[T] * 8192), m3]).astype(np.int64); _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); L = T[first]
    P, N, U = p[L], cn[L], uv[L]; toy = lambda a: np.column_stack([a[:, 0], a[:, 2], -a[:, 1]]); mats = [matinfo(s.material) for s in o.material_slots if s.material]
    np.savez_compressed(OUT + key + '.npz', P=toy(P).astype(np.float32), N=toy(N).astype(np.float32), UV=np.column_stack([U[:, 0], 1 - U[:, 1]]).astype(np.float32), I=inv.reshape(-1, 3).astype(np.int32), M=mi, mats=json.dumps(mats), px=px); b = toy(P); print('PROP', key, len(mi), 'v', len(L), 'mats', len(mats), 'dim', (b.max(0) - b.min(0)).round(2), 'min', b.min(0).round(2), 'uv', U.min(0).round(2), U.max(0).round(2), 'alpha' if any(m['alpha'] for m in mats) else '', flush=True)
def load(n):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=CAT[n]['file']); bpy.context.view_layer.update(); return [o for o in bpy.context.scene.objects if o.type == 'MESH']
def deci(o, t):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > t * 1.08: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = t / n; d.use_collapse_triangulate = True; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
    me = o.data; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update()
    if n > t * 1.08:
        if 'custom_normal' in me.attributes: me.attributes.remove(me.attributes['custom_normal'])
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(48))
def one(key):
    s = SPEC[key]; src = s[3] if len(s) > 3 else key; obs = load(src); sel = s[2] if len(s) > 2 else None
    if isinstance(sel, int): obs = [obs[sel]]
    elif sel: obs = [o for o in obs if re.search(sel, o.name)]
    for o in obs: mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.make_single_user(object=True, obdata=True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; deci(o, s[0]); extract(o, key, s[1])
def buchi(A, o, lo, hi, n=64):
    """percentuale di raggi che attraversano il modulo ridotto dove l'originale e' pieno"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    B = BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]); h = tot = 0
    for d in ((0, 1, 0), (.55, .8, 0), (-.55, .8, 0), (0, .8, .5)):
        d = Vector(d).normalized()
        for u in np.linspace(lo[0] + .004, hi[0] - .004, n):
            for w in np.linspace(lo[2] + .004, hi[2] - .004, n):
                p = Vector((u, lo[1], w)) - d * 3; r = A.ray_cast(p, d)
                if r[0] is None: continue
                tot += 1; q = B.ray_cast(p, d); h += q[0] is None or q[3] > r[3] + .12
    return 100 * h / max(1, tot)
def sicura(o, t):
    """riduce i triangoli ma si ferma prima di bucare i muri: se un raggio passa dove non deve, riprova con piu' triangoli"""
    from mathutils.bvhtree import BVHTree
    m0 = o.data.copy(); n = sum(len(p.vertices) - 2 for p in m0.polygons); A = BVHTree.FromPolygons([v.co for v in m0.vertices], [tuple(p.vertices) for p in m0.polygons]); a = np.array([tuple(v.co) for v in m0.vertices]); lo, hi = a.min(0), a.max(0)
    while True:
        o.data = m0.copy(); deci(o, t); h = buchi(A, o, lo, hi)
        if h < .12 or t >= n: print('RIDUZIONE', o.name, n, '->', min(t, n), 'buchi %.2f%%' % h, flush=True); return
        t = int(t * 1.4)
def kit(n):
    pat, t, px = KITS[n]; obs = load(n)
    for o in obs:
        k = o.name.replace(n + '_', '')
        if not re.search(pat, k): continue
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.location = (0, 0, 0); bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.make_single_user(object=True, obdata=True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); sicura(o, 250 if k.startswith('wall') else 440 if k.startswith('window') else t); extract(o, n + '.' + k, px)
a = sys.argv[1:]
if a and ':' in a[0]: k, r = a[0].split(':'); KITS[k] = (r, *KITS[k][1:]); a = [k]
jobs = [('p', k) for k in SPEC] + [('k', k) for k in KITS]
if len(a) == 2 and a[0].isdigit(): jobs = jobs[int(a[0])::int(a[1])]
elif a: jobs = [j for j in jobs if j[1] in a]
for t, k in jobs:
    try: one(k) if t == 'p' else kit(k)
    except Exception as e: print('ERR', k, repr(e)[:200], flush=True)
