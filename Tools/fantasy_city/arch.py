"""ชิ้นส่วนสถาปัตยกรรม: หลังคา หน้าต่าง โครงไม้ พื้น บันได บ้านสี่เหลี่ยม หอกลม"""
import math
from kit import Kit, D2R, lin
from mathutils import Vector

FLOOR = .2        # ระดับพื้นชั้นล่างเหนือดิน
STEP = .2         # ลูกตั้งบันได (ต่ำกว่า MaxStepHeight 45 ซม. ของ Unreal)
SHUT = ["#3f6f7a", "#7a3a34", "#4c6b3c", "#6a5580", "#a8742e", "#35507c"]
FLOWERS = ["#f2a0b8", "#f6d465", "#e8604c", "#c9a0f0", "#ffffff", "#f58f3a"]


def roof_fn(W, H, flare):
    def f(x):
        u = 1 - abs(x) / (W / 2); return H * ((1 - flare) * u + (flare * u * u if u > 0 else 0))
    return f


def roof(k, W, L, z, H, mat="RoofTile", tint=None, eave=.65, gab=.55, flare=.28, trim="#8a6a4a", under="Planks", snow=False, rot=False, finial=True, barge=True, segs=3):
    """หลังคาจั่ว สันตามแกน y (rot=True: สันตามแกน x) กระเบื้องซ้อนเป็นแถวจริง"""
    with k.at(0, 0, z, 90 if rot else 0):
        f = roof_fn(W, H, flare); X = W / 2 + eave; Y = L / 2 + gab; ln = math.hypot(X, H + eave * .5); n = max(3, round(ln / .6)); xs = [X * (1 - i / n) for i in range(n + 1)]; r = k.r
        for s in (-1, 1):
            pr = None
            for i in range(n):
                a, b = xs[i], xs[i + 1]; c = k.col(tint, .09); w = [r.uniform(-.012, .018) for _ in range(segs + 1)]
                for j in range(segs):
                    y0, y1 = -Y + 2 * Y * j / segs, -Y + 2 * Y * (j + 1) / segs; P = [(s * a, y0, f(a) + .17 + w[j]), (s * a, y1, f(a) + .17 + w[j + 1]), (s * b, y1, f(b) + .115), (s * b, y0, f(b) + .115)]; u0, u1 = y0 * s, y1 * s
                    k.face(P, mat, c=c, uv=[(u0, i * .6), (u1, i * .6), (u1, i * .6 + .6), (u0, i * .6 + .6)], n=(s * .5, 0, 1))
                    dk = tuple(v * .6 for v in c); k.face([P[0], P[1], (s * a, y1, f(a) + .03), (s * a, y0, f(a) + .03)], mat, c=dk, n=(s, 0, 0))
            m = 5; q = [X * (1 - i / m) for i in range(m + 1)]
            for i in range(m): k.face([(s * q[i], -Y, f(q[i])), (s * q[i], Y, f(q[i])), (s * q[i + 1], Y, f(q[i + 1])), (s * q[i + 1], -Y, f(q[i + 1]))], under, tint="#b89a7c", n=(-s * .3, 0, -1), u=(0, 1, 0))
            if barge:
                for y in (-Y, Y):
                    for i in range(m): a, b = q[i], q[i + 1]; k.beam((s * a, y, f(a) + .05), (s * (b - (.03 if i < m - 1 else 0)), y, f(b) + .05), .1, .3, "Timber", trim)
        k.beam((0, -Y - .04, f(0) + .2), (0, Y + .04, f(0) + .2), .3, .16, mat if mat != "Thatch" else "Thatch", tint); k.beam((0, -Y - .02, f(0) + .3), (0, Y + .02, f(0) + .3), .14, .1, mat, tint)
        if finial:
            for y in (-Y, Y): k.beam((0, y, f(0) - .35), (0, y, f(0) + .75), .12, .12, "Timber", trim); k.ball((0, y, f(0) + .82), .1, "Timber", trim, n=6, rings=4)
        if snow:
            nj = max(6, round(2 * Y / .8))
            for s in (-1, 1):
                edge = [r.uniform(.0, .16) for _ in range(nj + 1)]
                def pt(u, v, s=s, e=edge):
                    j = min(nj, round(u * nj)); x = (X + .1) * (1 - (e[j] + (1 - e[j]) * v)); g = .30 if 0 < v else .1; return (s * x, -Y - .05 + u * (2 * Y + .1), f(x) + .12 + g * (1 if v < 1 else 1.1) + .05 * math.sin(u * 23 + v * 7))
                fn = pt if s > 0 else (lambda u, v: pt(1 - u, v)); k.cloth(fn, nj, 5, "Snow", uv=lambda u, v: (u * 2 * Y / 6, v * ln / 6))
                for y, sg in ((-Y - .05, -1), (Y + .05, 1)):
                    for v in range(4):
                        a, b = v / 4, (v + 1) / 4; u = 0 if y < 0 else 1; A, B = pt(u, a), pt(u, b); k.face([A, B, (B[0], y, f(B[0]) + .1), (A[0], y, f(A[0]) + .1)], "Snow", n=(0, sg, 0))
    return f


