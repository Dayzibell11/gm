"""สร้างฉาก: โรงเรียน AVA / เมืองร้างจำลอง / สเตเดียม + พร็อพ + ชิ้น VFX และผังด่าน level.json
ใช้: python3 Tools/build_env.py [--preview DIR]"""
import bpy, json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import Mesh, export_static, ROOT

OUT = os.path.join(ROOT, "SourceArt", "Env")
# ชื่อ: (สี sRGB, roughness, metallic, ความแรงเรืองแสง)
MATS = {
    "Concrete": ("#c9ccd1", .9, 0, 0), "ConcreteDark": ("#8b9099", .9, 0, 0), "White": ("#f3f4f6", .7, 0, 0), "Cream": ("#ecdcbc", .85, 0, 0), "Peach": ("#e8b48e", .85, 0, 0),
    "Mint": ("#a8d2c0", .85, 0, 0), "SkyWall": ("#9dc0dc", .85, 0, 0), "PinkWall": ("#e2a9ae", .85, 0, 0), "Glass": ("#5fa3c7", .12, .6, 0), "GlassDark": ("#27465a", .15, .6, 0), "Gold": ("#e2ab3c", .35, .8, 0),
    "RoofRed": ("#b5482f", .8, 0, 0), "RoofGreen": ("#3f7f5a", .8, 0, 0), "Navy": ("#1f2f52", .7, 0, 0), "Metal": ("#9aa3ad", .4, .8, 0), "MetalDark": ("#3c434c", .5, .7, 0), "Rust": ("#8a5236", .9, .2, 0),
    "Asphalt": ("#4b4f57", .95, 0, 0), "Sidewalk": ("#b3b5b7", .95, 0, 0), "PaintWhite": ("#eceff2", .8, 0, 0), "PaintYellow": ("#f0bc34", .8, 0, 0), "Grass": ("#7fb35a", 1, 0, 0), "Leaf": ("#4f9a4d", 1, 0, 0), "LeafLight": ("#83bd58", 1, 0, 0),
    "Trunk": ("#7a5a42", 1, 0, 0), "Wood": ("#a87a4e", .85, 0, 0), "Soil": ("#6b5140", 1, 0, 0), "Red": ("#d23f3a", .5, 0, 0), "Blue": ("#2f6fc4", .5, 0, 0), "Green": ("#2f9d6a", .5, 0, 0), "Orange": ("#f08a2b", .55, 0, 0), "Pink": ("#ec6f9e", .5, 0, 0),
    "Black": ("#1b1d22", .6, 0, 0), "Rubber": ("#24262b", .95, 0, 0), "CrowdA": ("#f2f2f5", .9, 0, 0), "CrowdB": ("#e57b5a", .9, 0, 0), "CrowdC": ("#5a86d6", .9, 0, 0), "Skin": ("#e9b993", .9, 0, 0),
    "NeonCyan": ("#3fd0ff", .4, 0, 5), "NeonOrange": ("#ff8a1f", .4, 0, 5), "NeonPink": ("#ff4f9a", .4, 0, 4), "LampWarm": ("#ffe2ad", .4, 0, 4), "Screen": ("#2f7fd0", .3, 0, 2), "NeonRed": ("#ff3b2f", .4, 0, 5),
}
R = random.Random(7)
MESH = {}


def mesh(fn):
    MESH["SM_" + fn.__name__] = fn; return fn


def windows(m, x0, x1, z0, z1, y, nx, nz, glass="Glass", frame="White", inset=.05, sill=True, gap=.28):
    w = (x1 - x0) / nx; h = (z1 - z0) / nz
    for i in range(nx):
        for j in range(nz):
            c = (x0 + w * (i + .5), y, z0 + h * (j + .5)); m.box(c, (w * (1 - gap), inset * 2, h * (1 - gap)), glass)
            if sill: m.box((c[0], y - inset * 1.2, c[2] - h * (1 - gap) / 2 - .05), (w * (1 - gap) + .16, .22, .09), frame)


def thai_roof(m, cx, cy, z, w, d, h, roof="RoofRed", trim="Gold", tiers=2):
    """หลังคาจั่วซ้อนชั้นแบบไทยร่วมสมัย (สันตามแกน y)"""
    for t in range(tiers):
        k = 1 - t * .2; W, D, H = w * k, d * (1 - t * .26), h * (1 - t * .08); z0 = z + t * h * .30
        for s in (-1, 1):
            p = [(cx + s * W / 2, z0), (cx + s * W * .27, z0 + H * .36), (cx, z0 + H), (cx, z0 + H - .28), (cx + s * W * .27, z0 + H * .36 - .28), (cx + s * W / 2, z0 - .22)]
            m.prism(p, cy - D / 2, cy + D / 2, roof)
        for y in (cy - D / 2, cy + D / 2):
            sg = -1 if y < cy else 1
            m.prism([(cx - W * .44, z0 + .05), (cx + W * .44, z0 + .05), (cx + W * .25, z0 + H * .36 - .2), (cx, z0 + H - .3), (cx - W * .25, z0 + H * .36 - .2)], y - sg * .35, y - sg * .45, "Cream")
            for s in (-1, 1):
                m.prism([(cx + s * (W / 2 + .12), z0 - .1), (cx + s * W * .27, z0 + H * .36 + .10), (cx, z0 + H + .16), (cx, z0 + H - .16), (cx + s * W * .27, z0 + H * .36 - .20), (cx + s * W / 2, z0 - .34)], y, y + sg * .16, trim)
                m.cyl((cx + s * (W / 2 + .2), y + sg * .08, z0 + .12), .09, .7, trim, (0, s * 28, 0), 5, .01, False)
            m.cyl((cx, y + sg * .08, z0 + H + .75), .13, 1.3, trim, (sg * -14, 0, 0), 5, .01, False)


