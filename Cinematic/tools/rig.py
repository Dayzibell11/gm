"""คณิตศาสตร์กระดูก + ตัวอ่าน BVH + ย้ายท่า (retarget) จาก mocap ไปยังโครง 49 ชิ้นของปกป้อง/มิน
ควอเทอร์เนียนเรียง x,y,z,w ทุกที่  พิกัดเมตร แกน Y ขึ้น ตัวละครหันหน้าไป +Z (เหมือน glTF)"""
import json, os, struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


# ------------------------------------------------------------------ ควอเทอร์เนียน
def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0); bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)

def qinv(q): return np.asarray(q, float) * np.array([-1, -1, -1, 1.])
def qnorm(q): return q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-12)

def qrot(q, v):
    q = np.asarray(q, float); v = np.asarray(v, float)
    u = q[..., :3]; w = q[..., 3:]
    t = 2 * np.cross(u, v)
    return v + w * t + np.cross(u, t)

def qaxis(axis, ang):
    axis = np.asarray(axis, float); ang = np.asarray(ang, float)[..., None]
    axis = axis / np.maximum(np.linalg.norm(axis, axis=-1, keepdims=True), 1e-12)
    return np.concatenate([np.broadcast_to(axis, ang.shape[:-1] + (3,)) * np.sin(ang / 2), np.cos(ang / 2)], -1)

def qbetween(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    a = a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12); b = b / np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-12)
    a, b = np.broadcast_arrays(a, b)
    d = (a * b).sum(-1, keepdims=True)
    q = np.concatenate([np.cross(a, b), 1 + d], -1)
    bad = d[..., 0] < -0.99999
    if np.any(bad): q[bad] = [0, 1, 0, 0]
    return qnorm(q)

