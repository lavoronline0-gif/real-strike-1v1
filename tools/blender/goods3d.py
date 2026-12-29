# Merce per scaffali, frigoriferi ed edicola: 8 file da 2,7 x 0,34 m di prodotti 3D con etichette, calcolate con Cycles (0-4 alimentari, 5-7 riviste).
# Uso: python goods3d.py <fila> <campioni> <uscita.png> [larghezza]   → poi  python goods3d.py join
import sys, math, os, numpy as np, colorsys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = '/opt/build/goods/'; os.makedirs(OUT, exist_ok=True); FT = '/opt/assets-src/fonts/'; CV = '/opt/build/covers/'
if sys.argv[1] == 'join':
    im = Image.new('RGB', (2048, 2048)); [im.paste(Image.open(f'{OUT}g{k}.png').convert('RGB').resize((2048, 256), Image.LANCZOS), (0, k * 256)) for k in range(8)]
    o = '/home/user/real-strike-1v1/client/static/maps/city/goods_c.webp'; im.save(o, quality=82, method=6); print('merce', os.path.getsize(o) // 1024, 'KB'); sys.exit()
import bpy
from mathutils import Matrix, Vector, noise
K, SPP, DST = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; RW = int(sys.argv[4]) if len(sys.argv) > 4 else 2048; R = np.random.default_rng(70 + K); U = lambda a, b: float(R.uniform(a, b)); PK = lambda l: l[int(R.integers(len(l)))]
hsv = lambda h, s, v: tuple(int(255 * max(0, min(1, x))) for x in colorsys.hsv_to_rgb(h % 1, max(0, min(1, s)), v)); F = lambda n, z: ImageFont.truetype(FT + n, max(8, int(z))); lin = lambda c: tuple(((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4)) for x in [q / 255 for q in c])
# ---- etichette ----
def ball(im, cx, cy, rx, ry, c, hl=.9, rot=0):  # sfera/ellissoide ombreggiato
    W, H = im.size; r = int(max(rx, ry) * 1.1) + 2; x0, y0, x1, y1 = max(0, int(cx - r)), max(0, int(cy - r)), min(W, int(cx + r)), min(H, int(cy + r))
    if x1 <= x0 or y1 <= y0: return
    a = np.asarray(im.crop((x0, y0, x1, y1)), np.float32).copy(); yy, xx = np.mgrid[y0:y1, x0:x1]; dx, dy = xx - cx, yy - cy; q, s = math.cos(rot), math.sin(rot); u, v = (dx * q + dy * s) / rx, (-dx * s + dy * q) / ry; d = u * u + v * v; z = np.sqrt(np.clip(1 - d, 0, 1)); L = np.clip(-.45 * (dx / rx) - .60 * (dy / ry) + .66 * z, 0, 1.2); sp = np.clip(-.35 * u - .5 * v + .79 * z, 0, 1) ** 40 * hl; col = np.array(c, np.float32)[None, None] * (.28 + .85 * L[..., None]) + 255 * sp[..., None]; m = np.clip((1 - d) * max(rx, ry) * .5, 0, 1)[..., None]; im.paste(Image.fromarray(np.clip(a * (1 - m) + col * m, 0, 255).astype(np.uint8)), (x0, y0))
def pic(im, kind, cx, cy, s):
    if kind == 'pomodoro': [ball(im, cx + a * s, cy + b * s, s * .42, s * .39, (206, 38, 24)) for a, b in ((-.38, .12), (.40, .10), (0, -.18))]; d = ImageDraw.Draw(im); [d.polygon([(cx + math.cos(k * 1.257) * s * .26, cy - s * .42 + math.sin(k * 1.257) * s * .14), (cx + s * .05, cy - s * .46), (cx - s * .05, cy - s * .40)], fill=(52, 122, 40)) for k in range(5)]
    elif kind == 'pasta': [(lambda t, a, b: ball(im, cx + a, cy + b, s * .40, s * .11, (232, 186, 92), .4, t))(R.uniform(-1, 1), U(-.5, .5) * s, U(-.36, .36) * s) for _ in range(16)]
    elif kind == 'biscotto':
        for a, b in ((-.34, .14), (.36, .16), (.02, -.16)): ball(im, cx + a * s, cy + b * s, s * .40, s * .36, (196, 134, 72), .1); [ball(im, cx + a * s + U(-.24, .24) * s, cy + b * s + U(-.22, .22) * s, s * .05, s * .045, (62, 34, 20), .5) for _ in range(8)]
    elif kind == 'caffe': ball(im, cx, cy + s * .1, s * .62, s * .40, (246, 244, 238), .4); ball(im, cx, cy - s * .04, s * .48, s * .22, (92, 50, 24), .2); ball(im, cx, cy - s * .05, s * .30, s * .12, (190, 136, 84), .1); [ball(im, cx + U(-.8, .8) * s, cy + U(.38, .60) * s, s * .10, s * .07, (74, 40, 22), .7, U(0, 3)) for _ in range(9)]
    elif kind == 'patatine': [ball(im, cx + U(-.55, .55) * s, cy + U(-.36, .36) * s, s * .30, s * .19, (240, 190, 66), .15, U(0, 3)) for _ in range(12)]
    elif kind == 'arancia': [ball(im, cx + a * s, cy + b * s, s * .42, s * .42, (244, 138, 22)) for a, b in ((-.34, .1), (.34, .1), (0, -.2))]
    elif kind == 'oliva': [ball(im, cx + U(-.5, .5) * s, cy + U(-.3, .3) * s, s * .19, s * .15, (108, 124, 40), .9, U(0, 3)) for _ in range(9)]
    elif kind == 'miele': ball(im, cx, cy, s * .52, s * .52, (232, 154, 26)); d = ImageDraw.Draw(im); [d.regular_polygon((cx + a * s, cy + b * s, s * .13), 6, outline=(255, 226, 150), width=max(1, int(s * .02))) for a, b in ((0, 0), (.23, .12), (-.23, .12), (0, .26), (.23, -.14), (-.23, -.14), (0, -.26))]
    elif kind == 'latte': [ball(im, cx + a * s, cy + b * s, r * s, r * s, (252, 252, 255), .2) for a, b, r in ((0, .1, .42), (-.4, .2, .24), (.42, .16, .22), (-.18, -.3, .16), (.26, -.32, .12))]
    elif kind == 'frutti': [ball(im, cx + U(-.5, .5) * s, cy + U(-.34, .34) * s, s * .19, s * .19, PK([(190, 24, 50), (74, 38, 110), (214, 40, 40), (52, 60, 140)])) for _ in range(11)]
    elif kind == 'goccia': [ball(im, cx + U(-.6, .6) * s, cy + U(-.45, .45) * s, r, r * 1.2, (120, 190, 236), 1.4) for r in (s * .26, s * .14, s * .10, s * .08, s * .17)]
    else: [ball(im, cx + U(-.5, .5) * s, cy + U(-.34, .34) * s, s * .16, s * .10, (150, 98, 48), .2, U(0, 3)) for _ in range(16)]
PRD = dict(box=[('PENNE RIGATE', 'pasta', .60), ('FUSILLI', 'pasta', .06), ('RIGATONI', 'pasta', .99), ('FROLLINI', 'biscotto', .08), ('BISCOTTI AL CACAO', 'biscotto', .04), ('RISO ARBORIO', 'grano', .35), ('CEREALI', 'grano', .12), ('MUESLI', 'frutti', .80), ('CRACKERS', 'grano', .58), ('FETTE TOSTATE', 'grano', .07), ('CAFFÈ IN CIALDE', 'caffe', .02)],
    can=[('PELATI', 'pomodoro', .99), ('OLIVE VERDI', 'oliva', .24), ('CECI', 'grano', .10), ('POLPA FINE', 'pomodoro', .33), ('LENTICCHIE', 'grano', .55), ('PESCHE', 'arancia', .08)],
    jar=[('CONFETTURA', 'frutti', .95), ('MIELE', 'miele', .11), ('OLIVE', 'oliva', .24), ('SUGO PRONTO', 'pomodoro', .33), ('CREMA AL CACAO', 'caffe', .03)],
    pet=[('ACQUA MINERALE', 'goccia', .56), ('ACQUA FRIZZANTE', 'goccia', .50), ('ARANCIATA', 'arancia', .08), ('COLA', 'caffe', .0), ('TÈ AI FRUTTI', 'frutti', .93)],
    glass=[('OLIO EXTRAVERGINE', 'oliva', .24), ('PASSATA', 'pomodoro', .33), ('LATTE INTERO', 'latte', .58)],
    bag=[('CHIPS CLASSICHE', 'patatine', .14), ('CHIPS PAPRIKA', 'patatine', .0), ('CAFFÈ MACINATO', 'caffe', .02), ('MINI FROLLINI', 'biscotto', .09), ('CHIPS LIME', 'patatine', .28)],
    carton=[('LATTE FRESCO', 'latte', .60), ("SUCCO D'ARANCIA", 'arancia', .08), ('SUCCO AI FRUTTI', 'frutti', .92), ('LATTE SENZA LATTOSIO', 'latte', .48)])
BR = ["SOLE D'ORO", 'MONTECHIARO', 'AURORA', 'NONNA PINA', 'VALDORO', 'RIVA BLU', 'TRE COLLI', 'LA CORTE', 'FRIZZI', 'CROK', 'ALPINA', 'BELSAPORE', 'GRANOVIVO', 'DOLCERIVA', 'BORGO ANTICO', 'PRIMALUCE']; FN = ['Anton-Regular.ttf', 'RussoOne-Regular.ttf', 'Pacifico-Regular.ttf', 'BarlowCondensed-ExtraBoldItalic.ttf', 'BarlowCondensed-Bold.ttf']
def fit(d, t, f, w, h):
    z = h
    while z > 8 and d.textlength(t, font=F(f, z)) > w: z *= .94
    return F(f, z)
def label(W, H, prod, wide=False):
    n, k, hu = prod; hu += U(-.02, .02); dark = R.random() < .45; b0, b1 = (hsv(hu, .82, .62), hsv(hu, .90, .34)) if dark else ((248, 244, 232), hsv(hu, .22, .92)); yy = np.linspace(0, 1, H)[:, None, None]; im = Image.fromarray((np.array(b0)[None, None] * (1 - yy) + np.array(b1)[None, None] * yy).repeat(W, 1).astype(np.uint8)); d = ImageDraw.Draw(im); ac = hsv(hu, .86, .62) if not dark else (252, 246, 226); a2 = hsv(hu + PK([.5, .08, -.08, .33]), .75, .80); f = PK(FN); br = PK(BR); br = br.title() if 'Pacifico' in f else br; st = int(R.integers(3))
    if wide:  # etichetta avvolgente: marchio a sinistra, immagine al centro
        d.rectangle((0, 0, W, H * .10), fill=a2); d.rectangle((0, H * .90, W, H), fill=a2); pic(im, k, W * .5, H * .60, H * .30); d = ImageDraw.Draw(im); q = fit(d, br, f, W * .46, H * .30); d.text((W / 2, H * .24), br, font=q, fill=ac, anchor='mm', stroke_width=0 if dark else 0); q = fit(d, n, FN[4], W * .40, H * .13); d.text((W / 2, H * .84), n, font=q, fill=ac, anchor='mm')
        for x in (W * .06, W * .80): [d.line((x, H * (.24 + i * .055), x + W * U(.06, .14), H * (.24 + i * .055)), fill=ac, width=2) for i in range(10)]
        [d.line((W * .90 + i * 4, H * .60, W * .90 + i * 4, H * .82), fill=(20, 20, 20), width=int(R.integers(1, 4))) for i in range(10)]; return im
    if st == 0: d.polygon([(0, 0), (W, 0), (W, H * .30), (0, H * .42)], fill=a2 if not dark else hsv(hu, .7, .9)); cb = (255, 255, 255)
    elif st == 1: d.ellipse((-W * .2, -H * .16, W * 1.2, H * .36), fill=hsv(hu, .88, .56) if not dark else (250, 244, 226)); cb = (255, 250, 236) if not dark else hsv(hu, .9, .45)
    else: d.rounded_rectangle((W * .08, H * .08, W * .92, H * .32), H * .05, fill=hsv(hu, .9, .50) if not dark else (250, 246, 232), outline=a2, width=max(2, W // 60)); cb = (255, 246, 220) if not dark else hsv(hu, .9, .40)
    q = fit(d, br, f, W * .80, H * .16); d.text((W / 2, H * .185), br, font=q, fill=cb, anchor='mm'); pic(im, k, W * .5, H * .64, W * .36); d = ImageDraw.Draw(im); q = fit(d, n, FN[4], W * .84, H * .085); d.text((W / 2, H * .415), n, font=q, fill=ac, anchor='mm'); d.text((W * .92, H * .955), PK(['500 g', '1 kg', '250 g', '400 g', '330 g']), font=F(FN[4], H * .05), fill=ac, anchor='rm'); [d.rectangle((W * .07, H * (.90 + i * .025), W * U(.25, .45), H * (.908 + i * .025)), fill=ac) for i in range(3)]
    if R.random() < .4: ball(im, W * .84, H * .33, W * .12, W * .12, (226, 34, 30), .3); d = ImageDraw.Draw(im); d.text((W * .84, H * .33), PK(['BIO', '-30%', 'NEW', '100%']), font=F(FN[4], W * .10), fill=(255, 255, 255), anchor='mm')
    return im
def cover(W, H, i):
    fs = sorted(os.listdir(CV)); fn = fs[i % len(fs)]; T = dict(azione='AZIONE', bus='TRASPORTI', citta='METROPOLI', cucina='CUCINA', fontana='ITINERARI', moda='MODA', notte='NOTTE', tattica='TATTICA', taxi='STRADA', viaggi='VIAGGI')[fn[:-4]]; im = Image.open(CV + fn).convert('RGB'); w, h = im.size; r = W / H; cw, chh = (w, w / r) if w / h < r else (h * r, h); x, y = (w - cw) * U(.2, .8), (h - chh) * U(.2, .8); im = im.crop((int(x), int(y), int(x + cw), int(y + chh))).resize((W, H), Image.LANCZOS); a = np.asarray(im, np.float32); a = np.clip((a / 255) ** .72 * U(1.05, 1.25), 0, 1) * 255; im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im); c = PK([(255, 255, 255), (255, 220, 40), (238, 40, 40), (60, 220, 240), (255, 255, 255)]); f = PK(FN[:2] + FN[3:]); q = fit(d, T, f, W * .92, H * .24)
    if R.random() < .4: d.rectangle((0, 0, W, H * .20), fill=PK([(190, 20, 24), (16, 20, 30), (14, 70, 130), (240, 190, 20)])); c = (255, 255, 255)
    d.text((W / 2, H * .105), T, font=q, fill=c, anchor='mm', stroke_width=2, stroke_fill=tuple(int(e * .15) for e in c)); L = ['GUIDA COMPLETA', '50 PAGINE SPECIALI', 'ESCLUSIVO', 'LA PROVA', 'INTERVISTA', 'TUTTE LE NOVITÀ', 'I PIÙ BELLI', 'DA NON PERDERE']; s = PK([0, 1]); y = H * U(.52, .66)
    for k in range(3): t = PK(L); d.text((W * (.06 if s else .94), y), t, font=F(FN[4], H * (.062 if k else .085)), fill=(255, 255, 255) if k else c, anchor='lm' if s else 'rm', stroke_width=2, stroke_fill=(10, 10, 10)); y += H * (.075 if k else .10)
    d.rectangle((W * .74, H * .90, W * .96, H * .97), fill=(255, 255, 255)); [d.line((W * .75 + i * W * .0135, H * .908, W * .75 + i * W * .0135, H * .96), fill=(0, 0, 0), width=int(R.integers(1, 4))) for i in range(15)]; d.text((W * .05, H * .965), PK(['€ 3,50', '€ 4,90', '€ 2,80']), font=F(FN[4], H * .045), fill=(255, 255, 255), anchor='lm'); return im
# ---- scena ----
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; IM = [0]
def mat(col=(200, 200, 200), rough=.4, metal=0, coat=0, img=None):
    m = bpy.data.materials.new('m'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12
    if img is not None: IM[0] += 1; f = f'{OUT}_l{K}_{IM[0]}.png'; img.save(f); t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f); t.image.pack(); os.remove(f); t.extension = 'EXTEND'; L.new(t.outputs['Color'], b.inputs['Base Color'])
    return m
def mesh(v, f, uv, m, sm=True, smooth_angle=None):
    me = bpy.data.meshes.new('g'); me.from_pydata([tuple(p) for p in v], [], f); me.materials.append(m); me.polygons.foreach_set('use_smooth', [sm] * len(f))
    if uv is not None: l = me.uv_layers.new(name='UV'); [setattr(l.data[li], 'uv', uv[me.loops[li].vertex_index]) for li in range(len(me.loops))]
    return me
def put(me, x, y, z, yaw=0, tilt=0, sc=1): o = bpy.data.objects.new('o', me); o.location = (x, y, z); o.rotation_euler = (tilt, 0, yaw); o.scale = (sc,) * 3; S.collection.objects.link(o); return o
def lathe(pr, m, n=40, a0=0, a1=math.tau, uv=False, r=1): V = [(math.sin(a0 + (a1 - a0) * i / n) * q * r, -math.cos(a0 + (a1 - a0) * i / n) * q * r, z) for q, z in pr for i in range(n + 1)]; z0, z1 = pr[0][1], pr[-1][1]; T = [(i / n, (z - z0) / (z1 - z0 + 1e-9)) for q, z in pr for i in range(n + 1)] if uv else None; return mesh(V, [(k * (n + 1) + i, k * (n + 1) + i + 1, (k + 1) * (n + 1) + i + 1, (k + 1) * (n + 1) + i) for k in range(len(pr) - 1) for i in range(n)], T, m)
def boxm(w, d, h, m, mf=None, b=.0025):  # scatola con spigoli smussati; il fronte ha l'etichetta
    import bmesh; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, 'co', Vector((v.co.x * w, v.co.y * d, (v.co.z + .5) * h))) for v in bm.verts]; bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=2, affect='EDGES', profile=.6); me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); me.materials.append(m); me.polygons.foreach_set('use_smooth', [False] * len(me.polygons)); q = None
    if mf: q = mesh([(-w / 2 + b, -d / 2 - .0004, b), (w / 2 - b, -d / 2 - .0004, b), (w / 2 - b, -d / 2 - .0004, h - b), (-w / 2 + b, -d / 2 - .0004, h - b)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], mf, False)
    return [x for x in (me, q) if x]
