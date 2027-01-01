"""ผังเมือง: ภูมิประเทศ ถนน แม่น้ำ กำแพง และการวางอาคาร/ของตกแต่ง/ผู้คน (หน่วยเมตร x = ตะวันออก, y = เหนือ)"""
import math, random
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
import os
import buildings, props, kit
from kit import Vector
from textures import noise as tnoise

HALF = 280                     # แผนที่ 560 x 560 ม.
GRID = 2.0
SEA = -2.0
R = random.Random(2024)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# --------------------------------------------------------------------------- เส้นทาง (จุด, ครึ่งความกว้าง, ชนิด)
RIVER = [(150, 262), (128, 214), (96, 176), (74, 130), (62, 80), (58, 30), (58, -30), (62, -80), (58, -120), (54, -160), (50, -230)]
ROADS = {
    "harbor": ([(0, -128), (0, -80), (0, -24)], 4.6, "cobble"), "royal": ([(0, 24), (0, 70), (0, 100), (0, 128)], 4.8, "cobble"), "west": ([(-112, 2), (-60, 0), (-24, 0)], 4.4, "cobble"), "east": ([(24, 0), (40, 0), (58, 0), (76, 0), (110, -6), (146, -10)], 4.2, "cobble"),
    "ringS": ([(-62, 0), (-58, -44), (-30, -62), (0, -64), (26, -60), (40, -40), (42, 0)], 3.2, "cobble"), "ringN": ([(-62, 0), (-58, 42), (-32, 62), (0, 66), (26, 62), (42, 40), (42, 0)], 3.2, "cobble"), "quay": ([(-84, -124), (-40, -126), (0, -126), (42, -126)], 5.0, "flag"),
    "snow": ([(26, 62), (44, 74), (62, 80), (82, 90), (104, 112), (128, 138), (146, 152)], 3.4, "cobble"), "forest": ([(-112, 2), (-140, 16), (-166, 34), (-190, 60)], 2.6, "dirt"), "farm": ([(-112, 2), (-128, -30), (-150, -62), (-168, -98)], 2.8, "dirt"), "farm2": ([(-150, -62), (-136, -76), (-123, -92)], 2.4, "dirt"),
    "mage": ([(-58, 42), (-78, 60), (-98, 72), (-112, 96), (-116, 126), (-118, 149)], 2.4, "dirt"), "desertS": ([(146, -10), (160, -50), (150, -90)], 3.6, "sand"), "desertN": ([(146, -10), (176, 14), (188, 44)], 3.4, "sand"), "desertE": ([(157, -38), (190, -39), (214, -32), (232, -14)], 3.4, "sand"), "snowE": ([(146, 152), (182, 146), (214, 128)], 3.0, "cobble"), "snowN": ([(146, 152), (158, 184), (190, 204)], 2.8, "dirt"), "forestS": ([(-140, 16), (-170, -2), (-206, -6)], 2.4, "dirt"),
    "laneS": ([(-84, 0), (-87, -28), (-80, -62), (-62, -86), (-32, -93), (0, -93)], 2.7, "cobble"), "laneE": ([(0, -93), (20, -94), (43, -92)], 2.7, "cobble"), "laneN": ([(-84, 0), (-85, 26), (-78, 60)], 2.7, "cobble"), "laneK": ([(-34, 61), (-38, 80), (-52, 92), (-70, 84), (-78, 60)], 2.5, "cobble"),
}
WALL = [(-88, -128), (-102, -90), (-110, -46), (-112, 2), (-106, 48), (-88, 92), (-50, 118)]


def dense(pts, step=1.0):
    """เส้นโค้ง Catmull-Rom ถี่ทุก ~step ม."""
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        n = max(2, int(np.linalg.norm(P[i + 1] - P[i]) / step))
        for k in range(n): t = k / n; out.append(.5 * (2 * P[i] + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t ** 2 + (3 * P[i] - P[i - 1] - 3 * P[i + 1] + P[i + 2]) * t ** 3))
    return np.array(out + [P[-2]])


river = dense(RIVER); roads = {k: (dense(p), w, t) for k, (p, w, t) in ROADS.items()}; RT = cKDTree(river); RD = {k: cKDTree(v[0]) for k, v in roads.items()}


def fbm(x, y, f, seed, oct=4):
    r = np.random.default_rng(seed); v = 0; a = 1; tot = 0
    for _ in range(oct):
        for _ in range(3): t = r.random() * 6.283; v = v + a * np.sin((x * math.cos(t) + y * math.sin(t)) * f + r.random() * 6.283) / 3
        tot += a; a *= .5; f *= 2.03
    return v / tot * 1.6


def base_height(x, y):
    """ความสูงก่อนปรับให้เรียบใต้อาคาร"""
    x, y = np.asarray(x, float), np.asarray(y, float); q = np.stack([x.ravel(), y.ravel()], 1); dr = RT.query(q)[0].reshape(x.shape); rr = np.hypot(x, y)
    city = 1 - sm(104, 134, np.maximum(np.abs(x + 20) * .98, np.abs(y + 10) * .9)); h = fbm(x, y, .022, 1) * 2.6 * (1 - city) + 1.2 * (1 - city)
    castle = 1 - sm(34, 62, np.hypot(x * 1.0, (y - 158) * .95)); h = h * (1 - castle) + 14 * castle
    wood = sm(-122, -160, x) * sm(-50, -10, y); h += wood * (3.0 + fbm(x, y, .05, 3) * 1.6)
    crag = 1 - sm(13, 40, np.hypot(x + 120, y - 160)); h = h * (1 - crag) + 20 * crag
    des = sm(84, 116, x) * (1 - sm(56, 92, y)); h = h * (1 - des * .8) + des * (fbm(x, y, .035, 4, 2) * .9 + .8); h += des * sm(205, 262, x) * (6 + 5 * np.sin(x * .09 + y * .05)); mesa = np.maximum(0, 1 - np.hypot(x - 232, y - 26) / 30); h += sm(.15, .4, mesa) * 20
    sn = sm(66, 108, x + (y - 110) * .15) * sm(72, 112, y); pl = 1 - sm(58, 96, np.hypot(x - 152, (y - 152) * 1.05)); h = h + sn * 3; h = h * (1 - pl) + pl * 10
    edge = np.maximum(sm(196, 274, y), sm(214, 276, x) * sm(70, 120, y)); rid = 1 - np.abs(fbm(x, y, .017, 8, 5)); peak = edge * (26 + 52 * np.clip(rid, 0, 1.2) ** 1.6) * (.55 + .6 * sm(-40, 120, x)); peak = peak + sm(8, 40, peak) * (9 * (1 - 2 * np.abs(fbm(x, y, .07, 21, 3))) + 3.5 * fbm(x, y, .21, 22, 3)); h += peak * (1 - crag)
    we = sm(232, 280, -x) * sm(-170, -120, y); h += we * (14 + 12 * fbm(x, y, .03, 9))
    for k, (P, w, t) in roads.items():  # ถนนเกาะความสูงที่ไล่เรียบ
        d, i = RD[k].query(q); d = d.reshape(x.shape); i = i.reshape(x.shape); H = ROADH.get(k)
        if H is not None: m = 1 - sm(w + 1.0, w + 9, d); h = h * (1 - m) + H[i] * m
    bank = sm(7.2, 9.2, dr) if True else 1; wild = sm(104, 130, y); bk = bank * (1 - wild) + sm(5, 17, dr) * wild; bed = -5.2
    h = np.where(dr < 30, bed + (h - bed) * bk, h)
    coast = -130 + 6 * np.sin(x * .03) * (1 - sm(0, 30, np.minimum(np.abs(x + 90), 200)) * 0) ; quay = (x > -92) & (x < 50); sea = np.where(quay, sm(-131.5, -130.5, y), sm(-176, -128, y + 7 * np.sin(x * .045) + 4 * np.sin(x * .11)))
    h = np.where(y < -100, -8 + (h + 8) * sea, h); oasis = 1 - sm(7, 15, np.hypot(x - 178, (y + 62) * 1.15)); h = h * (1 - oasis) - 3.6 * oasis
    pond = 1 - sm(5, 13, np.hypot(x + 196, (y - 26))); return h * (1 - pond) + (-4) * pond


