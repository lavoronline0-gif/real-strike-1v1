# Colonna sonora del gioco: registrazioni reali (CC0) stratificate con colpi sub, code riverberate ed effetti sintetizzati → un solo file con indice.
import numpy as np, subprocess, json, glob, os, sys
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
SR = 44100; M = '/opt/assets-src/m/'; F = '/opt/assets-src/snd/fire/'; OUT = '/home/user/real-strike-1v1/client/static/audio/'; rng = np.random.default_rng(11); T = {}
def load(p):
    if not os.path.isabs(p): p = M + p
    p = (glob.glob(p) or glob.glob(os.path.dirname(p) + '/**/' + os.path.basename(p), recursive=True) or [p])[0]; r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout; a = np.frombuffer(r, np.float32).astype(np.float64).copy(); assert len(a), p; return a
_c = {}
def src(p): _c.setdefault(p, None); _c[p] = load(p) if _c[p] is None else _c[p]; return _c[p]
def flt(a, lo=None, hi=None, o=2):
    if lo: a = sosfilt(butter(o, lo / (SR / 2), 'high', output='sos'), a)
    if hi: a = sosfilt(butter(o, min(hi, SR * .49) / (SR / 2), 'low', output='sos'), a)
    return a
def fade(a, i=.002, o=.03): a = a.copy(); n = max(1, int(i * SR)); a[:n] *= np.linspace(0, 1, n)[:len(a[:n])]; n = min(len(a), int(o * SR)); a[-n:] *= np.linspace(1, 0, n) ** 1.5; return a
def pitch(a, k): return a if abs(k - 1) < 1e-3 else np.interp(np.arange(0, len(a) - 1, k), np.arange(len(a)), a)
def cut(p, t, d, k=1, lo=None, hi=None, o=.04, pre=.004): a = src(p); i = max(0, int((t - pre) * SR)); return fade(flt(pitch(a[i:i + int(d * k * SR)], k), lo, hi), .001, o)
def nrm(a, pk=.9): return a / (np.abs(a).max() + 1e-9) * pk
def rms(a, w=.06): n = int(w * SR); c = np.cumsum(np.concatenate([[0.], a * a])); e = (c[n:] - c[:-n]) / n if len(a) > n else np.array([np.mean(a * a)]); return np.sqrt(e.max())
def lvl(a, r, pk=.97): a = a * (r / (rms(a) + 1e-9)); m = np.abs(a).max(); return np.tanh(a / pk * 1.0) * pk if m > pk else a
def mix(*L):
    n = max(int(t * SR) + len(a) for a, t, g in L); o = np.zeros(n)
    for a, t, g in L: i = int(t * SR); o[i:i + len(a)] += a * g
    return o
def noise(d): return rng.standard_normal(int(d * SR))
def env(d, a=.002, k=6.): t = np.arange(int(d * SR)) / SR; return np.minimum(t / a, 1) * np.exp(-t * k)
def tone(f, d, k=8., a=.002, h=(1.,)): t = np.arange(int(d * SR)) / SR; f = np.broadcast_to(f, t.shape) if np.ndim(f) else np.full_like(t, f); ph = 2 * np.pi * np.cumsum(f) / SR; return sum(g * np.sin(ph * (i + 1)) for i, g in enumerate(h)) * np.minimum(t / a, 1) * np.exp(-t * k)
def sweep(f0, f1, d, k=20): t = np.arange(int(d * SR)) / SR; return f1 + (f0 - f1) * np.exp(-t * k)
def ir(d=1.3, hi=3800, echo=((.09, .35), (.17, .28), (.29, .20), (.43, .13))): # coda all'aperto tra edifici
    n = noise(d) * np.exp(-np.arange(int(d * SR)) / SR * 6.9 / d * .85); a = flt(n, 120, hi); t = np.arange(len(a)) / SR; b = flt(n, 90, 900); a = a * np.exp(-t * 3) + b * .9 * (1 - np.exp(-t * 6)); a[:int(.012 * SR)] *= .2
    for dt, g in echo: i = int(dt * SR); m = min(1200, len(a) - i); a[i:i + m] += flt(noise(m / SR + .001)[:m], 200, 3000) * np.exp(-np.arange(m) / 260) * g * 6
    return a / np.sqrt((a * a).sum())