def gable(k, W, H, flare, t, mat, tint, mi="Plaster", ti=None, frame=None, window=True):
    """หน้าจั่ว (facade space: กลางหน้าจั่วที่ x=0 ฐานที่ z=0)"""
    f = roof_fn(W, H, flare); xs = [-W / 2 + W * i / 8 for i in range(9)]; pts = [(x, f(x)) for x in xs]
    for y, n, m, c in ((0, -1, mat, tint), (t, 1, mi, ti)):
        cc = k.col(c, .02)
        for i in range(8): a, b = pts[i], pts[i + 1]; k.face([(a[0], y, 0), (b[0], y, 0), (b[0], y, b[1]), (a[0], y, a[1])], m, c=cc, n=(0, n, 0))
    if frame:
        k.beam((-W / 2, -.04, .12), (W / 2, -.04, .12), .12, .24, "Timber", frame); k.beam((0, -.035, .2), (0, -.035, H * .97), .1, .2, "Timber", frame); zc = H * .48; x = next((x for x in [W / 2 * (1 - i / 40) for i in range(41)] if f(x) > zc), 0); k.beam((-x, -.03, zc), (x, -.03, zc), .1, .18, "Timber", frame)
        for s in (-1, 1): k.beam((s * W * .3, -.03, .2), (s * W * .3, -.03, f(W * .3) - .05), .09, .16, "Timber", frame); k.beam((s * W * .29, -.028, .25), (s * .1, -.028, zc - .08), .08, .14, "Timber", frame)
    if window and H > 2:
        z = H * (.24 if frame else .3); s = .42; x0 = .55 if frame else 0
        for x in ((-x0, x0) if x0 else (0,)): k.box((x, -.06, z + s), (s * 1.5 + .16, .1, s * 2 + .16), "Timber", tint=frame or "#8a6a4a"); k.box((x, -.1, z + s), (s * 1.5, .06, s * 2), "GlassLit", jit=0)


def window(k, x0, x1, z0, z1, t, arch=None, shut=None, flower=False, open=False, glass="GlassLit", frame="#8d6b48", sill=True, mull=2):
    cx, w, h = (x0 + x1) / 2, x1 - x0, z1 - z0; y = t * .45; fr = .085
    if arch:
        spring = z1 - (w / 2 if arch == "round" else w * .8); A = Kit.arc_pts(x0, x1, spring, z1, arch); poly = [(x0, z0), (x1, z0)] + [(p[0], p[1]) for p in A[::-1]]
        for yy, n in ((y - .02, -1), (y + .02, 1)): k.face([(p[0], yy, p[1]) for p in poly], glass, n=(0, n, 0), c=k.col(None, 0))
        for i in range(mull - 1 or 1): x = x0 + w * (i + 1) / max(mull, 2); k.box((x, y, (z0 + z1) / 2), (.07, .1, h * .97), "Timber", tint=frame)
        k.box((cx, y, spring), (w, .09, .07), "Timber", tint=frame)
    else:
        for x in (x0 + fr / 2, x1 - fr / 2): k.box((x, y, (z0 + z1) / 2), (fr, .13, h), "Timber", tint=frame)
        for z in (z0 + fr / 2, z1 - fr / 2): k.box((cx, y, z), (w, .13, fr), "Timber", tint=frame)
        if open:
            for s, x in ((1, x0 + fr), (-1, x1 - fr)):
                with k.at(x, y - .03, z0 + fr, yaw=-s * 104 if s > 0 else 104):
                    W = (w / 2 - fr) * s; H = h - 2 * fr
                    for a in (.03, .97): k.box((W * a, 0, H / 2), (.05, .05, H), "Timber", tint=frame)
                    for a in (.03, .5, .97): k.box((W / 2, 0, H * a), (abs(W), .045, .05), "Timber", tint=frame)
                    for n in (-1, 1): k.face([(0, n * .008, 0), (W, n * .008, 0), (W, n * .008, H), (0, n * .008, H)], glass, n=(0, n, 0), c=(1, 1, 1))
        else:
            for n in (-1, 1): k.face([(x0, y + n * .015, z0), (x1, y + n * .015, z0), (x1, y + n * .015, z1), (x0, y + n * .015, z1)], glass, n=(0, n, 0), c=(1, 1, 1), off=(k.r.random(), 0))
            for i in range(1, mull): k.box((x0 + w * i / mull, y, (z0 + z1) / 2), (.06, .1, h), "Timber", tint=frame)
            if h > 1: k.box((cx, y, z0 + h * .62), (w, .09, .055), "Timber", tint=frame)
    if sill: k.box((cx, -.07, z0 - .05), (w + .3, .26, .1), "Timber", tint=frame, bev=.015); k.box((cx, t + .03, z0 - .03), (w + .2, .2, .06), "Planks")
    if shut and not arch:
        for s in (-1, 1):
            sw = w / 2 * .96; x = cx + s * (w / 2 + sw / 2 + .05)
            for i in range(3): k.box((x - sw / 2 + sw * (i + .5) / 3, -.045, (z0 + z1) / 2), (sw / 3 - .012, .045, h), "PlanksGrey", tint=shut, grain="z")
            for z in (z0 + h * .18, z0 + h * .82): k.box((x, -.08, z), (sw * .94, .03, .09), "PlanksGrey", tint=shut)
    if flower:
        k.box((cx, -.26, z0 - .1), (w * .96, .26, .22), "Planks", tint="#b0784c", bev=.015); c = k.r.choice(FLOWERS)
        for i in range(max(2, int(w / .3))): k.tuft(x0 + w * (i + .5) / max(2, int(w / .3)) + k.r.uniform(-.04, .04), -.26, z0 - .04, .5, .42, 3, c, 2)
        for i in range(2): k.tuft(x0 + w * (.25 + .5 * i), -.36, z0 - .45, .45, .42, 0, "#5f9440", 1)


