# Texture ripetibili delle mappe: t_<nome>_{c.webp,n.jpg}. L'alfa dell'albedo (se presente) dice dove agisce la tinta del vertice (vernice) e dove no (ruggine).
import sys, os, glob, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texpack as TP
from texpack import f, rd, save, pack
from PIL import Image, ImageFilter
M = '/opt/assets-src/m/'
def src(n, r='1k'):
    g = lambda k: (glob.glob(f'{M}{n}/{r}/*_{k}_{r}.*') + [None])[0]; return dict(c=g('diff') or g('col') or g('diffuse') or g('color'), n=g('nor_gl'), arm=g('arm'), r=g('rough'), ao=g('ao'), h=g('disp'))
def base(n, size=1024, r='1k'):
    s = src(n, r); c = f(rd(s['c'], size)); nr = f(rd(s['n'], size)); a = f(rd(s['arm'], size)); return c, nr, a[..., 0], a[..., 1], a[..., 2]
def lumi(c): return c @ np.array([.2126, .7152, .0722], np.float32)
def low(a, r): return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
def wrapblur(a, r):  # sfocatura ripetibile
    from scipy.ndimage import gaussian_filter; return gaussian_filter(a, (r, r) + (0,) * (a.ndim - 2), mode='wrap')
def flat(c, k=.7, r=130): l = wrapblur(c, r); return np.clip(c * (1 - k + k * l.mean((0, 1)) / np.maximum(l, .02)), 0, 1)  # toglie le macchie larghe che rivelano la ripetizione
# nome: (sorgente, metri per ripetizione, guadagno, saturazione, ruvidità*, normale*, metallo forzato)
T = {
 'asphalt': ('asphalt_02', 3.0, 1.0, .85, 1.0, 1.1, 0), 'asphalt2': ('asphalt_04', 3.0, .62, .8, 1.0, 1.0, 0), 'concold': ('gravel_concrete_03', 3.2, 1.15, .6, 1.0, 1.0, 0), 'floorin': ('hangar_concrete_floor', 3.0, 2.6, .55, .72, 1.0, 0), 'concfloor': ('concrete_floor_worn_001', 3.0, 1.5, .8, .85, 1.0, 0),
 'brick': ('factory_brick', 2.4, .92, .95, 1.0, 1.1, 0), 'brickred': ('red_brick_03', 2.0, 1.0, .95, 1.0, 1.0, 0), 'brickdark': ('dark_brick_wall', 2.0, 1.1, .9, 1.0, 1.0, 0), 'concwall': ('concrete_wall_008', 3.0, .95, .55, 1.0, 1.0, 0), 'concdirt': ('concrete_wall_006', 3.0, 1.5, .6, 1.0, 1.0, 0), 'corr': ('corrugated_iron_03', 2.6, 1.0, .8, .9, 1.2, 1), 'corrold': ('worn_corrugated_iron', 2.4, .95, .8, .95, 1.1, 1),
 'rust': ('rusty_metal_04', 2.0, .9, .9, 1.0, 1.0, None), 'grate': ('metal_plate', 1.6, 1.25, .35, .85, 1.0, 1), 'planks': ('wood_planks_grey', 2.0, 1.35, .9, 1.0, 1.0, 0), 'wood': ('wooden_planks', 2.0, 1.0, .9, 1.0, 1.0, 0), 'plaster': ('plastered_wall_04', 3.0, 1.0, .9, 1.0, 1.0, 0), 'plasterold': ('grey_plaster_02', 3.0, 1.0, .8, 1.0, 1.0, 0), 'bitumen': ('bitumen', 3.0, 1.2, .7, 1.0, 1.0, 0),
 'sand': ('sand_01', 3.5, 1.0, .85, 1.0, 1.0, 0), 'sandgravel': ('sandy_gravel_02', 3.2, .95, .7, 1.0, 1.0, 0), 'gravel': ('sandy_gravel', 3.0, .9, .8, 1.0, 1.0, 0), 'hessian': ('hessian_380', .8, .85, .8, 1.0, 1.2, 0), 'linen': ('rough_linen', .8, .9, .15, 1.0, 1.2, 0), 'paving': ('concrete_pavers_02', 2.6, 1.25, .5, .95, 1.0, 0), 'pavement': ('concrete_pavement', 3.0, 1.25, .55, .95, 1.0, 0), 'pavers': ('pavement_03', 2.6, .85, .5, .95, 1.0, 0), 'tilesf': ('rectangular_facade_tiles', 2.4, 1.6, .7, .7, 1.0, 0), 'precast': ('precast_concrete_wall', 3.0, 1.0, .6, 1.0, 1.0, 0), 'cracked': ('cracked_concrete', 3.0, .95, .55, 1.0, 1.0, 0),
}
def build(n):
    s, tile, g, sat, rk, nk, met = T[n]; c, nr, ao, r, m = base(s)
    if n not in ('brick', 'brickred', 'brickdark', 'paving', 'pavers', 'pavement', 'tilesf', 'corr', 'planks', 'wood', 'precast', 'rust'): c = flat(c)
    save('t_' + n, c, nr, np.clip(r * rk, 0, 1), m if met is None else float(met), 1024, ao=ao, aok=.55, gain=g, sat=sat, ngain=nk, q=(82, 86)); return n
