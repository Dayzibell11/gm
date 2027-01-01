"""ตรวจว่าเดินเข้าอาคารได้จริง: จำลองแคปซูลผู้เล่น (รัศมี .34 สูง 1.76 ก้าวขึ้นได้ .45 ม.) เดินจากหน้าบ้านผ่านประตูที่เปิดอยู่ แล้วขึ้นทุกชั้น
  python3 Tools/fantasy_city/check_enter.py [ชื่ออาคาร ...]"""
import math, os, sys, time
from collections import deque
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kit
from kit import Vector
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import buildings, props

RAD, H, STEP, G = .33, 1.76, .45, .2
THIN = ("Grass", "Fern", "Carpet", "Bunting", "Lantern", "Laundry", "Candle", "Mug", "Plate", "FoodSet", "TeaSet", "WallBanner", "Painting", "HangLantern", "Chandelier", "FairyLantern", "FloatCrystal", "Cushion", "Smoke", "Fire", "RugRoll")
CACHE = {}


def part(n):
    if n not in CACHE: k = (buildings.B.get(n) or props.P[n])(); CACHE[n] = k
    return CACHE[n]


def gather(n, mx, V, F, top=True):
    k = part(n); b = len(V); skip = {i for i, m in enumerate(k.mats) if m in ("Foliage", "Smoke")}
    if top or not any(n.startswith(t) for t in THIN): V += [mx @ Vector(v) for v in k.V]; F += [tuple(i + b for i in f) for f, m in zip(k.F, k.M) if m not in skip]
    T = lambda p, yaw, s=1: mx @ Matrix.Translation(Vector(p)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(s, 4)
    for p in k.props: gather(p["m"], T(p["p"], p["yaw"], p["s"]), V, F, False)
    for d in k.doors: gather(d["m"], T(d["p"], d["yaw"] + d["open"]), V, F, False)


def check(n):
    V, F = [], []; gather(n, Matrix.Identity(4), V, F); k = part(n); b = BVHTree.FromPolygons(V, F); A = np.array(k.V); g = A[(A[:, 2] > -.2) & (A[:, 2] < 2.6)]; lo, hi = g.min(0), g.max(0); zmax = A[:, 2].max()
    down = Vector((0, 0, -1))
    def floor(x, y, z):
        h = b.ray_cast(Vector((x, y, z + STEP + .02)), down, STEP * 2 + .3); h = h[0].z if h[0] else -9; return max(h, 0.0) if z < STEP + .3 else h
    def clear(x, y, z): return all(b.find_nearest(Vector((x, y, z + q)), RAD)[0] is None for q in (STEP + RAD - .02, 1.1, H - RAD))
    sx = round(k.doors[0]["p"][0] / G) if k.doors else 0; ok = None
    for dy in range(4, 24):
        for dx in (0, 2, -2, 4, -4, 8, -8):
            x, y = (sx + dx) * G, lo[1] - dy * .15
            if clear(x, y, 0): ok = (sx + dx, round(y / G)); break
        if ok: break
    if not ok: return None
    q = deque([(ok[0], ok[1], 0.0)]); seen = {(ok[0], ok[1], 0)}; cells = []
    fl, fh = A.min(0), A.max(0); x0, x1, y0, y1 = fl[0] - 1, fh[0] + 1, lo[1] - 3, fh[1] + 1
    while q:
        i, j, z = q.popleft(); cells.append((i * G, j * G, z))
        for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            x, y = (i + a) * G, (j + c) * G
            if not (x0 < x < x1 and y0 < y < y1): continue
            f = floor(x, y, z)
            if f < z - .6: continue
            key = (i + a, j + c, round(f / .9))
            if key in seen or not clear(x, y, f): continue
            seen.add(key); q.append((i + a, j + c, f))
    C = np.array(cells); roof = np.array([b.ray_cast(Vector((x, y, z + 1.9)), Vector((0, 0, 1)), 40)[0] is not None for x, y, z in C]); inn = C[roof & (C[:, 0] > lo[0] + .3) & (C[:, 0] < hi[0] - .3) & (C[:, 1] > lo[1] + .3) & (C[:, 1] < hi[1] - .3)]
    lv = {}
    for z in C[:, 2]: lv[round(z / .25) * .25] = lv.get(round(z / .25) * .25, 0) + G * G
    return dict(inside=len(inn) * G * G, top=float(C[:, 2].max()), levels={k: round(v, 1) for k, v in sorted(lv.items()) if v > 2.5 and k > 0})


if __name__ == "__main__":
    bad = 0
    for n in sys.argv[1:] or [b for b in buildings.B if b not in ("CityWall", "CityWallStair", "StoneBridge", "Pier")]:
        t = time.time(); r = check(n); fine = r and r["inside"] > (6 if n not in ("Gatehouse", "CityWallStair") else 0); bad += not fine; print("OK  " if fine else "BAD ", n, r and f'ในอาคาร {r["inside"]:.0f} ตร.ม. สูงสุด {r["top"]:.1f} ม. ชั้น {r["levels"]}', f"{time.time() - t:.1f}s", flush=True)
    sys.exit(bad > 0)
