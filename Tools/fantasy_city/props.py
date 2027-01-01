"""เฟอร์นิเจอร์ ของตกแต่ง ต้นไม้ เรือ ผู้คน สัตว์ (หันหน้าไปทาง -y, จุดยึดอยู่ที่พื้น)"""
import math

from kit import Kit, D2R, Vector
from arch import railing, roof, column, FLOWERS

P = {}


def reg(name, fn): P[name] = fn


def prop(fn):
    def make(): k = Kit(fn.__name__, fn.__name__); fn(k); return k
    P[fn.__name__] = make; return fn


def variants(n):
    def d(fn):
        for i in range(n):
            def make(i=i): k = Kit(f"{fn.__name__}{i}", f"{fn.__name__}{i}"); fn(k, i); return k
            P[f"{fn.__name__}{i}"] = make
        return fn
    return d


CLOTH = ["#b8404a", "#3f6ea8", "#4f8f5a", "#d8a040", "#7a55a0", "#e8dcc0", "#2f7f86", "#c86a38"]
S2 = (-1, 1)


def legs(k, w, d, h, t=.08, m="Timber", tint=None):
    for sx in S2:
        for sy in S2: k.box((sx * (w / 2 - t), sy * (d / 2 - t), h / 2), (t, t, h), m, tint=tint)


# =========================================================================== ประตู (จุดยึด = บานพับ บานทอดไป +x)
def door_leaf(k, w, h, arch=None, m="Planks", tint="#b88458", n=5):
    for i in range(n):
        x0, x1 = w * i / n, w * (i + 1) / n
        if arch:
            sp = h - w * .8 if arch == "point" else h - w; A = Kit.arc_pts(0, w, sp, h, arch, 16); f = lambda x: next((A[j][1] + (A[j + 1][1] - A[j][1]) * (x - A[j][0]) / max(1e-6, A[j + 1][0] - A[j][0]) for j in range(len(A) - 1) if A[j][0] <= x <= A[j + 1][0] + 1e-6), sp)
            k.extrude([(x0 + .006, 0), (x1 - .006, 0), (x1 - .006, f(x1 - .006) - .03), ((x0 + x1) / 2, f((x0 + x1) / 2) - .03), (x0 + .006, f(x0 + .006) - .03)], -.035, .035, m, tint, u=(0, 0, 1))
        else: k.box(((x0 + x1) / 2, 0, h / 2), (x1 - x0 - .008, .07, h - .03), m, tint=tint, grain="z")
    for z in (h * .16, h * .55) if arch else (h * .15, h * .5, h * .85):
        for s in S2: k.box((w / 2, s * .045, z), (w * .9, .02, .1), "Iron"); [k.cyl((w * q, s * .06, z), .022, .02, "Iron", (90, 0, 0), 6) for q in (.15, .5, .85)]
    for s in S2: k.lathe([(.055, -.01), (.075, .0), (.055, .01)], "Gold", 10, (w - .16, s * .08, h * .45), (90, 0, 0)); k.box((w - .16, s * .05, h * .45 + .08), (.05, .04, .05), "Gold")


reg("DoorWood", lambda: (lambda k: (door_leaf(k, 1.23, 2.26), k)[1])(Kit("DoorWood", 1)))
reg("DoorArch", lambda: (lambda k: (door_leaf(k, 1.33, 2.48, "point", tint="#a8744a"), k)[1])(Kit("DoorArch", 2)))


@prop
def DoorGate(k): door_leaf(k, 1.45, 3.55, tint="#9a6a44", n=5); [k.box((.72, s * .05, z), (1.3, .03, .14), "Iron") for s in S2 for z in (.3, 1.25, 2.3, 3.3)]


# =========================================================================== เฟอร์นิเจอร์
@prop
def Table(k): [k.box((0, -.36 + i * .18, .76), (1.6, .172, .06), "Planks", bev=.008) for i in range(5)]; legs(k, 1.5, .85, .73, .09); k.box((0, .36, .66), (1.3, .04, .1), "Timber"); k.box((0, -.36, .66), (1.3, .04, .1), "Timber"); k.box((0, 0, .2), (1.3, .08, .08), "Timber")


@prop
def LongTable(k): [k.box((0, -.4 + i * .2, .76), (4.2, .19, .07), "Planks", bev=.01) for i in range(5)]; [(k.box((x, 0, .37), (.12, .8, .72), "Timber", taper=1, taper_y=.8), k.box((x, 0, .05), (.2, .95, .1), "Timber")) for x in (-1.7, 0, 1.7)]; k.box((0, 0, .3), (3.4, .09, .12), "Timber")


@prop
def LowTable(k): k.lathe([(.0, .3), (.62, .3), (.68, .33), (.68, .38), (0, .38)], "Planks", 16, tint="#b06a3c", cap=False); [k.cyl((math.cos(a) * .45, math.sin(a) * .45, .15), .05, .3, "Timber", n=8, r2=.07) for a in (.8, 2.4, 3.9, 5.5)]; k.lathe([(.69, .32), (.7, .355), (.69, .39)], "Gold", 16, cap=False)


@prop
def Chair(k): [k.box((-.15 + i * .15, 0, .46), (.142, .44, .045), "Planks", grain="y") for i in range(3)]; legs(k, .46, .46, .44, .05); [k.box((s * .19, .2, .72), (.05, .05, .56), "Timber", (-5, 0, 0)) for s in S2]; [k.box((0, .215 + i * .012, .66 + i * .14), (.36, .03, .09), "Planks") for i in range(3)]; k.box((0, .25, 1.0), (.46, .05, .08), "Timber", (-5, 0, 0), bev=.015)


@prop
def Stool(k): k.cyl((0, 0, .62), .2, .05, "Planks", n=12); [k.beam((math.cos(a) * .12, math.sin(a) * .12, .6), (math.cos(a) * .2, math.sin(a) * .2, 0), .045, .045) for a in (.5, 2.6, 4.7)]; k.lathe([(.17, .24), (.18, .26), (.17, .28)], "Timber", 10, cap=False)


@prop
def Bench(k): [k.box((0, -.09 + i * .18, .46), (1.6, .17, .055), "Planks", bev=.01) for i in range(2)]; [k.box((s * .65, 0, .22), (.07, .32, .44), "Timber") for s in S2]; k.box((0, 0, .25), (1.3, .05, .07), "Timber")


@prop
def Pew(k): k.box((0, 0, .46), (3.0, .42, .06), "Planks"); k.box((0, .22, .74), (3.0, .05, .62), "Planks", (-6, 0, 0)); k.box((0, .25, 1.06), (3.1, .12, .07), "Timber", bev=.02); [k.box((s * 1.5, .05, .5), (.08, .55, 1.0), "Timber", bev=.02) for s in S2]


@variants(3)
def Bed(k, i):
    c = (CLOTH[i], "#f4eee0"); k.box((0, 0, .28), (1.25, 2.0, .2), "Timber"); legs(k, 1.35, 2.05, .5, .1); k.box((0, .98, .68), (1.35, .09, .95), "Planks", tint="#b88a60"); k.box((0, .98, 1.18), (1.45, .12, .1), "Timber", bev=.02); k.box((0, -.98, .48), (1.35, .08, .5), "Planks", tint="#b88a60"); k.box((0, -.98, .76), (1.42, .11, .08), "Timber", bev=.02)
    k.box((0, 0, .46), (1.18, 1.86, .2), "Cloth", tint=c[1], bev=.05)
    def q(u, v): x = (u - .5) * 1.32; e = max(0, abs(x) - .59) / .07; return (x - (.02 if e else 0) * (1 if x > 0 else -1), -.9 + v * 1.25, .60 + .025 * math.sin(u * 17 + v * 5) * math.sin(v * 9) - min(1, e) * .26)
    k.cloth(q, 12, 8, "Cloth", c[0]); k.cloth(lambda u, v: (lambda p: (p[0] * .995, .34 + v * .22, p[2] + .03))(q(u, .9)), 12, 2, "Cloth", c[1]); [k.ball((s * .29, .72, .62), .28, "Cloth", "#fbf6ea", (1, .72, .36), 10, 6) for s in S2]


@prop
def Nightstand(k): k.box((0, 0, .31), (.46, .38, .54), "Planks", tint="#b88a60"); k.box((0, 0, .6), (.52, .44, .05), "Timber", bev=.01); k.box((0, -.2, .4), (.36, .02, .2), "Timber"); k.ball((0, -.225, .4), .025, "Gold", n=6, rings=4)


@prop
def Chest(k):
    k.box((0, 0, .25), (.95, .56, .46), "Planks", tint="#a87044"); k.lathe([(.28, -.475), (.28, .475)], "Planks", 14, (0, 0, .47), (0, 90, 0), tint="#a87044", smooth=False)
    for x in (-.36, 0, .36): k.box((x, 0, .25), (.07, .59, .48), "Iron"); k.lathe([(.295, -.035), (.295, .035)], "Iron", 14, (x, 0, .47), (0, 90, 0), smooth=False)
    k.box((0, -.3, .47), (.14, .04, .18), "Gold", bev=.01)


@prop
def Wardrobe(k):
    k.box((0, 0, 1.05), (1.15, .55, 1.95), "Planks", tint="#a87850", grain="z"); k.box((0, 0, .06), (1.22, .6, .12), "Timber"); k.box((0, 0, 2.07), (1.28, .66, .12), "Timber", bev=.03)
    for s in S2: k.box((s * .28, -.285, 1.06), (.5, .03, 1.7), "Planks", tint="#c09468", grain="z"); k.box((s * .28, -.305, 1.5), (.34, .02, .6), "Timber"); k.box((s * .28, -.305, .65), (.34, .02, .6), "Timber"); k.ball((s * .07, -.32, 1.05), .03, "Gold", n=6, rings=4)


def shelf_frame(k, w=1.1, h=2.0, d=.36, n=4, tint="#a87850"):
    for s in S2: k.box((s * (w / 2 - .025), 0, h / 2), (.05, d, h), "Planks", tint=tint, grain="z")
    k.box((0, d / 2 - .015, h / 2), (w - .1, .03, h), "Planks", tint="#7d5838"); k.box((0, 0, h + .03), (w + .1, d + .08, .07), "Timber", bev=.015); zs = [.08 + i * (h - .1) / n for i in range(n)]
    for z in zs: k.box((0, 0, z), (w - .1, d - .03, .04), "Planks", tint=tint)
    return zs, (h - .1) / n


@prop
def Bookshelf(k):
    zs, g = shelf_frame(k)
    for i, z in enumerate(zs):
        a = .0; v = .75 - .25 * i; o = k.r.random() * .0; h = g * .86
        k.face([(-.49, -.1, z + .02), (.49, -.1, z + .02), (.49, -.1, z + .02 + h), (-.49, -.1, z + .02 + h)], "Books", uv=[(o, v), (o + 1, v), (o + 1, v + .25), (o, v + .25)], raw=True, n=(0, -1, 0), c=(1, 1, 1)); k.face([(-.49, -.1, z + .02 + h * .8), (.49, -.1, z + .02 + h * .8), (.49, .14, z + .02 + h * .8), (-.49, .14, z + .02 + h * .8)], "Paint", "#d8c8a0", n=(0, 0, 1))
    k.prop("Candle", .3, 0, 2.06) if 0 else None; k.lathe([(.0, 0), (.1, 0), (.13, .1), (.06, .2), (.08, .24)], "Paint", 10, (-.3, 0, 2.06), tint="#3f7f8a")


@prop
def ShelfGoods(k):
    zs, g = shelf_frame(k, n=4); r = k.r
    for z in zs:
        x = -.42
        while x < .4:
            q = r.random(); c = r.choice(CLOTH)
            if q < .4: k.lathe([(0, 0), (.07, 0), (.095, .09), (.06, .19), (.07, .22), (0, .23)], "Paint", 9, (x, 0, z + .02), tint=c, cap=False)
            elif q < .65: k.box((x, 0, z + .13), (.15, .2, .22), "Planks", tint=c)
            elif q < .85: k.ball((x, 0, z + .1), .1, "Cloth", "#d8c49a", (1, 1, .9), 8, 5)
            else: k.cyl((x, 0, z + .1), .08, .16, "Gold", n=9)
            x += r.uniform(.17, .25)


@prop
def ShelfPotions(k):
    zs, g = shelf_frame(k, n=5, tint="#8a5f48"); r = k.r
    for z in zs:
        x = -.43
        while x < .44:
            c = r.choice(["#7fe0b0", "#e06a8a", "#7aa8f0", "#f0c060", "#b88af0", "#8ae0e8"])
            if r.random() < .5: k.lathe([(0, 0), (.06, .0), (.075, .05), (.055, .11), (.02, .14), (.02, .2), (.03, .21)], "Crystal", 8, (x, -.02, z + .02), tint=c); k.cyl((x, -.02, z + .24), .022, .04, "Timber", n=6)
            else: k.lathe([(.04, 0), (.045, .14), (.02, .18), (.02, .22)], "Crystal", 8, (x, .02, z + .02), tint=c); k.cyl((x, .02, z + .255), .022, .04, "Timber", n=6)
            x += r.uniform(.12, .19)


@prop
def ShelfBread(k):
    zs, g = shelf_frame(k, n=4, tint="#c09868"); r = k.r
    for j, z in enumerate(zs):
        for i in range(4):
            c = r.choice(["#d89a50", "#c8823c", "#e8b870"]); x = -.37 + i * .245
            if j % 2: k.ball((x, 0, z + .09), .12, "Paint", c, (1, 1.1, .7), 9, 5)
            else: k.ball((x, 0, z + .08), .1, "Paint", c, (.75, 1.6, .7), 8, 5); [k.box((x, -.07 + q * .07, z + .145), (.07, .02, .015), "Paint", tint="#f4dca8") for q in range(3)]


@prop
def Cabinet(k):
    k.box((0, 0, .45), (1.3, .5, .84), "Planks", tint="#b08458"); k.box((0, 0, .9), (1.4, .56, .06), "Timber", bev=.012); k.box((0, .1, 2.0), (1.35, .36, .08), "Timber", bev=.02); k.box((0, .22, 1.42), (1.2, .04, 1.1), "Planks", tint="#8a6442")
    for s in S2: k.box((s * .61, .1, 1.45), (.06, .28, 1.08), "Planks", tint="#b08458", grain="z"); k.box((s * .32, -.26, .45), (.54, .02, .66), "Planks", tint="#c89c6c", grain="z"); k.ball((s * .1, -.285, .5), .025, "Gold", n=6, rings=4)
    for z in (1.25, 1.6): k.box((0, .1, z), (1.18, .26, .035), "Planks")
    for z in (1.27, 1.62):
        for i in range(5): k.cyl((-.44 + i * .22, .16, z + .12), .1, .015, "Paint", (80, 0, 0), 12, tint=("#e8eef2", "#9ac0d8")[i % 2])
    [k.lathe([(0, 0), (.05, 0), (.07, .08), (.05, .12)], "Paint", 8, (-.4 + i * .2, -.05, .93), tint=CLOTH[i + 2]) for i in range(4)]; k.lathe([(0, 0), (.08, 0), (.11, .1), (.05, .2), (.06, .24)], "Gold", 10, (.45, 0, .93))


