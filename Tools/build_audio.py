"""สังเคราะห์เสียงเอฟเฟกต์และเพลงทั้งหมดด้วย numpy (ไม่มีลิขสิทธิ์ภายนอก)"""
import numpy as np, os, wave
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SourceArt", "Audio"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)
T = lambda d: np.arange(int(SR * d)) / SR
noise = lambda d: rng.uniform(-1, 1, int(SR * d))
def env(n, a=.005, k=6): t = np.arange(n) / n; e = np.exp(-k * t); m = max(1, int(a * SR)); e[:m] *= np.linspace(0, 1, m); e[-200:] *= np.linspace(1, 0, 200); return e
def lp(x, fc):  # low-pass แบบ FFT
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / (1 + (f / fc) ** 4) ** .5, len(x))
def bp(x, lo, hi): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * np.exp(-((np.log(np.maximum(f, 1)) - np.log((lo * hi) ** .5)) / (np.log(hi / lo) / 2)) ** 2), len(x))
def sweep(f0, f1, d, k=1): t = T(d) / d; f = f0 * (f1 / f0) ** (t ** k); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def save(name, x, g=.85, st=None):
    x = np.tanh(x * 1.1); x = x / max(1e-6, np.abs(x).max()) * g
    y = np.stack([x, x if st is None else st], 1) if st is not None else x[:, None]
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w: w.setnchannels(y.shape[1]); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype("<i2").tobytes())
def pad(*xs): n = max(map(len, xs)); return sum(np.pad(x, (0, n - len(x))) for x in xs)
def whoosh(d, lo, hi): n = noise(d); t = np.linspace(0, 1, len(n)); return bp(n, lo, hi) * np.sin(np.pi * t ** .7) ** 2
def thump(f, d, k=7): return sweep(f, f * .35, d, .5) * env(int(SR * d), .001, k)
def crack(d, lo, k=9): n = noise(d); return (n - lp(n, lo)) * env(len(n), .001, k)

def sfx():
    save("ui_move", sweep(900, 1100, .05) * env(int(SR * .05)), .35); save("ui_ok", pad(sweep(700, 720, .12) * env(int(SR * .12)), np.pad(sweep(1050, 1060, .18) * env(int(SR * .18)), (2600, 0))), .45); save("ui_back", sweep(600, 380, .13) * env(int(SR * .13)), .4)
    save("step", thump(120, .09) * .7 + lp(crack(.09, 500, 14), 3500) * .5, .3); save("jump", whoosh(.22, 300, 1500), .4); save("land", thump(95, .2) + lp(crack(.2, 300), 2000) * .4, .55)
    save("whoosh1", whoosh(.18, 700, 3800), .45); save("whoosh2", whoosh(.28, 350, 2400), .55); save("roll", whoosh(.4, 200, 1400) + np.pad(thump(80, .2), (6000, int(SR * .4) - 6000 - int(SR * .2))) * .5, .5)
    save("hit_light", pad(thump(190, .16), crack(.08, 1200) * .7, bp(noise(.12), 500, 1500) * env(int(SR * .12)) * 1.5), .75); save("hit_heavy", pad(thump(110, .42, 5), crack(.14, 900) * .9, lp(noise(.3), 900) * env(int(SR * .3)) * 1.4), .95)
    save("block", pad(sum(np.sin(2 * np.pi * f * T(.3)) * a for f, a in ((880, .5), (1330, .4), (2210, .3))) * env(int(SR * .3), .001, 12), thump(150, .18)), .7); save("robot_hit", pad(sum(np.sin(2 * np.pi * f * T(.25)) for f in (523, 811, 1290)) * .3 * env(int(SR * .25), .001, 10), crack(.1, 1500), thump(140, .2)), .75)
    save("shoot", pad(whoosh(.24, 500, 5000), sweep(900, 160, .2) * env(int(SR * .2)) * .6), .65); save("wave", pad(whoosh(.7, 120, 1800) * 1.4, sweep(240, 45, .6) * env(int(SR * .6), .01, 4)), .85); save("slam", pad(thump(75, .9, 4) * 1.5, lp(noise(.8), 1100) * env(int(SR * .8), .001, 6), crack(.2, 700)), .98)
    t = T(.9); save("charge", np.sin(2 * np.pi * np.cumsum(90 + 700 * (t / .9) ** 2) / SR) * (t / .9) * (1 + .5 * np.sin(2 * np.pi * 26 * t)) + bp(noise(.9), 800, 5000) * (t / .9) ** 2, .6)
    save("ult", pad(thump(60, 1.6, 3.2) * 1.6, lp(noise(1.6), 2200) * env(int(SR * 1.6), .002, 4), sweep(1500, 80, 1.1) * env(int(SR * 1.1), .01, 4) * .5), .98)
    t = T(.62); save("band_alarm", np.sign(np.sin(2 * np.pi * np.where((t * 8).astype(int) % 2, 1320, 990) * t)) * .5 * np.where(t % .125 < .1, 1, 0), .38); t = T(1.2); save("overload", (np.sign(np.sin(2 * np.pi * 58 * t)) * .5 + noise(1.2) * (rng.random(len(t)) > .6)) * (np.sin(2 * np.pi * 17 * t) > -.3) * env(len(t), .001, 2), .6)
    save("drone_fire", sweep(1900, 320, .17) * env(int(SR * .17)) + np.sign(sweep(950, 160, .17)) * .3 * env(int(SR * .17)), .5); save("explode", pad(lp(noise(1.0), 1500) * env(int(SR * 1.0), .001, 5) * 1.5, thump(85, .7, 5), crack(.3, 1500) * .5), .92); save("telegraph", pad(sweep(420, 860, .32) * env(int(SR * .32), .02, 2) * .7, np.sign(sweep(210, 430, .32)) * .2), .5)
    save("roar", (np.sign(np.sin(2 * np.pi * np.cumsum(70 + 30 * np.sin(2 * np.pi * 9 * T(1.3))) / SR)) * .6 + lp(noise(1.3), 1400) * .9) * np.sin(np.pi * np.linspace(0, 1, int(SR * 1.3)) ** .5), .85); save("break", pad(crack(.35, 900, 7), *[np.pad(crack(.08, 2000), (int(SR * x), 0)) * .5 for x in (.08, .14, .21, .3)], thump(130, .15)), .75)
    save("rescue", pad(*[np.pad(np.sin(2 * np.pi * f * T(.45)) * env(int(SR * .45), .004, 6), (int(SR * .09 * i), 0)) for i, f in enumerate((523, 659, 784, 1047))]), .55); save("fail", pad(*[np.pad(np.sin(2 * np.pi * f * T(.5)) * env(int(SR * .5)), (int(SR * .16 * i), 0)) for i, f in enumerate((440, 392, 311))]), .5)
    n = noise(2.4); t = np.linspace(0, 1, len(n)); save("cheer", bp(n, 500, 2600) * (1 + .4 * np.sin(2 * np.pi * 7.3 * T(2.4))) * np.sin(np.pi * t ** .5) ** 1.2, .5); save("lock", sweep(1500, 1900, .07) * env(int(SR * .07)), .35)

