"""อาคารทั้งหมดของเมือง: ทุกหลังเข้าไปข้างในได้และมีรายการเฟอร์นิเจอร์ประจำหลัง"""
import math
from kit import Kit, D2R
from arch import *

B = {}   # ชื่อ -> ฟังก์ชันสร้าง


def reg(name, fn): B[name] = fn


def bld(fn): reg(fn.__name__, lambda: fn(fn.__name__)); return fn


def merge(k, o, x=0, y=0, z=0, yaw=0):
    """รวมอาคารย่อยเข้ากับ k พร้อมจุดวางของทั้งหมด"""
    with k.at(x, y, z, yaw):
        b = len(k.V); k.V += [tuple(k.mx @ Vector(v)) for v in o.V]; k.F += [tuple(i + b for i in f) for f in o.F]; k.U += o.U; k.C += o.C; k.S += o.S; mp = [k.mi(m) for m in o.mats]; k.M += [mp[i] for i in o.M]
        for p in o.props: k.prop(p["m"], *p["p"], p["yaw"], p["s"])
        for d in o.doors: pp, a = k._pose(*d["p"], d["yaw"]); k.doors.append(dict(d, p=pp, yaw=a))
        for l in o.lights: k.light(*l["p"], l["e"], l["c"])
        for s in o.smoke: k.puff(*s)


def ivy(k, W, D, H, n=9):
    """ไม้เลื้อยไต่มุมและผนังข้าง มีดอกแซม"""
    r = k.r
    for sx in (-1, 1):
        for y0, h in [(-D / 2 + .5, H * .95), (D / 2 - .6, H * .8), (r.uniform(-.6, .6), H * .7)]:
            y = y0; x = sx * (W / 2 + .1); z = .1; pts = [(x, y, z)]
            while z < h: z += .5; y = min(D / 2, max(-D / 2, y + r.uniform(-.32, .32))); pts.append((x, y, z)); k.leaves((x + sx * .05, y, z), .55 * (1.15 - .5 * z / h), 7, .55, 0, "#4f8a3c", "#8cc05a", scale=(.28, 1.15, 1)); r.random() < .3 and k.leaves((x + sx * .16, y, z), .3, 3, .34, 3, "#e9b6dd", "#ffffff", scale=(.3, 1, 1))
            k.tube(pts, .045, "Bark", 5)
    return k


# --------------------------------------------------------------------------- ห้องแบบต่าง ๆ  room = (x0, x1, y0, y1, z)
def living(k, R):
    x0, x1, y0, y1, z = R; cx, cy = (x0 + x1) / 2 + .3, (y0 + y1) / 2 + .2; r = k.r; k.prop("Carpet", cx, cy, z, 90 * r.randint(0, 1), .95); k.prop("Table", cx, cy, z); k.prop("FoodSet", cx, cy, z + .79, r.choice((0, 180)))
    for s in (-1, 1):
        for q in (-.45, .45): k.prop("Chair", cx + q, cy + s * .72, z, (0 if s < 0 else 180) + r.uniform(-14, 14))
    against(k, R, "N", .2, "Cabinet", .28); against(k, R, "N", .55, r.choice(("Bookshelf", "ShelfGoods")), .22); against(k, R, "N", .82, "Barrel", .42); against(k, R, "W", .1, "Chest", .35); against(k, R, "W", .93, "PotPlant", .35); against(k, R, "N", .38, "Painting%d" % r.randint(0, 3), .0, 1.75)
    against(k, R, "S", .07, r.choice(("Sack", "Crate", "Basket")), .4); k.light(cx, cy, z + 2.1, .7); k.prop("HangLantern", cx, cy, z + 2.92)


def bedroom(k, R):
    x0, x1, y0, y1, z = R; r = k.r; k.prop("Carpet", (x0 + x1) / 2, (y0 + y1) / 2 - .6, z, 90, .8); k.prop("Bed%d" % r.randint(0, 2), x0 + 1.05, y1 - .95, z, -90); k.prop("Nightstand", x0 + .35, y1 - 1.9, z, 90); k.prop("Candle", x0 + .35, y1 - 1.9, z + .62)
    against(k, R, "N", (1.2 - x0) / (x1 - x0), "Wardrobe", .32); against(k, R, "W", .12, "Desk", .35); k.prop("Chair", x0 + .95, y0 + (y1 - y0) * .12, z, 90); against(k, R, "S", .55, "Chest", .36); against(k, R, "W", .33, "Painting%d" % r.randint(0, 3), 0, 1.7); k.prop("HangLantern", (x0 + x1) / 2, (y0 + y1) / 2, z + 2.92); k.light((x0 + x1) / 2, (y0 + y1) / 2, z + 2, .6)
    if r.random() < .6: against(k, R, "S", .88, "PotPlant", .35)


def study(k, R):
    x0, x1, y0, y1, z = R; k.prop("Carpet", (x0 + x1) / 2, (y0 + y1) / 2, z, 0, 1)
    for s in (.17, .45, .73): against(k, R, "N", s, "Bookshelf", .22)
    against(k, R, "W", .84, "Bookshelf", .22); k.prop("Desk", (x0 + x1) / 2, (y0 + y1) / 2, z); k.prop("Chair", (x0 + x1) / 2, (y0 + y1) / 2 + .65, z, 180); k.prop("Globe", x0 + .6, y0 + .7, z); against(k, R, "S", .6, "Cabinet", .28); k.prop("CandleStand", x1 - .5, y1 - 1.5, z); k.light((x0 + x1) / 2, (y0 + y1) / 2, z + 2.1, .7); k.prop("HangLantern", (x0 + x1) / 2, (y0 + y1) / 2, z + 2.92)


def shop(goods, counter="Counter", extra=("Barrel", "Crate", "Sack")):
    def f(k, R):
        x0, x1, y0, y1, z = R; cx = (x0 + x1) / 2; k.prop(counter, cx - .1, y1 - 2.1, z); k.prop("Scale", cx - .7, y1 - 2.1, z + 1.02, 20); k.prop("Candle", cx + .6, y1 - 2.1, z + 1.02); k.prop("Carpet", cx + .2, y0 + 1.9, z, 90, .75)
        for s, g in zip((.18, .5, .82), goods * 3): against(k, R, "N", s, g, .22)
        against(k, R, "W", .15, goods[-1], .22)
        for i, e in enumerate(extra): k.prop(e, x0 + .5 + .1 * (i % 2), y1 - 3.1 - .8 * i if i < 1 else y0 + .6 + 0 * i, z, 20 * i) if i < 2 else k.prop(e, x1 - .4, y1 - .6, z, 40)
        k.prop("NPC_Merchant", cx - .2, y1 - 1.25, z, 0); k.prop("HangLantern", cx, (y0 + y1) / 2, z + 2.92); k.light(cx, (y0 + y1) / 2, z + 2.1, 1)
    return f


# --------------------------------------------------------------------------- ย่านเมืองเก่า
WALLC = ["#f4e6c8", "#efc98a", "#e9b59a", "#c9d6b2", "#bcd0da", "#f6efe0", "#e6a98c"]
ROOFC = ["#c9603f", "#b5503a", "#5f7fa8", "#d07a4c", "#6a8a62", "#8a5a78"]
for i in range(3):
    reg("Cottage%d" % i, lambda i=i: house("Cottage%d" % i, 11 + i, 7.4 + .6 * i, 7.6, 1, 3.1, roofing=("Thatch", None) if i != 1 else ("Shingle", None), u=("Plaster", WALLC[i * 2]), g=("Plaster", WALLC[i * 2]) if i else ("Fieldstone", None), side=i == 2, H=4.4, rooms=[cottage_room], eave=.8, flare=.18))
for i in range(5):
    reg("Townhouse%d" % i, lambda i=i: house("Townhouse%d" % i, 21 + i, (6.8, 7.4, 8.2, 7.0, 7.8)[i], 8.8, 2 if i != 3 else 3, 3.2, u=("Plaster", WALLC[i]), roofing=("RoofTile", ROOFC[i]), g=("Fieldstone", None) if i % 2 == 0 else ("Plaster", WALLC[i]), frame=("#8a6344", "#5d3f2a", "#7a4a34", "#6a5a4a", "#94683f")[i],
        side=i == 2, dormers=(1, 0, 2, 1, 0)[i], balcony=i == 1, rooms=[living, bedroom, study] if i != 4 else [living, study]))
