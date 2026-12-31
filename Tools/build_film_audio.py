#!/usr/bin/env python3
"""ผสมเสียงหนัง: python3 Tools/build_film_audio.py INFO.json OUT.wav
INFO.json ได้จาก node Tools/film_render.js info INFO.json (เวลาเสียงกระแทกทุกจุดมาจากฉากจริง)"""
import sys, json, wave, os
import numpy as np
SR = 44100; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); rng = np.random.default_rng(4)
I = json.load(open(sys.argv[1])); L = I['len'] + .6; N = int(L * SR); mus = np.zeros((N, 2)); fx = np.zeros((N, 2)); sub = np.zeros((N, 2)); shot = {s[1]: (s[2], s[3]) for s in I['info']}
def load(n):
    w = wave.open(f'{R}/SourceArt/Audio/{n}.wav'); return np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.
T = lambda d: np.arange(int(d * SR)) / SR
noise = lambda d: rng.standard_normal(int(d * SR))
def bp(x, lo, hi):
    X = np.fft.rfft(x); f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1); return np.fft.irfft(X * np.exp(-((np.log(f) - np.log((lo * hi) ** .5)) / (np.log(hi / lo) / 2)) ** 2), len(x))
def lp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x))
def fade(x, a=.005, b=.05):
    x = x.copy(); i, o = max(1, int(a * SR)), max(1, int(b * SR)); x[:i] *= np.linspace(0, 1, i); x[-o:] *= np.linspace(1, 0, o); return x
def pitch(x, r): return np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x)
def sweep(f0, f1, d, k=1.): t = T(d) / d; return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (t ** k)) / SR)
norm = lambda x: x / (np.abs(x).max() + 1e-9)
def put(bus, t, x, g=1., pan=0.):
    i = int(t * SR)
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), N - i)
    if n > 0: bus[i:i + n, 0] += x[:n] * g * np.sqrt((1 - pan) / 2) * 1.2; bus[i:i + n, 1] += x[:n] * g * np.sqrt((1 + pan) / 2) * 1.2
