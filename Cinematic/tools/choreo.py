"""เครื่องกำกับคิวบู๊: วางคลิป mocap บนเส้นเวลา, ต่อท่าแบบก้าวเท้าจริง, IK ให้หมัดถึงเป้า, แรงสะท้อนแบบสปริง, สายตามองคู่ต่อสู้"""
import json, os, struct
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from rig import *

CACHE = os.environ.get("CACHE", os.path.join(HERE, "..", ".cache"))
GLB = os.path.join(ROOT, "SourceArt/Original/pokpong.glb")
SK = Skeleton(GLB); I = SK.idx; N = SK.n
MAIN = [n for n in SK.names if n in MAP]
LIMB = {"LH": ("UpperArm.L", "LowerArm.L", "Hand.L"), "RH": ("UpperArm.R", "LowerArm.R", "Hand.R"), "LF": ("UpperLeg.L", "LowerLeg.L", "Foot.L"), "RF": ("UpperLeg.R", "LowerLeg.R", "Foot.R")}
TIP = {"H": .085, "F": .10}  # ระยะจากข้อมือ/ข้อเท้าถึงหน้าหมัด/ฝ่าเท้า


def _fingers():
    b = open(GLB, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; out = {}
    for nm, clip in (("open", "Idle"), ("fist", "Guard")):
        a = next(a for a in j["animations"] if a["name"] == clip); q = {}
        for c in a["channels"]:
            bn = j["nodes"][c["target"]["node"]]["name"]
            if c["target"]["path"] == "rotation" and bn not in MAP and bn in I:
                ac = j["accessors"][a["samplers"][c["sampler"]]["output"]]; bv = j["bufferViews"][ac["bufferView"]]; o = bv.get("byteOffset", 0) + ac.get("byteOffset", 0)
                ty = {5126: ("<f4", 1), 5122: ("<i2", 32767), 5120: ("i1", 127)}[ac["componentType"]]
                q[bn] = np.frombuffer(B[o:o + 4 * np.dtype(ty[0]).itemsize], ty[0]).astype(float) / ty[1]
        out[nm] = q
    sp = {k: qslerp(out["open"][k], np.array(SK_LOCAL[I[k]]), np.array(-.15)) for k in out["open"]}
    out["spread"] = {k: qnorm(qslerp(out["fist"][k], out["open"][k], np.array(1.18))) for k in sp}  # เหยียดนิ้วตึง
    return out

SK_LOCAL = SK.to_local(SK.bq); FING = _fingers(); FI = [I[n] for n in SK.names if n not in MAP]
_clips = {}


def clip(name, mirror=False):
    k = (name, mirror)
    if k not in _clips:
        d = np.load(f"{CACHE}/{name}.npz"); q, h = d["q"].astype(float), d["h"].astype(float)
        if mirror:
            q, h = mirrored(SK, q, h)
            for a in range(1, len(q)): q[a] = np.where((q[a] * q[a - 1]).sum(-1, keepdims=True) < 0, -q[a], q[a])
        _clips[k] = (q, h)
    return _clips[k]


def smooth(x): x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)
EASE = {"s": smooth, "lin": lambda x: np.clip(x, 0, 1), "out": lambda x: 1 - (1 - np.clip(x, 0, 1)) ** 3, "in": lambda x: np.clip(x, 0, 1) ** 2.5, "exp": lambda x: np.where(x <= 0, 0, 1 - np.exp(-5 * np.clip(x, 0, 1))) / (1 - np.exp(-5))}


def keys(t, ks):
    """ค่าคีย์เฟรมลื่น (pchip) รองรับเวกเตอร์"""
    T = np.array([k[0] for k in ks], float); V = np.array([k[1] for k in ks], float)
    if len(ks) == 1: return np.broadcast_to(V[0], (len(t),) + V.shape[1:]).copy()
    return PchipInterpolator(T, V, axis=0)(np.clip(t, T[0], T[-1]))


def frame(yaw):
    f = np.stack([np.sin(yaw), 0 * yaw, np.cos(yaw)], -1); l = np.stack([np.cos(yaw), 0 * yaw, -np.sin(yaw)], -1); return f, l


def handq(side, fingers, palm):
    """orientation โลกของมือ จากทิศปลายนิ้วกับทิศฝ่ามือ"""
    F = np.asarray(fingers, float); F = F / np.linalg.norm(F, axis=-1, keepdims=True); P = np.asarray(palm, float); P = P - F * (P * F).sum(-1, keepdims=True); P = P / np.linalg.norm(P, axis=-1, keepdims=True)
    F, P = np.broadcast_arrays(F, P); s = -1. if side == "L" else 1.
    A = np.stack([[0, -1, 0], [s, 0, 0], np.cross([0, -1, 0], [s, 0, 0])], -1); C = np.cross(F, P)
    M = np.stack([F, P, C], -1) @ A.T; q = np.array([qmat(m) for m in M.reshape(-1, 3, 3)]).reshape(F.shape[:-1] + (4,))
    return qmul(q, SK.bq[I["Hand." + side]])


