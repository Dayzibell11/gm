"""ผสมเสียงทั้งเรื่องจากคิวเหตุการณ์ : python3 tools/mix.py info.json music_dir out.wav
   เอฟเฟกต์ = ไฟล์ของเกมใน SourceArt/Audio + สังเคราะห์เพิ่ม,  เพลง = CC0 (ดู CREDITS.md)"""
import json, os, subprocess, sys
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt
SR = 48000; R = np.random.RandomState(11); HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.join(HERE, "..", "..", "SourceArt", "Audio")
D = json.load(open(sys.argv[1])); MUS = sys.argv[2]; N = int((D["dur"] + .05) * SR); C = D["cues"]; of = lambda *k: [c for c in C if c["kind"] in k]


def load(p, ch=1):
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "<f4").astype(float)
    return x if ch == 1 else x.reshape(-1, 2)
def filt(x, kind, f, o=2): return sosfilt(butter(o, f, kind, fs=SR, output="sos"), x, axis=0)
def T(d): return np.arange(int(d * SR)) / SR
def nz(d): return R.randn(int(d * SR))
def fade(x, a=.004, b=.03):
    x = x.copy(); n, m = max(1, int(a * SR)), max(1, int(b * SR)); w = np.ones(len(x)); w[:n] *= np.linspace(0, 1, n); w[-m:] *= np.linspace(1, 0, m); return x * (w if x.ndim == 1 else w[:, None])
