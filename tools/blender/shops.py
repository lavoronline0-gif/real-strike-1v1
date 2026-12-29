# Interni dei negozi visti dalle vetrine della città: quattro scene 3D vere (farmacia, abbigliamento, forno, libreria) calcolate con Cycles.
# Uso: python shops.py <0..3> <campioni> <uscita.png> [larghezza]   → poi  python shops.py join
import sys, math, os, numpy as np
OUT = '/opt/build/shops/'; os.makedirs(OUT, exist_ok=True)
if sys.argv[1] == 'join':
    from PIL import Image
    im = Image.new('RGB', (2048, 1024)); [im.paste(Image.open(f'{OUT}s{k}.png').convert('RGB').resize((1024, 512), Image.LANCZOS), (k % 2 * 1024, k // 2 * 512)) for k in range(4)]
    o = '/home/user/real-strike-1v1/client/static/maps/city/shops_c.webp'; im.save(o, quality=86, method=6); print('vetrine', os.path.getsize(o) // 1024, 'KB'); sys.exit()
import bpy
from mathutils import Matrix, Vector, noise
K, SPP, DST = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; RW = int(sys.argv[4]) if len(sys.argv) > 4 else 1024; R = np.random.default_rng(40 + K); U = lambda a, b: float(R.uniform(a, b)); hsv = lambda h, s, v: __import__('colorsys').hsv_to_rgb(h % 1, s, v)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; MATS = {}
def lin(c): return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c)
def mat(name, col=(.8, .8, .8), rough=.5, metal=0, emit=0, bump=0, bs=30, vcol=False, coat=0, trans=0, var=0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Transmission Weight'].default_value = trans; c = (*lin(col), 1); b.inputs['Base Color'].default_value = c
    if vcol: a = N.new('ShaderNodeVertexColor'); a.layer_name = 'C'; L.new(a.outputs['Color'], b.inputs['Base Color']); src = a.outputs['Color']
    if var:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = bs * .5; t.inputs['Detail'].default_value = 6; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = var; r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .65; r.color_ramp.elements[0].color = (.25, .22, .2, 1); L.new(t.outputs['Fac'], r.inputs['Fac'])
        if vcol: L.new(src, x.inputs[6])
        else: x.inputs[6].default_value = c
        L.new(r.outputs['Color'], x.inputs[7]); L.new(x.outputs[2], b.inputs['Base Color'])
    if bump: t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = bs; t.inputs['Detail'].default_value = 8; q = N.new('ShaderNodeBump'); q.inputs['Strength'].default_value = bump; q.inputs['Distance'].default_value = .01; L.new(t.outputs['Fac'], q.inputs['Height']); L.new(q.outputs['Normal'], b.inputs['Normal'])
    if emit: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    MATS[name] = m; return m
def wood(name, c, scale=1, rough=.45):
    if name in MATS: return MATS[name]
    m = mat(name, c, rough, coat=.15); N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2 * scale, 14 * scale, 14 * scale); t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 3; t.inputs['Detail'].default_value = 10; t.inputs['Distortion'].default_value = 1.2; r = N.new('ShaderNodeValToRGB'); d = lin(c); r.color_ramp.elements[0].color = (d[0] * .45, d[1] * .40, d[2] * .36, 1); r.color_ramp.elements[1].color = (d[0] * 1.35, d[1] * 1.3, d[2] * 1.25, 1); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .70; L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], t.inputs['Vector']); L.new(t.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color']); q = N.new('ShaderNodeBump'); q.inputs['Strength'].default_value = .15; L.new(t.outputs['Fac'], q.inputs['Height']); L.new(q.outputs['Normal'], b.inputs['Normal']); return m
class Geo:  # accumulatore: molte forme in una mesh con colore per vertice
    def __init__(s): s.v, s.f, s.c, s.sm = [], [], [], []
    def add(s, v, f, c, sm=False): n = len(s.v); s.v += [tuple(p) for p in v]; s.f += [tuple(i + n for i in q) for q in f]; s.c += [(*lin(c), 1)] * len(v) if not isinstance(c, list) else [(*lin(x), 1) for x in c]; s.sm += [sm] * len(f)
    def box(s, c, d, col, yaw=0, tilt=0, bev=0):
        x, y, z = d[0] / 2, d[1] / 2, d[2] / 2; M = Matrix.Translation(c) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y')
        if bev:
            b = min(bev, x * .9, y * .9, z * .9); pts = []; [pts.append((sx * (x - (0 if a == 0 else b)), sy * (y - (0 if a == 1 else b)), sz * (z - (0 if a == 2 else b)))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for a in range(3)]
            import bmesh; bm = bmesh.new(); [bm.verts.new(p) for p in pts]; r = bmesh.ops.convex_hull(bm, input=bm.verts); bm.verts.index_update(); vs = [M @ v.co for v in bm.verts]; fs = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); s.add(vs, fs, col); return
        s.add([M @ Vector(p) for p in ((-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], col)
    def lathe(s, c, prof, col, n=20, sx=1, sy=1, yaw=0, tilt=(0, 0)):
        M = Matrix.Translation(c) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y'); v = [M @ Vector((math.cos(i / n * math.tau) * r * sx, math.sin(i / n * math.tau) * r * sy, z)) for r, z in prof for i in range(n)]; f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)]; s.add(v, f, col if not isinstance(col, list) else [x for x in col for _ in range(n)], True)
    def blob(s, c, d, col, yaw=0, nz=.12, seed=0, n=18, m=12, bend=0, taper=0, top=None):
        vs = []; cs = []
        for j in range(m + 1):
            for i in range(n):
                a, b = i / n * math.tau, j / m * math.pi; p = Vector((math.cos(b), math.sin(b) * math.cos(a), math.sin(b) * math.sin(a))); q = 1 + nz * noise.fractal(p * 2.2 + Vector((seed, seed * .7, 1)), .7, 2.1, 4); x, y, z = p.x * d[0] / 2 * q, p.y * d[1] / 2 * q * (1 - taper * p.x ** 2), p.z * d[2] / 2 * q * (1 - taper * p.x ** 2); z = max(z, -d[2] * .34); y += bend * (p.x ** 2) * d[1]; k = .5 + .5 * noise.noise(p * 5 + Vector((seed, 0, 0))); t = top if top and p.z > .55 and abs(math.sin(p.x * 7)) > .86 else col; cs.append(tuple(min(1, e * (.72 + .5 * k) * (.8 + .25 * p.z)) for e in t)); vs.append(Vector(c) + Matrix.Rotation(yaw, 3, 'Z') @ Vector((x, y, z + d[2] * .34)))
        s.add(vs, [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m) for i in range(n)], cs, True)
    def make(s, m, name='g'):
        if not s.v: return
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); a = me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.array(s.c, np.float32).ravel()); me.polygons.foreach_set('use_smooth', s.sm); me.materials.append(m); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o
def B(m, c, d, yaw=0, bev=.004): g = Geo(); g.box(c, d, (1, 1, 1), yaw, 0, bev); return g.make(m)
def light(c, d, col, w, rot=(0, 0, 0)): l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = d; l.energy = w; l.color = col; o = bpy.data.objects.new('l', l); o.location = c; o.rotation_euler = rot; S.collection.objects.link(o)
def spot(c, t, col, w, ang=60): l = bpy.data.lights.new('s', 'SPOT'); l.energy = w; l.color = col; l.spot_size = math.radians(ang); l.spot_blend = .6; l.shadow_soft_size = .04; o = bpy.data.objects.new('s', l); o.location = c; o.rotation_euler = (Vector(t) - Vector(c)).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(o)
def text(s, c, h, m, yaw=0, font=None, ex=.004): t = bpy.data.curves.new('t', 'FONT'); t.body = s; t.size = h; t.align_x = 'CENTER'; t.align_y = 'CENTER'; t.extrude = ex; f = f'/home/user/real-strike-1v1/tools/fonts/{font}' if font else ''; t.font = bpy.data.fonts.load(f) if f and os.path.exists(f) else t.font; t.materials.append(m); o = bpy.data.objects.new('t', t); o.location = c; o.rotation_euler = (math.pi / 2, 0, yaw); S.collection.objects.link(o)
# stanza: vista frontale 4,2 x 2,1 m, parete di fondo a y=0, vetrina verso -y
W, H = 4.2, 2.1; VC = mat('vc', rough=.42, vcol=True, coat=.1); VM = mat('vm', rough=.85, vcol=True)
def room(wall, floor, ceil): B(wall, (0, .06, H / 2 + .3), (7, .1, 3.2)); B(floor, (0, -2, -.05), (8, 5, .1)); B(ceil, (0, -2, 2.62), (8, 5, .06)); B(wall, (-3.0, -2, 1.3), (.1, 5, 3)); B(wall, (3.0, -2, 1.3), (.1, 5, 3))
def case(x, w, z0, z1, n, m, depth=.32, back=None, item=None, th=.022):  # mobile a ripiani
    y = -depth / 2 - .01; [B(m, (x + s * (w / 2 - th / 2), y, (z0 + z1) / 2), (th, depth, z1 - z0)) for s in (-1, 1)]; [B(m, (x, y, z0 + (z1 - z0) * i / n), (w - th * 2, depth, th)) for i in range(n + 1)]; back and B(back, (x, -.015, (z0 + z1) / 2), (w, .01, z1 - z0)); h = (z1 - z0) / n; item and [item(x - w / 2 + th + .01, x + w / 2 - th - .01, z0 + h * i + th / 2 + .001, h - th - .02, depth) for i in range(n)]
if K == 0:  # farmacia
    wh = mat('bianco', (.93, .95, .95), .25, coat=.3); room(mat('muro', (.86, .92, .90), .6), mat('pav', (.62, .66, .66), .12, var=.12, bs=6), mat('soff', (.95, .95, .95), .8)); G, Gm = Geo(), Geo(); hu = [.0, .04, .10, .33, .42, .55, .60, .64, .78, .93]
    def meds(x0, x1, z, h, dp):
        x = x0
        while x < x1 - .05:
            ty = R.random(); n = int(R.integers(2, 6)); c = hsv(hu[int(R.integers(10))] + U(-.02, .02), U(.45, .9), U(.45, .85))
            if ty < .68:  # scatole con fascia colorata
                w, q = U(.045, .10), h * U(.35, .80)
                for i in range(n):
                    if x + w > x1: break
                    y = -dp + .05 + U(0, .012); G.box((x + w / 2, y, z + q / 2), (w - .004, .07, q), (.95, .95, .93) if ty < .5 else c, U(-.03, .03), bev=.002); b = U(.15, .5); G.box((x + w / 2, y - .036, z + q * b), (w - .006, .002, q * U(.18, .38)), c if ty < .5 else (.95, .95, .93)); G.box((x + w * .4, y - .0365, z + q * min(.88, b + .34)), (w * .5, .002, q * .05), (.25, .28, .32)); x += w
            else:  # flaconi
                r, q = U(.018, .032), h * U(.45, .80)
                for i in range(n):
                    if x + r * 2 > x1: break
                    p = (x + r, -dp + .06 + U(0, .02), z); G.lathe(p, [(0, 0), (r * .96, 0), (r, .004), (r, q * .66), (r * .55, q * .78), (r * .45, q * .80)], c if ty < .85 else (.93, .93, .92), 16); G.lathe(p, [(r * 1.015, q * .16), (r * 1.015, q * .52)], (.95, .95, .93) if ty < .85 else c, 16); G.lathe(p, [(r * .52, q * .79), (r * .52, q * .98), (0, q)], (.92, .92, .92), 14); x += r * 2 + .004
            x += U(.006, .03)
    [case(x, 1.22, .10, 2.02, 6, wh, .30, mat('fondo', (.80, .90, .87), .5), meds) for x in (-1.42, 1.42)]; case(0, 1.50, 1.08, 2.02, 3, wh, .30, MATS['fondo'], meds); gr = mat('verde', (.05, .62, .22), .4, emit=5.5); led = mat('led', (.93, 1, .96), .5, emit=7)
    [B(led, (x, -.33, z), (1.14, .012, .010)) for x in (-1.42, 1.42) for z in (.40, .72, 1.04, 1.36, 1.68, 2.0)]; B(wh, (0, -1.05, .47), (1.46, .55, .94), 0, .03); B(mat('top', (.80, .84, .84), .1, coat=.6), (0, -1.05, .955), (1.56, .62, .03), 0, .012); B(gr, (0, -1.335, .50), (.40, .02, .13)); B(gr, (0, -1.335, .50), (.13, .02, .40)); dk = mat('schermo', (.05, .06, .07), .2); B(dk, (.42, -1.0, 1.16), (.34, .02, .22), .25); B(dk, (.42, -.98, 1.0), (.04, .04, .12)); Gm.lathe((-.45, -1.1, .97), [(0, 0), (.055, 0), (.06, .11), (.05, .115), (0, .115)], (.9, .9, .9)); [Gm.box((-.52 + i * .035, -1.1 + (i % 2) * .03, 1.09), (.028, .02, .09), hsv(hu[i * 3 % 10], .7, .8), i * .3) for i in range(5)]; G.make(VC); Gm.make(VC); light((0, -1.6, 2.55), (3.6, 1.2), (.93, 1, .97), 62); light((0, -3.4, 2.0), (3, 1), (1, 1, 1), 26, (1.0, 0, 0))
elif K == 1:  # abbigliamento
    wd = wood('noce', (.46, .29, .17)); br = mat('ottone', (.80, .60, .30), .22, 1); room(mat('muro', (.80, .72, .62), .8, bump=.2, bs=60), wood('parquet', (.48, .32, .20), .6, .25), mat('soff', (.9, .87, .82), .8)); G = Geo(); pal = [(.16, .19, .27), (.45, .12, .12), (.72, .66, .55), (.22, .28, .20), (.60, .40, .22), (.82, .80, .76), (.13, .13, .14), (.32, .38, .46), (.62, .48, .42), (.36, .20, .16)]
    def garment(x, z, w, h, c, y, coat=False, yaw=0):  # abito appeso visto di taglio/frontale con pieghe
        n, mv = 26, 14; vs, fs, cs = [], [], []; ph = U(0, 9)
        for j in range(mv + 1):
            v = j / mv; ww = w * (.10 + .90 * min(1, v / .13) ** .7) * (1 + .12 * v); zt = z - h * v
            for i in range(n + 1): u = i / n * 2 - 1; fo = .010 * math.sin(u * 9 + ph) * v + .007 * math.sin(u * 17 + ph * 2) * v; vs.append(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z') @ Vector((u * ww / 2, -.05 * (1 - u * u) - fo, zt - .04 * abs(u) ** 2 * (v < .2)))); k = .85 + 9 * fo; cs.append(tuple(max(0, min(1, q * k * (.55 if coat and abs(u) < .012 else 1))) for q in c))
        for j in range(mv): fs += [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for i in range(n)]
        G.add(vs, fs, cs, True)
        for s in (-1, 1): a = Vector((s * w * .46, -.02, z - .06)); G.lathe(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z') @ a, [(.030, 0), (.045, -.08), (.042, -h * .62), (.036, -h * .66)], tuple(q * .9 for q in c), 10, tilt=(0, s * .10))
    for x0, x1, zr in ((-2.05, -.95, 1.86), (1.0, 2.05, 1.86)):  # stender a muro
        n = 13; Gb = Geo(); Gb.lathe((x0, -.24, zr), [(.011, 0), (.011, x1 - x0)], (1, 1, 1), 12, tilt=(0, math.pi / 2)); [Gb.lathe((x, -.24, zr), [(.008, 0), (.008, .24)], (1, 1, 1), 8, tilt=(-math.pi / 2, 0)) for x in (x0 + .05, x1 - .05)]; Gb.make(br); [garment(x0 + .09 + i * (x1 - x0 - .18) / (n - 1), zr - .05, .40, U(.62, .98), pal[int(R.integers(10))], -.24, R.random() < .4, 1.18 + U(-.08, .08)) for i in range(n)]; B(wd, ((x0 + x1) / 2, -.17, .52), (x1 - x0, .34, .035)); [G.box((x0 + .16 + i * .26, -.20, .55 + .021 * (j + .5)), (.22, .26, .019), pal[(i * 3 + j * int(R.integers(1, 3))) % 10], U(-.03, .03), bev=.008) for i in range(4) for j in range(int(R.integers(3, 8)))]; [[G.box((x0 + .17 + i * .3 + s * .05, -.21, .045 + 0), (.085, .27, .07), pal[(i * 2 + 6) % 10], .04 * s, bev=.03) for s in (-1, 1)] for i in range(4)]; B(wd, ((x0 + x1) / 2, -.17, .02), (x1 - x0, .36, .04))
    def bust(x, y, c, c2, skirt=False):  # manichino sartoriale
        lin_ = (.80, .74, .64); G.lathe((x, y, 0), [(.17, 0), (.17, .012), (.05, .03), (.018, .05), (.016, .86)], (.30, .20, .13), 20); pr = [(.115, .80), (.165, .86), (.178, .95), (.150, 1.10), (.140, 1.17), (.172, 1.34), (.180, 1.42), (.165, 1.50), (.085, 1.56), (.052, 1.60), (.050, 1.67), (.0, 1.69)]; G.lathe((x, y, 0), pr, lin_, 28, 1, .66); G.lathe((x, y, 1.69), [(.03, 0), (.036, .02), (.02, .045), (0, .05)], (.30, .20, .13), 16)
        n, mv = 60, 18; vs, fs, cs = [], [], []; P0 = [(.095, 1.565), (.185, 1.515), (.196, 1.42), (.186, 1.32), (.162, 1.16), (.186, .98), (.215, .80), (.245, .60)]; ph = U(0, 9)
        for j in range(mv + 1):
            v = j / mv * (len(P0) - 1); a = int(min(v, len(P0) - 2)); t = v - a; r, z = [P0[a][q] * (1 - t) + P0[a + 1][q] * t for q in (0, 1)]
            for i in range(n): an = i / n * math.tau; fo = .009 * (j / mv) ** 1.5 * (math.sin(an * 11 + ph) + .6 * math.sin(an * 19 + ph)); f = math.cos(an + math.pi / 2); op = f > .985; vs.append((x + math.cos(an) * (r + fo), y + math.sin(an) * (r + fo) * .72, z)); cs.append(tuple(max(0, min(1, q * (.86 + 14 * fo) * (.35 if op else 1))) for q in (c2 if (f > .90 and z > 1.36) else c)))
        G.add(vs, [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(mv) for i in range(n)], cs, True)
        for s in (-1, 1): G.lathe((x + s * .175, y, 1.50), [(.02, .03), (.062, .0), (.060, -.25), (.050, -.52), (.046, -.56)], c, 16, tilt=(0, s * .16))
        [G.lathe((x + .02, y - .142 - .012 * i, 1.30 - i * .13), [(0, 0), (.011, 0), (.011, .004), (0, .005)], (.7, .55, .3), 10, tilt=(math.pi / 2, 0)) for i in range(4)]
    bust(-.52, -.95, (.52, .13, .13), (.85, .82, .76)); bust(.06, -1.10, (.14, .20, .33), (.80, .78, .74)); bust(.62, -.92, (.70, .60, .45), (.22, .22, .25)); G.make(mat('stoffa', rough=.92, vcol=True, bump=.25, bs=400)); B(mat('specchio', (.9, .9, .9), .03, 1), (0, -.02, 1.22), (.86, .01, 1.7)); fr = [(0, 2.09, .92, .05), (0, .36, .92, .05)]; [B(br, (x, -.03, z), (w, .03, h)) for x, z, w, h in fr]; [B(br, (s * .445, -.03, 1.22), (.03, .03, 1.75)) for s in (-1, 1)]; [spot((x, -2.1, 2.52), (x * .92, -.6, 1.2), (1, .84, .62), 130, 62) for x in (-1.7, -.9, 0, .9, 1.7)]; light((0, -3, 2.4), (3.5, 1), (1, .86, .68), 62, (.9, 0, 0)); light((0, -.8, 2.55), (3.6, .5), (1, .88, .72), 40)
elif K == 2:  # forno
    wd = wood('rovere', (.50, .32, .17)); dkw = wood('scuro', (.28, .17, .10)); tl = mat('piastrelle', (.86, .82, .74), .22, coat=.4); room(tl, mat('pav', (.42, .30, .22), .3, var=.4, bs=5), mat('soff', (.85, .78, .66), .9)); g = Geo(); [g.box((-3 + i * .152 + (j % 2) * .076, .008, j * .076), (.146, .012, .070), tuple(q * U(.92, 1.04) for q in (.88, .85, .78)), bev=.004) for i in range(41) for j in range(34)]; g.make(mat('pt', rough=.15, vcol=True, coat=.5)); G = Geo()
    def bread(x0, x1, z, h, dp):
        x = x0 + .02; ty = int(R.integers(4))
        while x < x1 - .10:
            c = (U(.62, .80), U(.36, .46), U(.14, .22)); s = U(0, 99)
            if ty == 0: w = U(.20, .25); G.blob((x + w / 2, -.17 + U(-.02, .02), z), (w, w * .92, .14), c, U(0, 3), .10, s, 22, 14, top=(.93, .82, .62)); x += w * .97
            elif ty == 1: w = .075; G.blob((x + w / 2, -.17, z + U(0, .01)), (.34, .075, .068), c, math.pi / 2 + U(-.06, .06), .08, s, 14, 18, taper=.35, top=(.94, .84, .66)); G.blob((x + w / 2 + .02, -.17, z + .052), (.33, .072, .065), c, math.pi / 2 + U(-.1, .1), .08, s + 3, 14, 18, taper=.35, top=(.94, .84, .66)); x += w
            elif ty == 2: w = U(.28, .33); G.blob((x + w / 2, -.18, z), (w, .15, .14), c, U(-.08, .08), .09, s, 18, 18, taper=.15, top=(.95, .85, .66)); x += w * 1.02
            else: w = U(.095, .11); [G.blob((x + w / 2 + U(-.01, .01), -.10 - k * .095, z + (k % 2) * .02), (w, w, .075), (c[0] * 1.05, c[1] * 1.1, c[2]), U(0, 3), .07, s + k, 14, 10) for k in range(2)]; x += w * .98
            if R.random() < .16: ty = int(R.integers(4)); x += .05
    case(0, 3.96, 1.04, 2.06, 3, wd, .36, None, bread, .03); [B(wd, (x, -.18, 1.55), (.03, .34, 1.02)) for x in (-.98, 0, .98)]
    B(dkw, (0, -1.12, .20), (3.9, .62, .40)); B(dkw, (0, -.86, .62), (3.9, .10, .60)); B(mat('marmo', (.90, .88, .84), .12, coat=.5, var=.18, bs=4), (0, -1.08, .985), (3.96, .58, .035), 0, .008); B(wd, (0, -1.415, .06), (3.9, .02, .10)); gl = mat('vetro', (1, 1, 1), .02, trans=1); light((0, -1.36, .945), (3.7, .05), (1, .84, .60), 30, (.35, 0, 0)); light((0, -1.36, .665), (3.7, .03), (1, .84, .60), 14, (.35, 0, 0)); [B(MATS['rovere'], (x, -1.42, .69), (.035, .03, .56)) for x in (-1.94, -.65, .65, 1.94)]; pl = mat('vassoio', (.75, .76, .77), .25, 1); led = mat('led', (1, .86, .62), .5, emit=10); B(led, (0, -1.38, .955), (3.8, .012, .010))
    for z, y in ((.42, -1.24), (.70, -1.16)):
        B(gl if z > .5 else pl, (0, y, z), (3.84, .30, .010), 0, 0); x = -1.86; ty = int(R.integers(4))
        while x < 1.80:
            c = (U(.72, .86), U(.42, .54), U(.16, .24)); s = U(0, 99)
            if ty == 0: G.blob((x + .06, y, z + .008), (.15, .062, .068), c, math.pi / 2 + U(-.2, .2), .10, s, 14, 14, bend=-.55, taper=.6, top=(.50, .26, .10)); x += .085
            elif ty == 1: [G.lathe((x + .045, y - .07 + k * .13, z + .006), [(0, 0), (.032, 0), (.043, .026), (.040, .030), (0, .028)], [(.70, .46, .22)] * 3 + [hsv([.98, .08, .13, .95][int(s + k) % 4], .85, .75)] * 2, 18) for k in range(2)]; x += .098
            elif ty == 2: [G.blob((x + .05, y - .07 + k * .13, z + .006), (.095, .10, .072), (.42, .24, .13) if s > 50 else c, s, .08, s + k, 14, 10, top=(.93, .9, .86)) for k in range(2)]; x += .105
            else: G.box((x + .06, y, z + .036), (.105, .20, .055), (.90, .82, .66), 0, bev=.006); G.box((x + .06, y, z + .068), (.106, .202, .012), hsv([.97, .06, .11][int(s) % 3], .7, .62), 0, bev=.004); x += .125
            if R.random() < .12: ty = int(R.integers(4)); x += .05
    sl = mat('lavagna', (.06, .07, .065), .8, var=.3, bs=3); [B(sl, (x, -1.40, 1.16), (.16, .012, .10), 0) for x in (-1.5, -.5, .8, 1.6)]; chalk = mat('gesso', (.92, .90, .84), .9); [text(s, (x, -1.409, 1.155), .027, chalk, ex=0) for s, x in (('CORNETTI', -1.5), ('CROSTATE', -.5), ('PANE 2,80', .8), ('FOCACCIA', 1.6))]
    [(G.lathe((x, -1.02, 1.0), [(.10, 0), (.13, .10), (.135, .11), (.125, .11), (.095, .012), (0, .012)], (.62, .44, .24), 26), [G.blob((x + U(-.05, .05), -1.02 + U(-.05, .05), 1.03 + k * .018), (.10, .085, .07), (U(.66, .8), U(.4, .5), .2), U(0, 3), .08, k + x, 14, 10) for k in range(5)]) for x in (-1.05, 1.2)]; G.make(mat('crosta', rough=.62, vcol=True, bump=.45, bs=90, coat=.12)); sh = mat('paralume', (.10, .10, .10), .35, .6); inn = mat('lampadina', (1, .78, .46), .5, emit=60)
    for x in (-1.35, 0, 1.35): g = Geo(); g.lathe((x, -1.05, 1.84), [(.15, 0), (.145, .02), (.09, .11), (.03, .15), (.012, .17), (.006, .18), (.006, .8)], (1, 1, 1), 28); g.make(sh); g = Geo(); g.lathe((x, -1.05, 1.87), [(0, -.02), (.03, 0), (.03, .04), (0, .06)], (1, 1, 1), 16); g.make(inn); spot((x, -1.05, 1.85), (x, -1.0, 0), (1, .74, .42), 42, 118)
    light((0, -2.6, 2.5), (3.6, .8), (1, .82, .58), 120, (.75, 0, 0)); light((0, -.62, 2.5), (3.7, .3), (1, .82, .56), 60, (-.45, 0, 0)); light((0, -3.6, 1.2), (3.6, 1.6), (1, .84, .62), 45, (math.pi / 2, 0, 0))
else:  # libreria
    wd = wood('noce', (.40, .25, .14)); room(mat('muro', (.60, .52, .42), .9), wood('parquet', (.44, .30, .19), .6, .3), mat('soff', (.75, .68, .58), .9)); G = Geo(); pal = [(.48, .12, .10), (.12, .20, .34), (.14, .28, .20), (.72, .64, .48), (.20, .18, .17), (.62, .42, .16), (.80, .78, .72), (.34, .16, .26), (.18, .34, .40), (.70, .30, .14), (.40, .42, .30), (.85, .72, .30)]
    def books(x0, x1, z, h, dp):
        x = x0
        while x < x1 - .035:
            if R.random() < .035 and x < x1 - .22: n = int(R.integers(3, 6)); [G.box((x + .10, -.17 + U(-.01, .01), z + .014 + i * .029), (.20, .15, .027), pal[int(R.integers(12))], U(-.06, .06), bev=.002) for i in range(n)]; x += .225; continue
            if R.random() < .04 and x < x1 - .16: c = pal[int(R.integers(12))]; q = h * U(.72, .84); G.box((x + .075, -.22, z + q / 2), (.14, .022, q), c, U(-.05, .05), .0, .002); G.box((x + .075, -.2325, z + q * .70), (.10, .003, q * .13), (.92, .88, .78)); G.box((x + .075, -.2325, z + q * .30), (.09, .003, q * .34), tuple(min(1, e * 1.8 + .1) for e in c)); x += .155; continue
            n = int(R.integers(1, 7)); ser = R.random() < .35; c = pal[int(R.integers(12))]; w0, q0 = U(.016, .044), h * U(.62, .92)
            for i in range(n):
                w, q, d = (w0, q0, .15) if ser else (U(.014, .046), h * U(.58, .94), U(.12, .20)); cc = c if ser else pal[int(R.integers(12))]; cc = tuple(min(1, e * U(.85, 1.15)) for e in cc)
                if x + w > x1: break
                y = -dp + d / 2 + .035 + U(0, .012); lean = U(-.02, .02); G.box((x + w / 2, y, z + q / 2), (w - .0015, d, q), cc, 0, lean, .003); lc = (.90, .84, .66) if sum(cc) < 1.7 else (.16, .14, .13); fy = y - d / 2 - .0008; [G.box((x + w / 2, fy, z + q * a), (w * .80, .0016, q * b), lc, 0, lean) for a, b in ((.82, .010), (.14, .010))]; G.box((x + w / 2, fy, z + q * .54), (w * .34, .0016, q * U(.20, .36)), lc, 0, lean); R.random() < .5 and G.box((x + w / 2, fy, z + q * .22), (w * .5, .0016, q * .035), lc, 0, lean); x += w
            x += U(0, .006) if R.random() < .8 else U(.02, .06)
    [case(x, 1.03, .06, 2.06, 6, wd, .28, wood('scuro', (.24, .15, .09)), books, .026) for x in (-1.575, -.525, .525, 1.575)]; B(wd, (0, -.17, 2.09), (4.3, .36, .06), 0, .01); led = mat('led', (1, .82, .56), .5, emit=5); [B(led, (x, -.285, .06 + 2.0 * i / 6 - .018), (.96, .008, .006)) for x in (-1.575, -.525, .525, 1.575) for i in range(1, 7)]
    for x, n in ((-1.05, 4), (1.02, 4)):  # tavoli con pile di libri
        B(wd, (x, -1.15, .70), (1.10, .62, .045), 0, .008); [B(wd, (x + a * .49, -1.15 + b * .25, .34), (.05, .05, .68)) for a in (-1, 1) for b in (-1, 1)]
        for i in range(n):
            c = pal[int(R.integers(12))]; bx, k = x - .39 + i * .26, int(R.integers(3, 9)); [G.box((bx + U(-.006, .006), -1.22, .737 + j * .027), (.17, .24, .025), c, U(-.05, .05), bev=.002) for j in range(k)]; [G.box((bx + U(-.006, .006), -1.342, .737 + j * .027), (.13, .003, .008), (.9, .86, .74)) for j in range(k)]; c2 = pal[int(R.integers(12))]; G.box((bx, -1.0, .85), (.16, .02, .23), c2, U(-.1, .1), 0, .002); G.box((bx, -1.012, .90), (.11, .004, .035), (.93, .9, .8)); G.box((bx, -1.012, .82), (.10, .004, .09), tuple(min(1, e * 1.6 + .12) for e in c2))
    lad = wood('scala', (.55, .36, .20)); [B(lad, (.02 + s * .19, -.52, 1.05), (.035, .06, 2.1), 0) for s in (-1, 1)]; [B(lad, (.02, -.52, .25 + i * .28), (.35, .05, .025)) for i in range(7)]; G.make(mat('libri', rough=.55, vcol=True, bump=.12, bs=200)); [spot((x, -2.0, 2.54), (x, -.2, 1.1), (1, .80, .54), 190, 66) for x in (-1.6, -.55, .55, 1.6)]; light((0, -2.8, 2.45), (3.6, .9), (1, .84, .62), 100, (.85, 0, 0)); light((0, -3.6, 1.0), (3.6, 1.6), (1, .84, .64), 50, (math.pi / 2, 0, 0))
# camera frontale lontana: poca prospettiva, bordi puliti
c = bpy.data.cameras.new('c'); c.lens_unit = 'FOV'; D = 7.2; c.angle = 2 * math.atan(W * 1.0 / 2 / (D - .5)); o = bpy.data.objects.new('c', c); o.location = (0, -D, H / 2 + .02); o.rotation_euler = (math.pi / 2, 0, 0); S.collection.objects.link(o); S.camera = o; w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .45, .4, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .12
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = SPP; S.cycles.use_denoising = True; S.cycles.max_bounces = 6; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False; S.cycles.sample_clamp_indirect = 4; S.render.resolution_x = RW; S.render.resolution_y = RW // 2; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = float(os.environ.get('EXP', 0)); S.render.filepath = DST; S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('TH', 4)); bpy.ops.render.render(write_still=True); print('OK', K, DST)