ROADH = {}


def init_roads():
    for k, (P, w, t) in list(roads.items()):
        h = base_height(P[:, 0], P[:, 1]); d = RT.query(P)[0]; ok = d > 13
        if not ok.all(): idx = np.arange(len(P)); h = np.interp(idx, idx[ok], h[ok])
        n = len(h); pad = 24; e = np.pad(h, pad, mode="edge"); e = gaussian_filter(e, 9)[pad:-pad] if k != "royal" else gaussian_filter(e, 14)[pad:-pad]
        if k in ("harbor", "west", "ringS", "ringN", "quay", "laneS", "laneE", "laneN", "laneK"): e = e * 0
        if k == "royal": e = np.interp(P[:, 1], [24, 72, 120, 128], [0, 0, 14, 14])
        ROADH[k] = e
    def join(a, b, end):  # ทำให้ทางแยกต่อกันพอดี
        A, B_ = roads[a][0], roads[b][0]; i = 0 if end == 0 else len(A) - 1; j = RD[b].query(A[i])[1]; dv = ROADH[b][j] - ROADH[a][i]; L = len(A); w = np.clip(1 - np.abs(np.arange(L) - i) / min(40, L), 0, 1); ROADH[a] = ROADH[a] + dv * w
    for a, b, e in (("east", "ringS", 0), ("snow", "ringN", 0), ("mage", "ringN", 0), ("forest", "west", 0), ("farm", "west", 0), ("farm2", "farm", 0), ("desertS", "east", 0), ("desertN", "east", 0), ("desertE", "desertS", 0), ("snowE", "snow", 0), ("snowN", "snow", 0), ("forestS", "forest", 0)): join(a, b, e)


init_roads(); _flat = []; PADS = []


def height(x, y):
    h = base_height(x, y)
    for px, py, yaw, w, d, z in PADS:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); dx, dy = np.asarray(x) - px, np.asarray(y) - py; u, v = np.abs(dx * c + dy * s) - w / 2, np.abs(-dx * s + dy * c) - d / 2; q = np.hypot(np.maximum(u, 0), np.maximum(v, 0)); m = 1 - sm(1.5, 7.5, q); h = h * (1 - m) + z * m
    return h


def hz(x, y): return float(height(np.array([x]), np.array([y]))[0])


# --------------------------------------------------------------------------- การวาง
ITEMS = []; DOORS = []; LIGHTS = []; SMOKE = []; PLACED = []; TILT = {}
CACHE = {}


def kitof(n):
    if n not in CACHE: CACHE[n] = (buildings.B.get(n) or props.P[n])()
    return CACHE[n]


def bounds(n):
    k = kitof(n)
    if not hasattr(k, "bb"): V = np.array(k.V); k.bb = (V.min(0), V.max(0)); g = V[(V[:, 2] > -.2) & (V[:, 2] < 2.6)]; k.gb = (g.min(0), g.max(0)) if len(g) else k.bb
    return k


def put(n, x, y, yaw=0, z=None, s=1.0, tag=""):
    """วางหนึ่งชิ้นพร้อมของข้างในทั้งหมด"""
    z = hz(x, y) if z is None else z; k = kitof(n); ITEMS.append(dict(m=n, p=(round(x, 3), round(y, 3), round(z, 3)), yaw=round(yaw % 360, 2), s=s, tag=tag)); c, t = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); W = lambda p: (x + s * (c * p[0] - t * p[1]), y + s * (t * p[0] + c * p[1]), z + s * p[2]); sub = tag or n
    for p in k.props: q = W(p["p"]); put(p["m"], q[0], q[1], yaw + p["yaw"], q[2], s * p["s"], tag=sub)
    for d in k.doors: DOORS.append(dict(m=d["m"], p=tuple(round(v, 3) for v in W(d["p"])), yaw=round((yaw + d["yaw"]) % 360, 2), open=d["open"], tag=sub))
    for l in k.lights: LIGHTS.append(dict(p=tuple(round(v, 2) for v in W(l["p"])), e=l["e"], c=l["c"], tag=sub))
    for q in k.smoke: q = W(q); SMOKE.append(q)


def rect_hit(a, b):
    for r in (a, b):
        for ang in (r[2], r[2] + 90):
            c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang)); pr = []
            for q in (a, b): cc, ss = math.cos(math.radians(q[2])), math.sin(math.radians(q[2])); m = q[0] * c + q[1] * s; e = abs(cc * c + ss * s) * q[3] / 2 + abs(-ss * c + cc * s) * q[4] / 2; pr.append((m - e, m + e))
            if pr[0][1] <= pr[1][0] or pr[1][1] <= pr[0][0]: return False
    return True


def free(rc, road=.6, river_=10.6, ignore=()):
    if any(rect_hit(rc, q) for q in PLACED): return False
    c, s = math.cos(math.radians(rc[2])), math.sin(math.radians(rc[2])); P = np.array([(rc[0] + c * u * rc[3] / 2 - s * v * rc[4] / 2, rc[1] + s * u * rc[3] / 2 + c * v * rc[4] / 2) for u in np.linspace(-1, 1, 5) for v in np.linspace(-1, 1, 5)])
    if RT.query(P)[0].min() < river_: return False
    return all(k in ignore or RD[k].query(P)[0].min() > roads[k][1] + road for k in roads)


