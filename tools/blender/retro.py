# Cerca i punti da cui si vede DENTRO un muro: raggi che incontrano prima il retro di una superficie a faccia singola (spigoli aperti, buchi, pannelli girati)
# Uso: retro.py <mappa> [quante]
import bpy, json, sys, math, numpy as np
from collections import Counter, defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = '/opt/build/raw/'; m = sys.argv[1]; J = json.load(open(R + m + '_map.json')); B = open(R + m + '_geo.bin', 'rb').read(); M = json.load(open(f'/home/user/real-strike-1v1/shared/maps/{m}.json')) if m != 'lobby' else dict(bounds=[-9, -7, 9, 9], colliders=[])
V = []; T = []; mat = []; NV = []; nv = 0
for q in J['meshes']:
    g = J['mats'].get(q['m'], {})
    if g.get('double') or g.get('decal') or g.get('blend'): continue
    P = np.frombuffer(B, '<f4', q['n'] * 3, q['p']).reshape(-1, 3); I = np.frombuffer(B, '<u4' if q['w'] else '<u2', q['c'], q['i']).reshape(-1, 3); V.append(P); T.append(I.astype(np.int64) + nv); mat += [q['m'] + ':' + q['k']] * len(I); nv += len(P)
V = np.concatenate(V); T = np.concatenate(T); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; N = np.cross(b - a, c - a); L = np.linalg.norm(N, axis=1); N /= np.maximum(L, 1e-12)[:, None]; vis = BVHTree.FromPolygons(V.tolist(), T.tolist()); x0, z0, x1, z1 = M['bounds']; rng = np.random.default_rng(5); C = Counter(); ex = defaultdict(list); BL = [c for c in M['colliders'] if c['f'] & 1 and c['t'] != 'r']; eyes = 0; rays = 0
def dentro(c, e):
    dx, dy, dz = e.x - c['c'][0], e.y - c['c'][1], e.z - c['c'][2]
    if c['t'] == 'c': return math.hypot(dx, dz) < c['r'] + .25 and abs(dy) < c['h'][1] + .1
    s, k = math.sin(c['y']), math.cos(c['y']); return abs(dx * k - dz * s) < c['h'][0] + .25 and abs(dy) < c['h'][1] + .1 and abs(dx * s + dz * k) < c['h'][2] + .25
while eyes < 900:
    x, z = rng.uniform(x0 + .4, x1 - .4), rng.uniform(z0 + .4, z1 - .4); g = vis.ray_cast((x, 2.3, z), (0, -1, 0)); y = g[0].y if g[0] is not None else 0; e = Vector((x, y + 1.62, z))
    if any(dentro(c, e) for c in BL): continue
    eyes += 1
    for _ in range(400):
        q, t = rng.uniform(0, 2 * math.pi), rng.normal(.06, .28); d = Vector((math.cos(q) * math.cos(t), math.sin(t), math.sin(q) * math.cos(t))); v = vis.ray_cast(e, d); rays += 1
        if v[0] is None or v[3] > 28 or v[3] < .3: continue
        n = N[v[2]]
        if n[0] * d.x + n[1] * d.y + n[2] * d.z > .03:
            w = v; go = 0  # il retro non si disegna: conta solo se subito dietro (8 cm) non c'è una faccia vista di fronte
            while go < 5:
                w = vis.ray_cast(w[0] + d * 1e-4, d, .08 / max(.2, abs(w[1].dot(d))))
                if w[0] is None: break
                nn = N[w[2]]
                if nn[0] * d.x + nn[1] * d.y + nn[2] * d.z < 0: break
                go += 1
            if w[0] is not None and go < 5: continue
            k = (mat[v[2]], round(v[0].x), round(v[0].y / 1.5) * 1.5, round(v[0].z)); C[k] += 1; ex[k].append(tuple(round(q, 2) for q in (*v[0], *e)))
tot = sum(C.values()); print(m, 'raggi', rays, 'dal retro', tot, '%.3f%%' % (100 * tot / rays))
for k, n in C.most_common(int(sys.argv[2]) if len(sys.argv) > 2 else 40): print('RETRO', k[0], n, 'punto', ex[k][0][:3], 'da', ex[k][0][3:])
