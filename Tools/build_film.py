"""เตรียมไฟล์สำหรับหนังสั้น film/ : ตัวละครเต็มความละเอียด (ถอดปลอกข้อมือออกเป็นชิ้น), ปลอกข้อมือสองซีก, สีหน้า, ท่าหลัก
python3 Tools/build_film.py [chars|faces|poses]   ต้องการ numpy scipy pillow
อ่าน GLB ตรง ๆ ไม่ผ่าน Blender  พิกัด: เมตร, Y ขึ้น, หน้า +Z, ซ้าย +X
"""
import io, json, math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial.transform import Rotation as Rot

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_web import Pack, KIND, hexc, lin_srgb, srgb_lin, u8
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORG, OUT = os.path.join(ROOT, "SourceArt", "Original"), os.path.join(ROOT, "film", "assets")
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path):
        b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]
        self.j = json.loads(b[20:20 + n]); self.b = b[28 + n:]

    def acc(self, i, norm=True):
        a = self.j["accessors"][i]; t = CT[a["componentType"]]; c = NC[a["type"]]; n = a["count"]; out = np.zeros((n, c), t)
        if "bufferView" in a:
            v = self.j["bufferViews"][a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride", 0) or c * np.dtype(t).itemsize
            out = np.lib.stride_tricks.as_strided(np.frombuffer(self.b, np.uint8, offset=o, count=s * (n - 1) + c * np.dtype(t).itemsize), (n, c * np.dtype(t).itemsize), (s, 1)).copy().view(t).reshape(n, c)
        if "sparse" in a:
            s = a["sparse"]; vi, vv = self.j["bufferViews"][s["indices"]["bufferView"]], self.j["bufferViews"][s["values"]["bufferView"]]
            idx = np.frombuffer(self.b, CT[s["indices"]["componentType"]], s["count"], vi.get("byteOffset", 0) + s["indices"].get("byteOffset", 0))
            out[idx] = np.frombuffer(self.b, t, s["count"] * c, vv.get("byteOffset", 0) + s["values"].get("byteOffset", 0)).reshape(-1, c)
        if norm and a.get("normalized"): return np.maximum(out / np.iinfo(t).max, -1).astype(np.float32)
        return out

    def image(self, name):
        im = next(i for i in self.j["images"] if i["name"] == name); v = self.j["bufferViews"][im["bufferView"]]; o = v.get("byteOffset", 0)
        im = Image.open(io.BytesIO(self.b[o:o + v["byteLength"]])).convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); return bg.convert("RGB")


def bones():
    from build_characters import BONE
    return BONE


def skeleton(g):
    B = bones(); sk = g.j["skins"][0]; nodes = g.j["nodes"]; J = sk["joints"]; names = [B[nodes[i]["name"]] for i in J]
    ib = g.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); W = np.linalg.inv(ib)
    par = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    return names, [J.index(par[i]) if par.get(i) in J else -1 for i in J], W[:, :3, 3], J


def finger_base(g, clip):
    """การหมุนเทียบกระดูกแม่ในแกนโลก ของเฟรมแรกในคลิปเดิม (ใช้กับนิ้ว)"""
    names, par, head, J = skeleton(g); nodes = g.j["nodes"]; an = next(a for a in g.j["animations"] if a["name"] == clip)
    rest = {i: np.array(nodes[i].get("rotation", [0, 0, 0, 1]), float) for i in J}; cur = dict(rest)
    for c in an["channels"]:
        if c["target"]["path"] == "rotation" and c["target"]["node"] in cur: cur[c["target"]["node"]] = g.acc(an["samplers"][c["sampler"]]["output"])[0].astype(float)
    def world(q):
        out = [None] * len(J)
        def go(k):
            if out[k] is None: out[k] = Rot.from_quat(q[J[k]]) if par[k] < 0 else go(par[k]) * Rot.from_quat(q[J[k]])
            return out[k]
        return [go(k) for k in range(len(J))]
    a, r = world(cur), world(rest); d = [x * y.inv() for x, y in zip(a, r)]
    return {n: [round(float(v), 5) for v in (d[par[k]].inv() * d[k] if par[k] >= 0 else d[k]).as_quat()] for k, n in enumerate(names) if any(f in n for f in ("thumb", "index", "middle", "ring", "pinky", "hand"))}


