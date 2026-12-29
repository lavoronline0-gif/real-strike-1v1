# Costruttori riutilizzabili: container, scale, ringhiere, scaffali, tetti, finestre, recinzioni...
from maplib import *
CW, CH, CL = 2.438, 2.591, 6.058
def corr(m, mat, ch, o, u, v, w, h, dep=.036, tint=1, pitch=.278, dirt=.3, two=True):
    o, u, v = A(o, float), A(u, float), A(v, float); n = np.cross(u, v); k = max(1, round(w / pitch)); p = w / k; prof = [(0, 0), (.37, 0), (.5, 1), (.87, 1), (1, 0)]; X = [((i + a) * p, b * dep) for i in range(k) for a, b in prof[:-1]] + [(w, 0)]; Y = [0, min(.45, h * .3), h] if two else [0, h]; al = [1 - dirt, 1 - dirt * .15, 1] if two else [1, 1]; P, N, UV, I, T = [], [], [], [], []; tile = m.mats[mat]['tile']; ox, oy = m.rng.random(2) * 3
    for (x0, d0), (x1, d1) in zip(X, X[1:]):
        e = A([x1 - x0, d1 - d0]); nn = n * e[0] + u * e[1]; nn /= np.linalg.norm(nn); b = len(P)
        for y, a in zip(Y, al):
            for x, d in ((x0, d0), (x1, d1)): P.append(o + u * x + v * y - n * d); N.append(nn); UV.append(((ox + x) / tile, (oy - y) / tile)); T.append((*np.broadcast_to(tint, 3), a))
        for j in range(len(Y) - 1): q = b + j * 2; I += [q, q + 1, q + 3, q, q + 3, q + 2]
    m.add(mat, P, N, UV, I, A(T), ch=ch, bake=False)
