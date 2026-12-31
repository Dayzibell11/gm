"""แปลง asset ชุดเดียวกับฉบับ Unreal เป็นไฟล์เบา ๆ สำหรับเกมบนเว็บ (web/assets)
python3 Tools/build_web.py [chars|anims|env|grids|audio|fonts ...]   ไม่ใส่ = ทำทั้งหมด
พิกัดปลายทางเป็นของ three.js: หน่วยเมตร, Y ขึ้น  (Blender x,y,z -> x, z, -y)
ต้องการ: pip install bpy numpy scipy pillow fonttools brotli และ ffmpeg
"""
import json, math, os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ROOT, "SourceArt"), os.path.join(ROOT, "web", "assets")
CELL = .25  # ขนาดช่องของแผนที่การชน (เมตร)
LODS = {"": 36000, "_lo": 13000}


# --------------------------------------------------------------------------- ตัวช่วย
def srgb_lin(v): v = np.asarray(v, float); return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def lin_srgb(v): v = np.clip(np.asarray(v, float), 0, 1); return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)
def hexc(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def u8(v): return np.clip(np.round(np.asarray(v) * 255), 0, 255).astype(np.uint8)
def to_web(p): return np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)


class Pack:
    """รวมอาร์เรย์หลายชุดเป็นไฟล์เดียว: json บอกตำแหน่ง + bin เก็บข้อมูล"""
    def __init__(self): self.meta, self.buf = {}, bytearray()

    def add(self, arr):
        arr = np.ascontiguousarray(arr)
        while len(self.buf) % 4: self.buf.append(0)
        ref = [len(self.buf), arr.size, arr.dtype.name]; self.buf += arr.tobytes(); return ref

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        json.dump(self.meta, open(os.path.join(OUT, name + ".json"), "w"), separators=(",", ":"), ensure_ascii=False)
        open(os.path.join(OUT, name + ".bin"), "wb").write(self.buf)
        print("  ", name, round(len(self.buf) / 1024), "KB")


def weld(cols):
    """รวมมุมที่ข้อมูลเหมือนกันทุกอย่างให้เหลือ vertex เดียว"""
    raw = np.concatenate([np.ascontiguousarray(c).view(np.uint8).reshape(len(c), -1) for c in cols], 1)
    _, first, inv = np.unique(raw, axis=0, return_index=True, return_inverse=True)
    return first, inv.reshape(-1)


def mesh_arrays(me):
    me.calc_loop_triangles(); n = len(me.loops); t = len(me.loop_triangles)
    tri = np.empty(t * 3, np.int32); me.loop_triangles.foreach_get("loops", tri)
    mat = np.empty(t, np.int32); me.loop_triangles.foreach_get("material_index", mat)
    lv = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", lv)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    nr = np.empty(n * 3, np.float32); me.corner_normals.foreach_get("vector", nr)
    return tri, np.repeat(mat, 3), lv, co.reshape(-1, 3), nr.reshape(-1, 3)


# --------------------------------------------------------------------------- ตัวละคร
KIND = lambda s: 1 if "Glow" in s else 2 if s.startswith("Hair") else 3 if s.startswith("Shirt") else 4 if s == "BotAccent" else 0


def atlas(name):
    from PIL import Image
    slots = {"Face": (0, 0, 512), "Hair": (512, 0, 512), "Ear": (0, 512, 256), "Neck": (256, 512, 128)}
    img = Image.new("RGB", (1024, 1024), "white"); rect = {}
    for k, (x, y, s) in slots.items():
        im = Image.open(os.path.join(SRC, "Textures", f"T_{name}_{k}.png")).convert("RGBA")
        bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im)
        img.paste(bg.convert("RGB").resize((s, s), Image.LANCZOS), (x, y)); rect[k] = (x, y, s)
    img.save(os.path.join(OUT, name.lower() + ".webp"), quality=90, method=6)
    return rect


