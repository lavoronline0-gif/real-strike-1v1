# Atlante degli effetti: fumo volumetrico illuminabile, esplosione e fiamme da simulazione di fluidi, vampate, detriti, fori di proiettile.
# Canali: R = luce dall'alto, G = emissione (temperatura), B = luce laterale, A = opacità.  Uso: python fxatlas.py [smoke|boom|fire|misc|decals|join]
import numpy as np, sys, os
from scipy.ndimage import gaussian_filter as G, map_coordinates as MC, zoom
from PIL import Image
OUT = '/home/user/real-strike-1v1/client/static/fx/'; TMP = '/opt/build/fx/'; os.makedirs(TMP, exist_ok=True); C = 256
def fbm3(n, rng, oct=((1, 1.), (2, .5), (4, .26), (8, .13), (16, .07)), base=3):
    out = np.zeros((n, n, n), np.float32)
    for f, a in oct:
        k = min(n, base * f + 3); g = rng.standard_normal((k, k, k)).astype(np.float32); z = zoom(g, (n + 2) / (k - 2), order=3)[:n + 2, :n + 2, :n + 2]; s = (z.shape[0] - n) // 2; out += a * z[s:s + n, s:s + n, s:s + n] if z.shape[0] >= n else 0
    return out / out.std()
def render(S, T=None, k=9., ek=1., size=C):  # S,T [x,y,z] y in su, si guarda lungo z
    n = S.shape[0]; dz = 1. / n; s = S * k; e = np.exp(-np.cumsum(s, 2) * dz); pv = np.concatenate([np.ones_like(e[:, :, :1]), e[:, :, :-1]], 2); w = pv * (1 - np.exp(-s * dz)); a = 1 - e[:, :, -1]
    up = np.exp(-np.flip(np.cumsum(np.flip(s, 1), 1), 1) * dz * .8); sd = np.exp(-np.cumsum(s, 0) * dz * .8); m = np.maximum(w.sum(2), 1e-5); R = (w * up).sum(2) / m; B = (w * sd).sum(2) / m; E = np.zeros_like(a) if T is None else (pv * T).sum(2) * dz * ek
    im = np.dstack([R, E, B, a]); im = np.flip(im.transpose(1, 0, 2), 0); im = np.dstack([zoom(im[..., i], size / n, order=3) for i in range(4)]); return np.clip(im, 0, 1)
def edge(im, m=.06):  # niente bordi tagliati
    y, x = np.mgrid[0:C, 0:C] / (C - 1.) * 2 - 1; f = np.clip((1 - np.maximum(np.abs(x), np.abs(y))) / m, 0, 1); im = im.copy(); im[..., 3] *= f; im[..., 1] *= f; return im
def smoke(i):
    rng = np.random.default_rng(100 + i); n = 112; ax = (np.arange(n) + .5) / n * 2 - 1; X, Y, Z = np.meshgrid(ax, ax, ax, indexing='ij'); w = fbm3(n, rng); r = np.sqrt(X * X + (Y * 1.05) ** 2 + Z * Z); d = np.clip((.60 + .17 * w - r) * 5.5, 0, 1); d = d * np.clip(.55 + .45 * fbm3(n, rng, ((2, 1.), (4, .6), (8, .4), (16, .25))), 0, 1.6); return edge(render(G(d, .5), k=5.5 if i % 2 else 7.5))
