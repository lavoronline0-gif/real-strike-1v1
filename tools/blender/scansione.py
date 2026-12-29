# Cerca difetti nelle mappe esportate confrontando a raggi la geometria visibile con le collisioni.
# Uso: scansione.py <mappa>   ->  BUCO = il collisore c'è ma non si vede nulla;  FANTASMA = si vede un oggetto che non blocca il giocatore
import bpy, json, sys, math, numpy as np
from collections import Counter, defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = '/opt/build/raw/'; m = sys.argv[1]; J = json.load(open(R + m + '_map.json')); B = open(R + m + '_geo.bin', 'rb').read(); M = json.load(open(f'/home/user/real-strike-1v1/shared/maps/{m}.json'))
V = []; T = []; mat = []; nv = 0
for q in J['meshes']:
    P = np.frombuffer(B, '<f4', q['n'] * 3, q['p']).reshape(-1, 3); I = np.frombuffer(B, '<u4' if q['w'] else '<u2', q['c'], q['i']).reshape(-1, 3); V.append(P); T.append(I.astype(np.int64) + nv); mat += [q['m']] * len(I); nv += len(P)
V = np.concatenate(V); T = np.concatenate(T); vis = BVHTree.FromPolygons(V.tolist(), T.tolist())
cv, ct, own = [], [], []; mt = []
def quad(a): b = len(cv); cv.extend(a); ct.append((b, b + 1, b + 2)); ct.append((b, b + 2, b + 3)); own.extend([i, i]); mt.extend([M['colliders'][i]['f'] & 1] * 2)
for i, c in enumerate(M['colliders']):
    x, y, z = c['c']
    if c['t'] == 'b':
        hx, hy, hz = c['h']; s, k = math.sin(c['y']), math.cos(c['y']); p = lambda u, v, w: (x + u * hx * k + w * hz * s, y + v * hy, z - u * hx * s + w * hz * k)
        for f in (((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))): quad([p(*e) for e in f])
    elif c['t'] == 'c':
        r, h = c['r'], c['h'] if not isinstance(c['h'], list) else c['h'][1]
        for a in range(16): a0, a1 = a * math.pi / 8, (a + 1) * math.pi / 8; quad([(x + r * math.cos(a0), y - h, z + r * math.sin(a0)), (x + r * math.cos(a1), y - h, z + r * math.sin(a1)), (x + r * math.cos(a1), y + h, z + r * math.sin(a1)), (x + r * math.cos(a0), y + h, z + r * math.sin(a0))])
for i, c in enumerate(M['colliders']): # rampe
    if c['t'] == 'r':
        x, y, z = c['c']; hx, hy, hz = c['h']; s, k = math.sin(c['y']), math.cos(c['y']); p = lambda u, v, w: (x + u * hx * k + w * hz * s, y + v * hy, z - u * hx * s + w * hz * k); quad([p(-1, -1, -1), p(1, -1, -1), p(1, 1, 1), p(-1, 1, 1)]); quad([p(-1, -1, 1), p(1, -1, 1), p(1, 1, -1), p(-1, 1, -1)])
sel = [j for j in range(len(ct)) if M['colliders'][own[j]]['f'] & 4 and M['colliders'][own[j]]['t'] != 'r']; own4 = [own[j] for j in sel]; mov = BVHTree.FromPolygons(cv, [ct[j] for j in range(len(ct)) if mt[j]]); col = BVHTree.FromPolygons(cv, [ct[j] for j in sel]); own = own4; x0, z0, x1, z1 = M['bounds']; hit = Counter(); miss = Counter(); where = defaultdict(list); gh = Counter(); gm = defaultdict(Counter)
allc = col
def dentro(c, e):
    dx, dy, dz = e.x - c['c'][0], e.y - c['c'][1], e.z - c['c'][2]
    if c['t'] == 'c': return math.hypot(dx, dz) < c['r'] and abs(dy) < c['h'][1]
    s, k = math.sin(c['y']), math.cos(c['y']); return abs(dx * k - dz * s) < c['h'][0] and abs(dy) < c['h'][1] and abs(dx * s + dz * k) < c['h'][2]
eyes = []
for gx in np.arange(x0 + .8, x1, 2.4):
    for gz in np.arange(z0 + .8, z1, 2.4):
        d = col.ray_cast((gx, 7, gz), (0, -1, 0)); 
        if d[0] is None: continue
        y = d[0].y
        if y > 2.5: d = col.ray_cast((gx, 2.2, gz), (0, -1, 0)); y = d[0].y if d[0] is not None else 0
        e = Vector((gx, y + 1.62, gz)); n = col.find_nearest(e)
        if n[3] is not None and n[3] > .4 and not any(dentro(c, e) for c in M['colliders'] if c['f'] & 1 and c['t'] != 'r'): eyes.append(e)
for e in eyes:
    for a in np.linspace(0, 2 * math.pi, 220, endpoint=False):
        for t in (-.3, -.12, 0, .12, .3, .55):
            d = Vector((math.cos(a) * math.cos(t), math.sin(t), math.sin(a) * math.cos(t))); c = col.ray_cast(e, d)
            v = vis.ray_cast(e, d)
            if c[0] is not None and abs(c[0].x) < abs(x1) + 1.5 and abs(c[0].z) < abs(z1) + 1.5:
                o = own[c[2]]; hit[o] += 1
                if v[0] is None or (v[3] > c[3] and abs((v[0] - c[0]).dot(c[1])) > .55): miss[o] += 1; len(where[o]) < 400 and where[o].append((round(c[0].x, 1), round(c[0].y, 1), round(c[0].z, 1)))
            g = mov.ray_cast(e, d) if v[0] is not None and t in (-.12, 0) and v[3] < 14 else None
            if g and (g[0] is None or v[3] < g[3] - .45) and .35 < v[0].y < 1.9 and abs(v[0].x) < x1 and abs(v[0].z) < z1: k = (round(v[0].x), round(v[0].z)); gh[k] += 1; gm[k][mat[v[2]]] += 1
print(m, 'punti di vista', len(eyes), 'raggi', len(eyes) * 220 * 6)
for o, n in sorted(miss.items(), key=lambda kv: -kv[1])[:int(sys.argv[2]) if len(sys.argv) > 2 else 22]:
    c = M['colliders'][o]; p = Counter(where[o]).most_common(1)[0][0]; print('BUCO', o, c['t'], [round(float(q), 2) for q in c['c']], c.get('h'), c.get('r'), 'y%.2f' % c.get('y', 0), 'mancano %d/%d = %.1f%%' % (n, hit[o], 100 * n / hit[o]), 'es.', p)
for k, n in gh.most_common(int(sys.argv[3]) if len(sys.argv) > 3 else 18): print('FANTASMA', k, n, gm[k].most_common(2))
