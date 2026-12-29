# Cubemap di riflessione prefiltrata (GGX) in RGB9E5. Uso: envcube.py out.bin src.hdr|dir_facce [size] [clamp] [rot_gradi]
import sys, struct, numpy as np, os
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
def rgbe_read(p):
    b = open(p, 'rb').read(); i = b.index(b'\n\n') + 2; j = b.index(b'\n', i); d = b[i:j].split(); h, w = int(d[1]), int(d[3]); p = j + 1; a = np.frombuffer(b, np.uint8); out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        if a[p] == 2 and a[p + 1] == 2 and w >= 8:
            p += 4
            for c in range(4):
                x = 0
                while x < w:
                    n = int(a[p]); p += 1
                    if n > 128: out[y, x:x + n - 128, c] = a[p]; p += 1; x += n - 128
                    else: out[y, x:x + n, c] = a[p:p + n]; p += n; x += n
        else: out[y] = a[p:p + w * 4].reshape(w, 4); p += w * 4
    return out[..., :3].astype(np.float32) * np.where(out[..., 3:] > 0, np.exp2(out[..., 3:].astype(np.float32) - 136), 0)
def resize(im, w, h):  # media a blocchi o bilineare
    H, W = im.shape[:2]
    while H >= 2 * h and W >= 2 * w and H % 2 == 0 and W % 2 == 0: im = (im[::2, ::2] + im[1::2, ::2] + im[::2, 1::2] + im[1::2, 1::2]) / 4; H, W = im.shape[:2]
    return im
def dirs(n):
    s = (np.arange(n) + .5) / n * 2 - 1; sc, tc = np.meshgrid(s, s); o = np.ones_like(sc)
    f = [(o, -tc, -sc), (-o, -tc, sc), (sc, o, tc), (sc, -o, -tc), (sc, -tc, o), (-sc, -tc, -o)]; d = np.stack([np.stack(q, -1) for q in f]); return d / np.linalg.norm(d, axis=-1, keepdims=True)
def samp_eq(im, d, rot=0):  # d in coordinate three (Y su); mappa equirettangolare Blender
    H, W = im.shape[:2]; x, y, z = d[..., 0], -d[..., 2], d[..., 1]; u = (0.5 - np.arctan2(y, x) / (2 * np.pi) + rot) % 1; v = np.arccos(np.clip(z, -1, 1)) / np.pi
    fx = u * W - .5; fy = np.clip(v * H - .5, 0, H - 1.001); x0 = np.floor(fx).astype(int); y0 = np.floor(fy).astype(int); a = (fx - x0)[..., None]; b = (fy - y0)[..., None]; y1 = np.minimum(y0 + 1, H - 1)
    return (im[y0, x0 % W] * (1 - a) + im[y0, (x0 + 1) % W] * a) * (1 - b) + (im[y1, x0 % W] * (1 - a) + im[y1, (x0 + 1) % W] * a) * b
def samp_cube(F, d):
    n = F.shape[1]; a = np.abs(d); m = np.argmax(a, -1); x, y, z = d[..., 0], d[..., 1], d[..., 2]; face = np.where(m == 0, np.where(x > 0, 0, 1), np.where(m == 1, np.where(y > 0, 2, 3), np.where(z > 0, 4, 5))); ma = np.take_along_axis(a, m[..., None], -1)[..., 0]
    sc = np.choose(face, [-z, z, x, x, x, -x]); tc = np.choose(face, [-y, -y, z, -z, -y, -y]); i = np.clip(((sc / ma + 1) / 2 * n).astype(int), 0, n - 1); j = np.clip(((tc / ma + 1) / 2 * n).astype(int), 0, n - 1); return F[face, j, i]
def rgb9e5(c):
    c = np.clip(c, 0, 65408); m = c.max(-1); e = np.maximum(-16, np.floor(np.log2(np.maximum(m, 1e-9)))) + 16; den = np.exp2(e - 24); mm = np.floor(m / den + .5); e = np.where(mm == 512, e + 1, e); den = np.exp2(e - 24)[..., None]; q = np.clip(np.floor(c / den + .5), 0, 511).astype(np.uint32); return (q[..., 0] | q[..., 1] << 9 | q[..., 2] << 18 | e.astype(np.uint32) << 27).astype('<u4')