def framing(k, L, z0, z1, ops, tint="#8a6344", w=.2, brace=True, mid=True):
    """โครงไม้ทับหน้าผนังปูน หลบช่องเปิด"""
    y = -.035; H = z1 - z0; k.beam((-.02, y, z0 + .1), (L + .02, y, z0 + .1), .13, .2, "Timber", tint); k.beam((-.02, y, z1 - .1), (L + .02, y, z1 - .1), .13, .2, "Timber", tint)
    cut = sorted((o[0], o[1]) for o in ops); free = []; x = 0
    for a, b in cut: free.append((x, a)); x = b
    free.append((x, L))
    for a, b in free:
        g = b - a
        if g < .22: k.beam(((a + b) / 2, y, z0 + .2), ((a + b) / 2, y, z1 - .2), .12, max(.1, g * .8), "Timber", tint); continue
        xs = [a + w / 2, b - w / 2] if g > w * 2 else [(a + b) / 2]
        n = int(g / 1.5); xs = xs[:1] + [a + g * (i + 1) / (n + 1) for i in range(n)] + xs[1:]
        for x in xs: k.beam((x, y, z0 + .2), (x, y, z1 - .2), .12, w, "Timber", tint)
        for p, q in zip(xs, xs[1:]):
            if q - p < .55: continue
            zm = z0 + H * .45; l, r = p + w / 2, q - w / 2
            if mid: k.beam((l, y + .01, zm), (r, y + .01, zm), .1, w * .8, "Timber", tint)
            if brace:
                c = k.r.random(); lo, hi = z0 + .2, zm - w * .4
                if c < .3: k.beam((l, y + .012, lo + .05), (r, y + .012, hi - .05), .09, w * .7, "Timber", tint)
                elif c < .6: k.beam((l, y + .012, hi - .05), (r, y + .012, lo + .05), .09, w * .7, "Timber", tint)
                elif c < .8: k.beam((l, y + .012, lo + .05), (r, y + .012, hi - .05), .09, w * .7, "Timber", tint); k.beam((l, y + .014, hi - .05), (r, y + .014, lo + .05), .09, w * .7, "Timber", tint)
    for o in ops:
        x = (o[0] + o[1]) / 2
        if o[2] > z0 + .5: k.beam((o[0], y, o[2] - .12), (o[1], y, o[2] - .12), .12, .16, "Timber", tint); k.beam((x, y + .01, z0 + .2), (x, y + .01, o[2] - .2), .1, w * .8, "Timber", tint)
        if o[3] < z1 - .3 and not (len(o) > 4 and o[4]): k.beam((o[0], y, o[3] + .09), (o[1], y, o[3] + .09), .12, .18, "Timber", tint)


def slab(k, x0, x1, y0, y1, z, hole=None, top="Planks", bot="Planks", th=.26, tint=None, tb="#a58a6e", u=(1, 0, 0)):
    R = [(x0, x1, y0, y1)]
    if hole:
        a, b, c, d = hole; R = [r for r in ((x0, x1, y0, c), (x0, x1, d, y1), (x0, a, c, d), (b, x1, c, d)) if r[1] - r[0] > .02 and r[3] - r[2] > .02]
    for a, b, c, d in R: k.face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], top, tint=tint, n=(0, 0, 1), u=u); k.face([(a, c, z - th), (b, c, z - th), (b, d, z - th), (a, d, z - th)], bot, tint=tb, n=(0, 0, -1), u=u)
    if hole:
        a, b, c, d = hole
        for p, q, n in (((a, c), (a, d), (1, 0, 0)), ((b, c), (b, d), (-1, 0, 0)), ((a, c), (b, c), (0, 1, 0)), ((a, d), (b, d), (0, -1, 0))): k.face([(*p, z - th), (*q, z - th), (*q, z), (*p, z)], "Timber", n=n)


def railing(k, pts, h=1.0, tint="#8a6344", gap=.5, mat="Timber"):
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); L = (b - a).length; n = max(1, round(L / gap)); up = Vector((0, 0, h)); k.beam(a + up, b + up, .1, .08, mat, tint); k.beam(a + up * .15, b + up * .15, .06, .06, mat, tint)
        for i in range(n + 1): p = a + (b - a) * i / n; w = .11 if i in (0, n) else .05; k.beam(p, p + up * (1.06 if i in (0, n) else .97), w, w, mat, tint)


def stairs(k, x0, x1, y0, z0, fh, mat="Planks", run=.27, solid=False, rail="L", tint=None):
    """บันไดตรงขึ้นไปทาง +y คืนค่า y ปลายบันได"""
    n = round(fh / STEP); h = fh / n; cx, w = (x0 + x1) / 2, x1 - x0
    for i in range(n):
        y = y0 + i * run; z = z0 + (i + 1) * h; k.box((cx, y + run / 2 + .01, z - .03), (w, run + .05, .06), mat, tint=tint); k.face([(x0, y + .03, z - h), (x1, y + .03, z - h), (x1, y + .03, z - .05), (x0, y + .03, z - .05)], mat, tint=tint or "#a08468", n=(0, -1, 0), u=(1, 0, 0))
    L = n * run
    for x in (x0 + .03, x1 - .03): k.beam((x, y0 + .05, z0 - .02), (x, y0 + L + .05, z0 + fh - .1), .07, .34, "Timber")
    k.face([(x0, y0 + .1, z0), (x1, y0 + .1, z0), (x1, y0 + L, z0 + fh - .26), (x0, y0 + L, z0 + fh - .26)], mat, tint="#8a7058", n=(0, 1, -1), u=(1, 0, 0))
    if rail:
        x = x0 if rail == "L" else x1
        for i in range(0, n + 1, 3): yy = y0 + i * run; zz = z0 + i * h; k.beam((x, yy, zz), (x, yy, zz + 1.0), .06, .06, "Timber")
        k.beam((x, y0, z0 + .98), (x, y0 + L, z0 + fh + .98), .09, .08, "Timber")
    return y0 + L