def qslerp(a, b, t):
    a = np.asarray(a, float); b = np.asarray(b, float); t = np.asarray(t, float)
    if t.ndim < a.ndim: t = t[..., None]
    d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.abs(d).clip(0, 1)
    th = np.arccos(d); s = np.sin(th)
    lin = s < 1e-4; s = np.where(lin, 1, s)
    return qnorm(np.where(lin, a * (1 - t) + b * t, (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / s))

def qlog(q):
    """ควอเทอร์เนียน -> เวกเตอร์หมุน (rad)"""
    q = np.where(q[..., 3:] < 0, -q, q); n = np.linalg.norm(q[..., :3], axis=-1, keepdims=True)
    return np.where(n < 1e-8, 2 * q[..., :3], q[..., :3] / np.maximum(n, 1e-12) * 2 * np.arctan2(n, q[..., 3:]))

def qexp(v):
    v = np.asarray(v, float); a = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.concatenate([np.where(a < 1e-8, v * .5, v / np.maximum(a, 1e-12) * np.sin(a / 2)), np.cos(a / 2)], -1)

def qmat(m):
    m = np.asarray(m, float); t = np.trace(m)
    if t > 0:
        s = np.sqrt(t + 1) * 2; q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3
        s = np.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2; q = [0] * 4
        q[i] = s / 4; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s
    return qnorm(np.array(q))

def yawq(a): return qaxis([0, 1, 0], a)

def heading(q):
    """มุม yaw ของทิศหน้า"""
    f = qrot(q, np.array([0, 0, 1.])); return np.arctan2(f[..., 0], f[..., 2])


# ------------------------------------------------------------------ โครงกระดูกเป้าหมาย
class Skeleton:
    def __init__(self, glb):
        b = open(glb, "rb").read(); n = struct.unpack("<I", b[12:16])[0]
        j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
        sk = j["skins"][0]; jn = sk["joints"]
        par = {c: i for i, x in enumerate(j["nodes"]) for c in x.get("children", [])}
        order = []
        def walk(i):
            order.append(i)
            for c in j["nodes"][i].get("children", []):
                if c in jn: walk(c)
        for i in jn:
            if par.get(i) not in jn: walk(i)
        self.names = [j["nodes"][i]["name"] for i in order]; self.idx = {n: i for i, n in enumerate(self.names)}
        self.parent = [order.index(par[i]) if par.get(i) in jn else -1 for i in order]
        ac = j["accessors"][sk["inverseBindMatrices"]]; bv = j["bufferViews"][ac["bufferView"]]
        o = bv.get("byteOffset", 0) + ac.get("byteOffset", 0)
        ibm = np.frombuffer(bin_[o:o + 64 * ac["count"]], "<f4").reshape(-1, 4, 4).transpose(0, 2, 1)
        wm = {i: np.linalg.inv(ibm[k]) for k, i in enumerate(jn)}
        self.bq = np.array([qmat(wm[i][:3, :3] / np.linalg.norm(wm[i][:3, :3], axis=0)) for i in order])  # bind world rot
        self.bp = np.array([wm[i][:3, 3] for i in order])
        self.off = np.array([qrot(qinv(self.bq[p]), self.bp[k] - self.bp[p]) if p >= 0 else self.bp[k] for k, p in enumerate(self.parent)])
        self.n = len(order)

    def fk(self, lq, hips):
        """lq: (...,N,4) local quat, hips (...,3) -> world quat, world pos"""
        wq = np.zeros_like(lq); wp = np.zeros(lq.shape[:-1] + (3,))
        for i, p in enumerate(self.parent):
            if p < 0: wq[..., i, :] = lq[..., i, :]; wp[..., i, :] = hips
            else:
                wq[..., i, :] = qmul(wq[..., p, :], lq[..., i, :]); wp[..., i, :] = wp[..., p, :] + qrot(wq[..., p, :], self.off[i])
        return wq, wp

    def to_local(self, wq):
        lq = wq.copy()
        for i, p in enumerate(self.parent):
            if p >= 0: lq[..., i, :] = qmul(qinv(wq[..., p, :]), wq[..., i, :])
        return qnorm(lq)


# ------------------------------------------------------------------ BVH
def read_bvh(path):
    names, parent, off, chan = [], [], [], []
    st = []; end = False
    with open(path) as f:
        for ln in f:
            t = ln.split()
            if not t: continue
            if t[0] in ("ROOT", "JOINT"): names.append(t[1]); parent.append(st[-1] if st else -1); cur = len(names) - 1
            elif t[0] == "End": end = True; cur = -2
            elif t[0] == "{": st.append(cur)
            elif t[0] == "}":
                if st.pop() == -2: end = False
            elif t[0] == "OFFSET" and not end: off.append([float(x) for x in t[1:4]])
            elif t[0] == "OFFSET": endoff = [float(x) for x in t[1:4]]
            elif t[0] == "CHANNELS": chan.append(t[2:])
            elif t[0] == "Frame": dt = float(t[2]); break
        data = np.array([l.split() for l in f if l.strip()], float)
    off = np.array(off); F = len(data); q = np.zeros((F, len(names), 4)); q[..., 3] = 1; c = 0; root = None
    AX = {"X": [1, 0, 0], "Y": [0, 1, 0], "Z": [0, 0, 1]}
    for i, ch in enumerate(chan):
        if len(ch) == 6: root = data[:, c:c + 3]; c += 3; ch = ch[3:]
        r = np.tile([0, 0, 0, 1.], (F, 1))
        for a in ch: r = qmul(r, qaxis(AX[a[0]], np.radians(data[:, c]))); c += 1
        q[:, i] = r
    wq = np.zeros_like(q); wp = np.zeros((F, len(names), 3))
    for i, p in enumerate(parent):
        if p < 0: wq[:, i] = q[:, i]; wp[:, i] = root
        else: wq[:, i] = qmul(wq[:, p], q[:, i]); wp[:, i] = wp[:, p] + qrot(wq[:, p], off[i])
    return dict(names=names, idx={n: i for i, n in enumerate(names)}, wq=wq, wp=wp, dt=dt)


MAP = {"Hips": "Hips", "Spine": "Spine", "Chest": "Spine1", "Neck": "Neck1", "Head": "Head"}
for s, t in (("L", "Left"), ("R", "Right")):
    MAP.update({f"Shoulder.{s}": f"{t}Shoulder", f"UpperArm.{s}": f"{t}Arm", f"LowerArm.{s}": f"{t}ForeArm", f"Hand.{s}": f"{t}Hand",
                f"UpperLeg.{s}": f"{t}UpLeg", f"LowerLeg.{s}": f"{t}Leg", f"Foot.{s}": f"{t}Foot"})
CHILD = {f"{a}.{s}": f"{b}.{s}" for s in "LR" for a, b in (("UpperArm", "LowerArm"), ("LowerArm", "Hand"), ("UpperLeg", "LowerLeg"), ("LowerLeg", "Foot"))}
FPS = 60


def retarget(bvh, sk, wrist=.45, mirror=False):
    """คืน (local quats (F,49,4), hips (F,3)) ที่ 60 fps  ความยาวขา/พื้นปรับเข้าตัวละครแล้ว"""
    step = max(1, int(round(1 / FPS / bvh["dt"])))
    wq = bvh["wq"]; wp = bvh["wp"]; ix = bvh["idx"]
    sel = np.arange(1, len(wq), step); D = qmul(wq[sel], qinv(wq[0])[None]); P = wp[sel]; P0 = wp[0]
    F = len(sel); tw = np.zeros((F, sk.n, 4)); done = {}
    for i, n in enumerate(sk.names):
        if n in MAP:
            cal = np.array([0, 0, 0, 1.])
            c = CHILD.get(n)
            if c: cal = qbetween(sk.bp[sk.idx[c]] - sk.bp[i], P0[ix[MAP[c]]] - P0[ix[MAP[n]]])
            if n.startswith("Hand"):
                la = sk.idx["LowerArm" + n[4:]]; cal = qbetween(sk.bp[i] - sk.bp[la], P0[ix[MAP[n]]] - P0[ix[MAP[sk.names[la]]]])
            if n.startswith("Foot"): pass
            q = qmul(D[:, ix[MAP[n]]], qmul(cal, sk.bq[i])[None])
            if n.startswith("Hand"):  # ข้อมือ mocap เก่าสั่น: ผสมเข้าหาแนวปลายแขน
                la = sk.idx["LowerArm" + n[4:]]; straight = qmul(tw[:, la], qmul(qinv(sk.bq[la]), sk.bq[i])[None])
                q = qslerp(straight, q, np.full(F, wrist))
            tw[:, i] = q
        else:  # นิ้วมือ: ตามกระดูกแม่ในท่า bind
            p = sk.parent[i]; tw[:, i] = qmul(tw[:, p], qmul(qinv(sk.bq[p]), sk.bq[i])[None])
    leg_s = np.linalg.norm(P0[ix["LeftLeg"]] - P0[ix["LeftUpLeg"]]) + np.linalg.norm(P0[ix["LeftFoot"]] - P0[ix["LeftLeg"]])
    i = sk.idx; leg_t = np.linalg.norm(sk.bp[i["LowerLeg.L"]] - sk.bp[i["UpperLeg.L"]]) + np.linalg.norm(sk.bp[i["Foot.L"]] - sk.bp[i["LowerLeg.L"]])
    k = leg_t / leg_s
    hips = P[:, ix["Hips"]] * k
    lq = sk.to_local(tw)
    for a in range(1, F):  # กันเครื่องหมายพลิก
        d = (lq[a] * lq[a - 1]).sum(-1, keepdims=True); lq[a] = np.where(d < 0, -lq[a], lq[a])
    _, p = sk.fk(lq, hips)
    low = np.minimum(p[:, i["Foot.L"], 1], p[:, i["Foot.R"], 1]); hips = hips - [0, np.percentile(low, 8) - .077, 0]
    if mirror: lq, hips = mirrored(sk, lq, hips)
    return lq, hips


def mirrored(sk, lq, hips):
    wq, _ = sk.fk(lq, hips); d = qmul(wq, qinv(sk.bq)[None])
    m = d * np.array([1, -1, -1, 1.])  # สะท้อนแกน X
    perm = [sk.idx[n[:-1] + ("R" if n[-1] == "L" else "L")] if n[-2:] in (".L", ".R") else i for i, n in enumerate(sk.names)]
    return sk.to_local(qmul(m[:, perm], sk.bq[None])), hips * [-1, 1, 1]
