"""คลังแอนิเมชันทั้งหมดของเกม (สร้างใหม่ทั้งชุด ไม่ใช้คลิปเดิมจาก GLB)
ท่า = เป้าหมาย IK ของมือ/เท้า + การหมุนลำตัว   หน่วยเมตร/องศา, แกน (หน้า, ซ้าย, บน)
แต่ละคลิปพ่วง frame data ที่ใช้สร้าง AnimNotifyState ใน Unreal:
  hit=(เริ่ม, จบ, กระดูก, รัศมี cm)  combo=(เริ่ม, จบ)  iframe=(เริ่ม, จบ)  events=[(เวลา, ชื่อ)]
"""
import math

FPS = 30


def V(b, **k): return dict(b, **k)


def ease(t, k):
    if k == "lin": return t
    if k == "in": return t * t * t
    if k == "out": return 1 - (1 - t) ** 3
    if k == "back":  # เลยเป้านิดแล้วเด้งกลับ
        c = 1.6; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    r = {}
    for k in a:
        x, y = a[k], b[k]
        if x is None or y is None or isinstance(x, bool): r[k] = x if t < .5 else y
        elif isinstance(x, tuple): r[k] = tuple(p + (q - p) * t for p, q in zip(x, y))
        else: r[k] = x + (y - x) * t
    return r


def seq(*keys):
    n = int(round(keys[-1][0] * FPS)); out = []
    for f in range(n + 1):
        t = f / FPS
        for (t0, p0, _), (t1, p1, e) in zip(keys, keys[1:]):
            if t <= t1 + 1e-6:
                out.append(mix(p0, p1, ease(min(1, max(0, (t - t0) / (t1 - t0))), e))); break
    return out


def cyc(dur, fn):
    n = int(round(dur * FPS)); return [fn(f / n) for f in range(n + 1)]


def rot(v, e, inv=False):
    """หมุนเวกเตอร์ (f,l,u) ด้วย yaw,pitch,roll แบบเดียวกับ Rig.solve"""
    x, y, z = v[1], -v[0], v[2]
    yw, p, r = (math.radians(a) for a in e)
    def rz(x, y, z, a): return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z
    def rx(x, y, z, a): return x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    def ry(x, y, z, a): return x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a)
    if inv: x, y, z = ry(*rx(*rz(x, y, z, -yw), -p), -r)
    else: x, y, z = rz(*rx(*ry(x, y, z, r), p), yw)
    return (-y, x, z)


PELVIS = (.017, 0, .884)


def local(p, yaw=None):
    """แปลงเป้าหมายมือเท้าให้อ้างอิงกับสะโพก — ใช้กับท่าหมุนตัว/ม้วน; yaw = ค่ามุมสะโพกจริงของคีย์นี้"""
    e = p["hips_r"]; o = tuple(PELVIS[i] + p["hips"][i] for i in range(3)); q = dict(p, local=True)
    for k in ("hand_l", "hand_r", "foot_l", "foot_r"): q[k] = rot(tuple(p[k][i] - o[i] for i in range(3)), e, True)
    for k in ("elbow_l", "elbow_r", "knee_l", "knee_r"): q[k] = rot(p[k], e, True)
    for k in ("footr_l", "footr_r"): q[k] = (p[k][0] - e[0], p[k][1] - e[1], p[k][2])
    if yaw is not None: q["hips_r"] = (yaw, e[1], e[2])
    return q


# ------------------------------------------------------------------ ท่าหลัก
STAND = dict(local=False, hips=(0, 0, -.012), hips_r=(0, 0, 0), spine=(0, 1, 0), head=(0, 0, 0),
             hand_l=(.045, .245, .835), hand_r=(.045, -.245, .835), elbow_l=(-1, .45, 0), elbow_r=(-1, -.45, 0),
             foot_l=(.02, .10, .077), foot_r=(-.02, -.10, .077), footr_l=(6, 0, 0), footr_r=(-6, 0, 0),
             knee_l=(1, .14, 0), knee_r=(1, -.14, 0), twist_l=0, twist_r=0, clav_l=(0, 0), clav_r=(0, 0),
             wrist_l=(0, 0, 0), wrist_r=(0, 0, 0))
# ปกป้อง: การ์ดสูง กว้าง น้ำหนักลงเท้าหน้า
FP = V(STAND, hips=(0, 0, -.12), hips_r=(-30, 5, 0), spine=(4, 12, 0), head=(26, -13, 0),
       hand_l=(.36, .10, 1.31), hand_r=(.21, -.10, 1.27), elbow_l=(-.25, .55, -1), elbow_r=(-.25, -.6, -1),
       foot_l=(.24, .14, .077), foot_r=(-.28, -.15, .095), footr_l=(-6, 0, 0), footr_r=(-42, 12, 0),
       knee_l=(1, .15, 0), knee_r=(1, -.5, 0), twist_l=40, twist_r=-40)
# มิน: ฝ่ามือเปิด มือหน้าเหยียด ท่าเบา
UP_L, UP_R = (0, 0, -62), (0, 0, 62)  # หักข้อมือตั้งฝ่ามือ
FM = V(STAND, hips=(-.03, 0, -.10), hips_r=(-38, 2, 0), spine=(6, 4, 0), head=(32, -5, 0),
       hand_l=(.44, .06, 1.24), hand_r=(.20, -.08, 1.06), elbow_l=(-.2, .5, -1), elbow_r=(-.6, -.8, -.6),
       foot_l=(.24, .08, .077), foot_r=(-.24, -.12, .077), footr_l=(0, 0, 0), footr_r=(-55, 0, 0),
       knee_l=(1, .1, 0), knee_r=(1, -.75, 0), twist_l=75, twist_r=-75, wrist_l=(0, 0, -45), wrist_r=(0, 0, 40))


# ------------------------------------------------------------------ วงจรเดิน/วิ่ง
def ankle(p): return .077 + (.135 * math.sin(math.radians(p)) if p > 0 else .055 * math.sin(math.radians(-p)))


def foot(p, stance, front, back, lift, toe, heel, reach=1.0):
    """คืน (ระยะตามทิศเดิน, สูง, pitch) ของเท้าที่เฟส p; เฟส 0 = ส้นแตะพื้น"""
    p %= 1
    if p < stance:
        k = p / stance
        pt = -heel * (1 - k / .18) if k < .18 else (toe * ((k - .55) / .45) ** 1.6 if k > .55 else 0)
        return front + (back - front) * k, ankle(pt), pt
    k = (p - stance) / (1 - stance)
    e = ease(k, "s"); x = back + (front - back) * (e * .85 + k * .15)
    pt = toe + (toe * .35) * math.sin(math.pi * min(1, k * 2.2)) if k < .45 else (toe * 1.0) * (1 - (k - .45) / .55) - heel * ((k - .45) / .55)
    z = ankle(toe) * (1 - e) + ankle(-heel) * e + lift * math.sin(math.pi * k ** .85) ** 1.15
    return x, z, pt