def pack_char(name, arm, body, info, lods, rect=None):
    import bpy
    from mathutils.bvhtree import BVHTree
    bones = [b.name for b in arm.data.bones]; ident = {n: i for i, n in enumerate(bones)}
    C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    rest, head = {}, {}
    for b in arm.data.bones:
        m = np.array(b.matrix_local); rest[b.name] = C @ m[:3, :3]; head[b.name] = C @ m[:3, 3] / 100
    src = body.data; tri, mat, lv, co, nr = mesh_arrays(src)
    bvh = BVHTree.FromPolygons([tuple(v) for v in co], lv[tri].reshape(-1, 3).tolist())
    names = [m.name.split(".")[0] for m in src.materials]
    for suffix, target in lods.items():
        o = body.copy(); o.data = body.data.copy(); bpy.context.collection.objects.link(o)
        total = len(tri) // 3
        if total > target:
            # หน้ากับผมคือส่วนที่คนมอง เก็บรายละเอียดไว้มากกว่าเสื้อผ้าและอุปกรณ์
            keep = {i for i, n in enumerate(names) if n in ("Face", "Hair", "Ear")}
            vg = o.vertex_groups.new(name="_dec"); vs = np.unique(lv[tri[~np.isin(mat, list(keep))]])
            vg.add(vs.tolist(), 1, "REPLACE"); vg.add(np.unique(lv[tri[np.isin(mat, list(keep))]]).tolist(), .45, "REPLACE")
            d = o.modifiers.new("d", "DECIMATE"); d.ratio = target / total; d.vertex_group = "_dec"; d.vertex_group_factor = 1.0; d.use_collapse_triangulate = True
            for m in list(o.modifiers):
                if m.type == "ARMATURE": o.modifiers.remove(m)
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
        else: me = o.data
        T, M, L, P, N = mesh_arrays(me)
        nc = len(T); vi = L[T]
        nrm = N[T].copy()
        if total > target:  # normal จากตัวละเอียด ให้เส้นแบ่งเงาเรียบเหมือนเดิม
            cent = P[vi].reshape(-1, 3, 3).mean(1); a = P[vi]; pull = a * .92 + np.repeat(cent, 3, 0) * .08
            for i in range(nc):
                loc, _, f, _ = bvh.find_nearest(pull[i].tolist())
                q = tri[f * 3:f * 3 + 3]; w = np.linalg.norm(co[lv[q]] - np.array(loc), axis=1); w = 1 / (w + 1e-4)
                v = (nr[q] * w[:, None]).sum(0); v /= np.linalg.norm(v) + 1e-9
                if v @ nrm[i] > .2: nrm[i] = v
            # มุมที่ชนกันบนผิวเรียบใช้ normal เดียวกัน จะได้รวมเป็น vertex เดียว
            _, g = np.unique(vi.astype(np.int64) * 64 + M, return_inverse=True); g = g.reshape(-1); acc = np.zeros((g.max() + 1, 3)); np.add.at(acc, g, nrm); acc /= np.linalg.norm(acc, axis=1, keepdims=True) + 1e-9
            soft = np.ones(len(acc)); np.minimum.at(soft, g, (acc[g] * nrm).sum(1)); nrm = np.where((soft[g] > .6)[:, None], acc[g], nrm)
        uvl = me.uv_layers.active; uv = np.zeros((len(L), 2), np.float32)
        if uvl: b = np.empty(len(L) * 2, np.float32); uvl.data.foreach_get("uv", b); uv = b.reshape(-1, 2)
        col = me.color_attributes.get("Col"); ink = np.ones(len(L))
        if col: b = np.empty(len(col.data) * 4, np.float32); col.data.foreach_get("color", b); r = b.reshape(-1, 4)[:, 0]; ink = r if col.domain == "CORNER" else r[L]
        base, shade, uvo = np.empty((nc, 4), np.uint8), np.empty((nc, 4), np.uint8), np.empty((nc, 2), np.uint16)
        for i, n in enumerate(names):
            s = M == i
            if not s.any(): continue
            d = info[n]; B, S = hexc(d["base"]), hexc(d["shade"]); x, y, w = 960, 960, 0
            if d["tex"] and rect: S = lin_srgb(np.minimum(1, srgb_lin(S) / np.maximum(srgb_lin(B), 1e-3))); B = np.ones(3); x, y, w = rect[n]
            base[s, :3], shade[s, :3], shade[s, 3] = u8(B), u8(S), KIND(n) * 40
            t = np.clip(uv[T[s]], .003, .997); px = np.stack([x + t[:, 0] * w, y + (1 - t[:, 1]) * w], 1) / 1024
            uvo[s] = np.round(px * 65535)
        base[:, 3] = u8(ink[T])
        # น้ำหนักกระดูกมากสุด 4
        gi = {g.index: ident[g.name] for g in o.vertex_groups if g.name in ident}
        si, sw = np.zeros((len(P), 4), np.uint8), np.zeros((len(P), 4), np.float32)
        for v in me.vertices:
            g = sorted(((e.weight, gi[e.group]) for e in v.groups if e.group in gi), reverse=True)[:4]
            for k, (w, j) in enumerate(g): si[v.index, k], sw[v.index, k] = j, w
        sw /= np.maximum(sw.sum(1, keepdims=True), 1e-6); q = np.round(sw * 255).astype(int); q[:, 0] += 255 - q.sum(1)
        pos = to_web(P / 100).astype(np.float32); nn = np.round(np.clip(to_web(nrm), -1, 1) * 127).astype(np.int8); nn = np.concatenate([nn, np.zeros((nc, 1), np.int8)], 1)
        cols = [pos[vi], nn, uvo, base, shade, si[vi], q[vi].astype(np.uint8)]
        first, inv = weld(cols); k = Pack()
        k.meta["attr"] = {a: k.add(c[first]) for a, c in zip(("position", "normal", "uv", "base", "shade", "skinIndex", "skinWeight"), cols)}
        k.meta["index"] = k.add(inv.astype(np.uint32 if len(first) > 65535 else np.uint16))
        from scipy.spatial.transform import Rotation as Rot
        k.meta["bones"] = []
        for b in arm.data.bones:
            p = b.parent.name if b.parent else None
            R = rest[p].T @ rest[b.name] if p else rest[b.name]; t = rest[p].T @ (head[b.name] - head[p]) if p else head[b.name]
            k.meta["bones"].append(dict(n=b.name, p=ident[p] if p else -1, q=[round(float(x), 6) for x in Rot.from_matrix(R).as_quat()], t=[round(float(x), 5) for x in t]))
        k.meta["tris"] = nc // 3; k.meta["height"] = float(pos[:, 1].max()); k.save(name.lower() + suffix); print("     tris", nc // 3, "verts", len(first))
        bpy.data.objects.remove(o)


