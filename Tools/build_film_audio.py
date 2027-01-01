#!/usr/bin/env python3
"""ผสมเสียงหนัง: python3 Tools/build_film_audio.py INFO.json OUT.wav
INFO.json ได้จาก node Tools/film_render.js info INFO.json (เวลาเสียงกระแทกทุกจุดมาจากฉากจริง)"""
import sys, json, wave, os, subprocess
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
# ── เสียงอัดจริงจากภายนอก (CC0 ดู SourceArt/Audio/cc0/CREDITS.md) ──
CC = f'{R}/SourceArt/Audio/cc0'; IX = json.load(open(CC + '/index.json')); BUF = {}; LAST = {}
def raw(n):
    if n not in BUF:
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{CC}/{n}.ogg', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
        w = min(len(x), int(.05 * SR)); e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same').max()); BUF[n] = x * min(.24 / (e + 1e-9), 1.3 / (np.abs(x).max() + 1e-9))  # ดังเท่ากันตามพลังงานช่วงพีค
    return BUF[n]
def pick(g):
    """สุ่มในกลุ่มโดยไม่ซ้ำไฟล์ล่าสุด"""
    L = [n for n in IX if n.startswith(g + '_')]; bad = LAST.setdefault(g, []); c = [n for n in L if n not in bad[-max(1, len(L) // 2):]] or L; n = c[int(rng.integers(len(c)))]; bad.append(n); return n
def cc(bus, t, name, g=1., pan=0., rate=1., lead=.03, low=None, high=None, dur=None, out=.08, rev=False, at=None):
    """วางเสียงให้จุดดังสุดตรงเวลา t (lead = เหลือหางหน้าไว้นานสุดกี่วินาที)"""
    n = name if name in IX else pick(name); x = raw(n); pk = IX[n][1] if at is None else at
    if rev: x = x[::-1]; pk = len(x) / SR - pk
    if rate != 1: x = pitch(x, rate); pk /= rate
    if low: x = lp(x, low)
    if high: x = x - lp(x, high)
    cut = max(0, pk - lead); x = x[int(cut * SR):]; pk -= cut
    if dur: x = x[:int((pk + dur) * SR)]
    put(bus, t - pk, fade(x, .002, min(out, len(x) / SR / 3)), g, pan)
def debris(t, n=12, d=1.6, g=.35, glass=0):
    for i in range(n): u = rng.random() ** 1.6 * d; cc(fx, t + .08 + u, 'glass' if i < glass else 'rock', g * (1 - .6 * u / d) * rng.uniform(.5, 1), rng.uniform(-.9, .9), rng.uniform(.7, 1.25))
def bed(names, d, rate=1., low=None, x=.6):
    """ต่อเสียงบรรยากาศให้ยาวพอ ซ้อนทับรอยต่อ"""
    o = np.zeros(int(d * SR) + SR); i = 0; k = 0
    while i < d * SR: y = fade(pitch(raw(names[k % len(names)]), rate), x, x); m = min(len(y), len(o) - i); o[i:i + m] += y[:m]; i += max(SR // 4, len(y) - int(x * SR)); k += 1
    o = o[:int(d * SR)]; return fade(lp(o, low) if low else o, .3, .6)
def fire(d):
    o = np.zeros(int(d * SR) + SR); t = 0.
    while t < d: y = fade(pitch(raw('fire_01'), rng.uniform(.55, 1.1)), .05, .12); i = int(t * SR); m = min(len(y), len(o) - i); o[i:i + m] += y[:m] * rng.uniform(.5, 1); t += rng.uniform(.06, .16)
    return fade(o[:int(d * SR)], .06, .8)
def riser(t0, t1, g=.5):
    """เสียงดูดขึ้นก่อนระเบิด: ระเบิดกับฟ้าร้องจริงเล่นย้อนกลับ + ไฟฟ้าชาร์จ"""
    d = t1 - t0
    for n, k, r in (('boom_01', 1., 1.), ('far_02', .8, 1.2), ('elec_06', .45, 1.)):
        x = raw(n)[::-1] if n != 'elec_06' else raw(n)[:int(5.13 * SR)]; x = pitch(x, r)[-int(d * SR):]; u = np.linspace(0, 1, len(x)); put(fx, t1 - len(x) / SR, fade(x * u ** 1.4, .02, .015), g * k)
def heart(t, g): cc(sub, t, 'sub_03', g, rate=.8, low=130, dur=.3); cc(sub, t + .17, 'sub_03', g * .65, rate=.7, low=120, dur=.26)
air = {'min': ('slap', 1.12), 'pok': ('punch', .94)}
def punch(h, t, k, pan, g):
    """หมัดเท้า: ผิวกระทบ + เนื้อ + น้ำหนักทุ้ม แยกฝ่ามือ(มิน) หมัด(ปกป้อง) แข้ง"""
    who, foot, guard = h.get('by') or h.get('c') or 'pok', (h.get('b') or '').startswith('foot'), h.get('p') == 'guard'; r = rng.uniform(.94, 1.07) / max(.85, k ** .22)
    cc(fx, t, 'slap' if who == 'min' else 'punch', .80 * g, pan, r * (1.06 if who == 'min' else 1.)); cc(fx, t + .004, 'body' if (foot or not guard) else 'bone', (.60 if foot else .42) * g, pan * .7, r * (.86 if foot else 1.))
    if k >= .65: cc(fx, t, 'punch' if who == 'min' else 'slap', .45 * g, -pan * .5, r * .9)
    if k >= .75: cc(fx, t, 'big', .75 * g * min(1.3, k), pan * .4, r * .95); cc(sub, t, 'sub_03', .42 * g * min(1.6, k), rate=1.05 / k ** .3, low=260, dur=.5)
FULL = ('flash', 'chase', 'titan', 'runarm', 'barrage', 'launch', 'roof', 'tornado', 'buscatch', 'buscut', 'skyfall', 'wave', 'blink', 'duel', 'clap')
# ── เอฟเฟกต์ตามคิวจากฉาก ──
for h in sorted(I['hits'], key=lambda h: h['t']):
    t = h['t']; n = h.get('s') or h.get('n'); k = h.get('k') or 1.; pn, ds = h.get('pan') or (float(rng.uniform(-.3, .3)), 4.); pan = float(np.clip(pn, -.8, .8)); g = (h.get('g') or 1.) * float(np.clip(1.12 - ds * .035, .6, 1.05)); w = h.get('c', 'pok'); s0 = next((q for q in reversed(I['info']) if t >= q[2] - 1e-3), I['info'][0])[1]; full = s0 in FULL
    if n is None: continue
    if n in ('heavy', 'body', 'light'):
        punch(h, t, k, pan, g * (1.25 if n == 'body' else 1.15 if n == 'light' else 1.))
        if k >= 1.2 or (full and k >= .9): cc(fx, t, 'boom', .42 * min(1.5, k) * g, pan * .5, rng.uniform(.85, 1.05)); cc(fx, t + .03, 'jet_03' if w == 'min' else 'far_01', .30 * k * g, -pan, 1.1 if w == 'min' else 1.3)
        if k >= 1.4: debris(t, 6, .9, .22); cc(sub, t, 'sub_01', .55 * min(1.4, k / 1.5), rate=1.5, dur=1.0, out=.5)
        if full: cc(fx, t, 'elec_11', .13 * min(1.4, k), -pan, rng.uniform(1., 1.4), dur=.45, out=.3)
    elif n == 'hit_light': j = rng.uniform(.8, 1.15); cc(fx, t, 'boom', .42, pan, j); cc(fx, t, 'punch', .60, pan, .85 * j); cc(sub, t, 'sub_03', .38, rate=1.1, low=240, dur=.3); cc(fx, t + .05, 'rock', .20, -pan, j)
    elif n == 'slam': cc(fx, t, 'big', 1.0, 0, .8); cc(fx, t, 'boom_01', .85 * min(1.25, k / 2), 0, .9); cc(fx, t, 'boom_04', .5, 0, .8); cc(sub, t, 'sub_01', 1.1, rate=1.1, dur=2.4, out=1.2); cc(fx, t, 'rock_01', .8, 0, .8); cc(fx, t + .25, 'rock_09', .45, .3, .9, lead=.3); debris(t, 18, 1.8, .42)
    elif n == 'burst': cc(sub, t, 'sub_01', 1.15, rate=.95, dur=3, out=1.6); cc(fx, t, 'boom_01', .85, 0, .8); cc(fx, t, 'boom_05', .55, 0, .75); cc(fx, t, 'far_02', .6, 0, 1., lead=.2); cc(fx, t + .02, 'jet_02' if w == 'min' else 'boom_02', .55, 0, .8); cc(fx, t, 'elec_05', .35, 0, .9); debris(t, 14, 1.6, .34, 4)
    elif n == 'slam2': cc(fx, t, 'big', .9, pan * .4, .85); cc(fx, t, 'boom', .6, 0, .85); cc(fx, t, 'rock_01', .7, pan, .9); cc(fx, t + .02, 'rock_07', .5, -pan, .9); cc(sub, t, 'sub_01', .75, rate=1.3, dur=1.4, out=.8); debris(t, 14, 1.4, .36)
    elif n == 'carhit': cc(fx, t, 'metal_08', .85, pan * .4, .75); cc(fx, t, 'big', .8, 0, .9); cc(fx, t + .01, 'metal_03', .45, .2, .7); cc(fx, t, 'boom_06', .55, 0, .9); cc(fx, t + .02, 'glass_04', .5, -.3, .9); cc(sub, t, 'sub_01', .7, rate=1.3, dur=1.4, out=.8); debris(t, 12, 1.0, .30, 9)
    elif n == 'carcrash':
        q = 1. if k >= 1.5 else .6; cc(fx, t, 'boom_01', .75 * q, pan * .4, 1.); cc(fx, t, 'metal_08', .75 * q, -.2, .6); cc(fx, t + .03, 'metal_02', .4 * q, .3, .6); cc(fx, t, 'rock_07', .5 * q, 0, .8); cc(sub, t, 'sub_01', .95 * q, rate=1.15, dur=2., out=1.2); cc(fx, t + .05, 'metal_05', .4 * q, .4, .7); debris(t, 20, 1.5, .36 * q, 16)
        if k >= 2.1: put(fx, t + .05, fire(1.6), .30, pan * .4)
    elif n == 'crash': cc(fx, t, 'metal_08', .45 * g, pan, rng.uniform(.6, .9)); cc(fx, t + .02, 'big', .4 * g, pan, .7); cc(fx, t + .06, 'glass', .3 * g, -pan, .9); cc(sub, t, 'sub_02', .4 * g, dur=.5); debris(t, 6, .9, .2, 3)
    elif n == 'debris': cc(fx, t + .2, 'rock_09', .45 * g, pan, .95, lead=.6); debris(t, 14, 1.3, .32 * g)
    elif n == 'jump': cc(fx, t, 'step', .5 * g, pan, .8); cc(fx, t + .04, 'swosh', .5 * g, pan, .8, lead=.1); cc(fx, t, 'boom_04', .25 * g, 0, 1.2)
    elif n == 'step': cc(fx, t, 'step', .5 * g, pan, rng.uniform(.9, 1.1)); cc(fx, t, 'body', .18 * g, pan, 1.1, dur=.12)
    elif n == 'final2': cc(sub, t, 'sub_01', 1.3, rate=.82, dur=3, out=1.6); cc(fx, t, 'boom_01', 1., 0, .7); cc(fx, t, 'boom_07', .55, 0, .7); cc(fx, t, 'far_02', .7, 0, .85, lead=.15); cc(fx, t, 'rock_01', .9, 0, .7); cc(fx, t + .3, 'rock_09', .6, .2, .85, lead=.4); debris(t, 28, 2.4, .42)
    elif n == 'final':
        big = s0 == 'dome'; cc(sub, t, 'sub_01', 1.35, rate=.72 if big else .9, dur=5 if big else 2.2, out=2 if big else 1.2); cc(fx, t, 'boom_01', 1.05, 0, .58 if big else .72); cc(fx, t, 'boom_07', .6, 0, .6); cc(fx, t, 'far_02', .75, 0, .75, lead=.15); cc(fx, t, 'blade_04', .22, 0, .5); cc(fx, t, 'elec_11', .30, 0, .7)
        if big: cc(fx, t + .5, 'far_01', .9, 0, .7); debris(t + .3, 34, 3.2, .42, 14); cc(fx, t + 1.0, 'rock_09', .6, -.3, .8, lead=1.); put(fx, t + .1, bed(['rumble_01'], 4.2, 1.2), .45)
        else: debris(t, 10, 1., .3, 5)
    elif n == 'unlock': cc(fx, t, 'lock_02', .75, pan * .5, .9); cc(fx, t, 'metal_09', .6, pan * .5, 1.1); cc(fx, t + .02, 'jet_03', .55, 0, 1.2); cc(fx, t + .03, 'elec_08', .35, 0, .9); cc(fx, t, 'metal_01', .28, 0, 1.2); cc(sub, t, 'sub_02', .6, rate=.9, dur=.6)
    elif n == 'thud': cc(sub, t, 'sub_01', 1.05, rate=1.05, dur=2., out=1.2); cc(fx, t, 'boom_03', .7, 0, .7); cc(fx, t, 'metal_03', .45, .2, .6); cc(fx, t, 'metal_08', .6, 0, .7); cc(fx, t, 'rock_01', .8, 0, .85); cc(fx, t + .05, 'rock_07', .5, -.2, .9); debris(t, 10, 1.2, .32)
    elif n == 'slice': cc(fx, t - .03, 'sweep', .7, -.3, 1.5, lead=.25); cc(fx, t, 'blade_03', .5, .2, .8); cc(fx, t, 'blade_02', .28, 0, .7); cc(fx, t, 'boom', .6, 0, .9); cc(fx, t, 'jet_02', .45, 0, 1.); cc(sub, t, 'sub_01', .7, rate=1.3, dur=1.4, out=.8)
    elif n == 'click': cc(fx, t, 'lock_06', .95 * g, pan); cc(fx, t + .07, 'lock_03', .95 * g, pan)
    elif n == 'grip': cc(fx, t, 'cloth_01', .55 * g); cc(fx, t, 'bone_03', .30 * g, 0, .7); cc(sub, t, 'sub_03', .30 * g, low=160, dur=.3)
    elif n == 'wind': put(fx, t, bed(['wind_04', 'wind_03'], 2.6, 1.15), .55 * g, -.25); cc(fx, t + .1, 'jet_02', .28 * g, .3, .7)
    elif n == 'roarfire': put(fx, t, fire(2.4), .55 * g, .25); put(fx, t, bed(['rumble_02'], 2.4, 1.5), .28 * g, .1)
    elif n in ('whoosh1', 'whoosh2'):
        cc(fx, t + .05, 'swosh', (.42 if n == 'whoosh1' else .50) * g, pan, rng.uniform(1., 1.3) if n == 'whoosh1' else rng.uniform(.75, .95), lead=.12); cc(fx, t + .05, 'swish', .22 * g, pan, rng.uniform(.8, 1.1))
        if n == 'whoosh2': cc(fx, t + .08, 'sweep', .30 * g, -pan, rng.uniform(1.1, 1.4), lead=.16)
    elif n == 'shoot': cc(fx, t, 'jet_03', .5, pan, 1.5); cc(fx, t, 'swosh', .5, pan, 1.3, lead=.1); cc(fx, t, 'blade_01', .10, pan, 1.3)
    elif n == 'charge': cc(fx, t + .5, 'elec_06', .28 * g, -.2, 1.1, lead=.5, dur=.7); cc(fx, t + .55, 'elec_04', .55 * g, .2, 1.2, lead=.55, dur=.5); cc(fx, t + .1, 'elec_01', .25 * g, 0, 1.)
    elif n == 'lock': cc(fx, t, 'lock_02', .8, pan * .5, 1.2); cc(fx, t + .01, 'metal_01', .3, 0, 1.5); cc(fx, t + .05, 'elec_08', .25, 0, 1.2)
    elif n == 'band_alarm': [cc(fx, t + i * .13, 'beep_02', .75 * g, pan, 1.25) for i in range(3)]
    elif n == 'land': cc(fx, t, 'body', .55 * g, pan, .9); cc(fx, t, 'step', .5 * g, pan, .85); cc(sub, t, 'sub_02', .32 * g, dur=.4)
# ฝีเท้าและรอยไถลจากโครง stickman (เวลาที่เท้าแตะพื้นจริง)
prev = {}
for f in sorted(I.get('foley', []), key=lambda f: f['t']):
    pan = float(np.clip(f['pan'][0], -.8, .8)); near = float(np.clip(1.15 - f['pan'][1] * .07, .3, 1.))
    if f['e'] == 'skid': d = min(1.6, f['d']); put(fx, f['t'], fade(np.concatenate([pitch(raw(pick('scrape')), rng.uniform(.8, 1.2)) for _ in range(6)])[:int(d * SR)] * np.linspace(1, .15, int(d * SR))[:None], .02, .2) if d > .15 else np.zeros(9), .42 * near, pan); debris(f['t'], 5, d, .14); continue
    if f['t'] - prev.get(f['who'], -9) < .07: continue
    prev[f['who']] = f['t']; g = float(np.clip(.16 + .045 * f['v'], .16, .55)) * near; cc(fx, f['t'], 'step', g, pan, rng.uniform(.88, 1.14) * (1.08 if f['who'] == 'min' else .95))
    if f['v'] > 6: cc(fx, f['t'], 'body_0' + str(int(rng.integers(1, 7))), g * .45, pan, 1.1, dur=.12)
def st(n): return shot[n][0]
def en(n): return sum(shot[n])
hit = lambda s, name: next(h['t'] for h in I['hits'] if h.get('s') == name and st(s) - .01 <= h['t'] <= en(s))
# บรรยากาศ: ถนนในเมืองตอนต้นและตอนจบ พายุช่วงพลังเต็ม
B0 = st('fullM') + .5; B1 = st('dome') + .4; road = bed(['amb_01'], L, 1.); u = np.arange(len(road)) / SR; put(fx, 0, road * np.interp(u, [0, 1.5, st('open'), st('dashM'), st('warnM'), B0, B0 + .3, B1 + 1.6, st('after'), L], [.12, .34, .24, .10, .13, .10, 0, 0, .15, .17]), 1.)
put(fx, 0, bed(['wind_01', 'wind_02'], en('eyeM') + .4), .20); put(fx, st('warnM'), bed(['wind_02', 'wind_01'], B0 - st('warnM')), .22)
put(fx, B0, bed(['wind_03', 'wind_01', 'wind_02'], B1 - B0, .9), .24, -.3); put(fx, B0, bed(['wind_02', 'wind_03'], B1 - B0, 1.2), .20, .3); put(sub, B0, bed(['rumble_02'], B1 - B0, 1.1, 300), .16)
for q, p_ in ((st('pillars') + .5, -.4), (st('flash') + 1.9, .5), (st('titan') + .3, -.5), (st('barrage') + .2, .4), (st('roof') + .2, -.4), (st('tornado') + 1.2, .4), (st('skyfall') + .1, -.2), (st('blink') + .1, .5), (st('clap') + .4, -.4), (st('breath') + .6, .3), (st('lastP') + .2, 0.)): cc(fx, q, 'far_02', .34, p_, rng.uniform(.9, 1.2), lead=.5)
for q, d in ((st('fullM') + .7, 1.7), (st('fullP') + .7, 1.6), (st('chase'), 3.4), (st('tornado') + .6, 3.6), (st('duel') + 2.9, 1.9), (st('clap') + 1.2, 1.2), (st('lastM'), 1.4), (hit('final', 'final') + .1, 1.7)): put(fx, q, bed(['elec_02'], d, 1.), .12, rng.uniform(-.4, .4))
cc(fx, st('dashM') + .24, 'jet_03', .55, 0, 1.); cc(fx, st('dashM') + .2, 'rock_01', .4); cc(fx, st('dashP') + .05, 'boom_04', .35, 0, 1.2); cc(fx, st('clash1') + .2, 'sweep', .4, -.4, 1.4, lead=.2); cc(fx, st('clash1') + .2, 'sweep', .4, .4, 1.2, lead=.2)
put(fx, st('chase'), bed(['jet_01'], 3.6, 1.5), .22); cc(fx, st('barrage') + 2.4, 'jet_04', .4, 0, 1., lead=.8)
put(fx, st('tornado') + .4, bed(['wind_01', 'wind_03', 'wind_02'], en('buscatch') - st('tornado') - 1.2, .75), .62); put(sub, st('tornado') + .5, bed(['rumble_01'], 4.6, 1.3, 260), .30)
put(fx, st('skyfall'), bed(['wind_03', 'wind_01'], 6.1, 1.35), .60); put(fx, st('deck'), bed(['wind_02'], 5.4, 1.3), .26); put(fx, st('fallcar'), bed(['wind_04'], 1.0, 1.4), .35); put(sub, st('wave') + .5, bed(['rumble_02'], 1.9, 1.6, 320), .40)
riser(st('tornado') - .1, hit('tornado', 'burst'), .4); riser(st('clap') + 1.2, hit('clap', 'burst'), .5); riser(st('duel') + 3.2, hit('duel', 'slam'), .4); riser(st('openM') + .05, hit('openM', 'unlock'), .4); riser(st('lockP') + .5, hit('openP', 'unlock'), .45); riser(st('fullM') - .55, hit('fullM', 'burst'), .55); riser(st('fullP') - .1, hit('fullP', 'burst'), .5); riser(st('titan') + .1, hit('titan', 'slam'), .42); riser(st('lastM'), hit('final', 'final'), .5)
# ── ดนตรี: บอสธีมช่วงสู้ เงียบตอนปลดปลอก แล้วกลับมาเร็วขึ้นช่วงพลังเต็ม ──
def loop(x, d): return np.tile(x, int(np.ceil(d * SR / len(x))))[:int(d * SR)]
B = load('bgm_boss'); town = load('bgm_town'); d0 = st('dashM') - .02
def pad(root, d, g=1.): t = T(d); return fade(norm(sum(np.sin(2 * np.pi * root * m * t + .8 * np.sin(2 * np.pi * (.11 + .03 * i) * t) + i) / (1 + i * .55) for i, m in enumerate([1, 1.5, 2, 2.4, 3, 4.8]))) * g, 1.0, .5)
put(mus, 0, pad(55, d0 + .3), .32)
h0 = st('cross') + .4; nh = int((d0 - h0) / .6667)
for i in range(nh): heart(d0 - (nh - i) * .6667, .16 + .34 * i / nh)
put(mus, d0, fade(loop(B, st('warnM') - d0 + .4), .005, .5), .62)
q0 = st('warnM'); q1 = hit('fullM', 'burst'); put(mus, q0, pad(49, q1 - q0, 1.), .42)
t = q0 + .2; step = .95
while t < q1 - .15: heart(t, .55); t += step; step = max(.42, step * .90) # หัวใจเต้นเร็วขึ้น
F = pitch(B, 2 ** (2 / 12)); q2 = hit('final', 'final'); dF = q2 - q1; X = fade(loop(F, dF), .004, .03); a_, b_ = int((st('breath') - q1) * SR), int((st('lastM') - q1) * SR); seg = lp(X[a_:b_], 420) * 1.25; w_ = np.minimum(1, np.minimum(np.arange(b_ - a_), np.arange(b_ - a_)[::-1]) / (.25 * SR)); X[a_:b_] = X[a_:b_] * (1 - w_) + seg * w_  # พักหายใจ: ดนตรีอยู่ไกล ๆ
put(mus, q1, X, .66); put(mus, q1, fade(loop(pitch(B, 2 ** (14 / 12)), dF), .01, .05) , .10)
# ปะทะสุดท้าย: เสียงถูกดูดหาย ก่อนโดมระเบิด
q3 = hit('dome', 'final'); put(mus, q2 + .1, fade(np.sin(2 * np.pi * 3100 * T(q3 - q2)) * .5, .3, .06), .05); put(mus, q2 + .1, pad(41, q3 - q2 - .1), .34)
riser(q2 + .6, q3 - .1, .45)
qa = st('after') - .2; put(mus, qa, fade(loop(pitch(town, .944), L - qa), 1.6, 2.2), .42); put(mus, st('dome') + 1.5, pad(65.4, L - st('dome') - 1.5), .16)
# ── มิกซ์: ดนตรีหลบเมื่อกระแทก ห้องสะท้อน จำกัดยอด ──
def reverb(x, d=1.5, g=.16):
    ir = np.stack([noise(d), noise(d)], 1) * np.exp(-4.2 * T(d))[:, None]; n = 1 << int(np.ceil(np.log2(len(x) + len(ir)))); y = np.stack([np.fft.irfft(np.fft.rfft(x[:, c], n) * np.fft.rfft(ir[:, c], n), n)[:len(x)] for c in (0, 1)], 1); return y / np.sqrt((ir ** 2).sum()) * 2 * g
env = np.abs(sub).max(1); w = int(.02 * SR); env = np.convolve(env, np.ones(w) / w, 'same'); r = np.exp(-1 / (.22 * SR)); e = np.empty(N); v = 0.; step = 64; ds = env[:N // step * step].reshape(-1, step).max(1); out = []
for a in ds: v = max(a, v * r ** step); out.append(v)
duck = np.interp(np.arange(N), np.arange(len(out)) * step, out); mus *= (1 / (1 + 1.6 * duck))[:, None]
qe = st('eyesM'); quiet = np.interp(np.arange(N) / SR, [qe - .12, qe + .04, st('fullM') - .05, hit('fullM', 'burst') - .02], [1, .30, .36, 1])[:, None]; fx *= quiet; sub *= quiet; mus *= quiet  # เงียบตอนตาเปิด ก่อนระเบิดพลัง
wet = fx + sub * .5; mix = mus * .82 + fx * .9 + sub * .95 + reverb(wet)
pk = np.abs(mix).max(1); m = len(pk) // 441 * 441; b = pk[:m].reshape(-1, 441).max(1); b = np.maximum.reduce([np.roll(b, k) for k in range(-3, 4)]); gain = np.minimum(1, 1.0 / np.maximum(b, 1e-6)); gain = np.convolve(np.pad(gain, 6, 'edge'), np.ones(13) / 13, 'valid')
mix *= np.interp(np.arange(N), np.arange(len(gain)) * 441 + 220, gain)[:, None]; mix = np.tanh(mix * 1.05) * .93; f0 = int(.8 * SR); mix[-f0:] *= np.linspace(1, 0, f0)[:, None]
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix.clip(-1, 1) * 32767).astype('<i2').tobytes()); w.close()
rms = [float(20 * np.log10(np.sqrt((mix[i * SR:(i + 1) * SR] ** 2).mean()) + 1e-6)) for i in range(int(L))]; print('ยาว %.2f ยอด %.2f' % (L, np.abs(mix).max())); print('RMS ต่อวินาที', ' '.join('%.0f' % x for x in rms))