class Fluid:
    def __init__(s, n, seed): s.n = n; s.u = np.zeros((3, n, n, n), np.float32); s.T = np.zeros((n, n, n), np.float32); s.S = np.zeros((n, n, n), np.float32); s.rng = np.random.default_rng(seed); k = np.fft.fftfreq(n).astype(np.float32) * 2 * np.pi; kz = np.fft.rfftfreq(n).astype(np.float32) * 2 * np.pi; s.K = np.meshgrid(k, k, kz, indexing='ij'); s.k2 = sum(q * q for q in s.K); s.k2[0, 0, 0] = 1; s.idx = np.stack(np.meshgrid(*[np.arange(n, dtype=np.float32)] * 3, indexing='ij'))
    def project(s, div=None):
        U = [np.fft.rfftn(q) for q in s.u]; d = sum(1j * k * q for k, q in zip(s.K, U));
        if div is not None: d = d - np.fft.rfftn(div)
        p = -d / s.k2
        for i in range(3): s.u[i] = np.fft.irfftn(U[i] - 1j * s.K[i] * p, s=(s.n,) * 3).astype(np.float32)
    def curl(s, dt, eps):
        g = lambda f, a: (np.roll(f, -1, a) - np.roll(f, 1, a)) * .5; w = np.stack([g(s.u[2], 1) - g(s.u[1], 2), g(s.u[0], 2) - g(s.u[2], 0), g(s.u[1], 0) - g(s.u[0], 1)]); m = np.sqrt((w * w).sum(0)); N = np.stack([g(m, 0), g(m, 1), g(m, 2)]); N /= np.sqrt((N * N).sum(0)) + 1e-5; s.u += dt * eps * np.cross(N, w, axis=0)
    def adv(s, dt): p = s.idx - s.u * dt; s.u = np.stack([MC(q, p, order=1, mode='nearest') for q in s.u]); s.T = np.clip(MC(s.T, p, order=2, mode='constant', prefilter=False), 0, 4); s.S = np.clip(MC(s.S, p, order=2, mode='constant', prefilter=False), 0, 4)
def boom():
    n = 88; f = Fluid(n, 8); rng = f.rng; X, Y, Z = (f.idx + .5) / n * 2 - 1; w = fbm3(n, rng, base=4); r = np.sqrt(X * X + (Y + .28) ** 2 + Z * Z); b = np.clip((.20 + .05 * w - r) * 14, 0, 1); f.T = b * (1.5 + .35 * w); f.S = b * .9; dirn = np.stack([X, Y + .34, Z]) / (r + .05); f.u = (dirn * np.clip(.42 - r, 0, 1) * 150 * (1 + .55 * w)).astype(np.float32); fr = []; t = 0
    marks = [1, 2, 3, 4, 6, 8, 10, 13, 16, 20, 24, 29, 35, 42, 50, 60]
    for k in range(1, 61):
        dt = .11 if k < 14 else .16; f.curl(dt, 1.5); f.u[1] += dt * (f.T * 13 - f.S * .6); f.project(np.clip(f.T - .25, 0, 2) * (3.4 if k < 7 else .3 if k < 14 else 0)); f.adv(dt); cool = np.exp(-dt * (.55 if k < 10 else .95)); lost = f.T * (1 - cool); f.T *= cool; f.S = f.S * (1 - .010) + lost * .55; f.u *= .985
        if k in marks:
            T = np.clip(f.T - .10, 0, 9); e = T ** 1.6 * 3.2; im = render(f.S, e, 11, 1.7); im = edge(im, .12); g = im[..., 1]; im[..., 1] = np.clip(1 - np.exp(-g * 1.5), 0, 1); fr.append(im)
    return fr
def ball(i):  # sfera di fuoco turbolenta: nucleo incandescente tra creste di fuliggine
    rng = np.random.default_rng(300 + i); n = 112; ax = (np.arange(n) + .5) / n * 2 - 1; X, Y, Z = np.meshgrid(ax, ax, ax, indexing='ij'); a = np.abs(fbm3(n, rng, ((1, 1.), (2, .55), (4, .35), (8, .2)), 3)); b = fbm3(n, rng, ((1, 1.), (2, .6), (4, .5), (8, .35), (12, .2)), 3); r = np.sqrt(X * X + Y * Y + Z * Z); d = np.clip((.52 + .20 * a + .07 * b - r) * 9, 0, 1)
    if i < 8: h = np.clip(.62 - a * .55 + b * .16, 0, 1) ** 1.7; im = render(G(d, .4), G(d, .4) * h * 5.2, 22, 2.6)
    else: im = render(G(d, .5), None, 13)
    im[..., 1] = np.clip(1 - np.exp(-im[..., 1] * 1.6), 0, 1); return edge(im)