def chimney(k, x, y, z0, z1, mat="Brick", w=.95, d=.75, tint=None):
    k.box((x, y, (z0 + z1) / 2), (w, d, z1 - z0), mat, tint=tint, skip="B"); k.box((x, y, z1 + .06), (w + .22, d + .22, .2), mat, tint=tint, bev=.03); k.box((x, y, z1 - .35), (w + .12, d + .12, .12), mat, tint=tint)
    for s in (-1, 1): k.lathe([(.15, 0), (.13, .32), (.17, .36), (.17, .42), (.1, .42)], "Brick", 8, (x + s * .24, y, z1 + .15), cap=False)
    k.puff(x, y, z1 + .6)


def hearth(k, x, y, z, yaw, ceil, mat="Fieldstone", w=1.9):
    """เตาผิง ด้านหลังชิดผนัง หันหน้าไปทาง -y ของ yaw"""
    with k.at(x, y, z, yaw):
        for s in (-1, 1): k.box((s * (w / 2 - .2), -.3, .65), (.4, .6, 1.3), mat, bev=.03)
        k.box((0, -.06, .65), (w - .8, .12, 1.3), mat, tint="#4a423c"); k.box((0, -.38, 1.38), (w + .24, .8, .18), "Timber", bev=.03); k.box((0, -.24, (1.47 + ceil) / 2), (w * .78, .48, ceil - 1.47), mat, taper=.9); k.box((0, -.42, .04), (w + .1, 1.0, .08), mat, bev=.02)
        k.prop("Fire", 0, -.3, .08); k.light(0, -.6, .7, 1.2, "#ffb878"); k.prop("Candle", -.6, -.4, 1.47); k.prop("Mug", .5, -.42, 1.47, 30); k.prop("Plate", .15, -.42, 1.47)


def front_steps(k, x, y, w, z=FLOOR, mat="Flagstone"):
    n = max(1, math.ceil(z / .2 - 1e-6))
    for i in range(n): k.box((x, y - .25 - .35 * i, (z - i * .2) / 2 - .3), (w + .3 * i, .5 + .05, z - i * .2 + .6 - .02), mat, bev=.03)


def doorway(k, cx, w, h, t, kind, arch=None, z=FLOOR, stone=None, frame="#7a5638", double=False, inward=True, open=105):
    """กรอบประตู + จุดติดบานพับ (facade space)"""
    a, b = cx - w / 2, cx + w / 2
    if stone: k.arch_trim(a, b, z, z + h, arch, stone)
    else:
        for x in (a - .09, b + .09): k.box((x, -.03, z + h / 2 + .05), (.2, .18, h + .1), "Timber", tint=frame, bev=.02)
        k.box(((a + b) / 2, -.05, z + h + .12), (w + .6, .24, .26), "Timber", tint=frame, bev=.03)
    k.box((cx, t / 2, z - .02), (w, t + .08, .06), "Flagstone" if stone else "Planks")
    if kind:
        y = t - .05
        k.door(kind, a + .01, y, z + .01, 0, open)
        if double: k.door(kind, b - .01, y, z + .01, 180, open, flip=True)


def against(k, room, side, s, name, depth=0, z=0, scale=1, yaw=0):
    """วางของชิดผนัง side ของห้อง (x0,x1,y0,y1,z); s = 0..1 ตามผนัง"""
    x0, x1, y0, y1, zz = room
    p = {"N": (x0 + (x1 - x0) * s, y1 - depth, 0), "S": (x0 + (x1 - x0) * s, y0 + depth, 180), "E": (x1 - depth, y0 + (y1 - y0) * s, -90), "W": (x0 + depth, y0 + (y1 - y0) * s, 90)}[side]; k.prop(name, p[0], p[1], zz + z, p[2] + yaw, scale)


