# Mappa 1: "Deposito 47" — piazzale container con magazzino centrale, ora dorata.
from mapkit import *
Q = 'q' in sys.argv[1:]; m = Map('industrial', 'Deposito 47', [-28, -21, 28, 21], 47); m.dec = json.load(open('/opt/build/maps/industrial_dec.json')); R = m.rng; PI = math.pi
m.mat('asph', 'tex/t_asphalt', 3.0, (.085, .085, .09), 'asphalt', ground=dict(t='tex/t_concold', s=.94, w=1.0, k=2.6), macro=[.045, .5]); m.mat('floor', 'tex/t_floorin', 3.0, (.25, .24, .23), macro=[.07, .4], rough=.75); m.mat('brick', 'tex/t_brick', 2.4, (.30, .185, .135), 'brick', macro=[.06, .35]); m.mat('conc', 'tex/t_concwall', 3.0, (.33, .32, .29), macro=[.05, .35]); m.mat('concd', 'tex/t_concdirt', 3.0, (.24, .21, .19), macro=[.05, .3])
m.mat('corr', 'tex/t_corr', 2.6, (.33, .37, .39), 'metal', macro=[.06, .3]); m.mat('corrold', 'tex/t_corrold', 2.4, (.36, .36, .36), 'metal', macro=[.06, .3]); m.mat('paint', 'tex/t_paint', 2.0, (.62, .61, .60), 'metal'); m.mat('rust', 'tex/t_rust', 2.0, (.24, .15, .11), 'metal'); m.mat('grate', 'tex/t_grate', 1.6, (.17, .17, .15), 'metal'); m.mat('planks', 'tex/t_planks', 2.0, (.20, .19, .17), 'wood'); m.mat('wood', 'tex/t_wood', 2.0, (.34, .22, .14), 'wood')
m.mat('glass', None, 1.0, (.03, .035, .04), 'glass', tint=[.028, .035, .04], rough=.12); m.mat('fence', 'tex/t_fence', .56, (.4, .4, .4), 'metal', atest=.35, blend=1, double=1, trans=.72); m.mat('dark', None, 1.0, (.03, .03, .03), 'rubber', tint=[.03, .03, .032], rough=1.5); m.mat('decals', 'maps/industrial/decals', 1.0, (.3, .3, .3), decal=1, tint=[.70, .69, .66]); m.mat('lampon', None, 1.0, (.8, .7, .5), 'glass', tint=[1, .84, .60], emit=7.0)
BLU, RED, GRN, ORA, GRY, WHT, YEL, TEA, NAV = (.030, .105, .25), (.30, .045, .032), (.045, .16, .10), (.62, .185, .028), (.30, .32, .33), (.60, .60, .57), (.62, .38, .045), (.03, .19, .20), (.035, .055, .11)
# ---------- suolo ----------
G0 = m.rect('asph', (-28, 0, 21), (1, 0, 0), (0, 0, -1), 56, 42, 1, d=1.15, xs=np.linspace(0, 56, 15), ys=np.linspace(0, 42, 11)); m.col((0, -.5, 0), (160, 1.0, 130), 0, 'asphalt')
for x, z, w, h in ((-75, 21, 150, 45), (-75, -66, 150, 45), (-75, -21, 47, 42), (28, -21, 47, 42)): m.rect('asph', (x, 0, z + h), (1, 0, 0), (0, 0, -1), w, h, .9, d=.16, xs=np.linspace(0, w, 7), ys=np.linspace(0, h, 5))
g = lambda x, z: (x + 28, 21 - z)
def gd(n, x, z, w, rot=0, h=None, **k): m.decal(n, G0, *g(x, z), w, h, rot=rot, **k)
F = m.rect('floor', (-11, .02, 7.5), (1, 0, 0), (0, 0, -1), 22, 15, 1, d=1.1); fd = lambda n, x, z, w, rot=0, h=None, **k: m.decal(n, F, x + 11, 7.5 - z, w, h, rot=rot, **k)
# ---------- magazzino centrale ----------
X0, X1, Z0, Z1, HE, HR = -11, 11, -7.5, 7.5, 6.6, 8.7; steel = (.13, .17, .16); ivory = (.80, .78, .70)
oN = [(3.8, 0, 6.0, 2.7), (14.6, 0, 18.6, 3.1)]; oS = [(3.4, 0, 7.4, 3.1), (16.0, 0, 18.2, 2.7)]; WIN = [(1.0, 4.1, 4.4, 5.7), (5.2, 4.1, 8.6, 5.7), (9.3, 4.1, 12.7, 5.7), (13.4, 4.1, 16.8, 5.7), (17.6, 4.1, 21.0, 5.7)]
def side(z, ops, inner_front):
    a, b = (X0, z), (X1, z); br = 3.5; m.wall(a, b, 0, br, .32, 'brick', 'brick', ops, ys=[1.2], cap=False, tint=1 if not inner_front else (.95, .93, .9)); w2 = [(o[0], o[1] - br, o[2], o[3] - br) for o in WIN]; m.wall(a, b, br, HE, .2, 'corr', 'corr', w2, tint=(1, 1, 1), grime=.3, mj='paint', cap=False, ends=False, col=False)
    for x0, x1 in zip([0] + [o[2] for o in WIN], [o[0] for o in WIN] + [22]): m.col((X0 + (x0 + x1) / 2, (br + HE) / 2, z), (x1 - x0, HE - br, .2), 0, 'metal')
    m.col((0, br + .3, z), (22, .6, .2), 0, 'metal'); m.col((0, 6.15, z), (22, .9, .2), 0, 'metal'); s = 1 if z > 0 else -1; m.box('conc', (0, br - .02, z + s * .19), (22.4, .14, .12), 0, (.9, .9, .9), 'snu' if s > 0 else 'snu', col=False)
    with m.at(X0, 0, z):
        for i, o in enumerate(WIN):
            if (z < 0 and i in (0, 2)) or (z > 0 and i in (2, 4)): e = m.ent('glass', (o[0] + o[2]) / 2, (o[1] + o[3]) / 2, 0); m.col(((o[0] + o[2]) / 2, (o[1] + o[3]) / 2, 0), (o[2] - o[0], o[3] - o[1], .04), 0, 'glass', 3, e); winbars(m, o[0], o[1], o[2] - o[0], o[3] - o[1], 2, 1, .06, glass=False)
            else: winbars(m, o[0], o[1], o[2] - o[0], o[3] - o[1], 6, 3); m.col(((o[0] + o[2]) / 2, (o[1] + o[3]) / 2, 0), (o[2] - o[0], o[3] - o[1], .06), 0, 'glass', 3)