def bag(w, h, m):
    n, k = 26, 34; V, T, Fc = [], [], []; sd = U(0, 99)
    for j in range(k + 1):
        for i in range(n + 1): u, v = i / n * 2 - 1, j / k * 2 - 1; p = (1 - abs(u) ** 3.2) * max(0, 1 - abs(v) ** 5); wr = noise.fractal(Vector((u * 2.2 + sd, v * 2.6, 0)), 1, 2, 4) * .007 * (.4 + .6 * p) + (.0025 * math.sin(u * 60) if abs(v) > .93 else 0); V.append((u * w / 2 * (1 - .06 * p), -.034 * p - wr, (v + 1) / 2 * h)); T.append(((u + 1) / 2, (v + 1) / 2))
    Fc = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)]; return [mesh(V, Fc, T, m)]
STEEL = mat((205, 207, 210), .22, 1); DK = mat((24, 25, 28), .8)
def make(ty):  # → (mesh, larghezza, altezza, profondita, impilabile)
    pd = PK(PRD[ty])
    if ty == 'box': w, h, d = U(.10, .19), U(.17, .285), .065; im = label(int(1800 * w), int(1800 * h), pd); c = im.resize((1, 1), Image.BOX).getpixel((0, 0)); return boxm(w, d, h, mat(c, .4, 0, .3), mat(img=im, rough=.36, coat=.35)), w, h, d, 1
    if ty == 'can': r, h = .0365, .108; im = label(900, 340, pd, True); return [lathe([(0, 0), (r * .92, 0), (r, .003), (r, .008), (r * .985, .010), (r * .985, h - .010), (r, h - .008), (r, h - .002), (r * .90, h - .001), (r * .88, h - .004), (0, h - .004)], STEEL), lathe([(r * .992, .012), (r * .992, h - .012)], mat(img=im, rough=.30, coat=.5), 48, -math.pi / 2 * 1.02, math.pi / 2 * 1.02, True)], r * 2, h, r * 2, 2
    if ty == 'jar': c = dict(caffe=(58, 28, 14), frutti=(120, 14, 34), miele=(206, 128, 18), oliva=(96, 106, 36), pomodoro=(170, 30, 16))[pd[1]]; r, h = U(.036, .046), U(.105, .15); im = label(420, 420, pd); return [lathe([(0, 0), (r * .9, 0), (r, .006), (r, h * .74), (r * .84, h * .83), (r * .82, h * .86)], mat(c, .06, 0, 1)), lathe([(r * .88, h * .85), (r * .89, h * .86), (r * .89, h * .985), (r * .84, h), (0, h)], mat(PK([(214, 178, 84), (200, 34, 30), (240, 240, 236), (30, 74, 44)]), .28, .7)), lathe([(r * 1.006, h * .12), (r * 1.006, h * .68)], mat(img=im, rough=.45), 28, -.95, .95, True)], r * 2, h, r * 2, 1
    if ty == 'pet': c = dict(goccia=(128, 186, 216), arancia=(238, 124, 14), caffe=(44, 18, 10), frutti=(176, 22, 50))[pd[1]]; r, h = U(.036, .043), U(.255, .30); pr = [(0, 0), (r * .8, 0), (r * .98, .008)] + [(r * (1 - .035 * (i % 2)), .016 + i * .0125) for i in range(6)] + [(r, h * .34), (r, h * .60), (r * .97, h * .64), (r * .95, h * .70), (r * .72, h * .80), (r * .40, h * .885), (r * .34, h * .90), (r * .34, h * .935)]; im = label(900, 300, pd, True); return [lathe(pr, mat(c, .07, 0, 1)), lathe([(r * 1.008, h * .345), (r * 1.008, h * .595)], mat(img=im, rough=.25, coat=.4), 44, -1.62, 1.62, True), lathe([(r * .37, h * .925), (r * .38, h * .93), (r * .38, h * .995), (r * .34, h), (0, h)], mat(PK([(230, 30, 34), (245, 245, 245), (24, 90, 190), (30, 140, 60)]), .35))], r * 2, h, r * 2, 1
    if ty == 'glass': c = dict(oliva=(70, 84, 18), pomodoro=(150, 26, 14), latte=(240, 240, 236))[pd[1]]; r, h = U(.032, .037), U(.25, .295); im = label(420, 420, pd); return [lathe([(0, 0), (r * .92, 0), (r, .005), (r, h * .60), (r * .93, h * .67), (r * .55, h * .76), (r * .38, h * .82), (r * .36, h * .93)], mat(c, .05, 0, 1)), lathe([(r * 1.006, h * .12), (r * 1.006, h * .52)], mat(img=im, rough=.5), 28, -1.05, 1.05, True), lathe([(r * .41, h * .84), (r * .42, h * .985), (r * .38, h), (0, h)], mat(PK([(190, 150, 60), (30, 30, 32), (150, 24, 24)]), .25, .8))], r * 2, h, r * 2, 1
    if ty == 'bag': w, h = U(.16, .20), U(.22, .285); return bag(w, h, mat(img=label(int(1700 * w), int(1700 * h), pd), rough=.22, metal=.25, coat=.6)), w, h, .07, 1
    w, h, d = .078, U(.20, .235), .07; im = label(300, 740, pd); c = im.resize((1, 1), Image.BOX).getpixel((0, 0)); mm = mat(c, .4, 0, .3); a = boxm(w, d, h * .82, mm, mat(img=im, rough=.35, coat=.35)); a.append(mesh([(-w / 2, -d / 2, h * .82), (w / 2, -d / 2, h * .82), (w / 2, d / 2, h * .82), (-w / 2, d / 2, h * .82), (-w / 2, 0, h * .97), (w / 2, 0, h * .97), (-w / 2, 0, h), (w / 2, 0, h)], [(0, 1, 5, 4), (2, 3, 4, 5), (4, 5, 7, 6), (1, 2, 5), (3, 0, 4)], None, mm, False)); a.append(lathe([(.012, 0), (.012, .012), (0, .012)], mat((240, 240, 240), .4), 20)); return a, w, h, d, 1