SHOPS = [("Bakery", 2, ["ShelfBread"], ("Sack", "Basket", "Barrel"), ("#f4f0e6", "#d98a3a"), 4), ("Apothecary", 3, ["ShelfPotions", "Bookshelf"], ("PotPlant", "Cauldron", "Crate"), ("#6a4a8c", "#efe6f4"), 5), ("GeneralStore", 7, ["ShelfGoods", "ShelfBread"], ("Crate", "Sack", "Barrel"), ("#3f7a4c", "#f2eeda"), 0), ("Bookshop", 5, ["Bookshelf"], ("Crate", "Globe", "Crate"), ("#35507c", "#f0ead8"), 2)]
for i, (n, s, goods, ex, aw, rc) in enumerate(SHOPS):
    reg(n, lambda n=n, s=s, goods=goods, ex=ex, aw=aw, rc=rc, i=i: house(n, 41 + i, 8.2, 8.8, 2, 3.3, u=("Plaster", WALLC[(i * 2 + 1) % 7]), g=("Fieldstone", None) if i % 2 else ("Brick", None), roofing=("RoofTile", ROOFC[rc]), frame="#7a5236", sign=s, shop=True, awning=aw, dormers=i % 2, rooms=[shop(goods, extra=ex), bedroom], chim=i != 1))


def cottage_room(k, R):
    x0, x1, y0, y1, z = R; r = k.r; cx = (x0 + x1) / 2 + .7; k.prop("Carpet", cx, 0, z, 90, .8); k.prop("Table", cx, .1, z, 90, .95); k.prop("FoodSet", cx, .1, z + .76, 90)
    for s in (-1, 1): k.prop("Chair", cx + s * .8, .1, z, s * 90 + 0 * r.uniform(-9, 9))
    k.prop("Bed%d" % r.randint(0, 2), x1 - 1.05, y1 - 1.0, z, 90); k.prop("Chest", x1 - .4, y1 - 2.3, z, -90); against(k, R, "N", .18, "Cabinet", .28); against(k, R, "N", .46, "ShelfGoods", .22); against(k, R, "E", .2, "Wardrobe", .32); against(k, R, "W", .1, "Barrel", .45); against(k, R, "W", .22, "Sack", .4); k.prop("Cauldron", x0 + 1.1, -.9, z); k.prop("PotPlant", x1 - .4, y0 + .4, z)


@bld
def Tavern(n):
    def hall_room(k, R):
        x0, x1, y0, y1, z = R; k.prop("Bar", x0 + 3.2, y1 - 2.2, z); k.prop("NPC_Innkeeper", x0 + 3.0, y1 - 1.3, z, 0)
        for s in (.1, .27, .44): against(k, R, "N", s, "ShelfPotions" if s == .27 else "ShelfGoods", .22)
        for i, s in enumerate((.64, .72, .8)): against(k, R, "N", s, "Keg", .6)
        for i in range(3): k.prop("Stool", x0 + 2.0 + i * 1.2, y1 - 3.0, z); k.prop("Mug", x0 + 2.0 + i * 1.2, y1 - 2.25, z + 1.06, i * 50)
        for tx, ty, a in ((x0 + 2.9, y0 + 2.1, 0), (x0 + 6.4, y0 + 1.9, 90), (x0 + 6.6, y0 + 5.0, 0)):
            with k.at(tx, ty, z, a):
                k.prop("Table", 0, 0, 0); k.prop("FoodSet", 0, 0, .79)
                for s in (-1, 1): k.prop("Bench", 0, s * .78, 0, 0 if s < 0 else 180)
        k.prop("NPC_Man", x0 + 2.5, y0 + 1.2, z, 180); k.prop("NPC_Dwarf", x0 + 7.3, y0 + 5.9, z, 0); k.prop("NPC_Bard", x0 + 1.3, y0 + 4.3, z, 60); k.prop("Carpet", x0 + 2, y0 + 4.6, z, 0, .9); k.prop("Chandelier", x0 + 4.8, y0 + 3.4, z + 3.1); k.prop("Chandelier", x0 + 3.0, y1 - 3.6, z + 3.1)
        k.light(x0 + 4.8, y0 + 3.4, z + 2.2, 1.6); k.light(x0 + 3, y1 - 2.6, z + 2.2, 1.3); against(k, R, "S", .05, "Barrel", .45); against(k, R, "W", .06, "ArmorStand", .4)
    def rooms_up(k, R):
        x0, x1, y0, y1, z = R; H = 3.1; cy = (y0 + y1) / 2 + .9; w = (x1 - x0 - 1.5) / 2; t = .14  # ห้องพัก 4 ห้อง ทางเดินขวา
        xc = x1 - 1.45
        with k.at(x0, cy, 0): k.wall(xc - x0, z, z + H, t, "Plaster", "Plaster", (), "#e8d9bd", "#dfe3cf", top=False)
        with k.at(xc, y0, 0, 90): k.wall(y1 - y0, z, z + H, t, "Plaster", "Plaster", [(1.2, 2.3, z, z + 2.25), (cy - y0 + .8, cy - y0 + 1.9, z, z + 2.25)], "#e8d9bd", "#dfe3cf", top=False); k.door("DoorWood", 1.21, t - .05, z + .01, 0, 95); k.door("DoorWood", cy - y0 + .81, t - .05, z + .01, 0, 95)
        for a, b, i in ((y0, cy, 0), (cy + t, y1, 1)):
            k.prop("Bed%d" % i, x0 + 1.05, b - 1.0, z, -90); k.prop("Bed%d" % (i + 1), xc - 1.1, b - 1.0, z, -90); k.prop("Nightstand", x0 + 2.6, b - .35, z); k.prop("Candle", x0 + 2.6, b - .35, z + .62); k.prop("Chest", x0 + .4, a + 1.2, z, 90); k.prop("Carpet", x0 + 2.8, (a + b) / 2 - .3, z, 90, .9); k.prop("HangLantern", x0 + 3, (a + b) / 2, z + 3.0); k.light(x0 + 3, (a + b) / 2, z + 2, .8); k.prop("Wardrobe", x0 + 3.6 + i, b - .32, z)
        k.prop("PotPlant", x1 - .4, y1 - .5, z)
    k = house(n, 77, 12.5, 11, 2, 3.5, u=("Plaster", "#f0d9a8"), g=("Fieldstone", None), roofing=("RoofTile", "#a8452f"), frame="#5d3d28", side=True, dormers=3, balcony=True, rooms=[hall_room, rooms_up], sign=0, H=6.2, jetty=.5)
    for s in (-1, 1): k.prop("Barrel", s * 5.4, -6.5, 0); k.prop("PotPlant", s * 2.9 - 1.7, -6.1, 0)
    return k


@bld
def Blacksmith(n):
    def room(k, R):
        x0, x1, y0, y1, z = R; against(k, R, "N", .15, "WeaponRack", .2); against(k, R, "N", .42, "WeaponRack", .2); against(k, R, "N", .68, "ArmorStand", .45); against(k, R, "N", .84, "ArmorStand", .45); k.prop("Counter", .6, y0 + 3.6, z); k.prop("Bed1", x1 - 1.05, y1 - 1.9, z, 90); against(k, R, "E", .2, "Chest", .4); against(k, R, "W", .1, "Crate", .5); k.prop("NPC_Merchant", .6, y0 + 4.5, z); k.prop("Table", x1 - 1.3, 0, z, 90); k.prop("Mug", x1 - 1.3, 0, z + .79)
    k = house(n, 51, 8.5, 8.5, 1, 3.4, g=("StoneWall", None), u=("Plaster", "#d9c8a8"), roofing=("Shingle", "#a8a4a8"), H=4.6, rooms=[room], sign=1, flare=.15)
    with k.at(7.3, -.6, 0):  # โรงตีเหล็กเปิดโล่งข้างบ้าน
        k.box((0, 0, -.5), (6.2, 7.4, 1.2), "Cobble", bev=.05)
        for x in (-2.8, 2.8):
            for y in (-3.4, 0, 3.4): k.beam((x, y, .1), (x, y, 3.3), .26, .26); k.box((x, y, .2), (.5, .5, .3), "Flagstone", bev=.04)
        for x in (-2.8, 2.8): k.beam((x, -3.7, 3.3), (x, 3.7, 3.3), .22, .26)
        for y in (-3.4, 0, 3.4): k.beam((-3, y, 3.35), (3, y, 3.35), .2, .24)
        roof(k, 6, 7.2, 3.45, 2.4, "Shingle", "#a8a4a8", flare=.1, eave=.5); k.prop("Forge", .6, 2.2, .1); k.prop("Anvil", -.2, -.2, .1, 20); k.prop("NPC_Smith", -.3, .75, .1, 15); k.prop("Bucket", 1.3, -.3, .1); k.prop("WeaponRack", 2.4, -1.6, .1, -90); k.prop("Barrel", -2.2, 2.8, .1); k.prop("Crate", -2.2, 1.8, .1); k.light(.6, 1.3, 1.6, 2, "#ff7a2a"); k.puff(.6, 2.7, 6.6); k.box((.6, 2.9, 3.6), (1.1, .8, 5.6), "Brick")
    return k