def paint():  # lamiera verniciata neutra: vernice chiara (tinta per vertice), graffi, bolle di ruggine
    from scipy.ndimage import gaussian_filter as G
    c, nr, ao, r, m = base('green_metal_rust', 1024, '2k'); rc, rn, _, rr, _ = base('rusty_metal_04', 1024, '2k'); l = lumi(c); hue = c[..., 1] - c[..., 0]; rng = np.random.default_rng(5); sc = np.clip((.045 - hue) / .05, 0, 1)
    def noise(sg): a = G(rng.standard_normal((1024, 1024)).astype(np.float32), sg, mode='wrap'); return (a - a.mean()) / a.std()
    sp = noise(5) * .45 + noise(16) * .8 + noise(2) * .22; blot = np.clip((sp - 2.02) * 2.6, 0, 1); halo = np.clip((sp - 1.5) * 1.4, 0, 1) * (1 - blot); rust = np.clip(sc * .95 + blot, 0, 1); d = l / wrapblur(l, 40); pt = np.clip(.80 * (1 + (d - 1) * .55) * (1 + noise(60) * .035) * (1 + noise(3) * .012), 0, 1)
    rcol = rc * .85 + np.array([.05, .02, .0]); alb = np.repeat(pt[..., None], 3, -1); alb = alb * (1 - halo[..., None] * np.array([.10, .22, .32])); alb = alb * (1 - rust[..., None]) + np.clip(rcol, 0, 1) * rust[..., None]; alb = np.clip(alb * (1 - .5 + .5 * ao[..., None]), 0, 1); a = .3 + .7 * (1 - rust)
    im = Image.fromarray((np.dstack([alb, a]) * 255 + .5).astype(np.uint8), 'RGBA'); im.save(TP.OUT + 't_paint_c.webp', quality=86, method=6, exact=True, alpha_quality=80)
    gy = (np.roll(rust, -1, 0) - np.roll(rust, 1, 0)); gx = (np.roll(rust, -1, 1) - np.roll(rust, 1, 1)); v = (nr[..., :2] * 2 - 1) * .8 * (1 - rust[..., None]) + (rn[..., :2] * 2 - 1) * rust[..., None]; v = v + np.dstack([gx, -gy]) * .9; rf = np.clip(.42 + noise(30) * .05 + noise(4) * .03 + halo * .15, .25, .7) * (1 - rust) + (.75 + .15 * rr) * rust
    Image.fromarray((np.dstack([np.clip(v * .5 + .5, 0, 1), pack(rf, np.zeros_like(rf))]) * 255 + .5).astype(np.uint8)).save(TP.OUT + 't_paint_n.jpg', quality=90, subsampling=0, optimize=True)
