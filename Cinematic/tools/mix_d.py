"""เสียงของ "เงาวันเก่า" : python3 tools/mix_d.py info.json music_dir out.wav   (เปียโนกับเครื่องสายสังเคราะห์เองทั้งหมด)"""
import os, sys
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mix.py")).read(); exec(_s[:_s.index("\nspace = lambda")])
SH = of("shot"); S = {c["i"]: c["t"] for c in SH}; E0 = D["dur"]; W = [(c["t"], c["w"]) for c in SH] + [(E0, "void")]; lp = lambda x, f: filt(x, "low", f); cloth = lambda d=.16: fade(norm(filt(nz(d), "band", [700, 4200])) * np.sin(np.pi * T(d) / d) ** 1.5)
swish = lambda d=.2, a=700, b=2600: fade(sweep(d, lambda u: a * (b / a) ** np.sin(np.pi * u), .55) * np.sin(np.pi * T(d) / d) ** 1.6)
last = -1
for c in C:
    k, t, w, p, past = c["kind"], c["t"], c.get("pw", 1) or 1, px(c) * .6, c.get("w") == "past"; v = R.uniform(.92, 1.08); m = .55 if past else 1.; rv = .5 if past else .3
    if k == "block": put(swish(.17), t - .15, .22 * m, p); put(game["block"], t, .30 * m, p, rv, rate=v); put(punch(), t, (.24 + .25 * w) * m, p, rv, dk=.1, rate=1.2 * v); put(cloth(), t + .01, .16 * m, p)
    elif k == "shock": put(swish(.24, 500, 3200), t - .21, .34 * m, p); put(punch(), t, .66 * m, p, rv, dk=.3, rate=.9 * v); put(game["hit_heavy"], t, .34 * m, p, rv, rate=v); put(sub(62, 1.0 + .3 * w), t, (.26 + .12 * w) * m, 0, .1); put(crack(.2), t, .16 * w * m, p, .5); past or put(debris(1.0, 22), t + .04, .13 * w, p, .5)
    elif k == "whiff": put(swish(.30, 400, 3000), t - .14, .42 * m, p)
    elif k == "sweep": put(swish(.38, 260, 1500), t - .14, .42 * m, p)
    elif k == "skid": put(fade(sweep(.6, lambda u: 1500 * (.35 ** u), .7) * (1 - T(.6) / .6), .02), t, .22 * m, p)
    elif k == "land": put(game["land"], t, .42 * m, p, .3); put(thud(), t, .3 * m, p)
    elif k == "crater": put(boom(2.6, 1.6), t, .75, 0, .4, dk=.5); put(debris(2.2, 80), t + .03, .42, 0, .5); put(sub(48, 1.8), t, .6)
    elif k == "spark": put(norm(filt(nz(1.35), "band", [1500, 9000]) * (R.rand(1000).repeat(65)[:int(1.35 * SR)] > .72)) * np.linspace(.1, 1, int(1.35 * SR)), t, .20, R.uniform(-.3, .3), .5); put(fade(tone(1.35, [196, 294, 587, 1174], 3) * np.linspace(0, 1, int(1.35 * SR)) ** 1.5), t, .09, 0, .7)
    elif k == "dash": put(riser(S[26] - t, 260, 4200), t, .34); put(norm(filt(nz(1.1), "band", [1500, 9000]) * (R.rand(900).repeat(65)[:int(1.1 * SR)] > .7)), t, .15, 0, .5)
    elif k == "final": put(crack(.3), t, .8, 0, 1., dk=1.); put(punch(), t, .8, 0, .6); put(boom(3.4, 1.1), t, .8, 0, .7); put(sub(40, 3.0, 1.5), t, .95, 0, .2)
    elif k == "bump": put(thud(.2), t, .22, 0, .6, rate=1.5); put(cloth(), t, .1)
def steps(t0, t1, iv, g, a=0):
    for i, t in enumerate(np.arange(t0, t1, iv)): put(game["step"], t, g * (a + (1 - a) * i * iv / max(.1, t1 - t0)), (-1) ** i * .35, .4, rate=R.uniform(.9, 1.12))
steps(S[4] + .05, S[5] - .05, .155, .30); steps(S[18] + .05, S[19] - .1, .15, .28); steps(S[25] + .1, S[26], .145, .34); steps(S[26], S[27], .16, .15); put(swish(.5, 300, 1800), S[19] - .1, .35)
# บรรยากาศ: ลมโพรงของมิติหิน / นกกับใบไม้ของวันเก่า
amb = np.zeros((len(dry), 2)); n = len(dry); tt = np.arange(n) / SR; mv, mp = np.zeros(n), np.zeros(n)
for (a, w), (b, _) in zip(W[:-1], W[1:]): (mp if w == "past" else mv)[int(a * SR):int(b * SR)] = 1
sm = lambda x, d: np.convolve(x, np.hanning(int(d * SR)) / np.hanning(int(d * SR)).sum(), "same"); mv, mp = sm(mv, .10), sm(mp, .10)
hol = norm(filt(R.randn(n), "band", [110, 420])) * (1 + .4 * np.sin(2 * np.pi * .13 * tt)) + .22 * norm(np.sin(2 * np.pi * 55 * tt) + .6 * np.sin(2 * np.pi * 82.6 * tt)); leaf = norm(filt(R.randn(n), "band", [2200, 7500])) * (.6 + .4 * np.sin(2 * np.pi * .31 * tt)); birds = np.zeros(n)
for _ in range(90): t0 = R.uniform(0, E0); f = R.uniform(2600, 4600); d = R.uniform(.05, .14); q = T(d); x = np.sin(2 * np.pi * (f * q + R.uniform(-4000, 5000) * q * q)) * np.sin(np.pi * q / d); i = int(t0 * SR); [birds.__setitem__(slice(i + int(j * .16 * SR), i + int(j * .16 * SR) + len(x)), x * .8 ** j) for j in range(R.randint(1, 4))]
amb += (hol * mv * .085 + (leaf * .05 + birds * .05) * mp)[:, None]
# เพลง: เปียโน + เครื่องสาย 4 คอร์ด ค่อย ๆ หนาขึ้น แล้วเหลือเปียโนตัวเดียวหลังไม้ตาย
fin = of("final")[0]["t"]; mu = np.zeros((n, 2)); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def mput(x, t, g, pan=0):
    i = int(t * SR); x = x[:max(0, n - i)]; a = (pan + 1) * np.pi / 4; mu[i:i + len(x)] += x[:, None] * np.array([np.cos(a), np.sin(a)]) * g * 1.4