side(Z0, oN, True); side(Z1, oS, False)
def gable(x, s):  # testate con portone; a->b in modo che 'front' guardi fuori
    a, b = ((x, Z1), (x, Z0)) if s > 0 else ((x, Z0), (x, Z1)); r = m.wall(a, b, 0, HE, .32, 'brick', 'brick', [(4.9, 0, 10.1, 4.6)], ys=[1.2, 3.5], cap=False, uvo=3); o = A([x + s * .16, HE, Z1 if s > 0 else Z0], float); u = A([0, 0, -1. if s > 0 else 1.]); c = m.chart(o, u, (0, 1, 0), 15, HR - HE); n = A([s, 0, 0.])
    for f, oo, uu in ((1, o, u), (-1, o - n * .32, u)): P = [oo, oo + uu * 15, oo + uu * 7.5 + A([0, HR - HE, 0])]; ch = c if f > 0 else m.chart(oo + uu * 15, -uu, (0, 1, 0), 15, HR - HE); m.add('corr', P if f > 0 else [P[1], P[0], P[2]], [n * f] * 3, [(0, 0), (15 / 2.6, 0), (7.5 / 2.6, -(HR - HE) / 2.6)], [0, 1, 2], ch=ch)
    m.col((x, (HE + HR) / 2, 0), (.3, HR - HE, 9), 0, 'metal'); [m.bar('paint', (x + s * .18, y, z), (x + s * .18, y, -z), .22, .10, (.62, .42, .05)) for y, z in ((4.68, 2.7),)]; [m.bar('paint', (x + s * .2, 0, z), (x + s * .2, 4.7, z), .1, .16, (.62, .42, .05)) for z in (-2.66, 2.66)]
    m.box('corr', (x + s * .28, 4.8, 0), (.34, .5, 5.6), 0, (.8, .8, .8), 'snewud', col=False); m.decal('dep47', r[0], 7.5, 5.95, 6.6, off=.02); [m.decal('hazard', r[0], q, 1.0, 2.0, rot=PI / 2, off=.01, h=.16) for q in (4.76, 10.24)]; [m.decal(f'leak{i % 3}', r[0], q, 3.6, 1.5, off=.012) for i, q in enumerate((1.2, 3.3, 11.6, 13.7))]; return r[0]
gW, gE = gable(X0, -1), gable(X1, 1); m.decal('graf1', gE, 2.5, 1.5, 3.6, off=.012); m.decal('n47', gW, 2.4, 2.1, 1.9, off=.012); m.decal('num1', gW, 12.6, 2.2, .9, off=.012); m.decal('num2', gE, 12.6, 2.2, .9, off=.012)
sl = math.hypot(8.0, HR - HE + .14); ca, sa = 8.0 / sl, (HR - HE + .14) / sl  # tetto a due falde con lucernari
for s in (1, -1):
    u = (float(s), 0, 0); v = (0, sa, -ca * s); o = A([-11.5 * s, HE - .14 + .12, 8.0 * s]); H = [(q, 2.6, q + 2.6, 6.0) for q in (2.2, 7.4, 13.0, 18.2)]; m.rect('corrold', o, u, v, 23, sl, 1, holes=H, d=.55, ys=[2, 4, 6]); n = np.cross(A(u), A(v)); m.rect('corr', o + A(u) * 23 - n * .12, tuple(-A(u)), v, 23, sl, (.82, .84, .84), holes=[(23 - h[2], h[1], 23 - h[0], h[3]) for h in H], d=.6, ys=[2, 4, 6])
    for h in H:
        for f in (h[0], h[0] + 1.3, h[2]): m.bar('paint', o + A(u) * f + A(v) * h[1] - n * .05, o + A(u) * f + A(v) * h[3] - n * .05, .06, .14, steel, up=n, ends=False)
        for f in np.linspace(h[1], h[3], 4): m.bar('paint', o + A(u) * h[0] + A(v) * f - n * .05, o + A(u) * h[2] + A(v) * f - n * .05, .06, .12, steel, up=n, ends=False)
        m.shafts.append(dict(q=[[round(float(k), 2) for k in o + A(u) * a + A(v) * b] for a, b in ((h[0], h[1]), (h[2], h[1]), (h[2], h[3]), (h[0], h[3]))], k=.55))
    m.tube('paint', [(-11.5, HE - .1, 8.12 * s), (11.5, HE - .1, 8.12 * s)], .09, 7, (.30, .32, .32)); [m.tube('paint', [(x, HE - .1, 8.12 * s), (x, HE - .5, 7.78 * s), (x, .3, 7.78 * s), (x, .15, 7.95 * s)], .055, 6, (.30, .32, .32)) for x in (-10.7, 10.7)]
m.bar('corrold', (-11.6, HR + .08, 0), (11.6, HR + .08, 0), .7, .06)
for x in (-10.7, -5.4, 0, 5.4, 10.7):  # colonne e capriate
    for s in (-1, 1): m.bar('paint', (x, 0, 7.18 * s), (x, HE - .1, 7.18 * s), .22, .24, steel, up=(0, 0, 1), I=True, ends=False); m.box('conc', (x, 0, 7.18 * s), (.42, .22, .42), 0, .8, col=False, kind='vl'); m.col((x, 3.3, 7.18 * s), (.24, 6.6, .26), 0, 'metal')
    m.bar('paint', (x, HE - .12, -7.3), (x, HE - .12, 7.3), .14, .16, steel, I=True, ends=False); [m.bar('paint', (x, HE - .08, 7.4 * s), (x, HR - .16, 0), .12, .14, steel, ends=False) for s in (-1, 1)]; f = lambda z: HE + (HR - HE - .1) * (1 - abs(z) / 7.4)
    for z in (-5, -2.5, 0, 2.5, 5): m.bar('paint', (x, HE - .1, z), (x, f(z) - .1, z), .06, None, steel, ends=False)
    for a, b in ((-5, -2.5), (-2.5, 0), (5, 2.5), (2.5, 0)): m.bar('paint', (x, HE - .1, b), (x, f(a) - .1, a), .05, None, steel, ends=False)