def fire():
    n = 80; f = Fluid(n, 3); rng = f.rng; X, Y, Z = (f.idx + .5) / n * 2 - 1; fr = []
    for k in range(66):
        w = fbm3(n, rng, ((2, 1.), (4, .6)), 3) if k % 3 == 0 else w; src = np.clip((.30 + .06 * w - np.sqrt(X * X + ((Y + .74) * 2.6) ** 2 + Z * Z)) * 8, 0, 1); f.T = np.maximum(f.T, src * (1.15 + .3 * w)); dt = .16; f.curl(dt, 1.8); f.u[1] += dt * f.T * 17; f.u[0] += dt * rng.normal() * 2; f.project(np.clip(f.T - .7, 0, 1) * .35); f.adv(dt); f.T *= np.exp(-dt * 1.05); f.u *= .97
        if k >= 34 and (k - 34) % 4 == 0: T = np.clip(f.T - .16, 0, 9); im = render(np.clip(f.T, 0, 1) * .25, T ** 1.5 * 2.6, 6, 2.2); im = edge(im, .12); im[..., 1] = np.clip(1 - np.exp(-im[..., 1] * 1.5), 0, 1); fr.append(im)
    return fr[:8]
yy, xx = np.mgrid[0:C, 0:C]; U = (xx + .5) / C * 2 - 1; V = 1 - (yy + .5) / C * 2
def n2(rng, s, sh=(C, C)): a = G(rng.standard_normal(sh), s, mode='wrap'); return (a - a.mean()) / a.std()
def cell(e=None, a=None, r=.8, b=.8): z = np.zeros((C, C)); return edge(np.dstack([z + r, z if e is None else np.clip(e, 0, 1), z + b, z if a is None else np.clip(a, 0, 1)]))
def star(i):  # vampata vista di fronte
    rng = np.random.default_rng(40 + i); wx, wy = n2(rng, 14) * .05 + n2(rng, 5) * .022, n2(rng, 14) * .05 + n2(rng, 5) * .022; u, v = U + wx, V + wy; r = np.hypot(u, v) + 1e-4; th = np.arctan2(v, u); e = np.exp(-(r / .20) ** 2) * 1.5 + np.exp(-(r / .42) ** 1.6) * .35; k = [5, 6, 4, 7][i % 4]; a0 = rng.uniform(0, 6)
    for j in range(k): a = a0 + j * 2 * np.pi / k + rng.normal() * .22; L = rng.uniform(.45, .88); wd = rng.uniform(.10, .17); d = np.cos(th - a); s = np.abs(np.sin(th - a)) * r; al = r * (d > 0); e += np.exp(-(s / (wd * (1 - al / L * .8).clip(.08, 1))) ** 2) * np.clip(1 - al / L, 0, 1) ** .8 * (d > 0) * .9
    return cell(np.clip(e * (.86 + .14 * n2(rng, 3)), 0, 1.2) * np.clip((.98 - np.hypot(U, V)) * 4, 0, 1), e * .1)
def jet(i):  # vampata vista di lato: bocca a sinistra
    rng = np.random.default_rng(60 + i); u = (U + .90) / 1.8; v = V + (n2(rng, 16) * .06 + n2(rng, 6) * .03) * np.clip(u * 2, 0, 1); L = [.95, .75, .86, .62][i % 4]; w = .05 + .30 * np.sin(np.clip(u / L, 0, 1) * np.pi) ** .8 * (.65 + .35 * np.clip(1 - u / L, 0, 1)); e = np.exp(-(v / w) ** 2 * 1.4) * np.clip((1 - u / L) * 3, 0, 1) * (u > 0) * 1.15; e += np.exp(-((u - .05) / .10) ** 2 - (v / .13) ** 2) * 1.2
    for s in (-1, 1): t = np.clip((u - .02) / .34, 0, 1); c = s * t * (.55 + .2 * rng.random()); e += np.exp(-((v - c) / (.03 + .08 * np.sin(t * np.pi))) ** 2) * (u > .02) * (u < .36) * np.clip(1 - t, 0, 1) * (.75 if i % 2 else .35)
    return cell(np.clip(e * (.84 + .16 * n2(rng, 3)), 0, 1.2), e * .1)