W, H = 2.7, .3375; B = lambda c, d, m: put(boxm(*d, m, None, .001)[0], c[0], c[1], c[2])
B((W / 2, .30, -.2), (3.2, .02, .9), mat((66, 68, 72), .7)); B((W / 2, .0, -.02), (3.2, .62, .02), mat((206, 206, 202), .45))
if K < 5:
    TY = [['box', 'can', 'jar', 'bag'], ['pet', 'carton', 'pet', 'glass'], ['bag', 'box', 'jar', 'can'], ['glass', 'jar', 'pet', 'box'], ['can', 'box', 'carton', 'glass']][K]; x = .012; last = None
    while x < W - .03:
        ty = PK([t for t in TY if t != last]); last = ty; ms, w, h, d, st = make(ty); gap = .003 if ty != 'bag' else -.006; n = int(R.integers(2, 6)) if w < .10 else int(R.integers(2, 4)); hole = int(R.integers(0, n)) if R.random() < .22 else -1
        for i in range(n):
            if x + w > W + .06: break
            for r in range(2):  # due file in profondita
                if i == hole and r == 0: continue
                y = .04 + r * (d + .012) + U(-.004, .006); q = U(-.05, .05) if ty in ('box', 'bag', 'carton') else U(-.35, .35)
                for lv in range(st if not (st == 2 and R.random() < .18) else 1): o = [put(m, x + w / 2 + U(-.001, .001), y, lv * (h + .0006), q, -.05 if ty == 'bag' else 0) for m in ms]; ty == 'carton' and setattr(o[-1], 'location', (x + w / 2, y - .018, h * .885)) or 0; ty == 'carton' and setattr(o[-1], 'rotation_euler', (.95, 0, 0))
            x += w + gap
        x += U(.004, .022)
