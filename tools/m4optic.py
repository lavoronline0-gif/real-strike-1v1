# Modifica M4: toglie la tacca di mira posteriore, abbassa il mirino anteriore e aggiunge un punto rosso (tubo, attacco, torrette, lente). Lavora sul GLB già esportato.
import json, struct, sys, math, numpy as np
from PIL import Image
F = '/home/user/real-strike-1v1/client/static/models/m4a1.glb'; b = open(F, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[20 + n + 8:]
if any(x['name'] == 'optic' for x in J['nodes']): sys.exit('già modificato')
T = {5126: '<f4', 5123: '<u2', 5125: '<u4'}; K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); k = K[a['type']]; d = np.dtype(T[a['componentType']]); st = v.get('byteStride') or d.itemsize * k; r = np.lib.stride_tricks.as_strided(np.frombuffer(B, np.uint8)[o:], (a['count'], d.itemsize * k), (st, 1)); return np.frombuffer(r.tobytes(), d).reshape(a['count'], k).copy()
M = {}
for x in J['nodes']: p = J['meshes'][x['mesh']]['primitives'][0]; M[x['name']] = dict(t=x.get('translation', [0, 0, 0]), P=acc(p['attributes']['POSITION']), N=acc(p['attributes']['NORMAL']), U=acc(p['attributes']['TEXCOORD_0']), I=acc(p['indices']).reshape(-1, 3).astype(int), m='m4a1')
g = M['body']; P, I = g['P'], g['I']; _, inv = np.unique(np.round(P * 20000), axis=0, return_inverse=True); inv = inv.ravel(); par = np.arange(inv.max() + 1)
def fd(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for t in inv[I]:
    r = [fd(k) for k in t]; m = min(r)
    for k in r: par[k] = m
c = np.array([fd(inv[t[0]]) for t in I]); keep = np.ones(len(I), bool)
for u in np.unique(c):
    q = P[I[c == u].ravel()]; mn, mx = q.min(0), q.max(0)
    if mn[1] >= .1205 and mx[1] > .1275 and mn[2] > -.03 and mx[2] < .016: keep[c == u] = False
    elif mx[1] > .1465 and mn[2] < -.38 and mx[2] < -.38: v = np.unique(I[c == u]); y = P[v, 1]; P[v, 1] = np.where(y > .112, .112 + (y - .112) * .42, y)
print('triangoli tolti', (~keep).sum()); I = I[keep]; used = np.unique(I); mp = np.zeros(len(P), int); mp[used] = np.arange(len(used)); g.update(P=P[used], N=g['N'][used], U=g['U'][used], I=mp[I])
# zona pulita dell'atlante per il metallo dell'ottica
im = np.asarray(Image.open('/home/user/real-strike-1v1/client/static/tex/m4a1_c.webp').convert('RGB'), np.float32) / 255; nr = np.asarray(Image.open('/home/user/real-strike-1v1/client/static/tex/m4a1_n.jpg').convert('RGB'), np.float32) / 255; S = im.shape[0]; from PIL import ImageDraw; cv = Image.new('L', (S, S)); d = ImageDraw.Draw(cv)
for q in M.values(): [d.polygon([tuple(p) for p in t], fill=255) for t in (q['U'][q['I']] * S)]
cv = np.asarray(cv) > 0; w = S // 16; best = None
for y in range(0, S - w, w // 3):
    for x in range(0, S - w, w // 3):
        if cv[y:y + w, x:x + w].mean() < .999: continue
        a, r = im[y:y + w, x:x + w], nr[y:y + w, x:x + w]; s = a.std((0, 1)).mean() * 3 + r.std((0, 1)).mean() + max(0, a.mean() - .16) * 2 + abs(a.mean() - .10); best = min(best, (s, x, y)) if best else (s, x, y)
_, ux, uy = best; print('zona', best, im[uy:uy + w, ux:ux + w].mean((0, 1)), nr[uy:uy + w, ux:ux + w].mean((0, 1))); u0, v0, us = (ux + 2) / S, (uy + 2) / S, (w - 4) / S
OP, ON, OU, OI = [], [], [], []
def add(P, N, I): b = len(OP); OP.extend(P); ON.extend(N); q = np.asarray(P); OI.extend(np.asarray(I) + b); a = np.abs(np.asarray(N)); ax = a.argmax(1); s = q * 1 / .062; uv = np.where((ax == 0)[:, None], s[:, [2, 1]], np.where((ax == 1)[:, None], s[:, [0, 2]], s[:, [0, 1]])); f = np.abs((uv % 2) - 1); OU.extend(np.column_stack([u0 + f[:, 0] * us, v0 + f[:, 1] * us]))
def lathe(prof, c, ax, n=28):  # profilo [(raggio, lungo asse)] con spigoli vivi
    c = np.array(c, float); e = np.eye(3); w = e['xyz'.index(ax)]; a, bb = (e[1], e[2]) if ax == 'x' else (e[2], e[0]) if ax == 'y' else (e[0], e[1])
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        P, N, I = [], [], []; dn = np.array([z1 - z0, -(r1 - r0)]); L = np.hypot(*dn)
        if L < 1e-9: continue
        dn /= L
        for i in range(n + 1): t = 2 * math.pi * i / n; q = a * math.cos(t) + bb * math.sin(t); P += [c + q * r0 + w * z0, c + q * r1 + w * z1]; N += [q * dn[0] + w * dn[1]] * 2
        for i in range(n): k = 2 * i; I += [[k, k + 2, k + 3], [k, k + 3, k + 1]]
        nn = np.cross(np.array(P[2]) - P[0], np.array(P[3]) - P[0]); nn2 = np.cross(np.array(P[3]) - P[0], np.array(P[1]) - P[0]); nn = nn if np.linalg.norm(nn) > np.linalg.norm(nn2) else nn2
        if nn @ N[0] < 0: I = [t[::-1] for t in I]
        add(P, N, I)
def box(c, s, bev=.0012):  # parallelepipedo smussato
    c, h = np.array(c, float), np.array(s, float) / 2; hi = h - bev
    for ax in range(3):
        for sg in (-1, 1):
            u, v = (ax + 1) % 3, (ax + 2) % 3; n = np.zeros(3); n[ax] = sg; P = []
            for a, b2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)): q = np.zeros(3); q[ax] = sg * h[ax]; q[u] = a * hi[u]; q[v] = b2 * hi[v]; P.append(c + q)
            add(P, [n] * 4, [[0, 1, 2], [0, 2, 3]] if sg > 0 else [[0, 2, 1], [0, 3, 2]])
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for a in (-1, 1):
            for b2 in (-1, 1):
                n = np.zeros(3); n[u] = a; n[v] = b2; n /= math.sqrt(2); P = []
                for e, (iu, iv) in ((-1, (1, 0)), (1, (1, 0)), (1, (0, 1)), (-1, (0, 1))): q = np.zeros(3); q[ax] = e * hi[ax]; q[u] = a * (h[u] if iu else hi[u]); q[v] = b2 * (h[v] if iv else hi[v]); P.append(c + q)
                I = [[0, 1, 2], [0, 2, 3]]; nn = np.cross(P[1] - P[0], P[2] - P[0]); I = I if nn @ n > 0 else [t[::-1] for t in I]; add(P, [n] * 4, I)
YC, Z0, Z1, RO, RI = .1655, -.052, -.108, .0205, .0178  # centro ottica, bocca lato occhio, bocca anteriore
lathe([(RI, Z0), (RO - .0008, Z0), (RO, Z0 - .0010), (RO, Z0 - .009), (RO - .0014, Z0 - .0098), (RO - .0014, Z1 + .0118), (RO, Z1 + .011), (RO, Z1 + .001), (RO - .0008, Z1), (RI, Z1), (RI - .0004, Z1 + .003), (RI - .0004, Z0 - .003), (RI, Z0)], (0, YC, 0), 'z', 36)
box((0, .1292, -.080), (.0300, .0072, .040)); box((0, .1385, -.080), (.0150, .0125, .034)); box((0, .1462, -.080), (.0215, .0040, .038)); box((-.0165, .1290, -.080), (.0045, .0100, .036), .0010)
lathe([(0, .0232), (.0052, .0232), (.0060, .0224), (.0060, .0145)], (.0, .1290, -.080), 'x', 14); lathe([(0, .0268), (.0066, .0268), (.0074, .0260), (.0074, .0170)], (0, YC, -.0800), 'x', 22); lathe([(0, .0278), (.0066, .0278), (.0074, .0270), (.0074, .0170)], (0, YC, -.0800), 'y', 22); lathe([(0, .0292), (.0014, .0292), (.0014, .0278)], (0, YC, -.0800), 'y', 8); lathe([(0, .0282), (.0050, .0282), (.0088, .0276), (.0095, .0266), (.0095, .0178)], (0, YC - .0085, -.0915), 'x', 22)
M['optic'] = dict(t=[0, 0, 0], P=np.array(OP, np.float32), N=np.array(ON, np.float32), U=np.array(OU, np.float32), I=np.array(OI), m='m4a1')
LP, LI = [[0, YC, Z1 + .006]], []; n = 28
for i in range(n + 1): t = 2 * math.pi * i / n; LP.append([RI * math.cos(t), YC + RI * math.sin(t), Z1 + .006])
for i in range(n): LI.append([0, i + 1, i + 2])
M['lens'] = dict(t=[0, 0, 0], P=np.array(LP, np.float32), N=np.tile(np.float32([0, 0, 1]), (len(LP), 1)), U=np.zeros((len(LP), 2), np.float32), I=np.array(LI), m='lens')
# scrittura GLB
bin = bytearray(); js = dict(asset=dict(version='2.0', generator='real-strike'), scene=0, scenes=[dict(nodes=list(range(len(M))))], nodes=[], meshes=[], materials=[dict(name='m4a1'), dict(name='lens')], accessors=[], bufferViews=[])
def put(a, tgt, typ, ct, mm=False): js['bufferViews'].append(dict(buffer=0, byteOffset=len(bin), byteLength=a.nbytes, target=tgt)); q = dict(bufferView=len(js['bufferViews']) - 1, componentType=ct, count=len(a), type=typ); mm and q.update(min=[float(x) for x in a.min(0)], max=[float(x) for x in a.max(0)]); js['accessors'].append(q); bin.extend(a.tobytes()); bin.extend(b'\0' * (-len(bin) % 4)); return len(js['accessors']) - 1
for nm, q in M.items():
    w32 = len(q['P']) > 65535; js['meshes'].append(dict(primitives=[dict(attributes=dict(POSITION=put(q['P'].astype('<f4'), 34962, 'VEC3', 5126, True), NORMAL=put(q['N'].astype('<f4'), 34962, 'VEC3', 5126), TEXCOORD_0=put(q['U'].astype('<f4'), 34962, 'VEC2', 5126)), indices=put(q['I'].reshape(-1, 1).astype('<u4' if w32 else '<u2'), 34963, 'SCALAR', 5125 if w32 else 5123), material=1 if q['m'] == 'lens' else 0)])); nd = dict(name=nm, mesh=len(js['meshes']) - 1)
    if any(q['t']): nd['translation'] = [float(x) for x in q['t']]
    js['nodes'].append(nd)
js['buffers'] = [dict(byteLength=len(bin))]; s = json.dumps(js, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); open(F, 'wb').write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(s) + 8 + len(bin)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(bin), b'BIN\0') + bytes(bin)); print('ottica', len(OI), 'tri, file', len(bin) // 1024, 'KB')
