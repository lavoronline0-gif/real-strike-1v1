# Libreria per costruire le mappe: geometria + atlante lightmap + luce globale (Cycles) + sonde + collisioni, esportate per il gioco.
# Coordinate three.js (Y su). kind 'lm' = superfici con lightmap, 'vl' = oggetti con luce per vertice.
import bpy, numpy as np, math, json, os, sys, ctypes, struct, time, glob
from contextlib import contextmanager
from PIL import Image, ImageFilter
from mathutils import Vector as BV
ROOT = '/home/user/real-strike-1v1/'; sys.path.insert(0, ROOT + 'tools')
import texpack as TP, envcube as EC, maptex as MT
PR = '/opt/build/props/'; F_MOVE, F_SHOT, F_SIGHT = 1, 2, 4
SURF = {k: i for i, k in enumerate(['concrete', 'metal', 'wood', 'dirt', 'glass', 'fabric', 'asphalt', 'brick', 'grass', 'water', 'flesh', 'rubber'])}
A = np.array; t0 = time.time()
def log(*a): print('[%.0fs]' % (time.time() - t0), *a, flush=True)
def ry(a): c, s = math.cos(a), math.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rx(a): c, s = math.cos(a), math.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])
D = math.pi / 180
class Chart:
    def __init__(s, i, o, u, v, w, h, d): s.i, s.o, s.u, s.v, s.w, s.h, s.d, s.n = i, o, u, v, w, h, d, np.cross(u, v)
    def uv(s, P): q = P - s.o; return np.column_stack([np.clip(q @ s.u, 0, s.w), np.clip(q @ s.v, 0, s.h)])