def rigid(a, b):
    """หา (scale, R, t) ที่พา a ไปทับ b"""
    ca, cb = a.mean(0), b.mean(0); u, s, vt = np.linalg.svd((b - cb).T @ (a - ca)); d = np.sign(np.linalg.det(u @ vt)); D = np.diag([1, 1, d]); R = u @ D @ vt
    k = (s * [1, 1, d]).sum() / ((a - ca) ** 2).sum(); return k, R, cb - k * R @ ca


SLOTS = {"Hair": (0, 0, 1024), "Ear": (1024, 0, 512), "Neck": (1024, 512, 512)}  # ในภาพ 2048x1024


def color_cols(mat, uv, n, ink):
    e = mat["extras"]; name = mat["name"]; B, S = hexc(e["base"]) if "base" in e else np.ones(3), hexc(e["shade"]) if "shade" in e else np.ones(3) * .8
    tex = "baseColorTexture" in mat.get("pbrMetallicRoughness", {}); kind = KIND(name); u = np.zeros((n, 2), np.float32)
    if tex:
        S = lin_srgb(np.minimum(1, srgb_lin(S) / np.maximum(srgb_lin(B), 1e-3))); B = np.ones(3)
        if name == "Face": kind = 5; u = uv
        else: x, y, w = SLOTS[name]; t = np.clip(uv, .003, .997); u = np.stack([(x + t[:, 0] * w) / 2048, (y + t[:, 1] * w) / 1024], 1)
    if name == "Smile" or "Smile" in name: kind = 6
    if not tex: u = np.tile([1800 / 2048, 800 / 1024], (n, 1))
    base = np.tile(np.r_[u8(B), 255], (n, 1)).astype(np.uint8); base[:, 3] = u8(ink); shade = np.tile(np.r_[u8(S), kind * 30], (n, 1)).astype(np.uint8)
    return base, shade, u.astype(np.float32), kind