# =========================================================================== โรงเรียน
@mesh
def MainBuilding(m):
    m.box((0, 0, .4), (64, 20, .8), "Concrete"); m.box((0, 0, 8.4), (24, 15, 15.2), "White")
    for s in (-1, 1):
        m.box((s * 21.5, 1, 6.4), (19, 13, 11.2), "White"); windows(m, s * 24 - 6.8, s * 24 + 6.8, 1.4, 11.6, -5.5, 7, 3)
        m.box((s * 21.5, 1, 12.25), (20, 14, .5), "Navy"); m.box((s * 31.2, 1, 6.4), (.6, 13.6, 11.6), "Navy")
        for i in range(3): m.box((s * 21.5, -5.75, 4.55 + i * 3.4), (18.6, .7, .18), "Gold" if i == 2 else "Concrete")
        for i in range(6): m.box((s * 21.5 - 7 + i * 2.8, 2, 13), (1.8, 6, .1), "GlassDark", (12, 0, 0))
    for i in range(7): m.box((-9 + i * 3, -7.6, 9.4), (.35, .6, 13), "Cream")
    m.box((0, -7.5, 9.6), (18, .25, 12), "Glass")
    for z in (6.2, 9.4, 12.6): m.box((0, -7.75, z), (18.4, .4, .22), "White")
    m.box((0, -10, 4.3), (22, 6, .5), "White"); m.box((0, -10, 4.62), (22.4, 6.4, .14), "Gold"); m.box((0, -13.05, 4.3), (21, .1, .16), "NeonCyan")
    for s in (-1, 1):
        for x in (4.5, 9.6): m.cyl((s * x, -12.2, 2.4), .34, 3.6, "White", n=14); m.cyl((s * x, -12.2, .95), .5, .3, "Gold", n=14)
    m.box((0, -7.8, 2.2), (6, .3, 3.4), "GlassDark"); m.box((0, -8, 2.2), (.12, .1, 3.4), "Gold")
    for i in range(4): m.box((0, -13.4 - i * .42, .7 - i * .2), (20 - i * .3, .5, .2 + 0 * i), "Concrete")
    thai_roof(m, 0, 0, 16, 27, 19, 6.6)
    for s in (-1, 1): m.box((s * 14.3, -.6, 9), (4.8, 11, 16.6), "SkyWall"); windows(m, s * 14.3 - 2, s * 14.3 + 2, 2, 16, -6.1, 2, 5)
    m.cyl((0, -8.05, 13.6), 1.75, .3, "Navy", (90, 0, 0), 28); m.cyl((0, -8.2, 13.6), 1.5, .2, "Gold", (90, 0, 0), 28); m.text("AVA", (0, -8.34, 13.62), 1.15, "White", depth=.05)
    m.text("ARAYA VANGUARD ACADEMY", (0, -13.2, 5.15), .95, "Gold", depth=.08)


@mesh
def GearLab(m):
    m.box((0, 0, .2), (18, 14, .4), "Concrete"); m.box((0, .5, 3.4), (16, 12, 6), "MetalDark"); m.box((0, .5, 6.6), (17, 13, .5), "Orange")
    for i in range(8): m.box((-7 + i * 2, .5, 7.0), (1.5, 12.4, .35), "Metal", (0, 18, 0))
    m.box((-3.4, -5.55, 2.4), (6.6, .2, 4), "GlassDark")
    for i in range(6): m.box((-3.4, -5.7, .8 + i * .68), (6.6, .1, .06), "Metal")
    m.box((4.6, -5.6, 1.9), (2.2, .25, 3), "Orange"); m.box((0, -5.7, 5.45), (13, .2, 1.1), "Navy"); m.text("GEAR LAB", (0, -5.85, 5.45), .9, "NeonOrange", depth=.06)
    for s in (-1, 1): m.cyl((s * 6.6, 3, 8), .5, 2.6, "Metal"); m.cyl((s * 6.6, 3, 9.4), .7, .3, "Orange")
    m.cyl((0, 2, 8.6), .12, 3.4, "Metal", n=6); m.ball((0, 2, 10.4), .8, "White", (1, .35, 1)); m.cyl((0, 1.6, 10.4), .06, .9, "NeonOrange", (90, 0, 0), 6)


@mesh
def Dorm(m):
    m.box((0, 0, .2), (26, 12, .4), "Concrete"); m.box((0, 0, 8.6), (24, 10, 16.4), "Cream")
    for j in range(5):
        z = 1.2 + j * 3.2
        for i in range(8):
            x = -10.5 + i * 3; m.box((x, -5.02, z + 1), (1.9, .1, 2.1), "GlassDark"); m.box((x, -5.55, z - .1), (2.5, 1.1, .16), "White"); m.box((x, -6.05, z + .42), (2.5, .07, .9), ["Peach", "Mint", "SkyWall"][(i + j) % 3])
            if (i * 3 + j) % 4 == 0: m.box((x + .4, -6.1, z + .72), (.8, .06, .7), ["White", "Navy", "Red"][(i + j) % 3])
    m.box((0, 0, 17.05), (25.4, 11.4, .5), "Navy"); thai_roof(m, 0, 0, 17.2, 15, 12.6, 4.2, "RoofGreen", "Gold", 1)
    m.box((0, -6.6, 3.1), (6, 3, .25), "Navy"); m.box((0, -5.1, 1.6), (3, .2, 2.6), "Glass"); m.text("DORMITORY", (0, -8.15, 3.4), .6, "Gold")


@mesh
def TrainingGate(m):
    for s in (-1, 1):
        m.box((s * 6, 0, 3.6), (2.2, 2.6, 7.2), "Navy", bev=.12); m.box((s * 6, -1.34, 3.6), (.3, .1, 6), "NeonCyan"); m.box((s * 6, 0, .3), (2.8, 3.2, .6), "Concrete"); m.box((s * 4.75, 0, 3.4), (.2, 1.2, 6.2), "NeonCyan")
    m.box((0, 0, 7.5), (15, 2.8, 1.5), "White", bev=.12); m.box((0, 0, 8.36), (15.6, 3.2, .24), "Gold"); m.box((0, -1.46, 7.5), (11, .1, 1.05), "Black"); m.text("TRAINING FIELD 07", (0, -1.55, 7.5), .78, "NeonCyan", depth=.04)
    m.prism([(-3, 8.4), (3, 8.4), (0, 10.4)], -.6, .6, "Gold"); m.prism([(-2.3, 8.55), (2.3, 8.55), (0, 10.05)], -.72, .72, "Navy")


@mesh
def BigScreen(m):
    for s in (-1, 1): m.box((s * 3.6, .3, 2.6), (.5, .5, 5.2), "MetalDark"); m.box((s * 3.6, .3, .2), (1.4, 1.6, .4), "Concrete")
    m.box((0, 0, 6.6), (10.4, .7, 5.9), "Black", bev=.1); m.box((0, -.38, 6.6), (9.8, .06, 5.3), "Screen"); m.box((0, -.42, 4.25), (9.8, .05, .6), "Red")
    m.text("LIVE", (-4.1, -.46, 8.8), .55, "White"); m.cyl((-4.95, -.45, 8.8), .13, .05, "NeonRed", (90, 0, 0)); m.text("AVA ENTRANCE EXAM", (.2, -.46, 7.1), .85, "White"); m.text("ถ่ายทอดสด สอบภาคสนาม", (.1, -.46, 5.9), .62, "PaintYellow"); m.text("TRUST INDEX  72.4", (0, -.47, 4.25), .42, "White")


@mesh
def Monument(m):
    m.cyl((0, 0, .25), 4.6, .5, "Concrete", n=32); m.cyl((0, 0, .52), 4.1, .08, "Glass", n=32); m.cyl((0, 0, .8), 2, 1.2, "White", n=8, r2=1.5, smooth=False)
    m.cyl((0, 0, 1.45), 1.6, .12, "Gold", n=8, smooth=False)
    for i in range(3):
        a = math.radians(i * 120); m.cyl((math.cos(a) * .55, math.sin(a) * .55, 3.4), .5, 4.2, "Gold", (math.degrees(math.sin(a)) * .16, -math.degrees(math.cos(a)) * .16 + 0, 0), 4, .06, False)
    m.ball((0, 0, 5.2), .75, "NeonCyan"); 
    for i in range(24):
        a = i * math.pi / 12; m.box((math.cos(a) * 1.35, math.sin(a) * 1.35, 5.2), (.1, .37, .16), "White", (0, 0, math.degrees(a)))


