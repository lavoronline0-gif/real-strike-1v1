# Nuovi materiali PBR (acciaio brunito, noce verniciato, zigrinatura) per AK-47 e M1911, con spigoli smussati nelle normali.
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bakelib import *
from PIL import Image, ImageFilter
which = sys.argv[1]; F = '/opt/build/wpn/final/'; T = '/opt/build/wpn/rebake/'; os.makedirs(T, exist_ok=True); reset(); bpy.ops.import_scene.gltf(filepath=F + which + '.glb'); O = [o for o in bpy.context.scene.objects if o.type == 'MESH']
def layer(nt, base, rough, wear, wear_amt, var=.25, dirt=.5, scratch=.1, bscale=1400, bump=1.0, edge=.0012, tint=None, tint_scale=8, tint_amt=0, grain=None, nrm=None, spec=0):
    n1 = noise(nt, 42, 8, .62); n2 = noise(nt, 9, 5, .5); col = mixc(nt, mathn(nt, 'MULTIPLY', n1, var * 2), base, tuple(c * .5 for c in base))
    if tint: col = mixc(nt, ramp(nt, noise(nt, tint_scale, 7, .62), [(.46, 0), (.66, tint_amt)]), col, tint)
    if grain: # venature del legno lungo la canna
        w = noise(nt, 1, 6, .62, objvec(nt, (95, 5.5, 95)), 1.2); w2 = noise(nt, 1, 4, .7, objvec(nt, (520, 16, 520)), .4); col = mixc(nt, ramp(nt, w, [(.34, 0), (.62, 1)]), col, grain); col = mixc(nt, ramp(nt, w2, [(.42, .55), (.56, 0)]), col, tuple(c * .30 for c in base))
    ao = N(nt, 'ShaderNodeAmbientOcclusion', samples=12); ao.inputs['Distance'].default_value = .010; cav = mathn(nt, 'SUBTRACT', 1., ao.outputs['AO'], True); col = mixc(nt, mathn(nt, 'MULTIPLY', cav, dirt * 1.6, True), col, (.012, .010, .008))
    bev = N(nt, 'ShaderNodeBevel', samples=8); bev.inputs['Radius'].default_value = edge; 
    if nrm: nt.links.new(nrm, bev.inputs['Normal'])
    geo = N(nt, 'ShaderNodeNewGeometry'); dot = N(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); nt.links.new(bev.outputs[0], dot.inputs[0]); nt.links.new(geo.outputs['Normal'], dot.inputs[1]); e = mathn(nt, 'SUBTRACT', 1., dot.outputs['Value'], True)
    fw = mathn(nt, 'MULTIPLY', mathn(nt, 'MULTIPLY', mathn(nt, 'MULTIPLY', e, 8., True), ramp(nt, noise(nt, 85, 6, .65), [(.40, 0), (.60, 1)]), True), wear_amt, True); s = ramp(nt, noise(nt, 1, 3, .8, objvec(nt, (500, 18, 500)), .6), [(.67, 0), (.71, 1)]); fw = mathn(nt, 'MAXIMUM', fw, mathn(nt, 'MULTIPLY', s, scratch, True)); col = mixc(nt, fw, col, wear)
    r = mathn(nt, 'ADD', mathn(nt, 'MULTIPLY', mathn(nt, 'SUBTRACT', n2, .5), .30), rough); r = mathn(nt, 'SUBTRACT', r, mathn(nt, 'MULTIPLY', fw, .12)); r = mathn(nt, 'ADD', r, mathn(nt, 'MULTIPLY', cav, .25), True); h = noise(nt, bscale, 3, .6); return col, r, fw, h, bev.outputs[0]