@prop
def Desk(k): k.box((0, 0, .76), (1.4, .7, .06), "Planks", bev=.012); [k.box((s * .5, 0, .37), (.34, .62, .73), "Planks", tint="#a87850") for s in S2]; [k.box((s * .5, -.32, z), (.28, .02, .18), "Timber") for s in S2 for z in (.2, .42, .62)]; k.box((-.1, .02, .795), (.34, .26, .008), "Paint", (0, 0, 12), tint="#f0e2b8"); k.box((.32, .1, .83), (.24, .18, .08), "Paint", (0, 0, -15), tint="#7a2f38"); k.box((.32, .1, .90), (.22, .17, .05), "Paint", (0, 0, 5), tint="#35507c"); k.cyl((-.42, .18, .84), .035, .08, "Iron", n=8); k.box((-.40, .18, .96), (.012, .03, .24), "Paint", (0, 20, 0), tint="#ffffff")


@prop
def Counter(k): k.box((0, 0, .5), (2.6, .6, .96), "Planks", tint="#a8784c", grain="z"); k.box((0, -.02, 1.0), (2.8, .76, .07), "Timber", bev=.02, tint="#d8a878"); [k.box((-.95 + i * .95, -.31, .5), (.8, .03, .7), "Timber") for i in range(3)]


@prop
def Bar(k): k.box((0, 0, .52), (5.6, .6, 1.0), "Planks", tint="#8a5c3a", grain="z"); k.box((0, -.05, 1.04), (5.9, .85, .08), "Timber", bev=.025, tint="#e0b080"); [k.box((-2.4 + i * .96, -.31, .52), (.82, .03, .74), "Timber") for i in range(6)]; k.tube([(-2.8, -.5, .2), (2.8, -.5, .2)], .035, "Gold", 8); k.lathe([(.06, 0), (.07, .2), (.03, .3), (.03, .36)], "Gold", 10, (2.1, .05, 1.08)); k.lathe([(0, 0), (.05, 0), (.06, .18), (.02, .24), (.02, .32)], "Crystal", 8, (1.8, .1, 1.08), tint="#4fa060")


@prop
def Keg(k): barrel(k, (0, 0, .62), .42, .95, (90, 0, 0)); [k.beam((s * .3, -.35, .0), (s * .3, .35, .0), .1, .4) for s in S2]; k.cyl((0, -.52, .5), .03, .1, "Gold", (90, 0, 0), 6); k.box((0, -.56, .56), (.03, .03, .1), "Gold")


def barrel(k, c, r, h, rot=(0, 0, 0), tint=None):
    k.lathe([(0, -h * .46), (r * .78, -h * .46), (r * .8, -h / 2), (r * .84, -h / 2), (r * .97, -h * .22), (r, 0), (r * .97, h * .22), (r * .84, h / 2), (r * .8, h / 2), (r * .78, h * .46), (0, h * .46)], "Planks", 16, c, rot, tint or "#b88a5c", cap=False)
    for z in (-.38, -.17, .17, .38): q = r * (1.02 - abs(z) * .36 * 1.05); k.lathe([(q * .99, z * h - .03), (q * 1.012, z * h - .03), (q * 1.012, z * h + .03), (q * .99, z * h + .03)], "Iron", 16, c, rot, cap=False)


@prop
def Barrel(k): barrel(k, (0, 0, .47), .36, .94)


@prop
def FishBarrel(k): barrel(k, (0, 0, .4), .38, .8); [k.ball((k.r.uniform(-.2, .2), k.r.uniform(-.2, .2), .8), .16, "Paint", "#9ac0cc", (1.5, .5, .5), 8, 5, (k.r.uniform(-30, 30), k.r.uniform(-60, 60), k.r.uniform(0, 360))) for _ in range(7)]


@prop
def Crate(k):
    s = .84; k.box((0, 0, s / 2), (s - .06, s - .06, s - .04), "Planks", tint="#c8a070")
    for a in S2:
        for b in S2: k.box((a * (s / 2 - .05), b * (s / 2 - .05), s / 2), (.12, .12, s), "Timber", tint="#e0b88c"); k.box((0, a * (s / 2 - .03), s / 2 + b * (s / 2 - .06)), (s - .1, .08, .12), "Timber", tint="#e0b88c"); k.box((a * (s / 2 - .03), 0, s / 2 + b * (s / 2 - .06)), (.08, s - .1, .12), "Timber", tint="#e0b88c")
    for a in S2: k.beam((-.3, a * .41, .12), (.3, a * .41, .72), .05, .1, tint="#e0b88c")


@prop
def Sack(k): k.lathe([(0, 0), (.24, 0), (.31, .12), (.3, .34), (.2, .5), (.08, .57), (.12, .66), (0, .62)], "Cloth", 12, tint="#d8bf90", fold=lambda a, z: 1 + .06 * math.sin(a * 5 + z * 6), cap=False); k.lathe([(.09, .55), (.11, .57), (.09, .59)], "Timber", 8, cap=False); k.lathe([(0, 0), (.2, 0), (.27, .1), (.24, .26), (.1, .4), (.13, .47), (0, .44)], "Cloth", 10, (.36, .14, 0), tint="#c8a878", fold=lambda a, z: 1 + .06 * math.sin(a * 4), cap=False)


@prop
def Basket(k): k.lathe([(0, .02), (.22, .0), (.3, .3), (.32, .3), (.3, .26), (.2, .06)], "Thatch", 14, cap=False); [k.ball((k.r.uniform(-.16, .16), k.r.uniform(-.16, .16), .3), .085, "Paint", k.r.choice(["#e0483a", "#f0b040", "#8ac050"]), n=8, rings=5) for _ in range(10)]; k.tube([(-.3, 0, .28), (-.22, 0, .5), (0, 0, .6), (.22, 0, .5), (.3, 0, .28)], .02, "Thatch", 5)


@prop
def Pot(k): k.lathe([(0, 0), (.2, 0), (.34, .3), (.3, .6), (.16, .8), (.2, .9), (.16, .9), (.1, .78)], "Paint", 16, tint="#c87850", cap=False); k.lathe([(.335, .36), (.345, .4), (.33, .46)], "Paint", 16, tint="#f0dcb0", cap=False); k.lathe([(0, 0), (.14, 0), (.22, .18), (.16, .4), (.09, .5), (.13, .56)], "Paint", 12, (.48, -.1, 0), tint="#3f8a92", cap=False)


@prop
def PotPlant(k): k.lathe([(0, 0), (.17, 0), (.25, .32), (.28, .34), (.28, .4), (.22, .4), (.2, .34), (0, .34)], "Paint", 14, tint="#b86a48", cap=False); k.leaves((0, 0, .78), .36, 16, .6, 0, "#4f8f3c", "#8ab858", (1, 1, 1.1)); k.tuft(0, 0, .34, .8, .7, 3, k.r.choice(FLOWERS), 2)


@prop
def Carpet(k): k.face([(-1.3, -.9, .012), (1.3, -.9, .012), (1.3, .9, .012), (-1.3, .9, .012)], "Carpet", uv=[(0, 0), (1, 0), (1, 1), (0, 1)], raw=True, n=(0, 0, 1), c=(1, 1, 1))


@prop
def RugRoll(k): [k.cyl((x, 0, .9 - abs(x) * .3), .12, 1.7 - abs(x) * .6, "Carpet", (0, x * 20, 0), 12, tint=c, smooth=True) for x, c in ((-.25, "#ffffff"), (0, "#c8e0ff"), (.24, "#ffe0b0"))]


@variants(4)
def Painting(k, i): k.box((0, -.03, 0), (1.0, .05, .8), "Gold", bev=.015); cell = (8, 9, 10, 11)[i]; u, v = cell % 4 * .25, .75 - cell // 4 * .25; k.face([(-.43, -.062, -.33), (.43, -.062, -.33), (.43, -.062, .33), (-.43, -.062, .33)], "Banner", uv=[(u + .02, v + .02), (u + .23, v + .02), (u + .23, v + .23), (u + .02, v + .23)], raw=True, n=(0, -1, 0), c=(1, 1, 1))


@prop
def Mug(k): k.lathe([(.0, 0), (.05, 0), (.052, .13), (.044, .13), (.044, .11), (0, .11)], "Planks", 10, tint="#c89860", cap=False); k.ball((0, 0, .125), .046, "Paint", "#fff6e0", (1, 1, .5), 8, 4); k.tube([(.05, 0, .1), (.085, 0, .09), (.085, 0, .04), (.05, 0, .03)], .01, "Iron", 5)


@prop
def Plate(k): k.lathe([(0, 0), (.08, 0), (.13, .02), (.08, .012), (0, .012)], "Paint", 14, tint="#e8e4d8", cap=False)


@prop
def FoodSet(k):
    k.lathe([(0, 0), (.16, 0), (.24, .02), (.16, .015), (0, .015)], "Gold", 16, cap=False); k.ball((0, 0, .1), .14, "Paint", "#b8682c", (1.3, .9, .7), 10, 6); [k.ball((.2 * s, .03, .08), .05, "Paint", "#c87838", (1.6, .8, .8), 7, 4) for s in S2]
    for x, y in ((-.5, -.24), (.5, -.24), (-.5, .24), (.5, .24)): k.lathe([(0, 0), (.08, 0), (.12, .015), (.08, .01), (0, .01)], "Paint", 12, (x, y, 0), tint="#e8e4d8", cap=False); k.ball((x + .02, y, .035), .05, "Paint", k.r.choice(["#e0b060", "#7aa848", "#c85a3a"]), (1, 1, .6), 7, 4)
    k.ball((-.34, .05, .06), .08, "Paint", "#d8a050", (1.7, .9, .7), 8, 5); [k.ball((.36 + math.cos(a) * .05, .04 + math.sin(a) * .05, .05 + .03 * (i > 3)), .035, "Paint", "#a03048" if i % 2 else "#7ab048", n=7, rings=4) for i, a in enumerate((0, 1.5, 3, 4.5, .7, 3.6))]; k.lathe([(0, 0), (.06, 0), (.07, .12), (.03, .2), (.035, .25)], "Paint", 10, (.12, .28, 0), tint="#4a7a9a"); k.lathe([(.02, 0), (.05, .01), (.012, .03), (.012, .1), (.04, .13), (.045, .18)], "Gold", 8, (-.18, -.28, 0))


@prop
def TeaSet(k): k.lathe([(0, 0), (.26, 0), (.28, .02), (0, .015)], "Gold", 16, cap=False); k.lathe([(0, .01), (.08, .01), (.11, .08), (.05, .17), (.02, .22), (.03, .25), (0, .28)], "Gold", 12, cap=False); k.tube([(.09, 0, .08), (.16, 0, .12), (.19, 0, .2)], .018, "Gold", 6, r2=.01); k.tube([(-.08, 0, .14), (-.16, 0, .13), (-.15, 0, .05), (-.1, 0, .05)], .01, "Gold", 5); [k.lathe([(0, 0), (.025, 0), (.04, .05), (.035, .05), (0, .02)], "Paint", 8, (math.cos(a) * .2, math.sin(a) * .2, .015), tint="#58b0c0", cap=False) for a in (.8, 2, 4.2, 5.4)]


@variants(3)
def Cushion(k, i): k.lathe([(0, 0), (.3, .0), (.38, .1), (.3, .2), (0, .23)], "Cloth", 14, tint=CLOTH[(i * 2 + 1) % 8], fold=lambda a, z: 1 + .08 * math.cos(a * 4), cap=False); k.ball((0, 0, .225), .03, "Gold", n=6, rings=4)


@prop
def Cushions(k): [k.ball((x, y, z), .36, "Cloth", CLOTH[i], (1, .8, .42), 10, 6, (r, 0, i * 40)) for i, (x, y, z, r) in enumerate(((-.5, 0, .14, 0), (.1, .25, .15, 0), (.55, -.1, .14, 0), (-.15, .42, .4, 60), (.5, .4, .38, 55)))]


@prop
def Candle(k): k.lathe([(0, 0), (.06, 0), (.065, .015), (.02, .02), (.02, .05), (.03, .06)], "Gold", 10, cap=False); k.cyl((0, 0, .12), .02, .13, "Paint", n=8, tint="#f6ecd0"); flame(k, 0, 0, .185, .5)


def flame(k, x, y, z, s=1.0, c="#ffb040"): k.lathe([(0, 0), (.026 * s, .03 * s), (.018 * s, .08 * s), (0, .15 * s)], "Glow", 7, (x, y, z), tint=c, cap=False, jit=0)


@prop
def CandleStand(k):
    k.lathe([(.2, 0), (.2, .04), (.05, .08), (.03, .5), (.05, .55), (.025, .6), (.025, 1.4)], "Gold", 10)
    for a in range(5): x, y = math.cos(a * 1.257) * .22 * (a > -1), math.sin(a * 1.257) * .22; k.tube([(0, 0, 1.2), (x * .7, y * .7, 1.2), (x, y, 1.36)], .014, "Gold", 5); k.cyl((x, y, 1.37), .04, .02, "Gold", n=8); k.cyl((x, y, 1.45), .018, .14, "Paint", n=6, tint="#f6ecd0"); flame(k, x, y, 1.52, .5)


@prop
def HangLantern(k): k.cyl((0, 0, -.2), .01, .42, "Iron", n=5); lantern(k, 0, 0, -.72)


def lantern(k, x, y, z, s=1.0, c="#ffc870"):
    with k.at(x, y, z, s=s):
        k.box((0, 0, 0), (.22, .22, .03), "Iron"); k.box((0, 0, .15), (.15, .15, .26), "Glow", tint=c, jit=0); [k.box((a * .09, b * .09, .15), (.02, .02, .29), "Iron") for a in S2 for b in S2]; k.lathe([(.17, .29), (.03, .42), (.03, .46)], "Iron", 4, rot=(0, 0, 45), smooth=False)