@mesh
def Tree(m):
    m.cyl((0, 0, 1.3), .24, 2.6, "Trunk", (2, 3, 0), 8, .15)
    for a, b in ((40, 20), (-35, -30), (10, 150)): m.cyl((math.sin(math.radians(b)) * .4, math.cos(math.radians(b)) * .4, 2.6), .1, 1.4, "Trunk", (-a * math.cos(math.radians(b)), a * math.sin(math.radians(b)), 0), 6, .05)
    for x, y, z, r, t in ((0, 0, 3.7, 1.5, 0), (1.05, .3, 3.3, 1.05, 1), (-1.05, .4, 3.4, 1.1, 0), (.2, -1.0, 3.25, 1.05, 1), (-.2, .9, 4.2, 1.0, 1)): m.ball((x, y, z), r, "Leaf" if t == 0 else "LeafLight", (1, 1, .78), 2, smooth=False)


@mesh
def Palm(m):
    x = 0
    for i in range(9): m.cyl((x, 0, .35 + i * .68), .2 - i * .009, .74, "Trunk", (0, 3 + i * .7, 0), 8, .17 - i * .009); x += .035 + i * .009
    for i in range(10):
        a = i * 36; r = math.radians(a)
        for k in range(4):
            d = .5 + k * .72; m.box((x + math.cos(r) * d, math.sin(r) * d, 6.45 + .25 * k - .22 * k * k), (.8, .5 - k * .09, .04), "Leaf" if i % 2 else "LeafLight", (0, 0, 0) if 0 else (0, 0, a))
    for i in range(3): m.ball((x + .2 * math.cos(i * 2.1), .2 * math.sin(i * 2.1), 6.2), .16, "Orange", sub=1)


@mesh
def Planter(m):
    m.box((0, 0, .28), (3, 1, .56), "Concrete", bev=.05); m.box((0, 0, .57), (2.8, .8, .04), "Soil")
    for i in range(7): m.ball((-1.2 + i * .4, R.uniform(-.12, .12), .8), .34, "Leaf" if i % 2 else "LeafLight", (1, 1, .85), 1, smooth=False)
    for i in range(6): m.ball((-1.1 + i * .43, -.3, 1.0), .08, ["Pink", "PaintYellow", "White"][i % 3], sub=1)


@mesh
def Bench(m):
    for i in range(4): m.box((0, -.21 + i * .14, .46), (1.8, .11, .05), "Wood")
    for i in range(3): m.box((0, .27, .62 + i * .15), (1.8, .04, .11), "Wood", (-8, 0, 0))
    for s in (-1, 1): m.box((s * .75, 0, .22), (.08, .5, .44), "MetalDark"); m.box((s * .75, .27, .7), (.06, .06, .6), "MetalDark")


@mesh
def Lamp(m):
    m.cyl((0, 0, .15), .2, .3, "Navy", n=10); m.cyl((0, 0, 2.5), .07, 4.8, "Navy", n=8, r2=.05); m.box((0, -.45, 4.85), (.12, 1.1, .08), "Navy"); m.box((0, -.75, 4.79), (.26, .5, .06), "LampWarm"); m.box((0, -.06, 3.4), (.04, .02, 1.5), "Blue"); m.box((.38, 0, 3.4), (.66, .03, 1.5), "Blue"); m.text("AVA", (.38, -.03, 3.5), .28, "White", depth=.01)


@mesh
def FlagPole(m):
    m.cyl((0, 0, .3), 1.1, .6, "White", n=16); m.cyl((0, 0, 6.5), .08, 12.4, "Metal", n=8, r2=.05); m.ball((0, 0, 12.8), .16, "Gold")
    for i, c in enumerate(("Red", "White", "Navy", "Navy", "White", "Red")): m.box((1.45, 0, 12.2 - i * .3), (2.7, .03, .3), c)


@mesh
def FoodKiosk(m):
    m.box((0, 0, .5), (2.4, 1.3, 1), "Orange", bev=.04); m.box((0, 0, 1.03), (2.6, 1.5, .07), "Metal")
    for sx in (-1, 1):
        for sy in (-1, 1): m.cyl((sx * 1.15, sy * .6, 1.6), .03, 1.2, "Metal", n=6)
    for i in range(8): m.box((-1.4 + i * .4, -.1, 2.35), (.4, 2.2, .05), "White" if i % 2 else "Red", (14, 0, 0))
    m.box((-.5, 0, 1.3), (.8, .7, .45), "Glass"); m.cyl((.55, 0, 1.22), .26, .32, "Metal", n=12); m.box((0, -.68, .55), (1.6, .03, .5), "White"); m.text("กาแฟ", (0, -.7, .56), .34, "Red", depth=.01)
    for sx in (-1, 1): m.cyl((sx * .8, 0, .22), .24, .07, "Rubber", (90, 0, 0), 14)


@mesh
def TableSet(m):
    m.cyl((0, 0, .72), .5, .04, "White", n=16); m.cyl((0, 0, .36), .05, .7, "White", n=8); m.cyl((0, 0, .03), .28, .05, "White", n=12); m.cyl((0, 0, 1.6), .025, 1.7, "Metal", n=6); m.cyl((0, 0, 2.3), 1.35, .4, "Red", n=8, r2=.03, smooth=False)
    for i in range(3):
        a = math.radians(i * 120 + 30); x, y = math.cos(a) * .85, math.sin(a) * .85; m.box((x, y, .44), (.36, .36, .04), "Blue")
        for sx in (-1, 1):
            for sy in (-1, 1): m.box((x + sx * .14, y + sy * .14, .21), (.04, .04, .42), "Blue")


@mesh
def Fence(m):
    m.box((0, 0, .25), (6, .3, .5), "White")
    for i in range(13): m.box((-2.9 + i * .483, 0, 1.3), (.05, .05, 1.7), "Navy")
    for z in (.7, 1.95): m.box((0, 0, z), (6, .06, .08), "Navy")
    for s in (-1, 1): m.box((s * 3, 0, 1.2), (.36, .4, 2.4), "White"); m.box((s * 3, 0, 2.46), (.48, .5, .12), "Gold")