# --------------------------------------------------------------------------- โถงใหญ่
def hall(name, seed, W, L, H, t=.6, mat=("StoneWall", None), inner=("Plaster", "#e9dfca"), roofing=("RoofTile", "#4a5f9c"), RH=None, bays=5, win=(1.2, 1.6, 5.2, "point"), glass="GlassLit", cols=0, butt=True, dr=(2.6, 3.8, "point"), stone="Flagstone", rose=0, floor="Flagstone", snow=False, flare=.12, truss=True, door="DoorGate", flat=False, eave=.6, frame=None):
    k = Kit(name, seed); z0 = FLOOR * 2; k.box((0, 0, (z0 - 1.6) / 2), (W + .6, L + .6, z0 + 1.6 - .04), stone if mat[0] != "Sandstone" else "Sandstone", skip="B", bev=.08); k.face([(-W / 2 + .1, -L / 2 + .1, z0), (W / 2 - .1, -L / 2 + .1, z0), (W / 2 - .1, L / 2 - .1, z0), (-W / 2 + .1, L / 2 - .1, z0)], floor, n=(0, 0, 1)); RH = RH or W * .62
    zt = z0 + H; bay = L / bays; dw, dh, da = dr
    for sd, LL, ox, oy, yaw in (("S", W, -W / 2, -L / 2, 0), ("E", L, W / 2, -L / 2, 90), ("N", W, W / 2, L / 2, 180), ("W", L, -W / 2, L / 2, 270)):
        ops = []; wins = []
        if sd == "S": ops = [(W / 2 - dw / 2, W / 2 + dw / 2, z0, z0 + dh, da)]; wins = [(c - win[0] / 2, c + win[0] / 2, z0 + win[1], z0 + win[2], win[3]) for c in (W * .17, W * .83)] if W > 10 and not rose else []
        elif sd == "N": wins = [(c - win[0] / 2, c + win[0] / 2, z0 + win[1], z0 + win[2], win[3]) for c in ((W * .25, W * .75))]
        else: wins = [(bay * (i + .5) - win[0] / 2, bay * (i + .5) + win[0] / 2, z0 + win[1], z0 + win[2], win[3]) for i in range(bays)]
        with k.at(ox, oy, 0, yaw):
            k.wall(LL, z0 - .1, zt, t, mat[0], inner[0], ops + wins, mat[1], inner[1])
            if frame: framing(k, LL, z0, zt, ops + wins, frame, .24)
            for w in wins: window(k, *w[:4], t, w[4], glass=glass, mull=2); (k.arch_trim(*w, stone, .22, -.05, .14) if not frame else None)
            if sd == "S": doorway(k, W / 2, dw, dh, t, door, da, z0, None if frame else stone, double=True, open=98); front_steps(k, W / 2, -.28, dw + 1.6, z0)
            if not frame: k.box((LL / 2, -.07, z0 + .35), (LL + .3, .2, .7), stone, bev=.05) if sd != "S" else [k.box((x, -.07, z0 + .35), (W / 2 - dw / 2 - .35, .2, .7), stone, bev=.05) for x in ((W / 2 - dw / 2 - .35) / 2, W - (W / 2 - dw / 2 - .35) / 2)]; k.box((LL / 2, -.1, zt - .2), (LL + .3, .3, .4), stone, bev=.06)
            if butt and sd in "EW":
                for i in range(bays + 1): x = min(max(bay * i, .5), LL - .5); k.box((x, -.45, (z0 + H * .72) / 2), (.8, .95, H * .72 + z0), mat[0], tint=mat[1], skip="B"); k.box((x, -.4, z0 + H * .72 + .28), (.84, .95, .7), stone, (28, 0, 0), bev=.04)
    if not flat:
        f = roof(k, W, L, zt, RH, roofing[0], roofing[1], flare=flare, snow=snow, eave=eave, gab=.5)
        for s in (-1, 1):
            with k.at(0, s * L / 2, zt, 180 if s > 0 else 0): gable(k, W, RH, flare, t, mat[0], mat[1], inner[0], inner[1], frame, window=not rose or s > 0)
        if truss:
            for i in range(1, bays):
                y = -L / 2 + bay * i; k.beam((-W / 2 + t, y, zt - .1), (W / 2 - t, y, zt - .1), .3, .34); k.beam((0, y, zt), (0, y, zt + RH * .9), .22, .22)
                for s in (-1, 1): k.beam((s * W * .47, y, zt + f(W * .47) - .2), (0, y, zt + RH - .25), .2, .26); k.beam((s * W * .27, y, zt), (s * .08, y, zt + RH * .5), .16, .16)
    if cols:
        for s in (-1, 1):
            for i in range(1, bays): column(k, s * cols, -L / 2 + bay * i, z0, H - .25 if not flat else H, stone if mat[0] != "Sandstone" else "Sandstone")
    k.hall = (W, L, z0, zt, t, bay); return k


@bld
def GuildHall(n):
    k = hall(n, 61, 14, 18, 7.4, mat=("Plaster", "#f0dfb8"), inner=("Planks", "#d8b890"), roofing=("RoofTile", "#4f6fa0"), frame="#5a3d28", dr=(2.6, 3.6, None), win=(1.3, 1.6, 4.4, None), butt=False, RH=7.5, floor="Planks"); W, L, z0, zt, t, bay = k.hall
    k.prop("Carpet", 0, -2, z0, 90, 2.4); k.prop("LongTable", 0, -2.5, z0, 90); k.prop("LongTable", 0, 1.6, z0, 90); k.prop("FoodSet", 0, -3.5, z0 + .79, 90); k.prop("FoodSet", 0, 1.5, z0 + .79, 90)
    for y in (-3.6, -2.0, .8, 2.4):
        for s in (-1, 1): k.prop("Chair", s * .85, y, z0, 90 * s)
    k.box((0, 7.2, z0 + .1), (9, 2.6, .4), "Planks", bev=.03); k.prop("Desk", 0, 7.0, z0 + .3); k.prop("Throne", 0, 7.9, z0 + .3, 0, .85); k.prop("NPC_Noble", -1.6, 6.8, z0 + .3, 20); k.prop("QuestBoard", -6.1, 1.5, z0, 90); k.prop("NPC_Woman", -4.9, 1.2, z0, 270); k.prop("NPC_Guard", 2.2, -7.6, z0, 200)
    for s in (-1, 1):
        for y in (-4.5, 3.0): k.prop("ArmorStand", s * 6, y, z0, -90 * s)
        for i in range(4): k.prop("WallBanner%d" % (i % 2 if s > 0 else 2 + i % 2), s * 6.36, -L / 2 + bay * (i + 1), z0 + 5.9, -90 * s)
        k.prop("Bookshelf", s * 3.2, 8.15, z0 + .3); k.prop("Bookshelf", s * 4.1 + .3 * s, 8.15, z0)
    for y in (-4.5, 0, 4.5): k.prop("Chandelier", 0, y, zt - .3, 0, 1.5); k.light(0, y, zt - 1.6, 2)
    T = tower("ct", 62, 3.3, 5, 4, .45, ("Plaster", "#f0dfb8"), roofing=("RoofTile", "#4f6fa0"), H=7.5, arch=None, stone="Timber", door="DoorWood", rooms=[None, tower_store, tower_study, tower_store, tower_bell]); zc = T.info["z0"] + 4 * 4 + 2.2
    for a in range(0, 360, 90):
        with T.at(math.cos(a * D2R) * 3.42, math.sin(a * D2R) * 3.42, zc, a + 90): T.cyl((0, 0, 0), 1.25, .16, "Gold", (90, 0, 0), 28); T.cyl((0, -.06, 0), 1.1, .14, "Plaster", (90, 0, 0), 28, tint="#fff8e6"); [T.box((math.sin(h * 30 * D2R) * .93, -.15, math.cos(h * 30 * D2R) * .93), (.06, .04, .2 if h % 3 else .28), "Iron", (0, h * 30, 0)) for h in range(12)]; T.box((.18, -.17, .22), (.1, .04, .66), "Iron", (0, 40, 0)); T.box((-.3, -.17, .28), (.07, .04, .9), "Iron", (0, -46, 0))
    merge(k, T, -10.2, -5.4); return k


