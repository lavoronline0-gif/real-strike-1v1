# Oggetti interattivi (barile esplosivo, munizioni, medikit): un solo atlante 1024² + geometria JSON.
import numpy as np, json; from PIL import Image; import texpack as TP
K = ['Barrel_01', 'ammo_box', 'medical_box']; A = np.zeros((1024, 1024, 3)); N = np.zeros((1024, 1024, 3)); J = {}
rd = lambda p: np.asarray(Image.open(p).convert('RGB').resize((512, 512), Image.LANCZOS), np.float32) / 255
def put(i, c, n, arm):
    y, x = i // 2 * 512, i % 2 * 512; A[y:y + 512, x:x + 512] = np.clip(c * (.55 + .45 * arm[..., :1]), 0, 1); N[y:y + 512, x:x + 512, :2] = n[..., :2]; N[y:y + 512, x:x + 512, 2] = TP.pack(arm[..., 1], (arm[..., 2] > .5).astype(np.float32))
for i, k in enumerate(K):
    d = np.load(f'/opt/build/props/{k}.npz'); m = json.loads(str(d['mats']))[0]; c, n, a = rd(m['c']), rd(m['n']), rd(m['rm']); put(i, c, n, a); uv = np.clip(d['UV'], 0, 1); s = np.array([i % 2, i // 2]); P = d['P'].copy(); P[:, 1] -= P[:, 1].min(); J[['barrel', 'ammo', 'med'][i]] = dict(p=P.round(4).ravel().tolist(), n=d['N'].round(3).ravel().tolist(), u=((uv * .996 + .002 + s) / 2).round(5).ravel().tolist(), i=d['I'].ravel().tolist())
    if i == 0: g = c.mean(-1, keepdims=True); rng = np.random.default_rng(1); from scipy.ndimage import gaussian_filter as G; q = G(rng.standard_normal((512, 512)), 14, mode='wrap'); q = ((q - q.mean()) / q.std() * .5 + .5).clip(0, 1)[..., None]; put(3, g * .16 + np.array([.16, .07, .03]) * q * .8, n, np.dstack([a[..., 0], np.full((512, 512), .85), np.zeros((512, 512))])); J['burnt'] = dict(J['barrel'], u=((uv * .996 + .002 + 1) / 2).round(5).ravel().tolist())
O = '/home/user/real-strike-1v1/client/static/'; Image.fromarray((A * 255 + .5).astype(np.uint8)).save(O + 'tex/items_c.webp', quality=86, method=6); Image.fromarray((N * 255 + .5).astype(np.uint8)).save(O + 'tex/items_n.jpg', quality=90, subsampling=0); json.dump(J, open(O + 'models/items.json', 'w'), separators=(',', ':'))
