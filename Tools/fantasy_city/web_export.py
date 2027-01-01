"""แพ็กเมืองเป็นไฟล์เล็กสำหรับเดินชมในเบราว์เซอร์:  python3 Tools/fantasy_city/web_export.py OUT_DIR
city.bin    = mesh ทุกชิ้น (+ รุ่นลดรายละเอียด) ผังวางของ พื้นดิน และตารางพื้นที่เดินได้ของทุกอาคาร
tex/*.jpg    = แผ่นรวม texture"""
import gzip, json, math, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import kit, textures, layout as L, buildings
import check_enter as CE
from kit import Vector
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, "tex"), exist_ok=True)
LAYERS = sorted({kit.EXTRA.get(m, (m, 0))[0] for m in list(kit.SIZE)}); CELL = 512; COLS = 4
blob = []; size = 0; T0 = time.time()
log = lambda *a: print(f"{time.time() - T0:5.1f}s", *a, flush=True)


def add(a):
    """ต่อ array เข้าไฟล์ คืน [offset, จำนวน]"""
    global size
    b = np.ascontiguousarray(a).tobytes(); o = size; pad = -len(b) % 4; blob.append(b + b"\0" * pad); size += len(b) + pad; return [o, int(a.size)]


def glow(m): return {"Lava": 2.2, "StainedGlass": .7}.get(m, kit.EXTRA.get(m, (m, 0))[1])


KIND = {"Smoke": 2, "Falls": 3, "Water": 4}
def kind(m): return KIND.get(m, 1 if m in kit.TWO_SIDED else 0)


def arrays(k):
    """รวมหน้าเป็นสามเหลี่ยม: ตำแหน่ง normal uv สี (ต่อมุม) และกลุ่มวัสดุ"""
    V = np.array(k.V, np.float64); n = np.array([len(f) for f in k.F]); loops = np.array([i for f in k.F for i in f]); st = np.concatenate([[0], np.cumsum(n)[:-1]]); fid = np.repeat(np.arange(len(n)), n); P = V[loops]; nx = np.roll(np.arange(len(loops)), -1); nx[st + n - 1] = st
    c = np.cross(P, P[nx]); fn = np.zeros((len(n), 3)); np.add.at(fn, fid, c); ar = np.linalg.norm(fn, axis=1, keepdims=True); fu = fn / np.maximum(ar, 1e-12); N = fu[fid]; sm = np.array(k.S)[fid]
    if sm.any():
        vn = np.zeros_like(V); np.add.at(vn, loops[sm], fn[fid][sm]); vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); N[sm] = vn[loops[sm]]
        # รอยต่อที่ตำแหน่งเดียวกัน (lathe ปิดวง) ให้ normal ตรงกัน
    for v, q in k.NV.items(): N[loops == v] = q if len(k.NV) < 4 else N[loops == v]
    if len(k.NV) >= 4: M = np.zeros((len(V), 3)); h = np.zeros(len(V), bool); i = np.array(list(k.NV)); M[i] = np.array(list(k.NV.values())); h[i] = True; w = h[loops]; N[w] = M[loops][w]
    U = np.array(k.U, np.float64); lo = np.full((len(n), 2), 1e9); np.minimum.at(lo, fid, U); U = U - np.floor(lo + 1e-6)[fid]; C = np.array(k.C)[fid]; m = np.array(k.M)[fid]
    tri = []; 
    for a in range(1, n.max() - 1): s = np.nonzero(n > a + 1)[0]; tri.append(np.stack([st[s], st[s] + a, st[s] + a + 1], 1))
    T = np.concatenate(tri); return P, N, U, C, m, T, fid, ar[:, 0] / 2