# =========================================================================== เมืองร้างจำลอง
def shophouse(m, wall, floors, sign, signmat, ruined=False, shutter="Metal"):
    W, D = 5, 9; H = 3.6 + (floors - 1) * 3.1
    m.box((0, 0, H / 2), (W, D, H), wall); y = -D / 2
    m.box((0, y - .03, 1.55), (W - .7, .1, 2.9), shutter)
    for i in range(9): m.box((0, y - .1, .3 + i * .31), (W - .7, .05, .05), "MetalDark")
    m.box((0, y - .75, 3.3), (W, 1.5, .16), "Concrete"); m.box((0, y - .75, 3.02), (W - .1, 1.6, .1), signmat if ruined else "Green", (10, 0, 0))
    m.box((0, y - .95, 3.75), (W - .9, .18, .85), signmat); m.text(sign, (0, y - 1.06, 3.76), .62, "White" if signmat != "White" else "Red", depth=.03)
    for s in (-1, 1): m.box((s * (W / 2 - .12), y - .1, H / 2), (.24, .3, H), "White")
    for f in range(1, floors):
        z = 3.6 + (f - 1) * 3.1; m.box((0, y - .45, z + .06), (W - .3, .9, .14), "Concrete")
        for i in range(11): m.box((-W / 2 + .4 + i * .42, y - .85, z + .5), (.05, .05, .8), "MetalDark")
        m.box((0, y - .85, z + .92), (W - .4, .08, .07), "MetalDark")
        for s in (-1, 1):
            m.box((s * 1.15, y - .02, z + 1.5), (1.5, .1, 1.9), "GlassDark"); m.box((s * 1.15, y - .1, z + 1.5), (.06, .06, 1.9), "Wood")
            for q in (-1, 1): m.box((s * 1.15 + q * .88, y - .12, z + 1.5), (.28, .07, 1.9), "Wood", (0, 0, q * 12))
        if f % 2: m.box((W / 2 - .75, y - .5, z + .4), (.9, .45, .6), "White"); m.cyl((W / 2 - .85, y - .74, z + .4), .22, .03, "MetalDark", (90, 0, 0), 12)
    if ruined:
        for i in range(9): m.box((-W / 2 + .3 + i * .56, R.uniform(-3, 3), H + R.uniform(-.1, .5)), (R.uniform(.5, 1.1), R.uniform(1, 4), R.uniform(.4, 1.3)), wall, (R.uniform(-14, 14), R.uniform(-14, 14), R.uniform(0, 40)))
        for i in range(5): m.cyl((-2 + i, y + .8, H + .6), .025, 1.5, "Rust", (R.uniform(-25, 25), R.uniform(-25, 25), 0), 5)
        m.box((.9, y - .06, H - 1.3), (1.6, .12, 1.4), "Black", (0, 12, 0))
    else:
        m.box((0, 0, H + .3), (W + .15, D + .15, .6), "White"); m.cyl((1.2, 2, H + 1.3), .7, 1.5, "Metal", n=14); m.cyl((1.2, 2, H + .5), .5, .3, "MetalDark"); m.box((-1.3, 1.5, H + 1.2), (1.7, 2, 1.8), wall); m.cyl((-1.5, -2.5, H + 1.6), .03, 2.4, "Metal", n=5)
        for i in range(4): m.box((-1.5, -2.5, H + 1.9 + i * .22), (.9 - i * .12, .03, .03), "Metal")

@mesh
def ShophouseA(m): shophouse(m, "Peach", 3, "ตลาด", "Red")
@mesh
def ShophouseB(m): shophouse(m, "Mint", 4, "ขายยา", "Green")
@mesh
def ShophouseC(m): shophouse(m, "SkyWall", 3, "อาหาร", "Orange")
@mesh
def ShophouseD(m): shophouse(m, "PinkWall", 4, "ทอง", "Red", shutter="Gold")
@mesh
def ShophouseRuinA(m): shophouse(m, "ConcreteDark", 3, "ซอย 7", "Rust", True, "Rust")
@mesh
def ShophouseRuinB(m): shophouse(m, "Cream", 2, "ปลอดภัย", "Navy", True, "Rust")


@mesh
def Convenience(m):
    m.box((0, 0, 2), (11, 9, 4), "White"); m.box((0, -4.56, 1.65), (9.6, .1, 2.8), "Glass")
    for i in range(5): m.box((-4.8 + i * 2.4, -4.65, 1.65), (.1, .1, 2.8), "Metal")
    for z, c in ((3.45, "Orange"), (3.8, "White"), (4.1, "Green")): m.box((0, -4.7, z), (11.2, .4, .34), c)
    m.box((0, -4.95, 4.75), (4.4, .25, 1.3), "Green"); m.text("24 ชม.", (0, -5.1, 4.75), .9, "LampWarm"); m.box((0, 0, 4.2), (11.3, 9.3, .4), "Concrete"); m.box((0, -5.1, .1), (11, 1.4, .2), "Sidewalk")
    for i in range(3): m.box((-3 + i * 3, 1, 4.8), (1.4, 1.2, .9), "Metal")


@mesh
def Skytrain(m):
    m.cyl((0, 0, 4.4), .95, 8.8, "Concrete", n=16); m.box((0, 0, 9.0), (7.2, 2.2, 1.1), "Concrete", bev=.2); m.box((0, 0, 10.2), (6.4, 20, 1.3), "Concrete", taper=None); m.box((0, 0, 9.55), (3.6, 20, .3), "ConcreteDark")
    for s in (-1, 1): m.box((s * 3.1, 0, 11.3), (.25, 20, 1), "Concrete"); m.box((s * 1.4, 0, 10.95), (.5, 20, .3), "ConcreteDark")
    m.box((0, -.0, 1), (2.4, 2.4, 1.2), "PaintYellow", bev=.06)
    for i in range(4): m.box((-.9 + i * .6, -1.22, 1), (.22, .04, 1.1), "Black", (0, 30, 0))


@mesh
def Car(m):
    m.box((0, 0, .58), (1.78, 4.3, .5), "Blue", bev=.12); m.box((0, .15, 1.08), (1.55, 2.3, .56), "GlassDark", bev=.1, taper=(.82, .72)); m.box((0, .15, 1.38), (1.26, 1.6, .06), "Blue", bev=.02)
    for sx in (-1, 1):
        for y in (-1.35, 1.35): m.cyl((sx * .82, y, .34), .34, .24, "Rubber", (0, 90, 0), 16); m.cyl((sx * .95, y, .34), .19, .03, "Metal", (0, 90, 0), 10)
        m.box((sx * .62, -2.13, .66), (.34, .06, .15), "LampWarm"); m.box((sx * .66, 2.13, .68), (.3, .06, .14), "Red"); m.box((sx * .95, -.6, .95), (.16, .1, .12), "Blue")
    m.box((0, -2.15, .42), (.9, .05, .16), "Black"); m.box((0, 2.15, .46), (.5, .04, .13), "White")