else:
    x = .01; i = K * 3; wd = mat((92, 62, 40), .5); B((W / 2, -.075, .012), (3.2, .012, .034), wd)
    while x < W - .05: w = U(.200, .222); h = U(.272, .300); m = mat(img=cover(640, int(640 * h / w), i), rough=.42, coat=.10); i += 1; k = int(R.integers(1, 4)); [put(z, x + w / 2 + U(-.002, .002), .035 - r * .006, .002, 0, -.16) for r in range(k) for z in (boxm(w, .004, h, mat((236, 234, 228), .6), m, .0006))]; x += w + U(-.006, .012)
def light(c, d, col, w, rot): l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = d; l.energy = w; l.color = col; o = bpy.data.objects.new('l', l); o.location = c; o.rotation_euler = rot; S.collection.objects.link(o)
light((W / 2, -.55, .75), (3.0, .25), (1, .98, .94), 17, (.75, 0, 0)); light((W / 2, -2.2, .35), (3.6, 1.2), (1, .98, .95), 26, (math.pi / 2, 0, 0)); w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = .25
B((W / 2, .10, .3375 + .012), (3.2, .44, .02), mat((190, 190, 186), .5))
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = W; o = bpy.data.objects.new('c', c); o.location = (W / 2, -4, H / 2); o.rotation_euler = (math.pi / 2, 0, 0); S.collection.objects.link(o); S.camera = o
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = SPP; S.cycles.use_denoising = True; S.cycles.max_bounces = 5; S.cycles.caustics_reflective = S.cycles.caustics_refractive = False; S.cycles.sample_clamp_indirect = 3; S.render.resolution_x = RW; S.render.resolution_y = RW // 8; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = float(os.environ.get('EXP', .1)); S.render.filepath = DST; S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('TH', 4)); bpy.ops.render.render(write_still=True); print('OK', K)
