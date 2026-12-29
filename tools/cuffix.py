# Maniche dei soldati in terza persona: l'orlo segue l'avambraccio (non la mano) e si accorcia di un centimetro.
# Uso: python3 -I tools/cuffix.py <dir sorgente> <dir destinazione> m4 m1 f1 f2
import json, struct, sys, numpy as np
DT = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
for key in sys.argv[3:]:
    b = bytearray(open(f'{sys.argv[1]}/{key}.glb', 'rb').read()); n, = struct.unpack('<I', b[12:16]); J = json.loads(b[20:20 + n]); O = 28 + n
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = NC[a['type']]; o = O + v.get('byteOffset', 0) + a.get('byteOffset', 0); assert not v.get('byteStride'); return np.frombuffer(b, DT[a['componentType']], a['count'] * k, o).reshape(-1, k)  # vista scrivibile sul file
    sk = J['skins'][0]; names = [J['nodes'][j]['name'] for j in sk['joints']]; bind = np.linalg.inv(acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)); tot = 0
    for me in J['meshes']:
        for P in me['primitives']:
            A = P['attributes']; pos, uv, jo, we = [acc(A[k]) for k in ('POSITION', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')]; ix = acc(P['indices']).reshape(-1, 3).astype(int); par = np.arange(len(pos))
            def f(a):
                while par[a] != a: par[a] = par[par[a]]; a = par[a]
                return a
            for a, c, d in ix: ra = f(a); par[f(c)] = ra; par[f(d)] = ra
            isl = np.array([f(i) for i in range(len(pos))])
            for side in 'LR':
                F, H = names.index(f'Bip01 {side} Forearm'), names.index(f'Bip01 {side} Hand'); fin = [i for i, x in enumerate(names) if x.startswith(f'Bip01 {side} Finger')]; e, h = bind[F][:3, 3], bind[H][:3, 3]; ax = (h - e) / np.linalg.norm(h - e)
                wf = (we * (jo == F)).sum(1); wh = (we * (jo == H)).sum(1); wg = (we * np.isin(jo, fin)).sum(1); glove = {i for i in np.unique(isl) if wg[isl == i].sum() > 1}
                m = np.array([i not in glove for i in isl]) & (wh > .001); t = (pos - h) @ ax; z = np.clip((t + .10) / .118, 0, 1); near = np.array([i not in glove for i in isl]) & ((wf + wh) > .5)
                ig = np.isin(isl, list(glove)); R5 = lambda q: {tuple(np.round(p, 5)) for p in pos[q & (np.abs(t) < .03)]}; seam = R5(ig) & R5(~ig); keep = np.array([tuple(np.round(p, 5)) in seam for p in pos])
                sh = -max(.012, t[m].max() - .005) * z * z * (3 - 2 * z) * (near & ~keep); pos += np.outer(sh, ax).astype('f4'); jo[(jo == H) & m[:, None]] = F
                k = np.where(keep & (np.abs(t) < .03) & ((wf + wh) > .5))[0]; c = pos[k].mean(0); q = pos[k] - c; q -= np.outer(q @ ax, ax); r = np.linalg.norm(q, axis=1); print('  collo', len(k), 'r %.3f-%.3f' % (r.min(), r.max()), 't %.3f' % t[k].mean())
                pos[k] = (c - ax * .034 + q / r[:, None] * np.clip(r * 1.5, .024, .031)[:, None]).astype('f4'); jo[k] = [H, F, 0, 0]; we[k] = [.3, .7, 0, 0]; tot += int(m.sum()); print(key, side, 'vertici manica', int(m.sum()), 'isole guanto', len(glove), 't max %.3f' % t[m].max() if m.any() else '')
    open(f'{sys.argv[2]}/{key}.glb', 'wb').write(b)