def chars():
    import bpy, build_characters as bc, build_robots as br
    os.makedirs(OUT, exist_ok=True)
    allinfo = json.load(open(os.path.join(SRC, "character_materials.json")))
    for name in ("Min", "Pokpong"):
        arm, body, _ = bc.load(name)
        for m in body.data.materials: m.name = m.name.split(".")[0]
        pack_char(name, arm, body, allinfo[name], LODS, atlas(name))
    ri = json.load(open(os.path.join(SRC, "robot_materials.json")))
    for name, boss in (("SK_Sentinel", False), ("SK_Kerberos", True)):
        arm, body, _ = bc.load("Min"); bpy.data.objects.remove(body)
        for m in list(bpy.data.materials): bpy.data.materials.remove(m)
        pack_char(name[3:], arm, br.robot(name, arm, boss), ri, {"": 1 << 30})


# --------------------------------------------------------------------------- แอนิเมชัน
def anims():
    import build_characters as bc
    from scipy.spatial.transform import Rotation as Rot
    arm, body, clips = bc.load("Min"); rig = bc.Rig(arm); names = [b.name for b in arm.data.bones]; par = [b.parent.name if b.parent else None for b in arm.data.bones]
    base = {"open": rig.deltas(clips["Idle"][0]), "fist": rig.deltas(clips["Guard"][0])}
    C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); k = Pack(); k.meta = dict(fps=bc.FPS, bones=names, clips={})
    for c, clip in bc.library().items():
        fr = [rig.solve(p, base[clip["hand"]]) for p in clip["frames"]]
        A = np.array([[np.array(f[n]) for n in names] for f in fr])  # เฟรม x กระดูก x 4 x 4
        R = A[:, :, :3, :3]; loc = np.empty_like(R)
        for i, p in enumerate(par): loc[:, i] = C @ R[:, i] if p is None else np.transpose(R[:, names.index(p)], (0, 2, 1)) @ R[:, i]
        q = Rot.from_matrix(loc.reshape(-1, 3, 3)).as_quat().reshape(len(fr), len(names), 4)
        for f in range(1, len(fr)): q[f][(q[f] * q[f - 1]).sum(1) < 0] *= -1
        root = (A[:, 0, :3, 3] @ C.T / 100).astype(np.float32)
        k.meta["clips"][c] = dict(clip["meta"], n=len(fr), q=k.add(np.round(q * 32767).astype(np.int16)), p=k.add(root))
    k.save("anims")


# --------------------------------------------------------------------------- ฉาก
def env_meshes():
    import bpy, build_env as be
    from meshlib import Mesh
    bpy.ops.wm.read_factory_settings(use_empty=True); out = {}
    for name, fn in be.MESH.items():
        m = Mesh(name); fn(m); o = m.build(fix="FX" not in name or name == "SM_FX_Sphere")
        T, M, L, P, N = mesh_arrays(o.data)
        out[name] = (P / 100, L[T], M, N[T], [x.name.split(".")[0] for x in o.data.materials])
    return out


