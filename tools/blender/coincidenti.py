# Cerca superfici visibili quasi sovrapposte (sfarfallio e luce sbagliata). Uso: coincidenti.py <mappa> [quante]
import bpy, json, sys, math, numpy as np
from collections import Counter, defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = '/opt/build/raw/'; m = sys.argv[1]; J = json.load(open(R + m + '_map.json')); B = open(R + m + '_geo.bin', 'rb').read(); M = json.load(open(f'/home/user/real-strike-1v1/shared/maps/{m}.json')) if m != 'lobby' else dict(bounds=[-9, -9, 9, 9], colliders=[])
V = []; T = []; mat = []; nv = 0; SKIP = {'decals', 'decal', 'water', 'vetro', 'glass', 'panes', 'fence', 'chain', 'grass', 'leaf', 'leaves', 'dust', 'glow'}
for q in J['meshes']:
    if any(q['m'].startswith(k) for k in SKIP) or q['m'][0] in 'tp' and q['m'][1:].isdigit(): continue
    P = np.frombuffer(B, '<f4', q['n'] * 3, q['p']).reshape(-1, 3); I = np.frombuffer(B, '<u4' if q['w'] else '<u2', q['c'], q['i']).reshape(-1, 3); V.append(P); T.append(I.astype(np.int64) + nv); mat += [q['m'] + ':' + q['k']] * len(I); nv += len(P)
V = np.concatenate(V); T = np.concatenate(T); vis = BVHTree.FromPolygons(V.tolist(), T.tolist()); x0, z0, x1, z1 = M['bounds']; rng = np.random.default_rng(3); C = Counter(); ex = {}; gap = defaultdict(list); W = Counter()
for _ in range(700):
    x, z = rng.uniform(x0 + .5, x1 - .5), rng.uniform(z0 + .5, z1 - .5); g = vis.ray_cast((x, 2.4, z), (0, -1, 0)); y = g[0].y if g[0] is not None else 0; e = Vector((x, y + 1.62, z))
    for _ in range(420):
        a, t = rng.uniform(0, 2 * math.pi), rng.normal(.08, .3); d = Vector((math.cos(a) * math.cos(t), math.sin(t), math.sin(a) * math.cos(t))); v = vis.ray_cast(e, d)
        if v[0] is None or v[3] > 30: continue
        c = abs(v[1].dot(d))
        if c < .12: continue
        for loc, nn, j, dd in vis.find_nearest_range(v[0], .0015):  # facce complanari che si coprono davvero
            if j == v[2] or abs(nn.dot(v[1])) < .995: continue
            A_, B_, C_ = (V[q] for q in T[j]); p_ = np.array(v[0]); e1, e2, r_ = B_ - A_, C_ - A_, p_ - A_; d11, d12, d22, r1, r2 = e1 @ e1, e1 @ e2, e2 @ e2, r_ @ e1, r_ @ e2; det = d11 * d22 - d12 * d12
            if det < 1e-12: continue
            b1, b2 = (d22 * r1 - d12 * r2) / det, (d11 * r2 - d12 * r1) / det
            if b1 > .01 and b2 > .01 and b1 + b2 < .99: k = ('COMPL ' + mat[v[2]], mat[j], round(v[0].x / 1.5) * 1.5, round(v[0].z / 1.5) * 1.5); C[k] += 1; ex[k] = tuple(round(q, 2) for q in v[0]); gap[k].append(dd); break
        w = vis.ray_cast(v[0] + d * 2e-4, d, .03 / c)
        if w[0] is None or w[2] == v[2] or abs(w[1].dot(v[1])) < .995: continue
        s = (w[3] + 2e-4) * c
        if s < .028 and v[1].dot(d) * w[1].dot(d) > 0 and (s < .004 or mat[v[2]] != mat[w[2]]): k = (mat[v[2]], mat[w[2]], round(v[0].x / 1.5) * 1.5, round(v[0].z / 1.5) * 1.5); C[k] += 1; ex[k] = tuple(round(q, 2) for q in v[0]); gap[k].append(s); W[k] += 1 / max(1, v[3])
print(m, 'coppie', len(C))
SMAX = float(sys.argv[3]) if len(sys.argv) > 3 else 99
for k, n in sorted(((k, n) for k, n in C.items() if 1000 * float(np.median(gap[k])) < SMAX), key=lambda kv: -kv[1])[:int(sys.argv[2]) if len(sys.argv) > 2 else 40]: print('SOVR' if ' ' not in k[0] else '', k[0], k[1], 'n', n, 'es', ex[k], 'dist %.1f mm' % (1000 * float(np.median(gap[k]))))