def prefilter(faces, size=128, levels=6, ns=256):
    out = [faces]; pyr = [faces]; f = faces
    while f.shape[1] > 4: f = (f[:, ::2, ::2] + f[:, 1::2, ::2] + f[:, ::2, 1::2] + f[:, 1::2, 1::2]) / 4; pyr.append(f)
    i = np.arange(ns); g = (i * 0.754877666) % 1; h = (i + .5) / ns
    for l in range(1, levels):
        n = size >> l; r = l / (levels - 1); a = r * r; N = dirs(n); ph = 2 * np.pi * g; ct = np.sqrt((1 - h) / (1 + (a * a - 1) * h)); st = np.sqrt(1 - ct ** 2); up = np.where(np.abs(N[..., 1:2]) < .99, np.array([0, 1, 0.]), np.array([1, 0, 0.])); T = np.cross(up, N); T /= np.linalg.norm(T, axis=-1, keepdims=True); B = np.cross(N, T); acc = np.zeros(N.shape); ws = np.zeros(N.shape[:-1])
        src = pyr[min(len(pyr) - 1, max(1, l))]
        for k in range(ns): H = T * (st[k] * np.cos(ph[k])) + B * (st[k] * np.sin(ph[k])) + N * ct[k]; nh = ct[k]; L = 2 * nh * H - N; w = np.clip((L * N).sum(-1), 0, 1); acc += samp_cube(src, L) * w[..., None]; ws += w
        out.append(acc / np.maximum(ws, 1e-6)[..., None])
    return out
def write(path, lv):
    with open(path, 'wb') as f:
        f.write(struct.pack('<II', lv[0].shape[1], len(lv)))
        for l in lv: f.write(rgb9e5(l).tobytes())
def studio(n):  # set fotografico sintetico: softbox principale, luce radente, fascia superiore, fondale scuro
    d = dirs(n); x, y, z = d[..., 0], d[..., 1], d[..., 2]; g = 0.10 + 0.16 * np.clip(y * .5 + .5, 0, 1) ** 1.5; o = np.stack([g * 1.0, g * 1.03, g * 1.10], -1)
    def box(c, u, v, su, sv, col, soft=.10):
        c, u, v = [np.array(q, float) / np.linalg.norm(q) for q in (c, u, v)]; f = d @ c; a = np.where(f > .05, (d @ u) / np.maximum(f, .05), 9); b = np.where(f > .05, (d @ v) / np.maximum(f, .05), 9); st = lambda q, s: np.clip((s - np.abs(q)) / (soft * s) , 0, 1); return (st(a, su) * st(b, sv))[..., None] * np.array(col)
    o = o + box((-.75, .55, .35), (.42, 0, .9), (.4, .8, -.2), .55, .38, (9.5, 9.0, 8.2)) + box((.95, .25, -.35), (.35, 0, .94), (0, 1, 0), .16, .75, (5.2, 6.2, 8.0)) + box((0, 1, -.1), (1, 0, 0), (0, 0, 1), .9, .22, (4.2, 4.3, 4.6)) + box((.2, .15, 1), (1, 0, 0), (0, 1, 0), .5, .25, (1.6, 1.5, 1.4)) + box((-.3, .1, -1), (1, 0, 0), (0, 1, 0), .7, .12, (2.6, 2.4, 2.2)); return o
if __name__ == '__main__' and sys.argv[2] == 'studio': F = studio(128); write(sys.argv[1], prefilter(F, 128, ns=512)); print('ENV studio', F.mean((0, 1, 2)))
elif __name__ == '__main__':
    out, src = sys.argv[1:3]; size = int(sys.argv[3]) if len(sys.argv) > 3 else 128; cl = float(sys.argv[4]) if len(sys.argv) > 4 else 20; rot = float(sys.argv[5]) / 360 if len(sys.argv) > 5 else 0
    im = np.minimum(resize(rgbe_read(src), size * 4, size * 2), cl); D = dirs(size); F = samp_eq(im, D, rot); lv = prefilter(F, size); write(out, lv); print('ENV', out, os.path.getsize(out) // 1024, 'KB media', [round(float(x), 3) for x in F.mean((0, 1, 2))])