IRS = ir(); IRL = ir(2.2, 2600, ((.14, .4), (.31, .34), (.55, .25), (.83, .16)))
def shots(name, n):  # gli spari più netti di una registrazione
    a = src(F + name + '.wav'); w = 220; e = np.abs(a[:len(a) // w * w]).reshape(-1, w).max(1); th = e.max() * .55; r = []; last = -99999
    for i, v in enumerate(e):
        if v > th and i * w - last > .45 * SR: r.append(i * w + int(np.argmax(np.abs(a[i * w:i * w + w]) > th * .6))); last = i * w
    return [r[i % len(r)] for i in range(n)]
def gun(name, body=.42, k=1., sub=(150, 46, .16, .9), crack=1., sat=2.4, tail=.30, big=False, lo=55, mech=None):
    out = []; a = src(F + name + '.wav')
    for j, i in enumerate(shots(name, 2)):
        kk = k * (1 + (j - .5) * .025); s = pitch(a[max(0, i - 60):i + int(body * kk * SR) + 60], kk); s = nrm(flt(s, lo)); s = s * np.exp(-np.maximum(0, np.arange(len(s)) / SR - .05) * 5.5); f0, f1, d, g = sub; b = tone(sweep(f0, f1, d * 2.6, 26), d * 2.6, 1 / d * 1.9, .0015); cr = flt(noise(.03), 1800) * np.exp(-np.arange(int(.03 * SR)) / SR * 190) * .35 * crack
        x = mix((np.tanh(s * sat) / np.tanh(sat), 0, 1.), (b, .001, g), (cr, 0, 1.)); w = fftconvolve(flt(x, 70, 5200), IRL if big else IRS); t = w / (np.abs(w).max() + 1e-9); y = mix((x, 0, 1.), (t * tail * 1.6, .006, 1.)); y = np.tanh(y * 1.25)
        if mech is not None: y = mix((y, 0, 1.), (mech, .045, .16))
        out.append(fade(y[:int((1.5 if big else 1.05) * SR)], .0004, .35))
    return out
def put(k, a, r=None, pk=.97): a = lvl(a, r, pk) if r else nrm(a, pk); T.setdefault(k, []).append(a)
click = lambda t, d=.12, **k: cut('equipment-clicks-iii/equipment_clicks3.wav', t, d, **k); E1 = 'equipment-click/equipmentclick.wav'; E2 = 'equipment-clicks-ii/equipmentclicks.wav'; E3 = 'equipment-clicks-iii/equipment_clicks3.wav'; RL = 'gun-reload-sounds/assaultriflereload1_0.wav'; RG = 'gun-reload-sounds/gunreload1.wav'; HG = 'handgun-reload-sound-effect/reload.wav'; X = '100-cc0-metal-and-wood-sfx/'; Y = '75-cc0-breaking-falling-hit-sfx/'
mech = nrm(cut(E1, 1.1, .12, 1.2, 600))
G = dict(m4a1=('AR-15__D_24P', .40, 1.0, (165, 52, .11, .75), 1.0, 2.6, .26), ak47=('AK-47__C_31P', .46, .94, (140, 44, .15, 1.0), .9, 3.0, .30), sr762=('Tikka__W_24P', .75, .90, (120, 34, .28, 1.2), 1.2, 3.0, .60), ksr29=('Savage_10_.300_Blackout__T_17P', .55, .92, (130, 40, .20, 1.05), 1.1, 2.8, .42), m870=('Mossberg__N_26P', .60, .88, (115, 36, .26, 1.3), .7, 3.2, .42), p9=('Walther_PPQ__X_31P', .32, 1.05, (190, 62, .08, .60), 1.0, 2.2, .20), m1911=('1911__A_34P', .36, .93, (165, 50, .12, .85), .9, 2.5, .24))
for w, a in G.items():
    for y in gun(*a, big=w in ('ksr29', 'sr762'), mech=mech if w not in ('sr762', 'm870') else None): put(w, y, .46 if w[0] != 'p' else .40)
for k, w, hi, L in (('far_r', 'ak47', 900, IRL), ('far_s', 'sr762', 700, IRL), ('far_p', 'p9', 1100, IRS)): y = flt(fftconvolve(T[w][0][:int(.3 * SR)], L), 60, hi); put(k, fade(mix((y / np.abs(y).max(), 0, 1.), (flt(T[w][0], 80, 1300) * .8, 0, 1.))[:int(1.7 * SR)], .001, .8), .30)
# esplosioni
for j in range(2): e = load('explosion-0/explosion.wav'); d = load('mechanical-explosion/mechanical_explosion.wav'); q = load('muffled-distant-explosion/*.wav'); y = mix((nrm(pitch(e, .82 + j * .06)), 0, .9), (nrm(pitch(d, .78)), .01, .6), (tone(sweep(110, 26, 1.1, 9), 1.1, 3.2, .002), 0, 1.15), (nrm(q[:int(2.2 * SR)]), .03, .55)); y = mix((np.tanh(y * 1.9), 0, 1.), (nrm(fftconvolve(flt(y[:int(.5 * SR)], 60, 3000), IRL)), .02, .5)); [None for _ in ()]; put('boom', fade(np.tanh(y * 1.2)[:int(2.5 * SR)], .0005, 1.1), .50)
put('boomfar', fade(flt(load('explosion-somewhere-far/*.mp3'), 40, 1400)[:int(2.6 * SR)], .002, .9), .30)
# meccanica delle armi
put('magout', cut(RL, .25, .34, 1.0, 180), .16); put('magin', mix((cut(RL, 1.04, .15, 1, 120), 0, 1.), (cut(RL, 1.2, .30, 1, 120), .13, .9)), .22); put('bolt', mix((cut(RG, 1.29, .28, 1.05, 200), .09, 1.), (cut(E1, 2.27, .1, 1, 300), 0, .5)), .22); put('pmagout', cut(HG, .6, .24, 1.05, 260), .13); put('pmagin', cut('gun-reload-sound-effects/clipload1.wav', .08, .18, 1, 150), .20); put('pslide', mix((cut(HG, 1.04, .16, 1, 250), 0, 1.), (cut(HG, 1.19, .3, 1, 200), .11, 1.)), .20)
put('pumpb', cut('shotgun-reload-sound-effects/Rack.mp3', .64, .18, 1, 120), .24); put('pumpf', cut('shotgun-reload-sound-effects/Rack.mp3', .83, .28, 1, 120), .24)
for t in (.68, 1.15): put('shell', cut('shotgun-reload-sound-effects/Subsequent Shells.mp3', t, .26, 1, 160), .17)
put('shell', cut('shotgun-reload-sound-effects/First Shell.mp3', .49, .28, 1, 160), .17); put('boltup', mix((cut(E1, 2.56, .16, .92, 200), 0, 1.), (cut(RG, 1.29, .2, .92, 250), .14, .8)), .20); put('boltdn', mix((cut(RG, 1.29, .16, .85, 200), 0, .9), (cut(E1, 1.1, .2, .85, 160), .13, 1.)), .22)
put('dry', cut('gun-reload-lock-or-click-sound/*.mp3', .02, .14, 1.15, 500), .13); put('adsin', flt(noise(.16), 900, 4200) * np.sin(np.linspace(0, np.pi, int(.16 * SR))) ** 2 * .5 + np.pad(cut(E3, 3.73, .10, 1.2, 700) * .5, (0, 99999))[:int(.16 * SR)], .045); put('swap', mix((flt(noise(.30), 500, 3600) * np.sin(np.linspace(0, np.pi, int(.30 * SR))) ** 2 * .10, 0, 1.), (cut(E3, .88, .14, 1, 250), .16, .8), (cut(E2, 2.07, .14, 1, 250), .30, .7)), .11)
put('pin', mix((cut('metal-impact-sounds/clink2.wav', .04, .2, 1.25, 1500), 0, 1.), (cut(X + 'metal_spring_01.ogg', .0, .3, 1.3, 1200), .05, .7)), .14); put('toss', flt(noise(.28), 300, 2600) * np.sin(np.linspace(0, np.pi, int(.28 * SR))) ** 2, .07)
for k in (1., 1.18): put('nbounce', mix((cut('metal-impact-sounds/thud3.wav', .01, .25, 1.35 * k, 200), 0, 1.), (cut('metal-impact-sounds/clink3.wav', .02, .2, .8 * k, 900), 0, .4)), .22)
for f, k in (('clink1_0', 1.25), ('clink2', 1.1), ('clink3', 1.2)): put('casing', cut(f'metal-impact-sounds/{f}.wav', .03, .22, k, 2200), .07)
put('hull', cut('metal-impact-sounds/thud3.wav', .01, .14, 1.9, 500), .07); put('hull', cut('metal-impact-sounds/thud3.wav', .01, .14, 2.1, 500), .07)
# passi
fz = lambda n: load(f'/opt/assets-src/snd/steps/{n}.flac')
for n in ('Fantozzi-StoneL1', 'Fantozzi-StoneR1', 'Fantozzi-StoneL2', 'Fantozzi-StoneR2', 'Fantozzi-StoneL3', 'Fantozzi-StoneR3'): put('st_conc', fade(flt(fz(n)[:int(.34 * SR)], 70, 7000), .002, .12), .16)
for n in ('Fantozzi-SandL1', 'Fantozzi-SandR1', 'Fantozzi-SandL2', 'Fantozzi-SandR3'): put('st_dirt', fade(flt(fz(n)[:int(.36 * SR)], 70, 6500), .002, .12), .15)
for j, n in enumerate(('metal_hit_01', 'metal_hit_03', 'metal_sheet_02', 'metal_sheet_04')): put('st_metal', mix((fade(flt(fz(f'Fantozzi-Stone{"LR"[j % 2]}{j % 3 + 1}')[:int(.3 * SR)], 70, 6000), .002, .1), 0, .9), (nrm(cut(X + n + '.ogg', .0, .34, .9, 110, 2600, .2)), .004, .30)), .16)
wd = src('steps-in-wood-floor/*'); w = int(.01 * SR); e = np.sqrt((wd[:len(wd) // w * w].reshape(-1, w) ** 2).mean(1)); on = []; [on.append(i) for i in range(2, len(e) - 40) if e[i] > .35 * e.max() and e[i] > 1.8 * e[i - 2] and (not on or i - on[-1] > 25)]
for i in on[:4]: put('st_wood', fade(flt(wd[max(0, i * w - 200):i * w + int(.32 * SR)], 60, 6500), .002, .12), .16)
put('land', mix((flt(fz('Fantozzi-StoneL2')[:int(.3 * SR)], 50, 5000) * 3, 0, .8), (tone(sweep(110, 48, .22, 20), .22, 16), 0, .8), (flt(noise(.25), 400, 3000) * env(.25, .01, 14) * .2, .01, 1.)), .24); put('jump', flt(noise(.22), 350, 2800) * np.sin(np.linspace(0, np.pi, int(.22 * SR))) ** 2, .05); put('slide', flt(noise(.8), 250, 3400) * np.minimum(np.linspace(0, 9, int(.8 * SR)), 1) * np.exp(-np.arange(int(.8 * SR)) / SR * 2.6) * (1 + .5 * flt(noise(.8), None, 30) * 14), .11)
# impatti
for j in range(3): put('i_conc', mix((cut('impact/qubodupImpactStone.*', .0, .3, 1.0 + j * .16, 180), 0, 1.), (flt(noise(.16), 1500, 9000) * env(.16, .0008, 34), 0, .5), (cut(Y + f'bfh1_rock_hit_0{j + 1}.ogg' if glob.glob(M + Y + f'**/bfh1_rock_hit_0{j + 1}.ogg', recursive=True) else Y + f'bfh1_hit_0{j + 1}.ogg', 0, .4, 1.2, 300), .02, .35)), .24)
for f, k in (('metal_hit_02', 1.2), ('metal_hit_04', 1.3), ('metal_hit_05', 1.12)): put('i_metal', mix((nrm(cut(X + f + '.ogg', 0, .45, k, 300, None, .25)), 0, 1.), (flt(noise(.05), 2500) * env(.05, .0005, 90), 0, .7)), .24)
for j in (1, 2): put('i_wood', mix((cut(X + f'wood_hit_0{j}.ogg', 0, .3, 1.1, 120), 0, 1.), (flt(noise(.08), 1200, 7000) * env(.08, .0006, 60), 0, .4)), .22)
for j in range(2): put('i_dirt', mix((flt(noise(.22), 160, 2600) * env(.22, .001, 24), 0, 1.), (tone(sweep(150, 60, .12, 30), .12, 30), 0, .7)), .22)
put('i_glass', cut(Y + 'bfh1_glass_hit_01.ogg', 0, .35, 1.1, 500), .22)
for f, k in (('qubodupImpactMeat01', 1.05), ('qubodupImpactMeat02', 1.12)): put('i_flesh', mix((cut(f'impact/{f}.*', 0, .28, k, 90, 6000), 0, 1.), (tone(sweep(170, 70, .1, 30), .1, 34), 0, .5)), .26)
put('head', mix((cut('impact/qubodupImpactMeat01.*', 0, .22, 1.3, 120), 0, .8), (nrm(cut('metal-impact-sounds/bing1.wav', .03, .45, 1.35, 900)), .004, .5)), .24)
for f0, f1, d in ((3400, 1250, .55), (2700, 900, .7), (4200, 1900, .42)): t = np.arange(int(d * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 5.5); f = f * (1 + .05 * np.sin(2 * np.pi * (38 + 40 * t) * t)); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * .7 + .3 * np.sin(4 * np.pi * np.cumsum(f) / SR); y = y * np.minimum(t / .012, 1) * np.exp(-t * 6.5) + flt(noise(d), 1500, 8000)[:len(t)] * np.exp(-t * 26) * .35; put('ric', fade(y, .0005, .1), .10)
for d, c in ((.20, 2600), (.17, 3300), (.24, 2100)): n = int(d * SR); t = np.linspace(-1, 1, n); y = flt(noise(d + .01)[:n], c * .5, c * 2.2) * np.exp(-(t / .28) ** 2) + np.concatenate([np.zeros(n // 2 - 40), flt(noise(.006), 1800) * np.exp(-np.arange(int(.006 * SR)) / 50) * 3, np.zeros(n)])[:n]; put('whiz', fade(y, .004, .03), .15)
put('glassb', mix((load('glass-break/*.wav'), 0, 1.), (cut(Y + 'bfh1_glass_falling_02.ogg', 0, .9, 1, 400), .18, .7)), .30)
# voci
MG = 'grunts-male-death-and-pain/*.wav'
for t in (5.61, 8.4, 14.53, 20.91): put('pain_m', cut(MG, t, .5, 1.0, 110, 6500, .15), .20)
for t in (36.0, 29.87): put('die_m', cut(MG, t, 1.0, .97, 110, 6500, .3), .24)
FG = 'female-hurt-grunts-groans/*'
for t in (.51, 2.11, 4.98, 5.6): put('pain_f', cut(FG, t, .5, 1.0, 160, 8000, .15), .18)
put('die_f', cut(FG, 9.4, 1.1, .98, 160, 8000, .35), .22)
# interfaccia e segnali
put('hit', mix((tone(2350, .05, 95, .0006, (1., .5, .25)), 0, 1.), (flt(noise(.02), 3000) * env(.02, .0005, 220), 0, .6)), .13); put('hithead', mix((tone(3150, .20, 24, .0006, (1., .35, .2)), 0, 1.), (tone(4720, .14, 34, .0006), .0, .5), (flt(noise(.02), 3000) * env(.02, .0005, 220), 0, .7)), .14); put('kill', mix((tone(sweep(260, 70, .28, 18), .28, 14), 0, 1.), (tone(1568, .34, 12, .001, (1., .3, .15)), .05, .35), (tone(2093, .42, 10, .001, (1., .3, .15)), .13, .35), (flt(noise(.04), 1200) * env(.04, .0005, 90), 0, .5)), .22)
I = 'interface-sounds/'; put('ui', cut(I + 'click_002.*', 0, .12, 1.0, 200), .09); put('uiok', cut(I + 'confirmation_001.*', 0, .5, .95, 120), .11); put('uiback', cut(I + 'back_002.*', 0, .3, 1, 150), .09); put('uisel', cut(I + 'select_002.*', 0, .2, 1, 150), .08); put('uierr', cut(I + 'error_004.*', 0, .4, 1, 120), .11)
put('beep', tone(740, .16, 16, .002, (1., .25, .12)), .13); put('go', mix((tone(1108, .5, 6, .002, (1., .3, .15)), 0, 1.), (tone(1480, .5, 6, .002, (1., .3)), 0, .5), (tone(sweep(120, 40, .5, 10), .5, 6), 0, 1.1)), .22); put('ammo', mix((cut(E1, 2.27, .12, 1.1, 250), 0, 1.), (cut('gun-reload-sound-effects/clipload2.wav', .07, .14, 1, 200), .09, 1.)), .17); put('med', mix((tone(660, .3, 9, .004, (1., .2)), 0, 1.), (tone(990, .4, 8, .004, (1., .2)), .09, .9)), .11)
put('heart', mix((tone(sweep(74, 42, .16, 18), .16, 20), 0, 1.), (tone(sweep(66, 38, .16, 18), .16, 22), .21, .75)), .24)
def chord(fs, d, k, det=.004): t = np.arange(int(d * SR)) / SR; o = np.zeros(len(t)); [o.__iadd__(sum(np.sin(2 * np.pi * f * h * (1 + s * det) * t + rng.random() * 6) / h ** 1.35 for h in range(1, 7) for s in (-1, 0, 1))) for f in fs]; return flt(o, 60, 2600) * np.minimum(t / .04, 1) * np.exp(-t * k)
def stinger(ch, k): o = mix(*[(chord(c, d, k), t, g) for c, t, d, g in ch], (np.tanh(tone(sweep(90, 34, 1.4, 6), 1.4, 2.6) * 2), 0, 16.), (flt(noise(1.2), 200, 5000) * env(1.2, .002, 5) * 6, 0, 1.)); return fade(mix((o, 0, 1.), (nrm(fftconvolve(o, IRL)) * np.abs(o).max(), 0, .35))[:int(3.6 * SR)], .002, 1.4)
put('win', stinger((((146.8, 220, 293.7), 0, 1.4, 1.), ((174.6, 261.6, 349.2), .42, 1.4, 1.), ((196, 293.7, 392, 587.3), .84, 2.7, 1.15)), 1.3), .24); put('lose', stinger((((146.8, 174.6, 220), 0, 1.5, 1.), ((130.8, 155.6, 196), .55, 1.5, 1.), ((98, 116.5, 146.8, 196), 1.1, 2.5, 1.1)), 1.4), .22)
put('whoosh', flt(noise(.7), 160, 2400) * np.sin(np.linspace(0, np.pi, int(.7 * SR))) ** 3, .12)
# impacchettamento
idx = {}; buf = [np.zeros(int(.20 * SR))]; buf[0][int(.10 * SR):int(.10 * SR) + 24] = .95 * np.array([1, -1] * 12); pos = len(buf[0])
for k, L in T.items():
    idx[k] = []
    for a in L: a = a[:int(3.6 * SR)]; idx[k].append([round(pos / SR, 4), round(len(a) / SR, 4)]); gap = np.zeros(int(.055 * SR)); buf += [a, gap]; pos += len(a) + len(gap)
x = np.concatenate(buf); tmp = '/opt/build/snd/sprite.f32'; (np.clip(x, -1, 1) * .98).astype(np.float32).tofile(tmp); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', tmp, '-c:a', 'libmp3lame', '-b:a', '112k', OUT + 'sfx.mp3'], check=True); json.dump(dict(sync=.10, s=idx), open(OUT + 'sfx.json', 'w'), separators=(',', ':'))
print(f'{len(x) / SR:.1f}s', os.path.getsize(OUT + 'sfx.mp3') // 1024, 'KB', len(T), 'suoni', {k: len(v) for k, v in T.items() if len(v) > 1})