@prop
def WallLantern(k): k.box((0, -.02, .1), (.08, .04, .3), "Iron"); k.tube([(0, 0, .2), (0, -.16, .26), (0, -.3, .2)], .016, "Iron", 5); lantern(k, 0, -.3, -.28)


@prop
def Chandelier(k):
    k.cyl((0, 0, .5), .015, 1.0, "Iron", n=5); k.lathe([(.68, -.03), (.74, -.03), (.74, .05), (.68, .05), (.68, -.03)], "Iron", 20, cap=False, smooth=False); [k.beam((math.cos(a) * .7, math.sin(a) * .7, 0), (-math.cos(a) * .7, -math.sin(a) * .7, 0), .07, .07) for a in (0, 1.57)]
    for i in range(8): a = i * .785; x, y = math.cos(a) * .71, math.sin(a) * .71; k.cyl((x, y, .07), .05, .03, "Gold", n=8); k.cyl((x, y, .15), .024, .15, "Paint", n=6, tint="#f6ecd0"); flame(k, x, y, .23, .7); (k.beam((x, y, 0), (0, 0, .7), .014, .014, "Iron") if i % 2 == 0 else None)


@prop
def Fire(k): [k.cyl((.12 * math.cos(a), .1 * math.sin(a), .09), .055, .62, "Timber", (80, 0, a * 57), 7, tint="#6a4630") for a in (.3, 1.6, 2.7)]; [flame(k, x, y, .08, s, c) for x, y, s, c in ((0, 0, 3.6, "#ff8a20"), (-.14, .02, 2.6, "#ff6a18"), (.15, .03, 2.8, "#ff7a1c"), (.05, -.08, 2.0, "#ffd060"), (-.06, -.06, 1.8, "#ffc850"))]; k.lathe([(0, .05), (.3, .0)], "Lava", 10, scale=(1, .6), cap=False) if 0 else None


@prop
def Cauldron(k): k.lathe([(0, .14), (.2, .16), (.36, .34), (.36, .52), (.29, .66), (.33, .7), (.29, .7), (.27, .62), (0, .62)], "Iron", 16, cap=False); k.cyl((0, 0, .635), .275, .01, "Crystal", n=16, tint="#7fe09a"); [k.cyl((math.cos(a) * .22, math.sin(a) * .22, .1), .03, .22, "Iron", n=6) for a in (.5, 2.6, 4.7)]; [k.ball((math.cos(a) * .14, math.sin(a) * .14, .65), .04, "Crystal", "#b0ffc8", n=7, rings=4) for a in (1, 3, 5)]; [flame(k, .12 * math.cos(a), .12 * math.sin(a), 0, 1.1) for a in (0, 2, 4)]


@prop
def Globe(k): k.lathe([(.22, 0), (.22, .04), (.04, .1), (.03, .6)], "Timber", 10); k.ball((0, 0, .95), .28, "Paint", "#5a9ab0", n=14, rings=8); [k.ball((math.cos(a) * .1, math.sin(a) * .1, .95 + z), .23, "Paint", "#a8b070", (1, 1, .8), 8, 5) for a, z in ((1, .05), (3.4, -.06), (5, .1))]; k.lathe([(.31, -.02), (.34, -.02), (.34, .02), (.31, .02), (.31, -.02)], "Gold", 18, (0, 0, .95), (66, 0, 0), cap=False)


@prop
def Telescope(k): [k.beam((math.cos(a) * .4, math.sin(a) * .4, 0), (0, 0, 1.2), .05, .05) for a in (.5, 2.6, 4.7)]; k.tube([(0, .5, 1.05), (0, -.1, 1.38)], .07, "Gold", 10); k.tube([(0, -.1, 1.38), (0, -.8, 1.76)], .1, "Gold", 12); k.tube([(0, -.8, 1.76), (0, -.86, 1.79)], .125, "Iron", 12)


@prop
def Scale(k): k.cyl((0, 0, .01), .09, .02, "Gold", n=10); k.cyl((0, 0, .17), .01, .32, "Gold", n=6); k.box((0, 0, .32), (.4, .015, .02), "Gold", (0, 6, 0)); [(k.cyl((s * .19, 0, .22 - s * .02), .003, .2, "Gold", n=4), k.lathe([(0, 0), (.08, .025)], "Gold", 10, (s * .19, 0, .11 - s * .02), cap=False)) for s in S2]


@prop
def ArmorStand(k):
    k.box((0, 0, .05), (.6, .6, .1), "Timber", bev=.02); k.cyl((0, 0, .7), .04, 1.3, "Timber", n=8); k.lathe([(.16, .85), (.2, 1.0), (.25, 1.3), (.22, 1.5), (.08, 1.56)], "Steel", 14, scale=(1, .72), cap=False); k.lathe([(.26, .55), (.2, .88)], "Steel", 14, scale=(1, .76), cap=False, fold=lambda a, z: 1 + .05 * math.cos(a * 8)); k.lathe([(.11, 1.58), (.14, 1.66), (.14, 1.8), (.08, 1.92), (0, 1.95)], "Steel", 12, cap=False); k.box((0, -.135, 1.74), (.18, .03, .03), "Paint", tint="#101014"); k.lathe([(.0, 0), (.05, .08), (.03, .3), (0, .42)], "Cloth", 7, (0, .05, 1.9), (-28, 0, 0), tint="#b02c38", cap=False)
    for s in S2: k.ball((s * .29, 0, 1.45), .13, "Steel", scale=(1, .9, .8), n=10, rings=6); k.tube([(s * .33, 0, 1.38), (s * .38, -.03, 1.1), (s * .34, -.14, .9)], .06, "Steel", 8, r2=.05); k.tube([(s * .12, 0, .55), (s * .13, 0, .1)], .08, "Steel", 8, r2=.07)


@prop
def WeaponRack(k):
    k.box((0, .05, 1.0), (1.5, .06, 1.5), "Planks", tint="#8a6442"); [k.box((0, -.02, z), (1.6, .1, .1), "Timber") for z in (.5, 1.45)]; [k.box((s * .76, 0, .9), (.1, .16, 1.8), "Timber") for s in S2]
    for i in range(3): x = -.5 + i * .3; k.box((x, -.09, 1.15), (.07, .018, 1.0), "Steel", taper=.5); k.box((x, -.09, .62), (.24, .04, .05), "Gold"); k.cyl((x, -.09, .5), .02, .2, "Timber", n=6); k.ball((x, -.09, .38), .035, "Gold", n=6, rings=4)
    k.cyl((.38, -.1, 1.0), .022, 1.6, "Timber", n=6); k.extrude([(.38, 1.35), (.66, 1.25), (.7, 1.5), (.66, 1.75), (.38, 1.65)], -.12, -.09, "Steel"); k.cyl((.1 + .5, -.1, .55), .2, .05, "Planks", (90, 0, 0), 14, tint="#a03c38"); k.ball((.6, -.13, .55), .06, "Gold", n=8, rings=4)


@prop
def Anvil(k): k.cyl((0, 0, .26), .27, .52, "Bark", n=12, r2=.25); k.box((0, 0, .57), (.34, .24, .1), "Iron"); k.box((0, 0, .68), (.2, .15, .14), "Iron"); k.box((0, 0, .8), (.52, .22, .13), "Iron", bev=.015); k.lathe([(.085, 0), (.06, .2), (.01, .34)], "Iron", 8, (-.25, 0, .81), (0, -90, 0)); k.box((.12, 0, .9), (.34, .05, .03), "Glow", (0, 0, 20), tint="#ff7020")


@prop
def Forge(k): k.box((0, 0, .45), (1.8, 1.3, .9), "Brick", bev=.03); k.box((0, 0, .93), (1.9, 1.4, .08), "Flagstone", bev=.02); k.box((0, -.05, .98), (1.2, .8, .05), "Lava", jit=0); k.extrude([(-.95, 1.9), (.95, 1.9), (.5, 3.0), (-.5, 3.0)], -.5, .65, "Brick"); [k.box((s * .82, .5, 1.45), (.2, .25, 1.0), "Brick") for s in S2]; [flame(k, x, y, .98, s, "#ff8a20") for x, y, s in ((-.3, 0, 2.2), (.1, .1, 3), (.35, -.1, 2))]; k.extrude([(1.0, .5), (1.7, .35), (1.7, .95), (1.0, .7)], -.25, .25, "Cloth", "#8a5a3c"); k.cyl((.95, 0, .6), .05, .3, "Iron", (0, 90, 0), 8)


@prop
def Bucket(k): k.lathe([(0, .02), (.13, 0), (.18, .32), (.165, .32), (.15, .2), (0, .2)], "Planks", 12, cap=False); k.cyl((0, 0, .22), .15, .01, "Water", n=12); [k.lathe([(q, z), (q + .006, z + .02), (q + .002, z + .04)], "Iron", 12, cap=False) for q, z in ((.145, .06), (.175, .26))]; k.tube([(-.18, 0, .3), (-.13, 0, .46), (0, 0, .52), (.13, 0, .46), (.18, 0, .3)], .01, "Iron", 4)


@prop
def Millstone(k): k.cyl((0, 0, .3), .85, .6, "Planks", n=18, tint="#a88058"); k.cyl((0, 0, .7), .72, .2, "Flagstone", n=20); k.cyl((0, 0, .92), .7, .2, "Flagstone", n=20); k.cyl((0, 0, 2.2), .12, 2.6, "Timber", n=8); k.lathe([(.5, 3.2), (.55, 3.2), (.55, 3.4), (.5, 3.4)], "Timber", 16, cap=True); k.lathe([(.12, 1.1), (.4, 1.6), (.42, 1.6)], "Planks", 4, rot=(0, 0, 45), smooth=False, cap=False)


@prop
def Bell(k): k.beam((-1.6, 0, 1.0), (1.6, 0, 1.0), .2, .24); k.lathe([(.0, .9), (.2, .88), (.34, .7), (.42, .3), (.62, .0), (.66, -.06), (.58, -.04), (.36, .3)], "Gold", 18, cap=False); k.cyl((0, 0, .1), .03, .7, "Iron", n=6); k.ball((0, 0, -.2), .1, "Iron", n=8, rings=5); k.cyl((0, 0, .95), .08, .2, "Iron", n=8); k.tube([(0, 0, -.2), (0, 0, -2.0)], .015, "Cloth", 5)


@prop
def Altar(k): k.box((0, 0, .5), (2.4, .9, 1.0), "Marble", bev=.03); k.box((0, 0, 1.04), (2.7, 1.1, .1), "Marble", bev=.02); k.box((0, 0, 1.1), (.8, 1.14, .02), "Cloth", tint="#a02434"); k.face([(-.4, -.58, .5), (.4, -.58, .5), (.4, -.58, 1.1), (-.4, -.58, 1.1)], "Cloth", "#a02434", n=(0, -1, 0)); [(k.cyl((s * 1.0, 0, 1.25), .03, .3, "Gold", n=8), flame(k, s * 1.0, 0, 1.4, 1)) for s in S2]; k.lathe([(.07, 0), (.03, .05), (.03, .15), (.1, .22), (.11, .34)], "Gold", 12, (0, 0, 1.1))


@prop
def Statue(k):
    k.box((0, 0, .3), (1.1, 1.1, .6), "Marble", bev=.05); k.box((0, 0, .66), (.9, .9, .12), "Marble", bev=.03); figure(k, dict(robe="#ffffff", trim="#ffffff", hair="long", hairc="#ffffff", skin="#ffffff", mat="Marble", pose="pray", z=.72, s=1.25))
    for s in S2:
        for i in range(7): a = (20 + i * 15) * D2R; L = 1.25 - i * .1; k.box((s * (.18 + math.cos(a) * L / 2), .28, 2.15 + math.sin(a) * L / 2 - .1 * i), (L, .05, .15), "Marble", (0, -s * math.degrees(a), 0), taper=1)


@prop
def Throne(k): k.box((0, 0, .1), (1.5, 1.2, .2), "Flagstone", bev=.03); k.box((0, 0, .42), (1.0, .8, .44), "Gold", bev=.03); k.box((0, -.05, .68), (.86, .74, .12), "Cloth", tint="#a02038", bev=.04); k.extrude([(-.52, .2), (.52, .2), (.56, 1.9), (.3, 2.15), (0, 2.5), (-.3, 2.15), (-.56, 1.9)], .35, .5, "Gold"); k.box((0, .33, 1.35), (.74, .06, 1.2), "Cloth", tint="#a02038", bev=.03); [(k.box((s * .5, -.02, .92), (.14, .76, .1), "Gold", bev=.02), k.box((s * .5, -.34, .68), (.1, .1, .5), "Gold"), k.ball((s * .5, -.36, 1.0), .09, "Gold", n=8, rings=5), k.ball((s * .55, .42, 2.0), .09, "Crystal", "#ff5a6a", n=8, rings=5)) for s in S2]; k.ball((0, .42, 2.3), .1, "Crystal", "#6ab0ff", n=8, rings=5)


@prop
def QuestBoard(k):
    for s in S2: k.box((s * 1.05, 0, 1.15), (.14, .14, 2.3), "Timber")
    k.box((0, 0, 1.45), (2.0, .08, 1.3), "Planks"); roof(k, .5, 2.2, 2.2, .35, "Shingle", eave=.15, gab=.1, rot=True, finial=False, segs=1, barge=False)
    for i in range(11): x, z = k.r.uniform(-.8, .8), k.r.uniform(1.0, 1.9); k.box((x, -.05 - i * .002, z), (.26, .004, .32), "Paint", (0, k.r.uniform(-9, 9), 0), tint=k.r.choice(["#f4e6bc", "#e8d4a0", "#fff4d4"])); k.ball((x, -.06 - i * .002, z + .13), .018, "Paint", "#c03030", n=5, rings=3); [k.box((x, -.055 - i * .002, z + .05 - q * .05), (.17, .003, .012), "Paint", tint="#6a5030") for q in range(3)]


@variants(4)
def WallBanner(k, i):
    u, v = i * .25, 0; k.cyl((0, -.12, 0), .03, 1.3, "Gold", (0, 90, 0), 8); [k.ball((s * .67, -.12, 0), .05, "Gold", n=6, rings=4) for s in S2]; w, h = 1.05, 2.1
    def f(a, b): x = (a - .5) * w; cut = .35 * abs(a - .5) * 2 if b > .99 else 0; return (x, -.12 - .035 * math.sin(a * 9) * b, -.02 - b * (h - .35) - (.35 - cut if b > .99 else 0))
    k.cloth(f, 8, 8, "Banner", "#ffffff", uv=lambda a, b: (0, 0)); n = 4 * 64; base = len(k.U) - n; q = 0
    for j in range(8):
        for x in range(8):
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                uu, vv = (x + du) / 8, (j + dv) / 8; vv2 = .5 + (vv - .42) * (h / w) * .5 / .5 * .5 * 1.15; k.U[base + q] = (u + .015 + uu * .22, .235 - min(.97, max(.06, vv2)) * .22); q += 1