def container(m, x, y, z, yaw, col, logo=None, code=0, opened=False, lt=1, leaves=None, dirty=.32, d=1.0, L=CL):
    W, H = CW, CH; t = A(col, float); hw, hl = W / 2, L / 2; dk = t * .55; doors = []
    with m.at(x, y, z, yaw):
        sides = [('S', (-hl, 0, hw), (1, 0, 0), L), ('N', (hl, 0, -hw), (-1, 0, 0), L)] + ([] if opened else [('E', (hl, 0, hw), (0, 0, -1), W), ('W', (-hl, 0, -hw), (0, 0, 1), W)]); C = {}
        for nm, o, u, w in sides:
            o, u = A(o, float), A(u, float); v = A([0, 1., 0]); n = np.cross(u, v); c = C[nm] = m.rect('paint', o, u, v, w, H, t, d=d, show=False); R = lambda a, b, ww, hh, dd, tt, dirt=0: m.rect('paint', o + u * a + v * b - n * dd, u, v, ww, hh, tt, ch=c, bake=False, grime=dirt, uvo=(m.rng.random() * 2, 0))
            R(0, 0, w, .15, 0, t * .9, .35); R(0, H - .09, w, .09, 0, t); R(0, 0, .13, H, -.002, t, .3); R(w - .13, 0, .13, H, -.002, t, .3); m.rect('paint', o + u * .13 + v * .15, u, -n, w - .26, .06, t * .8, ch=c, bake=False); m.rect('paint', o + u * .13 + v * (H - .09) - n * .075, u, n, w - .26, .075, t * .6, ch=c, bake=False); m.rect('paint', o + u * .13 + v * .15 - n * .075, v, n, H - .24, .075, t * .75, ch=c, bake=False); m.rect('paint', o + u * (w - .13) + v * .15 - n * .075, n, v, .075, H - .24, t * .75, ch=c, bake=False)
            if nm != 'E': corr(m, 'paint', c, o + u * .13 + v * .15 - n * .016, u, v, w - .26, H - .24, tint=t, dirt=dirty)
            else:  # portellone: due ante, aste, maniglie
                R(.13, .15, w - .26, H - .24, .07, (.02, .02, .02))
                for q in (0, 1): R(.15 + q * (w / 2 - .145), .17, w / 2 - .165, H - .29, .03, t * (.97 + .05 * m.rng.random()), dirty)
                for q in (.42, .92, w - .92, w - .42): b = o + u * q + n * .012; m.tube('paint', [b + v * .1, b + v * (H - .06)], .017, 6, (.42, .42, .42), sub=9); [m.box('paint', b + v * yy - n * .01, (.07, .09, .05), 0, dk, col=False, kind='vl') for yy in (.14, H - .2)]; m.bar('paint', b + v * 1.05, b + v * 1.05 + u * (.34 if q < w / 2 else -.34) + n * .012, .03, .018, (.40, .40, .40))
                doors.append(c)
        top = m.rect('paint', (-hl, H, hw), (1, 0, 0), (0, 0, -1), L, W, t * .92, d=d * .8, show=False); corr(m, 'paint', top, (-hl, H - .004, hw), (1, 0, 0), (0, 0, -1), L, W, .018, t * .88, .5, 0, False)
        if y > .3: m.rect('paint', (-hl, 0, -hw), (1, 0, 0), (0, 0, 1), L, W, t * .4, d=.3)
        for sx in (-1, 1):
            for sz in (-1, 1): [m.box('paint', (sx * (hl - .083), yy, sz * (hw - .075)), (.178, .118, .162), 0, dk, col=False, kind='vl') for yy in (0, H - .114)]
        if opened:
            ti = t * .8; k = .055; a = m.rect('paint', (-hl, .15, -hw + k), (1, 0, 0), (0, 1, 0), L, H - .2, ti, d=d, show=False); corr(m, 'paint', a, (-hl, .15, -hw + k), (1, 0, 0), (0, 1, 0), L, H - .2, tint=ti, dirt=.4); a = m.rect('paint', (hl, .15, hw - k), (-1, 0, 0), (0, 1, 0), L, H - .2, ti, d=d, show=False); corr(m, 'paint', a, (hl, .15, hw - k), (-1, 0, 0), (0, 1, 0), L, H - .2, tint=ti, dirt=.4)
            m.rect('planks', (-hl, .15, hw - k), (1, 0, 0), (0, 0, -1), L, W - 2 * k, (.9, .85, .8), d=d); m.rect('paint', (-hl, H - .05, -hw + k), (1, 0, 0), (0, 0, 1), L, W - 2 * k, ti * .9, d=d * .8)
            for sx in (-1, 1): m.box('paint', (sx * (hl - .05), 0, 0), (.1, .15, W), 0, t * .8, faces='ewu', col=False); m.box('paint', (sx * (hl - .05), H - .16, 0), (.1, .16, W), 0, t, faces='ewd', col=False); [m.box('paint', (sx * (hl - .06), .15, sz * (hw - .06)), (.12, H - .3, .12), 0, t, faces='snew', col=False) for sz in (-1, 1)]
            m.col((0, H / 2, hw - .04), (L, H, .08), 0, 'metal'); m.col((0, H / 2, -hw + .04), (L, H, .08), 0, 'metal'); m.col((0, H - .04, 0), (L, .09, W), 0, 'metal'); m.col((0, .075, 0), (L, .15, W), 0, 'wood')
            for sx, sz, an in (leaves if leaves is not None else [(1, 1, 1.9), (1, -1, 1.75), (-1, 1, 1.7), (-1, -1, 2.0)]):  # ante spalancate
                with m.at(sx * hl, .17, sz * (hw - .02), 0):
                    a0 = (math.pi / 2 if sz > 0 else -math.pi / 2) ; r = a0 - an * sx * sz
                    with m.at(0, 0, 0, r): m.box('paint', (.62, 0, 0), (1.17, H - .3, .045), 0, t, d=.8, grime=.3); [m.tube('paint', [(q, -.06, sg * .04), (q, H - .28, sg * .04)], .017, 6, (.42, .42, .42), sub=9) for q in (.35, .85) for sg in (1,)]
        else: m.col((0, H / 2, 0), (L, H, W), 0, 'metal')
        if logo:
            for nm in 'SN': c = C[nm]; lw = L * .52 * lt; m.decal(logo, c, L * .5, H * .55, lw, off=.008)
        for nm in 'SN': m.decal(f'code{code}', C[nm], L - .85, H - .42, .95, off=.008)
        for c in doors: m.decal(f'code{code}', c, W * .74, H - .5, .78, off=-.012); m.decal('dati', c, W * .74, H - 1.0, .55, off=-.012)
        for nm, c in C.items():
            for q in range(2 if nm in 'SN' else 1): m.rng.random() < .7 and m.decal('rustleak' if m.rng.random() < .35 else f'leak{m.rng.integers(3)}', c, m.rng.uniform(.8, c.w - .8), H - .75, m.rng.uniform(.7, 1.3), 1.4, off=.007, a=.8)
    return C
