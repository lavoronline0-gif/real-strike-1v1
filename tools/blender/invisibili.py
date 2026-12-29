# Muri invisibili: il giocatore viene fermato da un collisore ma lì non si vede niente (entro 45 cm). Uso: invisibili.py <mappa> [quanti]
import bpy, json, sys, math, numpy as np
from collections import Counter, defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = '/opt/build/raw/'; m = sys.argv[1]; J = json.load(open(R + m + '_map.json')); B = open(R + m + '_geo.bin', 'rb').read(); M = json.load(open(f'/home/user/real-strike-1v1/shared/maps/{m}.json')); V = []; T = []; nv = 0
for q in J['meshes']:
    if J['mats'].get(q['m'], {}).get('decal'): continue
    P = np.frombuffer(B, '<f4', q['n'] * 3, q['p']).reshape(-1, 3); I = np.frombuffer(B, '<u4' if q['w'] else '<u2', q['c'], q['i']).reshape(-1, 3); V.append(P); T.append(I.astype(np.int64) + nv); nv += len(P)
vis = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist()); x0, z0, x1, z1 = M['bounds']; BX = [c for c in M['colliders'] if c['f'] & 1 and c['t'] != 'r']; tot = Counter(); vuoto = Counter(); pos = defaultdict(Counter); ents = [e['p'] for e in M['ents']]
def d2(c, x, z):  # distanza in pianta dal collisore e punto piu' vicino
    dx, dz = x - c['c'][0], z - c['c'][2]
    if c['t'] == 'c': r = math.hypot(dx, dz); return r - c['r'], (c['c'][0] + dx / max(r, 1e-6) * c['r'], c['c'][2] + dz / max(r, 1e-6) * c['r'])
    s, k = math.sin(c['y']), math.cos(c['y']); u, w = dx * k - dz * s, dx * s + dz * k; hu, hw = c['h'][0], c['h'][2]; pu, pw = min(max(u, -hu), hu), min(max(w, -hw), hw); return (math.hypot(u - pu, w - pw) if abs(u) > hu or abs(w) > hw else -1), (c['c'][0] + pu * k + pw * s, c['c'][2] - pu * s + pw * k)
for gx in np.arange(x0 + .3, x1, .35):
    for gz in np.arange(z0 + .3, z1, .35):
        for i, c in enumerate(BX):
            y0, y1 = c['c'][1] - c['h'][1], c['c'][1] + c['h'][1]
            if y1 < .75 or y0 > 1.2: continue
            d, p = d2(c, gx, gz)
            if not .02 < d < .55: continue
            ys = [y for y in (.95, 1.3, 1.65) if y0 < y < y1] or ([y1 - .08] if y1 > .62 else [])
            if not ys: continue
            n = min((vis.find_nearest((p[0], y, p[1]), 3) for y in ys), key=lambda r: r[3] if r[3] is not None else 9); tot[i] += 1
            if n[3] is None or n[3] > .45: vuoto[i] += 1; pos[i][(round(p[0]), round(p[1]))] += 1
print(m, 'collisori toccabili', len(tot))
for i, n in vuoto.most_common(int(sys.argv[2]) if len(sys.argv) > 2 else 30): c = BX[i]; print('INVIS', c['t'], [round(q, 2) for q in c['c']], [round(q, 2) for q in c['h']] if isinstance(c['h'], list) else c['h'], 'y%.2f' % c.get('y', 0), 'vuoto %d/%d' % (n, tot[i]), pos[i].most_common(3))
