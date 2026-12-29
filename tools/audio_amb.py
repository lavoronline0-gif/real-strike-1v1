# Ambienti in loop (14 s, senza stacco) e musica del menu (sintetizzata).
import sys; _a = sys.argv[:]; sys.argv = ['x']
import numpy as np, subprocess, glob, os
exec(open('audio.py').read().split('# passi')[0].split('G = dict(')[0])
def loop(a, d=14., x=1.5): n, k = int(d * SR), int(x * SR); a = np.tile(a, int(np.ceil((n + k) / len(a))) + 1)[:n + k]; w = np.sqrt(np.linspace(0, 1, k)); a = a.copy(); a[:k] = a[:k] * w + a[n:n + k] * w[::-1]; return a[:n]
def save(n, a, br='72k', ch=1): a = np.asarray(a); m = np.abs(a).max(); a = a / m * .9; p = '/opt/build/snd/t.f32'; a.astype(np.float32).tofile(p); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-i', p, '-c:a', 'libmp3lame', '-b:a', br, OUT + n + '.mp3'], check=True); print(n, os.path.getsize(OUT + n + '.mp3') // 1024, 'KB')
def at(o, a, t, g): i = int(t * SR); m = min(len(a), len(o) - i); o[i:i + m] += a[:m] * g
def seamless(a, g): return a * g / (rms(a, .5) + 1e-9)
if 'amb' in _a:
    w1 = loop(flt(load('mild-wind-background-noise/*'), 60, 3500)); w2 = loop(flt(load('windy-ambient-noise/*'), 60, 4500)); t = np.arange(int(14 * SR)) / SR
    hum = sum(np.sin(2 * np.pi * f * t + i) * g for i, (f, g) in enumerate(((50, 1.), (100, .6), (150, .25), (200, .18), (300, .08)))) * (1 + .15 * np.sin(2 * np.pi * t / 7)); a = seamless(w1, .10) + seamless(w2, .06) + seamless(hum, .020)
    for tt, f, k, g in ((3.1, 'metal_hit_04', .6, .05), (8.7, 'metal_sheet_03', .55, .045), (11.4, 'metal_close_01', .7, .04)): x = flt(cut('100-cc0-metal-and-wood-sfx/' + f + '.ogg', 0, 1.2, k, 80, 1400, .4), 80, 1200); x = nrm(fftconvolve(nrm(x), IRL)[:int(3 * SR)]); at(a, fade(x, .005, 1.), tt if tt < 11 else 10.9, g)
    save('amb_industrial', a)
    b = load('bird-chirping-sounds/*.wav'); c = loop(flt(load('high-traffic-road-sounds/*'), 60, 2400)); a = seamless(c, .10) + seamless(w1, .05); sir = tone(700 + 260 * np.sin(2 * np.pi * np.arange(int(5 * SR)) / SR / 1.9), 5, 0, .8); sir = flt(sir, 300, 1500) * np.sin(np.linspace(0, np.pi, len(sir))) ** 2; at(a, nrm(fftconvolve(sir, IRL)[:int(6.5 * SR)]), 6.5, .012); save('amb_city', a)
    a = seamless(w2, .13) + seamless(w1, .05); rot = flt(noise(14.), 40, 260) * (np.maximum(0, np.sin(2 * np.pi * 11 * t)) ** 3) * np.sin(np.pi * t / 14) ** 2; a += seamless(rot, .03); save('amb_base', a)
if 'music' in _a:
    bpm = 88; q = 60 / bpm; bars = 12; D = bars * 4 * q; n = int(D * SR); Ls, Rs = np.zeros(n + 4 * SR), np.zeros(n + 4 * SR); r = np.random.default_rng(4)
    def pad(f, d, c, det): t = np.arange(int(d * SR)) / SR; o = np.zeros(len(t)); [o.__iadd__(((f * (1 + s * det) * t + r.random()) % 1 - .5) * .4) for s in (-1.3, -.4, .5, 1.2)]; e = np.minimum(t / 1.4, 1) * np.minimum((d - t) / 1.6, 1).clip(0); return flt(o, 50, c) * e
    ch = [(73.42, 110, 146.83, 174.61, 220), (58.27, 116.54, 146.83, 174.61, 233.08), (49, 98, 146.83, 196, 233.08), (55, 110, 138.59, 164.81, 220)]; seq = [0, 0, 1, 1, 2, 3, 0, 0, 1, 2, 3, 3]
    for b, i in enumerate(seq):
        for j, f in enumerate(ch[i]): d = 4 * q + 1.6; at(Ls, pad(f, d, 520 + 70 * j, .0035), b * 4 * q, .5 / (1 + j * .35)); at(Rs, pad(f * 1.001, d, 520 + 70 * j, .0042), b * 4 * q, .5 / (1 + j * .35))
        rt = ch[i][0]
        for s in range(16):
            if s % 16 in (0, 3, 6, 8, 11, 14) or b % 4 == 3: x = tone(rt, .22, 13, .003, (1., .6, .4, .3, .2)); x = flt(np.tanh(x * 1.6), 40, 380 + 500 * (b / bars) + (160 if s % 4 == 0 else 0)); at(Ls, x, b * 4 * q + s * q / 4, .42); at(Rs, x, b * 4 * q + s * q / 4, .42)
            if b >= 2 and s % 2 == 0: h = flt(noise(.05), 6000) * env(.05, .0005, 90); at(Ls, h, b * 4 * q + s * q / 4, .035 if s % 4 else .06); at(Rs, h, b * 4 * q + s * q / 4 + .004, .05 if s % 4 else .04)
        for tt, g in ((0, 1.), (1.5, .55), (2, .8), (3.25, .45), (3.5, .6)) if b >= 4 else ((0, .8),): k = np.tanh(tone(sweep(120, 41, .7, 18), .7, 5.5, .001) * 2.2) + flt(noise(.7), 150, 2200) * env(.7, .001, 22) * .5; at(Ls, k, (b * 4 + tt) * q, .55 * g); at(Rs, k, (b * 4 + tt) * q, .55 * g)
    mel = [(8, 293.66, 1.5), (9.5, 349.23, .5), (10, 329.63, 2), (12, 293.66, 1.5), (13.5, 233.08, 2.5), (24, 440, 2), (26, 392, 1), (27, 349.23, 1), (28, 329.63, 3), (32, 293.66, 2), (36, 233.08, 1.5), (38, 293.66, 2), (40, 277.18, 3.5)]
    for t0, f, d in mel: x = pad(f, d * q + 1.2, 1500, .002) + .4 * pad(f / 2, d * q + 1.2, 800, .002); at(Ls, x, t0 * q, .26); at(Rs, x, t0 * q + .011, .26)
    I1, I2 = ir(2.4, 2800), ir(2.4, 2800); wl, wr = fftconvolve(Ls, I1)[:len(Ls)], fftconvolve(Rs, I2)[:len(Rs)]; k = rms(Ls, 1) / rms(wl, 1) * .42; Ls += wl * k; Rs += wr * k
    for z in (Ls, Rs): z[:4 * SR] += z[n:n + 4 * SR]
    st = np.stack([Ls[:n], Rs[:n]], 1); st = np.tanh(st / np.abs(st).max() * 1.9); save('music', st.ravel(), '96k', 2); print(D)