def tower_store(k, R): r, z = R; k.prop("Crate", -.9, .8, z, 20); k.prop("Barrel", .9, .9, z); k.prop("Sack", -.2, 1.1, z); k.light(0, 0, z + 2.6, .6); k.prop("HangLantern", 0, 0, z + 3.6)
def tower_study(k, R): r, z = R; k.prop("Carpet", 0, 0, z, 0, .7 * r / 2); k.prop("Desk", 0, .5, z); k.prop("Chair", 0, 1.1, z, 180); k.prop("Globe", -r + .6, .3, z); k.light(0, 0, z + 2.6, .8); k.prop("HangLantern", 0, 0, z + 3.6)
def tower_bell(k, R): r, z = R; k.prop("Bell", 0, 0, z + 2.3); k.light(0, 0, z + 1, .6)


@bld
def Cathedral(n):
    k = hall(n, 63, 15, 32, 11, .8, ("Marble", "#f4ecd8"), ("Marble", "#fff4e0"), ("RoofTile", "#4a78a8"), 9, 6, (1.7, 2.2, 8.2, "point"), "StainedGlass", 4.4, True, (3.2, 5.0, "point"), "Sandstone", rose=1, flare=.05); W, L, z0, zt, t, bay = k.hall
    for y, a in ((-L / 2 - .05, 90), (-L / 2 + t + .05, -90)): k.cyl((0, y, z0 + 8.2), 2.3, .12, "StainedGlass", (a, 0, 0), 32, jit=0) if 0 else None
    for y, n_ in ((-L / 2 - .1, -1), (-L / 2 + t + .06, 1)):
        k.face([(math.cos(i * 11.25 * D2R) * 2.2, y, z0 + 8.1 + math.sin(i * 11.25 * D2R) * 2.2) for i in range(32)], "StainedGlass", uv=[(.5 + math.cos(i * 11.25 * D2R) * .5, .5 + math.sin(i * 11.25 * D2R) * .5) for i in range(32)], raw=True, n=(0, n_, 0), c=(1, 1, 1))
        for i in range(24): a = i * 15 * D2R; k.box((math.cos(a) * 2.4, y, z0 + 8.1 + math.sin(a) * 2.4), (.64, .3, .36), "Sandstone", (0, 90 - i * 15, 0), bev=.03)
    k.prop("Carpet", 0, -4, z0, 90, 3.0) if 0 else None; k.face([(-1, -L / 2 + 1, z0 + .012), (1, -L / 2 + 1, z0 + .012), (1, 10, z0 + .012), (-1, 10, z0 + .012)], "Fabric", tint="#a02434", n=(0, 0, 1))
    for s in (-1, 1):
        for i in range(8): k.prop("Pew", s * 2.5, -11 + i * 2, z0)
        for i in range(1, 6): k.prop("WallBanner%d" % (i % 2), s * (W / 2 - t - .05), -L / 2 + bay * i, z0 + 7.5, -90 * s); k.prop("CandleStand", s * 3.4, -L / 2 + bay * i + .7, z0)
    for i in range(3): k.box((0, 12.2 + i * .35, z0 + .1 + i * .2), (9 - i * .9, 6 - i * .7, .2), "Sandstone", bev=.03)
    k.prop("Altar", 0, 13.0, z0 + .6); k.prop("Statue", 0, 14.3, z0 + .6, 0, 1.3); k.prop("NPC_Priest", 0, 12.0, z0 + .6, 0); k.prop("NPC_Woman", -2.3, -3.5, z0, 180); k.prop("NPC_Man", 2.2, 2.5, z0, 180)
    for y in (-10, -4, 2, 8): k.prop("Chandelier", 0, y, zt - .6, 0, 1.9); k.light(0, y, zt - 2.6, 2.5)
    k.light(0, 12, z0 + 3.5, 3, "#ffe0a0")
    for s in (-1, 1): merge(k, tower("bt%d" % s, 64 + s, 3.1, 5, 4, .5, ("Marble", "#f4ecd8"), ("Marble", None), roofing=("RoofTile", "#4a78a8"), H=10, stone="Sandstone", base="Sandstone", rooms=[None, tower_store, None, None, tower_bell], over=.45), s * (W / 2 + 2.3), -L / 2 + 1.5)
    return k


@bld
def CastleKeep(n):
    k = hall(n, 71, 18, 26, 10.5, 1.0, ("StoneWall", None), ("StoneWall", "#d8cdb8"), ("RoofTile", "#3f5c9a"), 8.5, 5, (1.5, 2.6, 7.4, "point"), "StainedGlass", 5.2, True, (3.4, 5.2, "point"), flare=.05); W, L, z0, zt, t, bay = k.hall
    k.face([(-1.3, -L / 2 + 1, z0 + .012), (1.3, -L / 2 + 1, z0 + .012), (1.3, 9.5, z0 + .012), (-1.3, 9.5, z0 + .012)], "Fabric", tint="#8a1c30", n=(0, 0, 1))
    for i in range(3): k.box((0, 9.9 + i * .3, z0 + .1 + i * .2), (11 - i * .8, 4.2 - i * .6, .2), "Flagstone", bev=.03)
    k.prop("Throne", 0, 10.9, z0 + .6); k.prop("NPC_King", 0, 9.6, z0 + .6, 0); k.prop("NPC_Mage", 2.4, 9.7, z0 + .6, -20)
    for s in (-1, 1):
        k.prop("LongTable", s * 2.9, -3, z0, 90); k.prop("FoodSet", s * 2.9, -4, z0 + .79, 90); k.prop("FoodSet", s * 2.9, -2, z0 + .79, 90)
        for y in (-4.4, -3, -1.6): k.prop("Chair", s * 2.9 + .8, y, z0, 90); k.prop("Chair", s * 2.9 - .8, y, z0, -90)
        for i in range(1, 5): y = -L / 2 + bay * i; k.prop("WallBanner%d" % ((i + 1) % 2), s * (W / 2 - t - .05), y, z0 + 7.6, -90 * s); k.prop("ArmorStand", s * (W / 2 - 1.6), y, z0, -90 * s)
        for y in (-9, -3, 3, 8.4): k.prop("Brazier", s * 4.1, y + 1.3, z0); k.light(s * 4.1, y + 1.3, z0 + 2, 1.1, "#ffbe80")
        k.prop("NPC_Guard", s * 2.2, 7.5, z0, -60 * s); k.prop("NPC_Guard", s * 2.1, -11.6, z0, 0)
        merge(k, tower("kt%d" % s, 72 + s, 3.9, 5, 4, .6, rooms=[tower_store, tower_study, tower_store, tower_study, tower_store], H=8.5, roofing=("RoofTile", "#3f5c9a")), s * (W / 2 + 2.9), -L / 2 + .8)
        merge(k, tower("kb%d" % s, 75 + s, 3.6, 6, 4, .6, rooms=[tower_store, tower_study], H=8.5, roofing=("RoofTile", "#3f5c9a")), s * (W / 2 + 2.7), L / 2 - 1.5, yaw=90 * s)
    for y in (-8, -2, 4): k.prop("Chandelier", 0, y, zt - .5, 0, 2); k.light(0, y, zt - 2.4, 2.6)
    for s in (-1, 1): k.prop("WallBanner0", s * 3.4, -L / 2 - .06, z0 + 8.6, 0, 1.6)
    return k