def spray(i, dens=70):  # spruzzo di detriti o sangue verso l'alto
    rng = np.random.default_rng(80 + i); a = np.zeros((C, C)); base = (0, -.78)
    for j in range(dens):
        an = np.pi / 2 + rng.normal() * .42; L = rng.uniform(.25, 1.5) * (1 - abs(an - np.pi / 2) * .5); w = rng.uniform(.006, .022); d = np.array([np.cos(an), np.sin(an)]); pu = (U - base[0]) * d[0] + (V - base[1]) * d[1]; pv = np.abs(-(U - base[0]) * d[1] + (V - base[1]) * d[0]); s0 = L * rng.uniform(.0, .6); a = np.maximum(a, np.clip((w * np.clip((pu - s0) / (L - s0 + 1e-3), 0, 1) ** .5 - pv) * 130, 0, 1) * (pu > s0) * (pu < L) * rng.uniform(.5, 1))
        x, y, q = base[0] + d[0] * L, base[1] + d[1] * L, w * 1.0; a = np.maximum(a, np.clip((q - np.hypot(U - x, V - y)) * 130, 0, 1))
    m = np.exp(-((U / (.18 + .28 * np.clip(V + .8, 0, 2))) ** 2)) * np.clip(1 - (V + .8) / 1.35, 0, 1) * (V > -.85) * np.clip(.6 + .4 * n2(rng, 9), 0, 1) * .6; return cell(None, np.maximum(a, m), .75, .75)
def splash(i):  # macchia di sangue / goccia nebulizzata
    rng = np.random.default_rng(90 + i); q = n2(rng, 18) * .13 + n2(rng, 7) * .07; r = np.hypot(U, V) + q; a = np.clip((.42 - r) * 6, 0, 1) * np.clip(.75 + .3 * n2(rng, 5), 0, 1)
    for j in range(46): an = rng.uniform(0, 7); d = rng.uniform(.3, .88); s = rng.uniform(.008, .035) * (1.2 - d); a = np.maximum(a, np.clip((s - np.hypot(U - np.cos(an) * d, V - np.sin(an) * d)) * 90, 0, 1))
    return cell(None, a, .8, .8)
def chunk(i, el=1.):  # scheggia sfaccettata
    rng = np.random.default_rng(120 + i); m = 8; an = np.sort(rng.uniform(0, 2 * np.pi, m)); k = np.ones((C, C)) * 9
    for a in np.linspace(0, 2 * np.pi, m, endpoint=False) + rng.normal(size=m) * .3: k = np.minimum(k, rng.uniform(.42, .80) - (U * np.cos(a) + V * el * np.sin(a)))
    a = np.clip(k * 60, 0, 1); P = rng.uniform(-.6, .6, (4, 2)); d = np.stack([np.hypot(U + n2(rng, 12) * .04 - p[0], V * el - p[1]) for p in P]); f = d.argmin(0); lit = np.array([.95, .62, .42, .75])[f] + n2(rng, 5) * .06; z = np.zeros((C, C)); return np.dstack([lit.clip(0, 1), z, lit.clip(0, 1), a])
def misc():
    r = np.hypot(U, V); o = [star(i) for i in range(4)] + [jet(i) for i in range(4)]; o2 = [spray(0), spray(1, 46), splash(0), splash(1), splash(2), cell(np.clip(np.exp(-((r - .72) / .07) ** 2), 0, 1) * .8, np.exp(-((r - .72) / .10) ** 2) * .3), cell(None, np.clip(1 - r, 0, 1) ** 1.6), cell(np.clip(np.exp(-(r / .34) ** 2) + np.exp(-(r / .10) ** 2) - .003, 0, 1))]
    o3 = [chunk(i) for i in range(4)] + [chunk(4, 3.6), chunk(5, 4.4)] + [chunk(6, 1.6), chunk(7, 2.2)]; st = np.exp(-(V / (.10 * np.clip(1 - np.abs(U), .02, 1))) ** 2) * np.clip(1 - np.abs(U), 0, 1) ** .7; fl = np.exp(-(r / .16) ** 2) + np.exp(-(np.abs(V) / .018) ** 1.2) * np.clip(1 - np.abs(U) * 1.05, 0, 1) ** 2 + np.exp(-(np.abs(U) / .018) ** 1.2) * np.clip(1 - np.abs(V) * 1.6, 0, 1) ** 2 * .6
    o4 = [cell(st), cell(np.exp(-(r / .3) ** 2)), cell(fl), cell(None, np.exp(-((r - .7) / .16) ** 2) * .6), cell(np.exp(-(V / .16) ** 2) * np.clip((1 - np.abs(U)) * 3, 0, 1)), cell(None, np.clip((.8 - r) * 5, 0, 1)), cell(np.clip(1 - r, 0, 1) ** 2 * .4, np.clip(1 - r, 0, 1) ** 2), cell()]; return o, o2, o3, o4