def loco(dur, stance, front, back, lift, toe, heel, body, width=.085, d=(1, 0), pump=1, bobz=.02, hipd=-.03, sway=.012, yawamt=8, dual=False):
    def fn(ph):
        L, R = foot(ph, stance, front, back, lift, toe, heel), foot(ph + .5, stance, front, back, lift, toe, heel)
        s = math.cos(2 * math.pi * (ph + .03))  # +1 = เท้าซ้ายอยู่หน้า
        b = body(ph, s)
        bob = -bobz * math.cos(4 * math.pi * (ph - (.10 if stance > .5 else .12)))
        q = dict(b)
        q["hips"] = (b["hips"][0], b["hips"][1] + sway * math.sin(2 * math.pi * (ph + .02)), b["hips"][2] + hipd + bob)
        hy, hp, hr = b["hips_r"]; sy, sp, sr = b["spine"]
        rl = 3.0 * math.sin(2 * math.pi * (ph + .02)) * pump
        q["hips_r"] = (hy - yawamt * s * abs(d[0]), hp, hr + rl)
        q["spine"] = (sy + yawamt * 2.1 * s * pump, sp, sr - rl)
        hd = b["head"]; q["head"] = (hd[0] - yawamt * 1.1 * s * pump, hd[1], hd[2])
        for sd, (x, z, pt), sg in (("l", L, 1), ("r", R, -1)):
            fx, fl = b["foot_" + sd][0] * (0 if d == (1, 0) and pump else 1), b["foot_" + sd][1]
            base_l = sg * width if pump else fl
            q["foot_" + sd] = (fx + x * d[0], base_l + x * d[1], z)
            pf = pt if d[0] >= 0 else -pt * .4
            q["footr_" + sd] = (b["footr_" + sd][0], pf * (abs(d[0]) * .85 + .15), 0)
        return q
    return cyc(dur, fn), abs(front - back) / (stance * dur)  # ความเร็วธรรมชาติ m/s


def arms(ph, s, fwd, back, h0, h1, inn, wide, el):
    """แขนแกว่งสวนกับขา"""
    def one(k, sg):
        m = (k + 1) / 2
        return (back + (fwd - back) * m, sg * (wide + (inn - wide) * m), h0 + (h1 - h0) * m ** 1.4)
    return dict(hand_l=one(-s, 1), hand_r=one(s, -1), elbow_l=(-1, .3, el), elbow_r=(-1, -.3, el))