class Track:
    def __init__(s, take, name, yaw):
        s.take, s.name, s.yaw = take, name, yaw; s.t = take.t; s.T = len(s.t); s.segs = []; s.moves = []; s.hits = []; s.iks = []; s.reaches = []; s.looks = [(0, .75)]; s.tilts = None; s.hands = []; s.hands_q = []; s.lookat = None; s.shk = []; s.grounded = True; s.adds = []; s.opp = None; s._base = None

    # ---- วางคลิป
    def seg(s, t, name, src=0, sp=1, warp=None, face=None, pos=None, hit=None, target=None, bl=.22, mirror=False, y=None, aim=None, hand="fist", ref=None, gap=0):
        """pos=(x,z) ตำแหน่งสะโพกตอนเริ่ม  hit=(limb, เวลาในคลิป, เวลาในฉาก) target=จุด xyz ที่ปลายหมัดต้องถึง"""
        face = s.yaw if face is None else face; q, h = clip(name, mirror); wq = qmul(q[:, I["Hips"]], qinv(SK.bq[I["Hips"]])); S = dict(t=t, bl=bl, hand=hand, name=name)
        if hit: S["map"] = lambda x: hit[1] + (x - hit[2]) * sp
        elif warp: W = PchipInterpolator([a for a, _ in warp], [b for _, b in warp]); w0, w1 = warp[0][0], warp[-1][0]; S["map"] = lambda x: W(np.clip(x, w0, w1))
        else: S["map"] = lambda x: src + (x - t) * sp
        r = int(np.clip((hit[1] if hit else S["map"](np.array(t if ref is None else ref))) * 60, 0, len(h) - 1))
        if hit and aim is not False:
            _, p = SK.fk(q[r], h[r]); e = p[I[LIMB[hit[0]][2]]]; d = e - h[r]; cur = np.arctan2(d[0], d[2])
        else: cur = heading(qmul(q[r, I["Chest"]] * 0 + SK.fk(q[r], h[r])[0][I["Chest"]], qinv(SK.bq[I["Chest"]])))
        R = yawq(face - cur); S["R"] = R; c0 = h[r] * [1, 0, 1]
        if hit and target is not None:
            tg = np.asarray(target, float); d = qrot(R, e - c0); f, _ = frame(np.array(face)); off = tg - f * (TIP[hit[0][1]] + gap) - d; S["o"] = np.array([off[0], (0 if s.grounded else off[1]) if y is None else y, off[2]]); S["abs"] = y is not None or not s.grounded; s.iks.append((hit[0], hit[2], tg - f * (TIP[hit[0][1]] + gap)))
        else:
            if pos is None: pos = s.at(t)
            if len(pos) == 3: S["o"] = np.array([pos[0], pos[1] - h[r][1] if y is None else y, pos[2]]); S["abs"] = not s.grounded or y is not None; S["o"][1] = S["o"][1] if S["abs"] else 0
            else: S["o"] = np.array([pos[0], 0 if y is None else y, pos[1]]); S["abs"] = y is not None
        S["tr"] = hit[2] if hit else (t if ref is None else ref)
        S["c0"] = c0; S["q"], S["h"] = q, h; s.segs.append(S); s._base = None; return s

    def sample(s, S, t):
        x = np.clip(S["map"](t) * 60, 0, len(S["h"]) - 1.001); a = x.astype(int); w = x - a; q = qslerp(S["q"][a], S["q"][a + 1], w[:, None, None]); h = S["h"][a] * (1 - w[:, None]) + S["h"][a + 1] * w[:, None]
        q[:, 0] = qmul(S["R"][None], q[:, 0]); return q, qrot(S["R"], h - S["c0"]) + S["o"] - s.disp(np.array([S["tr"]]))[0] * [1, S["abs"], 1]

    def base(s):
        """ต่อคลิปทั้งหมด ยังไม่ใส่ IK"""
        if s._base is not None: return s._base
        t = s.t; Q = H = None; steps = []
        for S in s.segs:
            f0 = max(0, int(round(S["t"] * 60)))
            if Q is None: Q, H = s.sample(S, t); continue
            tt = t[f0:]
            if len(tt) == 0: continue
            q, h = s.sample(S, tt); w = smooth((tt - S["t"]) / max(S["bl"], 1e-3)); nb = min(len(tt), int(S["bl"] * 60) + 2)
            if s.grounded and nb > 3:
                _, pa = SK.fk(Q[f0:f0 + nb], H[f0:f0 + nb]); _, pb = SK.fk(q[:nb], h[:nb]); D = {}
                for k in "LR": D[k] = np.linalg.norm((pb - pa)[nb // 2, I["Foot." + k]] * [1, 0, 1])
                first = "L" if D["L"] >= D["R"] else "R"
                for k in "LR":
                    a, b = pa[:, I["Foot." + k]], pb[:, I["Foot." + k]]; low = (a[0, 1] < .2) and (b[-1, 1] < .25); u = np.arange(nb) / (nb - 1); wf = smooth(u / .65) if k == first else smooth((u - .35) / .65)
                    p = a * (1 - wf[:, None]) + b * wf[:, None]; p[:, 1] += np.minimum(.13, .32 * D[k]) * 4 * wf * (1 - wf)
                    if low and D[k] > .03: steps.append((f0, nb, k + "F", p))
            Q[f0:] = qslerp(Q[f0:], q, w[:, None, None]); H[f0:] = H[f0:] * (1 - w[:, None]) + h * w[:, None]
        for f0, nb, l, p in steps:
            W = np.zeros(s.T); W[f0:f0 + nb] = 1; P = np.zeros((s.T, 3)); P[f0:f0 + nb] = p; Q = ik(Q, H, l, P, W)
        H = H + s.disp(t); s._base = (Q, H); return s._base

    def disp(s, t):
        d = np.zeros((len(t), 3))
        for t0, t1, v, e in s.moves: d += np.asarray(v, float) * EASE[e]((t - t0) / (t1 - t0))[:, None]
        return d

    def at(s, t, bone="Hips"):
        """ตำแหน่งกระดูก ณ เวลา t (ก่อน IK)"""
        if not s.segs: return np.zeros(3)
        Q, H = s.base(); f = int(np.clip(round(t * 60), 0, s.T - 1)); return H[f].copy() if bone == "Hips" else SK.fk(Q[f], H[f])[1][I[bone]]

    def move(s, t0, t1, v, e="s"): s.moves.append((t0, t1, v, e)); s._base = None; return s
    def hit(s, t, d, p=1., part="head", tw=0): s.hits.append((t, np.asarray(d, float), p, part, tw)); return s
    def look(s, *ks): s.looks = list(ks); return s
    def tilt(s, *ks): s.tilts = [(k[0], k[1:]) for k in ks]; return s  # (t, pitch หน้า+, yaw, roll) องศา รอบสะโพก
    def shake(s, *ks): s.shk = list(ks); return s
    def reach(s, limb, ks, space="body", pole=None):
        """ks=[(t, เป้า, น้ำหนัก)] เป้า=(หน้า,ซ้าย,บน) เทียบอก / โลก / ฟังก์ชันคืน array"""
        s.reaches.append((limb, ks, space, pole)); return s
    def palm(s, side, ks, fingers, normal): s.hands_q.append((side, ks, fingers, normal)); return s
    def hold(s, t0, t1, hand): s.hands.append((t0, t1, hand)); return s
    def add(s, bone, ks): s.adds.append((bone, ks)); return s  # หมุนเสริม (องศา: ก้มหน้า, หันซ้าย, เอียงขวา)

    def solve(s):
        t = s.t; Q, H = s.base(); Q = Q.copy(); H = H.copy()
        # นิ้ว
        st = {k: np.zeros(s.T) for k in FING}
        for i, S in enumerate(s.segs):
            a = (t >= S["t"] - (1e3 if i == 0 else 0)) * 1.
            for k in st: st[k] = np.where(a > 0, 1. * (k == S["hand"]), st[k])
        for t0, t1, h in s.hands:
            for k in st: st[k] = np.where((t >= t0) & (t < t1), 1. * (k == h), st[k])
        st = {k: gaussian_filter1d(v, 3) for k, v in st.items()}; fq = None; tot = 0
        for k, v in st.items():
            B = np.array([FING[k][SK.names[i]] for i in FI])[None]; tot = tot + v
            fq = np.repeat(B, s.T, 0) if fq is None else qslerp(fq, np.repeat(B, s.T, 0), np.clip(v / np.maximum(tot, 1e-6), 0, 1)[:, None, None])
        Q[:, FI] = fq
        fx = {}
        if s.grounded:
            _, p = SK.fk(Q, H); fx = {k: p[:, I["Foot." + k]].copy() for k in "LR"}
        # การเอียงทั้งตัว
        if s.tilts:
            a = np.radians(keys(t, s.tilts)); y = gaussian_filter1d(np.unwrap(heading(qmul(Q[:, 0], qinv(SK.bq[0])))), 12) if s.grounded else np.full(s.T, s.yaw); f, l = frame(np.full(s.T, s.yaw))
            r = qmul(qaxis(np.array([0, 1, 0]), a[:, 1]), qmul(qaxis(l, a[:, 0]), qaxis(f, a[:, 2]))); Q[:, 0] = qmul(r, Q[:, 0])
        # หมุนเสริม
        for b, ks in s.adds:
            a = np.radians(keys(t, ks)); i = I[b]; p = SK.parent[i]; wq, _ = SK.fk(Q, H); ch = heading(qmul(wq[:, I["Chest"]], qinv(SK.bq[I["Chest"]]))); f, l = frame(ch)
            r = qmul(qaxis(l, a[:, 0]), qmul(qaxis(np.array([0, 1, 0]), a[:, 1]), qaxis(f, a[:, 2]))); Q[:, i] = qmul(qinv(wq[:, p]), qmul(r, wq[:, i]))
        # สปริงแรงกระแทก
        if s.hits: Q, H = s.react(Q, H)
        # สายตา
        tgt = s.lookat(t) if callable(s.lookat) else (s.opp.head() if s.opp and s.opp.segs else None); lw = keys(t, s.looks)
        if tgt is not None and lw.max() > 0:
            for b, k in (("Chest", .18), ("Neck", .42), ("Head", 1.)):
                wq, wp = SK.fk(Q, H); hd = I["Head"]; f = qrot(qmul(wq[:, hd], qinv(SK.bq[hd])), np.array([0, 0, 1.])); d = tgt - wp[:, hd] - [0, .08, 0]; v = qlog(qbetween(f, d)); a = np.linalg.norm(v, axis=1, keepdims=True); v = v / np.maximum(a, 1e-6) * np.minimum(a, 1.15) * np.clip((2.6 - a) / .6, 0, 1)
                v = gaussian_filter1d(v, 5, axis=0) * k * lw[:, None]; i = I[b]; Q[:, i] = qmul(qinv(wq[:, SK.parent[i]]), qmul(qexp(v), wq[:, i]))
        # ตัวสั่นตอนเบ่งพลัง
        if s.shk:
            a = keys(t, s.shk); rs = np.random.RandomState(7); nz = lambda: gaussian_filter1d(rs.randn(s.T, 3), 1.1, axis=0)
            H = H + nz() * (a * .010)[:, None]; 
            for b in ("Spine", "Head", "UpperArm.L", "UpperArm.R"): Q[:, I[b]] = qmul(Q[:, I[b]], qexp(nz() * (a * .035)[:, None]))
        # ตรึงเท้าที่ถูกแรงสะท้อน/สั่นพาไป
        if s.grounded and (s.hits or s.shk or s.tilts is None):
            low = {k: np.clip((.30 - fx[k][:, 1]) / .12, 0, 1) for k in "LR"}
            for k in "LR":
                p = fx[k].copy(); p[:, 1] = np.maximum(p[:, 1], .072); Q = ik(Q, H, k + "F", p, low[k])
        # เป้ามือ/เท้าแบบคีย์
        for limb, ks, space, pole in s.reaches:
            w = keys(t, [(k[0], k[2]) for k in ks]).clip(0, 1); wq, wp = SK.fk(Q, H)
            if callable(ks[0][1]): P = ks[0][1](s, t, wp)
            else:
                v = keys(t, [(k[0], k[1]) for k in ks])
                if space == "world": P = v
                else:
                    c = "Hips" if limb[1] == "F" else "Chest"; y = gaussian_filter1d(np.unwrap(heading(qmul(wq[:, I[c]], qinv(SK.bq[I[c]])))), 6) if space == "body" else np.full(s.T, s.yaw); f, l = frame(y); u = np.array([0, 1., 0])
                    if space == "tilt": r = qmul(wq[:, I["Hips"]], qinv(SK.bq[0])); f, l, u = (qrot(r, np.array(a)) for a in ([0, 0, 1.], [1., 0, 0], [0, 1., 0]))
                    P = wp[:, I[c]] + f * v[:, :1] + l * v[:, 1:2] + u * v[:, 2:]
            pl = None
            if pole is not None:
                y = heading(qmul(wq[:, I["Hips"]], qinv(SK.bq[0]))); f, l = frame(y); pl = f * pole[0] + l * pole[1] + np.array([0, 1., 0]) * pole[2]
            Q = ik(Q, H, limb, P, w, pl)
        # หมัด/เตะ ต้องถึงเป้า
        for limb, th, tg in s.iks:
            _, wp = SK.fk(Q, H); f = int(round(th * 60)); e = wp[:, I[LIMB[limb][2]]]
            if f >= s.T: continue
            d = tg - e[f]; L = np.linalg.norm(d); d = d * min(1, .34 / max(L, 1e-6)); w = np.exp(-np.maximum(0, th - t) ** 2 / (2 * .055 ** 2)) * (t <= th) + np.exp(-(np.maximum(0, t - th - .03)) ** 2 / (2 * .06 ** 2)) * (t > th)
            Q = ik(Q, H, limb, e + d * w[:, None], np.ones(s.T))
        for k in "LR": Q = clear_arm(Q, H, k)
        # ฝ่ามือ
        for side, ks, F, P in s.hands_q:
            w = keys(t, ks).clip(0, 1); wq, _ = SK.fk(Q, H); y = heading(qmul(wq[:, I["Hips"]], qinv(SK.bq[0]))); y = np.full(s.T, s.yaw) if not s.grounded else gaussian_filter1d(np.unwrap(y), 6); f, l = frame(y); up = np.array([0, 1., 0]); mk = lambda v: f * v[0] + l * v[1] + up * v[2]
            i = I["Hand." + side]; q = handq(side, mk(F), mk(P)); lq = qmul(qinv(wq[:, SK.parent[i]]), qslerp(wq[:, i], q, w[:, None])); l0 = Q[:, i]; dq = qmul(lq, qinv(l0)); dq = np.where(dq[:, 3:] < 0, -dq, dq); an = 2 * np.arccos(dq[:, 3].clip(-1, 1)); k_ = np.where(an > 1.0, (1.0 + .45 * np.tanh((an - 1.0) / .45)) / np.maximum(an, 1e-6), 1.); Q[:, i] = qmul(qslerp(np.tile([0, 0, 0, 1.], (s.T, 1)), dq, k_[:, None]), l0)  # ข้อมือหักได้ไม่เกินจริง
        for a in range(1, s.T): Q[a] = np.where((Q[a] * Q[a - 1]).sum(-1, keepdims=True) < 0, -Q[a], Q[a])
        s.Q, s.H = Q, H; s.wq, s.wp = SK.fk(Q, H); return s

    def head(s):
        Q, H = s.base(); return SK.fk(Q, H)[1][:, I["Head"]] + [0, .1, 0]

    def react(s, Q, H):
        parts = [("Spine", 2.3, .42), ("Chest", 2.9, .42), ("Neck", 3.6, .36), ("Head", 4.2, .34)]; G = {"head": (.12, .30, .55, .75), "body": (-.45, -.55, .25, .45), "low": (-.25, -.3, .1, .2)}; dt = 1 / 60; up = np.array([0, 1., 0])
        for k, (b, fr, z) in enumerate(parts):
            x = np.zeros(3); v = np.zeros(3); X = np.zeros((s.T, 3)); w = 2 * np.pi * fr
            for f in range(s.T):
                for th, d, p, part, tw in s.hits:
                    if f == int(round(th * 60)) + k // 2: ax = np.cross(up, d); v = v + ax * G[part][k] * p * 9 + up * tw * G[part][k] * p * 10
                for _ in range(4): a = -w * w * x - 2 * z * w * v; v = v + a * dt / 4; x = x + v * dt / 4
                X[f] = x
            n = np.linalg.norm(X, axis=1, keepdims=True); X = X / np.maximum(n, 1e-6) * np.tanh(n / .9) * .9
            i = I[b]; wq, _ = SK.fk(Q, H); Q[:, i] = qmul(qinv(wq[:, SK.parent[i]]), qmul(qexp(X), wq[:, i]))
        x = np.zeros(3); v = np.zeros(3); w = 2 * np.pi * 1.7; X = np.zeros((s.T, 3))
        for f in range(s.T):
            for th, d, p, part, tw in s.hits:
                if f == int(round(th * 60)): v = v + d * p * (1.25 if part == "body" else .7) + up * -p * .45
            for _ in range(4): a = -w * w * x - 2 * .55 * w * v; v = v + a * dt / 4; x = x + v * dt / 4
            X[f] = x
        return Q, H + X


HINGE = {"L": np.array([-.853, -.142, .502]), "R": np.array([-.853, .142, -.502])}  # แกนพับศอกในกรอบต้นแขน (วัดจากคลิปจริง)


def swivel(v, to, ax, mx):
    """หมุน v รอบแกน ax ไปหา to ไม่เกิน mx เรเดียน (เข้าใกล้ขีดจำกัดแบบนุ่ม)"""
    an = np.arctan2((np.cross(v, to) * ax).sum(1), (v * to).sum(1)); an = np.sign(an) * mx * np.tanh(np.abs(an) / mx); return qrot(qexp(ax * an[:, None]), v)


def ik(Q, H, limb, target, w, pole=None, free=False):
    """IK 2 ท่อน คงระนาบศอก/เข่าเดิม; w = น้ำหนัก (T,)"""
    if np.max(w) <= 1e-4: return Q
    a, b, c = (I[n] for n in LIMB[limb]); m = np.nonzero(w > 1e-4)[0]; q = Q[m]; wq, wp = SK.fk(q, H[m]); A, B, C = wp[:, a], wp[:, b], wp[:, c]; W = w[m][:, None]; T = C + (target[m] - C) * W
    la = np.linalg.norm(B - A, axis=1, keepdims=True); lb = np.linalg.norm(C - B, axis=1, keepdims=True); D = T - A; d = np.linalg.norm(D, axis=1, keepdims=True); n = D / np.maximum(d, 1e-6); mx = (la + lb) * .9985; d0 = d; d = np.where(d > mx * .93, mx * (.93 + .07 * np.tanh((d / mx - .93) / .07)), d); d = np.maximum(d, np.abs(la - lb) * 1.05 + .02); k_ = (W / .4).clip(0, 1); k_ = k_ * k_ * (3 - 2 * k_); d = np.minimum(d0 + (d - d0) * k_, la + lb - 1e-5)  # ค่อย ๆ ใช้ขีดจำกัดระยะเหยียดตามน้ำหนัก กันเข่ากระตุก
    o = (C - A) / np.maximum(np.linalg.norm(C - A, axis=1, keepdims=True), 1e-6); pd = (B - A) - o * ((B - A) * o).sum(1, keepdims=True); pd = qrot(qbetween(o, n), pd)
    if pole is not None and limb[1] == "H" and not free: pp = pole[m]; pp = pp - n * (pp * n).sum(1, keepdims=True); p0 = pd / np.maximum(np.linalg.norm(pd, axis=1, keepdims=True), 1e-6); p1 = swivel(p0, pp / np.maximum(np.linalg.norm(pp, axis=1, keepdims=True), 1e-6), n, 1.0); pd = p0 * (1 - W) + p1 * W
    elif pole is not None: pp = pole[m]; pp = pp - n * (pp * n).sum(1, keepdims=True); pd = pd / np.maximum(np.linalg.norm(pd, axis=1, keepdims=True), 1e-6) * (1 - W) + pp / np.maximum(np.linalg.norm(pp, axis=1, keepdims=True), 1e-6) * W
    bad = np.linalg.norm(pd, axis=1) < 1e-4; pd[bad] = qrot(wq[bad, a], np.array([0, 0, 1.])); pd = pd - n * (pd * n).sum(1, keepdims=True); pd /= np.maximum(np.linalg.norm(pd, axis=1, keepdims=True), 1e-6)
    ca = ((la ** 2 + d ** 2 - lb ** 2) / (2 * la * d)).clip(-1, 1); B2 = A + n * la * ca + pd * la * np.sqrt(1 - ca ** 2); C2 = A + n * d
    qa = qmul(qbetween(B - A, B2 - A), wq[:, a])
    if limb[1] == "H":  # บิดต้นแขนรอบตัวเองให้ศอกพับถูกทาง
        u = (B2 - A) / la; f = (C2 - B2) / lb; hn = np.cross(u, f); sn = np.linalg.norm(hn, axis=1, keepdims=True); hn = hn / np.maximum(sn, 1e-6); ax = qrot(qmul(qa, qinv(SK.bq[a])), HINGE[limb[0]]); ax = ax - u * (ax * u).sum(1, keepdims=True); tw = np.arctan2((np.cross(ax, hn) * u).sum(1), (ax * hn).sum(1)) * smooth((sn[:, 0] - .10) / .25); qa = qmul(qexp(u * tw[:, None]), qa)
    mid = qmul(qmul(qa, qinv(wq[:, a])), wq[:, b]); cur = qrot(mid, SK.off[c]); qb = qmul(qbetween(cur, C2 - B2), mid)
    q = q.copy(); q[:, a] = qmul(qinv(wq[:, SK.parent[a]]), qa); q[:, b] = qmul(qinv(qa), qb)
    if limb[1] == "F": q[:, c] = qmul(qinv(qb), wq[:, c])
    Q = Q.copy(); Q[m] = q; return Q


def sunk(c, base, U, E, Hd):
    """แขนห่างแกนลำตัวเท่าไร: <1 = จมอยู่ในอก"""
    r = []; iv = qinv(c)
    for p in (U * .25 + E * .75, E, E * .6 + Hd * .4): v = qrot(iv, p - base); r.append(np.where((v[..., 1] < .0) & (v[..., 1] > -.42), np.sqrt((v[..., 0] / .125) ** 2 + ((v[..., 2] - .01) / .095) ** 2), 9.))
    return np.min(r, 0)


def clear_arm(Q, H, s):
    """หมุนศอกรอบแนวไหล่-มือออกจากลำตัวเท่าที่จำเป็น มือยังอยู่ที่เดิม"""
    wq, wp = SK.fk(Q, H); c = qmul(wq[:, I["Chest"]], qinv(SK.bq[I["Chest"]])); base = (wp[:, I["UpperArm.L"]] + wp[:, I["UpperArm.R"]]) / 2; U, E, Hd = (wp[:, I[n + s]] for n in ("UpperArm.", "LowerArm.", "Hand.")); k0 = sunk(c, base, U, E, Hd); la = (wp[:, I["UpperArm.L"]] - wp[:, I["UpperArm.R"]]) * (1 if s == "L" else -1); la = la / np.linalg.norm(la, axis=1, keepdims=True)
    cross = lambda e: -((e - U) * la).sum(1) / np.linalg.norm(e - U, axis=1); c0 = cross(E)  # >0 = ต้นแขนไขว้เข้ากลางอก
    if (k0 > .9).all() and (c0 < .42).all(): return Q
    n = Hd - U; n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); A = np.radians(np.arange(-100, 101, 5)); Es = [U + qrot(qexp(n * a), E - U) for a in A]; K = np.stack([sunk(c, base, U, e, Hd) for e in Es], 1); cost = np.maximum(0, 1.02 - K) * 400 + np.maximum(0, np.stack([cross(e) for e in Es], 1) - .34) * 400 + np.degrees(np.abs(A))[None] * .5
    need = (k0 < .95) | (c0 > .42); ang = np.where(need, A[cost.argmin(1)], 0.); sg = np.sign(ang.sum()) or 1
    ang = np.where(need, A[(cost + 1e3 * (A * sg < 0)[None]).argmin(1)], 0.)  # ทั้งช่วงหมุนทางเดียว ไม่สะบัดไปมา
    from scipy.ndimage import maximum_filter1d
    m = gaussian_filter1d(maximum_filter1d(np.abs(ang), 13), 5, mode="nearest") * sg; off = E - U; pole = qrot(qexp(n * m[:, None]), off)
    return ik(Q, H, s + "H", Hd, np.where(np.abs(m) > 1e-3, 1., 0.), pole, free=True)


class Take:
    def __init__(s, name, dur): s.name, s.dur = name, dur; s.t = np.arange(int(round(dur * 60)) + 1) / 60; s.P = Track(s, "Pokpong", np.pi / 2); s.M = Track(s, "Min", -np.pi / 2); s.P.opp, s.M.opp = s.M, s.P; s.ev = []; s.gap = .66; s.fixed = set()
    def e(s, t, kind, **k): s.ev.append(dict(t=round(float(t), 4), kind=kind, **{a: (np.round(b, 3).tolist() if isinstance(b, np.ndarray) else b) for a, b in k.items()})); return s
    def separate(s, gap=.66):
        """กันตัวซ้อน: ดันสองคนออกจากกันเมื่อใกล้เกินไป แล้วเลื่อนเป้าหมัดตาม"""
        if s.gap is None or not (s.P.segs and s.M.segs): return
        p, m = (SK.fk(*a.base())[1] for a in (s.P, s.M)); J = [I["Hips"], I["Chest"], I["Head"]]; need = np.zeros(len(s.t))
        for j in J:
            d = (m[:, j] - p[:, j]); h = np.linalg.norm(d * [1, 0, 1], axis=1); need = np.maximum(need, (s.gap * (1 if j != I["Head"] else .62) - h) * (np.abs(d[:, 1]) < .7))
        need = np.maximum(need, 0); need = gaussian_filter1d(np.maximum.reduce([np.roll(need, k) for k in range(-5, 6)]), 4); d = (m - p)[:, 0] * [1, 0, 1]; n = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), .05); n = gaussian_filter1d(n, 3, axis=0)
        for a, k, o in ((s.P, -.4, s.M), (s.M, .6, s.P)):
            sh = n * need[:, None] * k; a._base = (a._base[0], a._base[1] + sh); o.iks = [(l, t, g + sh[min(len(sh) - 1, int(round(t * 60)))]) if np.linalg.norm(g - a._base[1][min(len(sh) - 1, int(round(t * 60)))]) < 1.3 and (l, t) not in s.fixed else (l, t, g) for l, t, g in o.iks]
    def bake(s):
        s.separate()
        for a in (s.P, s.M):
            if a.segs: a.solve(); s.unclip(a); s.breathe(a); s.despike(a)
        return s
    LIVE = dict(standoff=(.27, 1.4), release=(.40, 1.3), power=(.42, 1.3), space=(.30, 1.2), ending=(.42, 1.7))  # เทคที่มีช่วงนิ่ง: (ความถี่หายใจ Hz, แรง)
    def breathe(s, tr):
        """ชั้นชีวิต: หายใจ ถ่ายน้ำหนัก ศีรษะขยับเล็กน้อย เฉพาะช่วงที่ร่างแทบไม่ขยับ เท้าไม่ไถล"""
        if s.name not in s.LIVE: return
        hz, amp = s.LIVE[s.name]; lie = s.name == "ending"; t = s.t[:tr.T]; ph = .0 if tr.name == "Pokpong" else 2.1; M_ = [I[n] for n in MAIN]
        a = 2 * np.degrees(np.arccos(np.abs((tr.Q[1:, M_] * tr.Q[:-1, M_]).sum(2)).clip(0, 1))).mean(1) * 60; a = gaussian_filter1d(np.append(a, a[-1]), 10); w = gaussian_filter1d(1 - smooth((a - 14) / 50), 12) * amp
        b = np.sin(2 * np.pi * hz * t + ph + .35 * np.sin(2 * np.pi * .11 * t + ph)); b = b + .22 * np.sin(4 * np.pi * hz * t + 2 * ph); n = lambda k, f: np.sin(2 * np.pi * f * t + k * 1.9 + ph) * .6 + np.sin(2 * np.pi * f * 1.73 * t + k * 4.1 + ph) * .4
        feet = {k: tr.wp[:, I[LIMB[k][2]]].copy() for k in ("LF", "RF")}; Q, H = tr.Q.copy(), tr.H.copy(); wq = tr.wq
        side = qrot(qmul(wq[:, 0], qinv(SK.bq[0])), np.array([1., 0, 0])); side[:, 1] = 0
        if tr.grounded and not lie: H = H + side * (n(1, .13) * .014 * w)[:, None] + np.array([0, 1., 0]) * ((b * .0025 - .004) * w)[:, None]
        def turn(bone, x, y, z):  # องศา ในกรอบของกระดูกท่านั้น
            nonlocal Q
            wq_, _ = SK.fk(Q, H); k = I[bone]; r = qmul(wq_[:, k], qinv(SK.bq[k])); v = qrot(r, np.radians(np.stack([x * w, y * w, z * w], 1))); Q = Q.copy(); Q[:, k] = qmul(qinv(wq_[:, SK.parent[k]]), qmul(qexp(v), wq_[:, k]))
        k = .35 if lie else 1
        turn("Spine", -.45 * b + .5 * n(2, .17) * k, .7 * n(3, .12) * k, .7 * n(4, .1) * k); turn("Chest", -1.25 * b, .6 * n(5, .14) * k, 0 * b); turn("Neck", .7 * b + .5 * n(6, .19), .9 * n(7, .16) * k, .5 * n(8, .13) * k); turn("Head", .6 * b + .7 * n(9, .15), 1.5 * n(10, .11), .7 * n(11, .12))
        turn("UpperArm.L", .5 * n(12, .18) * k, 0 * b, .8 * b); turn("UpperArm.R", .5 * n(13, .18) * k, 0 * b, -.8 * b)
        if tr.grounded and not lie:
            for l, g in feet.items(): Q = ik(Q, H, l, g, np.ones(tr.T))
        tr.Q, tr.H = Q, H; tr.wq, tr.wp = SK.fk(Q, H)
    def despike(s, tr, R=6):
        """เกลี่ยข้อต่อที่กระโดดในเฟรมเดียว โดยกระจายส่วนต่างออก 2 ข้าง (ยกเว้นจังหวะวาร์ป)"""
        Q = tr.Q.copy(); cut = [e["t"] for e in s.ev if e["kind"] in ("appear", "vanish") and e.get("who") == tr.name]; tr.spikes = 0; sd = (1 - np.arange(R) / R); sd = sd * sd * (3 - 2 * sd)
        for _ in range(3):
            d = qmul(qinv(Q[:-1].reshape(-1, 4)), Q[1:].reshape(-1, 4)).reshape(tr.T - 1, -1, 4); a = 2 * np.degrees(np.arccos(np.abs(d[..., 3]).clip(0, 1))); pad = np.pad(a, ((2, 2), (0, 0)), mode="edge"); nb = np.maximum(pad[:-4], pad[4:]); F = np.argwhere((a > 14) & (a > 2.2 * nb + 4))
            for f, j in F:
                if any(abs((f + 1) / 60 - c) < .05 for c in cut): continue
                tr.spikes += 1; w = qlog(d[f, j][None] * (1 if d[f, j, 3] >= 0 else -1))[0]
                for i in range(R):
                    if f - i >= 0: Q[f - i, j] = qmul(Q[f - i, j][None], qexp((w * .46 * sd[i])[None]))[0]
                    if f + 1 + i < tr.T: Q[f + 1 + i, j] = qmul(Q[f + 1 + i, j][None], qexp((-w * .46 * sd[i])[None]))[0]
        tr.Q = Q; tr.wq, tr.wp = SK.fk(Q, tr.H)
    def unclip(s, tr):
        """ดันมือ/ข้อมือออกจากลำตัวเมื่อจมเข้าเสื้อ (ลำตัว = ทรงกระบอกวงรี)"""
        tr.fixed_frames = 0
        for _ in range(3):
            wp, wq = tr.wp, tr.wq; h, c = wp[:, I["Hips"]], wp[:, I["Chest"]]; ax = c - h; L = np.linalg.norm(ax, axis=1, keepdims=True); ax = ax / L; r = qmul(wq[:, I["Spine"]], qinv(SK.bq[I["Spine"]])); X = qrot(r, np.tile([1., 0, 0], (tr.T, 1))); Z = qrot(r, np.tile([0, 0, 1.], (tr.T, 1)))
            Q = tr.Q
            for limb, sd in (("LH", "L"), ("RH", "R")):
                w, e = wp[:, I["Hand." + sd]], wp[:, I["LowerArm." + sd]]; D = np.zeros((tr.T, 3))
                for k in (.0, .09, -.05):
                    p = w + (w - e) / np.maximum(np.linalg.norm(w - e, axis=1, keepdims=True), 1e-6) * k; u = ((p - h) * ax).sum(1, keepdims=True); q = p - h - ax * u; x, z = (q * X).sum(1) / .205, (q * Z).sum(1) / .185; rho = np.hypot(x, z); inn = (rho < 1) & (u[:, 0] > -.10) & (u[:, 0] < L[:, 0] + .20)
                    zz = np.where(z > -.2, np.maximum(z, .35), z); n = np.hypot(x, zz); g = X * (x / n * .205)[:, None] + Z * (zz / n * .185)[:, None] - q; g = g * inn[:, None]; D = np.where(np.linalg.norm(g, axis=1, keepdims=True) > np.linalg.norm(D, axis=1, keepdims=True), g, D)
                m = np.linalg.norm(D, axis=1); tr.fixed_frames += int((m > .01).sum())
                if m.max() < .004: continue
                D = gaussian_filter1d(D, 2.5, axis=0, mode="nearest"); Q = ik(Q, tr.H, limb, w + D * 1.25, np.ones(tr.T) * (np.linalg.norm(D, axis=1) > 1e-4))
            tr.Q = Q; tr.wq, tr.wp = SK.fk(Q, tr.H)
    def lag(s, tr):
        """สปริงความเฉื่อยของผม/ชายเสื้อ"""
        p = tr.wp[:, I["Head"]]; v = gaussian_filter1d(np.gradient(p, axis=0) * 60, 1.5, axis=0); x = np.zeros(3); u = np.zeros(3); o = np.zeros((tr.T, 3)); w = 2 * np.pi * 3.2
        for f in range(tr.T):
            g = -v[f] * .020; a = w * w * (g - x) - 2 * .32 * w * u; u = u + a / 60; x = x + u / 60; o[f] = x
        n = np.linalg.norm(o, axis=1, keepdims=True); return o / np.maximum(n, 1e-6) * .11 * np.tanh(n / .11)
    def steps(s, tr):
        """จังหวะเท้าลงพื้น สำหรับฝุ่นและเสียง"""
        out = []
        for k in "LR":
            p = tr.wp[:, I["Foot." + k]]; v = np.linalg.norm(np.gradient(p, axis=0) * 60, axis=1); c = (p[:, 1] < .125) & (v < 1.1)
            for f in np.nonzero(c[1:] & ~c[:-1])[0] + 1:
                pk = v[max(0, f - 12):f + 1].max()
                if pk > 1.3 and f > 3: out.append([round(f / 60, 3), round(float(p[f, 0]), 3), round(float(p[f, 2]), 3), round(float(pk), 2)])
        return sorted(out)