def railing(m, pts, h=1.05, tint=(.72, .5, .06), col=True, post=1.5, toe=True, y0=0):
    for a, b in zip(pts, pts[1:]):
        a, b = A(a, float), A(b, float); L = np.linalg.norm(b - a); k = max(1, int(math.ceil(L / post))); up = A([0, h, 0.])
        for i in range(k + 1): p = a + (b - a) * i / k; m.bar('paint', p, p + up, .045, None, tint, ends=False)
        m.bar('paint', a + up, b + up, .05, .05, tint); m.bar('paint', a + up * .52, b + up * .52, .035, .035, tint)
        if toe: m.bar('paint', a + A([0, .06, 0]), b + A([0, .06, 0]), .012, .12, tint)
        if col: d = b - a; m.col(((a + b) / 2 + up / 2), (math.hypot(d[0], d[2]), h + abs(d[1]), .07), math.atan2(-d[2], d[0]), 'metal', F_MOVE)
def stairs(m, x, y, z, yaw, w, rise, run, mat='grate', tint=(.72, .5, .06), rails=(True, True), n=None, solid=True):
    """scala che sale verso -z locale partendo da (x,y,z)"""
    n = n or int(round(rise / .2)); sr, tr = rise / n, run / n; p = math.atan2(rise, run); Ls = math.hypot(rise, run)
    with m.at(x, y, z, yaw):
        for i in range(n): m.box(mat, (0, (i + 1) * sr - .045, -(i + .5) * tr), (w, .045, tr + .04), 0, 1, 'sud' if i % 2 else 'sud', col=False, kind='vl')
        for sx in (-1, 1): m.bar('paint', (sx * (w / 2 + .03), -.02, .1), (sx * (w / 2 + .03), rise - .08, -run + .02), .05, .24, tint)
        for sx, on in zip((-1, 1), rails):
            if on:
                q = sx * (w / 2 + .03); m.bar('paint', (q, 1.0, 0), (q, rise + 1.0, -run), .05, .05, tint); m.bar('paint', (q, .55, 0), (q, rise + .55, -run), .035, .035, tint); [m.bar('paint', (q, rise * f, -run * f), (q, rise * f + 1.0, -run * f), .045, None, tint, ends=False) for f in np.linspace(0, 1, max(2, int(Ls / 1.4) + 1))]
                for f in np.linspace(0, 1, 5)[:-1]: m.col((q, rise * (f + .125) + .5, -run * (f + .125)), (.06, 1.0 + rise / 4, run / 4), 0, 'metal', F_MOVE)
        t = .2; m.ramp((0, rise / 2 - math.cos(p) * t / 2, -run / 2 - math.sin(p) * t / 2), (w, t, Ls), 0, p, 'metal')
def pallet(m, x, y, z, yaw=0, k=1, tint=1, col=False):
    with m.at(x, y, z, yaw):
        for q in range(k):
            o = q * .146; tt = tint * m.rng.uniform(.8, 1.15)
            for i in range(5): m.box('planks', (0, o + .122, -.35 + i * .175), (1.2, .022, .12), 0, tt * m.rng.uniform(.85, 1.1), 'snewu', col=False, kind='vl')
            for i in range(3): m.box('planks', (-.55 + i * .55, o + .02, 0), (.1, .1, .8), 0, tt * .8, 'snew', col=False, kind='vl')
        if col: m.col((0, k * .073, 0), (1.2, k * .146, .8), 0, 'wood')