def norm(x): return x / max(1e-9, np.abs(x).max())
def drop(f0, f1, d, k=8): t = T(d); return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-k * t)) / SR)
def sweep(d, f, q=.5):
    """นอยซ์ผ่านแบนด์ที่เลื่อนความถี่ f(u) ; ทำด้วยบล็อกซ้อนกัน"""
    n = int(d * SR); B = 1024; w = np.hanning(B); o = np.zeros(n + B); fr = np.fft.rfftfreq(B, 1 / SR)
    for i in range(0, n, B // 2): c = f(i / n); o[i:i + B] += np.fft.irfft(np.fft.rfft(R.randn(B) * w) * np.exp(-.5 * (np.log2(np.maximum(fr, 20) / c) / q) ** 2)) * w
    return norm(o[:n])


game = {k: norm(load(os.path.join(GA, k + ".wav"))) for k in "band_alarm block break charge ult cheer explode hit_heavy hit_light land lock overload slam step whoosh1 whoosh2 wave jump roll".split()}
sub = lambda f=62, d=1.2, k=3.2: fade(drop(f * 3.2, f * .55, d, 14) * np.exp(-k * T(d)))
crack = lambda d=.16: fade(filt(nz(d), "high", 1600) * np.exp(-34 * T(d)), .0006)
thud = lambda d=.3: fade(np.tanh(2.4 * drop(230, 58, d, 26) * np.exp(-11 * T(d))), .0008)
boom = lambda d=2.4, k=1.9: fade(norm(filt(nz(d), "low", 420) * np.exp(-k * T(d)) * 1.1 + filt(nz(d), "low", 110) * np.exp(-k * .7 * T(d)) * 2.6), .003, .3)
debris = lambda d=1.6, n=46: norm(sum(np.pad(fade(filt(nz(.05), "band", [f := R.uniform(500, 2600), f * 1.7]) * np.exp(-70 * T(.05))), (int(t0 * SR), int(d * SR) + 2400 - int(t0 * SR)))[:int(d * SR) + 2400] * np.exp(-1.6 * t0) * R.uniform(.3, 1) for t0 in R.beta(1.1, 2.4, n) * d))
riser = lambda d, a=220, b=5200: fade(sweep(d, lambda u: a * (b / a) ** u, .45) * (T(d) / d) ** 2.2, .05, .02)
def tone(d, fs, vib=0): t = T(d); return norm(sum(np.sin(2 * np.pi * f * t + vib * np.sin(2 * np.pi * 5 * t + i)) / (i + 1) ** .5 for i, f in enumerate(fs)))
warp = lambda: fade(sweep(.3, lambda u: 5200 * (.12 ** u), .35) * np.sin(np.pi * np.linspace(0, 1, int(.3 * SR))) ** .7, .002)
warpin = lambda: fade(sweep(.22, lambda u: 700 * 8 ** u, .35) * np.linspace(0, 1, int(.22 * SR)) ** 1.5, .002, .01)
punch = lambda: norm(np.pad(thud(), (0, 0)) + np.pad(crack(), (0, int(.3 * SR) - int(.16 * SR))) * .55)
zap = lambda d=.35: fade(np.tanh(filt(nz(d), "band", [900, 7000]) * (R.rand(int(d * SR) // 260 + 1).repeat(260)[:int(d * SR)] > .55) * 2) * np.exp(-6 * T(d)))

dry = np.zeros((N + SR * 6, 2)); wet = np.zeros_like(dry); duck = np.zeros(len(dry))
def put(x, t, g=1., pan=0., rv=.18, dk=0., rate=1.):
    """วางเสียง ; dk = กดเพลงลงชั่วคราว"""
    if rate != 1: x = np.interp(np.arange(0, len(x) - 1, rate), np.arange(len(x)), x)
    i = int(max(0, t) * SR); x = x[:max(0, len(dry) - i)]; a = (np.clip(pan, -1, 1) + 1) * np.pi / 4; s = x[:, None] * np.array([np.cos(a), np.sin(a)]) * g * 1.3; dry[i:i + len(x)] += s; wet[i:i + len(x)] += s * rv
    if dk: n = int(.9 * SR); e = np.exp(-4.2 * T(.9)) * dk; duck[i:i + n] = np.maximum(duck[i:i + n], e[:len(duck[i:i + n])])
def px(c):
    p = c.get("p") or c.get("a") or {}; x = p.get("x", 0); return float(np.clip(x / 5, -.6, .6))

space = lambda t: 87.6 < t < 118.9
for c in C:
    k, t, w, p = c["kind"], c["t"], c.get("pw", 1) or 1, px(c); big = t > 52; v = R.uniform(.93, 1.07)
    if k == "block": put(game["block"], t, .34, p, rate=v); put(punch(), t, .26 + .2 * w, p, dk=.15, rate=1.15 * v)
    elif k == "hit": put(punch(), t, .5 + .25 * w, p, dk=.3, rate=v); put(game["hit_heavy"], t, .34, p, rate=v)
    elif k == "shock":
        put(punch(), t, .58, p, .25, dk=.35 + .1 * min(w, 2), rate=.92 * v); put(sub(58 if big else 70, .9 + .2 * min(w, 3)), t, .34 + .1 * min(w, 3), 0, .1)
        if w >= 1: put(boom(1.2 + .4 * min(w, 3), 2.6), t, .26 + .1 * min(w, 3), p, .35)
        if big: put(crack(.3), t, .22, p, .5)
    elif k == "whiff": put(game["whoosh1"], t - .06, .5, p, rate=v)
    elif k == "skid": put(fade(sweep(c.get("dur", .6), lambda u: 1900 * (.4 ** u), .6) * (1 - T(c.get("dur", .6)) / c.get("dur", .6)), .02), t, .3, p)
    elif k == "land": put(game["land"], t, .55, p); put(thud(), t, .25, p)
    elif k == "gust": put(game["wave"], t, .5, p); put(fade(sweep(1.1, lambda u: 380 * 5 ** np.sin(np.pi * u), .5) * np.sin(np.pi * np.linspace(0, 1, int(1.1 * SR))), .03), t - .1, .55, p, .3)
    elif k == "blade": put(game["whoosh2"], t, .6, p); put(fade(sweep(.9, lambda u: 6400 * (.16 ** u), .3) * np.exp(-3 * T(.9))), t, .5, p, .35)
    elif k == "slam": put(game["slam"], t, .62, p, dk=.6); put(boom(), t, .7, p, .3); put(sub(), t, .6)
    elif k == "spikes": [put(game["break"], t + i * .13, .42, -.1 + i * .12, rate=R.uniform(.8, 1.15)) for i in range(6)]; put(debris(), t + .2, .3, .2)
    elif k == "alarm": [put(game["band_alarm"], t + i * .9, .34 if i < 3 else .2, 0) for i in range(4)]
    elif k == "click": put(game["lock"], t, .8, p, .3); put(fade(tone(.5, [2100, 3150, 4730]) * np.exp(-11 * T(.5))), t, .16, p, .6)
    elif k == "release": put(fade(sweep(.8, lambda u: 5200 * (.2 ** u), .5) * np.exp(-4 * T(.8))), t, .36, p, .4); put(sub(90, .6, 6), t, .22)
    elif k == "bandland": put(boom(3, 1.4), t, .95, .25 * (1 if "Min" in c["who"] else -1), .4, dk=.9); put(sub(46, 2.2, 1.7), t, .9, 0, .15, dk=.9); put(game["slam"], t, .5, rate=.72); put(debris(2.2, 70), t + .12, .4, 0, .35); put(punch(), t, .7, rate=.7)
    elif k == "burst": put(riser(1.1), t - 1.1, .42); put(game["explode"], t, .5, p, .4, dk=.7); put(boom(3.2, 1.2), t, .8, p, .4); put(sub(44, 2.6, 1.4), t, .8); put(game["overload"], t + .05, .28, p, .4)
    elif k == "vanish": put(warp(), t - .03, .34, p, .3, rate=v)
    elif k == "appear": put(warpin(), t - .2, .26, p, .3, rate=v); put(crack(.1), t, .1, p, .3)
    elif k == "launch": put(game["jump"], t, .4); put(boom(2, 1.8), t, .6, 0, .35, dk=.5); put(fade(sweep(1.5, lambda u: 260 * 9 ** u, .6) * np.exp(-1.8 * T(1.5))), t, .55, 0, .4)
    elif k == "crater": put(fade(sweep(1.3, lambda u: 2600 * (.16 ** u), .5) * (T(1.3) / 1.3) ** 1.5, .05, .01), t - 1.3, .7); put(game["explode"], t, .7, rate=.7, rv=.5, dk=.95); put(boom(4.5, .8), t, 1.15, 0, .5); put(sub(38, 3.4, 1.), t, 1.1); put(debris(3, 110), t + .25, .5, 0, .4)
    elif k == "ignite": put(riser(.8), t - .8, .35); put(game["ult"] if "ult" in game else game["overload"], t, .45, 0, .4); put(boom(2.6, 1.4), t, .7, 0, .4, dk=.6); put(sub(50, 2), t, .6)
    elif k == "cosmic": put(riser(1, 160, 7000), t - 1, .42, p); put(boom(4, .9), t, .9, p, .6, dk=.8); put(sub(36, 3, 1.1), t, .95); put(fade(tone(3, [110, 165, 220, 330, 440, 660], .6) * np.exp(-1.1 * T(3)), .01), t, .3, p, .9)
    elif k == "moonhit": put(punch(), t, .9, 0, .5, dk=.9, rate=.6); put(boom(4, .9), t, 1, 0, .6); put(sub(34, 3, 1), t, 1)
    elif k == "moonburst": put(boom(5, .7), t, 1.15, 0, .7, dk=1); put(game["explode"], t, .7, rate=.55, rv=.6); put(sub(30, 4, .8), t, 1.1); put(debris(4, 170), t + .1, .6, 0, .7)
    elif k == "asteroids": put(debris(2.4, 90), t, .4, 0, .6); put(fade(sweep(2, lambda u: 300 * 3 ** np.sin(np.pi * u), .6), .5, .8), t, .3, 0, .5)
    elif k == "charge": d = c.get("dur", 3); put(riser(d, 90, 2600), t, .5, -.3 if c["who"] == "Pokpong" else .3, .4); put(fade(np.sin(2 * np.pi * np.cumsum(60 * 3.4 ** (T(d) / d)) / SR) * (T(d) / d) ** 1.4, .1, .05), t, .34)
    elif k == "lock": put(boom(5, .7), t, 1.1, 0, .6, dk=1); put(game["hit_heavy"], t, .8, rate=.6, rv=.6); put(sub(32, 4, .8), t, 1.1); d = 2.75; put(fade(tone(d, [55, 82.5, 110, 111.3, 220.7], 2) * (.35 + .65 * (T(d) / d) ** 2), .3, .04), t + .1, .5, 0, .4); put(riser(d, 140, 8000), t + .1, .7, 0, .4); [put(zap(), t + .25 + i * .27, .3, R.uniform(-.7, .7), .5) for i in range(9)]
    elif k == "supernova": put(boom(6, .55), t, 1.35, 0, .8, dk=1); put(sub(28, 5, .6), t, 1.3); put(game["explode"], t, .8, rate=.45, rv=.8); put(fade(sweep(4, lambda u: 5200 * (.05 ** u), .9) * np.exp(-.9 * T(4)), .01, .5), t, .8, 0, .8)
    elif k == "bump": put(thud(), t, .5, 0, .2, rate=1.25); put(game["hit_light"], t, .3); put(fade(tone(2.2, [587.3, 880, 1174.7]) * np.exp(-2 * T(2.2))), t, .12, 0, .9)
# คนดู : ฮือฮาช่วงแรก เงียบตอนปลด แล้วเฮตอนพลังระเบิด / จบ
ch = game["cheer"]
for t, g in ((.4, .18), (5.5, .1), (11.3, .2), (16.5, .2), (23.3, .24), (25.2, .18), (34.4, .2), (53, .22), (57.4, .22), (82.3, .16), (124.8, .22), (126.8, .24)): put(fade(ch, .35, .8), t, g, .2 * np.sin(t), .5)
for s in C:  # เสียงเท้าวิ่งเบา ๆ จากคลิป
    if s["kind"] == "shot" and s["take"] in ("clash", "kick", "fists"): [put(game["step"], s["t"] + .18 + i * .31, .2, .2 * (-1) ** i, rate=R.uniform(.9, 1.1)) for i in range(3)]
# ลมพื้นหลัง / เสียงครางของอวกาศ / ออร่า
def bed(x, a, b, g, fi=.6, fo=.6):
    n = int((b - a) * SR); x = np.tile(x, int(np.ceil(n / len(x))))[:n]; i = int(a * SR); dry[i:i + n] += fade(x, fi, fo)[:, None] * g
wind = norm(filt(nz(12), "band", [180, 900], 1)) * (.6 + .4 * np.sin(2 * np.pi * T(12) / 6)); rum = norm(filt(nz(12), "low", 130)); au = norm(filt(nz(8), "band", [60, 380], 1)) * (.75 + .25 * np.sin(2 * np.pi * 11 * T(8)))
bed(wind, 0, 40.4, .10, 1); bed(rum, 40.4, 52.6, .22, 1.5); bed(wind, 66, 78, .28); bed(au, 52.7, 78, .15); bed(au, 80.8, 84.4, .2); bed(fade(sweep(4, lambda u: 200 * 12 ** u, .6), .3, .8), 84.2, 88.1, .42); bed(tone(8, [41.2, 61.7, 82.4, 82.9]), 87.8, 118.8, .07, 1.5); bed(au, 91.8, 117, .15); bed(wind, 119.4, 130.2, .07, 2, 2)

mu = np.zeros_like(dry); M = {k: load(os.path.join(MUS, f), 2) for k, f in dict(pursuit="pursuit.wav", choir="choir.mp3", battle="battle.mp3", heavy="heavy.mp3").items()}
def song(k, src, a, b, g, fi=.05, fo=.6):
    n = int((b - a) * SR); i = int(src * SR); x = M[k][i:i + n]; j = int(a * SR); mu[j:j + len(x)] += fade(x, fi, fo) * g
pb = lambda k, t0: t0 + int(np.argmax(np.abs(M[k][int(t0 * SR):int((t0 + .4) * SR)]).sum(1))) / SR - .01
B2 = [c["t"] for c in of("burst")]
song("heavy", 0, 0, 8.9, .8, .8, .25); song("battle", 0, 8.72, 36.2, .5, .01, 1.0)
song("choir", 16, 40.2, 53.4, .8, 1.5, .5)
song("pursuit", pb("pursuit", 19.9), B2[0] + .15, 77.5, .62, .02, .35)
song("choir", 0, 82.2, 92.2, .85, 1.2, .5); song("pursuit", pb("pursuit", 75.9), of("cosmic")[0]["t"], 109.9, .62, .02, .5); song("choir", 10, of("cosmic")[0]["t"], 109.9, .4, .5, .5)
song("choir", 41.5, 109.5, 117.2, 1.05, .4, .03); song("choir", 70.5, 119.6, 130.25, .8, 1.8, 2.2)
mu *= (1 - .72 * np.maximum(duck, 0))[:, None]

ir = R.randn(int(2.6 * SR), 2) * np.exp(-2.6 * T(2.6))[:, None]; ir = filt(filt(ir, "low", 5200), "high", 160); ir /= np.sqrt((ir ** 2).sum(0))
W = np.stack([fftconvolve(wet[:, k], ir[:, k])[:len(dry)] for k in (0, 1)], 1)
sfx = dry + W * .8
hold = np.ones(len(dry)); i = int((of("lock")[0]["t"] + 2.78) * SR); j = int(of("supernova")[0]["t"] * SR); hold[i:j] = .04; hold = np.convolve(hold, np.ones(900) / 900, "same")  # ความเงียบก่อนซูเปอร์โนวา
x = ((sfx * .62 + mu) * hold[:, None])[:N]; x = filt(x, "high", 26); x = np.tanh(x * .95) / np.tanh(.95) * .5; x = fade(x, .02, .8)
import wave
pk = np.abs(x).max(); x = x / max(pk, 1e-9) * .89
with wave.open(sys.argv[3], "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype("<i2").tobytes())
e = [20 * np.log10(np.sqrt((x[k * SR * 5:(k + 1) * SR * 5] ** 2).mean()) + 1e-6) for k in range(int(D["dur"] // 5))]; print("dur %.2f peak %.2f  rms/5s dB:" % (len(x) / SR, np.abs(x).max()), " ".join("%.0f" % v for v in e))
print("เพลง/เอฟเฟกต์ dB:", " ".join("%.0f" % (20 * np.log10((np.sqrt((mu[k * SR * 5:(k + 1) * SR * 5] ** 2).mean()) + 1e-6) / (np.sqrt(((sfx * .62)[k * SR * 5:(k + 1) * SR * 5] ** 2).mean()) + 1e-6))) for k in range(int(D["dur"] // 5))))
