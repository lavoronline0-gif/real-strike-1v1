# Costruttori per la base militare: gabbioni, sacchi di sabbia, muri a T, tende, hangar ad arco, torretta, rete mimetica, parabola.
from mapkit import *
PI = math.pi
def grid(m, mat, o, u, v, X, Y, f, tint=1, ch=None, d=1.0, alpha=None, uvs=1.0, uvo=(0, 0), kind='lm', flip=False, bake=True, inside=False):
    """superficie a griglia sul piano (u,v) spostata lungo la normale di f(x,y); con lightmap planare"""
    o, u, v = A(o, float), A(u, float), A(v, float); n = np.cross(u, v); X, Y = A(X, float), A(Y, float); gx, gy = np.meshgrid(X, Y); F = np.vectorize(f, otypes=[float]); z = F(gx, gy); e = .02; dx = (F(gx + e, gy) - F(gx - e, gy)) / (2 * e); dy = (F(gx, gy + e) - F(gx, gy - e)) / (2 * e); N = n - dx[..., None] * u - dy[..., None] * v; N /= np.linalg.norm(N, axis=-1, keepdims=True); P = o + gx[..., None] * u + gy[..., None] * v + z[..., None] * n; nx = len(X); I = []
    for j in range(len(Y) - 1):
        for i in range(nx - 1): q = j * nx + i; I += [q, q + 1, q + nx + 1, q, q + nx + 1, q + nx]
    tile = m.mats[mat]['tile'] / uvs; T = np.ones((gx.size, 4)); T[:, :3] = tint
    if alpha is not None: T[:, 3] = np.vectorize(alpha, otypes=[float])(gx, gy).ravel()
    if kind == 'lm' and ch is None: ch = m.chart(o, u, v, X[-1], Y[-1], d)
    m.add(mat, P.reshape(-1, 3), N.reshape(-1, 3), np.column_stack([(uvo[0] + gx.ravel()) / tile, (uvo[1] - gy.ravel()) / tile]), I, T, kind, ch if kind == 'lm' else None, bake=bake); return ch