@bld
def MageTower(n):
    def lib(k, R):
        r, z = R; k.prop("Carpet", 0, 0, z, 0, 1.3); k.prop("Table", 0, .3, z); k.prop("Chair", 0, 1.1, z, 180); k.prop("Candle", .4, .3, z + .79); k.light(0, 0, z + 2.8, 1); k.prop("Chandelier", 0, 0, z + 3.7, 0, .7)
        for a in (100, 140, 180): k.prop("Bookshelf", math.cos(a * D2R) * (r - .5), math.sin(a * D2R) * (r - .5), z, a - 90)
        k.prop("Globe", 1.5, .9, z)
    def lab(k, R): r, z = R; k.prop("Carpet", 0, 0, z, 45, 1.2); k.prop("Cauldron", 0, 0, z, 0, 1.4); k.prop("ShelfPotions", 0, r - .5, z); k.prop("ShelfPotions", -1.5, r - .9, z, 30); k.prop("Counter", 1.4, 1.0, z, -50, .8); k.prop("NPC_Mage", -1.1, -.3, z, 80); k.light(0, 0, z + 1.4, 1.4, "#7affc0"); k.prop("CandleStand", 1.6, -.6, z)
    def bed(k, R): r, z = R; k.prop("Carpet", 0, 0, z, 0, 1.1); k.prop("Bed1", -.9, 1.1, z, -60); k.prop("Desk", 1.3, .9, z, -50); k.prop("Chest", .2, r - .5, z); k.light(0, 0, z + 2.6, 1); k.prop("HangLantern", 0, 0, z + 3.7)
    def obs(k, R): r, z = R; k.prop("BigCrystal", 0, 0, z); k.light(0, 0, z + 1.6, 4, "#8ab8ff"); k.prop("Telescope", 1.6, 1.0, z, 30); k.prop("Bookshelf", -1.6, 1.6, z, 45)
    k = tower(n, 81, 5, 5, 4.2, .55, ("StoneWall", "#d8d4ea"), ("Plaster", "#d9d6e8"), roofing=("RoofTile", "#6a4fa0"), H=11, rooms=[lib, lab, bed, lib, obs], over=1.5); tot = k.info["tot"]
    merge(k, tower("mt2", 82, 2.9, 3, 4.2, .4, ("StoneWall", "#d8d4ea"), roofing=("RoofTile", "#6a4fa0"), H=6.5), 6.9, 1.4)
    for i in range(8): a = (i * 45 + 22) * D2R; k.beam((math.cos(a) * 5, math.sin(a) * 5, tot - 1.5), (math.cos(a) * 6.3, math.sin(a) * 6.3, tot), .2, .24)
    for i in range(3): a = i * 120 * D2R; k.prop("FloatCrystal", math.cos(a) * 8.5, math.sin(a) * 8.5, tot + 1 + i * 1.6, i * 40, 1.1)
    return k


@bld
def Lighthouse(n):
    def lamp(k, R): r, z = R; k.lathe([(.5, 0), (.5, .9), (.7, 1.0), (.7, 1.1)], "Iron", 10, (0, 0, z)); k.lathe([(0, 1.1), (.55, 1.4), (.65, 2.0), (.55, 2.6), (0, 2.9)], "Glow", 10, (0, 0, z), tint="#ffdf9a"); k.light(0, 0, z + 2, 6, "#ffe0a0")
    return tower(n, 85, 4, 6, 4, .5, ("Plaster", "#f6f0e4"), roofing=("RoofTile", "#c44a34"), H=3.6, arch="round", stone="Sandstone", rooms=[tower_store, tower_study, tower_store, tower_study, tower_store, lamp], over=.8)


@bld
def Windmill(n):
    k = tower(n, 86, 4.3, 3, 3.8, .45, ("Plaster", "#f2e6cc"), roofing=("Thatch", None), H=4.2, arch=None, stone="Timber", door="DoorWood", rooms=[lambda k, R: (k.prop("Millstone", 0, 0, R[1]), k.prop("Sack", -1.2, .7, R[1]), k.prop("Sack", -1.0, 1.3, R[1], 50), k.light(0, 0, R[1] + 2.5, 1)), tower_store, tower_store]); k.beam((0, -3.4, 10.6), (0, -5.9, 10.6), .36, .36); k.prop("WindmillBlades", 0, -5.85, 10.6); return k


# --------------------------------------------------------------------------- เอลฟ์
for i in range(2):
    reg("ElvenHouse%d" % i, lambda i=i: ivy(house("ElvenHouse%d" % i, 91 + i, 8, 9, 2, 3.5, .35, ("Marble", "#f2f6ee"), ("Marble", "#f6f4e6"), None, ("RoofTile", ("#4f9a8c", "#7aa85a")[i]), H=8.2, jetty=0, arch="point", stone="Marble", door="DoorArch", flare=.62, eave=1.0, trim="#d8b45a", chim=False, shut=False, rooms=[elf_room, bedroom], inner="#f4f2e4", dormers=i, plinth="Marble"), 8, 9, 7.2))


def elf_room(k, R):
    x0, x1, y0, y1, z = R; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; k.prop("Carpet", cx, cy, z, 0, 1.2); k.prop("Table", cx, cy, z, 90); k.prop("PotPlant", cx, cy, z + .79, 0, .5)
    for s in (-1, 1): k.prop("Chair", cx + s * .8, cy, z, 90 * s)
    for a, b in (("N", .1), ("N", .9), ("W", .05), ("S", .05)): against(k, R, a, b, "PotPlant", .4, 0, 1.2)
    against(k, R, "N", .35, "Bookshelf", .22); against(k, R, "N", .62, "ShelfPotions", .22); against(k, R, "W", .5, "Cushions", .9); k.prop("FloatCrystal", cx, cy, z + 2.6, 0, .35); k.light(cx, cy, z + 2.4, 1.2, "#bfe8ff"); k.prop("NPC_Elf", x0 + 1.4, y1 - 1.4, z, 30)