# =========================================================================== บ้านสี่เหลี่ยมอเนกประสงค์
def house(name, seed, W=7.5, D=8.5, floors=2, fh=3.2, t=.3, g=("Fieldstone", None), u=("Plaster", "#f2e2c4"), frame="#8a6344", roofing=("RoofTile", "#c8664a"), H=None, side=False, jetty=.35, rooms=None, sign=None, shop=False,
          arch=None, flat=False, snow=False, dormers=0, balcony=False, shut=True, door="DoorWood", chim=True, flare=.28, inner="#efe3cc", trim=None, glass="GlassLit", stone=None, awning=None, eave=.65, porch=False, plinth="Fieldstone", base=0.0):
    """หน้าบ้าน = -y ; บันไดในบ้านชิดผนังขวา (+x) เตาผิงชิดผนังซ้าย ; side=True สันหลังคาขนานถนน"""
    k = Kit(name, seed); r = k.r; z0 = FLOOR + base; sc = r.choice(SHUT) if shut else None; opend = floors == 1 and not flat; trim = trim or frame or "#8a6344"
    k.box((0, 0, (z0 - 1.4) / 2), (W + .24, D + .24, z0 + 1.4 - .04), plinth, skip="B", bev=.05); k.face([(-W / 2 + t, -D / 2 + t, z0), (W / 2 - t, -D / 2 + t, z0), (W / 2 - t, D / 2 - t, z0), (-W / 2 + t, D / 2 - t, z0)], "Planks" if g[0] != "Sandstone" else "Flagstone", n=(0, 0, 1))
    dw, dh = (1.25, 2.3) if not arch else (1.35, 2.5); dx = -W * .14 if not shop else W * .22
    if shop: dx = min(dx, W / 2 - t - 1.4 - dw / 2) if floors > 1 else dx
    sx1 = W / 2 - t; sx0 = sx1 - 1.15; sy0 = -D / 2 + t + 1.05; stair = floors > 1 or flat; jets = []
    for f in range(floors):
        zb, zt = z0 + f * fh - (.0 if f == 0 else .26), z0 + (f + 1) * fh - .26; j = jetty * f; y0, y1 = -D / 2 - j, D / 2; d = y1 - y0; m, tn = g if f == 0 else u; fr = frame if (f or g[0] == "Plaster") and m == "Plaster" else None; top = f == floors - 1; zt = zt if not top or flat else zt + .26
        sides = [("S", W, -W / 2, y0, 0), ("E", d, W / 2, y0, 90), ("N", W, W / 2, y1, 180), ("W", d, -W / 2, y1, 270)]
        for sd, L, ox, oy, yaw in sides:
            ops = []; win = []; wz0, wz1 = z0 + f * fh + .95, z0 + f * fh + 2.25
            if sd == "S" and f == 0:
                c = W / 2 + dx; ops.append((c - dw / 2, c + dw / 2, z0, z0 + dh, arch)); rem = [(.5, c - dw / 2 - .45), (c + dw / 2 + .45, L - .5)]
                for a, b in rem:
                    g_ = b - a
                    if shop and g_ > 2: win.append((a + .1, b - .1, z0 + .8, z0 + 2.4, None, "shop"))
                    elif g_ > 1.1: ww = min(1.3, g_ - .1); c2 = (a + b) / 2; win.append((c2 - ww / 2, c2 + ww / 2, wz0, wz1, arch, ""))
            elif sd in "SN":
                if not (sd == "N" and f == 0):
                    n = max(1, round(L / 2.7)); ww = 1.15
                    for i in range(n): c = L * (i + .5) / n; win.append((c - ww / 2, c + ww / 2, wz0, wz1, arch, ""))
            elif sd == "W":
                for c in ((d * .18, d * .82) if d > 7 else (d * .2,)): win.append((c - .5, c + .5, wz0, wz1, arch, ""))
            elif sd == "E" and not stair:
                for c in ((d * .25, d * .75)): win.append((c - .5, c + .5, wz0, wz1, arch, ""))
            elif sd == "E": win.append((d * .84 - .4, d * .84 + .4, wz0 + .3, wz1 + .2, arch, ""))
            allops = ops + [w[:5] for w in win]
            with k.at(ox, oy, 0, yaw):
                k.wall(L, zb, zt, t, m, "Plaster" if m != "Logs" else "Logs", allops, tn, inner if m != "Logs" else None, top=flat or top)
                if fr: framing(k, L, zb, zt, allops, fr)
                for w in win:
                    op = r.random() < .3 and not w[4]; window(k, *w[:4], t, w[4], sc if w[5] != "shop" and not w[4] and r.random() < .85 else None, flower=(sd in "SW" and not w[4] and r.random() < .6 and not snow) or w[5] == "shop" and not snow, open=op and w[5] != "shop", glass=glass, frame=trim, mull=4 if w[5] == "shop" else 2)
                    if w[4] and stone: k.arch_trim(w[0], w[1], w[2], w[3], w[4], stone, .16, -.03, .08)
                if sd == "S" and f == 0: doorway(k, W / 2 + dx, dw, dh, t, door, arch, z0, stone if arch else None, trim); front_steps(k, W / 2 + dx, -.12, dw + .7, z0)
        if f == 0 and g[0] != "Plaster" or m == "Logs":  # หินมุม
            for sx in (-1, 1):
                for yy, sy in ((y0, -1), (y1, 1)):
                    if m == "Logs": k.beam((sx * (W / 2 - .05), yy + sy * .02, zb), (sx * (W / 2 - .05), yy + sy * .02, zt), .34, .34, "Timber", "#7a5436"); continue
                    z = zb; i = 0
                    while z < zt - .2: h = min(.42, zt - z); k.box((sx * (W / 2 - .18), yy - sy * .14 if 0 else yy + sy * -.14, z + h / 2), (.5 if i % 2 else .38, .38 if i % 2 else .5, h - .02), stone or "Flagstone", bev=.025); z += h; i += 1
        if f:  # คานรับชั้นยื่น
            for i in range(int(W / .8) + 1): x = -W / 2 + .1 + (W - .2) * i / int(W / .8); k.beam((x, y0 - .1, zb - .05), (x, y0 + jetty + .5, zb - .05), .16, .2, "Timber", trim)
            if jetty: k.face([(-W / 2, y0, zb), (W / 2, y0, zb), (W / 2, y0 + jetty + .02, zb), (-W / 2, y0 + jetty + .02, zb)], "Planks", n=(0, 0, -1))
        # พื้นชั้นบน / เพดาน
        ztop = z0 + (f + 1) * fh; last = f == floors - 1; hole = (sx0, sx1, sy0 + .85, sy0 + round(fh / STEP) * .27 + .02); yy0 = y0 + t - (jetty if not last else 0)
        if not last or flat:
            slab(k, -W / 2 + t, W / 2 - t, yy0, D / 2 - t, ztop, hole, "Planks" if not last else "Sandstone"); stairs(k, sx0, sx1, sy0, z0 + f * fh, fh); railing(k, [(sx0 - .03, hole[2] - .03, ztop), (sx0 - .03, hole[3] - .1, ztop)]); railing(k, [(sx0 - .03, hole[2] - .03, ztop), (sx1, hole[2] - .03, ztop)])
            for i in range(1, int(d / 1.3)): y = y0 + t + 1.3 * i; x1 = sx0 - .05 if hole[2] - .1 < y < hole[3] + .1 else W / 2 - t; k.beam((-W / 2 + t, y, ztop - .36), (x1, y, ztop - .36), .16, .2, "Timber", "#7a5840")
        elif not opend: slab(k, -W / 2 + t, W / 2 - t, y0 + t, D / 2 - t, ztop, None, "Planks")
    jt = jetty * (floors - 1); cy = -jt / 2; DD = D + jt; zr = z0 + floors * fh; H = H or (DD if side else W) * .62; span, ln = (DD, W) if side else (W, DD)
    if flat:
        for sx, L, ox, oy, yaw in ((0, W, -W / 2, -D / 2 - jt, 0), (0, DD, W / 2, -D / 2 - jt, 90), (0, W, W / 2, D / 2, 180), (0, DD, -W / 2, D / 2, 270)):
            with k.at(ox, oy, 0, yaw):
                k.wall(L, zr - .26, zr + .75, t, u[0], u[0], (), u[1], u[1]); n = round(L / 1.1)
                for i in range(n): x = L * (i + .5) / n; k.box((x, t / 2, zr + .95), (.55, t + .04, .42), u[0], tint=u[1], bev=.06, taper=.8, taper_y=1)
                for i in range(round(L / .9)): x = .45 + .9 * i; k.cyl((x, -.18, zr - .45), .09, .5, "Timber", (90, 0, 0), 7)
                k.box((L / 2, -.05, zr - .18), (L + .12, .12, .14), stone or u[0], bev=.02)
        room = (-W / 2 + t, sx0 - .2, -D / 2 - jt + t, D / 2 - t, zr); k.prop("RugRoll", room[0] + 1, room[3] - 1.2, zr); k.prop("Pot", room[0] + .5, room[2] + .5, zr); k.prop("PotPlant", room[1] - .6, room[3] - .5, zr); k.prop("Cushions", room[0] + 1.5, 0, zr, 30); k.prop("Carpet", room[0] + 1.6, 0, zr, 90, .8)
    else:
        with k.at(0, cy, 0):
            roof(k, span, ln, zr, H, roofing[0], roofing[1], rot=side, flare=flare, trim=trim, snow=snow, eave=eave)
            gm, gt = u if floors > 1 else (u if u[0] != "Plaster" or True else g)
            for s in (-1, 1):
                with k.at(*((s * W / 2, 0) if side else (0, s * DD / 2)), zr, (90 if s > 0 else 270) if side else (180 if s > 0 else 0)): gable(k, span, H, flare, t, gm, gt, "Planks" if gm != "Logs" else "Logs", "#c0a888", frame if gm == "Plaster" else None)
            if opend:  # โครงหลังคาเปิดโล่ง
                fn = roof_fn(span, H, flare)
                with k.at(0, 0, 0, 90 if side else 0):
                    for i in range(1, max(2, int(ln / 2.2))):
                        y = -ln / 2 + ln * i / max(2, int(ln / 2.2)); k.beam((-span / 2, y, zr - .02), (span / 2, y, zr - .02), .2, .24, "Timber"); k.beam((0, y, zr), (0, y, zr + H * .9), .16, .16, "Timber")
                        for s in (-1, 1): k.beam((s * span * .25, y, zr), (s * .05, y, zr + H * .45), .12, .12, "Timber"); k.beam((s * span * .48, y, zr + fn(span * .48) - .12), (0, y, zr + H - .14), .14, .18, "Timber")
                    k.prop("Chandelier", 0, 0, zr - .1, 0, .8); k.light(0, 0, zr - .8, .8)
            for i in range(dormers):
                fn = roof_fn(span, H, flare); q = (i - (dormers - 1) / 2) * 2.6
                for s in ((-1, 1) if not side else (-1,)):
                    with k.at(0, 0, zr, (90 if s > 0 else -90) if not side else 0):
                        xx = span * .27; zb = fn(xx); dd = xx; w = 1.5; hh = 1.25
                        with k.at(q if side or s < 0 else -q, -xx - .25, zb):
                            k.box((0, .9, hh / 2 - .25), (w, 1.9, hh + .5), "Plaster", tint=u[1], skip="B"); k.box((0, -.04, .62), (.85, .1, .95), "Timber", tint=trim); k.box((0, -.07, .62), (.7, .08, .8), "GlassLit", jit=0); k.beam((-w / 2, -.02, .05), (w / 2, -.02, .05), .1, .14, "Timber", trim)
                            for sx in (-1, 1): k.beam((sx * (w / 2 - .06), -.02, 0), (sx * (w / 2 - .06), -.02, hh), .1, .14, "Timber", trim)
                            with k.at(0, 1.0, 0): roof(k, w, 2.3, hh, .85, roofing[0], roofing[1], eave=.25, gab=.2, trim=trim, segs=1, finial=False, snow=False)
                            for yy in (-.0,): k.face([(-w / 2, -.01, hh), (w / 2, -.01, hh), (0, -.01, hh + .85)], "Plaster", tint=u[1], n=(0, -1, 0))
        if chim: fx = -W / 2 + t; hy = .2; top = zr + H + .7 if not side else zr + max(H * .9, 1.6) + .8; chimney(k, -W / 2 + .05 - (.25 if side else -.55), hy, zr + (-.6 if side else 0), top)
    if chim:
        for f in range(floors):
            if f == 0: hearth(k, -W / 2 + t, .2, z0, 90, (fh if not opend else fh + (H * .5)))
            elif not flat: k.box((-W / 2 + t + .2, .2, z0 + f * fh + fh / 2 - .13), (.4, 1.3, fh - .26), "Fieldstone", skip="BT")
        if opend: pass
    if balcony and floors > 1:
        zb = z0 + fh; y = -D / 2 - jetty; n = W * .5; k.box((0, y - .6, zb - .06), (n, 1.2, .12), "Planks"); railing(k, [(-n / 2, y, zb), (-n / 2, y - 1.15, zb), (n / 2, y - 1.15, zb), (n / 2, y, zb)], .9, trim)
        for s in (-1, 1): k.beam((s * (n / 2 - .2), y, zb - 1), (s * (n / 2 - .2), y - 1.0, zb - .12), .12, .12, "Timber", trim)
        for i in range(3): k.tuft(-n * .3 + n * .3 * i, y - 1.2, zb + .1, .8, .6, 3, r.choice(FLOWERS), 2)
    if awning:
        zb = z0 + 2.75; y = -D / 2 - .05; a, b = -W / 2 + .2, W / 2 - .2; k.cloth(lambda u, v: (a + (b - a) * u, y - 1.5 * (1 - v) if 0 else y - 1.5 * v, zb - .62 * v - .09 * math.sin(v * 3.14)), 12, 4, "Fabric", stripe=awning); k.cloth(lambda u, v: (a + (b - a) * u, y - 1.5, zb - .62 - .28 * v * (.65 + .35 * abs(math.sin(u * 12 * math.pi)))), 24, 1, "Fabric", stripe=[c for c in awning for _ in (0, 1)])
        for x in (a + .05, b - .05): k.beam((x, y, zb - .95), (x, y - 1.48, zb - .66), .05, .05, "Iron")
    if sign is not None: k.prop("SignHang%d" % sign, W / 2 - .5, -D / 2 - .02, z0 + 2.55, 0)
    k.prop("WallLantern", dx - dw / 2 - .38, -D / 2 - .02, z0 + 2.0)
    if rooms:
        for f in range(floors):
            j = jetty * f; room = (-W / 2 + t, (sx0 - .12) if stair else W / 2 - t, -D / 2 - j + t, D / 2 - t, z0 + f * fh); rooms[min(f, len(rooms) - 1)](k, room)
    return k