def piano(m, d=3.2, hard=.5): f = hz(m); t = T(d); return fade(sum(np.sin(2 * np.pi * f * h * np.sqrt(1 + .0004 * h * h) * t) * np.exp(-t * (1.1 + .55 * h) * (f / 260) ** .4) * (hard ** (h - 1)) / h ** .5 for h in range(1, 9) if f * h < 15000) + .03 * lp(R.randn(len(t)), 1800) * np.exp(-60 * t), .003, .25)
def strings(m, d, att=.5): t = T(d); f = hz(m); return fade(lp(sum(((f * k * t + .0009 * f / 100 * np.sin(2 * np.pi * 5.1 * t + j)) % 1 - .5) for j, k in enumerate((.9965, 1., 1.0038))), 1500) * .35, min(att, d * .4), min(.5, d * .4))
CH = [(57, 60, 64, 69), (53, 57, 60, 69), (48, 55, 64, 67), (55, 59, 62, 67)]; MEL = [76, 74, 72, 71, 72, 69, 67, 69, 72, 76, 79, 77, 76, 72, 74, 71]; B = .46; bar = B * 4; nb = int(fin / bar) + 1; off = fin - (nb - 1) * bar - bar * 0
off = fin % bar
for b in range(-1, nb):
    t0 = off + b * bar; ch = CH[b % 4]; lv = float(np.clip((t0 - 3) / (fin - 4), 0, 1))
    if t0 < 0 or t0 > fin - .1: continue
    mput(piano(ch[0] - 12, 3.0), t0, .30 + .12 * lv, -.2)
    for j, k in enumerate((0, 1, 2, 3, 2, 1, 2, 3)):
        if t0 > 4.0: mput(piano(ch[k], 1.6, .42), t0 + j * B / 2, .10 + .13 * lv, -.15 + .1 * k)
    for j in range(4):
        if t0 > 2.0 and (lv > .2 or j % 2 == 0): mput(piano(MEL[(b * 4 + j) % 16], 2.6, .5), t0 + j * B, .17 + .12 * lv, .2)
    if lv > .08:
        for k, m_ in enumerate(ch): mput(strings(m_, bar + .5, .35), t0, .06 + .13 * lv, (-.5, -.2, .2, .5)[k])
    if t0 > S[17]:
        for j in range(8): mput(strings(ch[0] - 12, B / 2, .01) * np.exp(-9 * T(B / 2)), t0 + j * B / 2, .20 + .15 * lv)
        mput(sub(52, .8), t0, .32); mput(sub(52, .6), t0 + B * 2, .24)
for j, (dt, m_) in enumerate(((1.3, 76), (2.0, 74), (2.7, 72), (3.5, 69), (4.3, 72), (4.3, 57), (5.0, 76), (5.7, 79), (5.7, 53), (6.5, 77), (7.1, 76), (7.1, 48), (7.9, 72), (8.5, 76))):
    if fin + dt < E0: mput(piano(m_, 3.6, .42), fin + dt, .34, .1)
for k, m_ in enumerate((48, 55, 64, 67)): mput(strings(m_, max(1, E0 + 1 - fin - 4.3), 1.2), fin + 4.3, .11, (-.5, -.2, .2, .5)[k])
ir = np.random.RandomState(3).randn(int(2.4 * SR), 2) * np.exp(-2.9 * T(2.4))[:, None]; ir = filt(ir, "low", 4800); ir /= np.sqrt((ir ** 2).sum(0)); send = wet + mu * .30; rev = np.stack([fftconvolve(send[:, i], ir[:, i])[:n] for i in (0, 1)], 1)
x = filt(dry * .95 + rev * .8 + amb + mu * .62 * (1 - .45 * duck.clip(0, 1))[:, None], "high", 28); x = (x - .32 * filt(x, "low", 110) + .55 * filt(x, "high", 2600))[:N] * .74  # เบสไม่บวม ผ้ากับหมัดคมขึ้น
from scipy.ndimage import minimum_filter1d, uniform_filter1d
L = .80; g = np.minimum(1, L / np.maximum(np.abs(x).max(1), 1e-6)); k = int(.006 * SR); g = uniform_filter1d(minimum_filter1d(g, 2 * k), k); x = np.clip(x * g[:, None], -.84, .84); x = fade(x, .01, 1.4)  # ลิมิตเตอร์มองล่วงหน้า
import wave
with wave.open(sys.argv[3], "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype("<i2").tobytes())
q = [20 * np.log10(np.sqrt((x[int(a * SR):int((a + 2) * SR)] ** 2).mean()) + 1e-9).round(1) for a in np.arange(0, E0 - 2, 2)]; print("dur", N / SR, "rms/2s", [float(v) for v in q])