def crate(m, x, y, z, yaw, w, h, d, tint=(1, .95, .88), col=True, mat='wood'):
    with m.at(x, y, z, yaw):
        e = .07; m.box(mat, (0, 0, 0), (w, h, d), 0, tint, 'snewu', kind='vl', col=False, rot=False, inset=e + .03); q = A(tint) * .78
        for sx in (-1, 1):
            for sz in (-1, 1): m.box(mat, (sx * (w / 2 - e / 2 + .012), 0, sz * (d / 2 - e / 2 + .012)), (e, h + .012, e), 0, q, 'snewu', kind='vl', col=False, rot=True)
        for yy in (0, h - e): [m.box(mat, (0, yy, sz * (d / 2 + .006)), (w, e, .025), 0, q, 'snud', kind='vl', col=False) for sz in (-1, 1)]; [m.box(mat, (sx * (w / 2 + .006), yy, 0), (.025, e, d), 0, q, 'ewud', kind='vl', col=False) for sx in (-1, 1)]
        if col: m.col((0, h / 2, 0), (w, h, d), 0, 'wood')
def load(m, x, y, z, yaw, kind, col=True):
    """carico su pallet 1.2x0.8"""
    pallet(m, x, y, z, yaw); r = m.rng
    with m.at(x, y + .146, z, yaw):
        if kind == 0: crate(m, 0, 0, 0, 0, 1.12, .82, .76, col=False); H = .82
        elif kind == 1:
            for iy in range(3): [m.prop('cardboard_box_01', -.4 + i * .4, iy * .345, (j - .5) * .0, r.choice([0, math.pi]) + r.uniform(-.05, .05), tint=r.uniform(.8, 1.1)) for i in range(3) for j in range(1)]
            H = 1.03
        elif kind == 2: [m.prop(r.choice(['Barrel_02', 'barrel_03']), -.3 + i * .6, 0, (j - .5) * .0, r.uniform(0, 6), tint=r.uniform(.8, 1.1)) for i in range(2) for j in range(1)]; H = .9
        elif kind == 3: [m.prop('cement_bag', -.3 + (i % 2) * .6 + r.uniform(-.03, .03), (i // 2) * .165, r.uniform(-.03, .03), r.uniform(-.08, .08) + (math.pi if i % 3 else 0), tint=r.uniform(.8, 1.05)) for i in range(8)]; H = .68
        elif kind == 4: [m.prop('industrial_pastic_container', -.36 + (i % 2) * .7, (i // 2) * .4, 0, math.pi / 2 * 0 + r.uniform(-.04, .04), tint=(r.uniform(.5, 1), r.uniform(.6, 1), 1)) for i in range(4)]; H = .82
        else: crate(m, -.3, 0, 0, .04, .5, .5, .7, col=False, tint=(.8, .75, .7)); crate(m, .3, 0, 0, -.05, .52, .62, .7, col=False); H = .6
        if col: m.col((0, H / 2 - .073, 0), (1.16, H + .146, .78), 0, 'wood')
def rack(m, x, z, yaw, bays=2, levels=(0, 1.55, 3.1), fill=.85, H=4.4, c1=(.05, .16, .38), c2=(.80, .27, .03)):
    w, d = 2.7, 1.0
    with m.at(x, 0, z, yaw):
        for i in range(bays + 1):
            X = (i - bays / 2) * w
            for sz in (-1, 1): m.bar('paint', (X, 0, sz * d / 2), (X, H, sz * d / 2), .09, .07, c1); m.box('paint', (X, 0, sz * d / 2), (.15, .012, .14), 0, c1, 'u', col=False, kind='vl'); m.col((X, H / 2, sz * d / 2), (.1, H, .09), 0, 'metal')
            for j in range(int(H // .9)): m.bar('paint', (X, .3 + j * .9, -d / 2 if j % 2 else d / 2), (X, 1.2 + j * .9, d / 2 if j % 2 else -d / 2), .03, None, c1, ends=False)
        for i in range(bays):
            X = (i - (bays - 1) / 2) * w
            for y in levels:
                if y > 0: [m.bar('paint', (X - w / 2 + .04, y - .06, sz * d / 2), (X + w / 2 - .04, y - .06, sz * d / 2), .05, .12, c2) for sz in (-1, 1)]; m.col((X, y - .06, 0), (w, .12, d), 0, 'metal', 1)
                for q in (-1, 1): m.rng.random() < fill and load(m, X + q * .65, y, m.rng.uniform(-.04, .04), m.rng.uniform(-.03, .03) + m.rng.choice([0, math.pi]), int(m.rng.integers(6)))
def spool(m, x, y, z, yaw=0, r=.62, w=.7, tint=(1, .9, .78), col=True):
    with m.at(x, y, z, yaw):
        for yy in (0, w - .06): m.cyl('planks', (0, yy, 0), r, .06, 18, tint=tint, caps='ud')
        m.cyl('rust', (0, .06, 0), r * .55, w - .12, 14, tint=(.35, .3, .3), caps=''); col and m.ccol((0, w / 2, 0), r, w, 'wood')
def fence(m, a, b, h=2.4, col=True, post=2.5):
    a, b = A(a, float), A(b, float); L = np.linalg.norm(b - a); k = max(1, int(round(L / post))); d = (b - a) / L; yaw = math.atan2(-d[2], d[0]); up = A([0, h, 0.])
    m.rect('fence', a, d, (0, 1, 0), L, h, 1, kind='vl')
    for i in range(k + 1): p = a + (b - a) * i / k; m.bar('paint', p, p + up * 1.03, .06, None, (.38, .39, .40), ends=False)
    for f in (.02, 1.0): m.bar('paint', a + up * f, b + up * f, .04, None, (.38, .39, .40)); 
    col and m.col((a + b) / 2 + up / 2, (L, h, .08), yaw, 'metal', F_MOVE)
def winbars(m, x0, y0, w, h, nx, ny, t=.05, tint=(.06, .07, .07), glass=True, z=0):
    """serramento industriale a riquadri nel piano locale z"""
    for i in range(nx + 1): X = x0 + w * i / nx; m.bar('paint', (X, y0, z), (X, y0 + h, z), t if i in (0, nx) else t * .55, .05, tint, up=(0, 0, 1), ends=False)
    for j in range(ny + 1): Y = y0 + h * j / ny; m.bar('paint', (x0, Y, z), (x0 + w, Y, z), .05, t if j in (0, ny) else t * .55, tint, ends=False)
    if glass:
        for f, u in ((.006, (1, 0, 0)), (-.006, (-1, 0, 0))): m.rect('glass', (x0 if f > 0 else x0 + w, y0, z + f), u, (0, 1, 0), w, h, 1, kind='vl')
def facade(m, x, y, z, yaw, cells, kit='modular_factory_facade', floors=2, base=True, crown=True, d=3.0):
    """facciata modulare CC0: cells[f][i] = (muro, infisso) per piano f; guarda verso +z locale"""
    with m.at(x, y, z, yaw):
        n = len(cells[0])
        for f in range(floors):
            Y = (.75 if base else 0) + f * d; i = 0
            for c in cells[f]:
                if c is None: i += 1; continue
                w = 2 if 'garage' in c[0] else 1; X = (i + w) * 3.0; m.prop(f'{kit}.{c[0]}', X, Y, 0, ctr=False); c[1] and m.prop(f'{kit}.{c[1]}', X, Y, 0, ctr=False); i += w
            if f: [m.prop(f'{kit}.cornice03_standard_standard_01' if 'factory' in kit else f'{kit}.cornice_standard_standard_01', (j + 1) * 3.0, Y, 0, ctr=False) for j in range(n)]
        if base: [m.prop(f'{kit}.base_standard_standard_01' if 'factory' in kit else f'{kit}.base_standard_01', (j + 1) * 3.0, 0, 0, ctr=False) for j in range(n)]
        if crown: [m.prop(f'{kit}.crown_standard_standard_01', (j + 1) * 3.0, (.75 if base else 0) + floors * d, 0, ctr=False) for j in range(n)]
