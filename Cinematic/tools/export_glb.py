"""ส่งออก GLB ที่มีอนิเมชั่นทุกเทค (30 fps) สำหรับ Unreal / Blender : CACHE=... python3 tools/export_glb.py out_dir"""
import json, struct, sys
from multiprocessing import Pool
from takes import *
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"


def run(n): T = build(n); return n, [None if not a.segs else (a.Q[::2].astype("<f4"), a.H[::2].astype("<f4")) for a in (T.P, T.M)]


def write(src, dst, takes):
    b = open(src, "rb").read(); jl = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + jl]); bl = struct.unpack("<I", b[20 + jl:24 + jl])[0]; B = bytearray(b[28 + jl:28 + jl + bl]); nd = {J["nodes"][i]["name"]: i for i in J["skins"][0]["joints"]}; J.setdefault("animations", [])  # เฉพาะกระดูก (มีเมชชื่อซ้ำ เช่น Head) ; เก็บ Idle/Walk/Guard เดิมไว้
    def acc(a, ty, mm=False):
        B.extend(b"\0" * (-len(B) % 4)); J["bufferViews"].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes)); B.extend(a.tobytes()); d = dict(bufferView=len(J["bufferViews"]) - 1, componentType=5126, count=len(a), type=ty)
        if mm: d["min"], d["max"] = [float(a.min())], [float(a.max())]
        J["accessors"].append(d); return len(J["accessors"]) - 1
    for name, Q, H in takes:
        for f in range(1, len(Q)): s = (Q[f] * Q[f - 1]).sum(1) < 0; Q[f][s] *= -1  # กันควอเทอร์เนียนพลิกด้าน
        t = acc((np.arange(len(Q)) / 30).astype("<f4"), "SCALAR", True); A = dict(name=name, samplers=[], channels=[])
        def ch(node, path, a, ty): A["samplers"].append(dict(input=t, output=acc(a, ty), interpolation="LINEAR")); A["channels"].append(dict(sampler=len(A["samplers"]) - 1, target=dict(node=node, path=path)))
        for i, bn in enumerate(SK.names): ch(nd[bn], "rotation", np.ascontiguousarray(Q[:, i]), "VEC4")
        ch(nd["Hips"], "translation", np.ascontiguousarray(H), "VEC3"); J["animations"].append(A)
    B.extend(b"\0" * (-len(B) % 4)); J["buffers"][0]["byteLength"] = len(B); j = json.dumps(J, separators=(",", ":"), ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
    open(dst, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(B)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(B), 0x004E4942) + bytes(B)); print(dst, len(J["animations"]), "anims", round(len(B) / 1e6, 1), "MB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(2) as p: R_ = p.map(run, list(TAKES), 1)
    for k, n, f in ((0, "Pokpong", "pokpong"), (1, "Min", "min")): write(os.path.join(ROOT, f"SourceArt/Original/{f}.glb"), f"{OUT}/{n}_Fight_Anim.glb", [(f"Fight_{i + 1:02d}_{t}", *d[k]) for i, (t, d) in enumerate(R_) if d[k]])