for z in (-6.2, -4.0, -1.9, 1.9, 4.0, 6.2): m.bar('paint', (-11.3, HE + (HR - HE) * (1 - abs(z) / 7.7) - .16, z), (11.3, HE + (HR - HE) * (1 - abs(z) / 7.7) - .16, z), .06, .12, steel, seg=3)
for s in (-1, 1): m.bar('paint', (-10.8, 5.55, 6.55 * s), (10.8, 5.55, 6.55 * s), .18, .3, YEL, I=True); [m.bar('paint', (x, 5.3, 6.55 * s), (x, 5.3, 7.1 * s), .14, .2, steel) for x in (-10.7, -5.4, 0, 5.4, 10.7)]
for x in (4.4, 5.4): m.bar('paint', (x, 5.95, -6.6), (x, 5.95, 6.6), .22, .5, YEL, I=True)  # carroponte
m.prop('overhead_crane_winch', 4.9, 2.9, 1.2, PI / 2, .72); m.tube('dark', [(4.9, 5.8, 1.2), (4.9, 3.6, 1.2)], .02, 5)
# soppalchi, passerella, scale
def mezz(s):
    x0, x1 = (-10.85, 1.2) if s < 0 else (-1.2, 10.85); z0, z1 = (-7.3, -4.4) if s < 0 else (4.4, 7.3); w = x1 - x0; cx = (x0 + x1) / 2; cz = (z0 + z1) / 2; m.box('grate', (cx, 3.24, cz), (w, .06, 2.9), 0, 1.75, 'ud', col=False, d=.8); m.col((cx, 3.2, cz), (w, .2, 2.9), 0, 'metal')
    for z in (z0 + .1, z1 - .06): m.bar('paint', (x0, 3.12, z), (x1, 3.12, z), .1, .22, YEL if abs(z) < 5 else steel, I=False)
    for x in np.arange(x0 + .1, x1, 1.98): m.bar('paint', (x, 3.12, z0), (x, 3.12, z1), .08, .18, steel, ends=False)
    for x in np.arange(x0 + (.6 if s < 0 else .7), x1, 3.6): zc = -4.55 * -s * -1 if False else 4.55 * s; m.bar('paint', (x, 0, zc), (x, 3.05, zc), .16, .16, steel, I=True, ends=False, up=(0, 0, 1)); m.col((x, 1.5, zc), (.18, 3.05, .18), 0, 'metal'); m.box('dark', (x, 0, zc), (.3, .015, .3), 0, 1, 'u', col=False, kind='vl')
    ze = 4.42 * s; lx = -8.6 * -s if s > 0 else -8.6; pts = [(-10.85, 3.3, ze), (-8.6, 3.3, ze)] if s < 0 else [(10.85, 3.3, ze), (8.6, 3.3, ze)]; railing(m, pts); e = [(-7.4, 3.3, ze), (-1.0, 3.3, ze)] if s < 0 else [(7.4, 3.3, ze), (1.0, 3.3, ze)]; railing(m, e); q = 1.0 * -s; railing(m, [(q, 3.3, ze), (1.2 * -s, 3.3, ze), (1.2 * -s, 3.3, 7.2 * s)])
    xl = 8.0 * s; m.box('grate', (xl, 3.24, 3.82 * s), (1.2, .06, 1.16), 0, 1.75, 'ud', col=False, d=.8); m.col((xl, 3.2, 3.82 * s), (1.2, .2, 1.16), 0, 'metal'); railing(m, [(8.6 * s, 3.3, 4.4 * s), (8.6 * s, 3.3, 3.24 * s), (7.4 * s, 3.3, 3.24 * s)][:3]) if False else (railing(m, [(8.6 * s, 3.3, 4.36 * s), (8.6 * s, 3.3, 3.24 * s), (7.42 * s, 3.3, 3.24 * s)]))
    m.bar('paint', (8.6 * s, 0, 3.26 * s), (8.6 * s, 3.2, 3.26 * s), .1, None, steel, ends=False); m.col((8.6 * s, 1.6, 3.26 * s), (.12, 3.2, .12), 0, 'metal'); stairs(m, 2.6 * s, 0, 3.82 * s, PI / 2 if s < 0 else -PI / 2, 1.0, 3.3, 4.8)
mezz(-1); mezz(1); m.box('grate', (0, 3.24, 0), (2.0, .06, 8.84), 0, 1.75, 'ud', col=False, d=.8); m.col((0, 3.2, 0), (2.0, .2, 8.84), 0, 'metal'); [m.bar('paint', (x, 3.1, -4.4), (x, 3.1, 4.4), .1, .24, YEL) for x in (-.98, .98)]; [railing(m, [(x, 3.3, -4.4), (x, 3.3, 4.4)]) for x in (-1, 1)]; [m.bar('paint', (-1, 3.12, z), (1, 3.12, z), .07, .14, steel, ends=False) for z in (-3, -1.5, 0, 1.5, 3)]
rack(m, 5.6, -2.05, 0, 2); rack(m, -5.6, 2.05, PI, 2)
# arredo interno
P = m.prop
P('metal_office_desk', -9.6, 0, -6.6, 0, col='box'); P('vintage_radio_transceiver', -9.9, .79, -6.6, .3); P('metal_tool_chest', -8.1, 0, -6.9, 0, col='box'); P('drill_press_01', -4.4, 0, -6.8, 0, 1.6, col='box'); P('tool_cart', -3.0, 0, -6.4, .3, col='box'); P('portable_welding_cart', -.9, 0, -6.8, -.4, col='box'); P('worn_metal_rack', -10.6, 0, -5.2, PI / 2, col='box'); P('industrial_storage_cart', 9.6, 0, 6.3, .1, col='box'); P('steel_frame_shelves_03', 3.6, 0, 6.9, PI, col='box'); P('ladder_sectioned_01', 7.9, 0, 7.05, PI, pitch=-.16)
P('old_military_compressor', 9.9, 0, -4.4, 0, col='box'); P('portable_generator', 9.3, 0, -6.6, 1.2, col='box'); P('korean_fire_extinguisher_01', -10.9, .5, 3.4, PI / 2); P('korean_fire_extinguisher_01', 10.9, .5, -3.4, -PI / 2); P('hand_truck', 1.9, 0, -6.95, .2, col='box'); P('power_box_01', -10.8, 1.3, -3.4, PI / 2); P('power_box_01', 10.8, 1.3, 3.4, -PI / 2); P('WetFloorSign_01', 2.3, .02, 4.2, .6)
load(m, -3.3, .02, .55, .25, 0); crate(m, -4.6, .02, -.4, .1, 1.15, 1.15, 1.15); crate(m, -4.55, 1.17, -.35, .5, .7, .62, .7); load(m, 3.4, .02, -.4, -.2, 3); crate(m, 4.75, .02, .45, -.15, 1.2, 1.1, 1.2); load(m, -7.9, .02, 5.7, .1, 1); load(m, -9.5, .02, 6.1, PI / 2, 4); load(m, 7.0, .02, -5.3, .15, 1) if False else load(m, 2.4, .02, -5.6, .1, 2); spool(m, -10.0, .02, 3.9, .3); spool(m, 9.2, .02, 2.2, 0, .5, .6); pallet(m, -2.0, .02, 6.6, .1, 5, col=True); pallet(m, 10.2, .02, -1.9 + .0, PI / 2, 3, col=True) if False else None
for x, z in ((-7.6, -1.0), (0, -5.9 + 5.9 - .0), (7.6, 1.0), (-7.6, 5.4), (7.6, -5.4), (-3.8, -1.0 + 0)):  # lampade a sospensione
    if (x, z) == (0, 0): continue
    P('hanging_industrial_lamp', x, 4.55, z, ctr=True); m.cyl('lampon', (x, 4.60, z), .13, .06, 12, caps='ud'); m.lamp(x, 4.52, z, 150, (1, .76, .46), .3, glow=.55)