def column(k, x, y, z, h, m="Marble", r=.36, tint=None):
    k.box((x, y, z + .15), (r * 3, r * 3, .3), m, tint=tint, bev=.04); k.lathe([(r * 1.35, .3), (r * 1.4, .4), (r * 1.1, .52), (r, .6), (r * .88, h - .7), (r * 1.1, h - .6), (r * 1.5, h - .3)], m, 14, (x, y, z), tint=tint); k.box((x, y, z + h - .15), (r * 3.2, r * 3.2, .3), m, tint=tint, bev=.04)


# =========================================================================== หอกลม
N16 = 16


def ring_floor(k, r, z, mat="Planks", th=.24, a0=0, a1=360, r0=0, tint=None, n=32):
    m = max(1, round(n * (a1 - a0) / 360)); P = lambda a, q: (math.cos(a * D2R) * q, math.sin(a * D2R) * q)
    for i in range(m):
        a, b = a0 + (a1 - a0) * i / m, a0 + (a1 - a0) * (i + 1) / m; A, B = P(a, r), P(b, r); I, J = P(a, r0), P(b, r0)
        for zz, nz in ((z, 1), (z - th, -1)): k.face(([(*I, zz)] if r0 < .01 else [(*I, zz), (*J, zz)][::-1][1:] + [(*J, zz)]) + [(*B, zz), (*A, zz)] if r0 < .01 else [(*I, zz), (*J, zz), (*B, zz), (*A, zz)], mat, tint=tint, c=None, n=(0, 0, nz), u=(1, 0, 0))
        k.face([(*A, z - th), (*B, z - th), (*B, z), (*A, z)], "Timber", n=(A[0], A[1], 0))
        if r0 > .01: k.face([(*I, z - th), (*J, z - th), (*J, z), (*I, z)], "Timber", n=(-I[0], -I[1], 0))