def building(n, x, y, yaw, pad=True, z=None, check=False, margin=.5, **kw):
    """อาคาร: จองพื้นที่ + ปรับพื้นให้เรียบ"""
    k = bounds(n); a, b = k.gb; cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; w, d = b[0] - a[0], b[1] - a[1]; c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); rc = (x + c * cx - s * cy, y + s * cx + c * cy, yaw, w + margin, d + margin)
    if check and not free(rc, **kw): return False
    fx, fy = x + s * (d / 2 + 2) * 1, y - c * (d / 2 + 2); zz = z if z is not None else hz(fx, fy)
    if pad: PADS.append((rc[0], rc[1], yaw, w, d, zz))
    PLACED.append(rc); put(n, x, y, yaw, zz); return True


def spot(n, x, y, yaw=0, r=.5, **kw):
    """ของเล็ก วางถ้าไม่ชนอะไร"""
    rc = (x, y, 0, r * 2, r * 2)
    if any(rect_hit(rc, q) for q in PLACED): return False
    PLACED.append(rc); put(n, x, y, yaw, **kw); return True


def along(road, names, side, s0=0, s1=1e9, gap=(.6, 1.6), back=1.1, limit=99, jitter=3, ignore=()):
    """เรียงบ้านหันหน้าเข้าถนน"""
    P, w, _ = roads[road]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s = s0; cnt = 0; last = None; pool = []
    while s < min(s1, L[-1]) and cnt < limit:
        if not pool: pool = list(names); R.shuffle(pool)
        ok = False
        for n in list(pool):
            k = bounds(n); W = k.gb[1][0] - k.gb[0][0]; D = -k.gb[0][1]; c = s + W / 2
            if c > L[-1]: continue
            i = min(len(P) - 1, np.searchsorted(L, c)); a, b = P[max(0, i - 3)], P[min(len(P) - 1, i + 3)]; t = (b - a) / np.linalg.norm(b - a); nrm = np.array([-t[1], t[0]]) * side; off = w + back + D; x, y = P[i] + nrm * off; yaw = math.degrees(math.atan2(nrm[0] * -1, nrm[1])) + R.uniform(-jitter, jitter) * .5
            if building(n, x, y, yaw, check=True, ignore=ignore, road=.5): s = c + W / 2 + R.uniform(*gap); pool.remove(n); cnt += 1; ok = True; break
        if not ok: s += 1.5
    return cnt


TOWN = ["Townhouse0", "Townhouse1", "Townhouse2", "Townhouse3", "Townhouse4", "Townhouse0", "Townhouse3", "Cottage1"]; DES = ["DesertHouse0", "DesertHouse1", "DesertHouse2"]; SNOW = ["SnowLodge0", "SnowLodge1", "SnowLodge2"]; FISH = ["FisherHouse0", "FisherHouse1"]; COT = ["Cottage0", "Cottage1", "Cottage2"]


def build():
    # ---------------- แลนด์มาร์ก
    PLACED.append((0, 0, 0, 30, 30)); put("Fountain", 0, 0, 0, 0)
    building("Cathedral", -33, 28.5, 90 + 0, z=0, pad=True); building("GuildHall", 29, 28, 0, z=0)
    building("Tavern", -21.5, -25, 180 - 45, z=0); building("Blacksmith", 23, -26, 180 + 45 - 0, z=0)
    building("CastleKeep", 0, 170, 0, z=14); building("MageTower", -122, 162, -30 + 0, z=20); building("Palace", 178, -14, -90 + 0, z=None); building("DwarfForge", 130, 173, 38, z=10)
    building("Gatehouse", -112, 2, -90, z=hz(-112, 2)); building("Gatehouse", 0, 126, 0, z=14); building("Lighthouse", 92, -146, 20, z=1.2); building("Warehouse", -40, -112, 0, z=0, pad=True); building("Warehouse", -66, -112, 0, z=0)
    for x, n in ((-52.5, "Townhouse0"),): pass
    # ---------------- บ้านริมถนนแต่ละย่าน
    for rd, s in (("west", 1), ("west", -1)): along(rd, ["Bakery", "Bookshop"] + TOWN, s, 6, 82)
    for s in (1, -1): along("harbor", ["GeneralStore", "Apothecary"] + TOWN, s, 16, 100)
    for s in (1, -1): along("royal", ["Bookshop", "Bakery"] + TOWN, s, 4, 50)
    for rd in ("ringS", "ringN"):
        for s in (1, -1): along(rd, TOWN + COT[:2], s, 6)
    for s in (1, -1): along("laneS", TOWN + COT, s, 8); along("laneN", COT + TOWN[:2], s, 8); along("laneK", COT + TOWN[:3], s, 8)
    for s in (1, -1): along("east", ["GeneralStore", "Apothecary"], s, 0, 24)
    along("quay", FISH + ["FisherHouse0"], 1, 0, 200); [along("laneE", TOWN[:5], s, 6) for s in (1, -1)]; along("farm2", ["Cottage0", "Cottage2"], 1, 8); along("farm2", ["Cottage1"], -1, 20, limit=2); along("farm", ["Cottage2", "Cottage0"], -1, 24, 90, gap=(8, 16)); along("farm", ["Cottage1", "Cottage0"], 1, 80, gap=(6, 14), limit=2)
    for rd, a in (("desertS", 14), ("desertN", 14), ("desertE", 46)):
        for s in (1, -1): along(rd, DES, s, a, gap=(1, 4))
    for s in (1, -1): along("east", DES, s, 72, 120, gap=(1, 3))
    for rd, a in (("snow", 88), ("snowE", 10), ("snowN", 12)):
        for s in (1, -1): along(rd, SNOW, s, a, gap=(2, 6), jitter=6)
    along("forest", ["ElvenHouse0", "ElvenHouse1"], 1, 46, gap=(6, 11), jitter=12, limit=5); along("forest", ["ElvenHouse1", "ElvenHouse0"], -1, 40, gap=(6, 11), jitter=12, limit=5); along("forestS", ["ElvenHouse0", "ElvenHouse1"], -1, 24, gap=(5, 10), limit=3); along("mage", ["Cottage0", "Cottage2"], -1, 24, 70, gap=(5, 9), limit=3)
    for x, y, a in ((-188, 84, 200), (-212, 46, 110), (-168, 66, 190), (-212, 12, 60)): building("TreeHouse", x, y, a, check=False)
    building("Windmill", -190, -84, 60); building("Windmill", -140, -116, 20); building("Barn", -182, -120, 20); building("Watermill", 46.2, 86, 90 - 90 + 0, z=1.0) if 0 else None
    bm = (RT.query((70, 110))[1]); p = river[bm]; t = river[bm + 2] - river[bm - 2]; a = math.degrees(math.atan2(t[1], t[0])); nx, ny = -math.sin(math.radians(a)), math.cos(math.radians(a)); building("Watermill", p[0] - abs(nx) * 13.2, p[1] + (-ny if nx > 0 else ny) * 13.2, a + 90 + 180 if nx > 0 else a + 90, z=1.4)
    # ---------------- กำแพงเมือง
    for a, b in zip(WALL, WALL[1:]):
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); t = d / L; yaw = math.degrees(math.atan2(t[1], t[0])) + 180; g0 = 12 if tuple(a) == (-112, 2) else 4; g1 = 12 if tuple(b) == (-112, 2) else 4; n = max(1, round((L - g0 - g1) / 12)); sc = (L - g0 - g1) / (n * 12)
        for i in range(n):
            q = a + t * (g0 + (i + .5) * 12 * sc)
            if RD["mage"].query(q)[0] < 8.5:
                for e in (-1, 1): put("FlagPole%d" % (e > 0), *(q + t * e * 5.4), 0); put("Brazier", *(q + t * e * 4.2), 0)
                continue
            nm = "CityWallStair" if i == n // 2 else "CityWall"; z = min(hz(*q), .6); ITEMS.append(dict(m=nm, p=(round(q[0], 3), round(q[1], 3), round(z, 3)), yaw=round(yaw % 360, 2), s=(round(sc + .003, 4), 1, 1), tag="CityWall")); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); put("WallBanner0", q[0] + s * 1.7, q[1] - c * 1.7, yaw, z + 6, 1.3, "CityWall"); PLACED.append((q[0], q[1], yaw, 12 * sc, 6.4 if "Stair" in nm else 4))
    for p in WALL:
        if p != (-112, 2): d = math.degrees(math.atan2(-p[1], -p[0])) + 90; building("WallTower", p[0], p[1], d, z=min(hz(*p), .6))
    # ---------------- สะพาน + กำแพงริมน้ำ
    for rd in ("east", "snow"):
        P = roads[rd][0]; i = RT.query(P)[0].argmin(); t = P[i + 2] - P[i - 2]; yaw = math.degrees(math.atan2(t[1], t[0])); j = np.linalg.norm(P - P[i], axis=1); z = (ROADH[rd][max(0, i - 12)] + ROADH[rd][min(len(P) - 1, i + 12)]) / 2; put("StoneBridge", *P[i], yaw, z); PLACED.append((*P[i], yaw, 26, 9)); BRIDGES.append((*P[i], yaw, z))
    for x in (-70, -42, -14, 16, 40):
        for j in range(4): put("Pier", x, -135.2 - j * 8, 0, -.35)
        PLACED.append((x, -147, 0, 5, 34))
    for x, y, a in ((-56, -152, 0), (1, -154, 180), (-29, -160, 8)): put("Ship", x, y, a, SEA)
    for x, y, a in ((-77, -140, 80), (-63.5, -142, 20), (-20, -139, 200), (9, -141, 30), (22, -146, 190), (34, -140, 10), (70, -60, 8), (55, -95, 5), (61, 48, 180), (57, 14, 175), (26, -158, 120), (46.5, -148, 0)): put("RowBoat", x, y, a, SEA - .12)
    live()