def chars():
    os.makedirs(OUT, exist_ok=True)
    br = Glb(os.path.join(ORG, "bracelet.glb")); bn = br.j["nodes"]
    for name in ("min", "pokpong"):
        g = Glb(os.path.join(ORG, name + ".glb")); names, par, head, J = skeleton(g); order = {}; k = Pack()
        cols = {a: [] for a in ("position", "normal", "uv", "base", "shade", "skinIndex", "skinWeight", "viewR", "viewL", "soft")}; index = []; nv = 0; rest = {}
        at = Image.new("RGB", (2048, 1024), "white")
        for s, (x, y, w) in SLOTS.items(): at.paste(g.image(s.lower()).resize((w, w), Image.LANCZOS), (x, y))
        ImageDraw.Draw(at).rectangle((1536, 512, 2047, 1023), fill="white"); at.save(os.path.join(OUT, name + ".webp"), quality=94, method=6)
        for node in g.j["nodes"]:
            if "mesh" not in node: continue
            m = g.j["meshes"][node["mesh"]]
            for p in m["primitives"]:
                A = p["attributes"]; P = g.acc(A["POSITION"]).astype(np.float32); n = len(P); mat = g.j["materials"][p["material"]]; mn = mat["name"]
                if m["name"].startswith("Bracelet"): rest[m["name"]] = (P, g.acc(A["JOINTS_0"]), g.acc(A["WEIGHTS_0"])); continue
                N = g.acc(A["NORMAL"]).astype(np.float32); uv = g.acc(A["TEXCOORD_0"]).astype(np.float32) if "TEXCOORD_0" in A else np.zeros((n, 2), np.float32)
                noink = any(q in mn for q in ("Line", "Glow", "SkinShade", "Smile", "Nail", "Lace", "Button", "Buckle")) or m["name"].startswith(("FaceShade", "BeltHoles"))
                ink = np.zeros(n) if noink else g.acc(A["_OUTLINE"]).reshape(-1).astype(float) if "_OUTLINE" in A else np.ones(n)
                base, shade, u, kind = color_cols(mat, uv, n, np.clip(ink, 0, 1))
                tg = p.get("targets", []); nm = m.get("extras", {}).get("targetNames", [])
                V = {q: g.acc(tg[nm.index(q)]["POSITION"]).astype(np.float32) if q in nm and "POSITION" in tg[nm.index(q)] else np.zeros((n, 3), np.float32) for q in ("View34_R", "View34_L")}
                soft = np.zeros((n, 2)); hc = np.array([0, 1.585, -.005])
                if kind == 2: soft[:, 0] = np.clip((np.linalg.norm((P - hc) / [1, 1.15, 1], axis=1) - .088) / .055, 0, 1) ** 1.3
                if kind == 3: soft[:, 1] = np.clip(np.maximum((np.abs(P[:, 0]) - .15) / .12, (1.22 - P[:, 1]) / .3 * .55), 0, 1)
                for a, v in zip(cols, (P, N, u, base, shade, g.acc(A["JOINTS_0"]).astype(np.uint8), g.acc(A["WEIGHTS_0"]).astype(np.float32), V["View34_R"], V["View34_L"], u8(soft))): cols[a].append(v)
                index.append(g.acc(p["indices"]).reshape(-1).astype(np.uint32) + nv); nv += n
        C = {a: np.concatenate(v) for a, v in cols.items()}; C["normal"] = np.concatenate([np.round(np.clip(C["normal"], -1, 1) * 127).astype(np.int8), np.zeros((nv, 1), np.int8)], 1)
        C["skinWeight"] = u8(C["skinWeight"] / C["skinWeight"].sum(1, keepdims=True)); C["soft"] = np.concatenate([C["soft"], np.zeros((nv, 2), np.uint8)], 1)
        k.meta["attr"] = {a: k.add(v) for a, v in C.items()}; idx = np.concatenate(index); k.meta["index"] = k.add(idx)
        k.meta["bones"] = [dict(n=n, p=p, h=[round(float(x), 5) for x in h]) for n, p, h in zip(names, par, head)]
        # ปลอกข้อมือ: ใช้โมเดลใหม่ วางทับตำแหน่งเดิมบนข้อมือ
        k.meta["wrist"] = {}
        for side, s in (("l", "L"), ("r", "R")):
            off = np.array(bn[8]["translation"], float); a, b = [], []
            for h in "LR":
                P = br.acc(br.j["meshes"][[x["name"] for x in bn].index(f"Bracelet.{h}.dark") - (0 if h == "L" else 1)]["primitives"][0]["attributes"]["POSITION"]).astype(float) + off
                a.append(P); b.append(rest[f"Bracelet{s}.{h}.dark"][0].astype(float))
            a, b = np.concatenate(a), np.concatenate(b); sc, R, t = rigid(a, b); err = np.abs(sc * a @ R.T + t - b).max()
            w = np.zeros(len(names)); np.add.at(w, rest[f"Bracelet{s}.L.dark"][1].reshape(-1), rest[f"Bracelet{s}.L.dark"][2].reshape(-1)); bone = names[int(w.argmax())]
            k.meta["wrist"][side] = dict(bone=bone, s=round(float(sc), 5), q=[round(float(x), 6) for x in Rot.from_matrix(R).as_quat()], t=[round(float(x), 5) for x in t]); print("  ", name, side, bone, "สเกล", round(sc, 4), "คลาด (m)", round(float(err), 5))
        save(k, name); print("   tris", len(idx) // 3, "verts", nv)
    # ปลอกข้อมือสองซีก หมุนรอบบานพับ
    k = Pack(); k.meta["half"] = {}
    for h, ni in (("L", 8), ("R", 17)):
        cols = {a: [] for a in ("position", "normal", "base", "shade")}; index = []; nv = 0
        for c in bn[ni]["children"]:
            p = br.j["meshes"][bn[c]["mesh"]]["primitives"][0]; mat = br.j["materials"][p["material"]]; P = br.acc(p["attributes"]["POSITION"]).astype(np.float32); n = len(P)
            N = np.round(np.clip(br.acc(p["attributes"]["NORMAL"]), -1, 1) * 127).astype(np.int8); base, shade, _, _ = color_cols(mat, None, n, np.zeros(n) if any(q in mat["name"] for q in ("Glow", "Line")) else np.ones(n) * .3)
            if mat["name"] == "GlowCore": shade[:, 3] = 7 * 30
            for a, v in zip(cols, (P, np.concatenate([N, np.zeros((n, 1), np.int8)], 1), base, shade)): cols[a].append(v)
            index.append(br.acc(p["indices"]).reshape(-1).astype(np.uint32) + nv); nv += n
        an = next(a for a in br.j["animations"] if a["name"] == "Open_" + h); s = an["samplers"][0]; q = br.acc(s["output"])
        k.meta["half"][h] = dict(attr={a: k.add(np.concatenate(v)) for a, v in cols.items()}, index=k.add(np.concatenate(index)), pivot=bn[ni]["translation"], open=[round(float(x), 5) for x in q[np.argmax(np.abs(q[:, :3]).max(1))]])
        print("   ซีก", h, k.meta["half"][h]["open"], "tris", sum(len(i) for i in index) // 3, "keys", np.round(q, 2).tolist()[:6])
    save(k, "bracelet")


def save(k, name):
    json.dump(k.meta, open(os.path.join(OUT, name + ".json"), "w"), separators=(",", ":")); open(os.path.join(OUT, name + ".bin"), "wb").write(k.buf); print("  ", name, len(k.buf) // 1024, "KB")


# --------------------------------------------------------------------------- สีหน้า วาดทับ texture หน้าเดิม
def faces():
    cfg = dict(min=dict(brow=[(400, 640, 900, 770), (1150, 640, 1650, 770)], fold=(780, 868), eye=[(400, 800, 850, 1092), (1200, 800, 1640, 1092)], iris=[(658, 966, 92, 104), (1390, 966, 92, 104)], mouth=(1024, 1612), wipe=(770, 1560, 1280, 1760), line="#2a0f0c", skin2="#d99b7c", glow=("#0b5fb0", "#38c6ff", "#d8fbff")),
               pokpong=dict(brow=[(350, 690, 900, 822), (1150, 690, 1700, 822)], fold=(810, 900), eye=[(380, 836, 840, 1080), (1220, 836, 1660, 1080)], iris=[(644, 962, 92, 92), (1404, 962, 92, 92)], mouth=(1024, 1648), wipe=(760, 1610, 1310, 1790), line="#1c0d0c", skin2="#c98a68", glow=("#b03a00", "#ff9a1f", "#fff0b0")))
    for name, c in cfg.items():
        im = Glb(os.path.join(ORG, name + ".glb")).image("face"); skin = im.getpixel((1024, 300)); W = im.size[0]
        def cut(box):
            r = im.crop(box); d = np.abs(np.asarray(r, int) - skin).sum(2); a = Image.fromarray(np.clip(d * 6, 0, 255).astype(np.uint8)); r = r.convert("RGBA"); r.putalpha(a); return r
        def place(dst, box, ang, dx, dy, sy=1., inner=1, sx=1.):
            """หมุนรอบหัวด้านใน (ใกล้สันจมูก) แล้วเลื่อน"""
            r = cut(box); full = Image.new("RGBA", im.size, (*skin, 0)); full.paste(r, box[:2]); px = box[2] if inner > 0 else box[0]; py = (box[1] + box[3]) / 2 if sy == 1 else box[3]
            a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)  # affine กลับทาง
            M = (ca / sx, sa / sx, px - (ca * (px + dx) + sa * (py + dy)) / sx, -sa / sy, ca / sy, py - (-sa * (px + dx) + ca * (py + dy)) / sy)
            full = full.transform(im.size, Image.AFFINE, M, Image.BICUBIC); dst.alpha_composite(full)
        def make(brow=(0, 0, 0), eye=None, lid=0, mouth=None, glow=False, shut=False):
            src = im.copy().convert("RGBA"); d = ImageDraw.Draw(src)
            for b in c["brow"] + c["eye"]: d.rectangle(b, fill=skin)
            for x in (0, 1):  # รอยพับเปลือกตา
                bx = c["eye"][x]; d.rectangle((bx[0], c["fold"][0], bx[2], bx[1] + 6), fill=skin)
            if mouth: d.rectangle(c["wipe"], fill=skin)
            for i, sg in ((0, 1), (1, -1)):
                if shut:
                    b = c["eye"][i]; y = b[3] - 95; xs = np.linspace(b[0] + 30, b[2] - 30, 40); up = 26 * np.sin(np.linspace(0, np.pi, 40)); tilt = np.linspace(-18, 26, 40) * sg
                    top = [(x, y + u + t) for x, u, t in zip(xs, up, tilt)]; bot = [(x, y + u + t + 7 + 17 * math.sin(math.pi * k / 39)) for k, (x, u, t) in enumerate(zip(xs, up, tilt))]
                    d.polygon(top + bot[::-1], fill=c["line"])
                    x0 = b[2] - 20 if sg > 0 else b[0] + 20
                    for dy in (-34, 30): d.line((x0, y + 26, x0 + 46 * sg, y + 26 + dy), fill=c["line"], width=9)
                else:
                    place(src, c["eye"][i], (eye or (0, 1))[0] * sg, 0, 0, (eye or (0, 1))[1], sg)
                place(src, c["brow"][i], brow[0] * sg, brow[1] * sg, brow[2], 1, sg)
            mx, my = c["mouth"]; d = ImageDraw.Draw(src); L = c["line"]
            if mouth == "shout":
                pts = [(-128, -34), (-60, -58), (60, -58), (128, -34), (116, 40), (70, 122), (0, 140), (-70, 122), (-116, 40)]; blob(src, mx, my + 6, pts, "#5a1518", L, 9)
                blob(src, mx, my + 6, [(-104, -34), (-52, -48), (52, -48), (104, -34), (92, 4), (0, 12), (-92, 4)], "#fffdf6", None, 0); blob(src, mx, my + 6, [(-66, 100), (-30, 66), (30, 66), (66, 100), (30, 124), (-30, 124)], "#d8625c", None, 0)
            elif mouth == "grit":
                pts = [(-118, -20), (-50, -36), (50, -36), (118, -20), (104, 36), (46, 52), (-46, 52), (-104, 36)]; blob(src, mx, my + 8, pts, "#fffdf6", L, 9); d.line([(mx - 108, my + 14), (mx, my + 20), (mx + 108, my + 14)], fill=L, width=6)
                for x in (-66, -24, 24, 66): d.line((mx + x, my - 22, mx + x, my + 54), fill="#8d7f7c", width=4)
            elif mouth == "firm":
                d.line([(mx - 104, my + 22), (mx - 40, my + 8), (mx + 40, my + 8), (mx + 104, my + 22)], fill=L, width=9, joint="curve"); d.polygon([(mx - 52, my + 58), (mx + 52, my + 58), (mx + 22, my + 74), (mx - 22, my + 74)], fill=c["skin2"])
            elif mouth == "smirk":
                d.line([(mx - 96, my + 16), (mx - 30, my + 20), (mx + 50, my + 6), (mx + 120, my - 30)], fill=L, width=9, joint="curve"); d.polygon([(mx - 40, my + 62), (mx + 60, my + 58), (mx + 30, my + 78), (mx - 14, my + 78)], fill=c["skin2"])
            out = src.convert("RGB")
            if glow and not shut:
                a = np.asarray(out).astype(float) / 255; lum = a.mean(2); A, B, H = (hexc(h) for h in c["glow"]); yy, xx = np.mgrid[0:W, 0:W]
                e = eye or (0, 1)
                for (x, y, rx, ry), bx, sg in zip(c["iris"], c["eye"], (1, -1)):
                    px = bx[2] if sg > 0 else bx[0]; an = math.radians(e[0] * sg); vx, vy = x - px, (y - bx[3]) * e[1]; x2, y2 = px + vx * math.cos(an) - vy * math.sin(an), bx[3] + vx * math.sin(an) + vy * math.cos(an)
                    r = np.sqrt(((xx - x2) / rx) ** 2 + ((yy - y2) / (ry * e[1])) ** 2); inside = (r < .96) & (lum > .11) & (lum < .82); v = np.clip((yy - (y2 - ry * e[1])) / (2 * ry * e[1]), 0, 1)[..., None]; col = A + (B - A) * np.clip(v * 1.7, 0, 1) + (H - B) * np.clip(v * 2 - 1, 0, 1); a = np.where(inside[..., None], col, a)
                    ring = np.exp(-((r - .52) / .10) ** 2)[..., None] * (r < .9)[..., None]; a = a + (H - a) * ring * .85
                out = Image.fromarray(u8(a))
            return out
        ang = 13 if name == "min" else 7; dn = 44 if name == "min" else 30
        E = dict(calm={}, focus=dict(brow=(ang * .6, 10, dn * .7), eye=(3, .9), mouth="firm"), angry=dict(brow=(ang, 14, dn + 8), eye=(5, .84), mouth="grit"), shout=dict(brow=(ang + 3, 16, dn + 14), eye=(6, .92), mouth="shout"),
                 pain=dict(brow=(ang + 4, 14, dn + 26), shut=True, mouth="grit"), smirk=dict(brow=(ang * .7, 10, dn * .6), eye=(3, .84), mouth="smirk"), shut=dict(brow=(2, 0, 26), shut=True, mouth="firm"))
        for e in ("focus", "angry", "shout", "smirk"): E["x" + e] = dict(E[e], glow=True)
        for e, a in E.items(): make(**a).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, f"{name}_{e}.webp"), quality=94, method=6)
    print("   faces ok")