def tower(name, seed, r=4.6, floors=3, fh=4.0, t=.5, mat=("StoneWall", None), inner=("Plaster", "#e8dcc6"), top="cone", roofing=("RoofTile", "#4a5f9c"), H=7, arch="point", stone="Flagstone", rooms=(), base="Fieldstone", door="DoorArch", bands=True, glass="GlassLit", over=.9):
    """หอกลม 16 เหลี่ยม มีบันไดเวียนเดินขึ้นได้ทุกชั้น ; top: cone / deck / open"""
    k = Kit(name, seed); z0 = FLOOR; w = 2 * r * math.tan(math.pi / N16); ri = r - t; sw = 1.2; rr = ri * math.cos(math.pi / N16) - sw; fl = floors; tot = z0 + fl * fh
    k.lathe([(r * 1.16, -1.5), (r * 1.14, .0), (r * 1.06, z0 + .5), (r * 1.022, z0 + .62)], base, 16, tint=mat[1] if base == mat[0] else None, rot=(0, 0, 11.25), smooth=False, cap=False) if 0 else None
    k.lathe([(r * 1.1, -1.6), (r * 1.08, z0 - .03), (.01, z0 - .03)], base, 32, smooth=False, cap=False); ring_floor(k, ri + .1, z0, "Flagstone")
    dw, dh = 1.35, 2.5
    for i in range(N16):
        th = i * 22.5; psi = th + 90; ox, oy = math.cos(th * D2R) * r, math.sin(th * D2R) * r; xa = (math.cos(psi * D2R), math.sin(psi * D2R))
        with k.at(ox - xa[0] * w / 2, oy - xa[1] * w / 2, 0, psi):
            ops = []; wins = []
            if i == 12: ops.append((w / 2 - dw / 2, w / 2 + dw / 2, z0, z0 + dh, arch))
            for f in range(fl):
                if (i % 4 == (0 if f % 2 == 0 else 2)) and not (i == 12 and f == 0): zz = z0 + f * fh + 1.1; wins.append((w / 2 - .42, w / 2 + .42, zz, zz + 1.7, arch))
            k.wall(w, -.2, tot, t, mat[0], inner[0], ops + wins, mat[1], inner[1], top=True)
            for q in wins: window(k, *q[:4], t, arch, glass=glass); k.arch_trim(*q[:4], arch, stone, .15, -.03, .09)
            if i == 12: doorway(k, w / 2, dw, dh, t, door, arch, z0, stone); front_steps(k, w / 2, -.45, dw + .8)
            if bands:
                for f in range(fl + 1):
                    if i == 12 and f == 0: e = (w - dw) / 2 - .1; [k.box((q, -.06, z0 + .15), (e, .22, .5), stone, bev=.03) for q in (e / 2, w - e / 2) if e > .06]; continue  # เว้นช่องประตู
                    k.box((w / 2, -.06, z0 + f * fh - .12 if f else z0 + .15), (w + .08, .22, .26 if f else .5), stone, bev=.03)
    for f in range(fl):
        zf = z0 + f * fh; n = round(fh / STEP); da = 300 / n
        for i in range(n):
            a, b = -60 + da * i, -60 + da * (i + 1) + 1.5; z = zf + (i + 1) * STEP; A = [(math.cos(q * D2R) * s, math.sin(q * D2R) * s) for q, s in ((a, rr), (a, ri + .05), (b, ri + .05), (b, rr))]; c = k.col(None); m = "Flagstone" if mat[0] in ("StoneWall", "Marble", "Sandstone") else "Planks"
            k.face([(*p, z) for p in A], m, c=c, n=(0, 0, 1)); k.face([(*p, z - .24) for p in A], m, c=c, n=(0, 0, -1)); k.face([(*A[0], z - .24), (*A[1], z - .24), (*A[1], z), (*A[0], z)], m, c=c, n=(math.sin(a * D2R), -math.cos(a * D2R), 0)); k.face([(*A[3], z - .24), (*A[0], z - .24), (*A[0], z), (*A[3], z)], m, c=c, n=(-A[0][0], -A[0][1], 0))
        zt = zf + fh; ring_floor(k, rr, zt); ring_floor(k, ri + .05, zt, a0=-120, a1=-60, r0=rr - .01)
        pts = [(math.cos(a * D2R) * (rr - .06), math.sin(a * D2R) * (rr - .06), zt) for a in range(-58, 239, 27)]; railing(k, pts, .95, gap=.7)
        for i in range(6): a = i * 30 * D2R; k.beam((math.cos(a) * rr, math.sin(a) * rr, zt - .33), (-math.cos(a) * rr, -math.sin(a) * rr, zt - .33), .16, .18, "Timber")
    R = r + over
    if top == "cone":
        n = max(6, round(math.hypot(R, H) / .75)); k.lathe([(r - .1, tot - .5), (R - .05, tot - .02)], "Planks", 24, cap=False); k.lathe([(R, tot), (0.01, tot + .02)], "Planks", 24, cap=False, rot=(180, 0, 0), c=(0, 0, 2 * tot)) if 0 else None
        pr = lambda q: (R * (1 - q) * (1 - .22 * math.sin(q * math.pi)), tot + H * q)
        for i in range(n): a, b = pr(i / n), pr((i + 1) / n); k.lathe([(a[0], a[1] - .03), (a[0] + .03, a[1] + .1), (b[0] + .01, b[1] + .05)], roofing[0], 24, tint=roofing[1], cap=False, smooth=True)
        k.lathe([(.14, tot + H - .25), (.1, tot + H + .5), (.22, tot + H + .62), (.05, tot + H + .8), (.02, tot + H + 1.9)], "Gold", 8)
        zc = tot + .0
    elif top == "deck":
        for i in range(N16):
            th = i * 22.5; psi = th + 90; RR = r + .35; ww = 2 * RR * math.tan(math.pi / N16); ox, oy = math.cos(th * D2R) * RR, math.sin(th * D2R) * RR; xa = (math.cos(psi * D2R), math.sin(psi * D2R))
            with k.at(ox - xa[0] * ww / 2, oy - xa[1] * ww / 2, 0, psi):
                k.wall(ww, tot - .5, tot + .9, .45, mat[0], mat[0], (), mat[1], mat[1]); k.box((ww / 2, .22, tot + 1.25), (ww * .55, .48, .75), mat[0], tint=mat[1], bev=.05); k.box((ww / 2, .1, tot - .62), (ww * .3, .5, .5), stone, bev=.04); k.face([(0, 0, tot - .5), (ww, 0, tot - .5), (ww, .5, tot - .5), (0, .5, tot - .5)], mat[0], n=(0, 0, -1))
    k.info = dict(r=r, ri=ri, rr=rr, z0=z0, fh=fh, tot=tot)
    for f, fn in enumerate(rooms):
        if fn: fn(k, (rr - .15, z0 + f * fh))
    return k
