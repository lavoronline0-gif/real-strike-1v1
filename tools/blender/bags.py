# Sacchi di sabbia modellati proceduralmente (tre varianti) nel formato degli altri oggetti di scena.
import numpy as np, json, glob
S = '/opt/assets-src/m/hessian_380/1k/'; g = lambda k: glob.glob(S + f'*_{k}_1k.*')[0]; MT = [dict(name='bag', c=g('diff'), n=g('nor_gl'), rm=g('arm'), alpha=False, col=[.5, .42, .3], rough=.95, metal=0.)]
for v in range(3):
    r = np.random.default_rng(40 + v); A, B, C = .268, .077, .150; us = [-1, -.90, -.36, .36, .90, 1]; na = 7; P, N, UV, I = [], [], [], []; ph = r.uniform(0, 6, 6)
    def pt(u, a):
        e = max(0., 1 - abs(u) ** 7) ** .42; y = np.sin(a); z = np.cos(a); sq = lambda q: np.sign(q) * abs(q) ** .60; by = B * (.30 + .70 * e) * (1 + .10 * np.sin(2.1 * u + ph[0]) + .06 * np.sin(5 * u + ph[1])); bz = C * (.90 + .10 * e - .05 * abs(u) ** 2) * (1 + .05 * np.sin(3 * u + ph[2])); x = A * u * (1 + .03 * np.cos(2 * a + ph[3])); return np.array([x, by * sq(y) + B * .92 + .012 * np.sin(2.6 * u + ph[4]), bz * sq(z) + .012 * np.sin(1.7 * u + ph[5])])
    for i, u in enumerate(us):
        for j in range(na + 1):
            a = 2 * np.pi * j / na + np.pi / 2 + np.pi / 7; p = pt(u, a); d = pt(min(1, u + .04), a) - pt(max(-1, u - .04), a); t = pt(u, a + .05) - pt(u, a - .05); n = np.cross(t, d); n /= max(np.linalg.norm(n), 1e-9); c = p - np.array([p[0], B * .92, 0]); n = n if n @ c > 0 else -n; P.append(p); N.append(n); UV.append(((u * .5 + .5) * .62 + .02 + .33 * (v == 1), (j / na) * .72 + .02 + .24 * (v == 2)))
    m = na + 1
    for i in range(len(us) - 1):
        for j in range(na): q = i * m + j; I += [[q, q + m, q + m + 1], [q, q + m + 1, q + 1]]
    P, N, I = np.array(P), np.array(N), np.array(I); f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); fl = (f * N[I].mean(1)).sum(1) < 0; I[fl] = I[fl][:, ::-1]; ar = np.linalg.norm(f, axis=1) > 1e-9; I = I[ar]
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True); cu = np.abs(P[I].mean(1)[:, 0]) < A * .62; I = I[~((fn[:, 1] < -.80) & cu)]; fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True); cu = np.abs(P[I].mean(1)[:, 0]) < A * .62; K = I[~((fn[:, 1] > .90) & cu)]
    np.savez_compressed(f'/opt/build/props/bagm{v}.npz', P=P.astype(np.float32), N=N.astype(np.float32), UV=np.array(UV, np.float32), I=K.astype(np.int32), M=np.zeros(len(K), np.int32), mats=json.dumps(MT), px=512)
    np.savez_compressed(f'/opt/build/props/bag{v}.npz', P=P.astype(np.float32), N=N.astype(np.float32), UV=np.array(UV, np.float32), I=I.astype(np.int32), M=np.zeros(len(I), np.int32), mats=json.dumps(MT), px=512); print('bag', v, len(I), len(K), P.min(0).round(3), P.max(0).round(3))

# sacco a pelo e cuscino per le brande
LN = [dict(name='sleep', c=glob.glob('/opt/assets-src/m/rough_linen/1k/*_diff_1k.*')[0], n=glob.glob('/opt/assets-src/m/rough_linen/1k/*_nor_gl_1k.*')[0], rm=glob.glob('/opt/assets-src/m/rough_linen/1k/*_arm_1k.*')[0], alpha=False, col=[.5, .5, .4], rough=.95, metal=0.)] if glob.glob('/opt/assets-src/m/rough_linen/1k/*_diff_1k.*') else MT
def soft(key, A, B, C, us, na, wr, tile, seed):
    r = np.random.default_rng(seed); ph = r.uniform(0, 6, 8); P, UV, I = [], [], []
    def pt(u, a): e = max(0., 1 - abs(u) ** 8) ** .4; sq = lambda q, k: np.sign(q) * abs(q) ** k; y, z = np.sin(a), np.cos(a); w = wr * (np.sin(u * 17 + ph[0] + 2 * z) * .5 + np.sin(u * 9 + ph[1]) * .7 + np.sin(z * 5 + u * 6 + ph[2]) * .4) * max(y, 0); return np.array([A * u, max(0, B + B * (.35 + .65 * e) * sq(y, .62) + w), C * (.93 + .07 * e) * sq(z, .5) * (1 - .10 * max(0, u) ** 2)])
    for i, u in enumerate(us):
        for j in range(na + 1): a = 2 * np.pi * j / na - np.pi / 2; p = pt(u, a); P.append(p); UV.append((p[0] / tile, (p[2] + (p[1] if p[2] > 0 else -p[1])) / tile))
    m = na + 1
    for i in range(len(us) - 1):
        for j in range(na): q = i * m + j; I += [[q, q + m + 1, q + m], [q, q + 1, q + m + 1]]
    P, I = np.array(P), np.array(I); f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); c = P[I].mean(1) - P.mean(0) * [0, 1, 0] * 0 - [0, B, 0]; fl = (f * c).sum(1) < 0; I[fl] = I[fl][:, ::-1]; f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); N = np.zeros_like(P); [np.add.at(N, I[:, k], f) for k in range(3)]
    for i in range(len(us)): s = N[i * m] + N[i * m + na]; N[i * m] = N[i * m + na] = s
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); ok = (np.linalg.norm(f, axis=1) > 1e-10) & ~((f[:, 1] / np.maximum(np.linalg.norm(f, axis=1), 1e-12) < -.9)); I = I[ok]; UV = np.array(UV); UV = (UV - UV.min(0)); UV /= max(1.0, UV.max()) * 1.001
    np.savez_compressed(f'/opt/build/props/{key}.npz', P=P.astype(np.float32), N=N.astype(np.float32), UV=UV.astype(np.float32), I=I.astype(np.int32), M=np.zeros(len(I), np.int32), mats=json.dumps(LN), px=512); print(key, len(I), P.min(0).round(3), P.max(0).round(3))
soft('sleepbag', .88, .055, .30, np.r_[-1, -.95, np.linspace(-.8, .8, 11), .95, 1], 14, .014, 1.9, 5); soft('pillow', .16, .055, .24, np.r_[-1, -.85, -.4, 0, .4, .85, 1], 14, .010, .8, 6)