def library():
    lib = {}

    def add(name, frames, hand="fist", loop=False, **meta):
        if isinstance(frames, tuple): frames, sp = frames; meta["speed"] = round(sp * 100, 1)
        lib[name] = dict(frames=frames, hand=hand, loop=loop, meta=dict(meta, loop=loop, length=round((len(frames) - 1) / FPS, 4)))

    # ============================================================ ชีวิตประจำวัน
    def idle(ph):
        b = math.sin(2 * math.pi * ph); c = math.sin(2 * math.pi * ph - .7); w = math.sin(2 * math.pi * ph + 1.2)
        return V(STAND, hips=(0, .006 * w, -.016 + .004 * b), hips_r=(0, 0, .6 * w), spine=(0, 1.2 - 1.6 * b, -.6 * w), head=(1.5 * w, .8 + 1.0 * c, 0),
                 hand_l=(.045 + .006 * c, .245 + .006 * b, .838 + .007 * b), hand_r=(.045 + .006 * c, -.245 - .006 * b, .838 + .007 * b), clav_l=(0, 1.5 * b), clav_r=(0, 1.5 * b))
    add("Idle", cyc(3.2, idle), "open", True)
    band = V(STAND, hips=(0, -.02, -.02), hips_r=(4, 0, 2), spine=(-4, 7, -2), head=(8, 24, 0), hand_l=(.27, .03, 1.13), elbow_l=(-.4, .9, -.9), twist_l=70,
             hand_r=(.24, -.02, 1.07), elbow_r=(-.5, -.9, -.7), twist_r=-60)
    band2 = V(band, hand_r=(.25, .01, 1.09), head=(6, 26, 2), twist_l=58)
    add("IdleBand", seq((0, STAND, "s"), (.55, band, "s"), (1.0, band2, "s"), (1.4, band, "s"), (2.0, band2, "s"), (2.3, band, "s"), (2.9, STAND, "s")), "open")

    add("Walk", loco(1.0, .60, .34, -.40, .055, 42, 20, lambda ph, s: V(STAND, hips_r=(0, 1, 0), spine=(0, 3, 0), head=(0, -1, 0), **arms(ph, s, .27, -.15, .84, .90, .20, .25, -.1)),
                     bobz=.016, hipd=-.022, yawamt=6), "open", True)
    add("Run", loco(.60, .32, .27, -.48, .20, 62, 12, lambda ph, s: V(STAND, hips_r=(0, 9, 0), spine=(0, 9, 0), head=(0, -13, 0), twist_l=20, twist_r=-20, **arms(ph, s, .36, -.20, 1.02, 1.27, .11, .25, -.25)),
                    width=.06, bobz=.034, hipd=-.065, yawamt=9), "fist", True)
    add("Sprint", loco(.47, .27, .30, -.60, .27, 70, 6, lambda ph, s: V(STAND, hips_r=(0, 15, 0), spine=(0, 15, 0), head=(0, -24, 0), twist_l=15, twist_r=-15, **arms(ph, s, .42, -.30, 1.00, 1.36, .08, .25, -.1)),
                       width=.045, bobz=.036, hipd=-.09, yawamt=12), "fist", True)

    crouch = V(STAND, hips=(-.04, 0, -.27), hips_r=(0, 18, 0), spine=(0, 24, 0), head=(0, -22, 0), hand_l=(-.24, .34, .88), hand_r=(-.24, -.34, .88), foot_l=(.04, .13, .077), foot_r=(-.04, -.13, .077))
    push = V(STAND, hips=(.02, 0, .03), hips_r=(0, 5, 0), spine=(0, -4, 0), head=(0, -8, 0), hand_l=(.26, .24, 1.62), hand_r=(.26, -.24, 1.62), elbow_l=(-.2, 1, -.6), elbow_r=(-.2, -1, -.6),
             foot_l=(.0, .10, .20), foot_r=(-.08, -.10, .17), footr_l=(0, 58, 0), footr_r=(0, 62, 0))
    air = V(STAND, hips=(0, 0, .02), hips_r=(6, 6, 0), spine=(6, 8, 0), head=(-6, -6, 0), hand_l=(.10, .46, 1.26), hand_r=(.24, -.38, 1.34), elbow_l=(-1, .5, -.6), elbow_r=(-1, -.5, -.6),
            foot_l=(.24, .10, .46), foot_r=(-.22, -.10, .26), footr_l=(0, 20, 0), footr_r=(0, 52, 0))
    fall = V(air, hips_r=(0, 5, 0), spine=(0, 9, 0), head=(0, 12, 0), hand_l=(.06, .52, 1.42), hand_r=(.10, -.52, 1.44), foot_l=(.14, .12, .19), foot_r=(-.12, -.12, .26), footr_l=(0, 22, 0), footr_r=(0, 40, 0))
    fallb = V(fall, hand_l=(.10, .50, 1.47), hand_r=(.05, -.53, 1.39), foot_l=(.11, .12, .22), foot_r=(-.09, -.12, .23), spine=(3, 10, 0))
    add("Jump", seq((0, crouch, "s"), (.10, push, "out"), (.34, air, "s"), (.62, fall, "s")), "open")
    add("Fall", seq((0, fall, "s"), (.25, fallb, "s"), (.5, fall, "s")), "open", True)
    add("Land", seq((0, fall, "s"), (.06, crouch, "out"), (.13, V(crouch, hips=(-.04, 0, -.30)), "s"), (.40, STAND, "s")), "open")

    # ============================================================ ยืน/เคลื่อนที่ในโหมดต่อสู้ (Lock-On)
    for tag, F, hand in (("P", FP, "fist"), ("M", FM, "open")):
        def cid(ph, F=F, tag=tag):
            b = math.sin(4 * math.pi * ph); w = math.sin(2 * math.pi * ph)
            hl, hr = F["hand_l"], F["hand_r"]
            return V(F, hips=(F["hips"][0] + .012 * w, .008 * w, F["hips"][2] + .013 * b), spine=(F["spine"][0] + 2 * w, F["spine"][1] - 1.2 * b, 0),
                     hand_l=(hl[0] + .012 * w, hl[1], hl[2] + .016 * b), hand_r=(hr[0] - .010 * w, hr[1], hr[2] + .014 * math.sin(4 * math.pi * ph - .6)))
        add(tag + "_CombatIdle", cyc(1.6, cid), hand, True)
        for nm, d in (("F", (1, 0)), ("B", (-1, 0)), ("L", (0, 1)), ("R", (0, -1))):
            fr = .20 if d[0] else .15
            add(f"{tag}_Combat{nm}", loco(.62, .52, fr, -fr, .085, 30 if d[0] else 12, 6, lambda ph, s, F=F: F, d=d, pump=0, bobz=.014, hipd=-.01, sway=0, yawamt=4), hand, True)

    # ============================================================ ป้องกัน / หลบ
    blk = V(FP, hips=(-.05, 0, -.18), hips_r=(-20, 10, 0), spine=(2, 20, 0), head=(18, -4, 0), hand_l=(.27, -.05, 1.38), hand_r=(.24, .05, 1.33), elbow_l=(.35, .5, -1), elbow_r=(.35, -.5, -1), twist_l=10, twist_r=-10)
    def bfn(ph):
        b = math.sin(2 * math.pi * ph); return V(blk, hips=(-.05, 0, -.18 + .006 * b), spine=(2, 20 - b, 0))
    add("Block", cyc(1.0, bfn), "fist", True)
    bh = V(blk, hips=(-.15, 0, -.21), hips_r=(-20, 0, 0), spine=(2, 14, 0), hand_l=(.18, -.04, 1.34), hand_r=(.16, .05, 1.29), foot_l=(.20, .14, .077))
    add("BlockHit", seq((0, blk, "s"), (.05, bh, "out"), (.30, blk, "s")), "fist")

    st = local(V(FP, hips_r=(0, 5, 0), footr_r=(-20, 12, 0)))
    tuck = V(st, hips=(0, 0, -.28), hips_r=(0, 150, 0), spine=(0, 62, 0), head=(0, 44, 0), hand_l=(.40, .15, -.02), hand_r=(.40, -.15, -.02), elbow_l=(0, 1, .2), elbow_r=(0, -1, .2),
             foot_l=(.27, .09, -.20), foot_r=(.24, -.09, -.22), footr_l=(0, 25, 0), footr_r=(0, 25, 0), knee_l=(1, .2, .5), knee_r=(1, -.2, .5), wrist_l=(0, 0, 0), wrist_r=(0, 0, 0))
    dive = V(tuck, hips=(.02, 0, -.32), hips_r=(0, 62, 0), spine=(0, 40, 0), head=(0, 20, 0), hand_l=(.66, .19, .36), hand_r=(.66, -.19, .36), foot_l=(.05, .10, -.56), foot_r=(-.12, -.10, -.58), footr_l=(0, 10, 0), footr_r=(0, 20, 0))
    up = V(tuck, hips=(-.02, 0, -.55), hips_r=(0, 342, 0), spine=(0, 40, 0), head=(0, 0, 0), hand_l=(.42, .26, .12), hand_r=(.40, -.26, .10), foot_l=(.26, .13, -.28), foot_r=(-.06, -.13, -.25), footr_l=(0, 18, 0), footr_r=(0, 50, 0))
    add("Roll", seq((0, st, "s"), (.10, dive, "s"), (.22, tuck, "lin"), (.32, V(tuck, hips=(0, 0, -.57), hips_r=(0, 228, 0)), "lin"), (.43, V(tuck, hips=(-.02, 0, -.66), hips_r=(0, 298, 0)), "lin"),
                    (.52, up, "lin"), (.70, V(st, hips_r=(0, 365, 0)), "s")), "fist", iframe=(.04, .46), combo=(.50, .70), move=dict(start=0, end=.55, speed=820))
    bk0 = V(FP, hips=(-.05, 0, -.26), hips_r=(-24, 18, 0), spine=(2, 22, 0))
    bk1 = V(FP, hips=(-.16, 0, .02), hips_r=(-20, -12, 0), spine=(0, 6, 0), head=(16, 2, 0), hand_l=(.34, .28, 1.20), hand_r=(.22, -.32, 1.16), foot_l=(.22, .13, .30), foot_r=(-.12, -.14, .24), footr_l=(-6, -10, 0), footr_r=(-30, 20, 0))
    add("DodgeB", seq((0, FP, "s"), (.06, bk0, "s"), (.18, bk1, "out"), (.30, V(bk0, hips=(-.10, 0, -.28)), "s"), (.50, FP, "s")), "fist", iframe=(.03, .28), combo=(.34, .50), move=dict(start=.04, end=.30, speed=-760))
    for nm, sg in (("L", 1), ("R", -1)):
        sd = V(FP, hips=(0, .10 * sg, -.30), hips_r=(-16, 12, -20 * sg), spine=(2, 20, 6 * sg), head=(14, -18, 10 * sg), foot_l=(.16, .13 + (.26 if sg > 0 else 0.10), .10), foot_r=(-.20, -.14 - (.26 if sg < 0 else .10), .10),
               hand_l=(.32, .16 + .10 * sg, 1.10), hand_r=(.20, -.16 + .10 * sg, 1.08))
        ps = V(FP, hips=(0, -.04 * sg, -.22), hips_r=(-24, 8, -10 * sg))
        add("Dodge" + nm, seq((0, FP, "s"), (.05, ps, "s"), (.14, sd, "out"), (.27, V(sd, hips=(0, .06 * sg, -.27)), "lin"), (.46, FP, "s")), "fist", iframe=(.02, .26), combo=(.32, .46), move=dict(start=.03, end=.28, speed=780 * sg, axis="side"))

    # ============================================================ ปกป้อง — สายกายภาพ: หมัดหนัก สั้น ตรง
    F = FP
    a = V(F, hips_r=(-40, 5, 0), hand_l=(.22, .15, 1.24), hips=(-.02, 0, -.13))
    b = V(F, hips=(.12, 0, -.15), hips_r=(-50, 8, 0), spine=(-18, 9, 0), head=(64, -14, 0), hand_l=(.80, .01, 1.37), hand_r=(.24, -.09, 1.31), elbow_l=(0, .6, -1), twist_l=95, clav_l=(20, 3), foot_l=(.36, .11, .077))
    add("P_Atk1", seq((0, F, "s"), (.08, a, "s"), (.15, b, "in"), (.21, V(b, hand_l=(.81, .01, 1.36)), "lin"), (.46, F, "s")), "fist", hit=(.11, .21, "hand_l", 34), combo=(.20, .46), move=dict(start=.06, end=.16, speed=420))
    a = V(F, hips_r=(-52, 5, 0), spine=(-14, 10, 0), head=(62, -12, 0), hand_r=(.02, -.24, 1.23), hips=(.02, 0, -.15), foot_l=(.33, .13, .077))
    b = V(F, hips=(.18, 0, -.17), hips_r=(28, 11, 0), spine=(28, 14, 0), head=(-50, -20, 0), hand_r=(.88, .02, 1.34), hand_l=(.26, .16, 1.30), elbow_r=(0, -.7, -.8), twist_r=-95, clav_r=(22, 3), foot_l=(.35, .13, .077), foot_r=(-.30, -.13, .15), footr_r=(4, 46, 0), knee_r=(1, -.1, 0))
    add("P_Atk2", seq((0, F, "s"), (.11, a, "s"), (.20, b, "in"), (.27, V(b, hand_r=(.89, .02, 1.33)), "lin"), (.54, F, "s")), "fist", hit=(.15, .27, "hand_r", 38), combo=(.26, .54), move=dict(start=.10, end=.21, speed=420))
    a = V(F, hips=(.06, .02, -.30), hips_r=(-54, 14, 8), spine=(-20, 18, 8), head=(70, -16, 0), hand_l=(.10, .24, .92), hand_r=(.24, -.08, 1.24), elbow_l=(-1, .5, -.2), foot_l=(.33, .15, .077))
    b = V(F, hips=(.16, 0, -.02), hips_r=(14, -6, -4), spine=(22, -10, -4), head=(-36, 0, 0), hand_l=(.50, .04, 1.68), hand_r=(.14, -.18, 1.16), elbow_l=(.2, .5, -1), twist_l=170, foot_l=(.33, .14, .11), footr_l=(-6, 16, 0), foot_r=(-.22, -.13, .17), footr_r=(-10, 50, 0), knee_r=(1, -.2, 0))
    add("P_Atk3", seq((0, F, "s"), (.13, a, "s"), (.23, b, "in"), (.31, V(b, hand_l=(.46, .05, 1.72)), "lin"), (.60, F, "s")), "fist", hit=(.17, .30, "hand_l", 40), combo=(.31, .60), move=dict(start=.10, end=.24, speed=300), launch=1)
    k0 = V(F, hips=(.08, 0, -.09), hips_r=(12, -4, 0), spine=(-10, 14, 0), head=(0, -6, 0), foot_r=(.16, -.18, .54), footr_r=(0, 40, 0), knee_r=(1, -.5, .5), foot_l=(.12, .06, .077), footr_l=(30, 0, 0), knee_l=(1, .5, 0), hand_l=(.32, .16, 1.26), hand_r=(.26, -.12, 1.28))
    k1 = V(k0, hips=(.08, 0, -.03), hips_r=(66, -20, 16), spine=(-34, 14, 12), head=(-30, 0, -14), foot_r=(.84, .06, 1.16), footr_r=(40, -30, 50), knee_r=(.5, -1, .4), footr_l=(80, 0, 0), knee_l=(.6, 1, 0), hand_l=(.18, .30, 1.22), hand_r=(-.26, -.42, 1.08), elbow_r=(-1, -.6, -.2))
    k2 = V(k1, hips_r=(92, -16, 12), foot_r=(.66, .44, 1.02), footr_l=(98, 0, 0))
    add("P_Atk4", seq((0, F, "s"), (.17, k0, "s"), (.28, k1, "in"), (.36, k2, "out"), (.54, V(k0, hips_r=(20, 0, 0)), "s"), (.80, F, "s")), "fist", hit=(.22, .36, "foot_r", 46), combo=(.50, .80), move=dict(start=.12, end=.28, speed=380), knock=1)
    a = V(F, hips=(-.06, 0, -.04), hips_r=(-40, -10, 0), spine=(-20, -14, 0), head=(52, 14, 0), hand_r=(-.10, -.22, 1.76), hand_l=(.36, .14, 1.34), elbow_r=(-.6, -1, .2))
    b = V(F, hips=(.24, 0, -.34), hips_r=(24, 28, 0), spine=(24, 34, 0), head=(-36, -42, 0), hand_r=(.72, .02, .72), hand_l=(-.10, .36, 1.02), elbow_r=(0, -1, .4), elbow_l=(-1, .5, 0), foot_l=(.44, .14, .077), foot_r=(-.34, -.14, .16), footr_r=(-10, 54, 0), twist_r=-60)
    add("P_Heavy", seq((0, F, "s"), (.30, a, "s"), (.36, V(a, hand_r=(-.13, -.22, 1.75)), "lin"), (.47, b, "in"), (.62, b, "lin"), (.95, F, "s")), "fist", hit=(.41, .54, "hand_r", 55), combo=(.62, .95), move=dict(start=.30, end=.48, speed=520), knock=1)
    a = V(air, hips_r=(-34, -4, 0), spine=(-18, -10, 0), head=(44, 0, 0), hand_r=(-.14, -.28, 1.62), hand_l=(.38, .14, 1.28), elbow_r=(-1, -.7, .1), foot_l=(.10, .10, .42), foot_r=(-.24, -.10, .40))
    b = V(air, hips_r=(30, 30, 0), spine=(24, 34, 0), head=(-34, -34, 0), hand_r=(.66, 0, .86), hand_l=(-.16, .36, 1.14), elbow_r=(-.4, -.9, .4), twist_r=-70, foot_l=(.22, .10, .34), foot_r=(-.34, -.10, .46), footr_r=(0, 70, 0))
    add("P_Air", seq((0, air, "s"), (.13, a, "s"), (.22, b, "in"), (.36, b, "lin"), (.52, fall, "s")), "fist", hit=(.17, .34, "hand_r", 50), combo=(.36, .52))
    # กระแทกไหล่
    a = V(F, hips=(-.10, 0, -.26), hips_r=(-44, 12, 0), spine=(-10, 18, 0), head=(48, -22, 0), hand_l=(.18, -.04, 1.16), hand_r=(-.04, -.22, 1.02), elbow_l=(.4, .6, -.8), foot_r=(-.40, -.16, .11))
    b = V(F, hips=(.24, 0, -.28), hips_r=(-66, 16, 12), spine=(-14, 14, 14), head=(74, -14, 0), hand_l=(.20, -.16, 1.14), hand_r=(-.10, -.16, 1.00), elbow_l=(1, .3, -.4), elbow_r=(-1, -.6, 0), foot_l=(.52, .10, .077), foot_r=(-.44, -.14, .18), footr_r=(-40, 52, 0), clav_l=(12, 8))
    add("P_Skill1", seq((0, F, "s"), (.18, a, "s"), (.30, b, "in"), (.52, b, "lin"), (.85, F, "s")), "fist", hit=(.24, .52, "upperarm_l", 62), combo=(.56, .85), iframe=(.22, .40), move=dict(start=.20, end=.50, speed=1400), knock=1, events=[(.22, "SkillStart")])
    # ปล่อยแรงสะสม: ทุบพื้น
    a = V(F, hips=(0, 0, -.02), hips_r=(-24, -8, 0), spine=(-14, -14, 0), head=(30, 10, 0), hand_r=(-.08, -.26, 1.74), hand_l=(.34, .20, 1.30), elbow_r=(-.6, -1, 0), foot_r=(-.24, -.15, .11))
    b = V(F, hips=(.10, 0, -.45), hips_r=(20, 34, 0), spine=(26, 40, 0), head=(-26, -46, 0), hand_r=(.48, -.05, .14), hand_l=(-.18, .46, .98), elbow_r=(-.3, -1, .4), elbow_l=(-1, .5, .2), foot_l=(.30, .19, .077), foot_r=(-.40, -.16, .15), footr_r=(-10, 55, 0), knee_l=(1, .3, 0), twist_r=-30)
    add("P_Skill2", seq((0, F, "s"), (.26, a, "s"), (.34, a, "lin"), (.43, b, "in"), (.74, V(b, hips=(.10, 0, -.46)), "lin"), (1.08, F, "s")), "fist", combo=(.80, 1.08), iframe=(.30, .60), events=[(.43, "Release")])
    # อัลติเมต: กอดแรงทั้งหมดแล้วระเบิดออก
    a = V(F, hips=(0, 0, -.24), hips_r=(0, 16, 0), spine=(0, 30, 0), head=(0, 10, 0), hand_l=(.26, -.09, 1.18), hand_r=(.30, .09, 1.12), elbow_l=(.2, 1, -.5), elbow_r=(.2, -1, -.5), foot_l=(.06, .24, .077), foot_r=(-.06, -.24, .077), footr_l=(14, 0, 0), footr_r=(-14, 0, 0), knee_l=(1, .5, 0), knee_r=(1, -.5, 0))
    b = V(a, hips=(0, 0, -.07), hips_r=(0, -8, 0), spine=(0, -18, 0), head=(0, -10, 0), hand_l=(.02, .60, 1.42), hand_r=(.02, -.60, 1.42), elbow_l=(-.4, .2, -1), elbow_r=(-.4, -.2, -1))
    tr = [(.34 + .06 * i, V(a, hips=(0, .006 * (-1) ** i, -.25), hand_l=(.26, -.09 + .008 * (-1) ** i, 1.18)), "lin") for i in range(6)]
    add("P_Ult", seq((0, F, "s"), (.28, a, "s"), *tr, (.76, b, "in"), (1.15, V(b, hand_l=(.0, .60, 1.45), hand_r=(.0, -.60, 1.45)), "lin"), (1.5, F, "s")), "fist", iframe=(.0, 1.2), events=[(.30, "Charge"), (.76, "Release")])

    # ============================================================ มิน — สายปลดปล่อย: ฝ่ามือ หมุนตัว เตะยาว
    F = FM
    a = V(F, hips_r=(-50, 2, 0), hand_r=(.06, -.20, 1.14), spine=(-8, 4, 0), head=(56, -5, 0))
    b = V(F, hips=(.12, 0, -.13), hips_r=(20, 6, 0), spine=(26, 6, 0), head=(-42, -10, 0), hand_r=(.82, -.02, 1.33), hand_l=(.10, .24, 1.10), elbow_r=(0, -.7, -.8), elbow_l=(-1, .7, -.3), twist_r=-95, wrist_r=UP_R, clav_r=(18, 2), foot_l=(.33, .10, .077), foot_r=(-.26, -.12, .13), footr_r=(-20, 32, 0))
    add("M_Atk1", seq((0, F, "s"), (.07, a, "s"), (.15, b, "in"), (.21, b, "lin"), (.44, F, "s")), "open", hit=(.11, .22, "hand_r", 38), combo=(.20, .44), move=dict(start=.06, end=.16, speed=380))
    # หมุนตัวฟาดหลังมือ (360)
    s0 = local(V(F, hips_r=(0, 2, 0), head=(0, -5, 0), footr_l=(20, 0, 0), footr_r=(-20, 0, 0), foot_l=(.12, .10, .077), foot_r=(-.12, -.10, .077), hand_l=(.36, .06, 1.24), hand_r=(.24, -.08, 1.10)))
    s1 = V(s0, hips=(.02, 0, -.16), hips_r=(-150, 5, 0), spine=(-24, 8, 0), head=(-30, -4, 0), hand_l=(.26, -.12, .34), hand_r=(.18, .04, .22), foot_l=(.05, .09, -.64), foot_r=(-.04, -.09, -.60), footr_r=(0, 25, 0))
    s2 = V(s0, hips=(.10, 0, -.13), hips_r=(-318, 6, 0), spine=(-34, 6, 0), head=(20, -6, 0), hand_r=(.30, -.76, .42), hand_l=(.10, .30, .24), elbow_r=(-.4, .3, -1), twist_r=-20, wrist_r=(0, 0, 10), foot_l=(.10, .14, -.655), foot_r=(.06, -.20, -.66), clav_r=(-10, 2))
    add("M_Atk2", seq((0, s0, "s"), (.14, s1, "in"), (.24, s2, "out"), (.30, V(s2, hips_r=(-336, 6, 0)), "lin"), (.54, V(s0, hips_r=(-360, 2, 0)), "s")), "open", hit=(.15, .29, "hand_r", 46), combo=(.28, .54), move=dict(start=.04, end=.24, speed=320))
    k0 = V(F, hips=(.04, 0, -.10), hips_r=(-80, 0, 6), spine=(-4, 6, 6), head=(78, 0, -6), foot_l=(.22, .06, .62), footr_l=(-60, 0, 0), knee_l=(1, .3, .5), foot_r=(-.10, -.05, .077), footr_r=(-95, 0, 0), knee_r=(.5, -1, 0), hand_l=(.30, .08, 1.22), hand_r=(.08, -.18, 1.16))
    k1 = V(k0, hips=(.10, 0, -.05), hips_r=(-92, 0, 34), spine=(-6, 4, 14), head=(86, 0, -26), foot_l=(.94, .02, 1.10), footr_l=(-88, 0, 62), knee_l=(.3, .6, 1), hand_l=(.30, .16, 1.04), hand_r=(-.38, -.20, 1.26), elbow_r=(-1, -.3, -.8))
    add("M_Atk3", seq((0, F, "s"), (.15, k0, "s"), (.25, k1, "in"), (.34, k1, "lin"), (.46, k0, "s"), (.68, F, "s")), "open", hit=(.19, .34, "foot_l", 46), combo=(.40, .68), move=dict(start=.10, end=.25, speed=420))
    a = V(F, hips=(-.08, 0, -.22), hips_r=(-10, 10, 0), spine=(0, 14, 0), head=(10, -18, 0), hand_l=(.10, .16, 1.02), hand_r=(.10, -.16, 1.02), elbow_l=(-1, .6, -.1), elbow_r=(-1, -.6, -.1), foot_l=(.28, .13, .077), foot_r=(-.28, -.15, .09), knee_r=(1, -.4, 0), footr_r=(-30, 5, 0), twist_l=80, twist_r=-80, wrist_l=UP_L, wrist_r=UP_R)
    b = V(a, hips=(.20, 0, -.22), hips_r=(0, 12, 0), spine=(0, 14, 0), head=(0, -20, 0), hand_l=(.80, .11, 1.24), hand_r=(.80, -.11, 1.24), elbow_l=(0, .9, -.6), elbow_r=(0, -.9, -.6), clav_l=(16, 0), clav_r=(16, 0), foot_l=(.44, .13, .077), foot_r=(-.36, -.14, .14), footr_r=(-14, 38, 0), twist_l=95, twist_r=-95)
    add("M_Atk4", seq((0, F, "s"), (.18, a, "s"), (.27, b, "in"), (.40, V(b, hand_l=(.81, .12, 1.25), hand_r=(.81, -.12, 1.25)), "lin"), (.74, F, "s")), "open", hit=(.22, .36, "hand_r", 62), combo=(.48, .74), move=dict(start=.16, end=.28, speed=460), knock=1, events=[(.27, "AirBurst")])
    # กวาดขา + ลมหมุน (ท่าหนัก)
    lo = V(s0, hips=(0, 0, -.46), hips_r=(-40, 24, 0), spine=(-10, 30, 0), head=(20, -30, 0), hand_l=(.42, .22, -.10), hand_r=(.30, -.24, -.10), foot_l=(.16, .14, -.36), foot_r=(-.02, -.16, -.36), footr_l=(0, -24, 0), footr_r=(0, -4, 0))
    lo1 = V(lo, hips_r=(120, 14, 0), foot_r=(.42, -.56, -.36), footr_r=(-40, -14, 0), spine=(-26, 26, 0), hand_l=(.20, .40, .02))
    lo2 = V(lo1, hips_r=(260, 12, 0), spine=(-10, 22, 0))
    add("M_Heavy", seq((0, s0, "s"), (.24, lo, "s"), (.40, lo1, "in"), (.52, lo2, "out"), (.62, V(lo, hips_r=(330, 18, 0)), "lin"), (.92, V(s0, hips_r=(360, 2, 0)), "s")), "open", hit=(.32, .54, "foot_r", 58), combo=(.60, .92), launch=1, events=[(.40, "AirBurst")])
    a = V(air, hips_r=(-20, 0, 0), spine=(-6, 4, 0), foot_r=(.10, -.12, .62), knee_r=(1, -.3, .6), footr_r=(0, 30, 0), foot_l=(-.06, .10, .34), hand_l=(.24, .34, 1.30), hand_r=(.10, -.36, 1.24))
    b = V(a, hips_r=(34, -14, 10), spine=(-20, 18, 4), head=(-10, -4, -6), foot_r=(.80, 0, .74), knee_r=(.6, -.6, .6), footr_r=(20, 40, 20), hand_l=(.06, .48, 1.34), hand_r=(-.30, -.46, 1.10))
    add("M_Air", seq((0, air, "s"), (.12, a, "s"), (.21, b, "in"), (.34, b, "lin"), (.52, fall, "s")), "open", hit=(.16, .34, "foot_r", 50), combo=(.34, .52))
    a = V(F, hips_r=(-52, 2, 0), hand_r=(.0, -.24, 1.18), spine=(-12, 4, 0), head=(60, -5, 0), hand_l=(.50, .04, 1.28))
    b = V(F, hips=(.08, 0, -.12), hips_r=(10, 4, 0), spine=(22, 4, 0), head=(-28, -6, 0), hand_r=(.74, -.06, 1.36), hand_l=(-.06, .32, 1.10), elbow_r=(0, -.7, -.8), elbow_l=(-1, .7, 0), twist_r=-95, wrist_r=(0, 0, 74), clav_r=(14, 2), foot_r=(-.24, -.12, .11), footr_r=(-26, 24, 0))
    add("M_Skill1", seq((0, F, "s"), (.10, a, "s"), (.17, b, "in"), (.23, V(b, hand_r=(.66, -.08, 1.38), spine=(18, 2, 0)), "out"), (.44, F, "s")), "open", combo=(.24, .44), events=[(.17, "Shoot")])
    a = V(F, hips=(-.06, 0, -.24), hips_r=(-6, 12, 0), spine=(0, 20, 0), head=(6, -22, 0), hand_l=(.12, .30, 1.00), hand_r=(.12, -.30, 1.00), elbow_l=(-1, .6, 0), elbow_r=(-1, -.6, 0), twist_l=60, twist_r=-60, wrist_l=UP_L, wrist_r=UP_R, foot_l=(.28, .15, .077), foot_r=(-.28, -.16, .09))
    b = V(a, hips=(.12, 0, -.20), hips_r=(0, 6, 0), spine=(0, 6, 0), head=(0, -10, 0), hand_l=(.66, .24, 1.36), hand_r=(.66, -.24, 1.36), elbow_l=(0, 1, -.6), elbow_r=(0, -1, -.6), twist_l=95, twist_r=-95, wrist_l=(0, 0, -74), wrist_r=(0, 0, 74), clav_l=(12, 2), clav_r=(12, 2))
    add("M_Skill2", seq((0, F, "s"), (.24, a, "s"), (.34, b, "in"), (.60, V(b, hand_l=(.65, .28, 1.37), hand_r=(.65, -.28, 1.37)), "lin"), (.92, F, "s")), "open", combo=(.64, .92), iframe=(.20, .44), events=[(.34, "Release")])
    a = V(F, hips=(0, 0, -.22), hips_r=(0, 14, 0), spine=(0, 26, 0), head=(0, 4, 0), hand_l=(.18, .34, .74), hand_r=(.18, -.34, .74), elbow_l=(-.8, 1, 0), elbow_r=(-.8, -1, 0), twist_l=90, twist_r=-90, wrist_l=UP_L, wrist_r=UP_R, foot_l=(.04, .20, .077), foot_r=(-.04, -.20, .077), footr_l=(12, 0, 0), footr_r=(-12, 0, 0), knee_l=(1, .4, 0), knee_r=(1, -.4, 0))
    b = V(a, hips=(0, 0, .0), hips_r=(0, -6, 0), spine=(0, -14, 0), head=(0, -22, 0), hand_l=(.10, .24, 1.80), hand_r=(.10, -.24, 1.80), elbow_l=(.2, 1, -.1), elbow_r=(.2, -1, -.1), foot_l=(.04, .16, .13), foot_r=(-.04, -.16, .13), footr_l=(12, 26, 0), footr_r=(-12, 26, 0))
    c = V(b, hips=(.04, 0, -.26), hips_r=(0, 14, 0), spine=(0, 20, 0), head=(0, -24, 0), hand_l=(.48, .32, .92), hand_r=(.48, -.32, .92), elbow_l=(-.4, 1, .1), elbow_r=(-.4, -1, .1), foot_l=(.06, .20, .077), foot_r=(-.06, -.20, .077), footr_l=(12, 0, 0), footr_r=(-12, 0, 0))
    add("M_Ult", seq((0, F, "s"), (.26, a, "s"), (.66, b, "s"), (.82, V(b, hand_l=(.06, .27, 1.82), hand_r=(.06, -.27, 1.82)), "lin"), (.92, c, "in"), (1.25, c, "lin"), (1.6, F, "s")), "open", iframe=(0, 1.3), events=[(.28, "Charge"), (.92, "Release")])

    # ============================================================ โดนตี / ล้ม / Recoil เกินขีด
    h = V(FP, hips=(-.12, 0, -.12), hips_r=(-12, -16, 6), spine=(18, -20, 6), head=(-16, -20, 8), hand_l=(.26, .34, 1.16), hand_r=(.08, -.40, 1.10), foot_r=(-.38, -.16, .077))
    add("HitF", seq((0, FP, "s"), (.06, h, "out"), (.14, V(h, hips=(-.13, 0, -.14)), "lin"), (.42, FP, "s")), "fist")
    hb = V(FP, hips=(.14, 0, -.18), hips_r=(-24, 26, -4), spine=(-6, 4, -4), head=(20, -30, 0), hand_l=(.26, .38, 1.16), hand_r=(.16, -.40, 1.12), foot_l=(.36, .14, .077), elbow_l=(-1, .4, .2), elbow_r=(-1, -.4, .2))
    add("HitB", seq((0, FP, "s"), (.06, hb, "out"), (.14, hb, "lin"), (.42, FP, "s")), "fist")
    kk = V(STAND, hips=(-.16, 0, -.40), hips_r=(0, -34, 0), spine=(0, -8, 0), head=(0, 16, 0), hand_l=(.10, .50, 1.02), hand_r=(.06, -.52, 1.06), foot_l=(.38, .16, .22), foot_r=(.28, -.18, .12), footr_l=(0, -30, 0), footr_r=(0, -16, 0), elbow_l=(-.5, .5, -1), elbow_r=(-.5, -.5, -1))
    lie = V(kk, hips=(-.40, 0, -.745), hips_r=(0, -86, 0), spine=(0, -3, 0), head=(6, 3, 10), hand_l=(-.70, .54, .09), hand_r=(-.52, -.50, .09), elbow_l=(0, .5, 1), elbow_r=(0, -.5, 1), foot_l=(.38, .15, .09), foot_r=(.22, -.22, .077), footr_l=(18, -60, 0), footr_r=(-20, -14, 0), knee_l=(.4, .2, 1), knee_r=(.4, -.3, 1))
    bounce = V(lie, hips=(-.38, 0, -.70), hips_r=(0, -80, 0), hand_l=(-.64, .52, .22), hand_r=(-.48, -.50, .22))
    add("Knockdown", seq((0, h, "s"), (.22, kk, "lin"), (.40, lie, "in"), (.50, bounce, "out"), (.60, lie, "in"), (.9, lie, "lin")), "open")
    sit = V(kk, hips=(-.30, 0, -.66), hips_r=(0, -34, 0), spine=(0, 40, 0), head=(0, 8, 0), hand_l=(-.56, .30, .10), hand_r=(-.50, -.32, .10), elbow_l=(-1, .3, 0), elbow_r=(-1, -.3, 0), foot_l=(.22, .16, .077), foot_r=(.12, -.18, .077), footr_l=(6, 0, 0), footr_r=(-6, 0, 0))
    squat = V(kk, hips=(-.02, 0, -.46), hips_r=(0, 24, 0), spine=(0, 34, 0), head=(0, -24, 0), hand_l=(.30, .24, .50), hand_r=(.24, -.20, .30), elbow_l=(-.4, 1, 0), elbow_r=(-.4, -1, 0), foot_l=(.20, .15, .077), foot_r=(-.16, -.16, .12), footr_l=(6, 0, 0), footr_r=(-14, 30, 0))
    add("GetUp", seq((0, lie, "s"), (.26, sit, "s"), (.52, squat, "s"), (.85, FP, "s")), "fist", iframe=(0, .8))
    add("KO", seq((0, h, "s"), (.26, kk, "lin"), (.50, lie, "in"), (.60, bounce, "out"), (.72, lie, "in"), (1.6, V(lie, head=(14, 3, 14)), "s")), "open")
    # ปลอกข้อมือช็อต: กำข้อมือ ทรุดเข่า
    ov = V(STAND, hips=(-.06, 0, -.40), hips_r=(6, 18, 0), spine=(-6, 34, 0), head=(4, 12, 6), hand_l=(.26, -.03, .94), hand_r=(.29, .02, .90), elbow_l=(-.3, 1, -.4), elbow_r=(-.3, -1, -.4), twist_l=40, twist_r=-50, foot_l=(.22, .13, .077), foot_r=(-.32, -.12, .13), footr_r=(0, 48, 0))
    zz = [(.18 + .07 * i, V(ov, hips=(-.06 + .012 * (-1) ** i, .010 * (-1) ** (i // 2), -.40), head=(4 + 5 * (-1) ** i, 12, 6), hand_l=(.26, -.03 + .012 * (-1) ** i, .94)), "lin") for i in range(9)]
    add("Overload", seq((0, FP, "s"), (.14, V(ov, spine=(-6, -14, 0), hips=(-.04, 0, -.10), head=(0, -20, 0)), "out"), *zz, (1.5, ov, "s"), (1.9, FP, "s")), "fist")
    def ex(ph):
        b = math.sin(2 * math.pi * ph)
        return V(STAND, hips=(-.02, 0, -.18 + .008 * b), hips_r=(0, 20, 0), spine=(0, 35 - 4 * b, 0), head=(0, 10 - 6 * b, 0), hand_l=(.24, .13, .56), hand_r=(.22, -.13, .56), elbow_l=(-.2, 1, .2), elbow_r=(-.2, -1, .2), foot_l=(.02, .17, .077), foot_r=(-.04, -.17, .077), clav_l=(0, 3 * b), clav_r=(0, 3 * b))
    add("Exhausted", cyc(1.0, ex), "open", True)

    # ============================================================ ช่วยเหลือ / พูด / ฉลอง
    n1 = V(STAND, hips=(-.06, 0, -.46), hips_r=(0, 16, 0), spine=(0, 28, 0), head=(0, -4, 0), hand_l=(.42, .14, .62), hand_r=(.42, -.14, .60), elbow_l=(-.3, 1, -.4), elbow_r=(-.3, -1, -.4), foot_l=(.24, .13, .077), foot_r=(-.34, -.12, .13), footr_r=(0, 50, 0), twist_l=50, twist_r=-50)
    n2 = V(n1, hand_l=(.48, .08, .54), hand_r=(.36, -.12, .70), spine=(4, 32, 0), twist_l=70)
    n3 = V(n1, hand_l=(.36, .14, .70), hand_r=(.48, -.06, .54), spine=(-4, 32, 0), twist_r=-70)
    add("Rescue", seq((0, n1, "s"), (.3, n2, "s"), (.65, n3, "s"), (1.0, n1, "s")), "open", True)
    t1 = V(STAND, spine=(-3, 1, 0), head=(3, -1, 3), hand_r=(.30, -.20, 1.12), elbow_r=(-.6, -.6, -1), twist_r=-40)
    t2 = V(t1, hand_r=(.33, -.30, 1.05), head=(-3, 4, -3), twist_r=-130, hips=(0, -.01, -.015))
    t3 = V(t1, hand_r=(.20, -.18, 1.02), hand_l=(.30, .22, 1.08), elbow_l=(-.6, .6, -1), twist_l=120, head=(0, 5, 0), spine=(3, 3, 0))
    add("Talk", seq((0, t1, "s"), (.55, t2, "s"), (1.0, t1, "s"), (1.6, t3, "s"), (2.1, V(t3, hand_l=(.32, .27, 1.04), head=(3, -2, 2)), "s"), (2.7, t1, "s")), "open", True)
    pt = V(STAND, hips=(.02, 0, -.02), hips_r=(10, 0, 0), spine=(14, 2, 0), head=(-20, -2, 0), hand_r=(.60, -.16, 1.36), elbow_r=(-.1, -.8, -.8), twist_r=-80, foot_l=(.10, .10, .077), foot_r=(-.10, -.11, .077))
    add("Point", seq((0, STAND, "s"), (.25, pt, "back"), (1.1, V(pt, head=(-16, 2, 0)), "s"), (1.6, STAND, "s")), "open")
    w0 = V(STAND, hips=(0, 0, -.10), spine=(-8, 10, 0), head=(4, 6, 0), hand_r=(.24, -.16, 1.12), elbow_r=(-.6, -.8, -.6), hand_l=(.10, .24, .92), elbow_l=(-.9, .6, 0))
    w1 = V(STAND, hips=(0, 0, .0), spine=(8, -9, 0), head=(-6, -8, 0), hand_r=(.10, -.25, 1.82), elbow_r=(.1, -1, .1), hand_l=(.10, .22, 1.02), elbow_l=(-1, .7, -.2), foot_l=(.06, .15, .077), foot_r=(-.08, -.15, .077), footr_l=(12, 0, 0), footr_r=(-16, 0, 0))
    add("P_Victory", seq((0, STAND, "s"), (.28, w0, "s"), (.46, w1, "in"), (.60, V(w1, hand_r=(.09, -.26, 1.78)), "s"), (2.6, V(w1, hand_r=(.09, -.25, 1.80), head=(-3, -5, 0)), "s")), "fist")
    v1 = V(STAND, hips=(0, -.03, -.02), hips_r=(12, 0, 3), spine=(6, -3, -5), head=(-14, 0, 8), hand_l=(.22, .30, 1.52), elbow_l=(-.3, .8, -1), twist_l=150, hand_r=(-.10, -.16, .97), elbow_r=(-.7, -1, 0), foot_l=(.10, .12, .077), foot_r=(-.04, -.10, .077), footr_l=(20, 0, 0))
    v2 = V(v1, hand_l=(.24, .36, 1.52), head=(-12, 0, 11), twist_l=135)
    add("M_Victory", seq((0, STAND, "s"), (.40, v1, "back"), (.70, v2, "s"), (1.0, v1, "s"), (1.3, v2, "s"), (1.6, v1, "s"), (2.6, V(v1, head=(-10, 2, 6)), "s")), "open")

    # ============================================================ หุ่น Sentinel / KERBEROS — เทเลกราฟช้า อ่านทางได้
    R = V(FP, hips=(0, 0, -.16), hips_r=(-14, 10, 0), spine=(0, 14, 0), head=(12, -16, 0), hand_l=(.24, .40, 1.02), hand_r=(.16, -.42, 1.00), elbow_l=(-1, .7, -.2), elbow_r=(-1, -.7, -.2), foot_l=(.16, .20, .077), foot_r=(-.20, -.21, .077), footr_l=(8, 0, 0), footr_r=(-22, 0, 0), twist_l=30, twist_r=-30, knee_l=(1, .3, 0), knee_r=(1, -.5, 0))
    def rid(ph):
        b = math.sin(2 * math.pi * ph); return V(R, hips=(0, .01 * b, -.16), spine=(3 * b, 14, 0), head=(12 - 14 * math.sin(2 * math.pi * ph), -16, 0))
    add("R_Idle", cyc(2.0, rid), "fist", True)
    add("R_Walk", loco(.9, .56, .24, -.28, .09, 26, 10, lambda ph, s: V(R, hand_l=(.24 - .10 * s, .40, 1.02), hand_r=(.20 + .10 * s, -.42, 1.0)), width=.17, bobz=.02, hipd=-.02, yawamt=10, sway=.03), "fist", True)
    a = V(R, hips=(-.06, 0, -.16), hips_r=(-58, 4, 0), spine=(-34, 6, 0), head=(80, -8, 0), hand_r=(-.34, -.56, 1.34), elbow_r=(-1, -.2, .2), hand_l=(.36, .22, 1.10))
    b = V(R, hips=(.14, 0, -.20), hips_r=(40, 10, 0), spine=(38, 12, 0), head=(-66, -14, 0), hand_r=(.64, .40, 1.10), elbow_r=(0, -1, .2), hand_l=(-.10, .46, 1.06), foot_l=(.32, .20, .077), foot_r=(-.26, -.20, .13), footr_r=(0, 38, 0), twist_r=-80)
    m = V(b, hips_r=(-6, 8, 0), spine=(2, 10, 0), head=(6, -10, 0), hand_r=(.66, -.44, 1.24), elbow_r=(-.4, -1, .2))
    add("R_Swing", seq((0, R, "s"), (.48, a, "s"), (.62, V(a, hips_r=(-62, 4, 0)), "lin"), (.70, m, "lin"), (.78, b, "lin"), (.98, b, "lin"), (1.40, R, "s")), "fist", hit=(.66, .82, "hand_r", 60), combo=(1.1, 1.4), move=dict(start=.58, end=.76, speed=520), events=[(.10, "Telegraph")])
    a = V(R, hips=(-.06, 0, -.06), hips_r=(0, -12, 0), spine=(0, -20, 0), head=(0, 18, 0), hand_l=(-.06, .20, 1.82), hand_r=(-.06, -.20, 1.82), elbow_l=(.1, 1, .3), elbow_r=(.1, -1, .3))
    b = V(R, hips=(.10, 0, -.42), hips_r=(0, 36, 0), spine=(0, 42, 0), head=(0, -50, 0), hand_l=(.56, .12, .18), hand_r=(.56, -.12, .18), elbow_l=(-.2, 1, .4), elbow_r=(-.2, -1, .4), foot_l=(.26, .24, .077), foot_r=(-.24, -.24, .12), footr_r=(-14, 34, 0))
    add("R_Smash", seq((0, R, "s"), (.60, a, "s"), (.78, V(a, hips=(-.07, 0, -.05)), "lin"), (.90, b, "in"), (1.30, b, "lin"), (1.80, R, "s")), "fist", hit=(.84, .96, "hand_r", 85), combo=(1.5, 1.8), knock=1, events=[(.10, "Telegraph"), (.90, "Slam")])
    a = V(R, hips=(-.12, 0, -.32), hips_r=(-20, 26, 0), spine=(0, 26, 0), head=(16, -40, 0), hand_l=(-.10, .44, .80), hand_r=(-.14, -.44, .80), foot_r=(-.44, -.20, .13), footr_r=(-20, 40, 0))
    b = V(a, hips=(.24, 0, -.34), hips_r=(-40, 30, 6), spine=(-10, 20, 8), head=(46, -40, 0), hand_l=(.34, .30, .96), hand_r=(-.30, -.40, .92), foot_l=(.50, .16, .077), foot_r=(-.50, -.16, .20), footr_r=(-20, 60, 0))
    add("R_Charge", seq((0, R, "s"), (.55, a, "s"), (.75, V(a, hips=(-.14, 0, -.34)), "lin"), (.86, b, "in"), (1.35, b, "lin"), (1.8, R, "s")), "fist", hit=(.82, 1.34, "spine_02", 90), combo=(1.5, 1.8), move=dict(start=.80, end=1.32, speed=1500), knock=1, events=[(.10, "Telegraph")])
    ro = V(R, hips=(0, 0, -.12), hips_r=(0, -10, 0), spine=(0, -22, 0), head=(0, -14, 0), hand_l=(.02, .58, 1.20), hand_r=(.02, -.58, 1.20), elbow_l=(-.6, .4, -1), elbow_r=(-.6, -.4, -1))
    add("R_Roar", seq((0, R, "s"), (.35, V(R, hips=(0, 0, -.32), spine=(0, 34, 0), hips_r=(0, 20, 0)), "s"), (.55, ro, "in"), *[(.62 + .07 * i, V(ro, head=(6 * (-1) ** i, -14, 0), hand_l=(.02, .58, 1.20 + .012 * (-1) ** i)), "lin") for i in range(10)], (1.7, R, "s")), "fist", iframe=(0, 1.7), events=[(.55, "Roar")])
    return lib