def fence():  # rete metallica con alfa
    n = 512; k = 8; yy, xx = np.mgrid[0:n, 0:n] / n * k; a = np.abs(((xx + yy) % 1) - .5); b = np.abs(((xx - yy) % 1) - .5); w = .075; d = np.minimum(a, b); al = np.clip((w - d) / .035 + .5, 0, 1); prof = np.clip(1 - d / w, 0, 1); top = (np.floor(xx + yy) % 2 == 0); sh = .35 + .65 * prof ** .5; col = np.dstack([sh * .52, sh * .54, sh * .55, .02 + .98 * al])
    Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8), 'RGBA').save(TP.OUT + 't_fence_c.webp', quality=88, method=6, exact=True); s = np.where(a < b, np.sign(((xx + yy) % 1) - .5) * a / w, 0); t = np.where(b <= a, np.sign(((xx - yy) % 1) - .5) * b / w, 0); nx = np.clip((s + t) * .6, -1, 1); ny = np.clip((s - t) * .6, -1, 1); Image.fromarray((np.dstack([nx * .5 + .5, ny * .5 + .5, pack(np.full((n, n), .45), np.ones((n, n)))]) * 255).astype(np.uint8)).save(TP.OUT + 't_fence_n.jpg', quality=88, subsampling=0)
def macro():  # rumore largo per rompere la ripetizione
    from scipy.ndimage import gaussian_filter as G
    rng = np.random.default_rng(9); o = np.zeros((512, 512), np.float32)
    for s, w in ((48, 1), (20, .7), (8, .45), (3, .25)): a = G(rng.standard_normal((512, 512)), s, mode='wrap'); o += a / a.std() * w
    o = np.clip(.5 + o / o.std() * .17, 0, 1); Image.fromarray((o * 255).astype(np.uint8)).convert('RGB').save(TP.OUT + 'macro.jpg', quality=85)
def hesco():  # gabbione militare: geotessuto con rete elettrosaldata 76 mm (12 maglie per ripetizione, 0.912 m); alfa 0 sui fili = niente tinta
    from scipy.ndimage import gaussian_filter as G
    n = 1024; c, nr, ao, r, m = base('hessian_380', n); c = flat(c, .8, 90); l = lumi(c); rng = np.random.default_rng(12); nz = lambda s: (lambda a: (a - a.mean()) / a.std())(G(rng.standard_normal((n, n)), s, mode='wrap')); k = 12; yy, xx = (np.mgrid[0:n, 0:n] + .5) / n * k; wob = .035 * nz(40); X = (xx + wob) % 1 - .5; Y = (yy + .035 * nz(44)) % 1 - .5; a, b = np.abs(X), np.abs(Y); a, b = .5 - a, .5 - b
    w = .027; d = np.minimum(a, b); wire = np.clip((w - d) / .014 + .5, 0, 1); sh = np.clip((.13 - d) / .11, 0, 1) * (1 - wire); fab = l / l.mean() * (1 + .10 * nz(26) + .05 * nz(6)); base_c = np.clip(.60 * fab, 0, 1)[..., None] * np.array([1, .985, .95]); base_c = base_c * (1 - .26 * sh[..., None]); rs = np.clip(nz(14) * .5 + .15, 0, 1)[..., None]; wc = np.array([.60, .59, .57]) * (1 - rs) + np.array([.44, .30, .20]) * rs; wc = wc * (.55 + .6 * np.clip(1 - d / w, 0, 1) ** .5)[..., None]
    alb = np.clip(base_c * (1 - wire[..., None]) + wc * wire[..., None], 0, 1); Image.fromarray((np.dstack([alb, 1 - .80 * wire]) * 255 + .5).astype(np.uint8), 'RGBA').save(TP.OUT + 't_hesco_c.webp', quality=86, method=6, exact=True, alpha_quality=85)
    H = .55 * np.cos(np.pi * X) ** .7 * np.cos(np.pi * Y) ** .7 * (1 + .25 * nz(18)) + .10 * nz(5); H = np.where(wire > .5, H.max() * .95, H); H = G(H, 1.2, mode='wrap'); gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 5.5; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * 5.5; v = (nr[..., :2] * 2 - 1) * .9 * (1 - wire[..., None]); nx = np.clip(v[..., 0] - gx, -.85, .85); ny = np.clip(v[..., 1] + gy, -.85, .85)
    Image.fromarray((np.dstack([nx * .5 + .5, ny * .5 + .5, pack(np.where(wire > .5, .5, .93), np.where(wire > .5, 1., 0.))]) * 255 + .5).astype(np.uint8)).save(TP.OUT + 't_hesco_n.jpg', quality=88, subsampling=0, optimize=True)