# =========================================================================== กลางแจ้ง: เมือง
@variants(8)
def SignHang(k, i): k.tube([(0, 0, .1), (0, -1.15, .1)], .028, "Iron", 6); k.tube([(0, 0, -.35), (0, -.3, -.02), (0, -.7, .1)], .018, "Iron", 5); k.box((0, -.72, -.42), (.06, .9, .9), "Timber", bev=.015); [k.cyl((0, y, .03), .01, .14, "Iron", n=4) for y in (-.4, -1.04)]; u, v = i % 4 * .25, .75 - i // 4 * .25; [k.face([(s * .034, -.72 - .42 * s * -1 * 1, -.84), (s * .034, -.72 + .42 * s * -1 * 1, -.84), (s * .034, -.72 + .42 * s * -1, 0), (s * .034, -.72 - .42 * s * -1, 0)][::-1], "Signs", uv=[(u + .004, v + .004), (u + .246, v + .004), (u + .246, v + .246), (u + .004, v + .246)][::-1] if 0 else [(u + .246, v + .246), (u + .004, v + .246), (u + .004, v + .004), (u + .246, v + .004)], raw=True, c=(1, 1, 1)) for s in S2]


@prop
def LampPost(k): k.lathe([(.24, 0), (.24, .12), (.14, .2), (.1, .5), (.06, .6), (.05, 2.9), (.09, 2.95), (.05, 3.0)], "Iron", 10); k.tube([(0, 0, 2.9), (0, 0, 3.3), (0, -.3, 3.5), (0, -.6, 3.35)], .03, "Iron", 6); lantern(k, 0, -.6, 2.78, 1.25); k.tube([(0, 0, 2.5), (0, -.25, 2.75), (0, -.45, 3.42)], .018, "Iron", 5); k.tuft(0, .0, 2.2, .7, .55, 3, "#f0a0b8", 2); k.lathe([(0, 0), (.14, .05), (.2, .2)], "Thatch", 9, (0, 0, 2.05), cap=False)


@prop
def LampShort(k): k.lathe([(.1, 0), (.05, .1), (.04, .9), (.08, .95)], "Iron", 8); lantern(k, 0, 0, .96, 1.3)


@prop
def Brazier(k): [k.beam((math.cos(a) * .35, math.sin(a) * .35, 0), (math.cos(a) * .12, math.sin(a) * .12, 1.0), .05, .05, "Iron") for a in (.5, 2.6, 4.7)]; k.lathe([(.05, .9), (.3, 1.05), (.4, 1.25), (.36, 1.25), (.25, 1.1), (0, 1.1)], "Iron", 14, cap=False); k.lathe([(0, 1.2), (.33, 1.14)], "Lava", 12, cap=False, jit=0); [flame(k, x, y, 1.14, s, c) for x, y, s, c in ((0, 0, 3.6, "#ff8a20"), (-.14, .08, 2.6, "#ff6a18"), (.13, .08, 2.7, "#ff7a1c"), (.04, -.12, 2.2, "#ffd060"))]


@prop
def Fountain(k):
    """น้ำพุกลางจัตุรัส เส้นผ่านศูนย์กลาง 11 ม."""
    for i in range(3): r = 6.6 - i * .45; k.lathe([(r, -.3), (r, .18 + i * .18), (0, .18 + i * .18)], "Flagstone", 24, smooth=False, cap=False)
    k.lathe([(5.3, .5), (5.45, .55), (5.3, 1.1), (5.5, 1.16), (5.5, 1.32), (4.9, 1.32), (4.9, 1.1), (4.95, .55)], "Marble", 32, cap=False, smooth=False); k.cyl((0, 0, 1.0), 4.95, .02, "Water", n=32); k.lathe([(1.7, .5), (1.6, 1.3), (1.0, 1.6), (.65, 2.0), (.6, 2.9), (.9, 3.1)], "Marble", 20, cap=False); k.lathe([(.5, 3.0), (1.6, 3.25), (2.3, 3.6), (2.4, 3.75), (2.2, 3.75), (0, 3.55)], "Marble", 24, cap=False); k.cyl((0, 0, 3.66), 2.2, .02, "Water", n=24); k.lathe([(.5, 3.5), (.35, 4.2), (.3, 4.8), (.5, 5.0)], "Marble", 14, cap=False); k.lathe([(.3, 4.9), (.9, 5.05), (1.15, 5.3), (1.0, 5.3), (0, 5.15)], "Marble", 18, cap=False)
    with k.at(0, 0, 5.2, s=.9): figure(k, dict(robe="#f2d890", trim="#ffffff", hair="long", hairc="#ffe8a0", skin="#ffe8b0", mat="Gold", pose="raise", z=0, s=1.0))
    for i in range(12): a = i * math.pi / 6; c, s = math.cos(a), math.sin(a); k.tube([(c * 2.3, s * 2.3, 3.7), (c * 2.8, s * 2.8, 3.65), (c * 3.3, s * 3.3, 3.0), (c * 3.6, s * 3.6, 2.0), (c * 3.75, s * 3.75, 1.0)], .05, "Falls", 5, "#e8fbff", r2=.1)
    for i in range(6): a = i * math.pi / 3; c, s = math.cos(a), math.sin(a); k.tube([(c * 1.1, s * 1.1, 5.28), (c * 1.4, s * 1.4, 5.1), (c * 1.65, s * 1.65, 4.4), (c * 1.75, s * 1.75, 3.66)], .035, "Falls", 5, "#e8fbff", r2=.06)
    for i in range(8): a = (i + .5) * math.pi / 4; k.box((math.cos(a) * 5.2, math.sin(a) * 5.2, 1.5), (.5, .5, .4), "Marble", (0, 0, math.degrees(a)), bev=.05); k.ball((math.cos(a) * 5.2, math.sin(a) * 5.2, 1.85), .22, "Gold", n=10, rings=6)


@prop
def SmallFountain(k): k.lathe([(1.5, 0), (1.5, .45), (1.6, .5), (1.6, .58), (1.35, .58), (1.35, .3), (0, .3)], "Marble", 8, cap=False, smooth=False); k.cyl((0, 0, .46), 1.36, .01, "Water", n=8); k.lathe([(.25, .3), (.14, .8), (.5, .95), (.62, 1.1), (.5, 1.1), (0, 1.0)], "Marble", 16, cap=False); k.cyl((0, 0, 1.06), .5, .01, "Water", n=12); [k.tube([(math.cos(a) * .55, math.sin(a) * .55, 1.1), (math.cos(a) * .8, math.sin(a) * .8, .95), (math.cos(a) * .9, math.sin(a) * .9, .46)], .02, "Falls", 4, "#e8fbff", r2=.035) for a in [i * .785 for i in range(8)]]; k.tube([(0, 0, 1.05), (0, 0, 1.5)], .03, "Falls", 5, "#e8fbff")


@prop
def Well(k):
    k.lathe([(1.0, -.2), (1.0, .85), (1.1, .88), (1.1, 1.0), (.75, 1.0), (.75, .2), (0, .2)], "Fieldstone", 14, cap=False, smooth=False); k.cyl((0, 0, .5), .76, .02, "Water", n=14); [k.box((s * .95, 0, 1.6), (.16, .16, 2.0), "Timber") for s in S2]; k.cyl((0, 0, 2.0), .1, 1.8, "Timber", (0, 90, 0), 8); k.cyl((0, 0, 1.6), .012, .8, "Cloth", n=4); roof(k, 1.9, 2.0, 2.55, .9, "Shingle", "#c89880", eave=.3, gab=.3, rot=True, segs=2)
    with k.at(0, 0, 1.0): k.lathe([(0, 0), (.13, 0), (.17, .28)], "Planks", 10, cap=False)


def stall(k, i, goods):
    c = [("#c84438", "#f6ecd8"), ("#3a78b0", "#f6ecd8"), ("#4a9458", "#f4e8b8"), ("#e0983a", "#fff4dc"), ("#7a50a0", "#f0e4f4")][i % 5]; W, D = 3.4, 2.2; legs(k, W, D, 2.5, .1); [k.box((s * (W / 2 - .1), D / 2 - .1, 2.7), (.1, .1, .5), "Timber") for s in S2]
    f = lambda u, v: ((u - .5) * (W + .5), -D / 2 - .5 + v * (D + .8), 2.25 + .75 * v - .10 * math.sin(v * math.pi) - .03 * math.cos(u * 4 * math.pi)); k.cloth(f, 14, 6, "Fabric", stripe=c); k.cloth(lambda u, v: (f(u, 0)[0], f(u, 0)[1] - .01, f(u, 0)[2] - .3 * v * (.6 + .4 * abs(math.sin(u * 14 * math.pi)))), 28, 1, "Fabric", stripe=[x for x in c for _ in (0, 1)])
    k.box((0, -.55, .45), (W - .2, .8, .86), "Planks", tint="#b88a5c", grain="z")
    with k.at(0, -.6, .92, pitch=14): k.box((0, 0, 0), (W - .1, 1.0, .05), "Planks"); goods(k, W - .3)
    k.prop("NPC_Merchant", 0, .6, 0); k.box((W / 2 - .2, .7, .4), (.6, .5, .8), "Planks"); return k


def g_fruit(k, W):
    cs = ["#e0402c", "#f0a028", "#8ac040", "#f0d040", "#8a3a78"]; n = 5
    for i in range(n):
        x = -W / 2 + W * (i + .5) / n; k.box((x, 0, .07), (W / n - .05, .9, .1), "Planks", tint="#d8b080"); k.box((x, -.44, .1), (W / n - .05, .03, .16), "Timber"); k.box((x - W / n / 2 + .03, 0, .1), (.03, .9, .16), "Timber")
        for a in range(4):
            for b in range(6): k.ball((x - .2 + a * .135 + k.r.uniform(-.01, .01), -.36 + b * .145, .16 + k.r.uniform(0, .05)), .075, "Paint", cs[i], n=7, rings=4)


def g_fish(k, W):
    k.box((0, 0, .06), (W, .94, .08), "Snow")
    for i in range(9): x = -W / 2 + .2 + i * W / 9.2; c = ("#9cc4d4", "#e08a70", "#c8d0d4")[i % 3]; k.ball((x, .0, .14), .1, "Paint", c, (.9, 3.0, .7), 8, 6); k.extrude([(x - .1, .1), (x + .1, .1), (x, .14)], .28, .42, "Paint", c); k.ball((x + .04, -.22, .19), .016, "Paint", "#101010", n=5, rings=3)


def g_cloth(k, W):
    for i in range(8): x = -W / 2 + .2 + i * W / 8.2; k.cyl((x, 0, .12), .11, .86, "Cloth", (90, 0, 0), 10, tint=CLOTH[i]); k.cyl((x + .1, 0, .28), .1, .8, "Cloth", (90, 0, 0), 10, tint=CLOTH[(i + 3) % 8]) if i % 2 else None


def g_pots(k, W):
    for i in range(7):
        for b in range(2): x = -W / 2 + .25 + i * W / 7.2; s = k.r.uniform(.8, 1.2); k.lathe([(0, 0), (.07 * s, 0), (.13 * s, .12 * s), (.06 * s, .27 * s), (.08 * s, .32 * s)], "Paint", 10, (x, -.2 + b * .42, .03), (-14, 0, 0), tint=CLOTH[(i * 3 + b) % 8])


def g_magic(k, W):
    k.box((0, 0, .035), (W, .96, .02), "Cloth", tint="#4a3070")
    for i in range(8): x = -W / 2 + .2 + i * W / 8.2; c = ["#7ae0ff", "#ff8ad0", "#a0ff9a", "#ffd86a"][i % 4]; (k.lathe([(.05, 0), (.08, .1), (.05, .25), (0, .34)], "Crystal", 5, (x, .15, .04), tint=c, smooth=False) if i % 2 else k.ball((x, .1, .14), .1, "Crystal", c, n=10, rings=6)); k.box((x, -.25, .07), (.2, .26, .06), "Paint", (0, 0, i * 9), tint=CLOTH[i])


for i, g in enumerate((g_fruit, g_fish, g_cloth, g_pots, g_magic)): reg(f"Stall{i}", lambda i=i, g=g: stall(Kit(f"Stall{i}", 200 + i), i, g))


@prop
def Cart(k):
    k.box((0, 0, .8), (1.3, 2.3, .08), "Planks", grain="y"); [k.box((s * .65, 0, 1.0), (.05, 2.3, .36), "Planks", grain="y") for s in S2]; k.box((0, 1.15, 1.0), (1.3, .05, .36), "Planks"); [k.beam((s * .5, -1.1, .75), (s * .36, -2.9, .6), .08, .08) for s in S2]; k.cyl((0, .2, .6), .05, 1.7, "Timber", (0, 90, 0), 8)
    for s in S2:
        with k.at(s * .82, .2, .6, roll=90): k.lathe([(.52, -.05), (.6, -.05), (.6, .05), (.52, .05), (.52, -.05)], "Timber", 18, cap=False); k.cyl((0, 0, 0), .1, .18, "Timber", n=10); [k.beam((0, 0, 0), (math.cos(a) * .54, math.sin(a) * .54, 0), .05, .05) for a in [i * .785 for i in range(8)]]
    for x, y, z, c in ((-.3, .5, 1.1, "#d8bf90"), (.3, .6, 1.1, "#c8a878"), (0, 0, 1.08, "#d8bf90"), (-.3, -.5, 1.06, "#e0cca0")): k.ball((x, y, z), .32, "Cloth", c, (1, 1.1, .85), 10, 6)


@prop
def Notice(k): k.box((0, 0, 1.1), (.14, .14, 2.4), "Timber"); [k.extrude([(s * .0, z - .14), (s * .95, z - .14), (s * 1.12, z), (s * .95, z + .14), (s * .0, z + .14)], -.12, -.06, "Planks", "#d8a870") for s, z in ((1, 2.0), (-1, 1.65), (1, 1.3))]; k.lathe([(.1, 2.3), (.14, 2.34), (0, 2.5)], "Timber", 4, rot=(0, 0, 45), smooth=False)


