# Polsi delle braccia in prima persona: la manica resta solidale all'avambraccio, il guanto entra nella manica con un polsino a maglia.
# Uso: python3 -I tools/armfix.py <arms.glb di soldiers.py> <client/static/models/arms.glb>
import json, struct, sys, numpy as np
src, dst = sys.argv[1:3]; b = open(src, 'rb').read(); n, = struct.unpack('<I', b[12:16]); J = json.loads(b[20:20 + n]); BIN = b[28 + n:]
DT = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.frombuffer(BIN, DT[a['componentType']], a['count'] * k, o).reshape(-1, k).copy()
P = J['meshes'][0]['primitives'][0]; A = P['attributes']; pos, uv, jo, we = [acc(A[k]) for k in ('POSITION', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')]; ix = acc(P['indices']).reshape(-1, 3).astype(int); pos = pos.astype(float); uv = uv.astype(float); we = we.astype(float)
sk = J['skins'][0]; names = [J['nodes'][j]['name'] for j in sk['joints']]; ibm = acc(sk['inverseBindMatrices']); bind = np.linalg.inv(ibm.reshape(-1, 4, 4).transpose(0, 2, 1)); tint = np.full((len(pos), 4), 255.0)
S = lambda a, b_, x: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(x, float) - a) / (b_ - a), 0, 1))
GV = 1 - .268  # v oltre cui la texture è del guanto
def weld(): key = {}; return np.array([key.setdefault(tuple(np.round(p, 5)), len(key)) for p in pos]), len(key)
def loop(faces):  # bordo aperto orientato: elenco di spigoli (a, b) di vertici reali
    e = {}; W = wid
    for f in faces:
        for a, c in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): e[(W[a], W[c])] = (a, c)
    return [v for k, v in e.items() if (k[1], k[0]) not in e]
for side in 'LR':
    F, Hn = names.index(f'Bip01 {side} Forearm'), names.index(f'Bip01 {side} Hand'); E, H = bind[F][:3, 3], bind[Hn][:3, 3]; ax = (H - E) / np.linalg.norm(H - E); wid, nw = weld()
    wp = np.zeros((nw, 3)); wp[wid] = pos; g = uv[:, 1] > GV; sl = np.zeros(nw, bool); gl = np.zeros(nw, bool); gl[wid[g]] = 1; sl[wid[~g]] = 1; mine = wp[:, 0] * np.sign(E[0]) > 0; seam = np.where(sl & gl & mine)[0]
    adj = [set() for _ in range(nw)]
    for a, c, d in wid[ix]: adj[a] |= {c, d}; adj[c] |= {a, d}; adj[d] |= {a, c}
    def layers(mask, k):
        L = np.full(nw, 99); L[seam] = 0; cur = set(seam)
        for q in range(1, k + 1): cur = {x for a in cur for x in adj[a] if mask[x] and L[x] == 99}; L[list(cur)] = q
        return L
    Ls, Lg = layers(sl, 8), layers(gl, 6); fs = ~g[ix].any(1); mf = mine[wid[ix[:, 0]]]
    # manica: più corta, tutta sull'avambraccio
    ms = mine[wid] & ~g; t = (pos - H) @ ax; sh = -.030 * S(-.13, .018, t); pos[ms] += np.outer(sh[ms], ax)
    for i in np.where(ms)[0]:
        for k in range(4):
            if jo[i, k] == Hn: jo[i, k] = F
    kill = mf & np.where(fs, (Ls[wid[ix]] <= 3).all(1), (Lg[wid[ix]] <= 2).all(1)); ix = ix[~kill]; fs = fs[~kill]; mf = mf[~kill]; t = (pos - H) @ ax
    es = [e for e in loop(ix[mf & fs]) if min(t[e[0]], t[e[1]]) > -.06 and max(Ls[wid[e[0]]], Ls[wid[e[1]]]) <= 4]; eg = [e for e in loop(ix[mf & ~fs]) if max(Lg[wid[e[0]]], Lg[wid[e[1]]]) <= 3]
    vs, vg = [sorted({v for e in q for v in e}) for q in (es, eg)]; cs, cg = pos[vs].mean(0), pos[vg].mean(0); th = t[vs].mean(); print(side, 'orlo', len(es), 't %.3f' % th, 'guanto', len(eg), 't %.3f' % t[vg].mean())
    # assi della sezione del polso
    q = pos[vg] - cg; q -= np.outer(q @ ax, ax); w_, V = np.linalg.eigh(q.T @ q); U1 = V[:, 2]; U2 = np.cross(ax, U1); ce = lambda T: H + ax * T + (lambda o: o - ax * (o @ ax))((cg - H) * S(-.09, .02, T) + (cs - H) * (1 - S(-.09, .02, T)) * .8)
    new = {k: [] for k in ('p', 'u', 'j', 'w', 'c')}; base = len(pos); tri = []
    def ring(vv, pf, uf, wf, cf):
        global_i = {}
        for v in vv: global_i[v] = base + len(new['p']); new['p'].append(pf(v)); new['u'].append(uf(v)); h = wf(v); new['j'].append([Hn, F, 0, 0]); new['w'].append([h, 1 - h, 0, 0]); c = cf(v); new['c'].append([c, c, c, 255])
        return global_i
    def strip(edges, r0, r1):
        for a, c in edges: tri.extend([[r0[c], r0[a], r1[a]], [r0[c], r1[a], r1[c]]])
    r0 = {v: v for v in vs}
    for d, k, c in ((.004, .955, 120), (.018, .90, 62), (.040, .80, 28), (.062, .55, 12)):  # interno della manica
        r1 = ring(vs, lambda v: ce(th - d) + (lambda o: o - ax * (o @ ax))(pos[v] - cs) * k + ax * (t[v] - th) * (1 - d / .07), lambda v: uv[v] - [0, 1.22 * d], lambda v: 0.0, lambda v: c); strip(es, r0, r1); r0 = r1
    lo, hi = GV + .009, GV + .052; r0 = {v: v for v in vg}
    def pp(x): r = (x - lo) % (2 * (hi - lo)); return lo + (r if r < hi - lo else 2 * (hi - lo) - r)
    for i, T in enumerate((.006, -.006, -.018, -.031, -.045, -.060, -.078)):  # polsino del guanto
        f = S(.022, -.022, T)
        def pf(v):
            o = pos[v] - cg; o -= ax * (o @ ax); a = np.arctan2(o @ U2 / .0255, o @ U1 / .0325); e = U1 * np.cos(a) * .0325 + U2 * np.sin(a) * .0255; return ce(T) + (o * .97 * (1 - f) + e * f) + ax * (t[v] - t[vg].mean()) * (1 - S(.02, -.03, T))
        ao = 255 * np.clip(1 - .80 * S(th + .022, th - .012, T), .16, 1); r1 = ring(vg, pf, lambda v: np.array([uv[v][0], pp(uv[v][1] - 1.22 * (t[v] - T))]), lambda v: float(S(-.055, .020, T)), lambda v: ao); strip(eg, r0, r1); r0 = r1
    for v in vs: tint[wid == wid[v], :3] = 190
    pos = np.vstack([pos, new['p']]); uv = np.vstack([uv, new['u']]); jo = np.vstack([jo, np.array(new['j'], jo.dtype)]); we = np.vstack([we, new['w']]); tint = np.vstack([tint, new['c']]); ix = np.vstack([ix, tri])