def bump(h, k): gy, gx = np.gradient(G(h, .8)); return 1 + (gy * 1.0 + gx * .55) * k
def hole(i, kind):
    rng = np.random.default_rng(200 + i); r = np.hypot(U, V); th = np.arctan2(V, U); N1, N2, N3 = n2(rng, 20), n2(rng, 8), n2(rng, 2.5); o = np.full((C, C, 3), .5)
    if kind == 'conc': k = r + N1 * .06 + N2 * .05; ch = np.clip((.44 - k) * 14, 0, 1); h = -np.clip(.44 - k, 0, 1) * 95 + N2 * ch * 3 + N3 * ch * 1.3; v = .5 * (1 + ch * (.16 + .12 * N3)) * (1 + (bump(h, .55) - 1) * ch); hl = np.clip((.20 - (r + N2 * .025)) * 11, 0, 1); v = v * (1 - hl * .95); so = np.clip(1 - r / .92, 0, 1) ** 1.4 * .5 * (1 - ch * .6); v = v * (1 - so); o = np.dstack([v * 1.02, v, v * .975])
    if kind == 'metal': k = r + N2 * .018; hl = np.clip((.17 - k) * 26, 0, 1); rim = np.exp(-((k - .215) / .05) ** 2); h = np.exp(-((k - .20) / .06) ** 2) * 14 - hl * 20; v = .5 * (1 + rim * .75) * bump(h, .30) * (1 - np.exp(-((k - .36) / .10) ** 2) * .28); st = np.clip(np.sin(th * 9 + N1 * 2) * .5 + .5, 0, 1) ** 3 * np.exp(-((k - .33) / .12) ** 2) * .35; v = (v * (1 + st)) * (1 - hl * .96); o = np.dstack([v, v, v * 1.01])
    if kind == 'wood': e = np.hypot(U, V * .42) + N1 * .03 + n2(rng, (14, 1.6)) * .05; ch = np.clip((.36 - e) * 14, 0, 1); fb = n2(rng, (26, 1.0)); v = .5 * (1 + ch * (.62 + .26 * fb)); hl = np.clip((.13 - (r + N2 * .02)) * 18, 0, 1); v = v * (1 - hl * .92) * (1 - np.exp(-((e - .40) / .06) ** 2) * .25); o = np.dstack([v * 1.05, v, v * .86])
    if kind == 'dirt': k = r + N1 * .10 + N2 * .07; d = np.clip(1 - k / .62, 0, 1); v = .5 * (1 - d ** .8 * .62 + np.exp(-((k - .5) / .12) ** 2) * .16 * (1 + N3 * .4)); o = np.dstack([v, v * .985, v * .96])
    if kind == 'glass':
        v = np.zeros((C, C)); m = 15; an = np.sort(rng.uniform(-np.pi, np.pi, m))
        for a in an: L = rng.uniform(.4, .95); d = np.abs(np.sin(th - a + N1 * .03)) * r; v += np.exp(-(d / .008) ** 2) * (np.cos(th - a) > 0) * np.clip(1 - r / L, 0, 1) ** .6
        for q in (.16, .27, .42): v += np.exp(-((r + N2 * .02 - q * (1 + .12 * np.sin(th * 7 + q * 40))) / .007) ** 2) * (np.sin(th * 5 + q * 60) > -.3) * .7
        hl = np.clip((.07 - r) * 40, 0, 1); q = .5 * (1 + np.clip(v, 0, 1) * .95 + np.exp(-(r / .16) ** 2) * .5) * (1 - hl * .8); o = np.dstack([q] * 3)
    if kind == 'blood': q = N1 * .11 + N2 * .06; a = np.clip((.36 - (r + q)) * 9, 0, 1); dr = np.zeros((C, C)); 
    if kind == 'blood':
        for j in range(60): an = rng.uniform(0, 7); d = rng.uniform(.25, .85) ** .9; s = rng.uniform(.01, .045) * (1.25 - d); dr = np.maximum(dr, np.clip((s - np.hypot(U - np.cos(an) * d, V - np.sin(an) * d)) * 90, 0, 1))
        a = np.maximum(a, dr)[..., None] * .92; o = .5 * (1 - a) + np.array([.30, .022, .016]) * a
    if kind == 'scorch': k = r + N1 * .07 + N2 * .05; ra = n2(rng, 3) * .0 + np.clip(np.interp(th, np.linspace(-np.pi, np.pi, 90), np.r_[rng.uniform(.3, 1, 89), .5]), 0, 1); d = np.clip(1.02 - k / (.62 + .36 * ra), 0, 1); v = .5 * (1 - np.clip(d * 1.5, 0, 1) ** .9 * .86); o = np.dstack([v * 1.02, v, v * .97])
    f = np.clip((1 - np.maximum(np.abs(U), np.abs(V))) / .06, 0, 1)[..., None]; return np.clip(.5 + (o - .5) * f, 0, 1)