@prop
def Bunting(k):
    """ธงราวข้ามถนน ยาว 12 ม. ยึดที่ z = 0 ตรงปลาย"""
    L = 12; f = lambda u: ((u - .5) * L, 0, -1.3 * 4 * u * (1 - u)); k.tube([f(i / 16) for i in range(17)], .018, "Cloth", 4, "#e8dcc0")
    for i in range(24): a, b = f((i + .15) / 24), f((i + .85) / 24); m = [(a[0] + b[0]) / 2, .03, (a[2] + b[2]) / 2 - .48]; k.face([a, m, b], "Cloth", tint=CLOTH[i % 8], uv=[(0, 0), (.2, .4), (.4, 0)], n=(0, -1, 0))


@prop
def LanternString(k):
    L = 12; f = lambda u: ((u - .5) * L, 0, -1.1 * 4 * u * (1 - u)); k.tube([f(i / 16) for i in range(17)], .014, "Iron", 4)
    for i in range(9): p = f((i + .5) / 9); c = ["#ffb860", "#ff8a70", "#ffe08a"][i % 3]; k.lathe([(0, -.42), (.1, -.4), (.17, -.25), (.1, -.1), (0, -.08)], "Glow", 10, p, tint=c, cap=False, jit=0); k.cyl((p[0], 0, p[2] - .08), .05, .03, "Gold", n=8)


@prop
def Laundry(k):
    L = 6; f = lambda u: ((u - .5) * L, 0, -.25 * 4 * u * (1 - u)); k.tube([f(i / 8) for i in range(9)], .012, "Cloth", 4, "#d8ccb0")
    for i, (u, w, h, c) in enumerate(((.12, .6, .8, "#f4eee0"), (.27, .5, .6, "#6a9ac0"), (.42, .8, 1.0, "#f4eee0"), (.6, .5, .7, "#c8584a"), (.75, .6, .5, "#e0b858"), (.89, .4, .7, "#8ab078"))): x, _, z = f(u); k.cloth(lambda a, b, x=x, z=z, w=w, h=h: (x + (a - .5) * w, .05 * math.sin(a * 6 + b * 3) * b, z - b * h), 5, 4, "Cloth", c)


@variants(2)
def FlagPole(k, i):
    k.lathe([(.2, 0), (.2, .3), (.07, .4), (.05, 7)], "Timber", 8); k.ball((0, 0, 7.1), .12, "Gold", n=8, rings=5); u = .25 * i; k.cloth(lambda a, b: (.06 + a * 2.6, .16 * math.sin(a * 6) * a, 6.8 - b * 1.5 * (1 - .15 * a) - .25 * a), 12, 5, "Banner", "#ffffff", uv=lambda a, b: (u + .012 + a * .226, .235 - b * .22)); n = 4 * 60
    for j in range(n): a, b = k.U[-1 - j]; k.U[-1 - j] = (a, b)


@prop
def FenceWood(k): [k.box((x, 0, .55), (.13, .13, 1.2), "Timber", tint="#d8b890") for x in (-1.45, 0, 1.45)]; [k.beam((-1.5, -.02, z), (1.5, .02, z + k.r.uniform(-.06, .06)), .06, .13, tint="#d8b890") for z in (.45, .9)]


@prop
def StoneWallLow(k): k.box((0, 0, .35), (3.0, .5, 1.0), "Fieldstone", bev=.06); k.box((0, 0, .9), (3.04, .6, .14), "Flagstone", bev=.03)


@prop
def FlowerBed(k): k.box((0, 0, .2), (2.6, 1.0, .46), "Flagstone", bev=.04); k.box((0, 0, .43), (2.4, .8, .04), "Dirt"); [k.tuft(-1.0 + i * .33, k.r.uniform(-.25, .25), .42, .7, .62, 3, FLOWERS[i % 6], 2) for i in range(7)]; [k.tuft(-.9 + i * .45, k.r.uniform(-.3, .3), .42, .6, .4, 2, "#8ab850", 2) for i in range(5)]


@prop
def Gazebo(k):
    k.lathe([(4, -.5), (4, .3), (0, .3)], "Marble", 8, smooth=False, cap=False); k.lathe([(4.5, -.5), (4.5, .12), (4, .12)], "Marble", 8, smooth=False, cap=False); k.lathe([(0, .315), (3.4, .315)], "Flagstone", 8, cap=False, smooth=False, rot=(0, 0, 0))
    for i in range(8): a = i * math.pi / 4; column(k, math.cos(a) * 3.4, math.sin(a) * 3.4, .3, 3.6, "Marble", .17)
    k.lathe([(3.75, 3.9), (3.75, 4.25), (3.3, 4.25), (3.3, 3.9), (3.75, 3.9)], "Marble", 8, cap=False, smooth=False); k.lathe([(4.0, 4.2), (3.5, 4.9), (2.4, 5.8), (1.2, 6.6), (.4, 7.6), (.05, 8.6)], "RoofTile", 24, tint="#58a898", cap=False); k.lathe([(3.6, 4.2), (0, 6.2)], "Planks", 16, cap=False, tint="#e8d8b8") ; k.ball((0, 0, 8.7), .2, "Gold", n=10, rings=6)
    for i in range(8): a = i * math.pi / 4 + .39; k.tuft(math.cos(a) * 3.5, math.sin(a) * 3.5, 3.2, 1.2, 1, 0, "#6aa84c", 2)


@prop
def WindmillBlades(k):
    """แกนหมุน = แกน y ผ่านจุดยึด"""
    k.cyl((0, -.1, 0), .42, .7, "Timber", (90, 0, 0), 12); k.lathe([(.3, 0), (.2, .25), (0, .35)], "Iron", 10, (0, -.45, 0), (90, 0, 0))
    for i in range(4):
        with k.at(roll=i * 90 + 12):
            k.beam((0, -.2, 0), (0, -.2, 6.6), .2, .2); [k.beam((.05, -.2, 1.3 + j * .65), (1.55, -.3, 1.3 + j * .65), .06, .06) for j in range(9)]; k.beam((1.5, -.3, 1.3), (1.5, -.3, 6.5), .07, .07); k.cloth(lambda u, v: (.12 + u * 1.35, -.24 - .09 * u - .07 * math.sin(u * 3.1) * math.sin(v * 3.1), 1.35 + v * 5.1), 4, 10, "Cloth", "#f4ead0")


@prop
def WaterWheel(k):
    """แกนหมุน = แกน y รัศมี 2.9 ม."""
    k.cyl((0, 0, 0), .3, 1.6, "Timber", (90, 0, 0), 12)
    for y in (-.6, .6):
        k.lathe([(2.45, -.05), (2.8, -.05), (2.8, .05), (2.45, .05), (2.45, -.05)], "PlanksGrey", 24, (0, y, 0), (90, 0, 0), cap=False, smooth=False); [k.beam((0, y, 0), (math.cos(a) * 2.6, y, math.sin(a) * 2.6), .14, .16) for a in [i * .785 for i in range(8)]]
    for i in range(16): a = i * 22.5; k.box((math.cos(a * D2R) * 2.65, 0, math.sin(a * D2R) * 2.65), (.55, 1.2, .07), "PlanksGrey", (0, -a - 14, 0), grain="y")


@prop
def HayBale(k): k.box((0, 0, .4), (1.3, .8, .8), "Thatch", bev=.06); [k.box((x, 0, .4), (.04, .83, .83), "Cloth", tint="#a8743c") for x in (-.35, .35)]


@prop
def HayPile(k): k.lathe([(1.7, 0), (1.5, .6), (.9, 1.3), (.3, 1.7), (0, 1.8)], "Thatch", 14, fold=lambda a, z: 1 + .07 * math.sin(a * 5 + z * 3), cap=False); k.cyl((.9, -.5, 1.2), .025, 2.0, "Timber", (18, 10, 0), 6)


@variants(3)
def CropRow(k, i):
    """แปลงปลูก 3x8 ม.: ข้าวสาลี กะหล่ำ ฟักทอง"""
    for r in range(3):
        x = -1 + r; k.extrude([(x - .42, -.1), (x + .42, -.1), (x + .22, .2), (x - .22, .2)], -4, 4, "Dirt", "#b89070"); n = (15, 9, 6)[i]
        for j in range(n):
            y = -3.8 + 7.6 * j / (n - 1)
            if i == 0: k.tuft(x + k.r.uniform(-.08, .08), y, .12, 1.0, 1.15, 2, "#f0c860", 2)
            if i == 1: k.ball((x, y, .34), .2, "Paint", "#9ac868", n=8, rings=5); k.leaves((x, y, .28), .32, 5, .55, 0, "#5f9a48", "#a8d078", (1, 1, .5))
            if i == 2: k.lathe([(0, .0), (.2, .02), (.3, .2), (.2, .38), (0, .34)], "Paint", 14, (x + k.r.uniform(-.1, .1), y, .15), tint="#f08a28", fold=lambda a, z: 1 + .09 * math.cos(a * 7), cap=False); k.cyl((x, y, .54), .03, .12, "Timber", n=5); k.leaves((x + .2, y + .35, .3), .35, 4, .6, 0, "#5f8f3c", None, (1, 1, .4))


@prop
def Scarecrow(k): k.beam((0, 0, 0), (0, 0, 2.0), .08, .08); k.beam((-.8, 0, 1.45), (.8, 0, 1.45), .07, .07); k.lathe([(.32, .7), (.24, 1.1), (.28, 1.45), (.1, 1.55)], "Cloth", 10, tint="#a8603c", fold=lambda a, z: 1 + .06 * math.sin(a * 5)); [k.tube([(s * .2, 0, 1.45), (s * .7, 0, 1.43)], .1, "Cloth", 7, "#a8603c", r2=.12) for s in S2]; k.ball((0, 0, 1.78), .18, "Cloth", "#e0c890"); k.lathe([(.38, 1.86), (.2, 1.92), (.15, 2.1), (0, 2.25)], "Thatch", 12, cap=False)


# =========================================================================== ท่าเรือ
def hull(k, L, W, H, m="Planks", tint=None, sheer=.5, n=14, deck=None):
    def sec(t): w = W / 2 * (math.sin(min(1, (t * 1.0 + .12)) * math.pi * .5) if t < .5 else math.cos(max(0, (t - .55) / .45) * math.pi / 2) ** .7); return w, H * (1 + sheer * (2 * t - 1) ** 2)
    prof = [(0, 0), (.45, .06), (.78, .3), (.95, .62), (1, 1)]; R = []
    for i in range(n + 1):
        t = i / n; w, h = sec(t); y = L / 2 - t * L; R.append([(s * u * max(w, .02), y - (v * .5 if t > .9 else 0), v * h) for s, ps in ((-1, prof[::-1]), (1, prof[1:])) for u, v in ps])
    col = k.col(tint)
    for i in range(n):
        for j in range(len(R[0]) - 1):
            q = [R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1]]; c = (sum(p[0] for p in q) / 4, 0, sum(p[2] for p in q) / 4 - H * .6); k.face(q, m, c=col, n=c, u=(0, 1, 0), smooth=False); k.face([(p[0] * .96, p[1], p[2] + .03) for p in q], m, c=tuple(v * .75 for v in col), n=(-c[0], 0, -c[2]), u=(0, 1, 0))
        for e in (0, -1): k.beam(R[i][e], R[i + 1][e], .14, .14, "Timber")
    if deck:
        for i in range(n): (w0, h0), (w1, h1) = sec(i / n), sec((i + 1) / n); y0, y1 = L / 2 - L * i / n, L / 2 - L * (i + 1) / n; k.face([(-w0 * .93, y0, deck), (w0 * .93, y0, deck), (w1 * .93, y1, deck), (-w1 * .93, y1, deck)], "Planks", n=(0, 0, 1), u=(0, 1, 0))
    return sec


@prop
def RowBoat(k): hull(k, 4.2, 1.6, .7, "Planks", "#c89868"); [k.box((0, y, .42), (1.35, .28, .05), "Planks") for y in (-.7, .5)]; [k.beam((s * .4, -1.2, .6), (s * .9, 1.0, .75), .04, .04) for s in S2]


@prop
def Ship(k):
    """เรือใบ 18 ม. ผิวน้ำอยู่ที่ z = 0"""
    with k.at(0, 0, -1.5): sec = hull(k, 18, 5.4, 3.6, "Planks", "#a8744c", .42, 18, 3.0)
    z = 1.5; k.box((0, 6.6, z + 1.0), (4.2, 3.4, 2.0), "Planks", tint="#b88458"); k.box((0, 6.6, z + 2.05), (4.6, 3.8, .14), "Timber"); railing(k, [(-2.2, 4.8, z + 2.1), (-2.2, 8.4, z + 2.1), (2.2, 8.4, z + 2.1), (2.2, 4.8, z + 2.1)], .9); [k.box((x, 8.32, z + 1.0), (.8, .08, .8), "GlassLit", jit=0) for x in (-1.3, 0, 1.3)]; k.box((0, 4.88, z + .95), (.9, .06, 1.7), "Timber"); k.cyl((0, 5.6, z + 2.9), .5, .08, "Timber", (90, 0, 0), 12)
    for y, H, w in ((1.5, 13, 7.5), (-4.4, 10.5, 6)):
        k.lathe([(.22, 0), (.1, H)], "Timber", 8, (0, y, z)); k.cyl((0, y, z + H * .93), .08, w * .72, "Timber", (0, 90, 0), 6); k.cyl((0, y, z + H * .33), .09, w, "Timber", (0, 90, 0), 6); k.lathe([(.5, H * .78), (.55, H * .83), (.5, H * .84)], "Timber", 10, (0, y, z), cap=True)
        k.cloth(lambda u, v, y=y, H=H, w=w: ((u - .5) * (w * (.72 + .26 * v)), y - .25 - 1.1 * math.sin(v * math.pi) ** .8 * (1 - (2 * u - 1) ** 2 * .5), z + H * .92 - v * H * .58), 10, 8, "Fabric", stripe=("#f4ead0", "#f4ead0", "#c84c3c", "#f4ead0", "#f4ead0"))
        k.cloth(lambda u, v, y=y, H=H: (.05 + u * 1.5, y + .1 * math.sin(u * 7), z + H + .1 - v * .5 * (1 - u * .8)), 6, 2, "Cloth", "#c84c3c"); [k.tube([(0, y, z + H * .8), (s * 2.45, y + 1.0 * q, z + .5)], .02, "Cloth", 4, "#b8a888") for s in S2 for q in (-1, 1)]
    k.beam((0, -8.2, 2.6), (0, -12, 4.0), .2, .2); k.cloth(lambda u, v: (0.02, -5 - u * 6.5 * (1 - v * .0) * (1 - v), 3.6 + v * 7 + u * .6 * (1 - v)), 6, 6, "Fabric", "#f4ead0"); k.figure_z = 0; [k.prop(n, x, y, z) for n, x, y in (("Barrel", 1.3, -1.5), ("Crate", -1.2, -1.2), ("Crate", -1.1, 3.2))]; k.prop("NPC_Man", .6, 2.8, z, 30); k.ball((0, -8.8, 1.6), .3, "Gold", scale=(.8, 1.4, 1.2))


