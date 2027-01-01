"""เสียงของคัต genga : python3 tools/mix_g.py info.json music_dir out.wav"""
import os, sys
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mix.py")).read(); exec(_s[:_s.index("\nspace = lambda")])
S = {c["i"]: c["t"] for c in of("shot")}; E0 = D["dur"]; lp = lambda x, f: filt(x, "low", f)
for c in C:
    k, t, w = c["kind"], c["t"], c.get("pw", 1) or 1; v = R.uniform(.93, 1.07); p = R.uniform(-.25, .25)
    if k == "shock": put(punch(), t, .62, p, .22, dk=.4, rate=.92 * v); put(sub(64, 1.1), t, .42, 0, .1); put(crack(.25), t, .22, p, .4); put(game["hit_heavy"], t, .3, p, rate=v); put(fade(sweep(.16, lambda u: 900 * 4 ** u, .5) * T(.16) / .16), t - .16, .34, p)
    elif k == "smash": put(boom(2.4, 1.7), t, .75, 0, .35, dk=.6); put(debris(2.0, 70), t + .03, .42, 0, .3); put(game["explode"], t, .45); put(sub(50, 1.6), t, .55)
    elif k == "splash": put(fade(lp(nz(1.6), 1500) / 3 * np.exp(-3.2 * T(1.6)), .002, .2), t, .7, 0, .5, dk=.9); put(sub(44, 1.8), t, .5)
    elif k == "wake": put(sub(48, 1.3), t, .6, dk=.5); put(fade(tone(.9, [1318, 1976, 2637]) * np.exp(-5 * T(.9))), t, .16, 0, .8)
    elif k == "clap": put(crack(.14), t, .6, 0, .9, dk=.8); put(thud(.3), t, .5, 0, .6, rate=1.5); put(sub(56, 1.6), t, .55, 0, .3); put(fade(tone(2.0, [440, 660, 1108]) * np.exp(-2.0 * T(2.0)), .005, .3), t, .12, 0, .9)
    elif k == "burst": put(game["band_alarm"][:int(.25 * SR)], t - .25, .12); put(game["break"], t, .6, 0, .4); put(boom(2.6, 1.5), t, .7, 0, .4, dk=.5); put(sub(46, 2.0), t, .7); put(crack(.3), t, .45, 0, .5); put(zap(.6), t + .05, .16, .2); put(game["wave"], t, .35)
    elif k == "lock": put(crack(.3), t, .7, 0, .9, dk=1.); put(punch(), t, .9); put(boom(3.2, 1.2), t, .85, 0, .6); put(sub(42, 2.8, 1.6), t, .95); put(debris(2.2, 60), t + .3, .25, 0, .4)
# วิ่ง + ลม
for i in range(11): put(game["step"], S[0] + .08 + i * .165, .30, (-1) ** i * .3, rate=R.uniform(.9, 1.1)); put(debris(.3, 6), S[0] + .1 + i * .165, .10, (-1) ** i * .4)
wind = lambda d, a, b, g=1: fade(sweep(d, lambda u: a * (b / a) ** u, .7), .08, .12) * g
put(wind(3.7, 500, 1100), S[0], .20); put(wind(1.0, 400, 3200) * (T(1.0) ** 2), S[2], .55); put(riser(.9), S[2] + .08, .25); put(wind(2.0, 2400, 500), S[4], .30)
for i in range(6): put(warp(), S[9] + i * .78 + .1, .20, (-1) ** i * .5); put(warpin(), S[9] + i * .78 - .1, .14, (-1) ** i * -.4)
put(wind(5.0, 700, 1700), S[9], .15); put(riser(1.0), S[11], .55); put(game["charge"], S[11], .3); put(debris(2.6, 50), S[7] + .7, .16, 0, .3); put(fade(lp(nz(2.9), 130) * 2, .5, .1), S[7], .30); put(riser(.8, 300, 3800), S[8] - .78, .30)
# ใต้น้ำ
uw = S[7] - S[5]; put(fade(norm(lp(nz(uw), 170)) * (1 + .3 * np.sin(2 * np.pi * .4 * T(uw))), .25, .25), S[5], .34)
for i in range(38): d = R.uniform(.04, .13); f = R.uniform(280, 900); t = T(d); put(fade(np.sin(2 * np.pi * (f * t + f * 2.2 * t * t)), .004, .02), S[5] + R.uniform(.1, uw - .2), R.uniform(.02, .10), R.uniform(-.7, .7), .6)
for t0 in (.5, 1.45, 2.4, 3.2): put(lp(thud(.3), 160), S[5] + t0, .9, 0, .2); put(lp(thud(.3), 160), S[5] + t0 + .2, .6, 0, .2)
# เพลง : ท่อนเร็ว -> อู้ใต้น้ำ -> เงียบก่อนประกบมือ -> ระเบิดเต็มวง
m = norm(load(os.path.join(MUS, "battle.mp3"), 2)); h = norm(load(os.path.join(MUS, "heavy.mp3"), 2)); ch = norm(load(os.path.join(MUS, "choir.mp3"), 2)); mu = np.zeros((len(dry), 2))
def music(x, src, t0, t1, g, a=.02, b=.2): n = int((t1 - t0) * SR); i = int(t0 * SR); q = x[int(src * SR):int(src * SR) + n]; mu[i:i + len(q)] += fade(q, a, b) * g
def loud(x): e = np.convolve((x ** 2).mean(1), np.ones(SR // 2) / (SR // 2), "same")[::SR // 10]; return e
def best(x, d, skip=3): e = loud(x); k = int(d * 10); s = np.convolve(e, np.ones(k), "valid"); on = np.maximum(0, e[1:] - e[:-1]); i = skip * 10 + int(np.argmax(s[skip * 10:])); j = max(0, i - 10) + int(np.argmax(on[max(0, i - 10):i + 10])); return j / 10
b0 = best(m, S[5]); music(m, b0, 0, S[5], .42); music(lp(m, 320), b0 + S[5], S[5], S[7] - .1, .55, .2, .3); music(ch, 4, S[7], S[8] + .1, .34, .6, .1); h0 = best(h, S[13] - S[8] + 2); music(h, h0, S[8] + .16, S[12], .48, .01, .05); music(ch, 20, S[13], E0 + 1, .30, .4, 1.6)
n = len(dry); du = np.maximum.accumulate(duck[::-1])[::-1] * 0 + duck; ir = np.random.RandomState(3).randn(int(1.9 * SR), 2) * np.exp(-3.6 * T(1.9))[:, None]; ir = filt(ir, "low", 5200); ir /= np.sqrt((ir ** 2).sum(0)); rev = np.stack([fftconvolve(wet[:, i], ir[:, i])[:n] for i in (0, 1)], 1)
x = filt(dry + rev * .8 + mu * (1 - .6 * du.clip(0, 1))[:, None], "high", 28); x = np.tanh(x * 1.05)[:N]; x = fade(x, .005, 1.1); x = x / np.abs(x).max() * .89
import wave
with wave.open(sys.argv[3], "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype("<i2").tobytes())
print("dur", N / SR, "rms dB", 20 * np.log10(np.sqrt((x ** 2).mean())))