def surface(P, tri, step):
    """จุดบนผิวทุกสามเหลี่ยม ระยะห่างไม่เกิน step"""
    t = P[tri].reshape(-1, 3, 3); n = np.ceil(np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1) / step).astype(int).clip(1, 600); out = []
    for k in np.unique(n):
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); s = i + j <= k; u, v = i[s] / k, j[s] / k
        s = t[n == k]; out.append((s[:, None, 0] * (1 - u - v)[None, :, None] + s[:, None, 1] * u[None, :, None] + s[:, None, 2] * v[None, :, None]).reshape(-1, 3))
    return np.concatenate(out)


def env():
    me = env_meshes(); mats = json.load(open(os.path.join(SRC, "env_materials.json"))); k = Pack(); k.meta["meshes"] = {}
    for name, (P, vi, M, N, mn) in me.items():
        pal = np.array([np.append(u8(hexc(mats[n]["color"])), 0) if n in mats else (255, 255, 255, 0) for n in mn], np.uint8)
        prop = np.array([[u8(mats[n]["rough"]), u8(mats[n]["metal"]), u8(min(mats[n]["glow"], 5) / 5), 0] if n in mats else (255, 0, 0, 0) for n in mn], np.uint8)
        nn = np.concatenate([np.round(to_web(N) * 127).astype(np.int8), np.zeros((len(N), 1), np.int8)], 1)
        cols = [to_web(P).astype(np.float32)[vi], nn, pal[M], prop[M]]; first, inv = weld(cols)
        d = dict(attr={a: k.add(c[first]) for a, c in zip(("position", "normal", "color", "mat"), cols)}, index=k.add(inv.astype(np.uint32 if len(first) > 65535 else np.uint16)), tris=len(vi) // 3)
        w = to_web(P); d["box"] = [[round(float(x), 3) for x in w.min(0)], [round(float(x), 3) for x in w.max(0)]]
        s = to_web(surface(P, vi, .1)) if len(vi) < 60000 and "Skyline" not in name else w; s = s[(s[:, 1] > .3) & (s[:, 1] < 1.8)]
        if len(s): a, b = s.min(0), s.max(0); d["solid"] = [round(float(x), 3) for x in ((a[0] + b[0]) / 2, (a[2] + b[2]) / 2, (b[0] - a[0]) / 2, (b[2] - a[2]) / 2)]
        k.meta["meshes"][name] = d
    k.save("env"); print("     tris", sum(d["tris"] for d in k.meta["meshes"].values()))


def grids():
    """แผนที่การชนต่อด่าน: R = ระยะถึงกำแพง, G = ความสูงพื้น, B = ความสูงสิ่งกีดขวาง"""
    from PIL import Image
    from scipy import ndimage as nd
    lv = json.load(open(os.path.join(ROOT, "Content", "AVAData", "level.json"))); me = env_meshes(); areas = {}
    half = {"campus": (62, 54), "town": (66, 66), "stadium": (30, 30)}; cache = {}
    for z, a in lv.items():
        ox, oy, _ = a["origin"]; hx, hz = half[z]; W, H = int(hx * 2 / CELL), int(hz * 2 / CELL)
        block, floor, top = np.zeros((H, W), bool), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); items = []
        for it in a["items"]:
            x, y, zz = (it["x"] - ox) / 100, it["z"] / 100, (it["y"] - oy) / 100; yaw = -math.radians(it["yaw"])  # หมุนรอบ Y ของ three
            items.append(dict(m=it["m"], p=[round(x, 3), round(y, 3), round(zz, 3)], r=round(yaw, 4), s=[it["s"][0], it["s"][2], it["s"][1]], **({"hp": it["hp"], "cost": it["cost"]} if it["hp"] else {})))
            if it["hp"] or it["m"] in ("SM_Skyline", "SM_Ground", "SM_GroundGrass"): continue
            if it["m"] not in cache: P, vi, *_ = me[it["m"]]; cache[it["m"]] = to_web(surface(P, vi, .1))
            q = cache[it["m"]] * np.array([it["s"][0], it["s"][2], it["s"][1]]); c, s = math.cos(yaw), math.sin(yaw)
            q = np.stack([q[:, 0] * c + q[:, 2] * s + x, q[:, 1] + y, -q[:, 0] * s + q[:, 2] * c + zz], 1)
            i, j = np.floor((q[:, 0] + hx) / CELL).astype(int), np.floor((q[:, 2] + hz) / CELL).astype(int); ok = (i >= 0) & (i < W) & (j >= 0) & (j < H)
            i, j, h = i[ok], j[ok], q[ok, 1]; low = h <= .5
            np.maximum.at(floor, (j[low], i[low]), h[low]); body = (h > .5) & (h < 1.9); block[j[body], i[body]] = True; np.maximum.at(top, (j[~low], i[~low]), h[~low])
        # ช่องว่างที่เดินไปไม่ถึง (ในตัวอาคาร) ถือเป็นของทึบ
        lab, _ = nd.label(~block); sx, sy, _ = a["marks"]["start"]; home = lab[int(((sy - oy) / 100 + hz) / CELL), int(((sx - ox) / 100 + hx) / CELL)]
        assert home; inside = (lab != home) & ~block; block |= inside; top[inside] = 30
        for m, (mx, my, _) in a["marks"].items():
            if block[int(((my - oy) / 100 + hz) / CELL), int(((mx - ox) / 100 + hx) / CELL)]: print("     !! จุด", z, m, "อยู่ในกำแพง")
        d = (nd.distance_transform_edt(~block) - nd.distance_transform_edt(block)) * CELL; top = nd.maximum_filter(np.where(block, top, 0), 3)
        img = np.stack([np.clip((d + 2) / 8, 0, 1), np.clip(floor / .5, 0, 1), np.clip(top / 30, 0, 1)], 2); Image.fromarray(u8(img)).save(os.path.join(OUT, f"grid_{z}.png"), optimize=True)
        # UE yaw -> มุมหน้าของตัวละครใน three (0 = หันไป +Z)
        areas[z] = dict(half=[hx, hz], cell=CELL, marks={m: [round((v[0] - ox) / 100, 3), round((v[1] - oy) / 100, 3), round(math.pi / 2 - math.radians(v[2]), 4)] for m, v in a["marks"].items()}, items=items)
        print("  ", z, W, H, "ทึบ", round(block.mean() * 100), "%")
    json.dump(areas, open(os.path.join(OUT, "level.json"), "w"), separators=(",", ":"))