@prop
def Crane(k): k.box((0, 0, .3), (2.2, 2.2, .6), "Flagstone", bev=.06); k.beam((0, 0, .5), (0, 0, 5.2), .36, .36); k.beam((0, .8, 4.6), (0, -4.4, 6.3), .28, .32); k.beam((0, 0, 2.4), (0, -2.4, 5.5), .2, .2); k.cyl((0, .6, 1.5), .35, 1.0, "Timber", (0, 90, 0), 10); k.cyl((0, -4.3, 4.6), .025, 3.2, "Cloth", n=4, tint="#b8a888"); k.tube([(0, .6, 1.9), (0, .7, 4.7)], .02, "Cloth", 4, "#b8a888"); k.box((0, -4.3, 2.7), (1.0, 1.0, .9), "Planks"); [k.beam((s * .5, -4.3, 3.15), (0, -4.3, 3.9), .03, .03, "Cloth") for s in S2]


@prop
def NetRack(k): [k.beam((s * 1.6, 0, 0), (s * 1.6, 0, 2.2), .1, .1) for s in S2]; k.beam((-1.8, 0, 2.1), (1.8, 0, 2.1), .08, .08); k.cloth(lambda u, v: ((u - .5) * 3, -.15 * math.sin(v * 3) + .05 * math.sin(u * 20), 2.1 - v * 1.6 + .12 * math.sin(u * 9)), 14, 6, "Fabric", "#9aa888"); [k.ball((-1.3 + i * .5, -.1, .5 + .1 * (i % 2)), .09, "Paint", "#e08a3c", n=7, rings=4) for i in range(6)]


@prop
def Bollard(k): k.lathe([(.16, 0), (.14, .5), (.22, .56), (.22, .68), (0, .74)], "Iron", 10, cap=False); k.lathe([(.17, .2), (.23, .23), (.17, .26), (.23, .29), (.17, .32)], "Cloth", 10, tint="#d8c8a0", cap=False)


# =========================================================================== เวทมนตร์ / เอลฟ์
def crystal(k, x, y, z, h, r, c, rot=(0, 0, 0)): k.lathe([(r * .55, 0), (r, h * .28), (r * .82, h * .72), (0, h)], "Crystal", 6, (x, y, z), rot, c, smooth=False, cap=False)


@prop
def CrystalCluster(k): [crystal(k, x, y, -.2, h, r, c, (a, b, 0)) for x, y, h, r, c, a, b in ((0, 0, 2.6, .4, "#7ad0ff", 4, 3), (.5, .1, 1.7, .28, "#a08aff", 0, 24), (-.5, .15, 1.5, .26, "#7af0e0", 0, -26), (.1, -.5, 1.2, .22, "#c89aff", 30, 0), (-.1, .5, 1.3, .22, "#7ab0ff", -28, 0))]; [k.ball((math.cos(a) * .7, math.sin(a) * .7, 0), .4, "Rock", scale=(1, 1, .6), n=7, rings=4) for a in (0, 1.2, 2.5, 3.8, 5)]


@prop
def BigCrystal(k): k.lathe([(.9, 0), (.9, .15), (.6, .3), (.5, .7), (.7, .8)], "Gold", 12); crystal(k, 0, 0, 1.0, 2.4, .5, "#8ac0ff"); k.lathe([(0, 0), (.5, .66)], "Crystal", 6, (0, 0, 1.0), tint="#8ac0ff", cap=False) if 0 else None; [crystal(k, math.cos(a) * .9, math.sin(a) * .9, 1.4, .7, .13, "#d0a0ff") for a in (0, 2.1, 4.2)]; k.lathe([(1.15, 1.9), (1.2, 1.93), (1.15, 1.96)], "Gold", 24, cap=False, rot=(12, 0, 0))


@prop
def FloatCrystal(k): k.lathe([(0, -.9), (.38, -.1), (.32, .4), (0, 1.0)], "Crystal", 6, tint="#9ad0ff", smooth=False, cap=False); [k.lathe([(0, -.25), (.1, 0), (0, .3)], "Crystal", 5, (math.cos(a) * .7, math.sin(a) * .7, z), tint="#d8b0ff", smooth=False, cap=False) for a, z in ((0, .2), (2.1, -.2), (4.2, .1))]


@prop
def FairyLantern(k): k.cyl((0, 0, -.25), .006, .5, "Gold", n=4); k.lathe([(0, -.85), (.1, -.8), (.15, -.66), (.08, -.52), (0, -.5)], "Glow", 9, tint="#a8ffd0", cap=False, jit=0); [k.ball((math.cos(a) * .1, math.sin(a) * .1, -.5), .1, "Cloth", "#8ac86a", (.5, 1, .2), 6, 4, (20, 0, math.degrees(a))) for a in (0, 2.1, 4.2)]


@variants(2)
def Mushroom(k, i):
    c = ("#e05a4a", "#58b8c8")[i]
    for x, y, h, r in ((0, 0, 2.2, 1.0), (1.0, .4, 1.3, .6), (-.7, .7, .9, .45), (.3, -.9, .6, .32)):
        k.lathe([(r * .32, -.2), (r * .22, h * .5), (r * .2, h)], "Paint", 10, (x, y, 0), tint="#f0e4cc", cap=False); k.lathe([(r, h * .92), (r * 1.02, h), (r * .8, h + r * .42), (r * .4, h + r * .68), (0, h + r * .75)], "Paint", 16, (x, y, 0), tint=c, cap=False); k.lathe([(r * .18, h * .98), (r * .99, h * .93)], "Glow" if i else "Paint", 16, (x, y, 0), tint="#7af0e0" if i else "#f6e6c8", cap=False, jit=0)
        for j in range(7): a, q = j * 2.4, .3 + .55 * (j % 3) / 2; k.ball((x + math.cos(a) * r * q, y + math.sin(a) * r * q, h + r * (.75 - q * q * .62)), r * .1, "Glow" if i else "Paint", "#b0fff0" if i else "#fff6e4", (1, 1, .5), 7, 4, jit=0)


@prop
def ElvenArch(k):
    for s in S2: k.box((s * 2.4, 0, .5), (1.1, 1.1, 1.0), "Marble", bev=.06); k.lathe([(.42, 1.0), (.3, 1.4), (.26, 3.4), (.4, 3.7)], "Marble", 12, (s * 2.4, 0, 0))
    A = [(-2.4 + 4.8 * i / 14, 3.7 + 3.0 * math.sin(math.pi * i / 14) ** .75) for i in range(15)]; k.tube([(x, 0, z) for x, z in A], .28, "Marble", 8); k.tube([(x, -.3, z + .05) for x, z in A], .05, "Gold", 5); crystal(k, 0, 0, 5.0, 1.0, .2, "#9affd8"); k.leaves((-2.2, 0, 4.2), .9, 18, .9, 0, "#5f9a4c", "#a8c860"); k.leaves((1.5, 0, 6.2), .8, 16, .9, 0, "#5f9a4c", "#a8c860"); k.tuft(2.3, -.3, 2.4, 1.2, 1.6, 0, "#6aa850", 2)


@prop
def Obelisk(k): k.box((0, 0, .25), (2, 2, .5), "Flagstone", bev=.05); k.lathe([(.9, .5), (.6, 4.6), (0, 5.4)], "StoneWall", 4, rot=(0, 0, 45), smooth=False, cap=False); [k.box((0, 0, 1.3 + i * .8), (1.12 - i * .1, 1.12 - i * .1, .1), "Crystal", tint="#7ae0ff") for i in range(4)]


# =========================================================================== ต้นไม้ / ธรรมชาติ
def trunk(k, h, r, lean=.3, m="Bark", roots=4, branches=(), tint=None):
    a = k.r.random() * 6; top = (math.cos(a) * lean, math.sin(a) * lean, h); k.tube([(0, 0, -.5), (0, 0, .0), (top[0] * .2, top[1] * .2, h * .35), (top[0] * .6, top[1] * .6, h * .7), top], r, m, 9, tint, r2=r * .45)
    for i in range(roots): b = i * 6.28 / roots + k.r.random(); k.tube([(0, 0, r * 1.6), (math.cos(b) * r * 1.1, math.sin(b) * r * 1.1, r * .6), (math.cos(b) * r * 2.4, math.sin(b) * r * 2.4, -.25)], r * .55, m, 6, tint, r2=r * .15)
    return top


@variants(3)
def Oak(k, i):
    h = (5.2, 6.4, 4.4)[i]; t = trunk(k, h, .42, .5); cs = [("#4f8a34", "#98c04c"), ("#5c9a3a", "#b8cc50"), ("#468240", "#8ab858")][i]
    for j in range(6): a = j * 1.05 + k.r.random() * .5; L = k.r.uniform(1.6, 2.5); e = (t[0] + math.cos(a) * L, t[1] + math.sin(a) * L, h + k.r.uniform(-.2, 1.3)); k.tube([(t[0] * .7, t[1] * .7, h * .68), (t[0] + math.cos(a) * L * .5, t[1] + math.sin(a) * L * .5, h * .85), e], .18, "Bark", 6, r2=.06); k.leaves(e, 1.55, 26, 1.7, 0, *cs, (1, 1, .8))
    k.leaves((t[0], t[1], h + 1.6), 2.1, 48, 1.85, 0, *cs, (1, 1, .8))


@variants(2)
def Blossom(k, i):
    h = 4.2; t = trunk(k, h, .3, .7); cs = [("#f09ab8", "#ffd8e4"), ("#f6e8c8", "#ffffff")][i]
    for j in range(5): a = j * 1.26 + k.r.random() * .5; L = k.r.uniform(1.3, 2.1); e = (t[0] + math.cos(a) * L, t[1] + math.sin(a) * L, h + k.r.uniform(-.3, .8)); k.tube([(t[0] * .7, t[1] * .7, h * .7), e], .13, "Bark", 6, r2=.05, tint="#c8a8a0"); k.leaves(e, 1.35, 24, 1.45, 0, *cs, (1, 1, .7))
    k.leaves((t[0], t[1], h + 1.1), 1.7, 36, 1.5, 0, *cs, (1, 1, .75))


@variants(2)
def AutumnTree(k, i): h = 5.4; t = trunk(k, h, .36, .5); cs = [("#d8642c", "#f0a83c"), ("#c8403c", "#e88a48")][i]; [k.leaves((t[0] + math.cos(j * 1.26) * 1.7, t[1] + math.sin(j * 1.26) * 1.7, h + k.r.uniform(-.2, .9)), 1.5, 26, 1.6, 0, *cs, (1, 1, .8)) for j in range(5)]; k.leaves((t[0], t[1], h + 1.5), 1.8, 40, 1.7, 0, *cs, (1, 1, .85))


def pine(k, h, snow):
    k.lathe([(.34, -.4), (.26, .6), (.05, h * .97)], "Bark", 8, cap=False); n = int(h / .95)
    for j in range(n):
        q = j / n; z = h * .16 + (h * .84) * q; R = (1 - q) ** .85 * h * .27 + .25; m = max(5, round(R * 5))
        for a in range(m):
            b = a * 6.283 / m + j * .7; c, s = math.cos(b), math.sin(b); w = R * .72 + .25; B = len(k.V); ux, uy = .5, .5; col = k.col("#4a8058" if not snow else "#6a9a88", .15); L = R * k.r.uniform(.9, 1.12)
            for u, v in ((0, -1), (1, -1), (1, 1), (0, 1)): x, y = c * L * u - s * v * w * .5, s * L * u + c * v * w * .5; k.NV[len(k.V)] = tuple((k.mx.to_3x3() @ Vector((c * .6, s * .6, .8))).normalized()); k.V.append(tuple(k.mx @ Vector((x, y, z + .35 - u * (.45 + R * .32) - abs(v) * .12))))
            k.F.append((B, B + 1, B + 2, B + 3)); k.U += [(ux + .25, uy + .03), (ux + .49, uy + .03), (ux + .49, uy + .47), (ux + .25, uy + .47)]; k.C.append(tuple(min(1, v * (.7 + .5 * q)) for v in col)); k.M.append(k.mi("Foliage")); k.S.append(True)
        if snow: k.lathe([(R * .78, z - .12 - R * .2), (R * .45, z + .22), (.03, z + .55)], "Snow", 9, tint="#f8fbff", fold=lambda a, zz, j=j: 1 + .2 * math.sin(a * 4 + j), cap=False)


reg("Pine0", lambda: (lambda k: (pine(k, 9, False), k)[1])(Kit("Pine0", 5))); reg("Pine1", lambda: (lambda k: (pine(k, 12.5, False), k)[1])(Kit("Pine1", 6))); reg("PineSnow0", lambda: (lambda k: (pine(k, 9.5, True), k)[1])(Kit("PineSnow0", 7))); reg("PineSnow1", lambda: (lambda k: (pine(k, 6, True), k)[1])(Kit("PineSnow1", 8)))


@prop
def GiantTree(k):
    k.lathe([(4.4, -1.5), (3.0, 0), (2.1, 1.5), (1.6, 4), (1.3, 9), (1.1, 15), (.5, 21)], "Bark", 18, fold=lambda a, z: 1 + .14 * math.sin(a * 5 + z * .35) + .06 * math.sin(a * 11), cap=False); cs = ("#4f9050", "#a0cc60")
    for i in range(7): a = i * .9 + .3; k.tube([(math.cos(a) * 1.6, math.sin(a) * 1.6, 1.6), (math.cos(a) * 3.2, math.sin(a) * 3.2, .5), (math.cos(a + .25) * 5.6, math.sin(a + .25) * 5.6, -.6)], .7, "Bark", 7, r2=.2)
    for i in range(8): a = i * .785; L = k.r.uniform(4.5, 7.5); z = 10 + i * 1.2; e = (math.cos(a) * L, math.sin(a) * L, z + 3.4); k.tube([(math.cos(a) * .8, math.sin(a) * .8, z), (math.cos(a) * L * .5, math.sin(a) * L * .5, z + 1.1), e], .45, "Bark", 7, r2=.12); k.leaves((e[0], e[1], e[2] + .6), 3.7, 54, 3.0, 0, *cs, (1, 1, .66))
    k.leaves((0, 0, 21.5), 5, 100, 3.2, 0, *cs, (1, 1, .75)); [k.prop("FairyLantern", math.cos(a) * 4.5, math.sin(a) * 4.5, 9.5 + a) for a in (0, 1.3, 2.6, 3.9, 5.2)]


