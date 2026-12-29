# Mappa 3: "Viale Centrale" — incrocio di città al crepuscolo dopo la pioggia: bar, minimarket, cantiere, piazza con fontana.
from milkit import *
Q = 'q' in sys.argv[1:]; m = Map('city', 'Viale Centrale', [-28, -21, 28, 21], 12); J = lambda n: json.load(open(f'/opt/build/maps/city_{n}.json')); m.dec, m.neon = J('dec'), J('neon'); R = m.rng; PI = math.pi; U = 'modular_urban_apartments_facade'; NE = []
WET = lambda t, s=.94, k=2.4, w=1.0: dict(t='tex/' + t, s=s, w=w, k=k)
m.mat('asph', 'tex/t_asphalt2', 3.0, (.075, .072, .070), 'asphalt', ground=WET('t_asphalt'), macro=[.045, .5]); m.mat('walk', 'tex/t_pavement', 3.0, (.20, .18, .16), ground=WET('t_paving', 1.15, 1.2, .8), macro=[.06, .45], tint=[.80, .80, .82]); m.mat('pave', 'tex/t_pavers', 2.6, (.11, .095, .08), 'brick', ground=WET('t_pavers', 1.0, .5, .9), macro=[.05, .5], tint=[1.25, 1.22, 1.2]); m.mat('site', 'tex/t_sandgravel', 3.2, (.19, .13, .085), 'dirt', ground=WET('t_gravel', 1.07, 2.2, 1.0), macro=[.06, .5], tint=[.78, .80, .84])
m.mat('conc', 'tex/t_concwall', 3.0, (.33, .32, .29), macro=[.05, .35]); m.mat('concd', 'tex/t_concdirt', 3.0, (.16, .137, .112), macro=[.05, .3]); m.mat('cfloor', 'tex/t_concfloor', 3.0, (.21, .21, .205), macro=[.06, .4]); m.mat('plast', 'tex/t_plastn', 3.0, (.70, .70, .70), macro=[.05, .3]); m.mat('plasto', 'tex/t_plasterold', 3.0, (.21, .18, .135), macro=[.05, .3]); m.mat('brickr', 'tex/t_brickred', 2.0, (.11, .065, .053), 'brick', macro=[.05, .3], tint=[1.5, 1.45, 1.4]); m.mat('stone', 'tex/t_precast', 3.0, (.25, .216, .178), macro=[.06, .3])
RM = lambda p, k, s: [p, k, s, .22]
m.mat('facA', 'tex/t_facA', 12.0, (.42, .42, .42), mask=1, rooms=RM(.44, .62, 5)); m.mat('facB', 'tex/t_facB', 12.0, (.5, .5, .5), mask=1, rooms=RM(.40, .62, 11)); m.mat('facC', 'tex/t_facC', 12.0, (.158, .098, .07), 'brick', rooms=RM(.42, .60, 23)); m.mat('panes', 'maps/city/panes', 1.0, (.03, .034, .04), 'glass', mask=1, rooms=RM(.52, .72, 3)); m.mat('tower', 'maps/city/tower', 96.0, (.08, .08, .09), emit=1.1)
m.mat('shops', 'maps/city/shops', 1.0, (.5, .4, .3), emit=.80); m.mat('goods', 'maps/city/goods', 1.0, (.35, .30, .24), 'wood'); m.mat('goodsl', 'maps/city/goods', 1.0, (.40, .36, .30), 'glass', emit=.75); m.mat('lacc', 'tex/t_plastn', 1.5, (.70, .70, .70), 'metal', rough=.55); m.mat('slab', 'tex/t_plastn', 1.3, (.10, .09, .085), 'concrete', tint=[.17, .150, .135], rough=.30, macro=[.35, .5]); m.mat('bott', None, 1.0, (.30, .22, .15), 'glass', tint=[1, 1, 1], rough=.09, emit=.35); m.mat('ads', 'maps/city/decals', 1.0, (.4, .3, .25), 'glass', emit=1.25)
m.mat('paint', 'tex/t_paint', 2.0, (.62, .61, .60), 'metal'); m.mat('corr', 'tex/t_corr', 2.6, (.33, .37, .39), 'metal', macro=[.06, .3], metal=-.7); m.mat('rust', 'tex/t_rust', 2.0, (.24, .15, .11), 'metal'); m.mat('grate', 'tex/t_grate', 1.6, (.17, .17, .15), 'metal'); m.mat('planks', 'tex/t_planks', 2.0, (.20, .19, .17), 'wood'); m.mat('wood', 'tex/t_wood', 2.0, (.34, .22, .14), 'wood'); m.mat('tilef', 'tex/t_tilesf', 2.4, (.228, .218, .192), rough=.55, macro=[.07, .3]); m.mat('bitu', 'tex/t_bitumen', 3.0, (.057, .051, .047)); m.mat('canvas', 'tex/t_canvas', 2.4, (.3, .28, .24), 'fabric', double=1, transl=.45, trans=.25)
m.mat('glass', None, 1.0, (.03, .035, .04), 'glass', tint=[.028, .035, .04], rough=.10); m.mat('vetro', None, 1.0, (.03, .035, .04), 'glass', tint=[.02, .026, .03], rough=.05, glass=.10, trans=.9); m.mat('fence', 'tex/t_fence', .56, (.4, .4, .4), 'metal', atest=.35, blend=1, double=1, trans=.72); m.mat('dark', None, 1.0, (.03, .03, .03), 'rubber', tint=[.03, .03, .032], rough=1.5); m.mat('chrome', None, 1.0, (.5, .5, .5), 'metal', tint=[.55, .54, .52], rough=.42, metal=1); m.mat('water', None, 1.0, (.03, .04, .045), 'water', tint=[.020, .030, .036], rough=.05)
m.mat('decals', 'maps/city/decals', 1.0, (.3, .3, .3), decal=1, tint=[.80, .79, .77]); m.mat('neon', 'maps/city/neon', 1.0, (.5, .4, .3), decal=1, emit=3.4); m.mat('lampon', None, 1.0, (.8, .7, .5), 'glass', tint=[1, .80, .52], emit=6.0); m.mat('lampc', None, 1.0, (.75, .8, .85), 'glass', tint=[.86, .95, 1], emit=5.0)
WARM, COOL, SOD, DK, BRZ = (1, .74, .44), (.80, .92, 1), (1, .62, .30), (.05, .055, .06), (.10, .075, .05); SH = .13; wdir = lambda v: tuple(float(q) for q in m.X[0] @ A(v, float)); T7 = lambda c: tuple(q / .70 for q in c)
LK = [2.9]; _lamp = m.lamp; m.lamp = lambda x, y, z, p, *a, **k: _lamp(x, y, z, p * LK[0], *a, **k)
def gr(mat, x0, z0, x1, z1, y=0, d=1.0, tint=1, n=4.0): c = m.rect(mat, (x0, y, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, tint, d=d, xs=np.linspace(0, x1 - x0, max(2, int((x1 - x0) / n) + 1)), ys=np.linspace(0, z1 - z0, max(2, int((z1 - z0) / n) + 1))); c.x0, c.z1 = x0, z1; return c
def gd(c, n, x, z, w, rot=0, h=None, **k): m.decal(n, c, x - c.x0, c.z1 - z, w, h, rot=rot, **k)
P = lambda k, x, z, yaw=0, y=0.0, **a: m.prop(k, x, y, z, yaw, **a)
def sign(name, x, y, z, yaw, w, lamp=14, k=1.0, off=.03, down=-.35):
    """insegna al neon: decalcomania emissiva + luce colorata cotta + riflesso sul bagnato"""
    r = m.neon['r'][name]; h = w * (r[3] - r[1]) / (r[2] - r[0]); c = A(m.neon['c'][name], float); c = c / c.max()
    with m.at(x, y, z, yaw): ch = m.chart((-w / 2, -h / 2, 0), (1, 0, 0), (0, 1, 0), w, h, .22); m.decal(name, ch, w / 2, h / 2, w, h, off=off, mat='neon'); lamp and m.lamp(0, 0, .5, lamp, tuple(c), max(.3, w * .4), (168, wdir((0, down, 1))), 0); e = wdir((w * .42, 0, 0) if w > h else (0, h * .42, 0)); n = wdir((0, 0, 1)); p = m.pt((0, 0, .05)); NE.append(dict(c=[round(float(q), 2) for q in p], e=[round(q, 2) for q in e], n=[round(n[0], 2), round(n[2], 2)], k=[round(float(q) * w * h * 11 * k, 2) for q in c]))
# ---------- strade, marciapiedi, piazza, cantiere ----------
RD = gr('asph', -28, -3.5, 28, 3.5, 0, 1.15); RN, RS = gr('asph', -3, -21, 3, -3.5, 0, 1.1), gr('asph', -3, 3.5, 3, 21, 0, 1.1); m.col((0, -.5, 0), (170, 1.0, 150), 0, 'asphalt'); WK = {}
for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
    a = WK[sx, sz, 0] = gr('walk', -28 if sx < 0 else 3, -6 if sz < 0 else 3.5, -3 if sx < 0 else 28, -3.5 if sz < 0 else 6, SH, 1.0); b = WK[sx, sz, 1] = gr('walk', -5 if sx < 0 else 3, -21 if sz < 0 else 6, -3 if sx < 0 else 5, -6 if sz < 0 else 21, SH, .95)
    m.box('conc', (sx * 15.5, 0, sz * 3.56), (25.0, SH + .004, .15), 0, (.80, .79, .78), 'snu', col=False, d=.8); m.box('conc', (sx * 3.06, 0, sz * 12.3), (.15, SH + .004, 17.5), 0, (.80, .79, .78), 'ewu', col=False, d=.8); m.col((sx * 15.5, SH - .3, sz * 4.75), (25, .6, 2.5), 0, 'concrete'); m.col((sx * 4, SH - .3, sz * 13.5), (2, .6, 15), 0, 'concrete')
PZ = gr('pave', -28, 6, -5, 21, SH, 1.0); m.col((-16.5, SH - .3, 13.5), (23, .6, 15), 0, 'brick'); ST = gr('site', 5, -21, 28, -6, .06, 1.0); m.col((16.5, .06 - .3, -13.5), (23, .6, 15), 0, 'dirt'); AL = {}
for s in (1, -1):
    with m.at(0, 0, 0, 0 if s > 0 else PI): AL[s] = [m.rect('asph', (-17.5, .03, -6), (1, 0, 0), (0, 0, -1), 3.5, 15, .82, d=.95, ys=np.linspace(0, 15, 6)), m.rect('asph', (-14, .03, -18), (1, 0, 0), (0, 0, -1), 9, 3, .82, d=.95)]
def adec(s, i, n, a, b, w, rot=0, h=None, **k): m.decal(n, AL[s][i], a, b, w, h, rot=rot, **k)
for q in (-2.6, -1.75 + .72 - .0, -1.03, 0): pass
for z in (-2.47, -1.03, 1.03, 2.47):
    for zz, w, t in ((z, .075, (.42, .41, .40)), (z - .065, .05, (.05, .05, .05))): m.rect('chrome' if w > .06 else 'dark', (-28, .006 if w > .06 else .005, zz + w / 2), (1, 0, 0), (0, 0, -1), 56, w, t if w > .06 else 1, ch=RD, bake=False, xs=np.linspace(0, 56, 9))
for s in (1, -1):  # strisce, linee e scritte
    [gd(RD, 'zebra', s * (3.9 + .0), z, .46, PI / 2, 2.3) for z in np.arange(-3.0, 3.1, .95)]; [gd(RN if s < 0 else RS, 'zebra', x, s * 4.9, .46, 0, 2.3) for x in np.arange(-2.5, 2.6, .95)]; gd(RD, 'white', s * 6.0, -s * 1.8, 3.2, PI / 2, .32); gd(RN if s < 0 else RS, 'white', -s * -1.5 * 1, s * 6.9, 2.8, 0, .32); [gd(RD, 'white', s * x, 0, 1.8, 0, .12) for x in np.arange(8.4, 27.5, 3.6)]; [gd(RN if s < 0 else RS, 'white', 0, s * z, 1.6, PI / 2, .12) for z in np.arange(8.6, 20.8, 3.2)]
    [gd(RD, 'white', s * x, z, 4.8, 0, .10) for x in (9.5, 14.6, 19.7, 24.8) for z in (3.32, -3.32)]; gd(RD, 'arrow', s * 9.0, -s * 1.75, .55, PI / 2 * s, 1.6); [gd(RD, 'drain', s * x, zz, .62, 0) for x in (7.0, 19.5) for zz in (3.28, -3.28)]; [gd(RD, n, x, z, w, r) for n, x, z, w, r in (('oil1', s * 12.3, 1.9, 1.7, .4), ('oil2', s * 22.0, -2.2, 1.5, 1), ('tyre', s * 6.5, .8 * s, 3.2, PI / 2 + .1), ('crack1', s * 17.2, -.9, 2.4, .7 * s), ('dirt1', s * 25.5, 1.4, 2.6, 0))]; gd(RN if s < 0 else RS, 'crack1', .9 * s, s * 15.0, 2.2, 1.1); gd(RN if s < 0 else RS, 'oil1', -1.5 * s, s * 11.4, 1.4)
gd(RD, 'bus_s', 21.5, -1.9, 2.3, PI); gd(RD, 'taxi_s', -20.5, 1.9, 2.1, 0); [P('water_manhole_cover', x, z, a, -.018) for x, z, a in ((-7.6, -.2, .4), (.6, -10.4, 0), (13.8, 1.3, 1), (-.8, 16.6, 2))]
# ---------- edifici ----------
CR, CB = ('centered_large_01', 'centered_double_01', 'centered_double_01', 'centered_large_01'), ('centered_small_01', 'centered_large_02', 'centered_small_01', 'centered_double_02')
def side(b, s): x0, z0, x1, z1 = b; return dict(s=(x0, z1, 0, x1 - x0), n=(x1, z0, PI, x1 - x0), e=(x1, z1, PI / 2, z1 - z0), w=(x0, z0, -PI / 2, z1 - z0))[s]
def upper(b, y0, fl, mat, col, sd, near=(), n3=2, d=.34, crown=True, trim=(.55, .55, .55), off=0, bal=()):
    """piani alti: moduli 3D sui lati vicini, facciate cotte altrove; finestre con interni in parallasse"""
    for s in sd:
        x, z, yaw, W = side(b, s); n = int(round(W / 3)); k = n3 if s in near else 0; Y = y0 + 3 * k
        with m.at(x, 0, z, yaw):
            for f in range(k):
                for i in range(n): c = (CB if mat == 'facB' else CR)[(i + off) % 4]; [m.prop(f'{U}.{p}_{c}', (i + 1) * 3.0, y0 + f * 3, 0, ctr=False, wall=('plast', T7(col)), lit=True, tint=trim) for p in ('wall_window', 'window')]; m.prop(f'{U}.cornice_standard_standard_01', (i + 1) * 3.0, y0 + f * 3, 0, ctr=False, wall=('plast', T7(col), trim))
            if fl > k: m.rect(mat, (0, Y, 0), (1, 0, 0), (0, 1, 0), W, (fl - k) * 3, T7(col) if mat != 'facC' else 1, d=d, uvo=(3 * off + 12 * int(R.integers(9)), 12 * int(R.integers(9))), xs=np.linspace(0, W, n + 1), ys=np.linspace(0, (fl - k) * 3, fl - k + 1))
            H = y0 + fl * 3
            if s in near and crown: [m.prop(f'{U}.crown_standard_standard_01', (i + 1) * 3.0, H, 0, ctr=False, wall=('plast', 1, trim)) for i in range(n)]
            else: m.box('conc', (W / 2, H, .10), (W + .3, .32, .5), 0, trim, 'snewud', kind='vl', col=False)
            for i, f in bal:  # balconi con ringhiera e piante
                if s in near and i < n: balcony(i * 3 + 1.5, y0 + f * 3 + .08)
    x0, z0, x1, z1 = b; H = y0 + fl * 3; m.rect('bitu', (x0, H + .02, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, 1, d=.08)
def balcony(x, y, w=2.5):
    m.box('conc', (x, y - .1, .5), (w, .12, 1.0), 0, .8, 'sewud', col=False, kind='vl'); [m.bar('paint', a, b2, .04, None, DK) for a, b2 in (((x - w / 2, y + .95, .97), (x + w / 2, y + .95, .97)), ((x - w / 2, y + .95, 0), (x - w / 2, y + .95, .97)), ((x + w / 2, y + .95, 0), (x + w / 2, y + .95, .97)))]
    for i in range(13): m.bar('paint', (x - w / 2 + w * i / 12, y, .97), (x - w / 2 + w * i / 12, y + .95, .97), .016, None, DK, ends=False, seg=9)
    [m.bar('paint', (x + q * w / 2, y, z), (x + q * w / 2, y + .95, z), .016, None, DK, ends=False, seg=9) for q in (-1, 1) for z in (.2, .4, .6, .8)]; R.random() < .7 and P('shrub_03', x + R.uniform(-.7, .3), .62, R.uniform(-.1, .1), y, sc=.8); (m.cyl('stone', (x - w * .36, y, .5), .13, .26, 8, .17, (.9, .5, .35)), P('shrub_04', x - w * .36, .5, 0, y + .22, sc=.6)) if R.random() < .5 else None
def fascia(W, tint, y0=2.95, y1=3.55, x0=0, trimc=(.62, .60, .56)): m.box('paint', (x0 + W / 2, y0, .07), (W, y1 - y0, .14), 0, tint, 'sewud', col=False, kind='vl')
def recess(o, k, tint=(.8, .74, .64), pw=16, col=WARM, dep=.95):
    """vetrina: vano con fondale luminoso, vetro e telaio"""
    x0, y0, x1, y1 = o; w, h = x1 - x0, y1 - y0; u, v = (k % 2) * .5, (k // 2) * .5; z = -.35 - dep; m.add('shops', [(x0 - .24, y0 - .05, z), (x1 + .24, y0 - .05, z), (x1 + .24, y1 + .1, z), (x0 - .24, y1 + .1, z)], [(0, 0, 1)] * 4, [(u + .004, v + .496), (u + .496, v + .496), (u + .496, v + .004), (u + .004, v + .004)], [0, 1, 2, 0, 2, 3], 1); m.box('wood', ((x0 + x1) / 2, y0 - .06, -.35 - dep / 2 + .1), (w + .48, .06, dep + .2), 0, (.7, .6, .5), 'su', col=False, kind='vl'); m.rect('plast', (x0 - .24, y1 + .1, z), (1, 0, 0), (0, 0, 1), w + .48, dep + .1, tint, kind='vl')
    for sx, uu in ((x0 - .24, (0, 0, -1)), (x1 + .24, (0, 0, 1))): m.rect('plast', (sx, y0 - .05, -.35 if uu[2] < 0 else z), uu, (0, 1, 0), dep, h + .15, tint, kind='vl')
    m.rect('vetro', (x0, y0, -.10), (1, 0, 0), (0, 1, 0), w, h, 1, kind='vl', bake=False); [m.bar('paint', a, b, .07, .07, DK, up=(0, 0, 1)) for a, b in (((x0, y0 + .03, -.1), (x1, y0 + .03, -.1)), ((x0, y1 - .03, -.1), (x1, y1 - .03, -.1)), ((x0 + .03, y0, -.1), (x0 + .03, y1, -.1)), ((x1 - .03, y0, -.1), (x1 - .03, y1, -.1)), (((x0 + x1) / 2, y0, -.1), ((x0 + x1) / 2, y1, -.1)))]; pw and m.lamp((x0 + x1) / 2, y1 - .05, -.55, pw, col, .6, (150, wdir((0, -.8, .75))), 0)
def shopfront(b, s, bays, mat='plast', col=(.5, .45, .38), trim=(.55, .54, .52), band=None, coll=True):
    """piano terra di un palazzo chiuso: bays = [(tipo, larghezza, dato)]"""
    x, z, yaw, W = side(b, s); ops, X, cts = [], 0, []; t = T7(col) if mat == 'plast' else col
    for k, w, *a in bays:
        o = dict(shop=(X + .28, .48, X + w - .28, 2.80), door=(X + w / 2 - .62, 0, X + w / 2 + .62, 2.65), shut=(X + .28, 0, X + w - .28, 2.80)).get(k); cts.append((k, X, w, o, a)); o and ops.append(o); X += w
    with m.at(x, 0, z, yaw):
        ch = m.wall((0, -.175), (W, -.175), 0, 3.9, .35, mat, None, ops, t, back=False, col=False, cap=False, ends=False, grime=.5, d=.62)[0]; m.box('conc', (W / 2, 3.60, .10), (W + .16, .30, .22), 0, trim, 'sewud', col=False, d=.4); [m.box(mat, (min(max(q, .16), W - .16), 0, .035), (.32, 3.6, .07), 0, tuple(.92 * q2 for q2 in (t if np.ndim(t) else (t,) * 3)), 'sew', col=False, d=.4, grime=.5) for q in np.cumsum([0] + [c[2] for c in cts])]
        for k, X, w, o, a in cts:
            if k == 'shop': recess(o, a[0]); m.box('stone', (X + w / 2, .40, .02), (w - .4, .08, .2), 0, .9, 'sewu', col=False, kind='vl')
            elif k == 'door':
                c = X + w / 2; m.box('wood', (c, 0, -.27), (1.24, 2.22, .06), 0, a[0] if a else (.35, .20, .13), 's', col=False, d=.6); [m.box('wood', (c + q * .29, yy, -.235), (.42, hh, .03), 0, tuple(1.25 * v for v in (a[0] if a else (.35, .20, .13))), 'sewud', col=False, kind='vl') for q in (-1, 1) for yy, hh in ((.18, .75), (1.08, .98))]; m.rect('vetro', (c - .6, 2.26, -.26), (1, 0, 0), (0, 1, 0), 1.2, .36, 1, kind='vl', bake=False); m.rect('lampon', (c - .6, 2.26, -.30), (1, 0, 0), (0, 1, 0), 1.2, .36, .18, kind='vl'); m.cyl('chrome', (c + .06, 1.02, -.20), .03, .12, 8, caps='ud'); m.box('stone', (c, 0, .05), (1.5, .10, .5), 0, .95, 'sewu', col=False, kind='vl'); m.lamp(c, 2.75, .25, 9, WARM, .15, (150, wdir((0, -1, .3))), .22)
            elif k == 'shut':
                sc = m.rect('corr', (o[0], o[1], -.13), (1, 0, 0), (0, 1, 0), w - .56, 2.8, a[0] if a else (.6, .62, .64), rot=True, grime=.45, d=.8); m.box('paint', (X + w / 2, 0, -.10), (w - .56, .09, .07), 0, .5, 'su', col=False, kind='vl')
                if len(a) > 1: m.decal(a[1], sc, (w - .56) / 2 + R.uniform(-.2, .2), 1.25, min(w - .8, 2.9), off=.012)
            elif a: [m.decal(n, ch, X + w * f, y, ww, off=.012) for n, f, y, ww in a]
        band and [m.box('paint', (q0 + (q1 - q0) / 2, 2.92, .08), (q1 - q0, .62, .16), 0, c, 'sewud', col=False, kind='vl') for q0, q1, c in band]; [m.decal(f'leak{R.integers(3)}', ch, R.uniform(.5, W - .5), 2.6, R.uniform(.8, 1.4), 1.9, off=.010, a=.7) for _ in range(int(W // 4))]
    if coll: x0, z0, x1, z1 = b; m.col(((x0 + x1) / 2, 6, (z0 + z1) / 2), (x1 - x0, 12, z1 - z0), 0, 'concrete')
    return ch
def shell(col, tg, sg):
    """edificio con piano terra percorribile, in coordinate dell'isolato nord-ovest (x -14..-5, z -18..-6)"""
    t = T7(col); tb = (1.05, 1.0, .92); C = {}; OS, OE, OW, ON = [(.55, .50, 3.35, 2.75), (3.85, 0, 5.25, 2.55), (5.75, .50, 8.45, 2.75)], [(.6, .50, 3.4, 2.75), (7.2, 0, 8.6, 2.45)], [(1.4, 0, 2.7, 2.35)], [(2.2, 0, 3.5, 2.35)]
    C['s'] = m.wall((-14, -6.15), (-5, -6.15), 0, 3.9, .3, 'plast', 'plast', OS, t, tb, .5, d=1.0, cap=False)[0]; C['e'] = m.wall((-5.15, -6.3), (-5.15, -17.7), 0, 3.9, .3, 'plast', 'plast', OE, t, tb, .5, d=1.0, cap=False)[0]; C['w'] = m.wall((-13.85, -17.7), (-13.85, -6.3), 0, 3.9, .3, 'plast', 'plast', OW, t, tb, .5, d=.9, cap=False)[0]; C['n'] = m.wall((-5, -17.85), (-14, -17.85), 0, 3.9, .3, 'plast', 'plast', ON, t, tb, .5, d=.8, cap=False)[0]
    C['p'] = m.wall((-13.7, -13), (-5.3, -13), 0, 3.3, .16, 'plast', 'plast', [(5.6, 0, 6.9, 2.3)], tb, tb, .35, d=.9, cap=False, ends=False)
    m.rect('plast', (-13.7, 3.3, -17.7), (1, 0, 0), (0, 0, 1), 8.4, 11.4, (1.0, .97, .90), d=.6); C['p'] = C['p'][0]; m.col((-9.5, 3.75, -12), (9, .9, 12), 0, 'concrete'); m.col((-9.5, 9, -12), (9, 9.6, 12), 0, 'concrete'); m.col((-9.5, -.15 + SH, -12), (9, .3, 12), 0, 'concrete')
    for a, b2, yw, L, z in ((-14, -6, 0, 9, 0), (-5, -6, PI / 2, 12, 0)):
        with m.at(a, 0, b2, yw):
            m.box('conc', (L / 2, 3.60, .10), (L + .16, .30, .22), 0, (.62, .60, .56), 'sewud', col=False, d=.4); m.box('stone', (L / 2, 0, .03), (L, .0, .06), 0, .8, 'u', col=False, kind='vl')
    for wn, ops, o, u in (('s', OS, (-14, 0, -6.12), (1, 0, 0)), ('e', OE, (-5.12, 0, -6.3), (0, 0, -1))):  # serramenti e vetri che si rompono
        o, u = A(o, float), A(u, float); n = np.cross(u, A([0, 1., 0]))
        for q in ops:
            a, b2 = o + u * q[0], o + u * q[2]; y0, y1 = q[1], q[3]; f = lambda p, y: p + A([0, y, 0]); [m.bar('paint', f(p, y0), f(p, y1), .08, .10, tg, up=n) for p in (a + u * .04, b2 - u * .04)]; m.bar('paint', f(a, y1 - .04), f(b2, y1 - .04), .08, .10, tg)
            if y0 > .1:
                m.bar('paint', f(a, y0 + .04), f(b2, y0 + .04), .08, .10, tg); mid = (a + b2) / 2; m.bar('paint', f(mid, y0), f(mid, y1), .07, .08, tg, up=n); m.col(f(mid, (y0 + y1) / 2), (.07, y1 - y0, .08), 0, 'metal'); w = (q[2] - q[0]) / 2
                for p in (a + u * w / 2, b2 - u * w / 2): e = m.ent('glass', *f(p, (y0 + y1) / 2)); m.col(f(p, (y0 + y1) / 2), (w - .08, y1 - y0 - .1, .04), math.atan2(-u[2], u[0]), 'glass', 3, e)
                m.box('stone', f(mid, y0 - .07) + n * .06, (q[2] - q[0] + .2, .07, .42), math.atan2(-u[2], u[0]), .9, 'snewu', col=False, kind='vl')
    return C
A_ = (-14, -18, -5, -6); C_ = (5, 6, 14, 18); B_ = (-29.5, -18, -17.5, -6); D_ = (17.5, 6, 29.5, 18); H_ = (-29, 21, -5, 33); E_ = (-29, -33, -5, -21); F_ = (5, -33, 29, -21); G_ = (5, 21, 29, 33)
cA, cB, cC, cD, cH, cE, cG, cF = (.62, .44, .22), (.52, .50, .46), (.55, .24, .15), (.36, .44, .50), (.60, .50, .36), (.46, .33, .24), (.50, .42, .28), (.42, .40, .38)
SA = shell(cA, (.035, .10, .085), 1); upper(A_, 3.9, 4, 'facA', cA, 'senw', 'se', 2, bal=((1, 1), (3, 0)))
with m.at(0, 0, 0, PI): SC = shell(cC, (.05, .055, .065), -1)
upper(C_, 3.9, 4, 'facA', cC, 'nwse', 'nw', 2, off=1, bal=((0, 0), (2, 1)))
shopfront(B_, 's', [('shut', 3, (.5, .36, .30), 'graf2'), ('door', 1.8, (.10, .16, .13)), ('shop', 3.6, 3), ('shop', 3.6, 1)], col=cB, band=((4.9, 11.9, (.20, .05, .04)),)); upper(B_, 3.9, 5, 'facB', cB, 'se', 's', 2, bal=((0, 0), (2, 0), (2, 1)))
shopfront(D_, 'n', [('shop', 3.4, 0), ('door', 1.6, (.12, .14, .20)), ('shop', 3.4, 2), ('shut', 3.6, (.42, .46, .50), 'graf3')], col=cD, band=((.1, 3.3, (.60, .62, .60)), (5.1, 8.3, (.34, .10, .05)))); upper(D_, 3.9, 4, 'facB', cD, 'nw', 'n', 2, off=2, bal=((1, 0), (3, 1)))
for b, s in ((B_, 'e'), (D_, 'w')):  # fianchi sui vicoli
    x, z, yaw, W = side(b, s)
    with m.at(x, 0, z, yaw): c = m.rect('plasto', (0, 0, 0), (1, 0, 0), (0, 1, 0), W, 3.9, 1.0, grime=.6, d=.8); m.decal('graf1' if s == 'e' else 'graf2', c, 5.0, 1.4, 3.8, off=.01); [m.decal(f'leak{i % 3}', c, q, 2.9, 1.5, 2.0, off=.008, a=.9) for i, q in enumerate((1.6, 7.9, 10.6))]; m.box('conc', (W / 2, 3.8, .04), (W, .14, .1), 0, .7, 'sud', col=False, kind='vl')
shopfront(H_, 'n', [('wall', 1.8, ('post1', .5, 1.7, 1.1)), ('shop', 3.4, 2), ('door', 1.6, (.30, .12, .06)), ('shop', 3.4, 2), ('wall', 1.6, ('menu', .5, 1.6, .8)), ('wall', 2.2, ('post0', .5, 1.75, 1.2)), ('door', 1.8, (.16, .04, .05)), ('door', 1.8, (.16, .04, .05)), ('door', 1.8, (.16, .04, .05)), ('wall', 2.2, ('post3', .5, 1.75, 1.2)), ('shut', 2.4, (.40, .30, .24), 'graf2')], col=cH, band=((1.9, 10.1, (.10, .16, .10)),)); upper(H_, 3.9, 1, 'facB', cH, 'ne', 'n', 1, crown=False)
shopfront(E_, 's', [('wall', 24)], mat='brickr', col=(1, 1, 1)); upper(E_, 3.9, 5, 'facC', cE, 'se', d=.22); shopfront(G_, 'n', [('wall', 24)], mat='brickr', col=(.9, .92, .95)); upper(G_, 3.9, 4, 'facC', cG, 'nw', d=.22, off=1); [shopfront(b, s, bb, mat=mt, col=cc, coll=False) for b, s, bb, mt, cc in ((G_, 'w', [('shop', 3, 1), ('door', 2), ('shut', 4, (.4, .42, .44)), ('shop', 3, 3)], 'brickr', (.9, .92, .95)), (E_, 'e', [('shut', 3.4, (.36, .20, .14), 'graf2'), ('door', 1.8), ('shop', 3.4, 3), ('shop', 3.4, 0)], 'brickr', (1, 1, 1)), (H_, 'e', [('wall', 2.4, ('post2', .5, 1.7, 1.2)), ('shut', 3.6, (.2, .3, .28)), ('shop', 3.4, 1), ('wall', 2.6)], 'plast', cH))]
c = m.rect('plasto', (5, 0, -21), (1, 0, 0), (0, 1, 0), 24, 17.5, (1.15, 1.12, 1.1), d=.5, grime=.4); m.col((17, 6, -21.5), (24, 12, 1), 0, 'concrete'); [m.decal('post1' if i else 'post3', c, 6.4 + i * 9.6, 10.6, 5.4, off=.02, a=.93) for i in (0, 1)]; [m.decal(f'leak{i % 3}', c, 2 + i * 3.1, 15.5, 2.6, 5.0, off=.03, a=.8) for i in range(7)]; upper(F_, 3.9, 4, 'facB', cF, 'w', d=.2); m.box('conc', (17, 17.5, -21.2), (24.4, .3, .6), 0, .7, 'snewud', kind='vl', col=False); m.rect('bitu', (5, 17.5, -21), (1, 0, 0), (0, 0, -1), 24, 12, 1, d=.06)
x, z, yaw, W = side(F_, 'w')
with m.at(x, 0, z, yaw): m.rect('plast', (0, 0, 0), (1, 0, 0), (0, 1, 0), W, 3.9, T7((.30, .29, .28)), d=.2)
# ---------- quinte lontane ----------
def far(b, sd, fl, mat, col, g=(.30, .28, .26), d=.09, off=0):
    for s in sd:
        x, z, yaw, W = side(b, s)
        with m.at(x, 0, z, yaw): m.rect('plast', (0, 0, 0), (1, 0, 0), (0, 1, 0), W, 3.9, T7(g), d=d); [m.add('shops' if R.random() < .45 else 'dark', [(q, .5, .02), (q + 2.3, .5, .02), (q + 2.3, 2.7, .02), (q, 2.7, .02)], [(0, 0, 1)] * 4, [(k * .5 + .01, .49 + j * .5), (k * .5 + .49, .49 + j * .5), (k * .5 + .49, .01 + j * .5), (k * .5 + .01, .01 + j * .5)], [0, 1, 2, 0, 2, 3], 1) for q in np.arange(.4, W - 2.2, 3.0) for k, j in [(int(R.integers(2)), int(R.integers(2)))]]; m.box('conc', (W / 2, 3.6, .08), (W, .3, .2), 0, .7, 'sud', kind='vl', col=False)
    upper(b, 3.9, fl, mat, col, sd, d=d, off=off)
gr('asph', -74, -3.5, -28, 3.5, 0, .16, n=9); gr('asph', 28, -3.5, 74, 3.5, 0, .16, n=9); gr('asph', -3, -62, 3, -21, 0, .16, n=9); gr('asph', -3, 21, 3, 62, 0, .16, n=9)
for x0, z0, x1, z1 in ((-74, -6, -28, -3.5), (28, -6, 74, -3.5), (-74, 3.5, -28, 6), (28, 3.5, 74, 6), (-5, -62, -3, -21), (3, -62, 5, -21), (-5, 21, -3, 62), (3, 21, 5, 62)): gr('walk', x0, z0, x1, z1, SH, .14, n=9); m.box('conc', ((x0 + x1) / 2, 0, z1 if z1 == -3.5 else z0 if z0 == 3.5 else (z0 + z1) / 2), (x1 - x0, SH, .15) if x1 - x0 > 3 else (2, SH, z1 - z0), 0, .75, 'sn' if x1 - x0 > 3 else 'ew', kind='vl', col=False)
far((-62, -18, -29.5, -6), 's', 4, 'facA', (.48, .36, .24), off=2); far((29.5, 6, 62, 18), 'n', 4, 'facC', cE); far((28.6, -18, 61, -6), 'sw', 5, 'facA', (.50, .40, .34), off=1); far((-17, -62, -5, -33), 'e', 4, 'facB', (.44, .40, .30)); far((5, -62, 17, -33), 'w', 5, 'facA', (.40, .30, .24)); far((-17, 33, -5, 62), 'e', 4, 'facA', (.52, .42, .30)); far((5, 33, 17, 62), 'w', 4, 'facB', (.42, .44, .46)); far((-12, -68, 12, -62), 's', 5, 'facA', (.52, .40, .26)); far((-12, 62, 12, 68), 'n', 5, 'facC', cE); far((74, -12, 80, 12), 'w', 5, 'facA', (.50, .36, .28)); far((-80, -12, -74, 12), 'e', 3, 'facA', (.46, .38, .30)); far((-60, 10, -39, 22), 'ne', 1, 'facB', (.50, .44, .34))
gr('pave', -74, 6, -28, 34, .10, .10, .8, n=12); [P('tree1', x, z, a, .1, ctr=False, sc=s) for x, z, a, s in ((-31.5, 9.5, 1, 1.5), (-34.5, 18.5, 4, 1.35))]
for x, z, w, h, t in ((-58, -96, 24, 48, .9), (-24, -112, 21, 66, 1), (12, -104, 27, 54, .85), (46, -110, 24, 78, 1), (84, -88, 27, 58, .9), (108, -46, 24, 70, 1), (122, 6, 27, 50, .85), (104, 52, 24, 63, 1), (62, 92, 24, 52, .9), (22, 104, 27, 72, 1), (-22, 108, 24, 42, .85), (-92, -62, 24, 40, .8)):
    with m.at(x, 0, z, R.uniform(-.25, .25)): m.box('tower', (0, 0, 0), (w, h, w * .8), 0, t, 'snewu', col=False, d=.03, uvo=(3 * int(R.integers(30)), 3 * int(R.integers(30)))); m.box('dark', (0, h, 0), (w * .4, 5, w * .3), 0, 1.4, 'snewu', col=False, kind='vl'); m.glows.append(dict(p=[round(float(q), 2) for q in m.pt((0, h + 5.6, 0))], c=[1.6, .10, .06], s=1.6))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'city2.py')).read())