for x, z in ((-8, -5.9), (-3, -5.9), (8, 5.9), (3, 5.9)): m.box('paint', (x, 3.0, z), (1.3, .05, .16), 0, (.7, .7, .7), 'snewd', col=False, kind='vl'); m.box('lampon', (x, 2.985, z), (1.2, .02, .09), 0, (.75, .95, 1.0), 'dsnew', col=False, kind='vl'); m.lamp(x, 2.95, z, 26, (.72, .88, 1), .5, glow=.32)
for q in (-1, 1): fd('yellow', 0, 1.62 * q, 21.4, 0, .10); fd('hazard', 10.3 * q, 0, 5.0, PI / 2, .3)
fd('oil1', -6.6, -.2, 1.7); fd('oil2', 2.2, .9, 1.3, 1); fd('oil1', 8.4, -5.6, 1.6, 2); fd('tyre', -7.5, .3, 2.0, PI / 2, 4.5); fd('tyre', 7.8, -.4, 2.0, PI / 2 + .1, 4.0); fd('zona', 6.9, .2, 2.4, PI / 2); fd('crack1', -1.6, 2.6, 2.4); fd('crack1', 6.5, -6.0, 2.2, 2.0)
# ---------- piazzale ----------
c = lambda *a, **k: container(m, *a, **k)
c(-20.4, 0, -16.6, 0, BLU, 'logo1', 1); c(-20.0, CH, -16.5, .03, ORA, 'logo3', 0, lt=.72); c(-12.4, 0, -13.4, PI / 2, GRN, 'logo5', 2); c(-2.9, 0, -14.4, 0, RED, 'logo6', 3, opened=True, lt=.8); c(5.9, 0, -17.9, PI, WHT, 'logo4', 3, lt=.9); c(5.7, 0, -11.9, .10, ORA, 'logo3', 0, lt=.72); c(14.8, 0, -13.6, PI / 2, NAV, 'logo2', 2); c(14.7, CH, -13.4, PI / 2 + .02, GRY, 'logo1', 1); c(21.6, 0, -16.4, PI, TEA, 'logo5', 2)
c(20.4, 0, 16.6, PI, RED, 'logo5', 2); c(20.1, CH, 16.6, PI - .02, TEA, 'logo2', 1); c(12.4, 0, 13.4, -PI / 2, ORA, 'logo3', 0, lt=.72); c(2.9, 0, 14.4, PI, BLU, 'logo1', 1, opened=True); c(-5.9, 0, 17.9, 0, GRN, 'logo5', 2); c(-5.7, 0, 11.9, PI + .10, YEL, 'logo6', 3, lt=.8); c(-14.8, 0, 13.6, -PI / 2, WHT, 'logo4', 3, lt=.9); c(-14.7, CH, 13.5, -PI / 2 - .02, RED, 'logo6', 0, lt=.8); c(-21.6, 0, 16.4, 0, GRY, 'logo2', 2)
# rimorchio con container da 40' sotto la gru a portale
with m.at(-20.2, 0, 0, PI / 2):
    container(m, 0, 1.32, 0, 0, NAV, 'logo2', 2, L=12.19, lt=.62); [m.bar('paint', (-6.0, 1.1, s * .48), (6.0, 1.1, s * .48), .14, .34, (.10, .02, .02), I=True) for s in (-1, 1)]; [m.bar('paint', (x, 1.2, -1.15), (x, 1.2, 1.15), .10, .14, (.10, .02, .02)) for x in (-5.6, -3.6, -1.2, 1.2, 3.4, 5.6)]
    for x in (-4.9, -3.65, -2.4):
        m.bar('rust', (x, .52, -1.0), (x, .52, 1.0), .12, None, (.4, .4, .4))
        for s in (-1, 1): m.cyl('dark', (x, .52, s * 1.02 - .14), .52, .28, 20, axis='z', caps='ud'); m.cyl('paint', (x, .52, s * 1.165 - .005), .30, .015, 14, axis='z', caps='ud', tint=(.35, .35, .36)); m.cyl('rust', (x, .52, s * 1.17), .11, .06, 10, axis='z', caps='ud', tint=(.5, .5, .5))
    for s in (-1, 1): m.box('dark', (-3.65, 1.02, s * 1.02), (3.9, .03, .34), 0, 1, 'snewud', col=False, kind='vl'); m.bar('paint', (3.6, 0, s * .8), (3.6, 1.1, s * .8), .13, None, (.25, .25, .25)); m.box('paint', (3.6, 0, s * .8), (.3, .04, .3), 0, (.25, .25, .25), kind='vl', col=False); m.bar('paint', (-1.6, .62, s * 1.12), (3.0, .62, s * 1.12), .05, .10, (.6, .6, .6)); m.bar('paint', (-1.6, .95, s * 1.12), (3.0, .95, s * 1.12), .05, .10, (.6, .6, .6)); m.box('lampon', (-6.08, .95, s * .9), (.03, .12, .3), 0, (.35, .02, .01), 'w', col=False, kind='vl')
    m.box('dark', (-6.05, .35, 0), (.06, .5, 2.2), 0, 1.4, col=False, kind='vl'); m.col((-3.65, .55, 0), (3.9, 1.1, 2.36), 0, 'rubber'); m.col((0, 1.1, 0), (12.1, .44, 2.3), 0, 'metal'); m.col((3.6, .5, 0), (.4, 1.0, 1.9), 0, 'metal')
for x in (-24.6, -15.8):  # gru a portale gialla
    for z in (-3.2, 3.2): m.bar('paint', (x, .55, z), (x + (.0), 8.4, z * .55), .42, .42, YEL, seg=1.5); m.box('paint', (x, 0, z), (.7, .55, 1.5), 0, (.2, .2, .2), kind='vl', col=False); m.cyl('rust', (x - .1, .26, z - .45), .26, .2, 12, axis='x', caps='ud'); m.cyl('rust', (x - .1, .26, z + .45), .26, .2, 12, axis='x', caps='ud'); m.col((x, 1.5, z * .97), (.6, 3.0, .75), 0, 'metal'); m.col((x, 5.5, z * .76), (.5, 5.2, .9), 0, 'metal')
    m.bar('paint', (x, 3.4, -2.72), (x, 3.4, 2.72), .24, .3, YEL); m.bar('paint', (x, 8.3, -2.1), (x, 8.3, 2.1), .4, .5, YEL); gd('yellow', x, 0, 40, PI / 2, .05) if False else m.box('rust', (x, 0, 0), (.09, .035, 41.5), 0, (.55, .5, .48), 'uew', col=False)