@mesh
def TukTuk(m):
    m.box((0, .45, .62), (1.35, 1.7, .5), "Blue", bev=.06); m.box((0, -.75, .55), (.75, .9, .4), "Blue", bev=.08, taper=(.9, .8)); m.box((0, .8, 1.0), (1.2, .3, .7), "Red", bev=.06); m.box((0, .4, .92), (1.2, .7, .14), "Red", bev=.04); m.box((0, -.35, .95), (.6, .35, .12), "Black")
    m.box((0, .15, 1.98), (1.5, 2.5, .09), "PaintYellow", bev=.03); m.box((0, -1.12, 2.02), (1.2, .08, .3), "Red"); m.text("TAXI", (0, -1.17, 2.02), .24, "White", depth=.01)
    for s in (-1, 1): m.cyl((s * .65, 1.2, 1.5), .025, 1.0, "Metal", n=6); m.cyl((s * .55, -.9, 1.4), .025, 1.2, "Metal", (8, 0, 0), 6); m.cyl((s * .6, .95, .3), .3, .16, "Rubber", (0, 90, 0), 14); m.box((s * .68, .5, .78), (.03, 1.5, .1), "PaintYellow")
    m.box((0, -1.0, 1.45), (1.05, .04, .6), "Glass", (8, 0, 0)); m.cyl((0, -1.2, .3), .3, .13, "Rubber", (0, 90, 0), 14); m.cyl((0, -1.25, .78), .12, .1, "LampWarm", (90, 0, 0), 12); m.cyl((0, -.85, 1.12), .02, .7, "Metal", (0, 90, 0), 6)


@mesh
def Vending(m):
    m.box((0, 0, .95), (1.05, .8, 1.9), "Red", bev=.04); m.box((-.12, -.41, 1.15), (.68, .03, 1.1), "Glass"); m.box((.38, -.41, 1.2), (.18, .03, .5), "Black"); m.box((0, -.41, .32), (.75, .03, .22), "Black"); m.box((0, -.41, 1.8), (.95, .03, .12), "LampWarm")
    for i in range(3):
        for j in range(4): m.cyl((-.36 + j * .16, -.43, .78 + i * .34), .045, .2, ["Orange", "Green", "Blue", "White"][(i + j) % 4], n=8)


@mesh
def Crate(m):
    m.box((0, 0, .5), (1, 1, 1), "Wood")
    for s in (-1, 1):
        for z in (.07, .93): m.box((0, s * .5, z), (1.06, .06, .14), "Trunk"); m.box((s * .5, 0, z), (.06, 1.06, .14), "Trunk")
        m.box((0, s * .51, .5), (.1, .04, 1.1), "Trunk", (0, 45, 0))
@mesh
def Barrier(m):
    m.prism([(-.3, 0), (.3, 0), (.24, .22), (.1, .42), (.08, .9), (-.08, .9), (-.1, .42), (-.24, .22)], -1, 1, "Concrete")
    for i in range(4): m.box((0, -.75 + i * .5, .7), (.19, .22, .2), "Orange" if i % 2 == 0 else "White")
@mesh
def TrashBin(m):
    for s, c in ((-1, "Green"), (1, "PaintYellow")): m.box((s * .36, 0, .5), (.6, .6, .95), c, bev=.04, taper=(1.08, 1.08)); m.box((s * .36, 0, 1.02), (.68, .68, .1), "Black", bev=.02)
@mesh
def TrafficLight(m):
    m.cyl((0, 0, 2.6), .09, 5.2, "MetalDark", n=8); m.box((1.5, 0, 5.1), (3.2, .1, .1), "MetalDark"); m.box((2.8, 0, 4.75), (.36, .3, 1.05), "Black", bev=.03)
    for i, c in enumerate(("NeonRed", "PaintYellow", "Green")): m.cyl((2.8, -.17, 5.08 - i * .32), .12, .05, c, (90, 0, 0), 12)
@mesh
def PowerPole(m):
    m.box((0, 0, 4.5), (.28, .28, 9), "Concrete", taper=(.7, .7)); m.box((0, 0, 8.3), (2.2, .14, .14), "Wood"); m.box((0, 0, 7.5), (1.7, .14, .14), "Wood"); m.cyl((.45, -.1, 6.4), .3, .9, "Metal", n=12)
    for k in range(9):  # สายไฟพันกันแบบไทย ๆ
        z = 6.9 + (k % 4) * .14 - .1; x = -.9 + k * .22
        for i in range(10):
            t0, t1 = i / 10, (i + 1) / 10; f = lambda t: z + (8.2 - z) * (1 if k < 4 else 0) - 4 * (.5 + .1 * k) * t * (1 - t)
            dz = f(t1) - f(t0); m.box((x, (t0 + t1) / 2 * 15, (f(t0) + f(t1)) / 2), (.03, 1.53, .03), "Black", (math.degrees(math.atan2(dz, 1.5)), 0, 0))
    m.cyl((.2, 0, 6.85), .28, .12, "Black", (90, 0, 0), 10)
@mesh
def Rubble(m):
    for i in range(16):
        a, r = R.uniform(0, 6.28), R.uniform(0, 1.5); s = R.uniform(.25, .9) * (1.3 - r * .5); m.box((math.cos(a) * r, math.sin(a) * r, s * .3 + (1.5 - r) * .25), (s, s * .8, s * .6), ["Concrete", "ConcreteDark", "Peach"][i % 3], (R.uniform(0, 50), R.uniform(0, 50), R.uniform(0, 90)))
    for i in range(4): m.cyl((R.uniform(-.8, .8), R.uniform(-.8, .8), .9), .025, 1.6, "Rust", (R.uniform(-50, 50), R.uniform(-50, 50), 0), 5)
@mesh
def BusWreck(m):
    m.box((0, 0, 1.75), (2.5, 10.5, 2.5), "Orange", bev=.12); m.box((0, 0, 1.05), (2.54, 10.3, .3), "Cream"); m.box((0, 0, 3.05), (2.3, 9.9, .15), "White")
    for s in (-1, 1):
        for i in range(6): m.box((s * 1.25, -3.8 + i * 1.5, 2.15), (.06, 1.2, .95), "GlassDark" if i % 3 else "Black")
        for y in (-3.3, 3.3): m.cyl((s * 1.12, y, .48), .5, .3, "Rubber", (0, 90, 0), 16)
        m.box((s * .85, -5.26, 1.0), (.4, .06, .25), "LampWarm")
    m.box((0, -5.26, 2.15), (2.1, .06, 1.2), "GlassDark"); m.box((0, -5.28, 2.95), (1.6, .06, .3), "Black"); m.text("AVA 07", (0, -5.32, 2.95), .28, "NeonOrange", depth=.01)
@mesh
def StreetTile(m):
    """ถนน 20x20 ม. พร้อมทางเท้าสองฝั่ง วิ่งตามแกน y"""
    m.box((0, 0, -.1), (12, 20, .2), "Asphalt")
    for s in (-1, 1):
        m.box((s * 8, 0, -.02), (4, 20, .34), "Sidewalk"); m.box((s * 6.05, 0, .0), (.16, 20, .32), "PaintWhite"); m.box((s * 5.5, 0, .005), (.12, 20, .01), "PaintYellow")
        for i in range(10): m.box((s * 6.04, -9 + i * 2, .01), (.2, 1, .33), "Red")
    for i in range(4): m.box((0, -7.5 + i * 5, .005), (.16, 2.4, .012), "PaintWhite")
@mesh
def CrossTile(m):
    m.box((0, 0, -.1), (20, 20, .2), "Asphalt")
    for r in range(4):
        a = math.radians(r * 90)
        for i in range(7):
            x, y = -4.5 + i * 1.5, -8; m.box((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), .005), (.75, 2.6, .012) if r % 2 == 0 else (2.6, .75, .012), "PaintWhite")