def pack(k, sel=None, grow=None):
    P, N, U, C, m, T, fid, ar = arrays(k)
    if grow is not None: P = grow(P, fid)
    if sel is not None: T = T[sel[fid[T[:, 0]]]]
    if not len(T): return None
    lay = np.array([LAYERS.index(kit.EXTRA.get(x, (x, 0))[0]) for x in k.mats])[m]; gl = np.array([min(255, round(glow(x) * 50)) for x in k.mats])[m]; kd = np.array([kind(x) for x in k.mats])[m]
    lo, hi = P.min(0), P.max(0); sc = float(max(np.abs(lo).max(), np.abs(hi).max(), .01)); q = np.round(P / sc * 32767).astype(np.int16); nn = np.round(np.clip(N, -1, 1) * 127).astype(np.int8); u = np.round(np.clip(U, -15.9, 15.9) * 2048).astype(np.int16); cc = np.round(np.sqrt(np.clip(C, 0, 1)) * 255).astype(np.uint8)
    R = np.zeros((len(P), 20), np.uint8); R[:, 0:6] = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1).astype(np.int16).view(np.uint8).reshape(-1, 6); R[:, 6] = lay; R[:, 7] = gl; R[:, 8:11] = np.stack([nn[:, 0], nn[:, 2], -nn[:, 1]], 1).view(np.uint8); R[:, 11] = 0; R[:, 12:16] = u.view(np.uint8).reshape(-1, 4); R[:, 16:19] = cc; R[:, 19] = 255
    used = np.unique(T); un, inv = np.unique(R[used].view("V20").ravel(), return_inverse=True); mp = np.zeros(len(P), np.int64); mp[used] = inv; un = un.view(np.uint8).reshape(-1, 20); groups = {}; idx = []; off = 0; tk = kd[T[:, 0]]
    first = np.full(len(un), 1 << 40); np.minimum.at(first, mp[T.ravel()], np.arange(T.size)); od = np.argsort(first); rk = np.empty_like(od); rk[od] = np.arange(len(od)); un = un[od]; I = rk[mp[T]]  # เรียง vertex ตามการใช้ บีบอัดได้ดี
    for g in np.unique(tk): t = I[tk == g]; groups[int(g)] = [off, int(t.size)]; off += t.size; idx.append(t)
    I = np.concatenate(idx).ravel(); nv = len(un); wide = nv > 65535
    planar = [un[:, j] for j in range(20)]; d = I.astype(np.int64); d = np.diff(d, prepend=0); zz = ((d << 1) ^ (d >> 63)).astype(np.uint32)
    vb = np.concatenate([np.diff(c.astype(np.int16), prepend=0).astype(np.uint8) if j < 6 or 8 <= j < 19 else c for j, c in enumerate(planar)]); ib = zz.astype(np.uint32).view(np.uint8).reshape(-1, 4)[:, :3].T.ravel()
    return dict(s=round(sc, 5), n=nv, v=add(vb)[0], i=add(ib)[0], ni=int(len(I)), g=groups)


def lod(k, big):
    """รุ่นไกล: ตัดของข้างในและชิ้นเล็ก ใบไม้เหลือ 1/4 แต่ใหญ่ขึ้น"""
    nf = len(k.F); sel = np.ones(nf, bool); fol = k.mats.index("Foliage") if "Foliage" in k.mats else -1; M = np.array(k.M); isf = M == fol; grow = None
    if isf.any(): i = np.nonzero(isf)[0]; sel[i] = False; sel[i[::4]] = True
    def grow(P, fid): w = isf[fid]; c = np.zeros((nf, 3)); np.add.at(c, fid, P); c /= np.bincount(fid)[:, None]; P = P.copy(); P[w] = c[fid[w]] + (P[w] - c[fid[w]]) * 1.85; return P
    if big:
        V = np.array(k.V); A, F = [], [f for f in k.F]; b = BVHTree.FromPolygons(k.V, F); dirs = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for e in (.04, .5, 1.1) for a in np.arange(0, 6.28, .785)]
        for i, f in enumerate(F):
            if isf[i]: continue
            p = [Vector(k.V[j]) for j in f]; c = sum(p, Vector()) / len(p); n = (p[1] - p[0]).cross(p[2] - p[0]) + ((p[2] - p[0]).cross(p[3] - p[0]) if len(p) > 3 else Vector()); a = n.length / 2
            if a < .012 and max((p[j] - p[j - 1]).length for j in range(len(p))) < .5: sel[i] = False; continue
            n.normalize(); pts = [c] + ([c.lerp(v, .7) for v in p] + [c.lerp((p[j] + p[j - 1]) / 2, .6) for j in range(len(p))] if a > .25 else []); sel[i] = any(b.ray_cast(q + n * .03, d, 40)[0] is None for q in pts for d in [n] + [d for d in dirs if d.dot(n) > .05])
    return sel, grow