class Map:
    def __init__(s, id, name, bounds, seed=1):
        s.id, s.name, s.bounds = id, name, bounds; s.mats, s.groups, s.bk, s.charts, s.cols, s.ents, s.spawns, s.lamps, s.glows, s.shafts = {}, {}, {}, [], [], [], [], [], [], []; s.X = (np.eye(3), np.zeros(3), 1.0); s.yaw = 0.0; s.glowq = []; s.rng = np.random.default_rng(seed); s.props, s.tiles, s.meta = {}, {}, {}; s.killY = -20
    # ---- trasformazioni ----
    @contextmanager
    def at(s, x=0, y=0, z=0, yaw=0, pitch=0, roll=0, sc=1.0):
        R, t, k = s.X; o = s.X, s.yaw; s.X = (R @ ry(yaw) @ rx(pitch) @ rz(roll), R @ (A([x, y, z], float) * k) + t, k * sc); s.yaw += yaw
        try: yield s
        finally: s.X, s.yaw = o
    def pt(s, p): R, t, k = s.X; return (A(p, float) * k) @ R.T + t
    def mat(s, name, tex=None, tile=2.0, avg=(.4, .4, .4), surf='concrete', **k): s.mats[name] = dict(tex=tex, tile=tile, avg=avg, surf=surf, o=k); return name
    # ---- primitive ----
    def add(s, mat, P, N, UV, I, tint=1, kind='vl', ch=None, show=True, bake=True):
        R, t, k = s.X; P = (np.asarray(P, float) * k) @ R.T + t; N = np.asarray(N, float) @ R.T; n = len(P); T = np.ones((n, 4)); tint = np.asarray(tint, float)
        if tint.ndim == 0: T[:, :3] = tint
        elif tint.ndim == 1: T[:, :len(tint)] = tint
        else: T[:, :tint.shape[1]] = tint
        g = dict(P=P.astype(np.float32), N=N.astype(np.float32), UV=np.asarray(UV, np.float32), T=T.astype(np.float32), I=np.asarray(I, np.int32).reshape(-1, 3))
        if ch is not None: g['C'] = np.full(n, ch.i, np.int32); g['L'] = ch.uv(P).astype(np.float32); kind = 'lm'
        if show: s.groups.setdefault((mat, kind), []).append(g)
        if bake: s.bk.setdefault(kind, []).append((mat, g))
        return g
    def chart(s, o, u, v, w, h, d=1.0): R, t, k = s.X; c = Chart(len(s.charts), s.pt(o), R @ A(u, float), R @ A(v, float), w * k, h * k, d); s.charts.append(c); return c
    def rect(s, mat, o, u, v, w, h, tint=1, ch=None, d=1.0, uvo=(0, 0), xs=None, ys=None, holes=(), kind='lm', grime=0, show=True, bake=True, rot=False, shade=None):
        o, u, v = A(o, float), A(u, float), A(v, float); tile = s.mats[mat]['tile']; n = np.cross(u, v)
        if kind == 'lm' and ch is None: ch = s.chart(o, u, v, w, h, d)
        X = [0, w] + [q for a in holes for q in (a[0], a[2])] + list(xs if xs is not None else np.linspace(0, w, max(1, int(round(w / (2.2 if grime or kind == 'vl' else 6)))) + 1)); Y = [0, h] + [q for a in holes for q in (a[1], a[3])] + list(ys if ys is not None else ([.12, .5, 1.3] if grime else [])) + (list(np.linspace(0, h, max(1, int(round(h / 2))) + 1)) if kind == 'vl' else [])
        X = np.unique(np.round(np.clip(X, 0, w), 4)); Y = np.unique(np.round(np.clip(Y, 0, h), 4)); gx, gy = np.meshgrid(X, Y); P = o + gx.reshape(-1, 1) * u + gy.reshape(-1, 1) * v; nx = len(X); I = []
        for j in range(len(Y) - 1):
            for i in range(nx - 1):
                cx, cy = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2
                if any(a[0] < cx < a[2] and a[1] < cy < a[3] for a in holes): continue
                q = j * nx + i; I += [q, q + 1, q + nx + 1, q, q + nx + 1, q + nx]
        if not I: return ch
        UV = np.column_stack([(uvo[0] + gx.ravel()) / tile, (uvo[1] - gy.ravel()) / tile]); UV = UV[:, ::-1] if rot else UV; T = np.ones((len(P), 4)); t = np.asarray(tint, float); T[:, :3] = t[:3] if t.ndim else t
        if grime: y = gy.ravel(); T[:, 3] = 1 - grime * np.exp(-y / .38) * (.65 + .7 * s.rng.random(len(P)))
        if shade is not None: T[:, 3] *= shade
        I = A(I); used = np.unique(I); mp = np.zeros(len(P), int); mp[used] = np.arange(len(used)); s.add(mat, P[used], np.tile(n, (len(used), 1)), UV[used], mp[I], T[used], kind, ch, show, bake); return ch
    FACES = {'s': ((-.5, 0, .5), (1, 0, 0), (0, 1, 0)), 'n': ((.5, 0, -.5), (-1, 0, 0), (0, 1, 0)), 'e': ((.5, 0, .5), (0, 0, -1), (0, 1, 0)), 'w': ((-.5, 0, -.5), (0, 0, 1), (0, 1, 0)), 'u': ((-.5, 1, .5), (1, 0, 0), (0, 0, -1)), 'd': ((-.5, 0, -.5), (1, 0, 0), (0, 0, 1))}
    def box(s, mat, c, size, yaw=0, tint=1, faces='snewu', d=1.0, col=True, surf=None, flags=7, grime=0, kind='lm', uvo=None, rot=False, ent=None, inset=0):
        w, h, dp = size; gl = lambda q: [inset, q - inset] if inset and q > 2.5 * inset else None
        with s.at(*c, yaw):
            for f in faces:
                o, u, v = s.FACES[f]; a = w if f in 'snud' else dp; b = h if f in 'snew' else dp; s.rect(mat, (o[0] * w, o[1] * h, o[2] * dp), u, v, a, b, tint, None, d, uvo or (s.rng.random() * 3 if s.mats[mat]['o'].get('rnd', 1) else 0, 0), kind=kind, grime=grime if f in 'snew' else 0, rot=rot, xs=gl(a), ys=gl(b))
            if col: s.col((0, h / 2, 0), (w, h, dp), 0, surf or s.mats[mat]['surf'], flags, ent)
    def col(s, c, size, yaw=0, surf='concrete', flags=7, ent=None): R, t, k = s.X; q = dict(t='b', c=[round(float(x), 3) for x in s.pt(c)], h=[round(x * k / 2, 3) for x in size], y=round(s.yaw + yaw, 4), m=SURF[surf], f=flags); q.update({} if ent is None else dict(ent=ent)); s.cols.append(q); return q
    def ccol(s, c, r, h, surf='metal', flags=7, ent=None): R, t, k = s.X; q = dict(t='c', c=[round(float(x), 3) for x in s.pt(c)], r=round(r * k, 3), h=[round(r * k, 3), round(h * k / 2, 3), round(r * k, 3)], y=0, m=SURF[surf], f=flags); q.update({} if ent is None else dict(ent=ent)); s.cols.append(q); return q
    def ramp(s, c, size, yaw, pitch, surf='metal', flags=7): R, t, k = s.X; s.cols.append(dict(t='r', c=[round(float(x), 3) for x in s.pt(c)], h=[round(x * k / 2, 3) for x in size], y=round(s.yaw + yaw, 4), p=round(pitch, 5), m=SURF[surf], f=flags))
    def wall(s, a, b, y0, y1, t, mf, mb=None, ops=(), tint=1, tb=None, grime=.45, col=True, surf=None, d=1.0, db=None, mj=None, cap=True, ends=True, flags=7, uvo=0, ys=None, front=True, back=True):
        """parete da a a b (x,z): il lato 'front' guarda a +z quando a->b va verso +x. ops = [(x0,y0,x1,y1)] aperture"""
        a, b = A(a, float), A(b, float); e = b - a; L = float(np.hypot(*e)); H = y1 - y0; yaw = math.atan2(-e[1], e[0]); mb = mb or mf; mj = mj or mf; tb = tint if tb is None else tb; r = []
        with s.at(a[0], y0, a[1], yaw):
            r.append(s.rect(mf, (0, 0, t / 2), (1, 0, 0), (0, 1, 0), L, H, tint, holes=ops, grime=grime, d=d, uvo=(uvo, 0), ys=ys) if front else None); r.append(s.rect(mb, (L, 0, -t / 2), (-1, 0, 0), (0, 1, 0), L, H, tb, holes=[(L - o[2], o[1], L - o[0], o[3]) for o in ops], grime=grime, d=db or d, uvo=(uvo + .7, 0), ys=ys) if back else None)
            for o in ops:
                w, h = o[2] - o[0], o[3] - o[1]; s.rect(mj, (o[0], o[1], t / 2), (0, 0, -1), (0, 1, 0), t, h, tint, d=d); s.rect(mj, (o[2], o[1], -t / 2), (0, 0, 1), (0, 1, 0), t, h, tint, d=d); s.rect(mj, (o[0], o[3], -t / 2), (1, 0, 0), (0, 0, 1), w, t, tint, d=d)
                if o[1] > .01: s.rect(mj, (o[0], o[1], t / 2), (1, 0, 0), (0, 0, -1), w, t, tint, d=d)
            if cap: s.rect(mj, (0, H, t / 2), (1, 0, 0), (0, 0, -1), L, t, tint, d=d)
            if ends: s.rect(mj, (0, 0, -t / 2), (0, 0, 1), (0, 1, 0), t, H, tint, d=d, grime=grime); s.rect(mj, (L, 0, t / 2), (0, 0, -1), (0, 1, 0), t, H, tint, d=d, grime=grime)
            if col:
                sf = surf or s.mats[mf]['surf']; X = sorted({0, L, *[o[0] for o in ops], *[o[2] for o in ops]}); run = None; B = lambda x0, x1, q0, q1: q1 - q0 > .02 and x1 - x0 > .02 and s.col(((x0 + x1) / 2, (q0 + q1) / 2, 0), (x1 - x0, q1 - q0, t), 0, sf, flags)
                for x0, x1 in zip(X, X[1:]):
                    hs = sorted((o[1], o[3]) for o in ops if o[0] < (x0 + x1) / 2 < o[2])
                    if not hs: run = (run[0] if run else x0, x1); continue
                    if run: B(*run, 0, H); run = None
                    y = 0
                    for q0, q1 in hs: B(x0, x1, y, q0); y = q1
                    B(x0, x1, y, H)
                if run: B(*run, 0, H)
        return r
    def cyl(s, mat, c, r, h, n=14, r2=None, tint=1, caps='u', col=False, surf=None, axis='y', seg=1, flags=7, grime=0, ch=None):
        r2 = r if r2 is None else r2; tile = s.mats[mat]['tile']; a = np.linspace(0, 2 * np.pi, n + 1); y = np.linspace(0, h, seg + 1); aa, yy = np.meshgrid(a, y); rr = r + (r2 - r) * yy / h; sl = (r - r2) / h; P = np.column_stack([(np.cos(aa) * rr).ravel(), yy.ravel(), (np.sin(aa) * rr).ravel()]); N = np.column_stack([np.cos(aa).ravel(), np.full(aa.size, sl), np.sin(aa).ravel()]); N /= np.linalg.norm(N, axis=1, keepdims=True); UV = np.column_stack([(aa * max(r, r2)).ravel() / tile, -yy.ravel() / tile]); I = []; m = n + 1
        for j in range(seg):
            for i in range(n): q = j * m + i; I += [q, q + m, q + m + 1, q, q + m + 1, q + 1]
        T = np.ones((len(P), 4)); T[:, :3] = tint; 
        if grime: T[:, 3] = 1 - grime * np.exp(-yy.ravel() / .3)
        parts = [(P, N, UV, I, T)]
        for f in caps:
            yv, rv, sg = (h, r2, 1) if f == 'u' else (0, r, -1); q = np.column_stack([np.cos(a[:-1]) * rv, np.full(n, yv), np.sin(a[:-1]) * rv]); I2 = [(0, i + 1, i) if sg > 0 else (0, i, i + 1) for i in range(1, n - 1)]; parts.append((q, np.tile([0, sg, 0], (n, 1)), q[:, [0, 2]] / tile, I2, np.tile([*np.broadcast_to(tint, 3), 1.], (n, 1))))
        R = {'y': np.eye(3), 'x': rz(-math.pi / 2), 'z': rx(math.pi / 2)}[axis]
        with s.at(*c):
            for P, N, UV, I, T in parts: s.add(mat, P @ R.T, N @ R.T, UV, I, T, 'vl', ch)
            if col:
                if axis == 'y': s.ccol((0, h / 2, 0), max(r, r2), h, surf or s.mats[mat]['surf'], flags)
                else: q = [h, 2 * r, 2 * r] if axis == 'x' else [2 * r, 2 * r, h]; s.col([h / 2, 0, 0] if axis == 'x' else [0, 0, h / 2], q, 0, surf or s.mats[mat]['surf'], flags)
    def tube(s, mat, pts, r, n=8, tint=1, closed=False, sub=1.5, caps=False):
        """tubo/cavo lungo una spezzata"""
        P0 = [A(p, float) for p in pts]; Q = [P0[0]]
        for a, b in zip(P0, P0[1:]): k = max(1, int(np.linalg.norm(b - a) // sub)); Q += [a + (b - a) * (i + 1) / k for i in range(k)]
        Q = A(Q); m = len(Q); d = np.gradient(Q, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); tile = s.mats[mat]['tile']; ref = A([0, 1, 0.]) if abs(d[0][1]) < .9 else A([1, 0, 0.]); V, N, UV = [], [], []; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); x = np.cross(ref, d[0])
        for i in range(m):
            x = x - d[i] * (x @ d[i]); x /= max(np.linalg.norm(x), 1e-9); y = np.cross(d[i], x); k = 1.0
            if 0 < i < m - 1: c = np.linalg.norm(Q[i + 1] - Q[i - 1]) / max(np.linalg.norm(Q[i + 1] - Q[i]) + np.linalg.norm(Q[i] - Q[i - 1]), 1e-9); k = 1 / max(c, .6)
            for j in range(n + 1): a = 2 * math.pi * j / n; nn = x * math.cos(a) + y * math.sin(a); V.append(Q[i] + nn * r * (k if n <= 5 else 1)); N.append(nn); UV.append((a * r / tile, L[i] / tile))
        I = []
        for i in range(m - 1):
            for j in range(n): q = i * (n + 1) + j; I += [q, q + 1, q + n + 2, q, q + n + 2, q + n + 1]
        s.add(mat, V, N, UV, I, tint)
    def cable(s, mat, a, b, sag, r=.012, tint=1, n=10): t = np.linspace(0, 1, n + 1); a, b = A(a, float), A(b, float); s.tube(mat, [a + (b - a) * q - A([0, 4 * sag * q * (1 - q), 0]) for q in t], r, 4, tint, sub=99)
    def bar(s, mat, a, b, w, h=None, tint=1, up=(0, 1, 0), seg=2.0, I=False, ends=True):
        """profilato scatolare (o a doppio T) da a a b, con luce per vertice"""
        a, b = A(a, float), A(b, float); z = b - a; L = np.linalg.norm(z); z /= L; up = A(up, float); x = np.cross(up, z)
        if np.linalg.norm(x) < 1e-3: x = np.cross(A([1, 0, 0.]), z)
        x /= np.linalg.norm(x); y = np.cross(z, x); h = h or w; tile = s.mats[mat]['tile']; k = max(1, int(round(L / seg))); parts = [(0, 0, w, h)] if not I else [(0, h / 2 - h * .05, w, h * .1), (0, -h / 2 + h * .05, w, h * .1), (0, 0, w * .12, h * .8)]
        for cx, cy, bw, bh in parts:
            c = [(-bw / 2, -bh / 2), (bw / 2, -bh / 2), (bw / 2, bh / 2), (-bw / 2, bh / 2)]; P, N, UV, J = [], [], [], []
            for f in range(4):
                p, q = A(c[f]), A(c[(f + 1) % 4]); e = q - p; nn = A([e[1], -e[0]]) / np.linalg.norm(e); b0 = len(P)
                for i in range(k + 1):
                    for m, qq in enumerate((p, q)): P.append(a + z * L * i / k + x * (qq[0] + cx) + y * (qq[1] + cy)); N.append(x * nn[0] + y * nn[1]); UV.append((m * np.linalg.norm(e) / tile + f * .13, L * i / k / tile))
                for i in range(k): q0 = b0 + i * 2; J += [q0, q0 + 1, q0 + 3, q0, q0 + 3, q0 + 2]
            if ends:
                for zz, sg in ((0, -1), (L, 1)): b0 = len(P); P += [a + z * zz + x * (q[0] + cx) + y * (q[1] + cy) for q in c]; N += [z * sg] * 4; UV += [(q[0] / tile, q[1] / tile) for q in c]; J += [b0, b0 + 1, b0 + 2, b0, b0 + 2, b0 + 3] if sg > 0 else [b0, b0 + 2, b0 + 1, b0, b0 + 3, b0 + 2]
            s.add(mat, P, N, UV, J, tint)
    # ---- oggetti ----
    def prop(s, key, x, y, z, yaw=0, sc=1.0, pitch=0, roll=0, tint=1, col=None, surf='metal', flags=7, ctr=True, bake=True, lit=None, wall=None):
        """istanza di un oggetto preparato. col: 'box' | 'cyl' | (w,h,d) | None"""
        if key not in s.props: d = np.load(PR + key + '.npz'); s.props[key] = {k: d[k] for k in ('P', 'N', 'UV', 'I', 'M')} | dict(mats=json.loads(str(d['mats'])), px=int(d['px']))
        p = s.props[key]; P = p['P']; mn, mx = P.min(0), P.max(0); off = A([(mn[0] + mx[0]) / 2, mn[1], (mn[2] + mx[2]) / 2]) if ctr else np.zeros(3)
        with s.at(x, y, z, yaw, pitch, roll, sc):
            for mi in np.unique(p['M']):
                I = p['I'][p['M'] == mi]; used, inv = np.unique(I, return_inverse=True); mt = p['mats'][mi]
                if lit is not None and 'glass' in mt['name']: q = P[used]; ci, cj = (lit if isinstance(lit, tuple) else (int(s.rng.integers(60)), int(s.rng.integers(60)))); s.add('panes', q - off, p['N'][used], np.column_stack([(ci + (q[:, 0] + 3) / 3) / 4, (cj + (3 - q[:, 1]) / 3) / 4]), inv.reshape(-1, 3), 1, bake=bake); continue
                if wall and 'plaster' in mt['name']: s.add(wall[0], P[used] - off, p['N'][used], p['UV'][used], inv.reshape(-1, 3), wall[1], bake=bake); continue
                if wall and len(wall) > 2 and 'trim' in mt['name']: tint = wall[2]
                al = 'T' if mt.get('mask') else 'A' if s.alpha(mt) else 'O'; s.add(('@' + al + (mt['c'] or key + str(mi))), P[used] - off, p['N'][used], p['UV'][used], inv.reshape(-1, 3), tint, bake=bake); s.tiles.setdefault('@' + al + (mt['c'] or key + str(mi)), (mt, p['px']))
            if col:
                w = mx - mn
                if col == 'cyl': s.ccol((0, w[1] / 2, 0), max(w[0], w[2]) / 2 * .94, w[1], surf, flags)
                else: q = w if col == 'box' else A(col, float); s.col((0, q[1] / 2, 0), q, 0, surf, flags)
        return mx - mn
    _al = {}
    def alpha(s, mt):  # alfa davvero usato (foglie, reti)?
        c = mt['c']
        if not mt['alpha'] or not c: return False
        if c not in s._al: im = Image.open(c); s._al[c] = im.mode in ('RGBA', 'LA', 'P') and np.asarray(im.convert('RGBA').resize((128, 128)))[..., 3].mean() < 215
        return s._al[c]
    def ent(s, type, x, y, z, **k): i = len(s.ents); s.ents.append(dict(type=type, p=[round(float(q), 3) for q in s.pt((x, y, z))], **k)); return i
    def spawn(s, x, y, z, yaw): s.spawns.append(dict(p=[x, y, z], yaw=round(yaw, 4)))
    def lamp(s, x, y, z, power, col=(1, .86, .68), size=.4, spot=None, glow=.5): s.lamps.append((s.pt((x, y, z)), power, col, size, spot)); glow and s.glows.append(dict(p=[round(float(q), 3) for q in s.pt((x, y, z))], c=[round(float(q), 3) for q in col], s=glow))
    def decal(s, name, ch, x, y, w, h=None, rot=0, tint=1, off=.004, a=1.0, mat='decals'):
        """decalcomania sul piano di un riquadro lightmap: x,y = centro in metri nel riquadro"""
        if name not in (s.neon if mat == 'neon' else s.dec)['r'] and name[:4] in ('code', 'dati', 'rust'): return
        r = (s.neon if mat == 'neon' else s.dec)['r'][name]; h = h or w * (r[3] - r[1]) / (r[2] - r[0]); c, q = math.cos(rot), math.sin(rot); P = A([ch.o + ch.u * (x + dx * c - dy * q) + ch.v * (y + dx * q + dy * c) + ch.n * off for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]); X = s.X; s.X = (np.eye(3), np.zeros(3), 1.0); s.add(mat, P, np.tile(ch.n, (4, 1)), [(r[0], r[3]), (r[2], r[3]), (r[2], r[1]), (r[0], r[1])], [0, 1, 2, 0, 2, 3], (*np.broadcast_to(tint, 3), a), ch=ch, bake=False); s.X = X
        if mat == 'neon': s.glowq.append((P, ch.n, s.neon['c'][name]))
        return P
    # ---- atlante lightmap ----
    def pack(s, res):
        n = len(s.charts); W = A([c.w * c.d for c in s.charts]); H = A([c.h * c.d for c in s.charts]); pad = 2
        def go(k, final=False):
            w = np.maximum(np.ceil(W * k), 2).astype(int) + 2 * pad; h = np.maximum(np.ceil(H * k), 2).astype(int) + 2 * pad; rot = h > w; w, h = np.where(rot, h, w), np.where(rot, w, h); big = w > res
            if big.any(): return None
            sky = [(0, 0, res)]; out = [None] * n  # skyline: (x, y, larghezza)
            for i in np.lexsort((-w, -h)):
                best = None
                for j in range(len(sky)):
                    x, y, ww = sky[j]; need = w[i]; k2 = j; yy = 0
                    if x + need > res: break
                    while need > 0: yy = max(yy, sky[k2][1]); need -= sky[k2][2]; k2 += 1
                    if yy + h[i] <= res and (best is None or yy < best[0]): best = (yy, j, x)
                if best is None: return None
                yy, j, x = best; out[i] = (x, yy, w[i], h[i], bool(rot[i])); new = [(x, yy + h[i], w[i])]; e = x + w[i]; k2 = j
                while k2 < len(sky) and sky[k2][0] + sky[k2][2] <= e: k2 += 1
                if k2 < len(sky) and sky[k2][0] < e: a = sky[k2]; new.append((e, a[1], a[0] + a[2] - e)); k2 += 1
                sky[j:k2] = new; m = [sky[0]]
                for a in sky[1:]: m.__setitem__(-1, (m[-1][0], m[-1][1], m[-1][2] + a[2])) if a[1] == m[-1][1] else m.append(a)
                sky = m
            return out
        lo, hi = 2.0, 60.0
        for _ in range(9):
            k = (lo + hi) / 2
            if go(k): lo = k
            else: hi = k
        s.lay = go(lo); s.dens = lo; s.res = res; log('lightmap', n, 'riquadri, densità', round(lo, 1), 'texel/m')
        for c, r in zip(s.charts, s.lay): c.r = r
    def uv1(s, C, L):
        r = A([(c.r[0], c.r[1], c.r[2], c.r[3], c.r[4], c.w, c.h) for c in s.charts], float)[C]; rot = r[:, 4] > .5; a = L[:, 0] / r[:, 5]; b = L[:, 1] / r[:, 6]; a, b = np.where(rot, b, a), np.where(rot, a, b); return np.column_stack([r[:, 0] + 2 + a * (r[:, 2] - 4), r[:, 1] + 2 + b * (r[:, 3] - 4)]) / s.res
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mapbake.py')).read())