# rimuove i vertici non usati, normali pesate per angolo sui vertici saldati
us = np.unique(ix); mp = np.full(len(pos), -1); mp[us] = np.arange(len(us)); ix = mp[ix]; pos, uv, jo, we, tint = pos[us], uv[us], jo[us], we[us], tint[us]; we /= we.sum(1)[:, None]; wid, nw = weld(); N = np.zeros((nw, 3)); p = pos[ix]; fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
for k in range(3): a, c = p[:, (k + 1) % 3] - p[:, k], p[:, (k + 2) % 3] - p[:, k]; an = np.arccos(np.clip((a * c).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(c, axis=1) + 1e-12), -1, 1)); np.add.at(N, wid[ix[:, k]], fn * an[:, None])
nor = (N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12))[wid]
out = bytearray(); V = []; AC = []
def put(x, ct, ty, tgt=None, **kw):
    while len(out) % 4: out.append(0)
    x = np.ascontiguousarray(x.astype(DT[ct])); V.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': x.nbytes, **({'target': tgt} if tgt else {})}); out.extend(x.tobytes()); AC.append({'bufferView': len(V) - 1, 'componentType': ct, 'count': len(x) if ty != 'SCALAR' else x.size, 'type': ty, **kw}); return len(AC) - 1
at = {'POSITION': put(pos, 5126, 'VEC3', 34962, min=pos.astype('f4').min(0).tolist(), max=pos.astype('f4').max(0).tolist()), 'NORMAL': put(nor, 5126, 'VEC3', 34962), 'TEXCOORD_0': put(uv, 5126, 'VEC2', 34962), 'COLOR_0': put(np.round(tint), 5121, 'VEC4', 34962, normalized=True), 'JOINTS_0': put(jo, 5121, 'VEC4', 34962), 'WEIGHTS_0': put(we, 5126, 'VEC4', 34962)}
P['attributes'] = at; P['indices'] = put(ix.reshape(-1), 5123, 'SCALAR', 34963); sk['inverseBindMatrices'] = put(ibm, 5126, 'MAT4'); J['accessors'] = AC; J['bufferViews'] = V; J['buffers'] = [{'byteLength': len(out)}]
j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); out += b'\0' * (-len(out) % 4); open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(out)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(out), 0x004E4942) + bytes(out)); print('ok', len(pos), 'vertici', len(ix), 'triangoli', len(out) // 1024, 'KB')