@variants(2)
def PalmTree(k, i):
    h = (7, 5.2)[i]; P_ = [(.0, 0, -.5), (.1, 0, h * .3), (.5, 0, h * .7), (1.1, 0, h)]; k.tube(P_, .26, "Bark", 9, "#e0c8a0", r2=.15); T = P_[-1]
    for j in range(13):
        a = j * 2.4; L = k.r.uniform(2.5, 3.3); up = k.r.uniform(.2, 1.0); c, s = math.cos(a), math.sin(a); g = k.col("#7fb048", .16); n = 6; pt = lambda q: (T[0] + c * L * q, T[1] + s * L * q, T[2] + up * math.sin(q * 2.2) - 1.9 * q * q + .1)
        for m in range(n):
            p, q = pt(m / n), pt((m + 1) / n); w0, w1 = (.5 * math.sin(.35 + 2.7 * m / n), .5 * math.sin(.35 + 2.7 * (m + 1) / n)) if m < n - 1 else (.5 * math.sin(.35 + 2.7 * m / n), .03)
            for sd in S2: k.face([p, q, (q[0] - s * w1 * sd, q[1] + c * w1 * sd, q[2] - w1 * .5), (p[0] - s * w0 * sd, p[1] + c * w0 * sd, p[2] - w0 * .5)], "Blade", c=tuple(v * (1 if sd > 0 else .82) for v in g), n=(0, 0, 1), u=(c, s, 0), smooth=False)
    [k.ball((T[0] + math.cos(j * 2.1) * .25, math.sin(j * 2.1) * .25, T[2] - .15), .16, "Paint", "#8a5a34", n=8, rings=5) for j in range(3)]


@variants(2)
def Bush(k, i): [k.leaves((math.cos(j * 2.1) * .45, math.sin(j * 2.1) * .4, .5), .62, 18, .85, 0, ("#4f8a38", "#6a9a3c")[i], ("#8ab850", "#b8c858")[i], (1, 1, .85)) for j in range(3)]; [k.tuft(k.r.uniform(-.6, .6), k.r.uniform(-.6, .6), .5, .6, .6, 3, ("#f0a0c0", "#ffffff")[i], 2) for _ in range(4)]


@variants(3)
def GrassPatch(k, i): [k.tuft(k.r.gauss(0, .9), k.r.gauss(0, .9), -.04, k.r.uniform(.6, 1.0), k.r.uniform(.35, .7), 2, ("#8ab84c", "#7aa844", "#98b85a")[i], 2) for _ in range(13)]; [k.tuft(k.r.gauss(0, .9), k.r.gauss(0, .9), -.02, .5, .5, 3, FLOWERS[(i * 2 + j) % 6], 2) for j in range(4 if i else 7)]


@prop
def Fern(k): [k.tuft(k.r.gauss(0, .5), k.r.gauss(0, .5), -.05, 1.1, .8, 0, "#5f9a4c", 2) for _ in range(5)]; [k.tuft(k.r.gauss(0, .6), k.r.gauss(0, .6), -.05, .9, .6, 2, "#6a9a48", 2) for _ in range(5)]


@prop
def Reeds(k): [k.tuft(k.r.gauss(0, .5), k.r.gauss(0, .5), -.3, .7, 1.9, 2, "#9aa850", 2) for _ in range(8)]; [(k.cyl((x, y, 1.1), .012, 1.6, "Paint", n=4, tint="#8a9a50"), k.cyl((x, y, 1.9), .04, .26, "Paint", n=7, tint="#7a4a28")) for x, y in ((.2, .1), (-.3, .2), (.05, -.3), (-.1, .4))]


def rock(k, r, m="Rock", tint=None, seed=0, n=10, rings=7):
    f = [k.r.uniform(.75, 1.2) for _ in range(12)]; g = lambda a, z: 1 + .22 * math.sin(a * 2 + f[0] * 9 + z / r) + .13 * math.sin(a * 5 + f[1] * 9 + z * 3 / r) + .06 * math.sin(a * 9 + z * 6 / r); k.lathe([(max(0, math.cos(t)) * r * k.r.uniform(.86, 1.1) if 0 < i < rings else 0, math.sin(t) * r * .8 + r * .25) for i in range(rings + 1) for t in [-math.pi / 2 + math.pi * i / rings]], m, n, tint=tint, fold=g, cap=False, smooth=False)


@variants(3)
def Boulder(k, i): rock(k, (1.3, .8, 2.3)[i]); k.mx = k.mx; [k.at(0, 0, 0) for _ in ()]


@variants(2)
def SnowRock(k, i): r = (1.4, 2.6)[i]; rock(k, r, tint="#c8d4e4"); k.lathe([(r * .95, r * .62), (r * .7, r * .98), (0, r * 1.16)], "Snow", 10, fold=lambda a, z: 1 + .14 * math.sin(a * 3), cap=False)


@prop
def FloatingIsland(k):
    """เกาะลอยฟ้า รัศมี ~9 ม. ผิวหญ้าที่ z = 0"""
    g = lambda a, z: 1 + .16 * math.sin(a * 3 + 1) + .09 * math.sin(a * 7 + z * .4); k.lathe([(0, -13), (1.2, -10.5), (2.6, -7.6), (4.6, -4.6), (7.4, -2.0), (9, -.5), (9.2, -.1)], "Rock", 22, fold=g, cap=False, smooth=False); k.lathe([(9.25, -.12), (8.8, .08), (0, .25)], "Grass", 22, fold=g, cap=False); [k.prop(n, x, y, .15, x * 30, s) for n, x, y, s in (("Oak0", -3, 2, 1.1), ("Blossom0", 3.6, 3.2, 1), ("Bush0", 4, -3, 1.3), ("Boulder1", -5, -2.6, 1), ("GrassPatch1", 1, -4, 1.4), ("GrassPatch2", -3, -4, 1.4), ("CrystalCluster", 2, -1, 1.4))]; [k.tube([(math.cos(a) * 8, math.sin(a) * 8, -.4), (math.cos(a) * 8.4, math.sin(a) * 8.4, -2), (math.cos(a) * 7.6, math.sin(a) * 7.6, -4 - a)], .08, "Timber", 5, "#8aa860", r2=.02) for a in (.4, 1.9, 3.1, 4.4, 5.6)]


@prop
def LilyPads(k): [(k.cyl((x, y, .02), r, .02, "Paint", n=12, tint="#5f9a50"), k.ball((x, y, .1), .11, "Paint", "#ffc8dc", (1, 1, .8), 7, 4) if i % 2 else None) for i, (x, y, r) in enumerate(((0, 0, .5), (.9, .3, .36), (-.7, .6, .42), (.2, -.9, .32), (-.5, -.6, .28)))]


@prop
def Cactus(k): f = lambda a, z: 1 + .08 * math.cos(a * 9); g = "#6a9a58"; k.lathe([(.3, -.2), (.34, 1), (.32, 2.6), (.2, 3.0), (0, 3.1)], "Paint", 18, tint=g, fold=f, cap=False); [(k.tube([(s * .2, 0, z), (s * .8, 0, z), (s * .95, 0, z + .3), (s * .95, 0, z + 1.1)], .18, "Paint", 9, g), k.ball((s * .95, 0, z + 1.1), .18, "Paint", g)) for s, z in ((1, 1.3), (-1, 1.0))]; k.ball((0, 0, 3.15), .12, "Paint", "#f090b0", n=7, rings=4)


@prop
def SmokeCard(k):
    for a in (0, 90):
        with k.at(yaw=a): k.cloth(lambda u, v: ((u - .5) * (.9 + 2.5 * v) + .9 * v * v * (a == 0), 0, v * 5.6 - .15), 2, 6, "Smoke", "#ffffff", uv=lambda u, v: (u, v))


@prop
def Snowman(k): [k.ball((0, 0, z), r, "Snow", "#f6faff", n=12, rings=8) for z, r in ((.45, .5), (1.1, .37), (1.6, .26))]; k.lathe([(.04, 0), (0, .3)], "Paint", 7, (0, -.24, 1.6), (90, 0, 0), "#f08a30"); [k.ball((s * .09, -.22, 1.7), .03, "Paint", "#181818", n=6, rings=4) for s in S2]; k.lathe([(.3, 1.8), (.3, 1.83), (.19, 1.84), (.19, 2.15), (0, 2.16)], "Paint", 12, tint="#2c2c34", cap=False); k.lathe([(.26, 1.36), (.31, 1.42), (.26, 1.48)], "Cloth", 12, tint="#c84040", cap=False); [k.tube([(s * .3, 0, 1.2), (s * .7, 0, 1.5)], .025, "Timber", 5) for s in S2]


# =========================================================================== ผู้คน (สูงราว 1.7 ม. หันหน้า -y)
def figure(k, o):
    g = o.get; s = g("s", 1); M = g("mat"); cl, pt, sk = M or "Cloth", M or "Paint", M or "Skin"; robe, trim, skin = g("robe"), g("trim", "#e8d8b0"), g("skin", "#f0c8a0"); fat = g("fat", 1); pose = g("pose", "idle")
    with k.at(0, 0, g("z", 0), s=(s * g("wide", 1), s * g("wide", 1), s)):
        if g("legs"):
            for q in S2: k.tube([(q * .1, 0, .92), (q * .12, -.02, .5), (q * .12, .02, .1)], .1, cl, 8, g("legs"), r2=.07); k.ball((q * .12, -.05, .06), .1, pt, "#5a3c28", (.85, 1.5, .7), 8, 5); k.lathe([(.085, .1), (.1, .36), (.09, .38)], pt, 9, (q * .12, .01, 0), tint="#6a4830", cap=False)
            k.lathe([(.23 * fat, .72), (.2 * fat, .92), (.19 * fat, 1.0), (.235 * fat, 1.25), (.2, 1.42), (.08, 1.48)], cl, 14, tint=robe, scale=(1, .72), fold=lambda a, z: 1 + (.05 * math.sin(a * 6) if z < .9 else 0))
        else: k.lathe([(.36 * fat, .02), (.33 * fat, .3), (.24 * fat, .8), (.19 * fat, 1.02), (.235 * fat, 1.26), (.2, 1.42), (.08, 1.48)], cl, 20, tint=robe, scale=(1, .8), fold=lambda a, z: 1 + .075 * max(0, 1 - z) * math.sin(a * 7 + 1)); k.lathe([(.365 * fat, .02), (.37 * fat, .05), (.355 * fat, .09)], cl, 20, tint=trim, scale=(1, .8), fold=lambda a, z: 1 + .075 * math.sin(a * 7 + 1), cap=False)
        k.lathe([(.2 * fat, .97), (.215 * fat, 1.0), (.2 * fat, 1.05)], pt, 14, tint=g("belt", "#6a4428"), scale=(1, .76), cap=False); k.box((0, -.155 * fat, 1.01), (.07, .03, .06), "Gold" if not M else M)
        if g("apron"): k.cloth(lambda u, v: ((u - .5) * (.3 + .12 * v) * fat, -.17 * fat - .10 * v, 1.0 - .68 * v), 4, 4, cl, g("apron"))
        arms = {"idle": [(.3, 1.1, -.02), (.3, .84, -.1)], "pray": [(.3, 1.08, -.1), (.05, 1.2, -.27)], "raise": [(.34, 1.52, -.05), (.3, 1.88, -.1)], "wave": None, "hold": [(.3, 1.08, -.08), (.2, 1.1, -.32)]}
        for q in S2:
            a = arms["idle" if pose == "wave" and q < 0 else "raise" if pose == "wave" else pose] if not (pose == "spear" or pose == "staff") else ([(.32, 1.1, -.1), (.34, 1.16, -.3)] if q > 0 else arms["idle"]); A, B_ = a; k.ball((q * .225, 0, 1.36), .095, cl, robe, n=9, rings=6); k.tube([(q * .22, 0, 1.36), (q * A[0], A[2], A[1]), (q * B_[0], B_[2], B_[1])], .078, cl, 8, robe, r2=.07 if not g("sleeve") else .12); k.ball((q * B_[0], B_[2] - .01, B_[1] - .04), .058, sk, skin, n=8, rings=5)
        k.cyl((0, 0, 1.5), .06, .12, sk, n=8, tint=skin); k.ball((0, -.01, 1.66), .145, sk, skin, (.9, .95, 1.1), 14, 9); k.ball((0, -.15, 1.645), .022, sk, skin, n=6, rings=4)
        for q in S2: k.ball((q * .05, -.128, 1.68), .02, pt, "#2a1c14", (1, .6, 1.5), 7, 4, jit=0); k.box((q * .05, -.137, 1.725), (.05, .012, .012), pt, (0, q * 8, 0), tint=g("hairc", "#6a4428")); (k.lathe([(.03, 0), (0, .17)], sk, 6, (q * .13, 0, 1.68), (0, q * 62, 0), skin, cap=False) if g("ears") else k.ball((q * .132, 0, 1.66), .03, sk, skin, (.5, .8, 1), 6, 4))
        k.box((0, -.142, 1.59), (.05, .01, .012), pt, tint="#a85848"); h, hc = g("hair", "short"), g("hairc", "#6a4428")
        if h != "none":
            k.ball((0, .025, 1.71), .158, pt, hc, (.96, .98, 1.0), 12, 7); [k.ball((-.09 + i * .06, -.105 + abs(i - 1.5) * .014, 1.785), .05, pt, hc, (1, .8, .8), 7, 4) for i in range(4)]
            if h == "long": k.lathe([(.05, 1.16), (.13, 1.25), (.155, 1.5), (.14, 1.72)], pt, 12, (0, .05, 0), tint=hc, scale=(1, .7), fold=lambda a, z: 1 + .05 * math.sin(a * 7), cap=False) if 0 else k.ball((0, .1, 1.46), .15, pt, hc, (.95, .5, 1.9), 10, 7)
            if h == "bun": k.ball((0, .13, 1.84), .075, pt, hc, n=8, rings=5)
        if g("beard"): k.lathe([(0, -.3 * g("beard")), (.07, -.16 * g("beard")), (.12, 0), (.1, .06)], pt, 10, (0, -.07, 1.6), (-8, 0, 0), g("beardc", hc), scale=(1, .6), cap=False)
        hat = g("hat"); hcx = g("hatc", "#7a5030")
        if hat == "wizard": k.lathe([(.36, 1.78), (.34, 1.8), (.17, 1.83), (.12, 2.02), (.05, 2.26), (0, 2.4)], cl, 16, tint=hcx, cap=False, fold=lambda a, z: 1 + .03 * math.sin(a * 5)); k.lathe([(.175, 1.83), (.18, 1.86), (.165, 1.89)], "Gold", 14, cap=False)
        if hat == "straw": k.lathe([(.33, 1.77), (.17, 1.81), (.15, 1.92), (0, 1.95)], "Thatch", 14, cap=False)
        if hat == "cap": k.lathe([(.16, 1.76), (.2, 1.84), (.17, 1.93), (0, 1.94)], cl, 12, tint=hcx, cap=False)
        if hat == "scarf": k.lathe([(.13, 1.5), (.175, 1.62), (.17, 1.78), (.1, 1.88), (0, 1.9)], cl, 12, (0, .03, 0), tint=hcx, cap=False, arc=None) if 0 else k.ball((0, .035, 1.72), .172, cl, hcx, (1, 1, 1.02), 12, 7)
        if hat == "turban": [k.lathe([(.13, 1.77 + i * .05), (.19 - i * .03, 1.8 + i * .05), (.12, 1.84 + i * .05)], cl, 14, (0, 0, 0), (i * 5, 0, 0), hcx, cap=False) for i in range(3)]; k.ball((0, .01, 1.84), .15, cl, hcx, (1, 1, .75), 12, 6); k.ball((0, -.17, 1.84), .03, "Crystal", "#ff6070", n=7, rings=4)
        if hat == "crown": k.lathe([(.14, 1.8), (.15, 1.9)], "Gold", 12, cap=False); [k.lathe([(.03, 0), (0, .1)], "Gold", 5, (math.cos(i * .785) * .148, math.sin(i * .785) * .148, 1.89), cap=False) for i in range(8)]
        if hat == "helmet": k.lathe([(.165, 1.62), (.17, 1.76), (.12, 1.88), (0, 1.94)], "Steel", 14, (0, .015, 0), cap=False); k.box((0, -.16, 1.7), (.025, .02, .13), "Steel"); k.lathe([(0, 0), (.045, .06), (.02, .24)], cl, 7, (0, .04, 1.92), (-25, 0, 0), g("plume", "#b02c38"), cap=False)
        if g("armor"): k.lathe([(.2, 1.0), (.25, 1.25), (.215, 1.44), (.09, 1.49)], "Steel", 14, scale=(1, .76), cap=False); [k.ball((q * .25, 0, 1.4), .115, "Steel", n=10, rings=6) for q in S2]
        if g("cape"): k.cloth(lambda u, v: ((u - .5) * (.42 + .4 * v), .15 + .16 * v + .03 * math.sin(u * 12) * v, 1.42 - 1.25 * v), 8, 6, cl, g("cape"))
        if pose == "spear": k.cyl((.34, -.3, 1.15), .018, 2.3, "Timber", n=6); k.lathe([(.05, 0), (.03, .1), (0, .28)], "Steel", 4, (.34, -.3, 2.28), smooth=False, cap=False); k.lathe([(0, 0), (.2, .02), (.24, 0)], "Steel", 14, (-.34, -.16, .95), (90, 0, 0), cap=False); k.ball((-.34, -.19, .95), .06, "Gold", n=8, rings=5)
        if pose == "staff": k.tube([(.34, -.3, 0), (.33, -.3, 1.0), (.36, -.3, 1.95)], .022, "Timber", 6); k.ball((.36, -.3, 2.05), .09, "Crystal", g("orb", "#8ad0ff"), n=10, rings=6)
        if g("item") == "basket":
            with k.at(0, -.36, .92): k.lathe([(0, 0), (.12, 0), (.16, .15)], "Thatch", 10, cap=False); [k.ball((math.cos(i) * .07, math.sin(i) * .07, .14), .045, "Paint", ["#e0483a", "#f0b040", "#8ac050"][i % 3], n=6, rings=4) for i in range(6)]
        if g("item") == "lute": k.ball((.02, -.3, 1.04), .15, "Planks", "#c88848", (1, .4, 1.25), 10, 6, (0, 50, 0)); k.beam((.08, -.3, 1.08), (.42, -.27, 1.34), .035, .03)
        if g("item") == "hammer": k.cyl((.2, -.38, 1.14), .015, .34, "Timber", (70, 0, 0), 6); k.box((.2, -.53, 1.2), (.09, .09, .16), "Steel", bev=.01)