@bld
def TreeHouse(n):
    k = Kit(n, 95); H = 6.0; r = k.r; N = 24; z = H
    def bark(a, zz): return 1 + .13 * math.sin(a * 5 + zz * .35) + .06 * math.sin(a * 11 - zz * .6)
    k.lathe([(4.2, -1.5), (3.0, 0), (2.2, 1.2), (1.75, 3), (1.5, 6), (1.4, 10), (1.5, 13), (1.2, 17), (.7, 21)], "Bark", 20, fold=bark, cap=False)
    for i in range(7): a = i * 51.4 * D2R + .3; k.tube([(math.cos(a) * 2.0, math.sin(a) * 2, 1.5), (math.cos(a) * 3.2, math.sin(a) * 3.2, .5), (math.cos(a + .25) * 5.2, math.sin(a + .25) * 5.2, -.6)], .75, "Bark", 7, r2=.2)
    ring_floor(k, 6.4, z, "Planks", .28, r0=1.3, n=32)
    for i in range(10): a = i * 36 * D2R; k.beam((math.cos(a) * 1.5, math.sin(a) * 1.5, z - 2.4), (math.cos(a) * 5.6, math.sin(a) * 5.6, z - .3), .26, .3); k.beam((math.cos(a) * 1.3, math.sin(a) * 1.3, z - .38), (math.cos(a) * 6.3, math.sin(a) * 6.3, z - .38), .22, .24)
    R = 4.5; w = 2 * R * math.tan(math.pi / 16); t = .22  # ห้องกลมรอบลำต้น
    for i in range(16):
        th = i * 22.5; psi = th + 90; ox, oy = math.cos(th * D2R) * R, math.sin(th * D2R) * R; xa = (math.cos(psi * D2R), math.sin(psi * D2R)); dr = i == 12
        with k.at(ox - xa[0] * w / 2, oy - xa[1] * w / 2, 0, psi):
            op = (w / 2 - .6, w / 2 + .6, z, z + 2.4, "point") if dr else ((w / 2 - .5, w / 2 + .5, z + .9, z + 2.4, "point") if i % 2 else None); k.wall(w, z, z + 3, t, "Planks", "Planks", [op] if op else [], "#e8c8a0", "#f0dcb8"); k.beam((0, -.03, z), (0, -.03, z + 3), .18, .18, "Timber", "#c8a468")
            if dr: doorway(k, w / 2, 1.2, 2.4, t, "DoorArch", "point", z, None, "#c8a468")
            elif op: window(k, *op[:4], t, "point", frame="#d8b45a", mull=2)
    pr = lambda q: (5.9 * (1 - q) ** 1.35 + 1.25, z + 2.75 + 4.6 * q)
    for i in range(9): a, b = pr(i / 9), pr((i + 1) / 9); k.lathe([(a[0], a[1] - .05), (a[0] + .04, a[1] + .1), (b[0] + .02, b[1] + .05)], "Shingle", 24, tint="#a8c48a", cap=False)
    k.lathe([(5.9 + 1.2, z + 2.72), (4.4, z + 3.05), (1.3, z + 3.4)], "Planks", 24, cap=False, rot=(0, 0, 0)); k.lathe([(1.3, z + 3.35), (7.05, z + 2.7)], "Planks", 24, cap=False)
    n_ = 30; da = 330 / n_; r0, r1 = 6.45, 7.9
    for i in range(n_):
        a, b, zz = -75 + da * i, -75 + da * (i + 1) + 1, (i + 1) * .2; A = [(math.cos(q * D2R) * s, math.sin(q * D2R) * s) for q, s in ((a, r0), (a, r1), (b, r1), (b, r0))]; c = k.col(None, .12)
        k.face([(*p, zz) for p in A], "Planks", c=c, n=(0, 0, 1), u=(math.cos(a * D2R), math.sin(a * D2R), 0)); k.face([(*p, zz - .2) for p in A], "Planks", c=c, n=(0, 0, -1)); k.face([(*A[0], zz - .2), (*A[1], zz - .2), (*A[1], zz), (*A[0], zz)], "Planks", c=c, n=(math.sin(a * D2R), -math.cos(a * D2R), 0)); k.face([(*A[1], zz - .2), (*A[2], zz - .2), (*A[2], zz), (*A[1], zz)], "Planks", c=c, n=(A[1][0], A[1][1], 0)); k.face([(*A[3], zz - .2), (*A[0], zz - .2), (*A[0], zz), (*A[3], zz)], "Planks", c=c, n=(-A[0][0], -A[0][1], 0))
        if i % 3 == 0: p = A[1]; k.beam((*p, -1), (*p, zz + 1.05), .14, .14, "Timber", "#c8a468")
    k.tube([(math.cos((-75 + da * i) * D2R) * r1, math.sin((-75 + da * i) * D2R) * r1, i * .2 + 1.2) for i in range(n_ + 1)], .05, "Timber", 5, "#c8a468")
    railing(k, [(math.cos(a * D2R) * 6.3, math.sin(a * D2R) * 6.3, z) for a in range(-75, 241, 15)], 1, "#c8a468", .8)
    k.beam((math.cos(255 * D2R) * 7.9, math.sin(255 * D2R) * 7.9, z - .1), (math.cos(255 * D2R) * 6.2, math.sin(255 * D2R) * 6.2, z - .1), .1, .1); A = [(math.cos(q * D2R) * s, math.sin(q * D2R) * s) for q, s in ((254, 6.3), (254, 7.9), (276, 7.9), (276, 6.3))]; k.face([(*p, z) for p in A], "Planks", n=(0, 0, 1)); k.face([(*p, z - .2) for p in A], "Planks", n=(0, 0, -1)); k.beam((*A[1], -1), (*A[1], z + 1), .2, .2); k.beam((*A[2], -1), (*A[2], z + 1), .2, .2); k.beam((*A[1], z + 1), (*A[2], z + 1), .08, .08, "Timber", "#c8a468"); k.beam((*A[2], z + 1), (*A[3], z + 1), .08, .08, "Timber", "#c8a468")
    for i in range(7):  # กิ่ง + ทรงพุ่ม
        a = i * 51.4 * D2R; L = r.uniform(5, 7.5); zz = 12 + i * 1.1; e = (math.cos(a) * L, math.sin(a) * L, zz + 3.2); k.tube([(math.cos(a), math.sin(a), zz), (math.cos(a) * L * .5, math.sin(a) * L * .5, zz + 1.2), e], .5, "Bark", 7, r2=.14); k.leaves((e[0], e[1], e[2] + .8), 3.9, 62, 2.9, 0, "#5f9a4c", "#a8c860", (1, 1, .68))
    k.leaves((0, 0, 22), 5, 110, 3.1, 0, "#6aa850", "#b8d468", (1, 1, .75))
    for a in range(0, 360, 60): k.prop("FairyLantern", math.cos(a * D2R) * 5.9, math.sin(a * D2R) * 5.9, z + 2.5)
    k.light(0, -3, z + 2.2, 1.5); k.light(0, 3, z + 2.2, 1.5); k.prop("Bed0", -2.9, 1.9, z, 55); k.prop("Table", 3.0, .4, z, 90, .8); k.prop("Chair", 2.4, -.7, z, 160); k.prop("FoodSet", 3.0, .4, z + .64, 90, .8); k.prop("Bookshelf", 1.5, 3.7, z, -22); k.prop("PotPlant", -3.5, -1.2, z); k.prop("Chest", -1.1, 3.75, z, 16); k.prop("NPC_Elf", 2.1, -2.3, z, 200); k.prop("Carpet", 0, -2.9, z, 0, .8)
    return k


