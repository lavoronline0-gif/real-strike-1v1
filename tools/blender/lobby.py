# Ambiente del menu: hangar operativo al tramonto, portone aperto alle spalle del soldato.
from mapkit import *
Q = 'q' in sys.argv[1:]; m = Map('lobby', 'Hangar', [-9, -11, 9, 7], 5); m.dec = json.load(open('/opt/build/maps/industrial_dec.json')); R = m.rng; PI = math.pi; P = m.prop
m.mat('asph', 'tex/t_asphalt', 3.0, (.085, .085, .09), 'asphalt', macro=[.045, .5]); m.mat('floor', 'tex/t_floorin', 3.0, (.25, .24, .23), macro=[.07, .4], rough=.62); m.mat('conc', 'tex/t_concwall', 3.0, (.33, .32, .29), macro=[.05, .35]); m.mat('concd', 'tex/t_concdirt', 3.0, (.24, .23, .21), macro=[.05, .35])
m.mat('corr', 'tex/t_corr', 2.6, (.33, .37, .39), 'metal', macro=[.06, .3]); m.mat('corrold', 'tex/t_corrold', 2.4, (.36, .36, .36), 'metal', macro=[.06, .3]); m.mat('paint', 'tex/t_paint', 2.0, (.62, .61, .60), 'metal'); m.mat('rust', 'tex/t_rust', 2.0, (.24, .15, .11), 'metal'); m.mat('grate', 'tex/t_grate', 1.6, (.17, .17, .15), 'metal'); m.mat('planks', 'tex/t_planks', 2.0, (.20, .19, .17), 'wood'); m.mat('wood', 'tex/t_wood', 2.0, (.33, .24, .15), 'wood')
m.mat('glass', None, 1.0, (.03, .035, .04), 'glass', tint=[.028, .035, .04], rough=.12); m.mat('fence', 'tex/t_fence', .56, (.4, .4, .4), 'metal', atest=.35, blend=1, double=1, trans=.72); m.mat('dark', None, 1.0, (.03, .03, .03), 'rubber', tint=[.03, .03, .032], rough=1.5); m.mat('decals', 'maps/industrial/decals', 1.0, (.3, .3, .3), decal=1, tint=[.70, .69, .66]); m.mat('lampon', None, 1.0, (.8, .7, .5), 'glass', tint=[1, 1, 1], emit=7, rough=1.0)
BLU, RED, GRN, ORA, GRY, WHT, YEL, TEA, NAV, OLV = (.030, .105, .25), (.30, .045, .032), (.045, .16, .10), (.62, .185, .028), (.30, .32, .33), (.60, .60, .57), (.62, .38, .045), (.03, .19, .20), (.035, .055, .11), (.085, .095, .055); steel = (.10, .12, .13)
X0, X1, Z0, Z1, HE, HR = -9, 9, -9, 7, 6.9, 8.6; DR = (-1.6, 7.2, 6.3)  # portone: x0, x1, altezza
F = m.rect('floor', (X0, 0, Z1), (1, 0, 0), (0, 0, -1), 18, 16, 1, d=1.3); fd = lambda n, x, z, w, rot=0, h=None, **k: m.decal(n, F, x - X0, Z1 - z, w, h, rot=rot, **k)
O = m.rect('asph', (-45, -.03, Z0), (1, 0, 0), (0, 0, -1), 90, 60, 1, d=.2, xs=np.linspace(0, 90, 13), ys=np.linspace(0, 60, 9))
# pareti
rb = m.wall((X1, Z0), (X0, Z0), 0, HE, .3, 'corr', 'concd', [(X1 - DR[1], 0, X1 - DR[0], DR[2])], ys=[1.3], cap=False, tb=(.9, .92, .95)); m.wall((X1, Z0 + .17), (X0, Z0 + .17), 1.35, HE, .02, 'corr', 'corr', [(X1 - DR[1], 0, X1 - DR[0], DR[2] - 1.35)], tint=(.72, .80, .84), cap=True, ends=False, col=False)
wl = m.wall((X0, Z0), (X0, Z1), 0, HE, .3, 'concd', 'corr', [(3 + i * 4.2, 4.0, 5.6 + i * 4.2, 5.6) for i in range(3)], ys=[1.35], cap=False, tint=(.95, .97, 1)); wr = m.wall((X1, Z1), (X1, Z0), 0, HE, .3, 'concd', 'corr', (), ys=[1.35], cap=False); m.wall((X0, Z1), (X1, Z1), 0, HE + 2, .3, 'concd', 'corr', (), cap=False)
for i in range(3):
    with m.at(X0, 0, Z0 + 3 + i * 4.2 + 1.3, PI / 2): winbars(m, -1.3, 4.0, 2.6, 1.6, 5, 3)