def net():  # rete mimetica con fogliame di stoffa: alfa ritagliata
    from scipy.ndimage import gaussian_filter as G
    n = 1024; rng = np.random.default_rng(21); nz = lambda s, q=None: (lambda a: (a - a.mean()) / a.std())(G(rng.standard_normal((n, n)), (q or s, s), mode='wrap')); im = np.zeros((n, n)); hgt = np.zeros((n, n)); col = np.zeros((n, n, 3)); pal = np.array([[.33, .30, .19], [.45, .37, .24], [.24, .20, .13], [.52, .45, .32]]); area = nz(90); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    for i in range(520):
        cx, cy, a = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, 6.28); L, W = rng.uniform(44, 96), rng.uniform(15, 30); dx = (xx - cx + n / 2) % n - n / 2; dy = (yy - cy + n / 2) % n - n / 2; q = np.abs(dx) < 110; q &= np.abs(dy) < 110; j = np.nonzero(q); X = dx[j] * math.cos(a) + dy[j] * math.sin(a); Y = -dx[j] * math.sin(a) + dy[j] * math.cos(a); Y = Y + 9 * np.sin(X / 19 + i); edge = W * (1 - (np.abs(X) / L) ** 2.4) * (.8 + .3 * np.sin(X / 6.5 + i * 2)); k = np.abs(Y) < edge; J = (j[0][k], j[1][k]); ar = area[int(cy) % n, int(cx) % n]; p = pal[int(np.clip(ar * .9 + 1.5 + rng.normal(0, .6), 0, 3))]; z = 1 - (np.abs(Y[k]) / np.maximum(edge[k], 1)) ** 2; im[J] = 1; hgt[J] = i * .004 + z * .5; col[J] = p * (rng.uniform(.8, 1.15) * (.72 + .36 * z))[:, None]
    g = np.minimum(np.abs((xx + yy) / 64 % 1 - .5), np.abs((xx - yy) / 64 % 1 - .5)); cord = g < .045; cc = cord & (im < .5); im[cc] = 1; col[cc] = [.20, .18, .12]; H = G(hgt, 1.5, mode='wrap'); gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 3; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * 3; from scipy.ndimage import distance_transform_edt as edt; ix = edt(im < .5, return_distances=False, return_indices=True); col = col[ix[0], ix[1]]; al = np.clip(G(im, .9, mode='wrap') * 1.2 - .1, 0, 1); print('rete mimetica: copertura', al.mean())
    Image.fromarray((np.clip(np.dstack([col ** (1 / 1.15), al]), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(TP.OUT + 't_net_c.webp', quality=84, method=6, exact=True); Image.fromarray((np.dstack([np.clip(-gx, -.9, .9) * .5 + .5, np.clip(gy, -.9, .9) * .5 + .5, pack(np.full((n, n), .95), np.zeros((n, n)))]) * 255 + .5).astype(np.uint8)).save(TP.OUT + 't_net_n.jpg', quality=86, subsampling=0, optimize=True)
def canvas():  # tela militare cerata: pieghe, cuciture ogni 1.2 m e macchie (2.4 m per ripetizione)
    from scipy.ndimage import gaussian_filter as G
    n = 1024; c, nr, ao, r, m = base('rough_linen', n); c = np.tile(c[::3, ::3][:342, :342], (3, 3, 1))[:n, :n] if False else c; l = lumi(c); l = l / l.mean(); rng = np.random.default_rng(31); nz = lambda s: (lambda a: (a - a.mean()) / a.std())(G(rng.standard_normal((n, n)), s, mode='wrap')); yy, xx = (np.mgrid[0:n, 0:n] + .5) / n
    H = 0
    for i in range(46):  # pieghe allungate con direzione prevalente verticale
        cx, cy, a = rng.uniform(0, 1), rng.uniform(0, 1), rng.normal(math.pi / 2, .55); L, W = rng.uniform(.10, .34), rng.uniform(.006, .018); dx = (xx - cx + .5) % 1 - .5; dy = (yy - cy + .5) % 1 - .5; X = dx * math.cos(a) + dy * math.sin(a); Y = -dx * math.sin(a) + dy * math.cos(a) + .02 * np.sin(X * 14 + i); H = H + rng.uniform(.3, 1) * np.exp(-(X / L) ** 2 - (Y / W) ** 2) * (1 if i % 3 else -.8)
    H = H * 1.0 + .45 * nz((26, 14)) + .16 * nz(9); s = np.minimum(np.abs(xx % .5 - .004), .5 - xx % .5); seam = np.exp(-(s / .004) ** 2); band = np.clip((.017 - np.abs(xx % .5 - .012)) / .003, 0, 1); st = (np.abs(xx % .5 - .021) < .0016) & ((yy * 150) % 1 < .6); H = G(H, 2.2, mode='wrap') + .55 * band - .5 * seam; gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 3.1; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * 3.1
    lo = G(H, 14, mode='wrap'); cav = np.clip((G(H, 3, mode='wrap') - lo) * .35, -.22, .16); a = np.clip(.60 * (.35 + .65 * l) * (1 + cav + .05 * nz(60) + .035 * nz(16)), 0, 1); a = np.where(st, a * .72, a) * (1 - .25 * seam); stain = np.clip(nz((60, 24)) - 1.1, 0, 1); alb = a[..., None] * (1 - stain[..., None] * np.array([.16, .20, .26]))
    Image.fromarray((np.clip(alb, 0, 1) * 255 + .5).astype(np.uint8)).save(TP.OUT + 't_canvas_c.webp', quality=84, method=6); v = (nr[..., :2] * 2 - 1) * .7; nx = np.clip(v[..., 0] - gx, -.8, .8); ny = np.clip(v[..., 1] + gy, -.8, .8); Image.fromarray((np.dstack([nx * .5 + .5, ny * .5 + .5, pack(np.clip(.80 + .10 * nz(20) * .3, .6, .95), np.zeros((n, n)))]) * 255 + .5).astype(np.uint8)).save(TP.OUT + 't_canvas_n.jpg', quality=88, subsampling=0, optimize=True)
if __name__ == '__main__':
    from multiprocessing import Pool
    a = sys.argv[1:] or [k for k, v in T.items() if src(v[0])['c']]; miss = [k for k in T if not src(T[k][0])['c']]; print('mancanti', miss)
    with Pool(3) as p: print(p.map(build, [x for x in a if x in T]))
    if not sys.argv[1:] or 'extra' in a: paint(); fence(); macro(); hesco(); net(); canvas()
    'hesco' in a and hesco(); 'net' in a and net(); 'canvas' in a and canvas()
    print(sum(os.path.getsize(TP.OUT + x) for x in os.listdir(TP.OUT) if x.startswith('t_')) // 1024, 'KB')