def note(f, d, kind):
    t = T(d); n = len(t)
    if kind == "pluck": return (np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t) * np.exp(-6 * t) + .2 * np.sin(6 * np.pi * f * t) * np.exp(-9 * t)) * env(n, .003, 5)
    if kind == "bass": return lp(np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sin(2 * np.pi * f * t), 420) * env(n, .004, 2.2)
    if kind == "saw": return lp(sum(2 * ((f * dt * t) % 1) - 1 for dt in (.994, 1, 1.006)) / 3, 2600) * env(n, .008, 2)
    if kind == "pad": return lp(sum(2 * ((f * dt * t) % 1) - 1 for dt in (.996, 1.004)) / 2, 900) * np.sin(np.pi * np.linspace(0, 1, n)) ** .5
M = lambda m: 440 * 2 ** ((m - 69) / 12)
def song(name, bpm, bars, chords, lead, drums, style):
    b = 60 / bpm; L = int(SR * b * 4 * bars); x = np.zeros(L + SR * 3)
    def put(s, at, g): i = int(at * SR); x[i:i + len(s)] += s[:len(x) - i] * g
    kick, sn, hat = thump(130, .22, 6) * 1.2, pad(crack(.16, 900, 8), thump(210, .1)) * .7, crack(.05, 5000, 10)
    for bar in range(bars):
        c = chords[bar % len(chords)]; t0 = bar * 4 * b
        for m in c: put(note(M(m), 4 * b * 1.05, "pad"), t0, .13)
        for k in range(8): put(note(M(c[0] - 12 + (12 if (k % 4 == 3) else 0)), b * .5, "bass"), t0 + k * b * .5, .34 if style != "calm" or k in (0, 3, 4, 6) else 0)
        for k in range(16):
            d = drums
            if d["k"][k] == "x": put(kick, t0 + k * b / 4, .75)
            if d["s"][k] == "x": put(sn, t0 + k * b / 4, .5)
            if d["h"][k] == "x": put(hat, t0 + k * b / 4, .16)
        for k, s in enumerate(lead[bar % len(lead)]):
            if s is not None: put(note(M(s), b * (.9 if style == "calm" else .5), "pluck" if style == "calm" else "saw"), t0 + k * b / 2, .26 if style == "calm" else .2)
    x[:SR * 3] += x[L:L + SR * 3]; x = x[:L]; d = int(.013 * SR); save(name, x, .6)
N = None
def music():
    song("bgm_campus", 100, 8, [(60, 64, 67, 71), (57, 60, 64, 67), (53, 57, 60, 64), (55, 59, 62, 65)], [[79, N, 76, 74, N, 72, 74, N], [76, N, 72, N, 69, 72, 74, 76], [N, 77, 76, 72, N, 69, 72, N], [74, N, 71, 74, 79, N, 74, N]], dict(k="x.....x.x.......", s="....x.......x...", h="x.x.x.x.x.x.x.xx"), "calm")
    song("bgm_town", 138, 16, [(50, 53, 57), (50, 53, 57), (46, 50, 53), (48, 52, 55)], [[62, N, 65, 62, N, 69, 67, 65], [62, N, 65, N, 72, N, 69, N], [70, N, 69, 65, N, 62, 65, N], [67, N, 64, 67, 72, 71, 67, N]], dict(k="x...x...x...x.x.", s="....x.......x...", h="x.xxx.xxx.xxx.xx"), "drive")
    song("bgm_boss", 164, 16, [(45, 52, 57), (45, 52, 57), (41, 48, 53), (43, 50, 55)], [[69, 69, 72, 69, 76, N, 74, 72], [69, N, 72, 76, 81, N, 79, 76], [77, 76, 72, N, 69, 72, 77, N], [79, N, 74, 71, 74, 79, 83, N]], dict(k="x..x..x.x..x..x.", s="....x.......x..x", h="xxxxxxxxxxxxxxxx"), "drive")
if __name__ == "__main__": sfx(); music(); print(len(os.listdir(OUT)), "files")