for z in (-1.5, 1.5): m.bar('paint', (-26.6, 8.95, z), (-13.6, 8.95, z), .5, .9, YEL, seg=1.6); m.bar('rust', (-26.4, 9.45, z), (-13.8, 9.45, z), .1, .1, (.5, .5, .5), seg=3)
m.box('paint', (-19.0, 9.45, 0), (2.2, .9, 3.5), 0, YEL * A(.85) if False else tuple(A(YEL) * .8), 'snewud', col=False, kind='vl'); [m.tube('dark', [(-19 + a, 9.4, b), (-19 + a, 6.2, b * .6)], .015, 4) for a in (-.4, .4) for b in (-.6, .6)]; m.box('paint', (-19, 5.9, 0), (1.3, .32, .9), 0, RED, 'snewud', col=False, kind='vl')
# est: serbatoi, vasca di contenimento, pompe e tubazioni
bund = (.95, .95, .92); [m.box('conc', q, s, 0, bund, grime=.5, d=1.2) for q, s in (((20.4, 0, -6.2), (7.0, .85, .25)), ((20.4, 0, 6.2), (7.0, .85, .25)), ((23.8, 0, -3.9), (.25, .85, 4.4)), ((23.8, 0, 3.9), (.25, .85, 4.4)), ((17.0, 0, -4.6), (.25, .85, 3.0)), ((17.0, 0, 4.6), (.25, .85, 3.0)))]
for i, z in enumerate((-3.3, 3.3)):
    x = 20.6; t = (WHT, GRY)[i]; m.cyl('concd', (x, 0, z), 1.95, .25, 24, caps='u'); m.cyl('paint', (x, .25, z), 1.72, 5.3, 28, tint=t, caps='', seg=6, grime=.4); m.cyl('paint', (x, 5.55, z), 1.72, .55, 28, .25, tint=t, caps='u'); m.ccol((x, 3.0, z), 1.74, 6.0, 'metal'); [m.cyl('paint', (x, y, z), 1.75, .09, 28, tint=A(t) * .8, caps='ud') for y in (1.4, 2.9, 4.4)]
    lx = x - 1.95 if i == 0 else x + 1.95; [m.bar('paint', (lx, .3, z + s * .22), (lx, 6.4, z + s * .22), .05, None, YEL, ends=False) for s in (-1, 1)]; [m.bar('paint', (lx, y, z - .22), (lx, y, z + .22), .03, None, YEL, ends=False) for y in np.arange(.6, 6.3, .33)]; railing(m, [(x + 1.6 * math.cos(a), 5.55, z + 1.6 * math.sin(a)) for a in np.linspace(0, 2 * PI, 9)], .95, col=False, toe=False, post=9)
    m.tube('paint', [(x, 6.0, z), (x, 6.9, z), (x, 6.9, 0), (x, 6.9, 0)][:3], .11, 8, (.30, .10, .06)); m.tube('paint', [(x - 1.7, .7, z), (17.9, .7, z), (17.9, .7, z * .25)], .10, 8, (.12, .25, .32)); m.cyl('paint', (18.7, .7, z), .19, .08, 10, axis='x', tint=(.12, .25, .32), caps='ud'); m.cyl('paint', (18.6, .95, z), .15, .04, 12, tint=RED, caps='ud'); m.tube('paint', [(18.6, .7, z), (18.6, .95, z)], .03, 6)