@mesh
def Ground(m): m.box((0, 0, -.5), (1, 1, 1), "Sidewalk")
@mesh
def GroundGrass(m): m.box((0, 0, -.5), (1, 1, 1), "Grass")
@mesh
def PlazaTile(m):
    """ลานหน้าโรงเรียน 10x10"""
    m.box((0, 0, -.1), (10, 10, .2), "Concrete")
    for i in range(5):
        for j in range(5):
            if (i + j) % 2 == 0: m.box((-4 + i * 2, -4 + j * 2, .004), (1.94, 1.94, .012), "Cream" if (i * j) % 3 == 0 else "White")
    for s in (-1, 1): m.box((s * 4.96, 0, .006), (.08, 10, .014), "Gold")


@mesh
def Skyline(m):
    r = random.Random(3)
    for i in range(64):
        a = i / 64 * 2 * math.pi + r.uniform(-.03, .03); d = r.uniform(120, 175); w, dp, h = r.uniform(10, 22), r.uniform(10, 20), r.uniform(16, 78) * (1.25 if i % 7 == 0 else .8)
        x, y = math.cos(a) * d, math.sin(a) * d; deg = math.degrees(a) + 90; wall = r.choice(["White", "SkyWall", "Concrete", "Cream", "ConcreteDark", "Mint"])
        m.box((x, y, h / 2), (w, dp, h), wall, (0, 0, deg))
        for k in range(int(h // 5)):
            if k % 2 == 0 or i % 3 == 0: m.box((x, y, 4 + k * 5), (w + .3, dp + .3, 2), "Glass" if i % 2 else "GlassDark", (0, 0, deg))
        if i % 4 == 0: m.box((x, y, h + 2), (w * .5, dp * .5, 4), "Navy" if i % 8 else "Gold", (0, 0, deg))
        if i % 7 == 0: m.cyl((x, y, h + 9), .5, 14, "Metal", n=6, r2=.1)


# =========================================================================== สเตเดียม
RAD = 26
@mesh
def ArenaStand(m):
    """อัฒจันทร์ 1/16 วง; จุดกำเนิดอยู่กลางสนาม หันไปทาง +y"""
    a0 = math.pi / 16
    def ring(r0, r1, z0, z1, mat, n=3):
        for i in range(n):
            t0, t1 = -a0 + 2 * a0 * i / n, -a0 + 2 * a0 * (i + 1) / n; P = []
            for z in (z0, z1):
                for r, t in ((r0, t0), (r0, t1), (r1, t1), (r1, t0)): P.append((math.sin(t) * r, math.cos(t) * r, z))
            m.poly(P, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], mat)
    ring(RAD, RAD + .8, -.2, 2.6, "Navy"); ring(RAD - .05, RAD + .02, 1.1, 1.9, "Screen"); ring(RAD - .06, RAD + .85, 2.6, 2.75, "NeonCyan"); ring(RAD + .1, RAD + .2, 2.75, 3.9, "Glass")
    for k in range(7):
        ring(RAD + .8 + k * 1.4, RAD + 2.2 + k * 1.4, 0, 2.3 + k * .85, "Concrete" if k % 2 else "White")
        for i in range(8 + k // 2):
            if R.random() < .14: continue
            t = -a0 * .92 + 2 * a0 * .92 * (i + .5) / (8 + k // 2) + R.uniform(-.008, .008); r = RAD + 1.55 + k * 1.4; z = 2.3 + k * .85
            x, y = math.sin(t) * r, math.cos(t) * r; m.box((x, y, z + .42), (.44, .32, .72), R.choice(["CrowdA", "CrowdB", "CrowdC", "Navy", "Pink", "Green"]), (0, 0, -math.degrees(t))); m.ball((x, y, z + .95), .17, "Skin", sub=1); m.ball((x, y + .03, z + 1.0), .175, R.choice(["Black", "Trunk", "Black"]), sub=1)
            if R.random() < .3: m.box((x + .24, y - .1, z + 1.05), (.09, .09, .55), R.choice(["NeonCyan", "NeonOrange", "NeonPink"]))
    ring(RAD + 10.6, RAD + 11.2, 0, 13, "White"); ring(RAD + 4, RAD + 11.5, 13, 13.4, "Navy"); ring(RAD + 3.9, RAD + 4.1, 12.8, 13.5, "NeonCyan")
@mesh
def ArenaFloor(m):
    m.cyl((0, 0, -.25), RAD + .4, .5, "ConcreteDark", n=64); m.cyl((0, 0, .004), 17, .012, "Navy", n=64); m.cyl((0, 0, .012), 16.6, .012, "Concrete", n=64); m.cyl((0, 0, .02), 6.4, .012, "Gold", n=48); m.cyl((0, 0, .028), 6.1, .012, "Navy", n=48); m.text("AVA", (0, 0, .04), 4.4, "White", (0, 0, 0), .006)
    for i in range(12): a = i * math.pi / 6; m.box((math.cos(a) * 21.5, math.sin(a) * 21.5, .006), (7, .25, .014), "NeonCyan", (0, 0, math.degrees(a)))
@mesh
def ArenaPylon(m):
    m.cyl((0, 0, .3), 1.1, .6, "Navy", n=8, smooth=False); m.box((0, 0, 2.6), (.9, .9, 4.2), "White", bev=.12, taper=(.7, .7)); m.box((0, 0, 2.6), (.3, 1.0, 3.6), "NeonCyan", taper=(1, .72)); m.ball((0, 0, 5.2), .45, "NeonCyan")
@mesh
def ArenaCube(m):
    """จอสี่ด้านแขวนกลางสนาม"""
    m.box((0, 0, 0), (7, 7, 4.2), "Black", bev=.2)
    for i in range(4):
        r = i * 90; a = math.radians(r); n = (math.sin(a) * 3.55, -math.cos(a) * 3.55); m.box((n[0], n[1], 0), (6.3, .06, 3.6), "Screen", (0, 0, r)); m.text("AVA LIVE", (n[0] * 1.02, n[1] * 1.02, .4), 1.1, "White", (90, 0, r)); m.text("สอบภาคสนาม", (n[0] * 1.02, n[1] * 1.02, -.8), .7, "PaintYellow", (90, 0, r))
    m.box((0, 0, 2.3), (7.6, 7.6, .4), "NeonCyan"); m.cyl((0, 0, 6), .15, 7.4, "Metal")


# =========================================================================== ศัตรูบิน + VFX
@mesh
def Drone(m):
    m.ball((0, 0, 0), .34, "White", (1, 1.15, .62)); m.ball((0, -.24, -.02), .17, "Black", (1, .8, .9)); m.ball((0, -.35, -.02), .075, "NeonRed", sub=2); m.box((0, .1, .2), (.18, .4, .08), "Orange", bev=.02); m.cyl((0, .0, -.24), .07, .2, "MetalDark", n=8); m.cyl((0, -.2, -.3), .045, .34, "MetalDark", (90, 0, 0), 8)
    for sx in (-1, 1):
        for sy in (-1, 1): m.box((sx * .36, sy * .34, .04), (.5, .07, .05), "MetalDark", (0, 0, sx * sy * 42)); m.cyl((sx * .55, sy * .5, .07), .05, .12, "Orange", n=8); 
@mesh
def Rotor(m):
    m.box((0, 0, 0), (.44, .045, .012), "Black"); m.box((0, 0, 0), (.045, .44, .012), "Black")
    for i in range(16): a = i * math.pi / 8; m.box((math.cos(a) * .25, math.sin(a) * .25, 0), (.03, .105, .03), "Metal", (0, 0, math.degrees(a)))
@mesh
def Beacon(m): m.cyl((0, 0, .02), .9, .04, "NeonOrange", n=32); m.cyl((0, 0, .03), .78, .05, "Navy", n=32); m.cyl((0, 0, .25), .12, .5, "Metal", n=10); m.ball((0, 0, .6), .16, "NeonOrange")

def ringfx(m, r0, r1, z0, z1, n=48, a0=0., a1=2 * math.pi):
    P = [(math.cos(a0 + (a1 - a0) * i / n) * r, math.sin(a0 + (a1 - a0) * i / n) * r, z) for i in range(n + 1) for r, z in ((r0, z0), (r1, z1))]
    m.poly(P, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], "FX")
@mesh
def FX_Ring(m): ringfx(m, .82, 1, 0, .02)
@mesh
def FX_Wall(m): ringfx(m, .92, 1, 0, .55)
@mesh
def FX_Sphere(m): m.ball((0, 0, 0), 1, "FX", sub=3)
@mesh
def FX_Slash(m):
    n = 20; P = []
    for i in range(n + 1):
        t = i / n; a = math.radians(-75 + 150 * t); w = .34 * math.sin(math.pi * t) ** .7; P += [(math.sin(a) * (1 - w), -math.cos(a) * (1 - w), 0), (math.sin(a), -math.cos(a), 0)]
    m.poly(P, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], "FX")
@mesh
def FX_Bolt(m): m.cyl((0, -.35, 0), .28, .7, "FX", (90, 0, 0), 16, .0); m.cyl((0, .75, 0), .28, 1.5, "FX", (-90, 0, 0), 16, .0)
@mesh
def FX_Star(m):
    for i in range(8): a = i * 45 + (i % 2) * 8; L = 1 if i % 2 == 0 else .55; m.cyl((math.sin(math.radians(a)) * L / 2, 0, math.cos(math.radians(a)) * L / 2), .09, L, "FX", (0, a, 0), 4, 0, False)
@mesh
def FX_Shard(m): m.poly([(0, 0, .5), (.28, .1, -.1), (-.22, .2, -.2), (0, -.3, -.15), (0, 0, -.5)], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)], "Concrete")