def main(w):
    if 'smoke' in w: np.save(TMP + 'smoke.npy', np.stack([smoke(i) for i in range(8)]).astype(np.float32))
    if 'boom' in w: np.save(TMP + 'boom.npy', np.stack([ball(i) for i in range(16)]).astype(np.float32))
    if 'fire' in w: np.save(TMP + 'fire.npy', np.stack(fire()).astype(np.float32))
    if 'misc' in w: np.save(TMP + 'misc.npy', np.stack(sum(misc(), [])).astype(np.float32))
    if 'decals' in w:
        L = [('conc', 1), ('conc', 2), ('conc', 3), ('metal', 1), ('metal', 2), ('metal', 3), ('wood', 1), ('wood', 2), ('dirt', 1), ('dirt', 2), ('glass', 1), ('glass', 2), ('blood', 1), ('blood', 2), ('scorch', 1), ('scorch', 2)]; A = np.zeros((1024, 1024, 3))
        for i, (k, s) in enumerate(L): A[i // 4 * C:i // 4 * C + C, i % 4 * C:i % 4 * C + C] = hole(s + i, k)
        Image.fromarray((A * 255 + .5).astype(np.uint8)).save(OUT + 'holes.webp', quality=92, method=6)
    if 'join' in w:
        F = np.concatenate([np.load(TMP + k + '.npy') for k in ('smoke', 'boom')]); M = np.load(TMP + 'misc.npy'); F = np.concatenate([F, M[:8], np.load(TMP + 'fire.npy'), M[8:]]); A = np.zeros((2048, 2048, 4), np.float32)
        for i, f in enumerate(F[:64]): A[i // 8 * C:i // 8 * C + C, i % 8 * C:i % 8 * C + C] = f
        Image.fromarray((A * 255 + .5).astype(np.uint8), 'RGBA').save(OUT + 'fx.webp', quality=88, method=6, exact=True, alpha_quality=88); B = A[..., :3] * 0 + .25; a = A[..., 3:]; pv = B * (1 - a) + a * (A[..., :1] * .7 + A[..., 2:3] * .3); g = A[..., 1:2]; pv = pv + np.dstack([g * 1.6, g * g * 1.1, g ** 4]); Image.fromarray((np.clip(pv, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024)).save(TMP + 'preview.jpg', quality=88)
main(sys.argv[1:])