def nav(n):
    """ตารางพื้นเดินได้ในอาคาร: ช่อง .2 ม. หลายชั้น"""
    V, F = [], []; CE.gather(n, Matrix.Identity(4), V, F); k = CE.part(n); b = BVHTree.FromPolygons(V, F); A = np.array(k.V); G = CE.G; g = A[(A[:, 2] > -.2) & (A[:, 2] < 2.6)]; lo, hi = g.min(0), g.max(0)
    if n in ("CityWall", "CityWallStair", "StoneBridge", "Pier"): lo, hi = A.min(0), A.max(0)
    if n == "TreeHouse": lo, hi = np.array([-8.3, -8.3, 0]), np.array([8.3, 8.3, 0])
    i0, i1, j0, j1 = math.floor((lo[0] - .9) / G), math.ceil((hi[0] + .9) / G), math.floor((lo[1] - .9) / G), math.ceil((hi[1] + .9) / G); D = Vector((0, 0, -1)); S = CE.STEP; RAD = .28
    def floor(x, y, z): h = b.ray_cast(Vector((x, y, z + S + .02)), D, S * 2 + .3); h = h[0].z if h[0] else -9; return max(h, 0.0) if z < S + .3 else h
    def clear(x, y, z): return all(b.find_nearest(Vector((x, y, z + q)), RAD)[0] is None for q in (S + RAD - .02, 1.1, 1.5))
    seen = {}; todo = []
    def seed(i, j, z):
        if clear(i * G, j * G, z): seen[(i, j, round(z / .9))] = z; todo.append((i, j, z))
    for i in range(i0, i1 + 1): seed(i, j0, 0.); seed(i, j1, 0.)
    for j in range(j0, j1 + 1): seed(i0, j, 0.); seed(i1, j, 0.)
    if n in ("CityWall", "CityWallStair", "StoneBridge", "Pier"):
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                h = b.ray_cast(Vector((i * G, j * G, 30)), D, 60)
                if h[0] and h[1].z > .6 and abs(j * G) < (hi[1] - lo[1]) / 2 and (i, j, round(h[0].z / .9)) not in seen: seed(i, j, h[0].z)
    while todo:
        i, j, z = todo.pop()
        for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            x, y = i + a, j + c
            if not (i0 <= x <= i1 and j0 <= y <= j1): continue
            f = floor(x * G, y * G, z)
            if f < z - .5: continue
            key = (x, y, round(f / .9))
            if key in seen or not clear(x * G, y * G, f): continue
            seen[key] = f; todo.append((x, y, f))
    lv = {}
    for (i, j, _), z in seen.items(): lv.setdefault((i - i0, j - j0), []).append(z)
    W, H = i1 - i0 + 1, j1 - j0 + 1; nl = max(map(len, lv.values())); R = np.full((nl, H, W), 65535, np.uint16)
    for (i, j), zs in lv.items():
        for l, z in enumerate(sorted(zs)): R[l, j, i] = round((z + 8) * 200)
    return dict(i0=i0, j0=j0, w=W, h=H, l=nl, o=add(R)[0]), len(seen)