HU, HH = 1.07, 1.37
def hesco(m, x, z, yaw, nx, nz=1, rows=1, y=0, tint=(.70, .57, .40), h=HH, col=True, faces='snewu', d=.62, mound=.05, surf='dirt'):
    """fila di gabbioni pieni di terra: nx lungo x locale, nz in profondità, rows piani"""
    r = m.rng; W, D, H = nx * HU, nz * HU, h * rows; K = r.uniform(.6, 1.35, (4, max(nx, nz) + 1, rows)); tt = r.uniform(.90, 1.08)
    def side(q, o, u, n):
        X = np.unique(np.round([i * HU + t * HU for i in range(n) for t in (0, .05, .28, .72, .95)] + [n * HU], 4)); Y = np.unique(np.round([j * h + t * h for j in range(rows) for t in (0, .05, .3, .72, .95)] + [H], 4))
        def f(a, b): a = min(max(a, 0), n * HU - 1e-6); b = min(max(b, 0), H - 1e-6); i, j = int(a / HU), int(b / h); s = (a / HU - i) * 2 - 1; t = (b / h - j) * 2 - 1; return .085 * K[q, i, j] * (1 - abs(s) ** 2.6) * (1 - abs(t) ** 2.6) * (1 - .25 * t) - .012
        grid(m, 'hesco', o, u, (0, 1, 0), X, Y, f, A(tint) * tt, d=d, alpha=lambda a, b: 1 - .38 * math.exp(-b / .35) - .10 * r.random(), uvo=(r.random() * .9 // .076 * .076, 0))
    with m.at(x, y, z, yaw):
        'n' in faces and side(0, (W / 2, 0, -D / 2), (-1, 0, 0), nx); 's' in faces and side(1, (-W / 2, 0, D / 2), (1, 0, 0), nx); 'e' in faces and side(2, (W / 2, 0, D / 2), (0, 0, -1), nz); 'w' in faces and side(3, (-W / 2, 0, -D / 2), (0, 0, 1), nz)
        if 'u' in faces:
            ph = r.uniform(0, 6, 4); g = lambda a, b: -.03 + (mound + .035 * math.sin(a * 2.3 + ph[0]) * math.cos(b * 2.9 + ph[1]) + .03 * math.sin(a * 5.1 + ph[2]) * math.sin(b * 4.3 + ph[3])) * min(1, 6 * min(a, W - a) / HU, 6 * min(b, D - b) / HU); grid(m, 'dirt', (-W / 2, H, D / 2), (1, 0, 0), (0, 0, -1), np.linspace(0, W, nx * 3 + 1), np.linspace(0, D, nz * 3 + 1), g, (1.05, .98, .88), d=d)
        if col: m.col((0, H / 2, 0), (W, H, D), 0, surf)
def bags(m, pts, rows, y=0, thick=1, tint=(.80, .72, .60), col=True, taper=.0, seed=None, gap=()):
    """muretto di sacchi di sabbia lungo una spezzata; gap = [(s0, s1)] interruzioni in metri lungo il percorso"""
    r = m.rng; P = [A((p[0], 0, p[1]), float) for p in pts]; h = .114
    for a, b in zip(P, P[1:]):
        L = np.linalg.norm(b - a); d = (b - a) / L; yaw = math.atan2(-d[2], d[0]); nn = A([-d[2], 0, d[0]]); n = max(1, int(round(L / .47)))
        for q in range(rows):
            k = n if q % 2 == 0 else n - 1 if n > 1 else 1; e0 = 0 if q % 2 == 0 else .235
            for i in range(k):
                s = e0 + (i + .5) * L / n + r.uniform(-.02, .02)
                if any(g0 < s < g1 for g0, g1 in gap): continue
                for t in range(thick): p = a + d * s + nn * ((t - (thick - 1) / 2) * .27 + r.uniform(-.015, .015) - taper * q); m.prop(f'bag{"" if q == rows - 1 else "m"}{int(r.integers(3))}', p[0], y + q * h - (.012 if q == 0 else 0), p[2], yaw + r.uniform(-.09, .09) + (PI if r.random() < .5 else 0), 1.0, pitch=r.uniform(-.04, .04), tint=A(tint) * r.uniform(.84, 1.12))
        if col:
            S = [(0, L)] if not gap else []
            if gap:
                c = 0
                for g0, g1 in sorted(gap):
                    if g0 > c: S.append((c, min(g0, L)))
                    c = g1
                if c < L: S.append((c, L))
            for s0, s1 in S: c = a + d * (s0 + s1) / 2; m.col((c[0], y + rows * h / 2 + .01, c[2]), (s1 - s0 + .06, rows * h + .02, .29 * thick + .02), yaw, 'dirt')
def twall(m, a, b, h=3.6, unit=1.5, mat='conc', tint=(1.0, .97, .90), col=True, skip=(), nums=None):
    """muro di elementi prefabbricati a T rovesciata da a a b (x,z): il lato visibile guarda a destra di a->b (come m.wall)"""
    r = m.rng; a, b = A(a, float), A(b, float); e = b - a; L = float(np.hypot(*e)); n = int(round(L / unit)); w = L / n; yaw = math.atan2(-e[1], e[0]); C = []
    with m.at(a[0], 0, a[1], yaw):
        for i in range(n):
            if i in skip: C.append(None); continue
            t = A(tint) * r.uniform(.90, 1.06); dz, ry_ = r.uniform(-.025, .025), r.uniform(-.012, .012); hh = h + r.uniform(-.02, .02); g = .018
            with m.at((i + .5) * w, 0, dz, ry_):
                x0, x1 = -w / 2 + g, w / 2 - g; W = x1 - x0; th = .15; c = m.rect(mat, (x0, .62, th), (1, 0, 0), (0, 1, 0), W, hh - .62, t, d=.75, uvo=(r.random() * 3, r.random()), ys=[.4, 1.4], kind='lm', grime=0); C.append(c)
                sl = math.hypot(.30, .32); m.rect(mat, (x0, .30, th + .30), (1, 0, 0), (0, .32 / sl, -.30 / sl), W, sl, t, d=.6); m.rect(mat, (x0, 0, th + .30), (1, 0, 0), (0, 1, 0), W, .30, t * .92, d=.6, grime=.5, ys=[.1]); m.rect(mat, (x0, hh, th), (1, 0, 0), (0, 0, -1), W, 2 * th, t * 1.05, d=.5)
                for sx, u in ((x0, 1), (x1, -1)):  # fianchi
                    o = A([sx, 0, -th if u > 0 else th + .30]); uu = A([0, 0, float(u)]); Q = [(-th, 0), (th + .30, 0), (th + .30, .30), (th, .62), (th, hh), (-th, hh)]; m.add(mat, [(sx, y, z) for z, y in Q], [(-u, 0, 0)] * 6, [(z / 3, -y / 3) for z, y in Q], [0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5] if u > 0 else [0, 2, 1, 0, 3, 2, 0, 4, 3, 0, 5, 4], t * .85, 'vl')
                for q in (-.4, .4): m.tube('rust', [(q - .09, hh - .02, 0), (q - .07, hh + .10, 0), (q + .07, hh + .10, 0), (q + .09, hh - .02, 0)], .012, 4, (.6, .5, .45), sub=9)
                if r.random() < .8: m.decal(f'leak{r.integers(3)}', c, W * r.uniform(.3, .7), hh - .62 - .85, r.uniform(.8, 1.3), 1.7, off=.006, a=.75)
                if nums and i % nums == 1: m.decal(f'num{1 + (i // nums) % 8}', c, W * .5, 1.5, .55, off=.008, a=.8)
        if col: m.col((L / 2, h / 2, 0), (L, h, .34), 0, 'concrete'); m.col((L / 2, .3, .15), (L, .6, .62), 0, 'concrete')
    return C
def cloth(m, mat, matin, P, X, Y, sag, tint, tin, d=.6, d2=.6, bk=True):
    """telo su quattro vertici P=[o, o+u, o+u+v, o+v] (piano), esterno e interno; sag(s,t) in metri lungo la normale esterna"""
    o = A(P[0], float); u = A(P[1], float) - o; v = A(P[3], float) - o; w, h = np.linalg.norm(u), np.linalg.norm(v); u, v = u / w, v / h; f = lambda a, b: sag(a / w, b / h); r = m.rng; k = (r.random() * .8, r.random() * .8)
    c = grid(m, mat, o, u, v, X * w, Y * h, f, tint, d=d, alpha=lambda a, b: 1 - .12 * r.random(), uvo=k); g = lambda a, b: -sag(1 - a / w, b / h) + .012; c2 = grid(m, matin, o + u * w, -u, v, (1 - X[::-1]) * w, Y * h, g, tin, d=d2, uvo=k, bake=bk); return c, c2
def tent(m, x, z, yaw, L=9.0, W=5.6, hs=1.85, hr=3.15, bays=4, tint=(.52, .45, .32), doors=(1, 1), side=None, lampy=2.5):
    """tenda da campo con telaio metallico, pareti di tela e due ingressi con teli arrotolati; side = (x0, x1) lato sud sollevato"""
    hw, hl = W / 2, L / 2; tin = A(tint) * .95; ph = m.rng.uniform(0, 6, 8); steel = (.20, .20, .17)
    with m.at(x, 0, z, yaw):
        X = np.linspace(0, 1, bays * 4 + 1); sg = lambda s, t: -.055 * math.sin(PI * (s * bays % 1)) ** 2 * math.sin(PI * min(max(t, 0), 1)) + .012 * math.sin(s * 23 + ph[0]) * math.sin(PI * min(max(t, 0), 1))
        for q in (1, -1): cloth(m, 'canvas', 'canvasin', [(-hl * q - .18 * q, hs - .10, (hw + .16) * q), (hl * q + .18 * q, hs - .10, (hw + .16) * q), (hl * q + .18 * q, hr, 0), (-hl * q - .18 * q, hr, 0)], X, np.linspace(0, 1, 5), sg, tint, tin, .7, .6)
        fold = lambda s, t: .035 * math.sin(s * 40 + ph[1]) * (1 - t) + .02 * math.sin(s * 17 + ph[2]) * t + .02 * math.sin(PI * (s * bays % 1)) ** 2
        for q in (1, -1):
            if q > 0 and side:
                for s0, s1 in ((0, side[0]), (side[1], L)):
                    if s1 - s0 > .1: cloth(m, 'canvas', 'canvasin', [(-hl + s0, 0, hw + .10), (-hl + s1, 0, hw + .10), (-hl + s1, hs, hw), (-hl + s0, hs, hw)], np.linspace(0, 1, max(3, int((s1 - s0) * 3))), np.linspace(0, 1, 3), lambda s, t: .025 * math.sin(s * 14 + ph[3]) * (1 - t), A(tint) * .94, tin * .94, .7, .6); m.col((-hl + (s0 + s1) / 2, hs / 2, hw + .05), (s1 - s0, hs, .1), 0, 'fabric', F_MOVE | F_SIGHT)
                a, b = side; cloth(m, 'canvas', 'canvasin', [(-hl + a, 2.35, hw + 2.0), (-hl + b, 2.35, hw + 2.0), (-hl + b, hs, hw + .02), (-hl + a, hs, hw + .02)], np.linspace(0, 1, 9), np.linspace(0, 1, 4), lambda s, t: -.06 * math.sin(PI * s) * math.sin(PI * t), A(tint) * .97, tin, .7, .6); [m.bar('paint', (-hl + e, 0, hw + 1.98), (-hl + e, 2.36, hw + 1.98), .05, None, steel, ends=False) or m.col((-hl + e, 1.18, hw + 1.98), (.07, 2.36, .07), 0, 'metal') for e in (a + .05, b - .05)]
            else: cloth(m, 'canvas', 'canvasin', [(-hl * q, 0, (hw + .10) * q), (hl * q, 0, (hw + .10) * q), (hl * q, hs, hw * q), (-hl * q, hs, hw * q)], np.linspace(0, 1, bays * 6 + 1), np.linspace(0, 1, 3), fold, A(tint) * .94, tin * .94, .7, .6); m.col((0, hs / 2, (hw + .05) * q), (L, hs, .1), 0, 'fabric', F_MOVE | F_SIGHT)
        for q, dr in zip((1, -1), doors):  # testate con ingresso
            dw, dh = .80, 2.15; top = lambda c: hs + (hr - hs) * (1 - abs(c) / hw); cuts = [-hw, -hw * .75, -hw * .5, -dw, 0, dw, hw * .5, hw * .75, hw]; o = A([hl * q, 0, hw * q]); u = A([0, 0, -float(q)]); ch = [m.chart(o, u, (0, 1, 0), W, hr, .6), m.chart(o + u * W - A([.012 * q, 0, 0]), -u, (0, 1, 0), W, hr, .5)]; n = np.cross(u, A([0, 1., 0]))
            for a, b in zip(cuts, cuts[1:]):
                y0 = dh if dr and abs((a + b) / 2) < dw else 0; Q = A([(a, y0), (b, y0), (b, top(b)), (a, top(a))]); PP = A([o + u * (c + hw) + A([0, y, 0]) for c, y in Q]); UV = [((c + 3) / .8, -y / .8) for c, y in Q]; m.add('canvas', PP, [n] * 4, UV, [0, 1, 2, 0, 2, 3], A(tint) * .92, ch=ch[0]); m.add('canvasin', PP - n * .012, [-n] * 4, UV, [0, 2, 1, 0, 3, 2], tin * .9, ch=ch[1])
            if dr:
                for s in (-1, 1): m.tube('canvas', [(hl * q + .05 * q, 0.05, s * (dw + .10)), (hl * q + .05 * q, dh * .5, s * (dw + .07)), (hl * q + .05 * q, dh, s * (dw + .10))], .075, 7, A(tint) * .8); m.col((hl * q, hs / 2, s * (dw + hw) / 2), (.1, hs, hw - dw), 0, 'fabric', F_MOVE | F_SIGHT)
                m.col((hl * q, (dh + hr) / 2, 0), (.1, hr - dh, W * .5), 0, 'fabric', F_MOVE | F_SIGHT)
            else: m.col((hl * q, hs / 2, 0), (.1, hs, W), 0, 'fabric', F_MOVE | F_SIGHT)
        for i in range(5):  # falda del tetto a gradini per le collisioni
            zc = hw * (i + .5) / 5; yc = hr - (hr - hs) * (i + .5) / 5; [m.col((0, yc, zc * s), (L + .3, .14, hw / 5 + .02), 0, 'fabric', F_MOVE | F_SIGHT) for s in (-1, 1)]
        for i in range(bays + 1):
            X0 = -hl + .06 + i * (L - .12) / bays; [m.bar('paint', (X0, 0, s * (hw - .06)), (X0, hs - .06, s * (hw - .08)), .045, None, steel, ends=False) or m.bar('paint', (X0, hs - .06, s * (hw - .08)), (X0, hr - .10, 0), .045, None, steel, ends=False) for s in (-1, 1)]; m.bar('paint', (X0, hr - .42, -.9), (X0, hr - .42, .9), .03, None, steel, ends=False) if 0 < i < bays else None
        for y, c in ((hr - .11, 0), (hs - .07, hw - .1), (hs - .07, -hw + .1)): m.bar('paint', (-hl + .05, y, c), (hl - .05, y, c), .04, None, steel, ends=False)
        for s in (-1, 1):  # tiranti e picchetti
            for i in range(0, bays + 1): X0 = -hl + i * L / bays; (side and s > 0 and side[0] - .3 < X0 + hl < side[1] + .3) or (m.tube('dark', [(X0, hs - .05, s * (hw + .15)), (X0, .06, s * (hw + 1.15))], .009, 3, (.5, .45, .35), sub=9), m.bar('paint', (X0, -.05, s * (hw + 1.12)), (X0, .16, s * (hw + 1.2)), .025, None, (.25, .24, .22), ends=False))
def quonset(m, x, z, yaw, L=11.0, R=3.7, n=14, base=.35, tint=(.72, .68, .58), back=True, door=3.0, dh=2.9):
    """hangar ad arco in lamiera ondulata: aperto verso +x locale, parete con portone verso -x"""
    seg = 16
    with m.at(x, 0, z, yaw):
        a = np.linspace(0, PI, n + 1); pt = lambda t: A([0, base + R * math.sin(t), R * math.cos(t)])
        for i in range(n):  # da +z verso -z
            p, q = pt(a[i]), pt(a[i + 1]); v = q - p; w = np.linalg.norm(v); v /= w; g = .30 if i in (0, n - 1) else 0; uv = (0, i * w); m.rect('corrold', p + A([-L / 2, 0, 0]), (1, 0, 0), v, L, w, A(tint) * m.rng.uniform(.93, 1.05), d=.62, grime=g, uvo=uv); nn = np.cross(A([1., 0, 0]), v); m.rect('corrold', p + A([L / 2, 0, 0]) - nn * .03, (-1, 0, 0), v, L, w, A(tint) * .92, d=.62, uvo=uv)
        for i in range(seg): t0, t1 = PI * i / seg, PI * (i + 1) / seg; p, q = pt(t0), pt(t1); m.col((0, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2), (L, abs(p[1] - q[1]) + .06, abs(p[2] - q[2]) + .06), 0, 'metal')
        for s in (-1, 1): m.box('conc', (0, 0, s * R), (L + .1, base, .26), 0, (1.0, .97, .9), d=.7, grime=.4)
        for k in range(int(L // 1.8) + 1):  # centine
            X = -L / 2 + .07 + k * (L - .14) / int(L // 1.8); P = [pt(t) * A([0, 1, 1]) - A([0, .06 * math.sin(t), .06 * math.cos(t)]) + A([X, 0, 0]) for t in np.linspace(0, PI, 13)]; [m.bar('paint', p, q, .06, .09, (.16, .19, .17), up=(1, 0, 0), ends=False) for p, q in zip(P, P[1:])]
        for t in (.5, 1.1, PI / 2, PI - 1.1, PI - .5): p = pt(t) - A([0, .1 * math.sin(t), .1 * math.cos(t)]); m.bar('paint', p + A([-L / 2, 0, 0]), p + A([L / 2, 0, 0]), .045, None, (.16, .19, .17), ends=False, seg=3)
        e = [pt(t) for t in np.linspace(0, PI, 25)]; [m.bar('paint', p + A([L / 2, 0, 0]), q + A([L / 2, 0, 0]), .10, .12, (.35, .10, .06), up=(1, 0, 0), ends=False) for p, q in zip(e, e[1:])]
        if back:
            Z = np.unique(np.concatenate([R * np.cos(np.linspace(0, PI, 15)), [-door / 2, door / 2]])); o = A([-L / 2, 0, -R]); u = A([0, 0, 1.]); C1 = m.chart(o, u, (0, 1, 0), 2 * R, base + R, .6); C2 = m.chart(o + u * 2 * R + A([.04, 0, 0]), -u, (0, 1, 0), 2 * R, base + R, .6); H = lambda c: base + math.sqrt(max(R * R - c * c, 0))
            for c0, c1 in zip(Z, Z[1:]):
                y0 = dh if abs((c0 + c1) / 2) < door / 2 else 0; Q = [(c0, y0), (c1, y0), (c1, H(c1)), (c0, H(c0))]; PP = A([(-L / 2, y, c) for c, y in Q]); UV = [(c / 2.4, -y / 2.4) for c, y in Q]; n0 = A([-1., 0, 0]); T = [(*(A(tint) * .9), .6 if y < .01 else 1) for _, y in Q]; m.add('corrold', PP, [n0] * 4, UV, [0, 1, 2, 0, 2, 3], T, ch=C1); m.add('corrold', PP + A([.04, 0, 0]), [-n0] * 4, UV, [0, 2, 1, 0, 3, 2], T, ch=C2)
            for s in (-1, 1): m.col((-L / 2, dh / 2, s * (door / 2 + R) / 2), (.1, dh, R - door / 2), 0, 'metal'); m.bar('paint', (-L / 2 - .01, 0, s * door / 2), (-L / 2 - .01, dh, s * door / 2), .12, .12, (.35, .10, .06))
            m.col((-L / 2, (dh + R + base) / 2, 0), (.1, R + base - dh, R * 1.6), 0, 'metal'); m.bar('paint', (-L / 2 - .01, dh, -door / 2 - .06), (-L / 2 - .01, dh, door / 2 + .06), .12, .12, (.35, .10, .06)); return C1
def tower(m, x, z, yaw, h=3.4, s=1.55, tint=(.86, .80, .68)):
    """torretta di guardia in legno: piattaforma, sacchi di sabbia, tettoia e scala verso +z locale"""
    t = A(tint); wd = lambda a, b, w=.15, hh=None, k=1, **q: m.bar('planks', a, b, w, hh, t * k * m.rng.uniform(.85, 1.1), **q)
    with m.at(x, 0, z, yaw):
        for sx in (-1, 1):
            for sz in (-1, 1): wd((sx * s, -.05, sz * s), (sx * s, h + 2.45, sz * s), .18, seg=1.2, ends=False); m.col((sx * s, h / 2, sz * s), (.2, h, .2), 0, 'wood'); m.col((sx * s, h + 1.7, sz * s), (.18, 1.6, .18), 0, 'wood'); m.box('conc', (sx * s, 0, sz * s), (.42, .14, .42), 0, .9, 'snewu', kind='vl', col=False)
        for sx in (-1, 1): wd((sx * (s + .1), .35, -s), (sx * (s + .1), h - .35, s), .05, .14); wd((sx * (s + .1), .35, s), (sx * (s + .1), h - .35, -s), .05, .14)
        wd((-s, .35, -s - .1), (s, h - .35, -s - .1), .05, .14); wd((s, .35, -s - .1), (-s, h - .35, -s - .1), .05, .14)
        for sz in (-1, 0, 1): wd((-s - .2, h - .2, sz * s), (s + .2, h - .2, sz * s), .12, .22)
        m.box('planks', (0, h - .08, 0), (2 * s + .4, .08, 2 * s + .4), 0, t, 'snewud', col=False, d=1.1); m.col((0, h - .1, 0), (2 * s + .4, .2, 2 * s + .4), 0, 'wood')
        e = s + .02; bags(m, [(-e, e), (-e, -e)], 6, h, tint=(.80, .72, .60)); bags(m, [(-e, -e), (e, -e)], 6, h); bags(m, [(e, -e), (e, e)], 6, h); bags(m, [(-e, e), (-.62, e)], 6, h); bags(m, [(.62 + .2, e), (e, e)], 6, h)
        for sx in (-1, 1): wd((sx * (s + .02), h + 2.42, -s - .35), (sx * (s + .02), h + 2.62, s + .35), .08, .16)
        sl = math.hypot(2 * s + .9, .24); v = A([0, -.24 / sl, -(2 * s + .9) / sl]); o = A([-s - .35, h + 2.72, s + .45]); m.rect('corrold', o, (1, 0, 0), tuple(v), 2 * s + .7, sl, (.75, .70, .62), d=.8); nn = np.cross(A([1., 0, 0]), v); m.rect('corrold', o + A([2 * s + .7, 0, 0]) - nn * .03, (-1, 0, 0), tuple(v), 2 * s + .7, sl, (.6, .56, .5), d=.6); m.col((0, h + 2.62, 0), (2 * s + .7, .1, 2 * s + .9), 0, 'metal')
        stairs(m, 0, 0, s + .2 + h * 1.38, 0, 1.15, h, h * 1.38, 'planks', (.46, .40, .30))
def camonet(m, P, y0, sag=.35, nx=9, ny=9, drop=.0, tint=1, col=True):
    """rete mimetica tesa sui vertici P (quattro punti con quota), con avvallamenti; colonna di sostegno agli angoli"""
    P = [A(p, float) for p in P]; r = m.rng; ph = r.uniform(0, 6, 4); S, T = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); Q = np.zeros((ny, nx, 3))
    for j in range(ny):
        for i in range(nx): s, t = S[j, i], T[j, i]; q = P[0] * (1 - s) * (1 - t) + P[1] * s * (1 - t) + P[2] * s * t + P[3] * (1 - s) * t; k = 4 * s * (1 - s) + 4 * t * (1 - t); Q[j, i] = q - A([0, sag * (16 * s * (1 - s) * t * (1 - t)) ** .8 + .10 * math.sin(s * 9 + ph[0]) * math.sin(t * 8 + ph[1]), 0])
    dx = np.gradient(Q, axis=1); dy = np.gradient(Q, axis=0); N = np.cross(dy, dx); N /= np.linalg.norm(N, axis=-1, keepdims=True); N *= np.sign(N[..., 1:2] + 1e-9); W, H = np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[3] - P[0]); I = []
    for j in range(ny - 1):
        for i in range(nx - 1): q = j * nx + i; I += [q, q + nx, q + nx + 1, q, q + nx + 1, q + 1]
    m.add('net', Q.reshape(-1, 3), N.reshape(-1, 3), np.column_stack([S.ravel() * W / 2.6, T.ravel() * H / 2.6]), I, tint, 'vl')
def dish(m, x, y, z, yaw, r=.9, el=.6, tint=(.75, .72, .62)):
    """antenna parabolica su treppiede"""
    with m.at(x, y, z, yaw):
        for a in (0, 2.1, 4.2): m.bar('paint', (.55 * math.cos(a), 0, .55 * math.sin(a)), (0, .9, 0), .05, None, A(tint) * .5, ends=False)
        with m.at(0, 1.05, 0, 0, el):
            k, n = 5, 18; P, N, UV, I = [], [], [], []
            for sd in (0, 1):
                b = len(P)
                for i in range(k + 1):
                    for j in range(n + 1): q = r * i / k; a = 2 * PI * j / n; zz = -.22 * r * (i / k) ** 2 * 1.4; P.append((q * math.cos(a), q * math.sin(a), zz - .02 * sd * -1)); g = A([-.62 * i / k * math.cos(a), -.62 * i / k * math.sin(a), -1.]) * (1 if sd == 0 else -1); N.append(g / np.linalg.norm(g)); UV.append((P[-1][0] / 2, P[-1][1] / 2))
                for i in range(k):
                    for j in range(n): q = b + i * (n + 1) + j; I += [q, q + n + 2, q + 1, q, q + n + 1, q + n + 2] if sd else [q, q + 1, q + n + 2, q, q + n + 2, q + n + 1]
            m.add('paint', P, N, UV, I, tint); [m.bar('paint', (r * .8 * math.cos(a), r * .8 * math.sin(a), -.2 * r), (0, 0, -.75 * r), .02, None, A(tint) * .6, ends=False) for a in (PI / 2, PI * 7 / 6, -PI / 6)]; m.cyl('paint', (0, 0, -.82 * r), .06, .14, 8, axis='z', tint=A(tint) * .5, caps='ud')
def mast(m, x, y, z, h, w=.42, tint=(.55, .10, .06), guys=4, gr=5.0):
    """traliccio radio triangolare con tiranti"""
    V = [A([w * .577 * math.cos(a), 0, w * .577 * math.sin(a)]) for a in (0, 2.094, 4.189)]; o = A([x, y, z], float); k = int(h / .8)
    for a in V: m.bar('paint', o + a, o + a + A([0, h, 0]), .04, None, tint, ends=False, seg=3)
    for i in range(k):
        for j in range(3): a, b = V[j], V[(j + 1) % 3]; c = i * h / k; m.bar('paint', o + a + A([0, c, 0]), o + b + A([0, c + h / k, 0]), .02, None, (.7, .7, .68) if (i // 3) % 2 else tint, ends=False, seg=9)
    m.tube('paint', [o + A([0, h, 0]), o + A([0, h + 2.2, 0])], .02, 5, (.6, .6, .6)); [m.tube('dark', [o + A([0, h * f, 0]), (x + gr * math.cos(q), y + .05, z + gr * math.sin(q))], .009, 3, (.4, .4, .4), sub=99) for f in (.55, .97) for q in np.arange(guys) * 2 * PI / guys + .4]; m.ccol((x, y + h / 2, z), .2, h, 'metal')
def drift(m, a, b, w=1.1, h=.22, og=(28, 21), tile=3.5, y=0, mat='sand', ends=True):
    """cumulo di sabbia portata dal vento contro una parete da a a b (x,z): il lato aperto è a destra di a->b; UV continue col terreno"""
    a, b = A(a, float), A(b, float); e = b - a; L = float(np.hypot(*e)); e /= L; n = A([-e[1], e[0]]); r = m.rng; k = max(2, int(L / .7)); ph = r.uniform(0, 6, 4); V, N, UV, T, I = [], [], [], [], []; S = np.linspace(0, L, k + 1); fall = (0, .28, .62, 1.0); prof = (1, .62, .20, -.03)
    H = lambda s: h * (.55 + .45 * math.sin(s * 1.1 + ph[0]) * math.sin(s * .47 + ph[1]) + .12 * math.sin(s * 3.1 + ph[2])) * (min(1, s / .5, (L - s) / .5) if ends else 1); WW = lambda s: w * (.70 + .30 * math.sin(s * .8 + ph[3])) * (.35 + .65 * (min(1, s / .6, (L - s) / .6) if ends else 1))
    for s in S:
        for f, q in zip(fall, prof): p = a + e * s + n * f * WW(s); hh = max(H(s), .004); V.append((p[0], y + q * hh, p[1])); sl = hh / WW(s) * 1.2 * (1 if f < .9 else .3); g = A([n[0] * sl, 1, n[1] * sl]); N.append(g / np.linalg.norm(g)); UV.append(((p[0] + og[0]) / tile, (p[1] - og[1]) / tile)); T.append((1.02, 1.0, .98, 1))
    for i in range(k):
        for j in range(3): q = i * 4 + j; I += [q, q + 1, q + 5, q, q + 5, q + 4]
    f = np.cross(A(V[1]) - A(V[0]), A(V[5]) - A(V[0])); I = I if f[1] > 0 else [I[i + d] for i in range(0, len(I), 3) for d in (0, 2, 1)]; m.add(mat, V, N, UV, I, T, 'vl')