PEOPLE = {
    "Man": dict(robe="#5f8a5a", legs="#7a6248", hairc="#5a3a24", pose="idle"), "Woman": dict(robe="#b8505a", apron="#f4ead8", hair="bun", hairc="#a8682c", pose="hold", item="basket", fat=.92), "Merchant": dict(robe="#c8843a", trim="#5a2f6a", hat="turban", hatc="#f0e4cc", beard=.6, hairc="#3c2a20", pose="wave", fat=1.18, skin="#d8a878"),
    "Innkeeper": dict(robe="#f0e4cc", legs="#5a4634", apron="#8a5a3c", beard=.5, hairc="#9a4a24", fat=1.25, pose="hold"), "Guard": dict(robe="#2f5590", legs="#4a5060", armor=1, hat="helmet", pose="spear", cape="#2f5590"), "Mage": dict(robe="#4a3a90", trim="#f0d070", hat="wizard", hatc="#4a3a90", beard=1.3, hairc="#e8e4dc", beardc="#f4f0e8", pose="staff", sleeve=1),
    "Elf": dict(robe="#7ab08a", trim="#f4e8b0", hair="long", hairc="#f4e0a0", ears=1, pose="idle", fat=.86, cape="#4a7a5c", sleeve=1), "Dwarf": dict(robe="#8a4a34", legs="#5a5048", s=.78, wide=1.28, beard=1.5, hairc="#c8642c", hat="helmet", plume="#d8a840", pose="hold", item="hammer", fat=1.1), "Child": dict(robe="#e0b04a", legs="#6a5a8a", s=.66, hairc="#7a4a28", pose="wave", hat="cap", hatc="#c84c3c"),
    "Farmer": dict(robe="#c8a868", legs="#5f7898", hat="straw", pose="hold", hairc="#6a4428", item="basket"), "Nomad": dict(robe="#f0e0c0", trim="#c05a3a", hat="turban", hatc="#3f8a92", skin="#c89060", hairc="#2c2018", cape="#d08a48", beard=.5), "Priest": dict(robe="#f6f0e4", trim="#e0b850", hair="short", hairc="#b8b0a8", pose="pray", sleeve=1, cape="#e0b850"), "King": dict(robe="#a02038", trim="#f4f0e8", hat="crown", beard=.9, hairc="#8a7a68", cape="#7a1830", pose="idle", fat=1.1),
    "Noble": dict(robe="#6a3a80", trim="#f0d070", hair="long", hairc="#3a2418", pose="idle", fat=.9), "Smith": dict(robe="#e8dcc8", legs="#4a4038", apron="#6a4630", beard=.7, hairc="#3a2a20", pose="hold", item="hammer", fat=1.2), "Bard": dict(robe="#3f9a8a", legs="#c8a040", hat="cap", hatc="#c04a5a", hairc="#c88a40", pose="hold", item="lute"), "Snowfolk": dict(robe="#8a6a50", trim="#f4f0e8", hat="scarf", hatc="#b8483c", cape="#e8e0d4", hairc="#c89a5c", pose="idle", fat=1.12),
}
for n, o in PEOPLE.items(): reg("NPC_" + n, lambda n=n, o=o: (lambda k: (figure(k, o), k)[1])(Kit("NPC_" + n, n)))


# =========================================================================== สัตว์
def quad(k, L, H, W, c, leg, head, neck, mane=None, tail=None, c2=None, m="Paint"):
    k.ball((0, 0, H), W, m, c, (1, L / W / 2, 1.0), 12, 8); k.ball((0, -L * .3, H + .03), W * 1.02, m, c, (1, 1.1, 1.05), 11, 7); k.ball((0, L * .3, H + .02), W * 1.0, m, c, (1, 1.05, 1.05), 11, 7)
    for sx in S2:
        for y in (-L * .36, L * .36): k.tube([(sx * W * .6, y, H - W * .2), (sx * W * .6, y + .02, H * .45), (sx * W * .6, y - .02, .03)], leg, m, 7, c2 or c, r2=leg * .55); k.cyl((sx * W * .6, y - .02, .04), leg * .7, .08, "Paint", n=7, tint="#3a2c24")
    hx = (0, -L * .5 - neck[0], H + neck[1]); k.tube([(0, -L * .42, H + W * .2), (0, -L * .5 - neck[0] * .6, H + neck[1] * .6), hx], W * .6, m, 9, c, r2=W * .38); k.tube([(0, hx[1] + head * .2, hx[2] + head * .1), (0, hx[1] - head, hx[2] - head * .45)], head * .42, m, 9, c, r2=head * .28); k.ball((0, hx[1] - head, hx[2] - head * .45), head * .28, m, c2 or c, n=8, rings=5)
    for s in S2: k.ball((s * head * .34, hx[1] - head * .25, hx[2] + head * .12), head * .07, "Paint", "#181010", n=6, rings=4); k.lathe([(head * .14, 0), (0, head * .5)], m, 6, (s * head * .25, hx[1] + head * .1, hx[2] + head * .35), (0, s * 28, 0), c, cap=False)
    if mane: [k.ball((0, -L * .42 - neck[0] * q + .1, H + W * .3 + neck[1] * q + .1), .1, "Paint", mane, (.5, 1.1, 1.5), 7, 5) for q in (.1, .3, .5, .7, .9, 1.1)]
    if tail: k.tube([(0, L * .5, H + W * .4), (0, L * .62, H), (0, L * .6, H * .45)], tail[0], "Paint", 6, tail[1], r2=tail[0] * .5)
    return hx


@prop
def Horse(k): quad(k, 1.7, 1.25, .34, "#a86a3c", .11, .46, (.4, .62), "#3c2418", (.09, "#3c2418")); k.box((0, .05, 1.58), (.5, .6, .1), "Cloth", tint="#a03038", bev=.03); k.ball((0, .05, 1.64), .2, "Paint", "#5a3420", (1, 1.3, .5), 9, 5)


@prop
def Cow(k): quad(k, 1.7, 1.05, .42, "#f2ece0", .1, .42, (.3, .2), None, (.03, "#f2ece0"), "#e8c8b8"); [k.ball((x, y, z), .26, "Paint", "#4a3830", (.35, 1, .9), 8, 5) for x, y, z in ((.36, .2, 1.15), (-.37, -.3, 1.1), (.34, -.55, 1.05), (-.35, .45, 1.2))]; [k.tube([(s * .12, -1.1, 1.45), (s * .28, -1.12, 1.5), (s * .3, -1.14, 1.64)], .035, "Paint", 6, "#f0e4c8", r2=.01) for s in S2]


@prop
def Sheep(k): quad(k, 1.0, .65, .28, "#4a4038", .06, .24, (.16, .1)); [k.ball((k.r.uniform(-.16, .16), -.42 + .14 * i, .74 + k.r.uniform(-.05, .1)), .26, "Snow", "#f4eee2", n=9, rings=6) for i in range(7)]


@prop
def Dog(k): quad(k, .7, .48, .15, "#c8904c", .05, .2, (.12, .18), None, (.04, "#f0e0c0"), "#f4e8d0")


@prop
def Cat(k): quad(k, .42, .25, .09, "#e0903c", .03, .12, (.06, .1), None, None, "#f4e8d8"); k.tube([(0, .22, .28), (0, .36, .36), (.03, .38, .56), (.0, .32, .64)], .025, "Paint", 6, "#e0903c")


@prop
def Chicken(k): k.ball((0, 0, .26), .15, "Paint", "#f8f0e0", (.85, 1.2, .95), 10, 7); k.ball((0, -.16, .43), .075, "Paint", "#f8f0e0", n=8, rings=6); k.tube([(0, -.1, .3), (0, -.16, .43)], .08, "Paint", 7, "#f8f0e0", r2=.06); k.lathe([(.025, 0), (0, .07)], "Paint", 5, (0, -.22, .43), (90, 0, 0), "#f0a030", cap=False); [k.ball((0, -.17 + i * .04, .51), .025, "Paint", "#d83028", (.5, 1, 1.2), 5, 4) for i in range(3)]; [k.ball((0, .16 + .03 * i, .34 + .05 * i), .07, "Paint", "#e0d0b0", (.4, 1, 1.4), 7, 5) for i in range(3)]; [k.cyl((s * .05, 0, .07), .012, .14, "Paint", n=4, tint="#f0a030") for s in S2]; [k.ball((s * .065, -.185, .445), .012, "Paint", "#101010", n=5, rings=3) for s in S2]


@prop
def Seagull(k): k.ball((0, 0, 0), .12, "Paint", "#ffffff", (.8, 2.2, .8), 9, 6); k.ball((0, -.27, .05), .08, "Paint", "#ffffff", n=8, rings=5); k.lathe([(.022, 0), (0, .09)], "Paint", 5, (0, -.34, .04), (90, 0, 0), "#f0a030", cap=False); [k.cloth(lambda u, v, s=s: (s * u * .85, -.1 + v * .24 * (1 - .6 * u) + .1 * u, .05 + .24 * math.sin(u * 2.4)), 5, 2, "Cloth", "#e8eef4") for s in S2]


@prop
def Camel(k): quad(k, 1.7, 1.5, .36, "#d8b078", .1, .38, (.55, .55), None, (.03, "#a87c48")); k.ball((0, .1, 1.95), .34, "Paint", "#d8b078", (.8, 1.1, 1), 10, 7); k.box((0, .1, 1.72), (.84, .9, .5), "Cloth", tint="#b8404a", bev=.08); [k.ball((s * .5, .15, 1.45), .24, "Cloth", "#3f7a92", (.7, 1.2, 1.1), 8, 6) for s in S2]


if __name__ == "__main__":
    t = 0
    for n, f in P.items():
        k = f(); t += k.tris(); print(f"{n}:{k.tris()}", end=" ")
    print("\n", len(P), t)