# ── เสียงสังเคราะห์เพิ่ม ──
def boom(d=1.6, f=62): t = T(d); return norm(sweep(f * 2.2, f * .5, d, .35) * np.exp(-3.2 * t) * 1.1 + lp(noise(d), 420) * 5 * np.exp(-4.5 * t) + bp(noise(d), 1200, 7000) * np.exp(-22 * t) * .9)
def riser(d, lo=200, hi=6000): t = T(d) / d; x = noise(d); a = sum(bp(x, lo * 2 ** i, lo * 2 ** (i + 1.5)) * np.exp(-((t * 5 - i) / 1.3) ** 2) for i in range(6)); return fade(norm(a * t ** 1.6 + sweep(90, 720, d, 1.6) * .10 * t ** 2), .02, .02)
def wind(d): t = T(d); x = noise(d); m = .6 + .4 * np.sin(2 * np.pi * .9 * t + np.sin(3.1 * t)); return fade(norm(bp(x, 250, 900) * m + bp(x, 900, 3600) * .5 * (1.2 - m)), .15, .8)
def fire(d): t = T(d); x = noise(d); c = (rng.random(len(t)) > .9994) * rng.random(len(t)); c = np.convolve(c, np.exp(-np.arange(500) / 60) * rng.standard_normal(500), 'same'); return fade(norm(lp(x, 260) * 2.4 + bp(x, 300, 1200) * .5 + c * 2.5 + np.sin(2 * np.pi * 46 * t) * .5), .05, .9)
def ring(fs, d): t = T(d); return norm(sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * (3 + i * 1.3)) / (i + 1) for i, f in enumerate(fs)))
def swoosh(d, lo, hi): t = T(d) / d; return fade(norm(bp(noise(d), lo, hi) * np.sin(np.pi * t ** .6) ** 2))
crackle = lambda d: fade(norm(np.repeat(rng.standard_normal(int(d * 900) + 1), SR // 900 + 1)[:int(d * SR)] * (np.repeat(rng.random(int(d * 40) + 1), SR // 40 + 1)[:int(d * SR)] > .55) + bp(noise(d), 3000, 9000)) * np.exp(-4 * T(d) / d))
S = {n: load(n) for n in 'hit_heavy hit_light slam whoosh1 whoosh2 shoot land charge band_alarm break ult wave explode roar overload lock'.split()}
click = np.concatenate([S['lock'], np.zeros(900), pitch(S['lock'], .7)])
unlock = lambda: norm(np.pad(ring([1240, 1866, 2793, 4100], 1.2), (0, 0)) * .45 + np.pad(swoosh(.5, 500, 5000), (0, int(1.2 * SR) - int(.5 * SR))) * .5 + np.pad(S['break'], (0, int(1.2 * SR) - len(S['break']))) * .8)
# ── เอฟเฟกต์ตามคิวจากฉาก ──
for h in sorted(I['hits'], key=lambda h: h['t']):
    t = h['t']; n = h.get('s') or h.get('n'); k = h.get('k', 1.); pan = float(rng.uniform(-.35, .35)); r = float(rng.uniform(.92, 1.08)); g = h.get('g', 1.)
    if n is None: continue
    if n == 'heavy':
        put(fx, t, pitch(S['hit_heavy'], r / max(.8, k ** .25)), .85, pan); put(sub, t, boom(.5 + .4 * k, 74), .40 * min(1.6, k)); put(fx, t, crackle(.25), .10 * k, -pan)
        if k >= 1.2: put(fx, t, pitch(S['explode'], .9), .35 * k, pan)
    elif n in ('light', 'hit_light'): put(fx, t, pitch(S['hit_light'], r), .75 * g, pan); put(sub, t, boom(.28, 90), .20)
    elif n == 'slam': put(fx, t, pitch(S['slam'], .85), .9); put(fx, t, pitch(S['explode'], .75), .55); put(sub, t, boom(1.8, 58), .95); put(fx, t + .1, lp(noise(1.6), 1800) * np.exp(-2.6 * T(1.6)) * .35, .5)
    elif n == 'burst': put(sub, t, boom(2.2, 52), 1.); put(fx, t, pitch(S['ult'], .9), .6); put(fx, t, pitch(S['explode'], .7), .6); put(fx, t, swoosh(1.2, 300, 5000), .5)
    elif n == 'final': put(sub, t, boom(3.0, 46), 1.15); put(fx, t, pitch(S['explode'], .55), .85); put(fx, t, pitch(S['slam'], .6), .7); put(fx, t, crackle(1.4), .22)
    elif n == 'unlock': put(fx, t, unlock(), .8, pan * .5); put(sub, t, boom(.8, 70), .5)
    elif n == 'thud': put(sub, t, boom(1.4, 50), 1.); put(fx, t, S['slam'], .6); put(fx, t, ring([420, 633, 1130, 1720], .9), .30)
    elif n == 'slice': put(fx, t - .05, swoosh(.35, 1500, 9000), .7); put(fx, t, ring([1900, 2870, 4310], .8), .18); put(fx, t, S['explode'], .6); put(sub, t, boom(1.2, 60), .7)
    elif n == 'click': put(fx, t, click, .8 * g)
    elif n == 'grip': put(fx, t, S['hit_light'], .5 * g); put(sub, t, boom(.35, 80), .30 * g)
    elif n == 'wind': put(fx, t, wind(2.6), .50 * g, -.25)
    elif n == 'roarfire': put(fx, t, fire(2.4), .55 * g, .25)
    elif n in S: put(fx, t, pitch(S[n], r if n.startswith('whoosh') else 1), (.55 if n == 'band_alarm' else .75) * g, pan)
def st(n): return shot[n][0]
def en(n): return sum(shot[n])
hit = lambda s, name: next(h['t'] for h in I['hits'] if h.get('s') == name and st(s) - .01 <= h['t'] <= en(s))
# บรรยากาศลมในเมือง และพายุ
put(fx, 0, lp(wind(en('eyeM')), 900), .16); put(fx, st('fullM') + .6, lp(wind(st('dome') - st('fullM')), 1400), .16); put(fx, st('dome') + 1.6, lp(wind(L - st('dome') - 1.6), 700), .12)
put(fx, st('fullM') - .55, riser(hit('fullM', 'burst') - st('fullM') + .55), .5); put(fx, st('fullP'), riser(hit('fullP', 'burst') - st('fullP')), .5); put(fx, st('titan') + .1, riser(hit('titan', 'slam') - st('titan') - .1, 120), .42)
put(fx, st('lastM'), riser(hit('final', 'final') - st('lastM')), .55); put(sub, st('chase'), fade(np.sin(2 * np.pi * 41 * T(4)) * .5, .3, .6), .30)
# ── ดนตรี: บอสธีมช่วงสู้ เงียบตอนปลดปลอก แล้วกลับมาเร็วขึ้นช่วงพลังเต็ม ──
def loop(x, d): return np.tile(x, int(np.ceil(d * SR / len(x))))[:int(d * SR)]
B = load('bgm_boss'); town = load('bgm_town'); d0 = st('dashM') - .02
def pad(root, d, g=1.): t = T(d); return fade(norm(sum(np.sin(2 * np.pi * root * m * t + .8 * np.sin(2 * np.pi * (.11 + .03 * i) * t) + i) / (1 + i * .55) for i, m in enumerate([1, 1.5, 2, 2.4, 3, 4.8]))) * g, 1.0, .5)
put(mus, 0, pad(55, d0 + .3), .32)
for i in range(int(d0 / .6667)): put(sub, i * .6667, boom(.45, 66), .10 + .16 * i / (d0 / .6667)); 
put(mus, d0, fade(loop(B, st('warnM') - d0 + .4), .005, .5), .62)
q0 = st('warnM'); q1 = hit('fullM', 'burst'); put(mus, q0, pad(49, q1 - q0, 1.), .42)
t = q0 + .2; step = .95
while t < q1 - .15: put(sub, t, boom(.32, 58), .34); put(sub, t + .17, boom(.26, 50), .22); t += step; step = max(.42, step * .90) # หัวใจเต้นเร็วขึ้น
F = pitch(B, 2 ** (2 / 12)); q2 = hit('final', 'final'); dF = q2 - q1; X = fade(loop(F, dF), .004, .03); put(mus, q1, X, .66); put(mus, q1, fade(loop(pitch(B, 2 ** (14 / 12)), dF), .01, .05) , .10)
# ปะทะสุดท้าย: เสียงถูกดูดหาย ก่อนโดมระเบิด
q3 = hit('dome', 'final'); put(mus, q2 + .1, fade(np.sin(2 * np.pi * 3100 * T(q3 - q2)) * .5, .3, .06), .05); put(mus, q2 + .1, pad(41, q3 - q2 - .1), .34)
put(fx, q2 + .6, riser(q3 - q2 - .7, 160), .42); put(fx, q3, lp(noise(4.5), 500) * np.exp(-1.1 * T(4.5)), 1.1); put(sub, q3 + .05, boom(4., 34), .9)
qa = st('after') - .2; put(mus, qa, fade(pitch(town, .944)[:int((L - qa) * SR)], 1.6, 1.4), .42); put(mus, st('dome') + 1.5, pad(65.4, L - st('dome') - 1.5), .16)
# ── มิกซ์: ดนตรีหลบเมื่อกระแทก ห้องสะท้อน จำกัดยอด ──
def reverb(x, d=1.5, g=.16):
    ir = np.stack([noise(d), noise(d)], 1) * np.exp(-4.2 * T(d))[:, None]; n = 1 << int(np.ceil(np.log2(len(x) + len(ir)))); y = np.stack([np.fft.irfft(np.fft.rfft(x[:, c], n) * np.fft.rfft(ir[:, c], n), n)[:len(x)] for c in (0, 1)], 1); return y / np.sqrt((ir ** 2).sum()) * 2 * g
env = np.abs(sub).max(1); w = int(.02 * SR); env = np.convolve(env, np.ones(w) / w, 'same'); r = np.exp(-1 / (.22 * SR)); e = np.empty(N); v = 0.; step = 64; ds = env[:N // step * step].reshape(-1, step).max(1); out = []
for a in ds: v = max(a, v * r ** step); out.append(v)
duck = np.interp(np.arange(N), np.arange(len(out)) * step, out); mus *= (1 / (1 + 1.6 * duck))[:, None]
wet = fx + sub * .5; mix = mus * .95 + fx * .9 + sub * .95 + reverb(wet)
pk = np.abs(mix).max(1); m = len(pk) // 441 * 441; b = pk[:m].reshape(-1, 441).max(1); b = np.maximum.reduce([np.roll(b, k) for k in range(-3, 4)]); gain = np.minimum(1, 1.0 / np.maximum(b, 1e-6)); gain = np.convolve(np.pad(gain, 6, 'edge'), np.ones(13) / 13, 'valid')
mix *= np.interp(np.arange(N), np.arange(len(gain)) * 441 + 220, gain)[:, None]; mix = np.tanh(mix * 1.05) * .93; f0 = int(.8 * SR); mix[-f0:] *= np.linspace(1, 0, f0)[:, None]
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix.clip(-1, 1) * 32767).astype('<i2').tobytes()); w.close()
rms = [float(20 * np.log10(np.sqrt((mix[i * SR:(i + 1) * SR] ** 2).mean()) + 1e-6)) for i in range(int(L))]; print('ยาว %.2f ยอด %.2f' % (L, np.abs(mix).max())); print('RMS ต่อวินาที', ' '.join('%.0f' % x for x in rms))