# --------------------------------------------------------------------------- เสียง ฟอนต์ บท
def audio():
    import wave
    d = os.path.join(OUT, "audio"); os.makedirs(d, exist_ok=True); meta = {}
    for f in sorted(os.listdir(os.path.join(SRC, "Audio"))):
        n = f[:-4]; p = os.path.join(SRC, "Audio", f); w = wave.open(p); meta[n] = round(w.getnframes() / w.getframerate(), 4)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-ar", "44100", "-b:a", "96k" if n.startswith("bgm") else "64k", os.path.join(d, n + ".mp3")], check=True)
    json.dump(meta, open(os.path.join(d, "index.json"), "w")); print("   audio", sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)) // 1024, "KB")


def fonts():
    from fontTools import subset
    d = os.path.join(OUT, "fonts"); os.makedirs(d, exist_ok=True)
    for w in ("Regular", "SemiBold", "Bold"):
        subset.main([os.path.join(ROOT, "Content", "Fonts", f"Kanit-{w}.ttf"), "--unicodes=U+0020-007E,U+00A0-00FF,U+0E00-0E7F,U+2010-2026,U+2190-2193", "--layout-features=*", "--flavor=woff2", "--output-file=" + os.path.join(d, f"Kanit-{w}.woff2")])
    import shutil; shutil.copy(os.path.join(ROOT, "Content", "Fonts", "Kanit-OFL.txt"), os.path.join(d, "Kanit-OFL.txt")); shutil.copy(os.path.join(ROOT, "Content", "AVAData", "story.json"), os.path.join(OUT, "story.json"))


def manifest(out=OUT):
    """ขนาดไฟล์จริงของทุกอย่างที่ต้องโหลดก่อนเข้าเกม ใช้ทำแถบโหลด"""
    skip = ("manifest.json",)
    json.dump({f: os.path.getsize(os.path.join(out, f)) for f in sorted(os.listdir(out)) if os.path.isfile(os.path.join(out, f)) and f not in skip}, open(os.path.join(out, "manifest.json"), "w"), indent=1)


def share():
    """คัดลอก web/ ไป web-share/ โดยเก็บ .bin เป็น base64 สำหรับโฮสต์ที่ไม่ส่งไฟล์ binary"""
    import base64, shutil
    dst = os.path.join(ROOT, "web-share"); shutil.rmtree(dst, ignore_errors=True); shutil.copytree(os.path.join(ROOT, "web"), dst); a = os.path.join(dst, "assets")
    for f in os.listdir(a):
        if f.endswith(".bin"):
            p = os.path.join(a, f); open(p[:-4] + ".txt", "wb").write(base64.b64encode(open(p, "rb").read())); os.remove(p)
    manifest(a)


if __name__ == "__main__":
    for step in sys.argv[1:] or ["chars", "anims", "env", "grids", "audio", "fonts", "manifest"]: print(step); globals()[step]()