# --------------------------------------------------------------------------- ทะเลทราย
SAND = ["#f2d6a4", "#eac08a", "#f6e2bc"]
def sand_room(k, R):
    x0, x1, y0, y1, z = R; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; k.prop("Carpet", cx, cy, z, 0, 1.25); k.prop("LowTable", cx, cy, z); k.prop("TeaSet", cx, cy, z + .38)
    for a in (0, 90, 180, 270): k.prop("Cushion%d" % (a // 90 % 3), cx + math.cos(a * D2R) * 1.1, cy + math.sin(a * D2R) * 1.0, z)
    against(k, R, "N", .2, "ShelfGoods", .22); against(k, R, "N", .55, "Cabinet", .28); against(k, R, "N", .86, "Pot", .4); against(k, R, "W", .1, "Pot", .45); against(k, R, "W", .9, "RugRoll", .5); k.prop("HangLantern", cx, cy, z + 2.92); k.light(cx, cy, z + 2, 1)
for i in range(3):
    reg("DesertHouse%d" % i, lambda i=i: house("DesertHouse%d" % i, 101 + i, 7.6 + .5 * i, 8.4, (1, 2, 2)[i], 3.3, .4, ("Sandstone", None), ("Plaster", SAND[i]), None, flat=True, jetty=0, arch="round", stone="Sandstone", door="DoorArch", trim="#b07a42", chim=False, shut=False, rooms=[sand_room, bedroom], inner="#f6e6c8", awning=(None, ("#c4503a", "#f4e6c8"), ("#2f7a86", "#f6ecd4"))[i], plinth="Sandstone"))


@bld
def Palace(n):
    k = hall(n, 105, 17, 17, 7.5, .7, ("Sandstone", None), ("Plaster", "#f6e4c0"), bays=4, win=(1.3, 1.5, 5.0, "round"), cols=4.6, butt=False, dr=(3.0, 4.6, "round"), stone="Sandstone", flat=True, truss=False, floor="Marble"); W, L, z0, zt, t, bay = k.hall; w2 = W / 2; D = 5.6
    for r0, zz, nz in ((D - .1, zt, -1), (D + .2, zt + .5, 1)):  # เพดานมีช่องโดม
        for i in range(32):
            a, b = i * 11.25, (i + 1) * 11.25; sq = lambda q: (lambda c, s: (c * w2 / max(abs(c), abs(s)), s * w2 / max(abs(c), abs(s))))(math.cos(q * D2R), math.sin(q * D2R)); k.face([(math.cos(a * D2R) * r0, math.sin(a * D2R) * r0, zz), (math.cos(b * D2R) * r0, math.sin(b * D2R) * r0, zz), (*sq(b), zz), (*sq(a), zz)], "Plaster", tint="#f6e4c0", n=(0, 0, nz), u=(1, 0, 0), c=(.9, .78, .58))
    for yaw in range(0, 360, 90):
        with k.at(*[(-w2, -w2), (w2, -w2), (w2, w2), (-w2, w2)][yaw // 90], 0, yaw):
            k.wall(W, zt, zt + 1.1, .5, "Sandstone"); [k.lathe([(.4, 0), (.42, .3), (.2, .75), (.02, 1.0)], "Sandstone", 4, (.6 + i * (W - 1.2) / 11, .25, zt + 1.1), (0, 0, 45), smooth=False) for i in range(12)]
    dome = [(D + .15, 0), (D + .2, 1.6), (D + .5, 2.4), (D + .55, 3.4), (D * .96, 5), (D * .74, 6.7), (D * .42, 8.1), (D * .14, 9.0), (.12, 9.9)]; k.lathe(dome, "RoofTile", 32, (0, 0, zt + .5), tint="#3f9aa6", cap=False); k.lathe([(0.01, 9.0), (D * .5, 7.6), (D * .8, 5.6), (D - .15, 3.0), (D - .1, -.5)], "Plaster", 32, (0, 0, zt + .5), tint="#9ad0d4", cap=False, jit=0)
    k.lathe([(D + .7, 1.2), (D + .8, 1.5), (D + .7, 1.8)], "Gold", 32, (0, 0, zt + .5), cap=False); k.lathe([(.1, 0), (.3, .5), (.12, 1), (.24, 1.5), (.02, 3)], "Gold", 10, (0, 0, zt + 10.2))
    for sx in (-1, 1):
        for sy in (-1, 1): merge(k, tower("mn", 106, 1.9 if 0 else 2.7, 4, 3.8, .35, ("Sandstone", None), ("Plaster", "#f6e4c0"), "none", arch="round", stone="Sandstone", base="Sandstone"), sx * (w2 + 1.6), sy * (w2 + 1.6), yaw=0 if sy < 0 else 180); k.lathe([(3.0, 0), (3.1, .4), (2.9, .9), (3.2, 1.6), (2.7, 2.9), (1.4, 4.2), (.15, 5.2)], "RoofTile", 20, (sx * (w2 + 1.6), sy * (w2 + 1.6), 15.4), tint="#3f9aa6", cap=False); k.lathe([(.1, 0), (.24, .4), (.02, 1.6)], "Gold", 8, (sx * (w2 + 1.6), sy * (w2 + 1.6), 20.6))
    k.prop("SmallFountain", 0, 0, z0); k.prop("Throne", 0, 7.0, z0, 0, .95); k.prop("NPC_Noble", 1.5, 6.1, z0, -15); k.light(0, 0, zt + 1, 5, "#ffe2b0"); k.prop("Chandelier", 0, 0, zt + 4.6, 0, 2)
    for a in range(0, 360, 45): x, y = math.cos(a * D2R) * 3.4, math.sin(a * D2R) * 3.4; k.prop("Cushion%d" % (a // 45 % 3), x, y, z0, a) if a % 90 else None
    for sx in (-1, 1):
        for sy in (-1, 1): k.prop("Carpet", sx * 6, sy * 4.5, z0, 0, 1.1); k.prop("Cushions", sx * 6.2, sy * 4.5, z0, 90 * sx); k.prop("PotPlant", sx * 7.1, sy * 7.1, z0, 0, 1.5); k.light(sx * 6, sy * 4.5, z0 + 3, 1)
    return k


# --------------------------------------------------------------------------- หิมะ / คนแคระ
for i in range(3):
    reg("SnowLodge%d" % i, lambda i=i: house("SnowLodge%d" % i, 111 + i, 7.8 + i * .5, 8.6, (1, 2, 2)[i], 3.2, .34, (("Logs", None), ("Fieldstone", None), ("Logs", None))[i], ("Logs", None), None, ("Shingle", ("#b0a8a0", "#9aa4b0", "#a88a78")[i]), H=6.6, flare=.1, jetty=0 if i == 2 else .3, snow=True, side=False, rooms=[living if i else cottage_room, bedroom], trim=("#8a4a34", "#3f5f7a", "#7a5436")[i], eave=.9, balcony=i == 2))


@bld
def DwarfForge(n):
    k = hall(n, 115, 15, 20, 7.5, .9, ("StoneWall", "#c8d0dc"), ("StoneWall", "#b8a898"), ("Shingle", "#8a94a4"), 7, 4, (1.2, 2.2, 5.2, None), "GlassLit", 4.5, True, (3.2, 4.2, None), flare=.0, snow=True); W, L, z0, zt, t, bay = k.hall
    k.box((0, 7.2, z0 + .4), (9, 3.4, .8), "StoneWall", bev=.08); k.box((0, 7.2, z0 + .8), (7.6, 2.4, .06), "Lava", jit=0); k.light(0, 6, z0 + 2.6, 5, "#ff6a20")
    for s in (-1, 1): k.face([(s * 2.6 - .35, -4, z0 + .02), (s * 2.6 + .35, -4, z0 + .02), (s * 2.6 + .35, 5.6, z0 + .02), (s * 2.6 - .35, 5.6, z0 + .02)], "Lava", n=(0, 0, 1), c=(1, 1, 1)); k.box((s * 2.6 - .45, .8, z0 + .08), (.2, 9.8, .18), "Iron"); k.box((s * 2.6 + .45, .8, z0 + .08), (.2, 9.8, .18), "Iron"); k.light(s * 2.6, 0, z0 + 1, 1.6, "#ff7a2a"); k.prop("Anvil", s * 1.2, 3.2, z0, 30 * s, 1.2); k.prop("NPC_Dwarf", s * 1.2, 4.1, z0, 0); k.prop("WeaponRack", s * 6.3, -3, z0, -90 * s); k.prop("WeaponRack", s * 6.3, 2, z0, -90 * s); k.prop("ArmorStand", s * 6.1, -.5, z0, -90 * s); k.prop("Crate", s * 6, -6, z0); k.prop("Barrel", s * 6, -7.2, z0); k.prop("Keg", s * 6, 5, z0)
    k.prop("Statue", 0, 8.4, z0 + .8, 0, 1.2) if 0 else None; k.prop("LongTable", 0, -4.6, z0, 90); k.prop("FoodSet", 0, -5.2, z0 + .79, 90); k.puff(0, 7, zt + 8); k.box((0, 8.6, zt + 2.6), (2.2, 1.6, 9.5), "StoneWall", tint="#c8d0dc"); k.prop("Chandelier", 0, -2, zt - .4, 0, 1.6); k.light(0, -3, zt - 2, 2)
    for s in (-1, 1): k.prop("Brazier", s * 2.9, -11.4, .2)
    return k


# --------------------------------------------------------------------------- ท่าเรือ / ฟาร์ม
for i in range(2):
    reg("FisherHouse%d" % i, lambda i=i: house("FisherHouse%d" % i, 121 + i, 7.2, 8.6, 1 + i, 3.1, .25, ("PlanksGrey", ("#9ac4d0", "#e8dcc0")[i]), ("PlanksGrey", ("#9ac4d0", "#d8a890")[i]), None, ("Shingle", "#a8b4bc"), H=4.6, rooms=[fisher_room if not i else living, bedroom], trim="#f0ece0", sign=4 if i else None, flare=.1, jetty=.2))


def fisher_room(k, R): cottage_room(k, R); k.prop("FishBarrel", R[1] - 2, R[2] + .5, R[4])


@bld
def Warehouse(n):
    k = hall(n, 125, 12, 18, 5.6, .35, ("PlanksGrey", "#c8b8a0"), ("Planks", None), ("Shingle", "#98a0a8"), 4.6, 4, (1.3, 2.6, 4.2, None), frame="#6a4a34", dr=(3.2, 3.6, None), butt=False, floor="Planks"); z0 = k.hall[2]; r = k.r
    for s in (-1, 1):
        for i in range(6): y = -7 + i * 2.5; k.prop("Crate", s * 4.9, y, z0, r.uniform(-9, 9), 1.2); k.prop("Crate", s * 4.8, y + .2, z0 + 1.0, r.uniform(-20, 20), .95) if i % 2 else k.prop("Barrel", s * 3.9, y + .9, z0); k.prop("Sack", s * 3.9, y - .3, z0, i * 50)
    k.prop("NPC_Man", 1, -2, z0, 40); k.prop("Cart", -.5, 3, z0, 90); k.light(0, -3, z0 + 4, 1.6); k.light(0, 4, z0 + 4, 1.6); k.prop("HangLantern", 0, -3.0, 6.05); return k


@bld
def Barn(n):
    k = hall(n, 126, 11, 15, 5.2, .3, ("PlanksGrey", "#d87a5c"), ("Planks", "#c8a888"), ("Thatch", None), 5.6, 3, (1.1, 2.2, 3.6, None), frame="#e8dcc4", dr=(3.4, 3.6, None), butt=False, floor="Dirt", flare=.3); z0 = k.hall[2]
    for s in (-1, 1):
        for i in range(3): y = -4.6 + i * 3.4; k.prop("HayBale", s * 4.3, y, z0, 90); k.beam((s * 3.2, y + 1.7, z0), (s * 3.2, y + 1.7, z0 + 1.5), .16, .16); k.beam((s * 5.2, y + 1.7, z0 + 1.3), (s * 3.2, y + 1.7, z0 + 1.3), .1, .12); k.beam((s * 5.2, y + 1.7, z0 + .7), (s * 3.2, y + 1.7, z0 + .7), .1, .12)
    k.prop("HayBale", 3.9, -4.5, z0 + .8, 80, .9); k.prop("Horse", -4.1, .5, z0, 90); k.prop("Cow", 4.0, 3.8, z0, -90); k.prop("HayPile", 0, 5.6, z0); k.prop("Cart", 0, 2.5, z0, 180); k.prop("Chicken", -1, -3, z0, 40); k.light(0, 0, z0 + 3.6, 1.6); return k


@bld
def Watermill(n):
    k = house(n, 127, 8.5, 9, 2, 3.2, g=("Fieldstone", None), u=("Plaster", "#efdcb4"), roofing=("Shingle", "#b89a80"), rooms=[lambda k, R: (k.prop("Millstone", 0, 0, R[4]), against(k, R, "N", .2, "Sack", .5), against(k, R, "N", .35, "Sack", .5), against(k, R, "N", .7, "ShelfBread", .22), against(k, R, "W", .9, "Crate", .5), k.light(0, 0, R[4] + 2.2, 1)), bedroom], flare=.2)
    k.beam((3.9, .6, 1.3), (6.6, .6, 1.3), .32, .32); k.prop("WaterWheel", 5.7, .6, 1.3, 90); return k


# --------------------------------------------------------------------------- กำแพงเมือง สะพาน ท่าเทียบเรือ
def crenel(k, L, z, y, m, t=.45, x0=0):
    k.wall(L, z, z + .7, t, m, x0=x0, ends=True) if 0 else None
    with k.at(0, y, 0): k.wall(L, z - .05, z + .75, t, m, ends=True); n = round(L / 1.5); [k.box((L * (i + .5) / n, t / 2, z + 1.15), (.85, t + .04, .85), m, bev=.06) for i in range(n)]


def wall_seg(name, L=12, stair=False):
    k = Kit(name, 131); H = 7.2; T = 3.2
    with k.at(-L / 2, -T / 2, 0): k.wall(L, -2.5, H, T, "StoneWall", ends=True, top=False); k.face([(0, 0, H), (L, 0, H), (L, T, H), (0, T, H)], "Flagstone", n=(0, 0, 1)); k.box((L / 2, -.08, .2), (L, .3, 1.4), "Flagstone", bev=.06); k.box((L / 2, -.08, H - .25), (L, .26, .35), "Flagstone", bev=.05)
    with k.at(-L / 2, -T / 2, 0): crenel(k, L, H, -.1, "StoneWall"); [k.box((1.5 * i + .75, -.2, H - .65), (.35, .5, .5), "Flagstone", bev=.04) for i in range(round(L / 1.5))]
    if not stair: railing(k, [(-L / 2, T / 2 - .1, H), (L / 2, T / 2 - .1, H)], 1, gap=1.5)
    else:
        n = round(H / .2); run = .3; x0 = -L / 2 + .4
        for i in range(n): z = (i + 1) * .2; x = x0 + i * run; k.box((x + run / 2, T / 2 + .8, (z - 1) / 2), (run, 1.6, z + 1), "Flagstone", skip="B", jit=.05)
        railing(k, [(-L / 2, T / 2 - .1, H), (x0 + n * run - 1.6, T / 2 - .1, H)], 1, gap=1.5); k.tube([(x0, T / 2 + 1.55, 1.0), (x0 + n * run, T / 2 + 1.55, H + 1)], .05, "Timber", 5); [k.beam((x0 + n * run * i / 6, T / 2 + 1.55, H * i / 6), (x0 + n * run * i / 6, T / 2 + 1.55, H * i / 6 + 1), .09, .09) for i in range(7)]
    k.prop("WallBanner0", 0, -T / 2 - .1, H - 1.2, 0, 1.3); return k


reg("CityWall", lambda: wall_seg("CityWall")); reg("CityWallStair", lambda: wall_seg("CityWallStair", stair=True))
reg("WallTower", lambda: tower("WallTower", 132, 4.4, 3, 3.6, .8, inner=("StoneWall", "#d8cdb8"), top="deck", rooms=[tower_store, lambda k, R: (k.prop("WeaponRack", 0, R[0] - .4, R[1]), k.prop("Table", 0, 0, R[1]), k.prop("Mug", .2, 0, R[1] + .79), k.light(0, 0, R[1] + 2.4, .8)), None]))


@bld
def Gatehouse(n):
    k = Kit(n, 133); W = 9; T = 6; H = 9.5
    with k.at(-W / 2, -T / 2, 0): k.wall(W, -2, H, T, "StoneWall", ops=[(W / 2 - 2.6, W / 2 + 2.6, -2, 6.2, "round")], ends=True, top=False); k.face([(0, 0, H), (W, 0, H), (W, T, H), (0, T, H)], "Flagstone", n=(0, 0, 1)); k.arch_trim(W / 2 - 2.6, W / 2 + 2.6, 0, 6.2, "round", "Flagstone", .5, -.1, .24); crenel(k, W, H, -.1, "StoneWall")
    with k.at(W / 2, T / 2, 0, 180): k.arch_trim(W / 2 - 2.6, W / 2 + 2.6, 0, 6.2, "round", "Flagstone", .5, -.1, .24); crenel(k, W, H, -.1, "StoneWall")
    for i in range(7): x = -2.3 + i * .77; k.box((x, 0, 5.6), (.1, .1, 2.2), "Iron"); k.lathe([(.01, 4.3), (.09, 4.5)], "Iron", 4, (x, 0, 0))
    for z in (4.9, 5.7): k.box((0, 0, z), (5.1, .12, .1), "Iron")
    for s in (-1, 1): merge(k, tower("gt%d" % s, 134 + s, 4, 3, 4, .7, inner=("StoneWall", "#d8cdb8"), rooms=[tower_store, tower_store], H=6.5, roofing=("RoofTile", "#b5503a")), s * 8.2, 0); k.prop("WallBanner%d" % (s > 0), s * 3.5, -T / 2 - .1, 7.6, 0, 1.4); k.prop("WallBanner%d" % (s > 0), s * 3.5, T / 2 + .1, 7.6, 180, 1.4); k.prop("NPC_Guard", s * 3.5, -4, 0, 0)
    return k


@bld
def StoneBridge(n):
    """สะพานโค้ง ยาว 24 ม. กว้าง 7 ม. ตามแกน x ผิวเดินที่ z = 0 ปลายทั้งสองข้าง"""
    k = Kit(n, 141); L, W = 24, 7; rise = 1.5; N = 24; dz = lambda x: rise * (1 - (2 * x / L) ** 2) + .06; R = 7.2; und = lambda x: -3.4 + (math.sqrt(max(0, 1 - (x / R) ** 2)) * 3.9 if abs(x) < R else -1.2)
    for i in range(N):
        a, b = -L / 2 + L * i / N, -L / 2 + L * (i + 1) / N; k.face([(a, -W / 2, dz(a)), (b, -W / 2, dz(b)), (b, W / 2, dz(b)), (a, W / 2, dz(a))], "Cobble", n=(0, 0, 1), u=(1, 0, 0), smooth=False)
        k.face([(a, -W / 2, und(a)), (b, -W / 2, und(b)), (b, W / 2, und(b)), (a, W / 2, und(a))], "StoneWall", n=(0, 0, -1), u=(0, 1, 0))
        for s in (-1, 1):
            y = s * W / 2; k.face([(a, y, und(a)), (b, y, und(b)), (b, y, dz(b)), (a, y, dz(a))], "StoneWall", n=(0, s, 0)); k.beam((a, s * (W / 2 - .2), dz(a) + .45), (b + .01, s * (W / 2 - .2), dz(b) + .45), .4, .9, "StoneWall"); k.beam((a, s * (W / 2 - .2), dz(a) + .95), (b + .01, s * (W / 2 - .2), dz(b) + .95), .56, .16, "Flagstone")
        if abs(a) < R - .2 or abs(b) < R - .2:
            for s in (-1, 1): k.beam((a, s * (W / 2 + .05), und(a) + .2), (b, s * (W / 2 + .05), und(b) + .2), .2, .5, "Flagstone", bev=.03)
    for x in (-L / 2 + .5, 0, L / 2 - .5):
        for s in (-1, 1): k.box((x, s * (W / 2 - .15), dz(x) + .5), (.8, .7, 1.5), "Flagstone", bev=.06); k.prop("LampShort", x, s * (W / 2 - .15), dz(x) + 1.25)
    return k


@bld
def Pier(n):
    """ท่าไม้ 4x8 ม. ตามแกน y ผิว z = 0"""
    k = Kit(n, 142)
    for i in range(20): k.box((0, -3.8 + i * .4, -.06), (4 + k.r.uniform(-.1, .1), .37, .1), "PlanksGrey", jit=.16)
    for x in (-1.7, 1.7): k.beam((x, -4, -.24), (x, 4, -.24), .22, .26); [k.cyl((x * 1.08, y, -2.6), .17, 6.2, "Timber", n=8, tint="#8a7a68") for y in (-3.4, 0, 3.4)]
    return k


if __name__ == "__main__":
    import sys
    for n, f in B.items():
        if len(sys.argv) > 1 and n not in sys.argv[1:]: continue
        k = f(); print(f"{n:16s} tris {k.tris():6d} props {len(k.props):3d} doors {len(k.doors)} mats {len(k.mats)}")