def build(m, cimg, nimg, masks, defs, checker=None):
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type not in ('OUTPUT_MATERIAL',): nt.nodes.remove(n)
    b = N(nt, 'ShaderNodeBsdfPrincipled'); L = nt.links; L.new(b.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); uv = N(nt, 'ShaderNodeUVMap').outputs[0]
    def tex(arr, name): im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)); p = T + name + '.png'; im.save(p); t = N(nt, 'ShaderNodeTexImage'); t.image = bpy.data.images.load(p); t.image.colorspace_settings.name = 'Non-Color'; L.new(uv, t.inputs[0]); return t.outputs[0]
    nm = N(nt, 'ShaderNodeNormalMap'); t = N(nt, 'ShaderNodeTexImage'); t.image = bpy.data.images.load(nimg); t.image.colorspace_settings.name = 'Non-Color'; L.new(uv, t.inputs[0]); L.new(t.outputs[0], nm.inputs[1]); nrm = nm.outputs[0]; cur = None
    for i, (mk, d) in enumerate(zip(masks, defs)):
        d = dict(d); met = d.pop('metal'); bk = d.pop('bk', .10); c, r, fw, h, bn = layer(nt, nrm=nrm, **d); f = None if mk is None else tex(mk, f'{which}_{m.name}_{i}'); hh = mathn(nt, 'MULTIPLY', h, bk)
        mt = met if met == 1 else mathn(nt, 'MULTIPLY', fw, 0.0)
        if checker and i == checker: # zigrinatura a rombi
            sx = N(nt, 'ShaderNodeSeparateXYZ'); L.new(N(nt, 'ShaderNodeTexCoord').outputs['Object'], sx.inputs[0]); a = mathn(nt, 'ADD', sx.outputs[1], mathn(nt, 'MULTIPLY', sx.outputs[2], .62)); q = mathn(nt, 'SUBTRACT', sx.outputs[1], mathn(nt, 'MULTIPLY', sx.outputs[2], .62)); k = 2 * math.pi / .0017; hh = mathn(nt, 'ADD', mathn(nt, 'MULTIPLY', mathn(nt, 'MAXIMUM', mathn(nt, 'SINE', mathn(nt, 'MULTIPLY', a, k)), mathn(nt, 'SINE', mathn(nt, 'MULTIPLY', q, k))), .55), hh)
        if cur is None: cur = [c, r, mt, hh]
        else: g = lambda A, B: mixc(nt, f, (A,) * 3 if isinstance(A, (int, float)) else A, (B,) * 3 if isinstance(B, (int, float)) else B); cur = [g(cur[0], c), g(cur[1], r), g(cur[2], mt), g(cur[3], hh)]
    for s, x in zip(('Base Color', 'Roughness', 'Metallic'), cur[:3]):
        if isinstance(x, (int, float)): b.inputs[s].default_value = x
        else: L.new(x, b.inputs[s])
    bp = N(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .0006; L.new(cur[3], bp.inputs['Height']); L.new(bn, bp.inputs['Normal']); L.new(bp.outputs[0], b.inputs['Normal'])
clean = lambda p, k=9: np.asarray(Image.open(p).convert('RGB').filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k)), np.float32) / 255
blur = lambda a, r=1.5: np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
steel = dict(base=(.030, .031, .035), rough=.40, metal=1, wear=(.40, .39, .38), wear_amt=.95, tint=(.055, .036, .025), tint_amt=.35, scratch=.22, var=.35); bright = dict(base=(.40, .39, .38), rough=.30, metal=1, wear=(.62, .61, .60), wear_amt=.7, scratch=.3, dirt=.9)
wood = dict(base=(.135, .040, .014), rough=.36, metal=0, wear=(.30, .15, .07), wear_amt=.75, grain=(.215, .082, .030), scratch=.12, dirt=.9, var=.30, bk=.16, edge=.003, bscale=900)
mats = {m.name.split('.')[0]: m for o in O for m in o.data.materials}
for n, m in mats.items():
    p = F + n + '_color.png'; q = F + 'src_' + n + '_color.png'; p = q if os.path.exists(q) else p; c = clean(p); r, g, b = c[..., 0], c[..., 1], c[..., 2]
    if which == 'ak47': wd = blur(((r > .28) & (r > g * 1.45)).astype(np.float32)); br = blur(((c.mean(-1) > .30) & (np.abs(r - b) < .12)).astype(np.float32)); build(m, None, F + n + '_normal.png', [None, br, wd], [steel, bright, wood])
    else:
        o = np.asarray(Image.open(F + 'src_m1911_orm.png' if os.path.exists(F + 'src_m1911_orm.png') else F + 'm1911_orm.png').convert('RGB').filter(ImageFilter.MedianFilter(9)), np.float32) / 255; gr = blur(((c.max(-1) < .22) & (o[..., 2] < .25)).astype(np.float32)); br = blur(((c.mean(-1) > .55)).astype(np.float32)); Image.fromarray((gr * 255).astype(np.uint8)).save(T + 'grip.png'); fr = dict(steel, base=(.050, .051, .056), rough=.36, tint_amt=.15)
        build(m, None, F + n + '_normal.png', [None, br, gr], [fr, bright, dict(wood, base=(.085, .030, .013), grain=(.135, .055, .024), scratch=.05)], checker=2)
for o in O: smooth(o, 40)
for n, m in mats.items():
    obs = [o for o in O if o.data.materials and o.data.materials[0].name.split('.')[0] == n]; bake(obs, n, 1024 if n == 'ak47mag' else 2048, T + 'out', samples=1, ao_samples=12, margin=6, kinds=('color', 'rough', 'metal', 'normal', 'ao'))
if which == 'm1911' or which == 'ak47':
    export(F + which + '.glb', O)
print('OK', which)
