"""สร้าง texture PBR แบบ tile ได้ทั้งหมดของเมืองแฟนตาซี (numpy ล้วน ไม่ใช้ภาพจากภายนอก)
ได้ไฟล์ T_FC_<ชื่อ>_BC (สี / alpha), _N (normal แบบ DirectX สำหรับ Unreal), _ORM (AO, Roughness, Metallic)
ใช้: python3 Tools/fantasy_city/textures.py [ชื่อ ...]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "SourceArt", "FantasyCity", "Textures")
N = 1024
Y, X = np.mgrid[0:N, 0:N].astype(np.float32) / N
TEX = {}


def tex(size, **kw):
    """size = หนึ่งแผ่นกว้างกี่เมตร"""
    def d(fn):
        TEX[fn.__name__] = (fn, size, kw); return fn
    return d


# ---------------------------------------------------------------- เครื่องมือ (ทุกตัววนขอบได้)
def rng(s): return np.random.default_rng(s)
def norm(a): return (a - a.min()) / (np.ptp(a) + 1e-9)
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(a, s): return gaussian_filter(a, s, mode="wrap")


def noise(seed, lo=2, hi=200, beta=1.6, ax=1.0, ay=1.0):
    """noise เชิงสเปกตรัม: ลวดลายละเอียด lo..hi รอบต่อแผ่น, ax/ay ยืดทิศทาง"""
    f = np.fft.fftfreq(N, 1 / N); fy, fx = np.meshgrid(f, f, indexing="ij")
    k = np.sqrt((fx * ax) ** 2 + (fy * ay) ** 2)
    amp = np.where((k >= lo) & (k <= hi), np.maximum(k, 1) ** -beta, 0)
    a = np.real(np.fft.ifft2(np.fft.fft2(rng(seed).standard_normal((N, N))) * amp))
    a = (a - a.mean()) / (a.std() + 1e-9)
    return np.clip(a * .2 + .5, 0, 1).astype(np.float32)


def warp(a, dx, dy):
    return map_coordinates(a, [(Y + dy) * N, (X + dx) * N], order=1, mode="grid-wrap")


def voronoi(n, seed, wx=0, wy=0, sx=1, sy=1, jitter=1.0):
    """คืน (ระยะถึงรอยต่อ, id, F1) ; n = เซลล์ต่อด้าน"""
    r = rng(seed); nx, ny = int(n * sx), int(n * sy)
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    p = np.stack([((gx + .5 + (gy % 2) * .5 + (r.random(gx.shape) - .5) * jitter) / nx).ravel() % 1, ((gy + .5 + (r.random(gx.shape) - .5) * jitter) / ny).ravel() % 1], 1)
    asp = np.array([sx, sy]); t = cKDTree(p * asp, boxsize=asp)
    q = np.stack([((X + wx) % 1).ravel() * sx, ((Y + wy) % 1).ravel() * sy], 1) % asp
    d, i = t.query(q, k=2)
    return ((d[:, 1] - d[:, 0]) * n * .5).reshape(N, N), i[:, 0].reshape(N, N), (d[:, 0] * n).reshape(N, N)


def bricks(cols, rows, seed, jit=0.0, off=.5, wx=0, wy=0):
    """คืน (ระยะถึงขอบ x, y เป็นสัดส่วนของแผ่น, id, u, v)"""
    r = rng(seed); yy = ((Y + wy) % 1) * rows; row = np.floor(yy).astype(int) % rows; v = yy - np.floor(yy)
    shift = (np.arange(rows) % 2) * off + (r.random(rows) - .5) * jit
    cuts = (np.arange(cols)[None] + (r.random((rows, cols)) - .5) * jit) / cols
    xx = (X + wx + shift[row] / cols) % 1
    c = cuts[row]; k = np.zeros((N, N), int) - 1
    for j in range(cols): k += (xx >= c[..., j])
    nxt = np.take_along_axis(c, ((k + 1) % cols)[..., None], -1)[..., 0]; cur = np.take_along_axis(c, (k % cols)[..., None], -1)[..., 0]
    left = (xx - cur) % 1; right = (nxt - xx) % 1
    return np.minimum(left, right), np.minimum(v, 1 - v) / rows, row * cols + (k % cols), left / (left + right + 1e-9), v


def pick(ids, seed, lo=0., hi=1.):
    return (rng(seed).random(ids.max() + 1) * (hi - lo) + lo).astype(np.float32)[ids]


def hexc(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def ramp(t, *cols):
    """ไล่สีตาม t 0..1"""
    c = np.stack([hexc(x) for x in cols]); t = np.clip(t, 0, 1) * (len(cols) - 1); i = np.minimum(t.astype(int), len(cols) - 2); f = (t - i)[..., None]
    return c[i] * (1 - f) + c[i + 1] * f


def mix(a, b, t):
    t = np.asarray(t); t = t[..., None] if t.ndim == 2 else t
    return a * (1 - t) + (hexc(b) if isinstance(b, str) else b) * t


def shade(c, h, ao=.5, wear=.16, s=9):
    """ลงเงาร่องและขอบสว่างแบบงานเพนต์มือ"""
    cav = blur(h, s) - h; e = h - blur(h, 3)
    return np.clip(c * (1 - np.clip(cav * 3, 0, 1) * ao)[..., None] + np.clip(e * 6, 0, 1)[..., None] * wear, 0, 1)


def save(name, c, h, size, depth, rough, metal=0., alpha=None, nblur=.7):
    """depth = ความลึกของ height 0..1 เป็นเมตร"""
    os.makedirs(OUT, exist_ok=True)
    h = blur(h.astype(np.float32), nblur); px = size / N
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * depth / (2 * px); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * depth / (2 * px)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)  # รูปแกน y ลงล่าง = DirectX
    ao = np.clip(1 - np.clip((blur(h, 12) - h) * 2.2, 0, 1) * .8, 0, 1)
    b = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    orm = np.stack([ao, np.broadcast_to(rough, h.shape), np.broadcast_to(metal, h.shape)], -1)
    p = os.path.join(OUT, "T_FC_" + name)
    if alpha is None: Image.fromarray(b(c)).save(p + "_BC.jpg", quality=92, subsampling=0)
    else: Image.fromarray(np.dstack([b(c), b(alpha)])).save(p + "_BC.png", optimize=True)
    Image.fromarray(b(n * .5 + .5)).save(p + "_N.jpg", quality=93, subsampling=0)
    Image.fromarray(b(orm)).save(p + "_ORM.jpg", quality=88)


# ---------------------------------------------------------------- หิน / ถนน
@tex(3.0)
def Cobble(s):
    w1, w2 = (noise(1, 2, 12) - .5) * .05, (noise(2, 2, 12) - .5) * .05
    e, i, f = voronoi(11, 3, w1, w2, jitter=.75); dome = sm(.02, .34, e) * (1 - f ** 2 * .22); g = noise(4, 6, 220, 1.3)
    h = dome * (.75 + .25 * pick(i, 5)) + (g - .5) * .16 * sm(.05, .2, e)
    c = ramp(pick(i, 6) * .75 + g * .25, "#6f6a68", "#8d8680", "#a59a8b", "#8b8f97", "#b0a694"); c = mix(c, "#4b4436", 1 - sm(.0, .13, e))
    c = mix(c, "#6d7a3c", (1 - sm(.03, .17, e)) * sm(.5, .62, noise(7, 2, 30)) * .8)
    save("Cobble", shade(c, h), h, s, .05, .82 - .22 * dome * g)


@tex(4.0)
def Flagstone(s):
    w1, w2 = (noise(11, 3, 40) - .5) * .012, (noise(12, 3, 40) - .5) * .012
    ex, ey, i, u, v = bricks(4, 5, 13, .45, .5, w1, w2); e = np.minimum(ex, ey) * s; g = noise(14, 4, 240, 1.35)
    top = sm(.006, .045, e); h = top * (.8 + .2 * pick(i, 15)) + (g - .5) * .14 * top
    c = ramp(pick(i, 16) * .6 + g * .4, "#a8987f", "#c2b193", "#b9b2a4", "#d0c0a0", "#a59f97"); c = mix(c, "#5c5342", 1 - sm(.0, .028, e))
    c = mix(c, "#7c8348", (1 - sm(.01, .05, e)) * sm(.52, .64, noise(17, 2, 24)) * .75)
    save("Flagstone", shade(c, h), h, s, .035, .78 - .2 * g * top)


def masonry(name, s, seed, cols, rows, pal, mortar, depth=.06, jit=.5, moss=None, rag=1.0):
    w1, w2 = (noise(seed, 3, 50) - .5) * .014 * rag, (noise(seed + 1, 3, 50) - .5) * .014 * rag
    ex, ey, i, u, v = bricks(cols, rows, seed + 2, jit, .5, w1, w2); e = np.minimum(ex, ey) * s; g = noise(seed + 3, 3, 240, 1.25); chip = noise(seed + 4, 5, 60, 1.2)
    top = sm(.008 * rag, .05 * rag, e + (chip - .5) * .03 * rag); h = top * (.66 + .34 * pick(i, seed + 5)) + (g - .5) * .3 * top + (v - .5) * .05 * top
    c = ramp(pick(i, seed + 6) * .6 + g * .4, *pal); c = mix(c, mortar, 1 - sm(.0, .035 * rag, e))
    if moss: c = mix(c, moss, sm(.56, .7, noise(seed + 7, 2, 60, 1.3)) * .55 * (1.2 - top * .6))
    save(name, shade(c, h, .6), h, s, depth, .86 - .12 * g)


@tex(3.2)
def StoneWall(s): masonry("StoneWall", s, 21, 5, 8, ("#77797e", "#92938f", "#a7a292", "#878b93", "#b3ad9e"), "#57534b", moss="#7b8257")


@tex(3.2)
def Sandstone(s): masonry("Sandstone", s, 31, 5, 9, ("#cf9f62", "#e0b679", "#eac78e", "#d5aa72", "#f0d3a0"), "#a97c4b", .035, .35)


@tex(2.0)
def Brick(s): masonry("Brick", s, 41, 8, 24, ("#8e4431", "#a8573c", "#b96a49", "#984b3b", "#7c3c31"), "#a89a86", .03, .15, rag=.3)


@tex(3.0)
def Fieldstone(s):
    w1, w2 = (noise(51, 2, 20) - .5) * .05, (noise(52, 2, 20) - .5) * .05
    e, i, f = voronoi(8, 53, w1, w2, 1, 1.35, .95); g = noise(54, 4, 240, 1.25); top = sm(.03, .26, e)
    h = top * (.6 + .4 * pick(i, 55)) + (g - .5) * .24 * top
    c = ramp(pick(i, 56) * .65 + g * .35, "#8a7763", "#a48e73", "#b9a587", "#8f8a84", "#c4b294", "#7d746a"); c = mix(c, "#b3a68c", 1 - sm(.0, .11, e))
    save("Fieldstone", shade(c, h, .6), h, s, .08, .87 - .1 * g)


@tex(4.0)
def Marble(s):
    ex, ey, i, u, v = bricks(3, 6, 61, .0, .5); e = np.minimum(ex, ey) * s; a = noise(62, 1, 30, 1.8); vein = 1 - sm(.0, .035, np.abs(warp(a, (noise(63) - .5) * .2, 0) - .5))
    vein *= noise(64, 1, 8); h = sm(.0, .014, e) * (.95 + .05 * pick(i, 65))
    c = mix(ramp(noise(66, 1, 30, 1.5) * .7 + pick(i, 67) * .3, "#dfe3e0", "#f2f0e8", "#e9ece9", "#fbf7ee"), "#a3b4b6", vein * .7); c = mix(c, "#a9a695", 1 - sm(.0, .012, e))
    save("Marble", c, h, s, .012, .36 + .1 * a)


@tex(6.0)
def Rock(s):
    a = noise(71, 1, 200, 1.75); st = noise(72, 2, 60, 1.5, .35, 1.6); cr, _, _ = voronoi(6, 73, (a - .5) * .25, (st - .5) * .2, 1, 1.5); cr2, _, _ = voronoi(15, 74, (a - .5) * .15, (st - .5) * .1)
    h = norm(a * .5 + st * .5 + sm(0, .2, cr) * .3 + sm(0, .2, cr2) * .12); c = ramp(h * .7 + noise(75, 2, 12) * .3, "#4d4a4b", "#6e6a68", "#8d867c", "#a69e90", "#bdb5a4")
    c = mix(c, "#7c8450", sm(.55, .7, noise(76, 2, 40, 1.4)) * .35)
    save("Rock", shade(c, h, .8, .2), h, s, .4, .9)


# ---------------------------------------------------------------- พื้นธรรมชาติ
@tex(4.0)
def Grass(s):
    h = np.zeros((N, N), np.float32); hue = np.zeros((N, N), np.float32); r = rng(81); im = Image.new("F", (N, N), 0); d = ImageDraw.Draw(im); im2 = Image.new("F", (N, N), .5); d2 = ImageDraw.Draw(im2)
    for k in range(26000):  # วาดใบหญ้าทีละใบ
        x, y = r.random(2) * N; a = r.normal(-1.57, .75); L = r.uniform(10, 30); z = k / 26000 * .7 + r.random() * .3; t = r.random(); dx, dy = np.cos(a) * L, np.sin(a) * L
        for ox in (0, -N if x > N - 40 else N):
            for oy in (0, -N if y > N - 40 else N):
                if (ox and 40 < x < N - 40) or (oy and 40 < y < N - 40): continue
                d.line([(x + ox, y + oy), (x + dx + ox, y + dy + oy)], fill=float(z), width=3); d2.line([(x + ox, y + oy), (x + dx + ox, y + dy + oy)], fill=float(t), width=3)
    h, hue = np.asarray(im).copy(), np.asarray(im2).copy(); big = noise(82, 1, 8)
    c = ramp(hue * .45 + big * .55, "#4f7f2e", "#679a38", "#82b145", "#9cbd55", "#78a93e"); c = c * (.62 + .46 * h)[..., None]
    save("Grass", np.clip(c, 0, 1), h, s, .05, .95)


@tex(4.0)
def Forest(s):
    r = rng(91); im = Image.new("F", (N, N), 0); d = ImageDraw.Draw(im); im2 = Image.new("F", (N, N), 0); d2 = ImageDraw.Draw(im2)
    for k in range(7000):
        x0, y0 = r.random(2) * N; a = r.random() * 6.3; L, W = r.uniform(9, 20), r.uniform(4, 8); z = .25 + k / 7000 * .75; t = .25 + r.random() * .75
        for x in {x0, x0 - N if x0 > N - 25 else x0, x0 + N if x0 < 25 else x0}:
            for y in {y0, y0 - N if y0 > N - 25 else y0, y0 + N if y0 < 25 else y0}:
                q = [(x + np.cos(a) * L * u - np.sin(a) * W * v, y + np.sin(a) * L * u + np.cos(a) * W * v) for u, v in ((-1, 0), (-.2, 1), (1, 0), (-.2, -1))]
                d.polygon(q, fill=float(z)); d2.polygon(q, fill=float(t))
    lf, hue = np.asarray(im).copy(), np.asarray(im2).copy(); g = noise(92, 2, 200, 1.4)
    c = np.where((lf > 0)[..., None], ramp(hue, "#5d6b2c", "#7b7a33", "#99763a", "#6b8a3c", "#a98a48"), ramp(g, "#3f4a25", "#566a2e", "#6b7f38")); mo = sm(.45, .6, noise(93, 1, 14))
    c = mix(c, ramp(g, "#55752e", "#7a9a40"), mo * .75); h = np.where(lf > 0, .4 + lf * .5, g * .4)
    save("Forest", c * (.7 + .35 * h)[..., None], h, s, .03, .95)


@tex(4.0)
def Dirt(s):
    g = noise(101, 2, 240, 1.4); e, i, f = voronoi(30, 102, jitter=1); peb = sm(.15, .5, e) * (pick(i, 103) > .74) * sm(.55, .2, f); h = norm(g * .7 + peb * .5)
    c = ramp(g * .6 + noise(104, 1, 8) * .4, "#7d5f40", "#967350", "#ab875f", "#8f7150"); c = mix(c, ramp(pick(i, 105), "#8f8577", "#b5a68f"), peb)
    save("Dirt", shade(c, h, .4), h, s, .05, .95)


@tex(5.0)
def Sand(s):
    w = (noise(111, 1, 8) - .5) * .12; rip = np.sin((Y + w) * 2 * np.pi * 26 + (noise(112, 1, 10) - .5) * 5) * .5 + .5; g = noise(113, 20, 400, .8); m = sm(.3, .7, noise(114, 1, 6)); h = rip * (.35 + .65 * m) * .8 + g * .2
    save("Sand", ramp(h * .5 + noise(115, 1, 8) * .5, "#d9b072", "#e7c48a", "#f2d6a0", "#ecca8e"), h, s, .03, .93)


@tex(6.0)
def Snow(s):
    a = noise(121, 1, 30, 1.9); g = noise(122, 40, 450, .5); h = a * .9 + g * .1
    save("Snow", ramp(a * .8 + g * .2, "#c6d6ea", "#e2ebf5", "#f5f8fc", "#ffffff"), h, s, .16, .55 + .25 * g)


# ---------------------------------------------------------------- ไม้ / หลังคา / ผนัง  (เสี้ยนไม้ตามแกน u)
def grain(seed, knots=5):
    wy = (noise(seed, 1, 6, 1.8, 1.0, .6) - .5) * .08; r = rng(seed + 9)
    for _ in range(knots):
        kx, ky, q = r.random(), r.random(), r.uniform(.015, .035); dx, dy = (X - kx + .5) % 1 - .5, (Y - ky + .5) % 1 - .5; wy += dy * np.exp(-((dx / 2.2) ** 2 + dy ** 2) / q ** 2) * -1.1
    a = noise(seed + 1, 3, 400, 1.1, 14, 1); b = noise(seed + 2, 2, 90, 1.2, 9, 1)
    return warp(a, 0, wy), warp(b, 0, wy)


def boards(name, s, seed, rows, pal, gap="#2b1b10", depth=.02, cols=2, rough=.72):
    ex, ey, i, u, v = bricks(cols, rows, seed, .7, .5); a, b = grain(seed + 1); k = pick(i, seed + 5); r = rng(seed + 6).random(i.max() + 1)
    a = map_coordinates(a, [((Y + r[i]) % 1) * N, ((X + r[i] * .7) % 1) * N], order=1, mode="grid-wrap"); b = map_coordinates(b, [((Y + r[i]) % 1) * N, X * N], order=1, mode="grid-wrap")
    e = np.minimum(ex, ey) * s; top = sm(.001, .014, e); h = top * (.7 + .3 * k) + (a - .5) * .5 * top
    c = ramp(k * .42 + b * .38 + a * .2, *pal) * (.82 + .36 * a)[..., None]; c = mix(c, gap, 1 - sm(.0, .01, e))
    for side in (.035, .965):  # หัวตะปู
        d = np.hypot((u - side) * s / cols, (v - .5) * s / rows); c = mix(c, "#33302e", (1 - sm(.008, .012, d)) * .9)
    save(name, shade(c, h, .35, .12), h, s, depth, rough + .15 * (1 - a))


@tex(2.4)
def Planks(s): boards("Planks", s, 131, 12, ("#7a4f2c", "#95653a", "#ad7c4a", "#8a5b35", "#bd8d58"))


@tex(2.4)
def PlanksGrey(s): boards("PlanksGrey", s, 141, 9, ("#77695b", "#91816f", "#a69682", "#85786a", "#b3a590"), "#2e2822", .028, 2, .85)


@tex(1.6)
def Timber(s):
    a, b = grain(151, 7); cr = sm(.62, .74, noise(155, 2, 120, 1.0, 16, 1)); h = a * .7 + b * .3 - cr * .55
    c = ramp(b * .6 + a * .4, "#5a3c26", "#7a5436", "#936a46", "#aa8058"); c = mix(c, "#2e1c10", cr * .7)
    save("Timber", shade(c, norm(h), .4, .2), h, s, .03, .82)


@tex(2.0)
def Bark(s):
    w = (noise(161, 1, 8) - .5) * .1; e, i, f = voronoi(5, 162, w, 0, 2.6, 1, 1); h = norm(sm(.0, .36, e) * .8 + noise(163, 4, 240, 1.2, 1, 3) * .5); c = ramp(h * .7 + noise(164, 1, 8) * .3, "#33251a", "#543f2c", "#73593f", "#8f7457")
    c = mix(c, "#6d8142", sm(.55, .7, noise(165, 1, 18)) * .5); save("Bark", shade(c, h, .6, .15), h, s, .09, .93)


@tex(2.4)
def RoofTile(s):
    """กระเบื้องเกล็ดโค้ง สีกลาง ๆ ให้ vertex color ย้อมเป็นแดง/น้ำเงิน/เขียว"""
    rows, cols = 8, 10; yy = Y * rows; h = np.zeros((N, N), np.float32); sid = np.zeros((N, N), int)
    row = np.floor(yy).astype(int); v = yy - row; best = np.full((N, N), -1.); u_ = np.zeros((N, N))
    for lag in (1, 0):  # แถวบนยื่นปลายมนมาทับแถวล่าง
        rr = (row - lag) % rows; x = X * cols + (rr % 2) * .5; k = np.floor(x).astype(int) % cols; u = x - np.floor(x) - .5; L = v + lag; end = 1.34 - 1.25 * np.abs(u) ** 2.3 * 1.0
        ins = (L < end) & (np.abs(u) < .485); hh = np.where(ins, L * .48 + .1 - u ** 2 * .5 + (pick(rr * cols + k, 171) - .5) * .12, -1); up = hh > best + (0 if lag else -2) if lag else (ins & (L >= 0) & (hh > best))
        best = np.where(up, hh, best); sid = np.where(up, rr * cols + k, sid)
    h = norm(np.where(best < 0, 0, best)); g = noise(172, 3, 240, 1.3); k = pick(sid, 173)
    c = ramp(k * .55 + g * .45, "#a89c94", "#c9bfb6", "#dcd4cb", "#bdb0a8", "#ece5dd") * (.55 + .5 * h)[..., None]; c = mix(c, "#3c322c", (best < 0) * .8); c = mix(c, "#8a9060", sm(.6, .74, noise(174, 2, 40)) * .45)
    save("RoofTile", shade(c, h, .5, .1), h + g * .06, s, .07, .72 + .12 * g)


@tex(2.4)
def Shingle(s):
    w = (noise(181, 4, 60) - .5) * .02; ex, ey, i, u, v = bricks(11, 8, 182, .55, .5, 0, w * .6); a, b = grain(183); a = a.T; b = b.T; k = pick(i, 185); e = ex * s; h = norm((v * .75 + k * .18) * sm(.0, .012, e) + (a - .5) * .22)
    c = ramp(k * .5 + b.T * .2 + a * .3, "#6d5a49", "#8b7560", "#a38d75", "#7c6b5c", "#b59f86") * (.5 + .55 * h)[..., None]; c = mix(c, "#2a211a", 1 - sm(0, .009, e))
    save("Shingle", shade(c, h, .5, .1), h, s, .06, .88)


@tex(2.0)
def Thatch(s):
    a = noise(191, 6, 450, .75, 1, 12); b = noise(192, 2, 60, 1.2, 1, 5); v = (Y * 5 + (noise(193, 4, 60, 1.2) - .5) * .35) % 1; h = norm(a * .55 + v * .55 + b * .2)
    c = ramp(a * .55 + b * .45, "#7d602f", "#a8863f", "#c9a654", "#dcbf70", "#b8954a") * (.6 + .5 * h)[..., None]; save("Thatch", shade(c, h, .5, .1), h, s, .07, .95)


@tex(4.0)
def Plaster(s):
    g = noise(201, 2, 300, 1.35); t = noise(202, 3, 50, 1.5); h = g * .55 + t * .45; crack = (1 - sm(.0, .012, np.abs(noise(203, 1, 40, 1.7) - .5))) * sm(.6, .7, noise(204, 1, 6))
    c = ramp(noise(205, 1, 24, 1.6) * .6 + g * .4, "#d9cdb5", "#ebe1cb", "#f5eddb", "#e5d9c2"); c = mix(c, "#a08d70", crack * .5); save("Plaster", shade(c, h, .25, .05), h, s, .03, .92)


@tex(2.4)
def Logs(s):
    rows = 8; v = Y * rows % 1; row = np.floor(Y * rows).astype(int); dome = np.sqrt(np.clip(1 - ((v - .5) * 2.04) ** 2, 0, 1)); a, b = grain(211); r = rng(212).random(rows)
    a = map_coordinates(a, [Y * N, ((X + r[row]) % 1) * N], order=1, mode="grid-wrap"); h = norm(dome + (a - .5) * .2); c = ramp(r[row] * .35 + b * .3 + a * .35, "#5b3b22", "#7a5332", "#936a42", "#a87e52") * (.45 + .6 * dome)[..., None]
    save("Logs", shade(c, h, .3, .1), h, s, .1, .82)


@tex(.5)
def Fabric(s):
    """ผ้าทอสีกลาง ย้อมด้วย vertex color"""
    n = 64; u, v = X * n, Y * n; over = ((np.floor(u) + np.floor(v)) % 2); th = np.where(over, np.sin((v % 1) * np.pi), np.sin((u % 1) * np.pi)); g = noise(221, 2, 120, 1.2)
    save("Fabric", np.repeat((.74 + .18 * th + .12 * (g - .5))[..., None], 3, -1), th, s, .0025, .95)


@tex(1.0)
def Paint(s):
    """ผิวเรียบเอนกประสงค์ (ผัก ผลไม้ เซรามิก ผิวคน) ย้อมด้วย vertex color"""
    g = noise(231, 2, 200, 1.3); save("Paint", np.repeat((.90 + .14 * (g - .5))[..., None], 3, -1), g, s, .004, .62 + .12 * g)


@tex(1.2)
def Iron(s):
    e, i, f = voronoi(14, 241, jitter=1); g = noise(242, 3, 300, 1.2); h = norm(sm(0, .5, e) * .6 + g * .5); ru = sm(.6, .74, noise(243, 2, 60)); c = mix(ramp(g, "#3a3c41", "#54575d", "#6f7278"), "#7b4a2c", ru * .55)
    save("Iron", shade(c, h, .3, .2), h, s, .01, .48 + .35 * ru + .1 * g, .9 - .6 * ru)


@tex(1.2)
def Steel(s):
    g = noise(246, 2, 200, 1.4); sc = noise(247, 20, 400, .6, 8, 1); save("Steel", ramp(g * .6 + sc * .4, "#8d96a2", "#aab3be", "#c8d0d8"), g * .8 + sc * .2, s, .005, .30 + .22 * sc, .9)


@tex(1.2)
def Gold(s):
    g = noise(251, 2, 200, 1.4); sc = noise(252, 20, 400, .6, 8, 1); save("Gold", ramp(g, "#c08a2c", "#e0b04a", "#f2cb6c"), g * .8 + sc * .2, s, .006, .26 + .2 * sc, .95)


@tex(3.0)
def Lava(s):
    a = noise(261, 1, 40, 1.7); e, i, f = voronoi(6, 262, (a - .5) * .2, (noise(263, 1, 30) - .5) * .2); cr = sm(.05, .3, e + (a - .5) * .25); c = mix(ramp(1 - cr + (a - .5) * .4, "#e04a0c", "#ff8a1c", "#ffd35a"), ramp(a, "#241413", "#4a2a22"), cr)
    save("Lava", c, cr, s, .2, .8)


# ---------------------------------------------------------------- กระจก / พรม / ชั้นหนังสือ
@tex(1.0)
def Glass(s):
    """กระจกตะกั่วลายข้าวหลามตัด แสงอุ่นจากในบ้าน"""
    a, b = (X * 5 + Y * 4) % 1, (X * 5 - Y * 4) % 1; e = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)); i = (np.floor(X * 5 + Y * 4).astype(int) % 5) * 9 + np.floor(X * 5 - Y * 4).astype(int) % 9; lead = 1 - sm(.045, .075, e)
    c = ramp(pick(i, 271) * .5 + noise(272, 2, 20) * .5, "#e5a844", "#f5c765", "#ffe09a", "#f2bd6a", "#cfe0d2"); c = mix(c, "#2a2826", lead); save("Glass", c, lead + pick(i, 273) * .2, s, .012, .12 + .5 * lead, .0)


@tex(2.0)
def StainedGlass(s):
    px, py = X - .5, Y - .5; r = np.hypot(px, py); t = np.arctan2(py, px); k = np.floor((t / (2 * np.pi) % 1) * 12).astype(int); ring = np.digitize(r, [.09, .2, .31, .42, .5]); w = np.abs(((t / (2 * np.pi) % 1) * 12) % 1 - .5) * 2
    i = ring * 12 + (k + ring) % 12; cols = np.stack([hexc(x) for x in ("#d8343c", "#2f62d0", "#f2b32c", "#2fa567", "#8a4bd0", "#36b8d8", "#f07830", "#f6e6b0")]); c = cols[(ring * 3 + k % (2 if ring.max() else 1) * 2 + k % 3) % 8]
    lead = np.maximum(sm(.9, .96, w) * (r > .09), 0)
    for q in (.09, .2, .31, .42, .5): lead = np.maximum(lead, 1 - sm(.006, .011, np.abs(r - q)))
    gx = np.minimum(X * 8 % 1, 1 - X * 8 % 1); gy = np.minimum(Y * 8 % 1, 1 - Y * 8 % 1); lead = np.where(r > .5, np.maximum(lead, 1 - sm(.04, .07, np.minimum(gx, gy))), lead)
    c = c * (.75 + .5 * noise(281, 2, 40))[..., None]; save("StainedGlass", mix(np.clip(c, 0, 1), "#1c1a1c", lead), lead, s, .01, .15 + .5 * lead)


@tex(1.0)
def Carpet(s):
    """พรม UV 0..1 ทั้งผืน (ไม่ tile)"""
    u, v = np.abs(X - .5) * 2, np.abs(Y - .5) * 2; d = np.maximum(u, v); c = np.broadcast_to(hexc("#8e1f2b"), (N, N, 3)).copy()
    def put(m, col): c[m] = hexc(col)
    put(d > .97, "#d8b25a"); put((d > .80) & (d < .94), "#1f3560"); put(np.abs(d - .80) < .012, "#e2c06c"); put(np.abs(d - .94) < .012, "#e2c06c")
    q = ((X * 14) % 1 - .5, (Y * 14) % 1 - .5); dm = np.abs(q[0]) + np.abs(q[1]); put((d > .82) & (d < .92) & (dm < .34), "#d98a3a"); put((d > .82) & (d < .92) & (dm < .16), "#f0e0b0")
    r, t = np.hypot(X - .5, Y - .5), np.arctan2(Y - .5, X - .5); pet = .27 + .05 * np.cos(t * 8); put(r < pet, "#e2c06c"); put(r < pet - .015, "#1f3560"); put(r < .17 + .04 * np.cos(t * 8 + np.pi), "#c04434"); put(r < .09 + .02 * np.cos(t * 8), "#f0e0b0"); put(r < .045, "#1f3560")
    q = ((X * 10) % 1 - .5, (Y * 10) % 1 - .5); put((d < .74) & (r > .36) & (np.abs(q[0]) + np.abs(q[1]) < .2), "#d8a04a")
    wv = np.sin(Y * 2 * np.pi * 200) * .5 + .5; g = noise(291, 2, 200, 1.1); save("Carpet", np.clip(c * (.72 + .2 * wv + .3 * (g - .3))[..., None], 0, 1), wv, s * 2, .004, .97)


@tex(1.0)
def Books(s):
    """สันหนังสือ 4 แถว UV 0..1"""
    r = rng(301); c = np.zeros((N, N, 3), np.float32) + .05; h = np.zeros((N, N), np.float32); H = N // 4; pal = ["#7c2a2a", "#2c4a7a", "#2f6a4a", "#8a6a2a", "#5a2f6a", "#3a3a44", "#a2562e", "#1f5f6a", "#c2a878", "#6a3020"]
    for row in range(4):
        x = 4
        while x < N - 20:
            w = int(r.integers(18, 48)); w = min(w, N - 4 - x); t = int(H * r.uniform(.68, .94)); y1 = (row + 1) * H - 4; y0 = y1 - t; col = hexc(pal[r.integers(len(pal))]) * r.uniform(.8, 1.2); u = np.linspace(-1, 1, w); d = np.sqrt(1 - u ** 2 * .75)
            c[y0:y1, x:x + w] = col * (d * .9 + .1)[None, :, None]; h[y0:y1, x:x + w] = d[None] * .8 + .1
            for yy in (.12, .17, .8, .86):
                if r.random() < .8: q = y0 + int(t * yy); c[q:q + 4, x + 1:x + w - 1] = hexc("#e0bb5e") * d[1:-1, None]
            if r.random() < .6: q = y0 + int(t * .3); c[q:q + int(t * .22), x + 4:x + w - 4] *= 1.7
            x += w + 1
    save("Books", np.clip(c, 0, 1), h, s, .02, .7)


# ---------------------------------------------------------------- ใบไม้ / ควัน / น้ำ / ป้าย (มี alpha หรือ atlas)
def leaf_sprite(size, seed, n, L, W, fill, spread=1.0, twigs=0):
    S = 2; r = rng(seed); im = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c0 = size * S / 2
    it = []
    for k in range(n):
        a = r.random() * 6.283; q = np.sqrt(r.random()) * size * S * .36 * spread; it.append((q, a))
    if twigs:  # ช่อใบแตกแขนง ขอบพุ่มไม่กลม
        it = [(size * S * .46 * u, a0 + r.normal(0, .16) * (1.3 - u * .6)) for a0 in [6.283 * k / twigs + r.uniform(-.25, .25) for k in range(twigs)] for m in [r.uniform(.7, .97)] for u in np.linspace(.03, m, n // twigs)]
    it.sort(reverse=True)
    for q, a in it:
        x, y = c0 + np.cos(a) * q, c0 + np.sin(a) * q; b = a + r.normal(0, .6); l, w = L * S * r.uniform(.7, 1.15), W * S * r.uniform(.75, 1.1); ca, sa = np.cos(b), np.sin(b); t = .58 + .42 * (1 - q / (size * S * .36)) * .6 + r.uniform(-.13, .16); col = tuple(int(np.clip(v * t * 1.15, 0, 1) * 255) for v in fill)
        pts = [(-1, 0), (-.5, .62), (0, 1), (.5, .72), (1, 0), (.5, -.72), (0, -1), (-.5, -.62)]; p = lambda u, v: (x + ca * u * l / 2 - sa * v * w / 2, y + sa * u * l / 2 + ca * v * w / 2)
        d.polygon([p(*z) for z in pts], fill=col + (255,)); dk = tuple(int(v * .82) for v in col); d.polygon([p(*z) for z in pts[:5]], fill=dk + (255,)); d.line([p(-1, 0), p(1, 0)], fill=tuple(min(255, int(v * 1.2)) for v in col) + (255,), width=S)
    return im.resize((size, size), Image.LANCZOS)


def bleed(im):
    """ขยายสีออกนอกขอบ alpha กันขอบดำตอนย่อ mip"""
    a = np.asarray(im).astype(np.float32) / 255; c, al = a[..., :3] * a[..., 3:], a[..., 3]; o, w = c.copy(), al.copy()
    for s in (2, 6, 20, 60):
        b = gaussian_filter(al, s); q = np.dstack([gaussian_filter(c[..., i], s) for i in range(3)]) / (b[..., None] + 1e-5); f = (1 - np.clip(w, 0, 1))[..., None] * (b[..., None] > 1e-3); o += q * f; w += f[..., 0]
    return np.clip(o / np.maximum(w, 1e-3)[..., None], 0, 1), al


@tex(1.0, alpha=True)
def Foliage(s):
    """atlas 2x2: [พุ่มใบกว้าง, พุ่มใบสน] / [กอหญ้า, ดอกไม้+ใบ] สีกลางให้ย้อมได้"""
    H = N // 2; im = Image.new("RGBA", (N, N)); im.paste(leaf_sprite(H, 311, 180, 74, 40, (.95, 1.0, .86), twigs=9), (0, 0)); im.paste(leaf_sprite(H, 312, 340, 84, 11, (.80, .92, .82)), (H, 0)); r = rng(313)
    g = Image.new("RGBA", (H * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for k in range(70):
        x = r.uniform(.12, .88) * H * 2; L = r.uniform(.45, .96) * H * 2; b = r.normal(0, .22) * L; w = r.uniform(12, 24); t = r.uniform(.6, 1); y0 = H * 2; P = [(x + b * u ** 2, y0 - L * u) for u in np.linspace(0, 1, 7)]
        for j in range(6):
            w0, w1 = w * (1 - j / 6) ** .8, w * (1 - (j + 1) / 6) ** .8; q = (.5 + .5 * j / 5) * t; col = tuple(int(v * q * 255) for v in (.88, .98, .68)); d.polygon([(P[j][0] - w0 / 2, P[j][1] + 1), (P[j][0] + w0 / 2, P[j][1] + 1), (P[j + 1][0] + w1 / 2, P[j + 1][1]), (P[j + 1][0] - w1 / 2, P[j + 1][1])], fill=col + (255,))
    im.paste(g.resize((H, H), Image.LANCZOS), (0, H)); f = leaf_sprite(H, 314, 120, 64, 24, (.46, .68, .32), twigs=8); d = ImageDraw.Draw(f)
    for k in range(26):
        x, y = r.uniform(.14, .86, 2) * H; R = r.uniform(13, 22); t = r.uniform(.85, 1)
        for j in range(6): a = j * 1.047 + k; d.ellipse([x + np.cos(a) * R * .75 - R * .62, y + np.sin(a) * R * .75 - R * .62, x + np.cos(a) * R * .75 + R * .62, y + np.sin(a) * R * .75 + R * .62], fill=(int(255 * t),) * 3 + (255,))
        d.ellipse([x - R * .42, y - R * .42, x + R * .42, y + R * .42], fill=(250, 205, 80, 255))
    im.paste(f, (H, H)); c, a = bleed(im); save("Foliage", c, a * .5 + c.mean(-1) * .5, s, .01, .8, 0, a)


@tex(4.0, alpha=True)
def Smoke(s):
    """ควันเป็นก้อนนุ่ม: ก้อนกลมซ้อนกัน เลื่อนตามแกน v ได้ต่อเนื่อง"""
    r = rng(321); g = noise(322, 2, 40, 1.9); a = np.zeros_like(X); lit = np.zeros_like(X)
    for i in range(34):
        cx, cy, rad = .5 + r.normal(0, .11), r.random(), r.uniform(.09, .2); dx, dy = X - cx + (g - .5) * .16, (Y - cy + .5) % 1 - .5; q = np.clip(1 - np.hypot(dx * 1.15, dy) / rad, 0, 1); q = q * q * (3 - 2 * q); lit = np.maximum(lit, q * (.75 + .5 * np.clip(.5 - dy / rad * .5, 0, 1))); a = 1 - (1 - a) * (1 - q * .42)
    save("Smoke", ramp(np.clip(lit, 0, 1), "#a9a7a8", "#d9d6d3", "#fbf8f4"), g, s, .1, 1., 0, a * sm(.5, .3, np.abs(X - .5)) * .8)


@tex(6.0, alpha=True)
def Falls(s):
    """น้ำตก/สายน้ำ เลื่อนตามแกน v"""
    g = noise(326, 2, 200, 1.1, 1, 9); b = noise(327, 2, 60, 1.3, 1, 4); save("Falls", ramp(g * .7 + b * .3, "#5fb4cc", "#a8e0ec", "#e8fbff", "#ffffff"), g, s, .2, .2, 0, sm(.18, .5, g * .6 + b * .4) * .92)


@tex(8.0)
def Water(s):
    a = noise(331, 2, 40, 1.35); b = noise(332, 6, 90, 1.2); ca, i, f = voronoi(9, 333, (a - .5) * .12, (b - .5) * .12); foam = (1 - sm(.0, .09, ca)) * sm(.45, .7, noise(334, 1, 10)); h = norm(a * .7 + b * .3)
    save("Water", mix(ramp(h * .6 + noise(335, 1, 5) * .4, "#1b6a86", "#2487a0", "#36a3b2", "#4fbcc0"), "#c9f0ee", foam * .35), h, s, .35, .06)


@tex(1.0)
def Signs(s):
    """atlas ป้าย/ภาพ 4x4: แถวบน 2 แถวเป็นป้ายร้าน ล่างเป็นภาพวาด แผนที่ ธง"""
    K = N // 4; im = Image.new("RGB", (N, N), "#6b4527"); d = ImageDraw.Draw(im); font = ImageFont.truetype(os.path.join(ROOT, "Content/Fonts/Kanit-Bold.ttf"), 46)
    def cell(i, bg, text=None):
        x, y = i % 4 * K, i // 4 * K; d.rectangle([x, y, x + K - 1, y + K - 1], fill="#4a2e18"); d.rectangle([x + 12, y + 12, x + K - 13, y + K - 13], fill=bg, outline="#d9ae55", width=5)
        if text: d.text((x + K / 2, y + K - 48), text, font=font, fill="#f6e2ae", anchor="mm", stroke_width=3, stroke_fill="#2a180c")
        return lambda *p: [(x + a, y + b) for a, b in p], x, y
    g, br = "#f0c75e", "#f6e2ae"
    P, x, y = cell(0, "#7a2a22", "โรงเตี๊ยม"); d.rectangle(P((85, 55), (150, 150)), fill=g); d.arc(P((130, 75), (185, 130)), -90, 90, fill=g, width=12); d.ellipse(P((78, 35), (115, 72)), fill="white"); d.ellipse(P((100, 30), (140, 70)), fill="white"); d.ellipse(P((125, 38), (158, 72)), fill="white")
    P, x, y = cell(1, "#2c3a46", "ช่างตีเหล็ก"); d.polygon(P((60, 75), (200, 75), (170, 105), (145, 110), (150, 140), (175, 155), (85, 155), (110, 140), (112, 112), (80, 100)), fill="#aab4be"); d.line(P((90, 62), (165, 30)), fill="#b07a42", width=10); d.rectangle(P((60, 40), (105, 66)), fill="#dfe6ec")
    P, x, y = cell(2, "#8a5a20", "เบเกอรี่"); d.ellipse(P((55, 65), (200, 150)), fill="#e0a04a"); d.ellipse(P((65, 62), (190, 125)), fill="#f2c274"); [d.line(P((90 + q * 32, 72), (80 + q * 32, 112)), fill="#b8702a", width=8) for q in range(4)]
    P, x, y = cell(3, "#3b2a5e", "ร้านยา"); d.polygon(P((112, 40), (144, 40), (144, 80), (185, 140), (170, 158), (86, 158), (71, 140), (112, 80)), fill="#dff0f4"); d.polygon(P((98, 102), (158, 102), (180, 140), (167, 153), (89, 153), (76, 140)), fill="#5fe0a0"); d.rectangle(P((108, 30), (148, 42)), fill="#b07a42")
    P, x, y = cell(4, "#1f4f5a", "ตลาดปลา"); d.ellipse(P((55, 65), (170, 130)), fill="#9fd4e4"); d.polygon(P((155, 97), (205, 60), (205, 135)), fill="#9fd4e4"); d.ellipse(P((78, 82), (92, 96)), fill="#12242c")
    P, x, y = cell(5, "#27406e", "หนังสือ"); d.polygon(P((60, 60), (126, 75), (126, 152), (60, 137)), fill=br); d.polygon(P((194, 60), (130, 75), (130, 152), (194, 137)), fill=br); [d.line(P((72, 82 + q * 14), (116, 92 + q * 14)), fill="#8a6a40", width=4) for q in range(4)]; [d.line(P((184, 82 + q * 14), (140, 92 + q * 14)), fill="#8a6a40", width=4) for q in range(4)]
    P, x, y = cell(6, "#5a2030", "สมาคม"); d.polygon(P((128, 32), (190, 52), (182, 120), (128, 160), (74, 120), (66, 52)), fill=g); d.polygon(P((128, 48), (175, 64), (168, 114), (128, 144), (88, 114), (81, 64)), fill="#2c4a7a"); d.line(P((100, 66), (156, 128)), fill="white", width=9); d.line(P((156, 66), (100, 128)), fill="white", width=9)
    P, x, y = cell(7, "#3c5a2a", "ของชำ"); d.ellipse(P((75, 60), (135, 125)), fill="#e24a3a"); d.ellipse(P((118, 60), (178, 125)), fill="#f0a030"); d.polygon(P((58, 108), (198, 108), (180, 158), (76, 158)), fill="#b88850"); [d.line(P((62, 120 + q * 13), (194, 120 + q * 13)), fill="#7d5730", width=4) for q in range(3)]
    def paint(i, sky, far, near, sun=None):
        P, x, y = cell(i, sky); r = rng(i); yy = np.linspace(0, 1, K - 34)
        for q in range(K - 34): d.line(P((17, 17 + q), (K - 18, 17 + q)), fill=tuple((np.array(hexc(sky)) * (1 - q / K) * 255 + np.array(hexc(sun or "#fff0d0")) * q / K * 255).astype(int)))
        d.polygon(P((17, 150), (70, 80), (110, 120), (160, 60), (K - 18, 140), (K - 18, K - 18), (17, K - 18)), fill=far); d.polygon(P((17, 190), (90, 150), (170, 175), (K - 18, 150), (K - 18, K - 18), (17, K - 18)), fill=near); return P
    P = paint(8, "#5a90c8", "#6a84a8", "#4a7a3c"); d.rectangle(P((110, 120), (140, 165)), fill="#d8cdb8"); d.polygon(P((104, 120), (146, 120), (125, 90)), fill="#9a3c30")
    P = paint(9, "#e07a4a", "#7a3c58", "#3a2848", "#ffd070"); d.ellipse(P((140, 50), (185, 95)), fill="#fff0b0")
    P, x, y = cell(10, "#e2cc98"); [d.line(P((20, 20 + q * 36), (K - 20, 20 + q * 36)), fill="#c8ae78", width=2) for q in range(7)]; d.polygon(P((50, 60), (110, 40), (180, 70), (205, 130), (160, 200), (90, 190), (45, 130)), fill="#a8b878", outline="#5a4426"); d.line(P((110, 45), (120, 110), (95, 185)), fill="#4a90b0", width=7); d.line(P((140, 90), (165, 120)), fill="#b02a20", width=7); d.line(P((165, 90), (140, 120)), fill="#b02a20", width=7)
    P, x, y = cell(11, "#3a2a22"); d.ellipse(P((75, 50), (180, 180)), fill="#e0b48c"); d.pieslice(P((65, 38), (190, 160)), 180, 360, fill="#6a3c1c"); d.ellipse(P((100, 105), (114, 119)), fill="#22160e"); d.ellipse(P((142, 105), (156, 119)), fill="#22160e"); d.arc(P((105, 125), (150, 155)), 20, 160, fill="#8a3a2a", width=5); d.polygon(P((40, K - 18), (128, 172), (216, K - 18)), fill="#7a2030")
    for i, (a, b) in enumerate((("#9a2030", g), ("#234a8a", "#f4f0e0"), ("#2a6a44", g), ("#5a2f7a", "#f4f0e0"))):  # ธง
        x, y = i * K, 3 * K; d.rectangle([x, y, x + K, y + K], fill=a); d.rectangle([x + 10, y + 10, x + K - 11, y + K - 11], outline=b, width=7); cx, cy = x + K / 2, y + K / 2; q = lambda *p: [(cx + u, cy + v) for u, v in p]
        if i == 0: d.polygon(q(*[(np.cos(t * np.pi / 8 - np.pi / 2) * (78 if t % 2 == 0 else 32), np.sin(t * np.pi / 8 - np.pi / 2) * (78 if t % 2 == 0 else 32)) for t in range(16)]), fill=b); d.ellipse(q((-22, -22), (22, 22)), fill=a)
        if i == 1: d.ellipse(q((-60, -60), (60, 60)), fill=b); d.ellipse(q((-30, -70), (80, 46)), fill=a)
        if i == 2: d.polygon(q((0, -80), (52, -10), (28, -10), (62, 42), (10, 42), (10, 76), (-10, 76), (-10, 42), (-62, 42), (-28, -10), (-52, -10)), fill=b)
        if i == 3: d.polygon(q((0, -78), (46, 0), (0, 78), (-46, 0)), fill=b); d.polygon(q((0, -50), (28, 0), (0, 50), (-28, 0)), fill=a)
    c = np.asarray(im).astype(np.float32) / 255; g = noise(341, 2, 200, 1.3); save("Signs", np.clip(c * (.86 + .28 * (g - .3))[..., None], 0, 1), g, s, .003, .75)


def main(names=None):
    for n, (fn, size, kw) in TEX.items():
        if names and n not in names: continue
        fn(size); print("tex", n, flush=True)


if __name__ == "__main__":
    print("raqm", features.check("raqm")); main(sys.argv[1:])