def blob(img, x, y, pts, fill, line, w):
    """รูปปิดขอบมนจากจุดหยาบ (Catmull-Rom)"""
    P = np.array(pts, float); n = len(P); out = []
    for i in range(n):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        for t in np.linspace(0, 1, 12, endpoint=False): out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) + (x, y)))
    q = ImageDraw.Draw(img); q.polygon(out, fill=fill)
    if line: q.line(out + out[:2], fill=line, width=w, joint="curve")


# --------------------------------------------------------------------------- ท่าหลักจากคลังของเกม
def poses():
    import anim_library as al
    rec, real = {}, al.seq; last = []
    def spy(*k): last[:] = k; return real(*k)
    al.seq = spy; src = open(al.__file__).read(); ns = al.__dict__
    # ดักชื่อคลิป: seq ถูกเรียกก่อน add เสมอ
    code = src[src.index("def library():"):].replace("lib[name] = dict(", "REC[name] = list(LAST); LAST.clear(); lib[name] = dict(", 1); ns["REC"], ns["LAST"] = rec, last; exec(compile(code, "library", "exec"), ns); ns["library"]()
    g = Glb(os.path.join(ORG, "min.glb")); out = dict(clips={n: [[round(t, 3), p] for t, p, _ in k] for n, k in rec.items() if k and n[0] not in "R"}, stand=al.STAND, FP=al.FP, FM=al.FM, fist=finger_base(g, "Guard"), open=finger_base(g, "Idle"))
    json.dump(out, open(os.path.join(OUT, "poses.json"), "w"), separators=(",", ":")); print("   poses", len(out["clips"]), list(out["clips"]))


if __name__ == "__main__":
    for s in sys.argv[1:] or ["chars", "faces", "poses"]: print(s); globals()[s]()
