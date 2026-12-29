# Atlante di decalcomanie per ogni mappa (scritte, segnaletica, sporco, colature): decals_c.webp RGBA + rettangoli UV.
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter as G
FT = '/opt/assets-src/fonts/'; S = 2048
class Dec:
    def __init__(s, id, h=2048): s.id = id; s.C = np.zeros((h, S, 4), np.float32); s.H = h; s.r = {}; s.items = []; s.rng = np.random.default_rng(len(id) * 7 + 3)
    def noise(s, w, h, sg, sy=None): a = G(s.rng.standard_normal((h, w)), (sy or sg, sg), mode='wrap'); return (a - a.mean()) / a.std()
    def put(s, name, im): s.items.append((name, im.astype(np.float32)))
    def layout(s):
        for k in (1, .94, .88, .82, .76, .7, .64):
            it = sorted(((n, int(i.shape[1] * k), int(i.shape[0] * k), i) for n, i in s.items), key=lambda q: -q[2]); shelves = []; ok = True; pos = []
            for n, w, h, i in it:
                sh = next((q for q in shelves if q[1] >= h and q[2] + w + 8 <= S), None)
                if not sh:
                    y = sum(q[1] + 8 for q in shelves)
                    if y + h + 8 > s.H: ok = False; break
                    sh = [y, h, 0]; shelves.append(sh)
                pos.append((n, sh[2] + 4, sh[0] + 4, w, h, i)); sh[2] += w + 8
            if ok: break
        assert ok, 'atlante pieno'
        for n, x, y, w, h, i in pos:
            if k != 1: i = np.dstack([np.asarray(Image.fromarray(i[..., c]).resize((w, h), Image.LANCZOS)) for c in range(4)])
            s.C[y:y + h, x:x + w] = np.clip(i, 0, 1); s.r[n] = [x / S, y / s.H, (x + w) / S, (y + h) / s.H]
        s.k = k
    def wear(s, a, k=.35, sg=3): h, w = a.shape; n = s.noise(w, h, sg) * .6 + s.noise(w, h, sg * 5) * .8 + s.noise(w, h, 1) * .25; return a * np.clip(1.25 - np.clip((n + k * 2.2 - 1.55) * 1.6, 0, 1.25), 0, 1)
    def text(s, name, lines, font, col, size, wh, wear=.35, sp=1.0, align='center', box=None, bg=None, skew=0):
        w, h = wh; im = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(im); y = 0; F = lambda k: ImageFont.truetype(FT + font, int(k * 2)); L = [(t, z) for t, z in zip(lines, size if isinstance(size, (list, tuple)) else [size] * len(lines))]; hs = [z * 2 * sp for _, z in L]; y = (h * 2 - sum(hs)) / 2
        for (t, z), hh in zip(L, hs):
            f = F(z); b = d.textbbox((0, 0), t, font=f); tw = b[2] - b[0]
            if tw > w * 2 - 12: f = F(z * (w * 2 - 12) / tw); b = d.textbbox((0, 0), t, font=f); tw = b[2] - b[0]
            x = (w * 2 - tw) / 2 - b[0] if align == 'center' else 8 - b[0]; d.text((x, y + (hh - (b[3] - b[1])) / 2 - b[1]), t, font=f, fill=255); y += hh
        a = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255; c = np.ones((h, w, 3)) * np.array(col)
        if bg is not None: m = Image.new('L', (w * 2, h * 2), 0); ImageDraw.Draw(m).rounded_rectangle((4, 4, w * 2 - 5, h * 2 - 5), 14, fill=255); m = np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255; c = np.array(bg) * (1 - a[..., None]) + np.array(col) * a[..., None]; a = m
        s.put(name, np.dstack([c, s.wear(a, wear) if wear else a]))
    def stripes(s, name, w, h, c1, c2, n, wear=.3): yy, xx = np.mgrid[0:h, 0:w]; m = ((xx + yy) / (w / n) % 1 < .5)[..., None]; s.put(name, np.dstack([np.where(m, c1, c2), s.wear(np.ones((h, w)), wear)]))
    def strip(s, name, w, h, col, wear=.4): s.put(name, np.dstack([np.ones((h, w, 3)) * col, s.wear(np.ones((h, w)), wear, 2.5)]))
    def leak(s, name, w, h, col=(.10, .07, .05), k=.75): x = np.clip(s.noise(w, 1, 3)[0] * .5 + s.noise(w, 1, 9)[0] * .6 + .1, 0, 1.6); L = np.clip(.35 + .4 * s.noise(w, 1, 5)[0], .12, 1); y = np.linspace(0, 1, h)[:, None]; a = np.clip(x * np.clip(1 - y / L, 0, 1) ** .8, 0, 1) * np.clip(y * 30, 0, 1); e = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / (w * .15), 0, 1); a = np.clip(a * (1 + .25 * s.noise(w, h, 2, 14)) * e, 0, 1) * k; s.put(name, np.dstack([np.ones((h, w, 3)) * col, a]))
    def stain(s, name, n, col, k=.7, soft=1.2): yy, xx = np.mgrid[0:n, 0:n] / n * 2 - 1; r = np.hypot(xx, yy); a = np.clip((1 - r * 1.15 + s.noise(n, n, n / 9) * .16 + s.noise(n, n, n / 28) * .07) * soft * 2, 0, 1) * np.clip((1 - r) * 5, 0, 1); a *= .7 + .3 * np.clip(s.noise(n, n, n / 14) + .5, 0, 1); s.put(name, np.dstack([np.ones((n, n, 3)) * col, a * k]))
    def crack(s, name, n, k=.8):
        im = Image.new('L', (n * 2, n * 2), 0); d = ImageDraw.Draw(im)
        def go(x, y, a, l, w):
            for _ in range(int(l)): a += s.rng.normal(0, .35); q = (x + math.cos(a) * 14, y + math.sin(a) * 14); d.line([(x, y), q], fill=255, width=max(1, int(w))); x, y = q; w *= .985; (s.rng.random() < .05 and w > 2) and go(x, y, a + s.rng.choice([-1, 1]) * s.rng.uniform(.5, 1.2), l * .45, w * .6)
        for q in range(3): go(n, n, q * 2.1 + s.rng.uniform(-.4, .4), n / 15, 6)
        a = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255; yy, xx = np.mgrid[0:n, 0:n] / n * 2 - 1; s.put(name, np.dstack([np.ones((n, n, 3)) * .03, np.clip(a * 1.3, 0, 1) * k * np.clip((1 - np.hypot(xx, yy)) * 4, 0, 1)]))
    def tyre(s, name, w, h): x = np.arange(w) / w; lane = np.exp(-((x - .2) / .085) ** 4) + np.exp(-((x - .8) / .085) ** 4); y = np.linspace(0, 1, h)[:, None]; tr = .75 + .25 * np.sign(np.sin(x * w * .9)); s.put(name, np.dstack([np.ones((h, w, 3)) * .02, np.clip(lane * tr * np.clip(np.minimum(y, 1 - y) * 4, 0, 1) * (.42 + .12 * s.noise(w, h, 3, 40)), 0, .8)]))
    def arrow(s, name, w, h, col): im = Image.new('L', (w * 2, h * 2), 0); W, HH = w * 2, h * 2; ImageDraw.Draw(im).polygon([(W * .5, 4), (W * .95, HH * .38), (W * .64, HH * .38), (W * .64, HH - 4), (W * .36, HH - 4), (W * .36, HH * .38), (W * .05, HH * .38)], fill=255); s.put(name, np.dstack([np.ones((h, w, 3)) * col, s.wear(np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255, .45)]))
    def sign(s, name, kind, txt, n=200):
        k = 3; im = Image.new('RGBA', (n * k, int(n * 1.35) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); W, HH = im.size; Y, R, B, Wt = (238, 178, 20, 255), (190, 22, 20, 255), (12, 12, 12, 255), (232, 232, 228, 255); d.rounded_rectangle((2, 2, W - 3, HH - 3), 18, fill=Wt, outline=(60, 60, 60, 255), width=5); c = W / 2, W * .5
        if kind == 'warn': d.polygon([(c[0], 24), (W - 34, W * .86), (34, W * .86)], fill=Y, outline=B); d.line([(c[0], 24), (W - 34, W * .86), (34, W * .86), (c[0], 24)], fill=B, width=20, joint='curve'); d.polygon([(c[0] + 26, W * .30), (c[0] - 46, W * .60), (c[0] + 2, W * .60), (c[0] - 24, W * .80), (c[0] + 52, W * .50), (c[0] + 4, W * .50)], fill=B)
        elif kind == 'no': r = W * .38; d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=R, width=46); d.line((c[0] - r * .68, c[1] - r * .68, c[0] + r * .68, c[1] + r * .68), fill=R, width=44)
        elif kind == 'stop': r = W * .40; d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=R); d.rectangle((c[0] - r * .72, c[1] - 26, c[0] + r * .72, c[1] + 26), fill=Wt)
        f = ImageFont.truetype(FT + 'BarlowCondensed-Bold.ttf', 88); y = W * .93
        for t in txt: b = d.textbbox((0, 0), t, font=f); g = f if b[2] < W - 40 else ImageFont.truetype(FT + 'BarlowCondensed-Bold.ttf', int(88 * (W - 40) / b[2])); b = d.textbbox((0, 0), t, font=g); d.text(((W - b[2]) / 2, y), t, font=g, fill=B); y += 92
        a = np.asarray(im.resize((n, int(n * 1.35)), Image.LANCZOS), np.float32) / 255; g = 1 - .22 * np.clip(s.noise(n, a.shape[0], 12), 0, 1); a = a.copy(); a[..., :3] *= g[..., None]; s.put(name, a)
    def graffiti(s, name, txt, font, size, wh, c1, c2, outline=(0.02, .02, .03), heart=False):
        w, h = wh; im = Image.new('L', (w, h), 0); f = ImageFont.truetype(FT + font, size); d = ImageDraw.Draw(im); b = d.textbbox((0, 0), txt, font=f); f = f if b[2] - b[0] < w - 40 else ImageFont.truetype(FT + font, int(size * (w - 40) / (b[2] - b[0]))); b = d.textbbox((0, 0), txt, font=f); d.text(((w - b[2] + b[0]) / 2 - b[0], (h - b[3] + b[1]) / 2 - b[1]), txt, font=f, fill=255); a = np.asarray(im, np.float32) / 255; o = np.clip(G(a, 5) * 4, 0, 1); gl = np.clip(G(a, 13) * 1.3, 0, 1) * .5; t = np.linspace(0, 1, h)[:, None, None]; fill = np.array(c1) * (1 - t) + np.array(c2) * t; C = np.ones((h, w, 3)) * outline; C = C * (1 - a[..., None]) + fill * a[..., None]; A = np.maximum(o, gl * .6); C = np.where((o < .3)[..., None], np.array(c2) * .8, C); s.put(name, np.dstack([C, s.wear(A, .12, 2) * .95]))
    def grate(s, name, w, h, n): x = np.arange(w) / w * n % 1; b = (np.abs(x - .5) < .24).astype(float); c = np.ones((h, w, 3)) * .16; c *= (1 - .93 * b[None, :, None]); e = 8; c[:e] = c[-e:] = .2; c[:, :e] = c[:, -e:] = .2; s.put(name, np.dstack([c, np.ones((h, w))]))
    def save(s):
        s.layout(); o = f'/home/user/real-strike-1v1/client/static/maps/{s.id}/'; os.makedirs(o, exist_ok=True); m = s.C[..., 3] > .01; from scipy.ndimage import distance_transform_edt as edt; ix = edt(~m, return_distances=False, return_indices=True); C = s.C.copy(); C[..., :3] = s.C[..., :3][ix[0], ix[1]]; Image.fromarray((np.clip(C, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(o + 'decals_c.webp', quality=86, method=5, exact=True); Image.new('RGB', (4, 4), (128, 128, int((.04 + .4 * .62) * 255))).save(o + 'decals_n.jpg', quality=95); json.dump(dict(r=s.r), open(f'/opt/build/maps/{s.id}_dec.json', 'w')); print('DECAL', s.id, len(s.r), 'scala', s.k, os.path.getsize(o + 'decals_c.webp') // 1024, 'KB')
W, Ye, Bk = (.86, .86, .83), (.85, .58, .06), (.03, .03, .03)
def industrial():
    d = Dec('industrial'); a, b, c, r = 'Anton-Regular.ttf', 'BarlowCondensed-Bold.ttf', 'StardosStencil-Bold.ttf', 'RussoOne-Regular.ttf'
    d.text('logo1', ['NORDIK'], a, W, 190, (760, 210)); d.text('logo2', ['ATLANTICA'], r, W, 150, (900, 170)); d.text('logo3', ['ORIENS', 'LINE'], 'BarlowCondensed-ExtraBoldItalic.ttf', W, [170, 92], (520, 280)); d.text('logo4', ['VESTA'], r, (.09, .16, .30), 190, (620, 200)); d.text('logo5', ['TRANSMARE'], a, W, 170, (820, 190)); d.text('logo6', ['KRON'], 'BlackOpsOne-Regular.ttf', W, 190, (560, 200))
    for i, t in enumerate(['RSLU 471203 5', 'NRDK 208816 1', 'ATLU 930174 6', 'VSTU 118420 9']): d.text(f'code{i}', [t, '45G1'], b, W, [58, 48], (330, 116), .25, 1.0)
    d.text('dati', ['MAX GROSS  30.480 KG', 'TARE  2.230 KG', 'NET  28.250 KG', 'CU.CAP.  33,2 M3'], b, W, 30, (270, 140), .2, 1.05, 'left'); d.text('dep47', ['DEPOSITO 47'], a, W, 150, (900, 180), .3); d.text('n47', ['47'], c, W, 330, (420, 340), .5)
    for i in range(1, 5): d.text(f'num{i}', [str(i)], c, Ye if i > 2 else W, 200, (150, 200), .45)
    d.stripes('hazard', 1000, 60, Ye, Bk, 16); d.strip('white', 1000, 30, W, .5); d.strip('yellow', 1000, 30, Ye, .45); d.arrow('arrow', 150, 380, W); d.text('stop', ['STOP'], b, W, 250, (420, 230), .5); d.text('carico', ['CARICO / SCARICO'], b, Ye, 120, (760, 130), .4)
    d.sign('s_volt', 'warn', ['PERICOLO', 'ALTA TENSIONE']); d.sign('s_no', 'stop', ['VIETATO', "L'ACCESSO"]); d.sign('s_fumo', 'no', ['VIETATO', 'FUMARE']); d.text('uscita', ['USCITA'], b, W, 76, (260, 96), 0, bg=(.02, .30, .12)); d.text('dep_sign', ['DEPOSITO 47', 'LOGISTICA E TRASPORTI'], b, W, [92, 40], (520, 160), .08, bg=(.05, .11, .19)); d.text('zona', ['ZONA B'], c, Ye, 110, (420, 120), .5)
    d.graffiti('graf1', 'ZERO', 'SedgwickAveDisplay-Regular.ttf', 260, (620, 300), (.95, .25, .45), (.35, .10, .70)); d.graffiti('graf2', '1 VS 1', 'PermanentMarker-Regular.ttf', 200, (560, 240), (.15, .75, .85), (.05, .25, .65)); d.graffiti('graf3', 'io & te', 'Pacifico-Regular.ttf', 120, (360, 190), (.95, .85, .85), (.95, .35, .35))
    for i in range(3): d.leak(f'leak{i}', 260, 420)
    d.leak('rustleak', 200, 420, (.28, .11, .035), .85); d.stain('oil1', 330, (.012, .012, .014), .82); d.stain('oil2', 260, (.02, .018, .016), .7); d.stain('dirt1', 300, (.16, .13, .09), .55, .7); d.crack('crack1', 330); d.tyre('tyre', 230, 420); d.grate('drain', 330, 60, 22); d.save()
def raven(k, fg, bg=None, ring=None):
    """testa di corvo in uno scudo, disegnata a tratti pieni (RGBA, lato k)"""
    im = Image.new('RGBA', (k, k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *a: [(x * k, y * k) for x, y in a]
    if bg: sh = P((.08, .06), (.5, .0), (.92, .06), (.92, .52), (.80, .78), (.5, 1.0), (.20, .78), (.08, .52)); d.polygon(sh, fill=ring or fg); q = .035; d.polygon([(k * (.5 + (x / k - .5) * (1 - 2 * q)), k * (.48 + (y / k - .48) * (1 - 2 * q))) for x, y in sh], fill=bg)
    d.polygon(P((.80, .42), (.60, .30), (.50, .24), (.38, .22), (.27, .27), (.20, .38), (.19, .50), (.24, .62), (.20, .80), (.30, .74), (.33, .84), (.41, .76), (.47, .86), (.53, .74), (.60, .66), (.58, .56), (.66, .52), (.84, .50), (.74, .46)), fill=fg); d.polygon(P((.44, .36), (.53, .39), (.45, .42)), fill=bg or (0, 0, 0, 255)); d.line(P((.60, .455), (.80, .455)), fill=bg or (0, 0, 0, 255), width=max(2, k // 90)); return im
def mural(d, name, wh, draw, wear=.30):
    w, h = wh; im = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0)); draw(im, ImageDraw.Draw(im), w * 2, h * 2); a = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255; a = a.copy(); a[..., :3] *= (1 - .14 * np.clip(d.noise(w, h, 10), 0, 1.5))[..., None]; a[..., 3] = d.wear(a[..., 3], wear, 2.5); d.put(name, a)
def ctext(dr, x, y, txt, font, size, fill, maxw=None):
    f = ImageFont.truetype(FT + font, int(size)); b = dr.textbbox((0, 0), txt, font=f)
    if maxw and b[2] - b[0] > maxw: f = ImageFont.truetype(FT + font, int(size * maxw / (b[2] - b[0]))); b = dr.textbbox((0, 0), txt, font=f)
    dr.text((x - (b[2] + b[0]) / 2, y - (b[3] + b[1]) / 2), txt, font=f, fill=fill)
def common(d):
    for i in range(3): d.leak(f'leak{i}', 260, 420)
    d.leak('rustleak', 200, 420, (.28, .11, .035), .85); d.stain('oil1', 330, (.012, .012, .014), .82); d.stain('oil2', 260, (.02, .018, .016), .7); d.stain('dirt1', 300, (.16, .13, .09), .55, .7); d.crack('crack1', 330); d.tyre('tyre', 230, 420)
def base():
    d = Dec('base'); a, b, c = 'Anton-Regular.ttf', 'BarlowCondensed-Bold.ttf', 'StardosStencil-Bold.ttf'; Ta, Ol, Dk, Rd = (214, 196, 156, 255), (58, 64, 42, 255), (22, 22, 20, 255), (150, 34, 26, 255)
    for i, t in enumerate(['RVNU 120447 3', 'EIU 7731-A', 'RVNU 118052 8', 'MSS 0944-C']): d.text(f'code{i}', [t, '22G1'], b, (.12, .11, .09), [58, 48], (330, 116), .25, 1.0)
    d.text('dati', ['MAX GROSS  24.000 KG', 'TARE  2.180 KG', 'NET  21.820 KG', 'CU.CAP.  33,1 M3'], b, (.12, .11, .09), 30, (270, 140), .2, 1.05, 'left')
    def m1(im, r, w, h): e = raven(int(h * .66), (24, 26, 30, 255), (222, 210, 178, 255), (120, 30, 24, 255)); im.alpha_composite(e, (int(w / 2 - e.width / 2), int(h * .03))); r.rectangle((w * .04, h * .74, w * .96, h * .90), fill=(188, 150, 60, 255)); ctext(r, w / 2, h * .82, 'FORT RAVEN', a, h * .13, Dk, w * .84); ctext(r, w / 2, h * .955, '12\u00b0 GRUPPO ESPLORANTI', b, h * .075, (235, 230, 214, 255), w * .9)
    mural(d, 'mural1', (400, 520), m1)
    def m2(im, r, w, h):
        r.rectangle((0, 0, w, h), fill=(38, 62, 78, 255)); r.rectangle((0, h * .70, w, h), fill=(166, 60, 34, 255)); r.ellipse((w * .22, h * .16, w * .78, h * .16 + w * .56), fill=(226, 158, 58, 255)); r.polygon([(0, h * .72), (w * .22, h * .46), (w * .40, h * .66), (w * .60, h * .40), (w, h * .72)], fill=(24, 30, 36, 255)); r.rectangle((0, h * .70, w, h * .74), fill=(24, 30, 36, 255)); ctext(r, w / 2, h * .83, "ULTIMO", a, h * .12, (238, 226, 196, 255), w * .86); ctext(r, w / 2, h * .94, "AVAMPOSTO", a, h * .10, (238, 226, 196, 255), w * .88)
    mural(d, 'mural2', (380, 480), m2, .34)
    def m3(im, r, w, h):
        cx, cy, R = w / 2, h * .40, w * .40; pt = [(cx + math.cos(-math.pi / 2 + i * math.pi / 5) * (R if i % 2 == 0 else R * .42), cy + math.sin(-math.pi / 2 + i * math.pi / 5) * (R if i % 2 == 0 else R * .42)) for i in range(10)]; r.polygon(pt, fill=(222, 214, 190, 255)); r.ellipse((cx - R * .30, cy - R * .30, cx + R * .30, cy + R * .30), fill=(150, 34, 26, 255)); ctext(r, cx, h * .82, 'COMPAGNIA', b, h * .11, (222, 214, 190, 255), w * .9); ctext(r, cx, h * .93, 'BRAVO', c, h * .14, (150, 34, 26, 255), w * .9)
    mural(d, 'mural3', (360, 460), m3, .36)
    def fl(im, r, w, h): r.rectangle((0, 0, w, h), fill=(206, 186, 142, 255)); r.rectangle((0, 0, w * .18, h), fill=(140, 34, 26, 255)); r.rectangle((w * .18, 0, w * .21, h), fill=(30, 32, 34, 255)); e = raven(int(h * .92), (26, 28, 32, 255), (206, 186, 142, 255), (206, 186, 142, 255)); im.alpha_composite(e, (int(w * .56 - e.width / 2), int(h * .04)))
    mural(d, 'flag', (420, 280), fl, 0.02); sg = lambda n, L, z, wh, bg=(.075, .085, .055): d.text(n, L, b, (.84, .80, .66), z, wh, .06, bg=bg)
    sg('toc', ['COMANDO', 'SALA OPERATIVA'], [92, 46], (460, 170)); sg('medico', ['INFERMERIA'], 84, (420, 110), (.05, .20, .12)); sg('arm', ['ARMERIA'], 84, (340, 110), (.28, .05, .04)); sg('alloggi', ['ALLOGGI A'], 84, (380, 110)); sg('hang', ['OFFICINA MEZZI'], 80, (480, 110)); sg('fort', ['FORT RAVEN', 'AVAMPOSTO AVANZATO 12  \u2014  QUOTA 940 m'], [118, 42], (700, 210)); sg('vel', ['LIMITE 15 km/h', 'ARMI SCARICHE ALL\u2019INGRESSO'], [70, 40], (420, 150), (.42, .33, .05))
    for i in range(1, 9): d.text(f'num{i}', [f'T{i}'], c, (.10, .10, .09), 150, (170, 160), .4)
    d.text('h1', ['H'], b, W, 440, (330, 400), .45); d.text('st_ammo', ['MUNIZIONI', '7,62 mm'], c, (.10, .09, .07), [60, 44], (330, 120), .3); d.text('st_raven', ['RAVEN'], c, (.10, .09, .07), 120, (420, 130), .45); d.text('kilroy', ['io + te'], 'PermanentMarker-Regular.ttf', (.10, .09, .08), 90, (300, 120), .3)
    d.stripes('hazard', 1000, 60, Ye, Bk, 16); d.strip('white', 1000, 30, W, .5); d.strip('yellow', 1000, 30, Ye, .45); d.arrow('arrow', 150, 380, W); d.text('stop', ['STOP'], b, W, 250, (420, 230), .5); d.sign('s_volt', 'warn', ['PERICOLO', 'ALTA TENSIONE']); d.sign('s_no', 'stop', ['ZONA', 'MILITARE']); d.sign('s_fumo', 'no', ['VIETATO', 'FUMARE']); common(d); d.save()
if __name__ == '__main__': os.makedirs('/opt/build/maps', exist_ok=True); [globals()[a]() for a in sys.argv[1:]]
