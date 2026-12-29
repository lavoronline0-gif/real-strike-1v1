# Sacchi di sabbia modellati proceduralmente (tre varianti) nel formato degli altri oggetti di scena.
import numpy as np, json, glob
S = '/opt/assets-src/m/hessian_380/1k/'; g = lambda k: glob.glob(S + f'*_{k}_1k.*')[0]; MT = [dict(name='bag', c=g('diff'), n=g('nor_gl'), rm=g('arm'), alpha=False, col=[.5, .42, .3], rough=.95, metal=0.)]
for v in range(3):
    r = np.random.default_rng(40 + v); A, B, C = .262, .070, .152; us = [-1, -.86, -.45, .0, .45, .86, 1]; na = 8; P, N, UV, I = [], [], [], []; ph = r.uniform(0, 6, 6)
    def pt(u, a):
        e = max(0., 1 - abs(u) ** 3.2) ** .5; y = np.sin(a); z = np.cos(a); sq = lambda q: np.sign(q) * abs(q) ** .72; by = B * (.16 + .84 * e) * (1 + .10 * np.sin(2.1 * u + ph[0]) + .06 * np.sin(5 * u + ph[1])); bz = C * (.80 + .20 * e) * (1 + .05 * np.sin(3 * u + ph[2])); x = A * u * (1 + .03 * np.cos(2 * a + ph[3])); return np.array([x, by * sq(y) + B * .92 + .012 * np.sin(2.6 * u + ph[4]), bz * sq(z) + .012 * np.sin(1.7 * u + ph[5])])
    for i, u in enumerate(us):
        for j in range(na + 1):
            a = 2 * np.pi * j / na + np.pi / 8; p = pt(u, a); d = pt(min(1, u + .04), a) - pt(max(-1, u - .04), a); t = pt(u, a + .05) - pt(u, a - .05); n = np.cross(t, d); n /= max(np.linalg.norm(n), 1e-9); c = p - np.array([p[0], B * .92, 0]); n = n if n @ c > 0 else -n; P.append(p); N.append(n); UV.append(((u * .5 + .5) * .62 + .02 + .33 * (v == 1), (j / na) * .72 + .02 + .24 * (v == 2)))
    m = na + 1
    for i in range(len(us) - 1):
        for j in range(na): q = i * m + j; I += [[q, q + m, q + m + 1], [q, q + m + 1, q + 1]]
    P, N, I = np.array(P), np.array(N), np.array(I); f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); fl = (f * N[I].mean(1)).sum(1) < 0; I[fl] = I[fl][:, ::-1]; ar = np.linalg.norm(f, axis=1) > 1e-9; I = I[ar]
    np.savez_compressed(f'/opt/build/props/bag{v}.npz', P=P.astype(np.float32), N=N.astype(np.float32), UV=np.array(UV, np.float32), I=I.astype(np.int32), M=np.zeros(len(I), np.int32), mats=json.dumps(MT), px=512); print('bag', v, len(I), P.min(0).round(3), P.max(0).round(3))