for s, mm in ((-1, wl), (1, wr)): m.rect('corr', (X0 + .17, 1.35, Z1) if s < 0 else (X1 - .17, 1.35, Z0), (0, 0, -1) if s < 0 else (0, 0, 1), (0, 1, 0), 16, HE - 1.35, (.72, .80, .84), holes=[(Z1 - (Z0 + 5.6 + i * 4.2), 4.0 - 1.35, Z1 - (Z0 + 3 + i * 4.2), 5.6 - 1.35) for i in range(3)] if s < 0 else (), d=.7) if s > 0 else m.rect('corr', (X0 + .17, 1.35, Z1), (0, 0, -1), (0, 1, 0), 16, HE - 1.35, (.72, .80, .84), holes=[(Z1 - (Z0 + 5.6 + i * 4.2), 2.65, Z1 - (Z0 + 3 + i * 4.2), 4.25) for i in range(3)], d=.7)
# tetto con lucernari, capriate, colonne
sl = math.hypot(9.4, HR - HE); H = [(3.0, 2.8, 5.2, 6.4), (8.0, 2.8, 10.2, 6.4), (13.0, 2.8, 15.2, 6.4)]
for s in (1, -1):
    u, v = (0, 0, -float(s)), (-s * 9.4 / sl, (HR - HE) / sl, 0); o = A([9.4 * s, HE, Z1 if s > 0 else Z0]); h2 = H if s > 0 else [(16 - h[2], h[1], 16 - h[0], h[3]) for h in H]; n = np.cross(A(u), A(v)); m.rect('corrold', o + n * .08, u, v, 16, sl, .9, holes=h2, d=.3); m.rect('corr', o + A(u) * 16, tuple(-A(u)), v, 16, sl, (.62, .68, .72), holes=[(16 - h[2], h[1], 16 - h[0], h[3]) for h in h2], d=.6, ys=[2, 4, 6])
    for h in h2: [m.bar('paint', o + A(u) * f + A(v) * h[1], o + A(u) * f + A(v) * h[3], .06, .12, steel, up=n, ends=False) for f in (h[0], (h[0] + h[2]) / 2, h[2])]; [m.bar('paint', o + A(u) * h[0] + A(v) * f, o + A(u) * h[2] + A(v) * f, .05, .10, steel, up=n, ends=False) for f in np.linspace(h[1], h[3], 4)]
for z in (-8.6, -4.8, -1.0, 2.8, 6.6):
    for s in (-1, 1): m.bar('paint', (8.72 * s, 0, z), (8.72 * s, HE, z), .26, .30, steel, up=(1, 0, 0), I=True, ends=False); m.box('conc', (8.72 * s, 0, z), (.44, .25, .44), 0, .8, col=False, kind='vl'); m.bar('paint', (8.6 * s, HE - .1, z), (0, HR - .35, z), .12, .16, steel, ends=False)
    m.bar('paint', (-8.7, HE - .2, z), (8.7, HE - .2, z), .14, .20, steel, I=True, ends=False); f = lambda x: HE - .1 + (HR - HE - .25) * (1 - abs(x) / 8.7)
    for x in (-6, -3, 0, 3, 6): m.bar('paint', (x, HE - .15, z), (x, f(x), z), .06, None, steel, ends=False)
    for a, b in ((-6, -3), (-3, 0), (6, 3), (3, 0)): m.bar('paint', (x := b, HE - .15, z), (a, f(a), z), .05, None, steel, ends=False)