def main():
    L.build(); log("layout"); K = L.kitof; walkers = L.walkers(); names = sorted({i["m"] for i in L.ITEMS} | {d["m"] for d in L.DOORS} | {w["m"] for w in walkers} | {"SmokeCard"}); head = dict(layers=LAYERS, mesh=[], nav={}, cols=COLS); MI = {n: i for i, n in enumerate(names)}
    ext = [L.river_walls(), L.waterfall()]; [L.ITEMS.append(dict(p, tag="World")) for p in ext[0].props]
    for n in sorted({p["m"] for p in ext[0].props} - set(names)): names.append(n); MI[n] = len(names) - 1
    for k in ext: names.append(k.name); MI[k.name] = len(names) - 1; L.CACHE[k.name] = k; L.ITEMS.append(dict(m=k.name, p=(0, 0, 0), yaw=0, s=1, tag="World"))
    for q in L.SMOKE: L.ITEMS.append(dict(m="SmokeCard", p=q, yaw=(q[0] * 97) % 360, s=.8, tag="Smoke"))
    tris = [0, 0]
    for n in names:
        k = K(n); V = np.array(k.V); big = n in buildings.B and n not in ("Pier",); d = pack(k); d["m"] = n; d["r"] = round(float(np.linalg.norm(V, axis=1).max()), 2); d["h"] = [round(float(v), 2) for v in (*V.min(0), *V.max(0))]; b = V[(V[:, 2] > .15) & (V[:, 2] < 1.5)]; d["b"] = [round(float(v), 2) for v in (*b.min(0)[:2], *b.max(0)[:2])] if len(b) else None; tris[0] += k.tris()
        if big or ("Foliage" in k.mats and k.tris() > 150): sel, grow = lod(k, big); e = pack(k, sel, grow); d["lod"] = e; tris[1] += e["ni"] // 3
        if n in buildings.B: d["bld"] = 1
        head["mesh"].append(d)
    log("mesh", size / 1e6, "MB", tris)
    for n in names:
        if n in buildings.B: head["nav"][MI[n]], c = nav(n)
    log("nav", size / 1e6)
    # ผังวางของ: แยกบ้าน/ของข้างในไว้ที่ tag
    I = sorted(L.ITEMS, key=lambda i: MI[i["m"]]); s3 = lambda s: s if isinstance(s, tuple) else (s, s, s); inside = lambda i: 1 if i["tag"] in buildings.B and i["m"] not in buildings.B else 0
    head["items"] = dict(n=len(I), id=add(np.array([MI[i["m"]] for i in I], np.uint16))[0], f=add(np.array([(*i["p"], i["yaw"], *s3(i["s"])) for i in I], np.float32))[0], t=add(np.array([inside(i) for i in I], np.uint8))[0])
    head["doors"] = [[MI[d["m"]], *d["p"], d["yaw"], d["open"]] for d in L.DOORS]; head["lights"] = [[*l["p"], l["e"], int(l["c"][1:], 16)] for l in L.LIGHTS]; head["walkers"] = [[MI[w["m"]], w["s"], [v for p in w["path"] for v in p]] for w in walkers]; head["start"] = [*L.START["p"], L.START["yaw"]]
    # พื้นดิน
    tl, (a, Z) = L.terrain_tiles(); head["ground"] = dict(n=len(a), half=L.HALF, o=add(np.round((Z + 20) * 400).clip(0, 65535).astype(np.uint16))[0])
    n = 561; a = np.linspace(-L.HALF, L.HALF, n); X, Y = np.meshgrid(a, a); W = L.height(X, Y); dr, ri = L.RT.query(np.stack([X.ravel(), Y.ravel()], 1)); dr = dr.reshape(X.shape); ry = L.river[ri, 1].reshape(X.shape); bank = (dr > 7.2) & (dr < 11.2) & (ry < 104) & (ry > -127); i0 = [max(L.hz(*(p + (p * 0))), 0) for p in ()]
    wz = {}
    for i in range(0, len(L.river), 3):
        for s in (-1, 1): t = L.river[min(len(L.river) - 1, i + 2)] - L.river[max(0, i - 2)]; t = t / np.linalg.norm(t); wz[(i // 3, s)] = max(L.hz(*(L.river[i] + np.array([-t[1], t[0]]) * s * 11.5)), 0) + .08
    for j, i in zip(*np.nonzero(bank)): q = L.river[ri.reshape(X.shape)[j, i]]; r_ = ri.reshape(X.shape)[j, i]; t = L.river[min(len(L.river) - 1, r_ + 2)] - L.river[max(0, r_ - 2)]; s = 1 if (-t[1] * (X[j, i] - q[0]) + t[0] * (Y[j, i] - q[1])) > 0 else -1; W[j, i] = max(W[j, i], wz[(min(r_ // 3, (len(L.river) - 1) // 3), s)])
    W[(dr <= 7.2) & (ry < 104)] = -6; head["walk"] = dict(n=n, o=add(np.round((W + 20) * 400).clip(0, 65535).astype(np.uint16))[0])
    h = json.dumps(head, separators=(",", ":"), ensure_ascii=False).encode(); h += b" " * (-len(h) % 4); raw = np.uint32(len(h)).tobytes() + h + b"".join(blob)
    with open(os.path.join(OUT, "city.bin"), "wb") as f: f.write(gzip.compress(raw, 9, mtime=0))
    log("bin", len(raw) / 1e6, "->", os.path.getsize(os.path.join(OUT, "city.bin")) / 1e6, "MB", len(h) / 1e3, "KB header")
    sheets()


def sheets():
    """texture -> แผ่นรวม 4 คอลัมน์"""
    rows = math.ceil(len(LAYERS) / COLS); S = {k: Image.new("RGB", (COLS * CELL, rows * CELL)) for k in "bna"}; rough = []
    for i, n in enumerate(LAYERS):
        at = (i % COLS * CELL, i // COLS * CELL); p = os.path.join(textures.OUT, f"T_FC_{n}_BC.png"); a = os.path.exists(p); im = Image.open(p if a else p[:-3] + "jpg"); al = im.getchannel("A") if im.mode == "RGBA" else Image.new("L", im.size, 255); S["b"].paste(im.convert("RGB").resize((CELL, CELL), Image.LANCZOS), at); S["a"].paste(al.resize((CELL, CELL), Image.BOX), at); S["n"].paste(Image.open(p.replace("_BC.png", "_N.jpg")).convert("RGB").resize((CELL, CELL), Image.BOX), at); o = np.asarray(Image.open(p.replace("_BC.png", "_ORM.jpg")).resize((32, 32))).reshape(-1, 3).mean(0) / 255; rough.append([round(float(o[1]), 2), round(float(o[2]), 2)])
    t = os.path.join(OUT, "tex"); S["b"].save(f"{t}/bc.jpg", quality=84); S["n"].save(f"{t}/n.jpg", quality=82); S["a"].convert("L").resize((COLS * 256, rows * 256)).save(f"{t}/a.jpg", quality=85); json.dump(dict(rough=rough, tile={k: kit.SIZE[k] for k in GROUND}), open(f"{t}/info.json", "w"))
    g = Image.new("RGB", (4 * CELL, 4 * CELL))
    for i, n in enumerate(GROUND): g.paste(Image.open(os.path.join(textures.OUT, f"T_FC_{n}_BC.jpg")).resize((CELL, CELL), Image.LANCZOS), (i % 4 * CELL, i // 4 * CELL)); g.paste(Image.open(os.path.join(textures.OUT, f"T_FC_{n}_N.jpg")).resize((CELL, CELL), Image.LANCZOS), (i % 4 * CELL, (2 + i // 4) * CELL))
    g.save(f"{t}/ground.jpg", quality=84)
    for i in (1, 2): Image.open(os.path.join(textures.OUT, f"T_FC_Splat{i}.png")).convert("RGB").resize((1024, 1024), Image.BOX).save(f"{t}/splat{i}.jpg", quality=90, subsampling=0)
    log("tex", {f: os.path.getsize(f"{t}/{f}") // 1000 for f in os.listdir(t)})


GROUND = ("Grass", "Dirt", "Cobble", "Rock", "Sand", "Snow", "Forest")
if __name__ == "__main__": main()
