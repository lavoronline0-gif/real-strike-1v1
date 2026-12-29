# Impacchetta le texture finali: <nome>_c.webp (albedo, AO parziale) e <nome>_n.jpg (nx, ny, ruvidità+metallo).
# rm = 0.04+0.40*ruvidità (dielettrico) oppure 0.56+0.40*ruvidità (metallo): un solo canale, due texture per materiale.
import sys, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
OUT = '/home/user/real-strike-1v1/client/static/tex/'
def rd(p, size=None, mode='RGB'):
    im = Image.open(p).convert(mode)
    return im.resize((size, size) if isinstance(size, int) else size, Image.LANCZOS) if size and im.size != ((size, size) if isinstance(size, int) else size) else im
def f(im): return np.asarray(im, np.float32) / 255
def renorm(n):
    v = n[..., :2] * 2 - 1; z = np.sqrt(np.clip(1 - (v ** 2).sum(-1), 0.0025, 1)); return v, z
def pack(rough, metal): r = np.clip(rough, 0, 1); return np.where(metal > 0.5, 0.56 + 0.40 * r, 0.04 + 0.40 * r)
def save(name, col, nrm, rough, metal, size, ao=None, aok=0.75, q=(84, 90), gain=1.0, ngain=1.0, sat=1.0):
    os.makedirs(OUT, exist_ok=True); c = f(rd(col, size)) if isinstance(col, str) else col; S = c.shape[1], c.shape[0]
    if ao is not None: a = f(rd(ao, S, 'L')) if isinstance(ao, str) else ao; c = c * (1 - aok + aok * a)[..., None]
    if sat != 1: l = c @ np.array([.3, .59, .11], np.float32); c = l[..., None] + (c - l[..., None]) * sat
    c = np.clip(c * gain, 0, 1); Image.fromarray((c * 255 + .5).astype(np.uint8)).save(f'{OUT}{name}_c.webp', quality=q[0], method=6)
    n = f(rd(nrm, S)) if isinstance(nrm, str) else nrm; v = (n[..., :2] * 2 - 1) * ngain; r = f(rd(rough, S, 'L')) if isinstance(rough, str) else rough; m = f(rd(metal, S, 'L')) if isinstance(metal, str) else metal
    if np.isscalar(r): r = np.full(v.shape[:2], r, np.float32)
    if np.isscalar(m): m = np.full(v.shape[:2], m, np.float32)
    o = np.dstack([np.clip(v * .5 + .5, 0, 1), pack(r, m)]); Image.fromarray((o * 255 + .5).astype(np.uint8)).save(f'{OUT}{name}_n.jpg', quality=q[1], subsampling=0, optimize=True)
if __name__ == '__main__':
    F = '/opt/build/wpn/final/'; C = '/opt/build/chr/'
    from multiprocessing import Pool
    def orm(n, i, s): return f(rd(F + n + '_orm.png', s).split()[i])
    jobs = []
    W = {'m4a1': 2048, 'ksr29': 2048, 'sr762': 2048, 'sr762acc': 1024, 'p9': 1024, 'm870': 2048, 'ak47': 1024, 'ak47mag': 512, 'm1911': 1024, 'mk2': 512}
    def wjob(a):
        n, s = a
        if not os.path.exists(F + n + '_color.png'): return n + ' manca'
        g = {'m4a1': 1.35, 'ksr29': 1.1}.get(n, 1.0); save(n, F + n + '_color.png', F + n + '_normal.png', orm(n, 1, s), orm(n, 2, s), s, ao=orm(n, 0, s), gain=g); return n
    def cjob(k):
        n = f(rd(C + k + '_nr.png')); save(k, C + k + '_color.png', n, n[..., 2], 0.0, None if k == 'arms' else 2048, q=(84, 88)); return k
    for w in W.items(): print(wjob(w), end=' ', flush=True)
    for k in ('m1', 'm3', 'm4', 'f1', 'f2', 'arms'): print(cjob(k), end=' ', flush=True)
    print()