for x in (-7.2, -4.6, -2, 2, 4.6, 7.2): m.bar('paint', (x, HE + (HR - HE) * (1 - abs(x) / 9.4) - .1, Z0), (x, HE + (HR - HE) * (1 - abs(x) / 9.4) - .1, Z1), .06, .12, steel, seg=3)
for s in (-1, 1): m.bar('paint', (8.3 * s, 5.7, Z0 + .3), (8.3 * s, 5.7, Z1 - .3), .2, .34, YEL, I=True)
m.bar('paint', (-8.3, 6.05, -5.6), (8.3, 6.05, -5.6), .3, .5, YEL, seg=2); m.bar('paint', (-8.3, 6.05, -6.5), (8.3, 6.05, -6.5), .3, .5, YEL, seg=2); m.box('paint', (-3.4, 6.2, -6.05), (1.1, .5, 1.3), 0, (.35, .36, .37), 'snewud', col=False, kind='vl'); [m.tube('dark', [(-3.4 + a, 6.2, -6.05), (-3.4 + a, 4.3, -6.05)], .014, 4) for a in (-.12, .12)]; m.box('paint', (-3.4, 4.0, -6.05), (.34, .34, .2), 0, YEL, 'snewud', col=False, kind='vl')
# portone scorrevole
for x, sgn in ((DR[0] - 1.7, 1), (DR[1] + .9, 1)): m.box('corrold', (x, .05, Z0 + .34), (3.3, DR[2] + .15, .09), 0, (.55, .60, .62), 'snew', d=.7, col=False); [m.bar('paint', (x + q, .05, Z0 + .40), (x + q, DR[2] + .15, Z0 + .40), .08, .05, (.62, .42, .05)) for q in (-1.6, 1.6)]; [m.bar('paint', (x - 1.6, y, Z0 + .40), (x + 1.6, y, Z0 + .40), .05, .09, (.62, .42, .05)) for y in (.1, 2.2, 4.3, DR[2] + .1)]
m.bar('paint', (X0 + .3, DR[2] + .28, Z0 + .34), (X1 - .3, DR[2] + .28, Z0 + .34), .16, .2, steel); [m.bar('paint', (x, 0, Z0), (x, DR[2], Z0), .34, .2, (.62, .42, .05), up=(0, 0, 1), ends=False) for x in DR[:2]]; m.bar('paint', (DR[0], DR[2], Z0), (DR[1], DR[2], Z0), .34, .24, (.62, .42, .05)); m.box('rust', ((DR[0] + DR[1]) / 2, .0, Z0 + .34), (DR[1] - DR[0], .015, .16), 0, .7, 'u', col=False, kind='vl')
# arredo: sinistra
container(m, -6.6, 0, -6.2, .0, NAV, 'logo2', 2, L=4.4, lt=.8); container(m, -6.75, CH, -6.25, .03, OLV, 'logo5', 1, L=4.4, lt=.8)
rack(m, -7.9, -1.2, PI / 2, 2, H=3.6, levels=(0, 1.5, 2.95), c1=(.06, .09, .11), c2=(.62, .30, .03)); P('metal_tool_chest', -7.9, 0, 2.6, PI / 2, col='box'); P('metal_office_desk', -7.8, 0, 4.4, PI / 2, col='box'); P('vintage_radio_transceiver', -7.8, .79, 4.3, PI / 2)
P('wooden_military_crate', -3.9, 0, -4.1, .35); P('wooden_military_crate', -3.86, .43 if False else .42, -4.12, .22); P('old_military_crate', -5.1, 0, -3.4, -.3); P('ammo_box', -5.0, .60 if False else .45, -3.4, .4); P('ammo_box', -3.4, 0, -3.2, 1.1); P('plastic_crate_01', -5.6, 0, -2.2, .2)
load(m, -3.0, 0, -6.6, .12, 0); load(m, -5.6, 0, 1.0, PI / 2 + .1, 5); P('portable_generator', -4.4, 0, -1.9, .7, 1.1); P('metal_jerrycan_green', -3.7, 0, -2.3, .5); P('metal_jerrycan_green', -3.5, 0, -2.05, 1.9)
P('flood_lights', -2.45, 0, -7.6, PI * .86); 
# arredo: destra
c = P('covered_car', 5.6, 0, -4.4, -.35); container(m, 7.6, 0, .6, PI / 2, ORA, 'logo3', 0, L=5.0, lt=.7); P('old_military_compressor', 4.7, 0, -.7, .5); P('Barrel_02', 6.0, 0, 3.7, 1); P('barrel_03', 5.6, 0, 4.2, 2); P('old_tyre', 3.9, 0, -2.2, 0, pitch=PI / 2); P('old_tyre', 3.95, .19, -2.18, 1, pitch=PI / 2); P('tool_cart', 3.6, 0, -6.4, .4); P('hand_truck', 8.2, 0, -5.8, -PI / 2 + .1); P('korean_fire_extinguisher_01', 8.7, .5, -2.2, -PI / 2); P('power_box_01', -8.78, 1.3, 5.6, PI / 2)
P('concrete_road_barrier_02', 1.0, 0, -11.2, .05); P('concrete_road_barrier_02', 4.6, 0, -11.6, -.08)
for q in (-1, 1): fd('yellow', 2.8 + q * 3.9, -1.0, 15.0, PI / 2, .10)
fd('hazard', 2.8, -8.2, 8.6, 0, .4); fd('oil1', 3.1, -2.6, 1.7); fd('oil2', -1.4, .8, 1.2, 1); fd('tyre', 2.6, -4.5, 2.0, .06, 8); fd('crack1', .8, 1.8, 2.2); fd('zona', 2.8, -5.8, 2.6)
m.decal('n47', wl[0], 2.4 + .4, 2.6, 2.0, off=.03) if False else None
# lampade: fredde all'interno, calde ai lati
for x, z in ((-5.2, -3.0), (-5.2, 2.6), (2.0, 3.6), (6.4, -2.6)): P('hanging_industrial_lamp', x, 4.35, z, ctr=True); m.cyl('lampon', (x, 4.40, z), .13, .06, 12, caps='ud'); m.lamp(x, 4.32, z, 130, (.86, .93, 1), .35, glow=.55)
for x, z, y, w in ((-7.0, -.9, 3.9, 60), (-1.7, 5.9, 3.4, 150), (2.2, 6.2, 3.4, 90)): m.lamp(x, y, z, w, (.62, .80, 1), 1.0, glow=0)
for z in (-6.0, -.8): m.box('lampon', (-8.45, 3.7, z), (.09, .05, 1.5), 0, (.72, .92, 1.0), 'dsnew', col=False, kind='vl')
with m.at(-3.9, 0, -6.0): pass
# esterno
[container(m, x, y, z, yw, c_, lg, 1, d=.35) for x, y, z, yw, c_, lg in ((-4, 0, -30, .1, RED, 'logo5'), (3.2, 0, -32, 0, TEA, 'logo2'), (3.0, CH, -32, .04, GRY, 'logo4'), (10.0, 0, -31, -.05, YEL, 'logo6'), (16.8, 0, -29.5, 0, BLU, 'logo1'), (16.6, CH, -29.5, .03, ORA, 'logo3'), (-11.0, 0, -29, .0, GRN, 'logo5'))]
fence(m, (-40, 0, -36), (40, 0, -36), 2.8, col=False, post=4)
for x, z, w, h, d, mt in ((-26, -52, 26, 9, 14, 'conc'), (4, -60, 30, 7, 16, 'corr'), (34, -50, 24, 10, 16, 'concd')): m.box(mt, (x, 0, z), (w, h, d), 0, .8, 'snewu', kind='vl', col=False, inset=2.6)
def crane(x, z, yaw, h=30, t=(.30, .20, .10)):
    with m.at(x, 0, z, yaw):
        for sx in (-6, 6):
            for sz in (-5, 5): m.bar('paint', (sx, 0, sz), (sx, h, sz * .7), .9, None, t, seg=8)
            m.bar('paint', (sx, h * .45, -4.4), (sx, h * .45, 4.4), .7, None, t, seg=5)
        for sz in (-3.4, 3.4): m.bar('paint', (-6, h, sz), (6, h, sz), .9, None, t, seg=6); m.bar('paint', (-14, h, sz * .5), (30, h + 1.2, sz * .5), .8, 1.1, t, seg=8); m.bar('paint', (0, h + 12, sz * .3), (26, h + 1.5, sz * .5), .18, None, t, seg=9); m.bar('paint', (0, h + 12, sz * .3), (-13, h + .6, sz * .5), .18, None, t, seg=9); m.bar('paint', (0, h, sz * .7), (0, h + 12.4, sz * .3), .6, None, t, seg=6)
