# Shotgun a pompa tattico modellato da zero e texturizzato con bake procedurale.
import sys, math; sys.path.insert(0, '/home/user/real-strike-1v1/tools/blender')
from bakelib import *
reset(); OUT = '/opt/build/wpn/'
steel = surface('steel', (0.030, 0.031, 0.034), 0.44, 1, (0.36, 0.35, 0.34), 0.85, bump=0.10, bump_scale=1400, scratch=0.10)
bolt = surface('bolt', (0.42, 0.41, 0.40), 0.27, 1, (0.6, 0.6, 0.6), 0.5, dirt=0.5, bump=0.05)
poly = surface('poly', (0.026, 0.026, 0.027), 0.62, 0, (0.11, 0.11, 0.11), 0.45, bump=0.55, bump_scale=1700, var=0.2)
rubber = surface('rubber', (0.012, 0.012, 0.012), 0.86, 0, bump=0.3)
brass = surface('brass', (0.62, 0.42, 0.14), 0.28, 1, (0.8, 0.6, 0.3), 0.4, bump=0.03)
red = surface('red', (0.46, 0.018, 0.012), 0.42, 0, bump=0.08)
# --- castello ---
rec = loft('rec', [(0.030, 0.052, 0.026, 0.044, 3.4), (0.038, 0.052, 0.033, 0.058, 4.2), (0.075, 0.0515, 0.0345, 0.0625, 4.4), (0.225, 0.0515, 0.0345, 0.0625, 4.4), (0.232, 0.052, 0.033, 0.060, 4.0)], steel, 36)
cut(rec, box('c', (0.017, 0.142, 0.060), (0.018, 0.082, 0.024), None, 0.004, 3)); cut(rec, box('c', (0, 0.150, 0.018), (0.024, 0.088, 0.02), None, 0.004, 3)); cut(rec, box('c', (0, 0.142, 0.056), (0.022, 0.12, 0.034), None, 0)); bevel(rec, 0.0008, 2, 45)
boltb = join([box('b', (0.0035, 0.142, 0.060), (0.021, 0.086, 0.023), bolt, 0.0025, 3), box('b2', (0.0135, 0.176, 0.060), (0.004, 0.012, 0.009), steel, 0.001)], 'bolt')
lifter = box('lift', (0, 0.150, 0.026), (0.017, 0.080, 0.003), bolt, 0.0008)
pins = [cyl('p', (-0.0182, y, z), (0.0182, y, z), 0.0034, steel, 16, bv=0.0006) for y, z in ((0.062, 0.034), (0.112, 0.030))]; safety = cyl('s', (-0.0135, 0.040, 0.013), (0.0135, 0.040, 0.013), 0.0042, steel, 16, bv=0.0006)
rail = [box('r', (0, 0.128, 0.0845), (0.0205, 0.150, 0.0045), steel, 0.0008)] + [box('t', (0, 0.058 + i * 0.0100, 0.0885), (0.0205, 0.0055, 0.0045), steel, 0.0009) for i in range(15)]
# gruppo scatto e ponticello
tg = box('tg', (0, 0.062, 0.018), (0.020, 0.085, 0.012), poly, 0.002, 3); pts = [(0.102, 0.014), (0.104, 0.000), (0.098, -0.014), (0.082, -0.022), (0.062, -0.0235), (0.044, -0.020), (0.032, -0.009), (0.026, 0.006), (0.024, 0.016)]
gv, gf = [], []
for i, (y, z) in enumerate(pts):
    a = V((pts[max(0, i - 1)])); b = V((pts[min(len(pts) - 1, i + 1)])); t = (b - a).normalized(); n = V((-t.y, t.x)); w = 0.0062
    for s, k in ((-w, -0.0016), (w, -0.0016), (w, 0.0016), (-w, 0.0016)): gv.append((s, y + n.x * k, z + n.y * k))
    if i: gf += [((i - 1) * 4 + j, (i - 1) * 4 + (j + 1) % 4, i * 4 + (j + 1) % 4, i * 4 + j) for j in range(4)]