BRIDGES = []


def arch2():
    """ซุ้มเอลฟ์ตัวที่สอง: หาช่วงถนนป่าที่ไม่บังประตูบ้าน"""
    P = roads["forest"][0]
    for i in range(36, len(P) - 8):
        d = P[i + 2] - P[i - 2]; a = math.degrees(math.atan2(d[1], d[0])) - 90
        if free((*P[i], a, 9, 3.4), ignore=("forest", "forestS")): put("ElvenArch", *P[i], a); return PLACED.append((*P[i], a, 9, 3.4))


def live():
    """ชีวิตชีวา: ตลาด โคมไฟ ธง ผู้คน สัตว์ ต้นไม้"""
    # ตลาดรอบน้ำพุ
    for i in range(12):
        a = i * 30 + 15
        if min(abs((a - q + 180) % 360 - 180) for q in (0, 90, 180, 270)) < 14: continue
        x, y = math.cos(math.radians(a)) * 15.5, math.sin(math.radians(a)) * 15.5; put("Stall%d" % (i % 5), x, y, a - 90, 0)
        for j in range(2): put(R.choice(["Crate", "Barrel", "Basket", "Sack", "Pot"]), x + math.cos(math.radians(a + 90)) * (2.3 + j * .2) * 1, y + math.sin(math.radians(a + 90)) * (2.3) + j * .9, R.uniform(0, 360), 0)
    for i in range(8): a = i * 45 + 22.5; put("LampPost", math.cos(math.radians(a)) * 10.2, math.sin(math.radians(a)) * 10.2, a - 90, 0); put("FlowerBed", math.cos(math.radians(a)) * 8.6, math.sin(math.radians(a)) * 8.6, a + 90, 0)
    for i in range(4): a = i * 90 + 45; x, y = math.cos(math.radians(a)) * 11.6, math.sin(math.radians(a)) * 11.6; put("FlagPole%d" % (i % 2), x, y, a, 0)
    for a in (0, 90, 180, 270):
        for o in (-1, 1): r = math.radians(a + o * 24); put("Bench", math.cos(r) * 7.9, math.sin(r) * 7.9, a + o * 24 + 90 + 180, 0)
    folk = {"town": ["Man", "Woman", "Child", "Noble", "Bard", "Guard", "Farmer", "Woman", "Man", "Mage", "Dwarf", "Elf"], "desert": ["Nomad", "Nomad", "Merchant", "Woman", "Child", "Nomad"], "snow": ["Snowfolk", "Dwarf", "Snowfolk", "Dwarf", "Child"], "elf": ["Elf", "Elf", "Elf", "Mage"], "farm": ["Farmer", "Farmer", "Woman", "Child"]}
    for i in range(34):
        r, a = R.uniform(6.9, 13.2), R.random() * 6.283; x, y = math.cos(a) * r, math.sin(a) * r
        if spot2(x, y, .55): put("NPC_" + R.choice(folk["town"]), x, y, R.uniform(0, 360), 0)
    # ริมถนน: โคม ต้นไม้ ถัง ผู้คน
    zone = {"west": "town", "harbor": "town", "royal": "town", "ringS": "town", "ringN": "town", "quay": "town", "east": "town", "snow": "snow", "snowE": "snow", "snowN": "snow", "desertS": "desert", "desertN": "desert", "desertE": "desert", "forest": "elf", "forestS": "elf", "farm": "farm", "farm2": "farm", "mage": "farm", "laneS": "town", "laneE": "town", "laneN": "town", "laneK": "town"}
    for k, (P, w, t) in roads.items():
        zn = zone[k]; L = len(P)
        for i in range(8, L - 6, 15):
            d = P[min(L - 1, i + 2)] - P[i - 2]; d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]]); s = 1 if (i // 15) % 2 else -1; q = P[i] + n * s * (w - .2); a = math.degrees(math.atan2(n[1] * s, n[0] * s)) - 90
            if RT.query(q)[0] > 13 and np.hypot(*q) > 20: spot("LampPost" if zn != "elf" else "Mushroom1", *q, a if zn != "elf" else R.uniform(0, 360), .4, s=1 if zn != "elf" else .8)
        for i in range(5, L - 4, 5 if zn == "town" else 9):
            d = P[min(L - 1, i + 2)] - P[i - 2]; d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]]); q = P[i] + n * R.uniform(-w * .75, w * .75)
            z_ = bridge_z(*q); zn2 = "desert" if k == "east" and q[0] > 80 else "town" if k == "snow" and q[0] < 70 else zn
            if np.hypot(*q) > 19 and R.random() < (.62 if zn == "town" else .5) and spot2(*q, .6): put("NPC_" + R.choice(folk[zn2]), *q, math.degrees(math.atan2(d[1], d[0])) + 90 + R.choice((0, 180)) + R.uniform(-25, 25), z_)
        for i in range(4, L - 4, 4):
            d = P[min(L - 1, i + 2)] - P[i - 2]; d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]]); s = R.choice((-1, 1)); q = P[i] + n * s * (w + .45)
            if RT.query(q)[0] < 12.5 or np.hypot(*q) < 21 or R.random() > .55: continue
            pool = {"town": ["Barrel", "Crate", "PotPlant", "Sack", "Basket", "PotPlant", "FlowerBed"], "desert": ["Pot", "Pot", "Basket", "RugRoll", "Cactus"], "snow": ["Barrel", "Crate", "Brazier", "Snowman", "SnowRock0"], "elf": ["Fern", "Mushroom0", "Bush0", "CrystalCluster", "GrassPatch2"], "farm": ["GrassPatch1", "FenceWood", "HayBale", "Bush1"]}[zn]; nm = R.choice(pool); a = math.degrees(math.atan2(d[1], d[0])) + (0 if s < 0 else 180); spot(nm, *q, a if nm in ("FlowerBed", "FenceWood") else R.uniform(0, 360), .5 if nm not in ("FlowerBed", "FenceWood") else 1.2)
        if zn == "town" and k not in ("quay",):  # ธงราวกับโคมข้ามถนน
            for i in range(14, L - 10, 13):
                d = P[min(L - 1, i + 2)] - P[i - 2]; q = P[i]
                if RT.query(q)[0] > 16 and np.hypot(*q) > 24 and abs(q[1]) < 76: put("Bunting" if (i // 13) % 2 else "LanternString", *q, math.degrees(math.atan2(d[1], d[0])) + 90, hz(*q) + 6.0 - .6 * (w < 4), (2 * w + 3.2) / 12)
    for i in range(6): a = i * 60 + 30; put("LanternString", math.cos(math.radians(a)) * 13, math.sin(math.radians(a)) * 13, a + 90, 5.2, .9) if 0 else None
    for q in ((0, 27.5), (0, -27.5)): put("Bunting", *q, 0, 6.2, 1.05)
    # ท่าเรือ
    for x in range(-84, 48, 9):
        if min(abs(x - p) for p in (-70, -42, -14, 16, 40)) > 3: put("Bollard", x, -129.6, 0, 0)
    for x, y, n, a in ((-6, -121.3, "Stall1", 0), (9, -121.3, "Stall1", 0), (-10.5, -121.4, "Stall0", 0), (-27, -128, "Crane", 0), (26, -128, "Crane", 0), (-52, -128.4, "NetRack", 0), (30, -122, "NetRack", 20), (4, -128.6, "FishBarrel", 0), (5, -128.2, "FishBarrel", 0), (-24, -124, "Cart", 70), (20, -122, "Crate", 10), (20.9, -121.8, "Crate", 30), (-34, -128.6, "Crate", 0), (-35, -128.4, "Barrel", 0), (-20, -128.8, "Crate", 20)): put(n, x, y, a, 0)
    for i in range(24): x, y = R.uniform(-80, 42), R.uniform(-129, -123); spot2(x, y, .6) and put("NPC_" + R.choice(["Man", "Man", "Woman", "Merchant", "Guard", "Child", "Dwarf"]), x, y, R.uniform(0, 360), 0)
    for x in (-70, -42, -14, 16, 40): put("NPC_" + R.choice(["Man", "Farmer", "Child"]), x + .8, -150 - R.uniform(0, 8), R.uniform(0, 360), -.35); put(R.choice(["Crate", "Barrel", "FishBarrel"]), x - 1.3, -143 - R.uniform(0, 12), 10, -.35)
    # ปราสาท
    for s in (-1, 1):
        for y in (134, 142): put("FlagPole%d" % (s > 0), s * 6.5, y, 0, 14)
        put("Brazier", s * 5.2, 131, 0, 14); put("Statue", s * 11, 141, 0, 14, 1.3); put("FlowerBed", s * 9, 136, 90, 14); [put("NPC_Guard", s * 5.4, y, 90 * s, 14) for y in (138, 146)]
        for y in (134, 150): spot("Blossom0", s * 17, y, 0, 1.5); spot("Blossom1", s * 24, y + 5, 0, 1.5)
    # ทะเลทราย
    for i in range(7): a = i * .9; x, y = 146 + math.cos(a) * 9, -10 + math.sin(a) * 9; (min(RD[k].query((x, y))[0] - roads[k][1] for k in ("east", "desertS", "desertN", "desertE")) > .8) and spot("Stall%d" % (i % 5), x, y, math.degrees(a) - 90, 1.7)
    for x, y, a in ((140, -3, 40), (143.5, -18, 200), (168, -52, 100), (171, -54, 130), (185, -48, 20)): spot("Camel", x, y, a, 1.0)
    for i in range(20): a, r = R.random() * 6.283, R.uniform(13, 19); x, y = 178 + math.cos(a) * r, -62 + math.sin(a) * r / 1.15; spot("PalmTree%d" % (i % 2), x, y, R.uniform(0, 360), 1.0)
    for i in range(9): a = i * .7; put("Reeds", 178 + math.cos(a) * 11.2, -62 + math.sin(a) * 9.6, 0, -2.1)
    put("LilyPads", 176, -60, 0, SEA + .02); put("LilyPads", 181, -64, 60, SEA + .02)
    # หิมะ
    for x, y in ((146, 158), (140, 148), (153, 148)): spot("Brazier", x, y, 0, .6)
    spot("Snowman", 138, 155, 30, .7); spot("Obelisk", 146, 143, 0, 1.3)
    # ป่าเอลฟ์
    spot("Gazebo", -178, 24, 20, 4.5); put("ElvenArch", -131, 11.0, 62); arch2(); put("LilyPads", -196, 27, 0, SEA + .02); put("LilyPads", -198, 23, 90, SEA + .02)
    for i in range(10): a = i * .63; put("Reeds", -196 + math.cos(a) * 9.8, 26 + math.sin(a) * 9.8, 0, -2.0)
    # ไร่นา
    for fx, fy, kind, a in ((-128, -66, 0, 20), (-176, -58, 0, 25), (-132, -94, 1, 20), (-160, -124, 2, 20), (-202, -104, 0, 10), (-120, -48, 2, 15)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        for i in range(-2, 3):
            for j in (-1, 0, 1):
                x, y = fx + c * i * 3.1 - s * j * 8.3, fy + s * i * 3.1 + c * j * 8.3; rc = (x, y, a, 3, 8)
                if free(rc, .4): PLACED.append(rc); put("CropRow%d" % kind, x, y, a, hz(x, y) + .02)
        spot("Scarecrow", fx + 9.5, fy, 30, .5)
    for i in range(14): x, y = -208 + R.uniform(-12, 12), -60 + R.uniform(-12, 12); spot(R.choice(["Sheep", "Sheep", "Cow"]), x, y, R.uniform(0, 360), 1.0)
    for i in range(12): x, y = -168 + R.uniform(-8, 8), -112 + R.uniform(-8, 8); spot("Chicken", x, y, R.uniform(0, 360), .3)
    for x, y in ((-170, -84), (-196, -126), (-150, -44)): spot("HayPile", x, y, 0, 1.8)
    # สัตว์เลี้ยงในเมือง + บ่อน้ำ + ราวผ้า
    for i in range(26):
        k = R.choice(["west", "harbor", "royal", "ringS", "ringN"]); P, w, _ = roads[k]; q = P[R.randrange(5, len(P) - 5)] + np.array([R.uniform(-w, w), R.uniform(-w, w)]) * .8
        if np.hypot(*q) > 18 and RT.query(q)[0] > 13 and spot2(*q, .5): put(R.choice(["Cat", "Dog", "Chicken", "Chicken", "Cat"]), *q, R.uniform(0, 360))
    for x, y in ((-44, -24), (24, -44), (-24, 48), (34, 52), (-80, -24), (-78, 26), (-40, -80), (30, -84)): free((x, y, 0, 3.4, 3.4), .3) and spot("Well", x, y, 15, 1.6)
    for i in range(60):
        x, y = R.uniform(-96, 44), R.uniform(-104, 74)
        if free((x, y, 0, 6.4, 1.6), .6): PLACED.append((x, y, 0, 6.4, 1.6)); put("Laundry", x, y, 0, hz(x, y) + 2.3); [put("FenceWood", x + s * 3.0, y, 90, hz(x, y) - .0, (.1, .8, 2.05)) if 0 else None for s in (-1, 1)]; LAUND.append((x, y))
    # เกาะลอย นก
    for x, y, z, s in ((-150, 190, 42, 1.1), (-92, 196, 50, .8), (-166, 148, 34, .7), (40, 210, 62, 1.2), (-84, 140, 38, .55)): put("FloatingIsland", x, y, R.uniform(0, 360), z, s)
    for i in range(26): put("Seagull", R.uniform(-90, 90), R.uniform(-190, -110), R.uniform(0, 360), R.uniform(7, 24), 1.5)
    nature()


LAUND = []


def spot2(x, y, r):
    rc = (x, y, 0, r * 2, r * 2)
    if any(rect_hit(rc, q) for q in PLACED[1:] if abs(q[0] - x) < 30 and abs(q[1] - y) < 30): return False
    if RT.query((x, y))[0] < 12 and not any(math.hypot(x - b[0], y - b[1]) < 11 for b in BRIDGES): return False
    PLACED.append(rc); return True


def bridge_z(x, y):
    for bx, by, yaw, z in BRIDGES:
        u = (x - bx) * math.cos(math.radians(yaw)) + (y - by) * math.sin(math.radians(yaw))
        if abs(u) < 12 and math.hypot(x - bx, y - by) < 12.6: return z + 1.5 * (1 - (u / 12) ** 2) + .06
    return None


def nature():
    pts = []; N_ = 5200; rr = np.random.default_rng(5); X = rr.uniform(-HALF + 6, HALF - 6, N_); Y = rr.uniform(-178, HALF - 6, N_); H = height(X, Y); S = np.abs(height(X + 1, Y) - H) + np.abs(height(X, Y + 1) - H); dr = RT.query(np.stack([X, Y], 1))[0]; dd = np.min([RD[k].query(np.stack([X, Y], 1))[0] - roads[k][1] for k in roads], axis=0); cnt = {}
    for x, y, h, sl, r1, r2 in zip(X, Y, H, S, dr, dd):
        if h < -.6 or h > 46 or math.hypot(x, y) < 33 or r2 < .9 or sl > 1.0 or r1 < 10.5: continue
        z = biome(x, y); q = R.random(); incity = -104 < x < 48 and -120 < y < 112
        if z == "snow": n = "PineSnow%d" % R.randint(0, 1) if q < .6 else "SnowRock%d" % (q > .92) if q > .8 else None; r = 1.7
        elif z == "desert": n = "PalmTree%d" % R.randint(0, 1) if q < .10 else "Cactus" if q < .2 else "Boulder%d" % R.randint(0, 2) if q < .30 else None; r = 1.2
        elif z == "forest": n = R.choice(["Oak0", "Oak1", "Oak2", "Pine0", "Pine1", "AutumnTree0"]) if q < .42 else "GiantTree" if q < .455 else R.choice(["Fern", "Fern", "Mushroom0", "Mushroom1", "Bush0", "CrystalCluster", "GrassPatch2"]) if q < .9 else None; r = 1.8 if q < .42 else 5 if q < .455 else .7
        elif z == "rock": n = R.choice(["Pine0", "Pine1", "Boulder0", "Boulder2"]) if q < .55 else None; r = 1.8
        elif incity: n = R.choice(["Oak2", "Blossom0", "Blossom1", "Oak0"]) if q < .2 else R.choice(["Bush0", "Bush1", "GrassPatch0", "GrassPatch1"]) if q < .75 else None; r = 2.0 if q < .2 else .8
        elif z == "farm": n = R.choice(["Oak0", "AutumnTree0", "AutumnTree1", "Oak1"]) if q < .10 else R.choice(["GrassPatch0", "GrassPatch1", "GrassPatch2", "Bush1"]) if q < .6 else None; r = 2.2 if q < .1 else .9
        else: n = R.choice(["Oak0", "Oak1", "Pine0", "Pine1", "Blossom0", "AutumnTree0"]) if q < .3 else R.choice(["GrassPatch0", "GrassPatch1", "GrassPatch2", "Bush0", "Boulder0", "Boulder1"]) if q < .75 else None; r = 2 if q < .3 else .9
        if n is None: continue
        rc = (x, y, 0, r * 2, r * 2)
        if any(rect_hit(rc, p) for p in PLACED if abs(p[0] - x) < 26 and abs(p[1] - y) < 26): continue
        PLACED.append(rc); put(n, x, y, R.uniform(0, 360), float(h) - .05, round(R.uniform(.82, 1.25), 2))


def biome(x, y):
    if x > 84 + max(0, 30 - y) * 0 and y > 88 or (y > 215 and x > 20): return "snow"
    if x > 82 and y < 74: return "desert"
    if x < -118 and y > -34 and y < 128: return "forest"
    if y > 120 and x < 60: return "rock"
    if x < -100 and y <= -34: return "farm"
    return "meadow"


# --------------------------------------------------------------------------- mesh พื้นดิน + splat
def splat(out, n=2048):
    px = 2 * HALF / n; a = (np.arange(n) + .5) * px - HALF; X, Y = np.meshgrid(a, a[::-1]); m = 4; Xs, Ys = X[::m, ::m], Y[::m, ::m]; H = height(Xs, Ys); gy, gx = np.gradient(H, px * m); sl = np.hypot(gx, gy); up = lambda v: np.asarray(Image.fromarray(v.astype(np.float32)).resize((n, n), Image.BICUBIC)); sl, H = up(sl), up(H)
    w1 = np.asarray(Image.fromarray(tnoise(901, 2, 200, 1.2)).resize((n, n), Image.BICUBIC)); w2 = np.asarray(Image.fromarray(tnoise(902, 1, 40, 1.5)).resize((n, n), Image.BICUBIC)); q = np.stack([X.ravel(), Y.ravel()], 1); dirt = np.zeros_like(X); cob = np.zeros_like(X); sand = np.zeros_like(X)
    for k, (P, w, t) in roads.items():
        d = RD[k].query(q, distance_upper_bound=w + 8, workers=-1)[0].reshape(X.shape) + (w1 - .5) * 2.2; v = 1 - sm(w - .25, w + .45, d)
        if t in ("cobble", "flag"): cob = np.maximum(cob, v); dirt = np.maximum(dirt, (1 - sm(w, w + 3.2, d)) * .75)
        else: dirt = np.maximum(dirt, (1 - sm(w - 1.2, w + 1.4, d)))
    rr = np.hypot(X, Y); core = np.maximum(1 - sm(33, 36, rr + (w1 - .5) * 3), ((np.abs(X) < 30) & (Y > 126) & (Y < 156)) * 1.0); cob = np.maximum(cob, core); cob = np.maximum(cob, 1 - sm(11, 12, np.hypot(X - 146, Y + 10) + (w1 - .5) * 2)); cob = np.maximum(cob, 1 - sm(11, 12, np.hypot(X - 146, Y - 152) + (w1 - .5) * 2)); cob = np.maximum(cob, ((X > -92) & (X < 50) & (Y < -119.5) & (Y > -134)) * 1.0)
    for x, y, yaw, w, d, z in PADS:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); R_ = max(w, d); i0, i1 = int((x - R_ - 4 + HALF) / px), int((x + R_ + 4 + HALF) / px); j0, j1 = int((HALF - y - R_ - 4) / px), int((HALF - y + R_ + 4) / px); S = (slice(max(0, j0), max(0, j1)), slice(max(0, i0), max(0, i1))); dx, dy = X[S] - x, Y[S] - y; qd = np.hypot(np.maximum(np.abs(dx * c + dy * s) - w / 2, 0), np.maximum(np.abs(-dx * s + dy * c) - d / 2, 0)) + (w1[S] - .5) * 2; dirt[S] = np.maximum(dirt[S], (1 - sm(.4, 2.0, qd)) * .9)
    rock = sm(.62, .95, sl + (w1 - .5) * .35); des = sm(84, 98, X + (w2 - .5) * 16) * (1 - sm(60, 80, Y + (w2 - .5) * 16)); beach = (1 - sm(-.6, .9, H + (w1 - .5) * .9)) * (Y < -112) * (1 - ((X > -96) & (X < 50) & (Y > -131))); sand = np.maximum(des, beach); snow = np.maximum(sm(76, 96, X + (w2 - .5) * 20) * sm(80, 98, Y + (w2 - .5) * 18), sm(30, 46, H + (w1 - .5) * 10)); forest = sm(-116, -130, X + (w2 - .5) * 22) * sm(-44, -28, Y + (w2 - .5) * 20) * (1 - sm(122, 142, Y))
    rock = rock * (1 - des * .0); dirt *= (1 - des * .8) * (1 - snow * .55); cob *= 1 - snow * .25 * (w1 > .5); high = sm(44, 62, H + (w1 - .5) * 16) * (1 - sm(1.5, 2.3, sl + (w2 - .5) * .9)); snow = np.maximum(snow * (1 - rock * .85), high * .97); rock = rock * (1 - high); sand *= (1 - cob)
    b = lambda v: (np.clip(v, 0, 1) * 255).astype(np.uint8); forest *= (1 - cob) * (1 - dirt); snow *= (1 - cob * .8) * (1 - dirt * .5); sand *= 1 - rock * .6
    Image.fromarray(np.dstack([b(dirt), b(cob), b(rock)])).save(os.path.join(out, "T_FC_Splat1.png"), optimize=True); Image.fromarray(np.dstack([b(sand), b(snow), b(forest)])).save(os.path.join(out, "T_FC_Splat2.png"), optimize=True)


def terrain_tiles(T=4):
    """แบ่งพื้นดินเป็น T x T แผ่น คืน [(ชื่อ, verts, faces, uv, splat uv, normals)] พิกัดเทียบศูนย์กลางแผนที่"""
    n = int(2 * HALF / GRID); a = np.linspace(-HALF, HALF, n + 1); X, Y = np.meshgrid(a, a); Z = height(X, Y); gy, gx = np.gradient(Z, GRID); N = np.dstack([-gx, -gy, np.ones_like(Z)]); N /= np.linalg.norm(N, axis=2, keepdims=True); m = n // T; out = []
    for ty in range(T):
        for tx in range(T):
            s = (slice(ty * m, ty * m + m + 1), slice(tx * m, tx * m + m + 1)); x, y, z = X[s], Y[s], Z[s]; V = np.stack([x.ravel(), y.ravel(), z.ravel()], 1); i = (np.arange(m)[:, None] * (m + 1) + np.arange(m)).ravel(); q = np.stack([i, i + 1, i + m + 2, i + m + 1], 1)
            flip = (np.abs(z.ravel()[q[:, 0]] - z.ravel()[q[:, 2]]) > np.abs(z.ravel()[q[:, 1]] - z.ravel()[q[:, 3]])); F = np.concatenate([np.where(flip[:, None], q[:, [0, 1, 3]], q[:, [0, 1, 2]]), np.where(flip[:, None], q[:, [1, 2, 3]], q[:, [0, 2, 3]])]); keep = V[F][:, :, 2].max(1) > -7.9; out.append((f"Terrain_{tx}{ty}", V, F[keep], V[:, :2].copy(), (V[:, :2] + HALF) / (2 * HALF), N[s].reshape(-1, 3)))
    return out, (a, Z)


def river_walls():
    """กำแพงริมน้ำหิน + ทางเดินเลียบน้ำในเขตเมือง + ขอบท่าเรือ + น้ำตก"""
    k = kit.Kit("RiverWalls", 9); i0 = int(np.argmin(np.abs(river[:, 1] - 104))); i1 = int(np.argmin(np.abs(river[:, 1] + 127))); idx = list(range(i0, i1 + 1, 3))
    def norms(i): t = river[min(len(river) - 1, i + 2)] - river[max(0, i - 2)]; t = t / np.linalg.norm(t); return np.array([-t[1], t[0]])
    for side in (-1, 1):
        run = []
        for i in idx: n = norms(i) * side; p = river[i]; z = max(hz(*(p + n * 11.5)), .0); run.append((p + n * 7.6, p + n * 10.6, z, n))
        zs = gaussian_filter([r[2] for r in run], 2); u = 0
        for j in range(len(run) - 1):
            (a, a2, _, n), (b, b2, _, _) = run[j], run[j + 1]; za, zb = zs[j] + .08, zs[j + 1] + .08; L = np.linalg.norm(b - a); nn = (-n[0], -n[1], 0)
            k.face([(*a, -6), (*b, -6), (*b, zb), (*a, za)], "StoneWall", n=nn, uv=[(u, -6), (u + L, -6), (u + L, zb), (u, za)]); k.face([(*a, za), (*b, zb), (*b2, zb), (*a2, za)], "Flagstone", n=(0, 0, 1), u=(1, 0, 0)); k.face([(*a2, za), (*b2, zb), (*b2, zb - 1.2), (*a2, za - 1.2)], "Flagstone", n=(n[0], n[1], 0)); u += L
            mid = (a + b) / 2; near = min([math.hypot(mid[0] - q[0], mid[1] - q[1]) for q in BRIDGES] or [99]); A, B_ = a + n * .22, b + n * .22; k.beam((*A, za + .0), (*B_, zb + .0), .55, .24, "Flagstone", bev=.03)
            if near > 8.6: k.beam((*A, za + .5), (*B_, zb + .5), .3, .5, "Fieldstone"); k.beam((*A, za + .8), (*B_, zb + .8), .46, .14, "Flagstone")
            if near > 8.6 and j % 6 == 0: k.box((*A, za + .5), (.62, .62, 1.1), "Flagstone", (0, 0, math.degrees(math.atan2(n[1], n[0]))), bev=.05); (k.prop("LampShort", *A, za + 1.05) if j % 12 == 0 else None)
    for x0, x1 in ((-92, 46.6),):
        k.face([(x0, -131, -9), (x1, -131, -9), (x1, -131, .05), (x0, -131, .05)], "StoneWall", n=(0, -1, 0)); k.face([(x0, -131, .05), (x1, -131, .05), (x1, -128.2, .05), (x0, -128.2, .05)], "Flagstone", n=(0, 0, 1)); n = 46
        for i in range(n): k.box((x0 + (x1 - x0) * (i + .5) / n, -130.9, .0), ((x1 - x0) / n - .03, .7, .36), "Flagstone", bev=.05)
        for x in (x0, x1): k.face([(x, -131, -9), (x, -118, -9), (x, -118, .05), (x, -131, .05)], "StoneWall", n=(1 if x > 0 else -1, 0, 0))
    return k


def water():
    k = kit.Kit("Water", 1); H = HALF + 260; n = 20; [k.face([(-H + 2 * H * i / n, -H + 2 * H * j / n, SEA), (-H + 2 * H * (i + 1) / n, -H + 2 * H * j / n, SEA), (-H + 2 * H * (i + 1) / n, -H + 2 * H * (j + 1) / n, SEA), (-H + 2 * H * i / n, -H + 2 * H * (j + 1) / n, SEA)], "Water", n=(0, 0, 1), c=(1, 1, 1)) for i in range(n) for j in range(n) if (-H + 2 * H * j / n) < HALF]
    return k


def waterfall():
    """ม่านน้ำตกต้นแม่น้ำ ไหลตามหน้าผาลงแอ่ง"""
    k = kit.Kit("Waterfall", 2); p = river[2]; t = river[2] - river[12]; t = t / np.linalg.norm(t); n = np.array([-t[1], t[0]])
    def f(u, v): d = 17 * (1 - v) ** .8 - 1.5; w = (u - .5) * (11 - 3 * (1 - v)); q = p + t * d; z = max(hz(*q), SEA); return (*(q + n * w), z + 1.5 + .8 * math.sin(v * math.pi) - (1.4 if v > .97 else 0) - .5 * (2 * u - 1) ** 2)
    L = [0]; [L.append(L[-1] + (Vector(f(.5, (j + 1) / 14)) - Vector(f(.5, j / 14))).length) for j in range(14)]; k.cloth(f, 8, 14, "Falls", "#ffffff", uv=lambda u, v: (u * 11, -L[round(v * 14)])); return k


def walkers():
    """ชาวเมืองเดินวนไปกลับตามถนน: [(mesh, ขนาด, [จุด x y z ...ปิดวง])] เดินเลนขวาขาไป เลนซ้ายขากลับ"""
    r = random.Random(77); out = []; plan = (("harbor", 7, "Man Woman Noble Child Bard Merchant Guard"), ("royal", 4, "Guard Noble Woman Man"), ("west", 5, "Man Woman Farmer Elf Child"), ("ringS", 5, "Woman Man Child Dwarf Mage"), ("ringN", 5, "Man Woman Guard Bard Noble"), ("quay", 5, "Man Merchant Guard Woman Dwarf"), ("laneS", 4, "Woman Man Child Farmer"), ("laneK", 2, "Man Woman"), ("desertS", 3, "Nomad Merchant Nomad"), ("desertN", 3, "Nomad Woman Nomad"), ("desertE", 2, "Nomad Child"), ("snow", 3, "Snowfolk Dwarf Snowfolk"), ("snowE", 2, "Dwarf Snowfolk"), ("forest", 3, "Elf Elf Mage"), ("farm", 2, "Farmer Farmer"))
    for k, n, names in plan:
        P, w, _ = roads[k]; L = len(P); names = names.split()
        for i in range(n):
            ln = r.randint(28, 52); a = int((L - 12) * (i + .5) / n - ln / 2); a = min(max(5, a), max(5, L - ln - 6)); b = min(L - 6, a + ln)
            if k == "snow" and RT.query(P[a:b])[0].min() < 20: a = min(L - 30, int(np.argmax((RT.query(P)[0] > 20) & (np.arange(L) > 40)))); b = L - 6
            o = r.uniform(.28, .6) * w; pts = []
            for side, idx in ((1, range(a, b + 1, 3)), (-1, range(b, a - 1, -3))):
                for j in idx:
                    d = P[min(L - 1, j + 2)] - P[max(0, j - 2)]; d = d / np.linalg.norm(d); q = P[j] + np.array([d[1], -d[0]]) * side * o; pts.append((round(float(q[0]), 2), round(float(q[1]), 2), round(bridge_z(*q) or hz(*q), 2)))
            pts.append(pts[0]); out.append(dict(m="NPC_" + names[i % len(names)], s=round(r.uniform(.94, 1.05), 2), path=pts))
    return out


START = dict(p=(0.0, -31.0, 1.1), yaw=90)  # หันเข้าลานน้ำพุ