crane(-8, -92, .5); crane(28, -100, -.5, 33)
for x, z in ((-2.6, -16), (9.5, -16)): m.bar('paint', (x, 0, z), (x, 8.5, z), .16, None, (.22, .23, .24), seg=3); m.box('paint', (x, 8.4, z), (.9, .28, .2), 0, (.2, .2, .2), 'snewud', col=False, kind='vl')
m.shafts.append(dict(q=[[DR[0], .3, Z0], [DR[1], .3, Z0], [DR[1], DR[2], Z0], [DR[0], DR[2], Z0]], k=.0))
for z in (-7.2, -2.2, 2.8): m.shafts.append(dict(q=[[3.2, 8.0, z], [6.6, 7.4, z], [6.6, 7.4, z - 2.2], [3.2, 8.0, z - 2.2]], k=.35))
m.meta.update(navMax=.8, navTop=2.2, fog=dict(c=[.40, .46, .56], s=[2.2, 1.45, .78], p=[.0095, 0, .03, .50]), exp=1.0, grade=dict(contrast=.34, sat=1.06, lift=[-.006, .0, .012], gain=[1.03, 1.0, .97]), wind=.0, amb='industrial', indoor=[[-9, 0, -9, 9, 9, 7]], shaftK=.03)
log('geometria', sum(len(g['I']) for q in m.groups.values() for g in q), 'tri', len(m.charts), 'riquadri'); m.setup((26, 21), (6.6, 4.3, 2.3), 'industrial_sunset_02_puresky', 1.0, 14, ground=(.10, .10, .10)); pr = (1.5, (.5, 1.2, 2.2))

if Q: m.bake(1024, (16, 12, 10), (24, 16), pr, envs=[[0, 1.6, .6]])
else: m.bake(1024 if False else 2048, (128, 80, 48), (160, 96), pr, envs=[[0, 1.6, .6]])
m.export()