P('old_military_compressor', 18.2, 0, 0, 0, col='box'); m.tube('paint', [(20.6, 6.9, 0), (11.4, 6.9 - .35, 0), (11.4, 6.55, 0)][:2], .11, 8, (.30, .10, .06)); [m.bar('paint', (x, 0, 0), (x, 6.55, 0), .2, .2, steel, I=True, ends=False) or m.col((x, 3.2, 0), (.24, 6.4, .24), 0, 'metal') for x in (14.6,)]
[m.tube('paint', [(28 - .5, y, -20), (28 - .5, y, 20)], r, 8, t, sub=2.5) for y, r, t in ((4.3, .13, (.30, .10, .06)), (4.65, .09, (.12, .25, .32)), (4.9, .07, (.5, .5, .5)))]; [m.bar('paint', (27.9, 4.1, z), (27.2, 4.1, z), .08, .1, steel) for z in np.arange(-19, 20, 3.8)]
# coperture sparse
B = lambda x, z, yaw, k=0: P('concrete_road_barrier' if k else 'concrete_road_barrier_02', x, 0, z, yaw, 1.0, col='box', surf='concrete')
for a in ((-9.0, -10.2, .1), (-7.35, -10.1, -.06), (9.0, 10.2, .1), (7.35, 10.1, -.06), (-13.4, -5.2, PI / 2, 1), (-13.5, -3.6, PI / 2 + .1, 1), (13.4, 5.2, PI / 2, 1), (13.5, 3.6, PI / 2 + .1, 1), (0.6, -9.2, .05, 1), (-.6, 9.2, .05, 1), (-25.6, -9.6, .3), (25.4, 9.8, .25), (16.6, -8.3, .5, 1), (-16.6, 8.3, .5, 1)): B(*a)
crate(m, -8.4, 0, -17.7, .2, 1.3, 1.25, 1.3); crate(m, -8.35, 1.25, -17.6, .55, .75, .7, .75); crate(m, -9.85, 0, -18.2, -.1, 1.1, 1.0, 1.1); crate(m, 8.4, 0, 17.7, .2, 1.3, 1.25, 1.3); crate(m, 9.8, 0, 18.1, .4, 1.1, 1.0, 1.1); load(m, 10.4, 0, -9.7, .2, 0); load(m, -10.6, 0, 9.6, .2, 3); load(m, 24.6, 0, -9.4, 1.4, 1); load(m, -24.8, 0, 9.0, 1.3, 2)
pallet(m, 24.5, 0, -12.0, .1, 7, col=True); pallet(m, -24.6, 0, 12.0, .2, 6, col=True); pallet(m, 9.7, 0, -19.6, PI / 2, 3, col=True); spool(m, -16.8, 0, -18.7); spool(m, -15.3, 0, -19.4, .4, .5, .6); spool(m, 17.0, 0, 18.9); P('covered_car', 24.9, 0, 5.8, .12, col=(1.8, 1.35, 4.3)); P('covered_car', -24.9, 0, -5.2, PI + .1, col=(1.8, 1.35, 4.3))
for x, z in ((-1.9, -19.6), (-1.5, -19.1), (1.8, 19.5), (12.9, -19.5), (-12.7, 19.4), (-26.9, -13.0), (26.8, 13.1)): P(R.choice(['Barrel_02', 'barrel_03']), x, 0, z, R.uniform(0, 6), col='cyl')
for x, z, y in ((-17.6, 19.9, 0), (-17.0, 19.6, 0), (-17.3, 19.75, .17), (17.4, -19.8, 0), (18.0, -19.5, 0), (17.7, -19.6, .17), (17.7, -19.65, .34)): P('old_tyre', x, y, z, R.uniform(0, 6), pitch=PI / 2)
P('portable_generator', -15.9, 0, -9.4, .6, 1.3, col='box'); P('metal_trash_can', 11.9, 0, 7.2 + .0, .3, col='cyl'); P('metal_trash_can', -11.9, 0, -7.1, 2.0, col='cyl'); P('trashbag', 12.6, 0, 6.9, 1); P('trashbag', 12.4, 0, 7.5, 3); P('trashbag', -12.6, 0, -6.8, 2); P('utility_box_02', -11.5, 0, 6.6, -PI / 2, col='box'); P('utility_box_01', 11.5, 0, -6.4, PI / 2, col='box'); P('exterior_aircon_unit', 3.0, 2.95, -7.95, PI); P('exterior_aircon_unit', -3.0, 2.95, 7.95, 0); P('security_camera_01', 11.25, 4.9, -3.3, PI / 2); P('security_camera_01', -11.25, 4.9, 3.3, -PI / 2); P('industrial_wall_lamp', -5, 3.0, 7.72, 0) if False else None
for x, z, y, yw in ((-6.1, -7.8, 3.05, PI), (6.1, 7.8, 3.05, 0), (11.35, 5.4, 3.6, PI / 2), (-11.35, -5.4, 3.6, -PI / 2)): P('industrial_wall_lamp', x, y, z, yw, 1.25); d = {PI: (0, -1), 0: (0, 1), PI / 2: (1, 0), -PI / 2: (-1, 0)}[yw]; m.lamp(x + d[0] * .25, y + .1, z + d[1] * .25, 30, (1, .72, .42), .2, glow=.5)
# ---------- perimetro ----------
f = 'modular_factory_facade'; w1, w2, w3 = ('wall_window_centered_large_01', 'window_centered_large_01'), ('wall_window_tall_large_01', 'window_tall_large_01'), ('wall_window_centered_double_01', 'window_centered_double_01'); gar, dr, st = ('wall_door_garage_door_01', 'door_garage_door_01'), ('wall_door_centered_small_01', 'door_centered_small_01'), ('wall_standard_standard_01', None)
top = [w3, w1, w1, w3, w1, w1, w3, w1, w1, w3, w1, w1, w3, w1, w1, w3, w1, w1, w3]; low = [st, gar, None, w3, dr, gar, None, w3, gar, None, w3, dr, st, gar, None, w3, gar, None, st]; low = [x for x in low if x is not None]; low = low[:15]; facade(m, -28.5, 0, -21, 0, [low, top], floors=2); m.wall((-28.6, -21.6), (28.6, -21.6), 7.0, 7.6, .6, 'conc', 'conc', d=.4, col=False); m.col((0, 6, -21.45), (57, 12, .9), 0, 'brick')
facade(m, 28, 0, -21, -PI / 2, [[st, gar, None, w3, st, dr, w3, gar, None, w3, st, gar, None, st][0:14] if False else [st, gar, w3, st, dr, w3, gar, w3, st, gar, st]], floors=1); m.col((28.45, 6, 0), (.9, 12, 43), 0, 'brick'); m.wall((28.5, 21), (28.5, -21), 4.0, 6.4, .3, 'corr', 'corr', d=.6, col=False, grime=.2)
rS = m.wall((28, 21.15), (-28, 21.15), 0, 3.3, .3, 'concd', 'concd', d=.9, db=.2, col=False); m.col((0, 6, 21.3), (57, 12, .6), 0, 'concrete'); [m.box('conc', (x, 0, 20.96), (.45, 3.45, .16), 0, .95, 'snewu', col=False, d=.8) for x in np.arange(-28, 28.1, 5.6)]
for q in (4, 9.5, 17, 25, 31, 39, 47, 52): m.decal(f'leak{R.integers(3)}', rS[0], q, 2.2, 1.7, off=.006, a=.8)
m.decal('graf2', rS[0], 40.2, 1.4, 4.2, off=.006); m.decal('graf3', rS[0], 14.2, 1.5, 1.7, off=.006); m.decal('s_no', rS[0], 33.7, 1.9, .55, off=.01); m.decal('zona', rS[0], 21, 2.0, 2.6, off=.006)
m.bar('paint', (-28, 3.3, 21.15), (28, 3.3, 21.15), .06, .06, (.3, .3, .3)); [m.tube('paint', [(-28, 3.45 + j * .16, 21.1 + j * .05), (28, 3.45 + j * .16, 21.1 + j * .05)], .008, 3, (.35, .35, .35), sub=9) for j in range(3)]; [m.bar('paint', (x, 3.3, 21.1), (x, 3.95, 21.25), .035, None, (.3, .3, .3)) for x in np.arange(-28, 28.1, 2.8)]
fence(m, (-28, 0, 21), (-28, 0, 4.6), 2.8, col=False, post=2.7); fence(m, (-28, 0, -4.6), (-28, 0, -21), 2.8, col=False, post=2.7); m.col((-28.3, 6, 0), (.6, 12, 43), 0, 'metal', F_MOVE); m.box('conc', (-28, 0, 12.8), (.3, .4, 16.4), 0, .9, col=False, d=.8, grime=.3); m.box('conc', (-28, 0, -12.8), (.3, .4, 16.4), 0, .9, col=False, d=.8, grime=.3)
P('large_iron_gate', -28, 0, 1.5, PI / 2); P('large_iron_gate', -28, 0, -1.5, PI / 2); [m.box('brick', (-28, 0, 3.6 * s), (.8, 3.3, .8), 0, 1, d=1, col=False) or m.box('conc', (-28, 3.3, 3.6 * s), (.95, .16, .95), 0, 1, col=False) for s in (-1, 1)]
[P('concrete_road_barrier', -26.6, 0, z, PI / 2 + R.uniform(-.1, .1), col='box', surf='concrete') for z in (-1.7, 0.1, 1.9)]
# vegetazione spontanea lungo i muri
for i in range(26): side_ = i % 4; x, z = ((R.uniform(-27, 27), 20.7), (-27.6, R.uniform(-20, 20)), (R.uniform(-27, 27), -20.7), (27.6, R.uniform(-20, 20)))[side_]; P(R.choice(['shrub_04', 'shrub_03', 'grass_bermuda_01'], p=[.5, .3, .2]), x, 0, z, R.uniform(0, 6), R.uniform(.9, 1.7))
# ---------- segni a terra ----------
for q in (-1, 1): [gd('white', x * q, 9.05 * q + 11.2 * 0, .10, 0, 3.4) if False else gd('white', x * q, -9.6 * q, 3.2, PI / 2, .11) for x in (2.6, 8.6)]; gd('carico', 5.6 * q, -9.6 * q, 4.6, 0 if q > 0 else PI, .8); gd('arrow', 24.6 * q, -2.4 * q, .9, 0 if q > 0 else PI); gd('stop', 13.6 * q, 0, 2.6, PI / 2 * q); gd('hazard', 5.6 * q, -7.95 * q, 4.4, 0, .28)
for a in (('tyre', -8.5, -11.2, 2.2, .2, 6), ('tyre', 9.6, 12.2, 2.2, -.1, 6), ('tyre', -25.6, 2, 2.0, .05, 8), ('tyre', 25.4, -3, 2.0, .04, 8), ('tyre', 0, -18.8, 2.0, PI / 2, 9), ('tyre', -1, 18.6, 2.0, PI / 2, 9), ('oil1', -23.4, -2.3, 2.0), ('oil2', 10.6, -12.6, 1.8), ('oil1', 18.9, 1.6, 1.8), ('oil2', -17, 11.0, 2.1), ('dirt1', 3.4, -19.6, 2.6), ('dirt1', -3.4, 19.6, 2.6), ('crack1', -15.6, -11.6, 3.2), ('crack1', 9.4, -14.8, 3), ('crack1', 16.6, 11.2, 3.2), ('crack1', -9.4, 15.0, 3), ('n47', -17.4, -6.2, 2.4), ('num3', 17.6, -11.2, 1.0), ('num4', -17.6, 11.0, 1.0)): gd(a[0], a[1], a[2], a[3], a[4] if len(a) > 4 else R.uniform(0, 6), a[5] if len(a) > 5 else None)
[gd('drain', x, z, 1.4, 0, .26) for x, z in ((-7, -20.2), (7, -20.2), (-16, 9.4), (16, -9.8), (0, 20.2), (-13.2, 0.1), (13.0, -1.0))]; [P('water_manhole_cover', x, -.02, z, R.uniform(0, 6)) for x, z in ((-16.2, 3.4), (9.6, -19.2 + 9), (-2.2, 11.6))]
# ---------- sfondo ----------
def bld(x, z, w, h, d, mat, yaw=0, tint=1, win=True):
    with m.at(x, 0, z, yaw):
        m.box(mat, (0, 0, 0), (w, h, d), 0, tint, 'snewu', kind='vl', col=False, inset=2.6); m.box('conc', (0, h, 0), (w + .5, .5, d + .5), 0, .8, 'snewu', kind='vl', col=False)
        if win:
            for f in 'sn':
                s = 1 if f == 's' else -1
                for i in range(int(w // 4)):
                    for j in range(int(h // 4)): X = (-w / 2 + 2 + i * 4 + (w % 4) / 2) * s; m.rect('glass', (X - 1.2 * s, 1.4 + j * 4, s * (d / 2 + .03)), (s, 0, 0), (0, 1, 0), 2.4, 1.9, 1, kind='vl', xs=[0, 2.4], ys=[0, 1.9])
bld(-20, -34, 26, 14, 16, 'brick'); bld(12, -36, 30, 10, 18, 'corr', tint=.9); bld(42, -14, 16, 12, 24, 'brick', tint=.8); bld(44, 16, 18, 9, 26, 'corrold'); bld(-52, -22, 20, 11, 22, 'conc', tint=.8); bld(-50, 24, 22, 8, 18, 'corr', tint=.75); bld(24, 44, 34, 9, 14, 'brick', tint=.75); bld(-14, 46, 30, 12, 14, 'conc', tint=.7)
for x, z, h, r in ((4, -44, 34, 1.7), (10, -45, 30, 1.5), (52, -30, 38, 2.0)): m.cyl('brick', (x, 0, z), r * 1.35, h, 18, r, seg=8, caps=''); [m.cyl('paint', (x, h * k, z), r * (1.35 - .35 * k) + .06, 1.4, 18, tint=(.7, .7, .7) if i % 2 else (.5, .05, .04), caps='') for i, k in enumerate((.80, .85, .90, .95))]
for x, z in ((46, 38), (54, 38), (50, 45)): m.cyl('paint', (x, 0, z), 3.6, 11, 24, tint=(.62, .62, .6), seg=5); m.cyl('paint', (x, 11, z), 3.6, 1.6, 24, .3, tint=(.62, .62, .6))
cols = [BLU, RED, GRN, ORA, GRY, WHT, YEL, TEA, NAV]  # cataste di container oltre il muro sud
def far(x, y, z, yaw, t, L=CL):
    with m.at(x, y, z, yaw): m.box('paint', (0, 0, 0), (L, CH, CW), 0, t, 'u', kind='vl', col=False); [corrv(o, u, w, t) for o, u, w in (((-L / 2, 0, CW / 2), (1, 0, 0), L), ((L / 2, 0, -CW / 2), (-1, 0, 0), L), ((L / 2, 0, CW / 2), (0, 0, -1), CW), ((-L / 2, 0, -CW / 2), (0, 0, 1), CW))]
def corrv(o, u, w, t):
    o, u = A(o, float), A(u, float); n = np.cross(u, A([0, 1., 0])); k = max(4, int(w / .56)); P, N, UV, I = [], [], [], []
    for i in range(k):
        for (a, d0), (b, d1) in (((i, 0), (i + .5, .05)), ((i + .5, .05), (i + 1, 0))): e = n * ((b - a) * w / k) + u * (d1 - d0); e /= np.linalg.norm(e); q = len(P); P += [o + u * a * w / k - n * d0, o + u * b * w / k - n * d1, o + u * b * w / k - n * d1 + A([0, CH, 0]), o + u * a * w / k - n * d0 + A([0, CH, 0])]; N += [e] * 4; UV += [(a * .28, 0), (b * .28, 0), (b * .28, -1.3), (a * .28, -1.3)]; I += [q, q + 1, q + 2, q, q + 2, q + 3]
    m.add('paint', P, N, UV, I, t)
for i in range(9):
    for j in range(int(R.integers(2, 5))): far(-25.5 + i * 6.35, j * CH, 26.0 + R.uniform(-.2, .2), 0, cols[int(R.integers(len(cols)))])
for i in range(6):
    for j in range(int(R.integers(2, 5))): far(-24 + i * 9.4, j * CH, 31.0, 0, cols[int(R.integers(len(cols)))])
for i in range(4):
    for j in range(int(R.integers(1, 4))): far(-34.5 - i * 3.2, j * CH, 13 + i, PI / 2, cols[int(R.integers(len(cols)))])
def crane(x, z, yaw, h=30, t=(.62, .30, .03)):  # gru portuale in lontananza
    with m.at(x, 0, z, yaw):
        for sx in (-6, 6):
            for sz in (-5, 5): m.bar('paint', (sx, 0, sz), (sx, h, sz * .7), .9, None, t, seg=8)
            m.bar('paint', (sx, h * .45, -4.4), (sx, h * .45, 4.4), .7, None, t, seg=5)
        for sz in (-3.4, 3.4): m.bar('paint', (-6, h, sz), (6, h, sz), .9, None, t, seg=6); m.bar('paint', (-14, h, sz * .5), (30, h + 1.2, sz * .5), .8, 1.1, t, seg=8); m.bar('paint', (0, h + 12, sz * .3), (26, h + 1.5, sz * .5), .18, None, t, seg=9); m.bar('paint', (0, h + 12, sz * .3), (-13, h + .6, sz * .5), .18, None, t, seg=9); m.bar('paint', (0, h, sz * .6), (0, h + 12, sz * .3), .6, None, t, seg=6)
        m.box('paint', (14, h - 2.4, 0), (2.4, 2.4, 3), 0, (.7, .7, .7), 'snewud', kind='vl', col=False)
crane(-44, 58, .5); crane(-10, 66, .35, 33); m.meta.update(cranes=0)
[m.cable('dark', (-28, 9.2, z), (30, 10.2, z - 5), 1.6, .02, n=16) for z in (-20.8, -20.3)]
# ---------- oggetti interattivi, partenze ----------
for x, z in ((-16.0, -4.0), (16.0, 4.2), (-10.3, -11.3), (10.3, 11.4), (24.0, -18.7), (-24.0, 18.7), (1.9, -6.2), (-1.9, 5.6), (22.9, -7.6), (-23.0, 7.3)): i = m.ent('barrel', x, 0, z); m.ccol((x, .44, z), .29, .88, 'metal', 7, i)
m.ent('med', 0, 3.3, 0); m.ent('ammo', -2.9, .15, -14.4); m.ent('ammo', 2.9, .15, 14.4); m.ent('med', 25.6, 0, 0.2); m.ent('med', -25.9 + 1.2, 0, -.4 + .0) if False else None
for x, z, y in ((-25.5, -18.6, -2.4), (-25.6, 18.6, -.75), (25.5, 18.6, .75), (25.6, -18.9, 2.4), (-26.0, -8.0, -PI / 2), (26.0, 8.2 + 4.6, PI / 2), (-9.9, -19.8, PI), (10.6, 19.6, 0), (11.2, -18.9, PI), (-11.0, 19.0, 0), (-15.3, 5.6, -PI / 2), (15.2, -5.4, PI / 2)): m.spawn(x, 0, z, y)
# ---------- pozzanghere e materiali del suolo ----------
def splat(n=1024, ny=768):
    from scipy.ndimage import gaussian_filter as Gf
    x0, z0, w, h = -40, -30, 80, 60; r = np.random.default_rng(3); nz = lambda s: (lambda a: (a - a.mean()) / a.std())(Gf(r.standard_normal((ny, n)), s)); X, Z = np.meshgrid(x0 + (np.arange(n) + .5) / n * w, z0 + (np.arange(ny) + .5) / ny * h); mix = .5 + .22 * nz(34) + .13 * nz(9) - .10; patch = np.zeros_like(mix)
    for cx, cz, ww, hh in ((-19.5, 0, 9, 24), (5.6, -10.2, 6, 5), (-5.6, 10.2, 6, 5), (20.5, 0, 8, 13.5), (0, 0, 26, 18)): patch = np.maximum(patch, np.clip(np.minimum(ww / 2 - np.abs(X - cx), hh / 2 - np.abs(Z - cz)) * 5 + .5, 0, 1))
    mix = np.clip(mix * (1 - patch) + patch * (.92 + .06 * nz(6)), 0, 1); pud = .22 + .16 * nz(20) + .10 * nz(6)
    for cx, cz, rr, k in ((-9.5, -12.4, 2.6, .55), (-6, -19.6, 3.2, .6), (10.4, -11.0, 2.0, .5), (17.8, -9.6, 2.8, .6), (-16.4, 9.6, 3.0, .62), (1.0, 11.2, 2.4, .5), (9.4, 15.6, 2.6, .55), (-24.4, -11, 2.4, .5), (24.6, 1.6, 2.2, .5), (-13.3, 1.0, 2.2, .55), (13.4, -1.4, 2.0, .5), (3, 19.4, 3.0, .55), (-23.4, 3.4, 1.8, .5)): pud += k * np.exp(-(((X - cx) * 1.0) ** 2 + ((Z - cz) * 1.25) ** 2) / rr ** 2 * (1 + .25 * nz(5)))
    ins = (np.abs(X) < 11) & (np.abs(Z) < 7.5); pud[ins] = 0; m.splat = (np.dstack([mix, np.clip(pud, 0, 1), np.zeros_like(mix)]) * 255).astype(np.uint8); m.splatr = [x0, z0, 1 / w, 1 / h]
splat(); m.meta.update(navMax=.8, navTop=2.2, fog=dict(c=[.62, .66, .74], s=[1.5, 1.05, .62], p=[.0075, 0, .045, .80]), exp=1.0, grade=dict(contrast=.30, sat=1.08, lift=[-.004, .0, .010], gain=[1.03, 1.0, .965]), wind=.05, amb='industrial', indoor=[[-11, 0, -7.5, 11, 7, 7.5]]); m.envpos = [[0, 1.9, -9.6], [-6, 2.2, 0]]
log('geometria', sum(len(g['I']) for q in m.groups.values() for g in q), 'tri', len(m.charts), 'riquadri'); m.setup((236, 25), (5.4, 3.75, 2.15), 'industrial_sunset_02_puresky', 1.0, 14, ground=(.10, .10, .10))
if Q: m.bake(1024, (12, 8, 8), (16, 12), envs=m.envpos[:1] + m.envpos[1:])
else: m.bake(2048, (110, 64, 48), (160, 96), envs=m.envpos)
m.export()