guard = new('guard', gv, gf, poly); fixn(guard); m = guard.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 1; apply(guard)
trig = loft('trigger', [(0.060, 0.012, 0.006, 0.004), (0.0625, 0.004, 0.006, 0.0045), (0.066, -0.004, 0.0058, 0.005), (0.071, -0.011, 0.005, 0.004)], bolt, 12)
# --- canna, tubo caricatore ---
barrel = cyl('barrel', (0, 0.226, 0.0665), (0, 0.700, 0.0665), 0.0118, steel, 32, 0.0112, 0.0092); chamber = cyl('ch', (0, 0.224, 0.0665), (0, 0.290, 0.0665), 0.0148, steel, 32, 0.0122, bv=0.001)
tube = cyl('tube', (0, 0.226, 0.038), (0, 0.610, 0.038), 0.0122, steel, 32); capo = cyl('cap', (0, 0.606, 0.038), (0, 0.640, 0.038), 0.0148, steel, 32, 0.0138, bv=0.0015); knurl = [box('k', (0.0146 * math.cos(a), 0.620, 0.038 + 0.0146 * math.sin(a)), (0.0022, 0.018, 0.0022), steel, 0.0005) for a in [i * math.tau / 18 for i in range(18)]]
clamp = join([cyl('c1', (0, 0.585, 0.0665), (0, 0.603, 0.0665), 0.0152, steel, 28, bv=0.001), cyl('c2', (0, 0.585, 0.038), (0, 0.603, 0.038), 0.0155, steel, 28, bv=0.001), box('c3', (0, 0.594, 0.052), (0.011, 0.018, 0.022), steel, 0.001)], 'clamp')
fs = [box('fs', (0, 0.676, 0.0805), (0.0085, 0.030, 0.007), steel, 0.0015), box('fb', (0, 0.680, 0.0915), (0.0028, 0.011, 0.018), steel, 0.0006)]; rs = [box('ra', (-0.0085, 0.052, 0.0945), (0.0035, 0.011, 0.013), steel, 0.0008), box('rb', (0.0085, 0.052, 0.0945), (0.0035, 0.011, 0.013), steel, 0.0008), box('rc', (0, 0.052, 0.0895), (0.020, 0.012, 0.005), steel, 0.0008)]
# --- pompa scanalata ---
sec = [(0.318, 0.040, 0.034, 0.036, 2.6), (0.322, 0.040, 0.041, 0.044, 2.8)]; y = 0.332
for i in range(11): sec += [(y, 0.040, 0.0455, 0.0485, 2.9), (y + 0.0072, 0.040, 0.0455, 0.0485, 2.9), (y + 0.0090, 0.040, 0.0405, 0.0435, 2.9), (y + 0.0112, 0.040, 0.0405, 0.0435, 2.9)]; y += 0.0130
sec += [(y, 0.040, 0.0455, 0.0485, 2.9), (y + 0.012, 0.040, 0.044, 0.046, 2.8), (y + 0.016, 0.040, 0.034, 0.036, 2.6)]; fore = loft('fore', sec, poly, 32); bars = [box('ab', (s * 0.0135, 0.270, 0.043), (0.0028, 0.110, 0.0085), bolt, 0.0006) for s in (-1, 1)]; pump = join([fore] + bars, 'pump')
# --- calcio con impugnatura a pistola ---
grip = loft('grip', [(0.036, 0.030, 0.028, 0.046, 2.7), (0.020, 0.022, 0.031, 0.056, 2.6), (0.004, 0.010, 0.032, 0.062, 2.5), (-0.010, -0.004, 0.032, 0.060, 2.5)], poly, 28)
g2 = []; 
for k in range(9):
    t = k / 8; g2.append((0.016 - 0.050 * t, 0.012 - 0.098 * t, 0.0305 + 0.0035 * math.sin(t * math.pi), 0.050 - 0.004 * math.sin(t * 3.4)))
gv, gf = [], []; seg = 28
for k, (yc, zc, w, d) in enumerate(g2):
    for t in range(seg): a = t * math.tau / seg; c, s = math.cos(a), math.sin(a); lx = w / 2 * math.copysign(abs(c) ** 0.8, c); ly = d / 2 * math.copysign(abs(s) ** 0.8, s); gv.append((lx, yc + ly * 0.89, zc + ly * 0.45))
    if k: gf += [((k - 1) * seg + i, (k - 1) * seg + (i + 1) % seg, k * seg + (i + 1) % seg, k * seg + i) for i in range(seg)]
gf += [tuple(range(seg)), tuple(reversed(range(8 * seg, 9 * seg)))]; pg = new('pg', gv, gf, poly); fixn(pg); bevel(pg, 0.002, 2, 60)
stock = loft('stock', [(0.020, 0.036, 0.030, 0.040, 2.8), (-0.030, 0.040, 0.031, 0.042, 2.8), (-0.075, 0.038, 0.033, 0.050, 2.9), (-0.130, 0.026, 0.036, 0.076, 3.0), (-0.200, 0.010, 0.039, 0.110, 3.1), (-0.262, -0.002, 0.040, 0.132, 3.2)], poly, 32); pad = loft('pad', [(-0.262, -0.002, 0.0405, 0.133, 3.2), (-0.284, -0.004, 0.041, 0.135, 3.2), (-0.290, -0.004, 0.037, 0.128, 3.0)], rubber, 32)
sl = box('swl', (0, -0.205, -0.050), (0.012, 0.026, 0.012), steel, 0.002)
# porta-cartucce laterale (6 colpi) sul lato sinistro
hold = box('hold', (-0.0205, 0.135, 0.052), (0.0045, 0.135, 0.040), poly, 0.0012); shells = []
for i in range(6): 
    yy = 0.080 + i * 0.0225; shells += [cyl('sh', (-0.0325, yy, 0.040), (-0.0325, yy, 0.092), 0.0098, red, 20, bv=0.0012), cyl('sb', (-0.0325, yy, 0.022), (-0.0325, yy, 0.041), 0.0101, brass, 20, bv=0.0010), cyl('sr', (-0.0325, yy, 0.0205), (-0.0325, yy, 0.0225), 0.0112, brass, 20), box('lp', (-0.0325, yy, 0.056), (0.0225, 0.0212, 0.020), poly, 0.004, 3)]
shell = join([cyl('s1', (0, -0.012, 0), (0, 0.040, 0), 0.0098, red, 20, bv=0.0012), cyl('s2', (0, -0.030, 0), (0, -0.011, 0), 0.0101, brass, 20, bv=0.001), cyl('s3', (0, -0.0315, 0), (0, -0.0295, 0), 0.0112, brass, 20)], 'shell')
body = join([rec, lifter, safety, tg, guard, barrel, chamber, tube, capo, clamp, grip, pg, stock, pad, sl, hold] + pins + rail + knurl + fs + rs + shells, 'body')
P = [body, boltb, pump, trig, shell]
for o in P: smooth(o, 38)
unwrap(P, 0.006); print('TRIS', {o.name: tris(o) for o in P})
shell.location = (0, 0, -0.4)  # lontano durante l'AO
bake(P, 'm870', 2048 if '-hi' in sys.argv else 1024, OUT + 'tex', samples=3, ao_samples=24); shell.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT + 'm870.blend')