# =========================================================================== ผังด่าน (เมตร, พิกัด Blender)
def layout():
    Z = {"campus": [], "town": [], "stadium": []}
    def put(z, name, x, y, yaw=0, h=0, s=1, **k): Z[z].append(dict(mesh="SM_" + name, p=[x, y, h], yaw=yaw, s=s if isinstance(s, (list, tuple)) else [s, s, s], **k))
    prop = dict(Car=(140, 45000), TukTuk=(90, 28000), Vending=(60, 12000), FoodKiosk=(45, 9000), TableSet=(20, 2500), Crate=(25, 800), TrashBin=(20, 1200), Bench=(40, 4000), TrafficLight=(60, 22000), Planter=(60, 3500), Barrier=(90, 2000), Lamp=(60, 15000))
    def d(z, name, x, y, yaw=0, **k): hp, c = prop[name]; put(z, name, x, y, yaw, hp=hp, cost=c, **k)
    for z in ("campus", "town"): put(z, "Skyline", 0, 0, h=-1)
    # ---- โรงเรียน: ตึกหลักอยู่ทิศ +y หันหน้ามาทาง -y
    c = "campus"
    put(c, "GroundGrass", 0, 0, h=-.03, s=[390, 390, 1])
    for i in range(-3, 4):
        for j in range(-3, 3): put(c, "PlazaTile", i * 10, j * 10, h=.0)
    put(c, "MainBuilding", 0, 38); put(c, "GearLab", -46, 8, 90); put(c, "Dorm", 46, 10, -90); put(c, "TrainingGate", 0, -33, 180); put(c, "Monument", 0, 4); put(c, "BigScreen", 24, 20, -35); put(c, "BigScreen", -24, 20, 35); put(c, "FlagPole", -13, 19)
    for s in (-1, 1):
        for y in (-22, -11, 0, 11): put(c, "Tree", s * 15 + R.uniform(-.4, .4), y, R.uniform(0, 360), s=R.uniform(.95, 1.25)); d(c, "Bench", s * 12.6, y + 5, -90 * s); d(c, "Lamp", s * 11.5, y - .5, 90 * s)
        for y in (-25, -14, -3): put(c, "Planter", s * 18.5, y + 3, 90)
        for i in range(5): put(c, "Palm", s * (37 + (i % 2) * 2), -26 + i * 12, i * 77)
        for i in range(11): put(c, "Fence", s * 60, -57 + i * 6 + 6, 90)
        for i in range(9): put(c, "Fence", s * (11 + i * 6), -36, 0)
        for x in (24, 30): put(c, "Tree", s * x, -30, x * 9, s=1.3)
    for i, (x, y) in enumerate(((22, -8), (26, -13), (22, -18))): d(c, "TableSet", x, y, i * 40)
    d(c, "FoodKiosk", 28.5, -6, -90); d(c, "FoodKiosk", 29, -18, -80); d(c, "Vending", -31, -10, 90); d(c, "Vending", -31, -8.6, 90); d(c, "TrashBin", -30.5, -5.5, 90)
    for i in range(5): d(c, "Crate", -33 + (i % 3) * 1.2, 2 + (i // 3) * 1.2 - i * .1, i * 13)
    # ---- เมืองร้าง: ถนนตัดกันเป็นกากบาท
    t = "town"; put(t, "Ground", 0, 0, h=-.12, s=[390, 390, 1]); put(t, "CrossTile", 0, 0)
    for k in range(1, 4):
        for a in (0, 90, 180, 270): r = math.radians(a); put(t, "StreetTile", -math.sin(r) * k * 20, math.cos(r) * k * 20, a)
    kinds = ["ShophouseA", "ShophouseRuinA", "ShophouseB", "ShophouseC", "ShophouseRuinB", "ShophouseD"]; n = 0
    for a in (0, 90, 180, 270):
        r = math.radians(a)
        for s in (-1, 1):
            for i in range(9):
                lx, ly = s * 14.6, 15.5 + i * 5.02
                if i == 4 and s == 1: n += 1; continue  # ซอยตัด
                if a == 90 and s == 1 and i in (0, 1): 
                    if i == 0: lx2, ly2 = s * 14.6, 18; put(t, "Convenience", lx2 * math.cos(r) - ly2 * math.sin(r), lx2 * math.sin(r) + ly2 * math.cos(r), a - 90 * s)
                    continue
                put(t, kinds[(i * 5 + i * i + (3 if s > 0 else 0) + a // 45) % 6], lx * math.cos(r) - ly * math.sin(r), lx * math.sin(r) + ly * math.cos(r), a - 90 * s * 1 + (0)); n += 1
    for y in (-50, -30, 30, 50): put(t, "Skytrain", 0, y)
    for x in (-10.8, 10.8): 
        for y in (12.5, 27.5, 42.5, -27.5, -42.5, -57.5): put(t, "PowerPole", x * .69, y, 0) if x < 0 else d(t, "Lamp", x * .66, y + 6, -90)
    for (x, y, a) in ((4.4, 18, 4), (-4.2, 31, 184), (3.8, 45, -12), (-3.6, -20, 176), (4.4, -36, 30), (22, 4.2, 92), (38, -4, 268), (-26, -4.4, 250), (-46, 3.6, 88)): d(t, "Car", x, y, a)
    for (x, y, a) in ((-4.4, 15, 170), (17, -4.6, 60), (-18, 4.4, 100), (4.6, -16, 20), (-4.6, -44, 185)): d(t, "TukTuk", x, y, a)
    put(t, "BusWreck", -30, -.5, 78); put(t, "BusWreck", 3.5, 57, 12); put(t, "BusWreck", 57, 1, 96)
    for (x, y) in ((-7.6, 20), (7.8, 33), (-7.8, -24), (28, 7.8), (-36, -7.8), (44, 7.7)): d(t, "Vending", x, y, 90 if abs(x) < 9 and x < 0 else (-90 if abs(x) < 9 else (0 if y > 0 else 180)))
    for (x, y, a) in ((7.8, 21, -90), (-7.8, 38, 90), (7.8, -28, -90), (32, -7.8, 180), (-22, 7.8, 0)): d(t, "FoodKiosk", x, y, a)
    for (x, y) in ((7.6, 24.5), (-7.6, 35), (7.6, -31.5), (35.5, -7.7), (-25.5, 7.7)): d(t, "TableSet", x, y, x * 7)
    for (x, y) in ((-6.8, 11.5), (6.9, -11.4), (12, 7.2), (-12, -7.2), (7.6, 40)): d(t, "TrashBin", x, y, x * 3)
    for (x, y, a) in ((9.6, 9.6, 180), (-9.6, 9.6, 270), (-9.6, -9.6, 0), (9.6, -9.6, 90)): d(t, "TrafficLight", x, y, a)
    for i in range(14): a = i * 2.399; q = 14 + i * 2.6; ax = i % 4; x, y = [(R.uniform(-5, 5), q), (q, R.uniform(-5, 5)), (R.uniform(-5, 5), -q), (-q, R.uniform(-5, 5))][ax]; d(t, "Crate" if i % 3 else "Barrier", x, y, i * 31)
    for (x, y, s) in ((6.6, 28, 1), (-6.4, 46, 1.4), (-6.2, -33, 1.2), (40, 5.6, 1.3), (-40, -6, 1.2), (24, -6, 1), (0, 66, 2.6), (0, -66, 2.6), (66, 0, 2.6), (-66, 0, 2.6), (5, 66, 2.2), (-5, 66, 2.3), (5, -66, 2.2), (-5, -66, 2.4), (66, 5, 2.2), (66, -5, 2.4), (-66, 5, 2.4), (-66, -5, 2.2)): put(t, "Rubble", x, y, x * 11, s=s)
    # ---- สเตเดียม
    q = "stadium"; put(q, "Ground", 0, 0, h=-.55, s=[140, 140, 1]); put(q, "ArenaFloor", 0, 0)
    for i in range(16): put(q, "ArenaStand", 0, 0, i * 22.5)
    for i in range(8): a = math.radians(i * 45 + 22.5); d_ = dict(hp=160, cost=60000); put(q, "ArenaPylon", math.cos(a) * 20, math.sin(a) * 20, i * 45, **d_)
    put(q, "ArenaCube", 0, 0, 45, h=13)
    for z in Z.values():
        for o in z: assert o["mesh"] in MESH, o["mesh"]
    return Z

MARKS = {  # จุดสำคัญ (โซน, x, y, yaw)
    "campus": dict(start=(0, -14, 0), partner=(1.8, -15, 0), npc_gear=(-32, 8, -90), npc_intel=(6, -4, 110), npc_media=(20, 13, 140), npc_zero=(-9, -27, 30), gate=(0, -31, 180)),
    "town": dict(start=(0, -4, 0), partner=(2, -5, 0), civ1=(-7.6, 29, 0), civ2=(37, 7.4, 0), civ3=(7.4, -39, 0), civ4=(-43, -7.2, 0), exitp=(0, 0, 0), e1=(0, 24, 180), e2=(24, 0, 90), e3=(0, -24, 0), e4=(-24, 0, -90)),
    "stadium": dict(start=(0, -14, 0), partner=(3, -15, 0), boss=(0, 11, 180), e1=(-12, 6, 180), e2=(12, 6, 180), e3=(0, 16, 180)),
}
ORIGIN = {"campus": (0, 0), "town": (400, 0), "stadium": (800, 0)}


def main():
    pv = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.scale_length = .01
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    objs = {}
    for name, fn in MESH.items():
        m = Mesh(name); fn(m); objs[name] = m.build(fix="FX" not in name or name in ("SM_FX_Sphere",))
    Z = layout()
    if not pv:
        for n, o in objs.items(): export_static(o, os.path.join(OUT, n + ".fbx"))
        json.dump({k: dict(color=v[0], rough=v[1], metal=v[2], glow=v[3]) for k, v in MATS.items()}, open(os.path.join(ROOT, "SourceArt", "env_materials.json"), "w"), indent=1)
        lv = {}
        for z, items in Z.items():
            ox, oy = ORIGIN[z]
            lv[z] = dict(origin=[ox * 100, -oy * 100, 0], marks={k: [round((ox + x) * 100, 1), round(-(oy + y) * 100, 1), round(-yaw - 90, 1)] for k, (x, y, yaw) in MARKS[z].items()},
                         items=[dict(m=o["mesh"], x=round((ox + o["p"][0]) * 100, 1), y=round(-(oy + o["p"][1]) * 100, 1), z=round(o["p"][2] * 100, 1), yaw=round(-o["yaw"], 1), s=[round(v, 3) for v in o["s"]], hp=o.get("hp", 0), cost=o.get("cost", 0)) for o in items])
        json.dump(lv, open(os.path.join(ROOT, "Content", "AVAData", "level.json"), "w"), separators=(",", ":"))
        print("OK", len(objs), "meshes", sum(len(o.data.polygons) for o in objs.values()), "polys", {k: len(v) for k, v in Z.items()})
        return
    from env_preview import render
    render(objs, Z, MARKS, MATS, pv, only)


if __name__ == "__main__":
    main()
