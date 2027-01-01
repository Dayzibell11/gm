"""ชุดสร้าง mesh ของเมืองแฟนตาซี: หน่วยเมตร แกน z ขึ้น หน้าบ้านหัน -y
พื้นที่ทำงานเรียก "facade space": x ไปตามกำแพง, -y คือด้านนอก, z ขึ้น"""
import contextlib, math, os, random, sys
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textures

ROOT = textures.ROOT
SRC = os.path.join(ROOT, "SourceArt", "FantasyCity")
SIZE = {k: v[1] for k, v in textures.TEX.items()}
GRAIN = {"Timber", "Planks", "PlanksGrey", "Logs", "Books"}
# วัสดุพิเศษ: ใช้ texture ชุดไหน + ความแรงเรืองแสง
EXTRA = {"Glow": ("Paint", 4.0), "Crystal": ("Paint", .55), "GlassLit": ("Glass", .9), "Skin": ("Paint", 0), "Cloth": ("Fabric", 0), "Banner": ("Signs", 0), "Blade": ("Fabric", 0)}
TWO_SIDED = {"Falls", "Foliage", "Smoke", "Fabric", "Cloth", "Banner", "Blade", "Carpet"}
for k, (b, _) in EXTRA.items(): SIZE[k] = SIZE[b]
D2R = math.pi / 180


def lin(h):
    if not isinstance(h, str): return tuple(h)
    h = h.lstrip("#"); return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))


class Kit:
    def __init__(self, name, seed=0):
        self.name = name; self.V = []; self.F = []; self.U = []; self.C = []; self.M = []; self.S = []; self.mats = []; self.mx = Matrix(); self.r = random.Random(seed or name); self.NV = {}
        self.props = []; self.doors = []; self.lights = []; self.smoke = []; self.jit = .07

    # ------------------------------------------------------------ พื้นฐาน
    @contextlib.contextmanager
    def at(self, x=0, y=0, z=0, yaw=0, pitch=0, roll=0, s=1):
        old = self.mx; sc = s if isinstance(s, (tuple, list)) else (s, s, s)
        self.mx = old @ Matrix.LocRotScale(Vector((x, y, z)), Euler((pitch * D2R, roll * D2R, yaw * D2R)), Vector(sc))
        yield self
        self.mx = old

    def _pose(self, x, y, z, yaw):
        p = self.mx @ Vector((x, y, z)); d = self.mx.to_3x3() @ Vector((math.cos(yaw * D2R), math.sin(yaw * D2R), 0))
        return [round(p.x, 3), round(p.y, 3), round(p.z, 3)], round(math.degrees(math.atan2(d.y, d.x)), 2)

    def prop(self, name, x, y, z=0, yaw=0, s=1):
        p, a = self._pose(x, y, z, yaw); self.props.append(dict(m=name, p=p, yaw=a, s=s))

    def door(self, kind, x, y, z, yaw=0, open=100, flip=False):
        """x,y = จุดบานพับ ; yaw = ทิศของบานตอนปิด (แกน +x ของบาน)"""
        p, a = self._pose(x, y, z, yaw); self.doors.append(dict(m=kind, p=p, yaw=a, open=-open if flip else open))

    def light(self, x, y, z, power=1., color="#ffd6a0"): p, _ = self._pose(x, y, z, 0); self.lights.append(dict(p=p, e=power, c=color))
    def puff(self, x, y, z): p, _ = self._pose(x, y, z, 0); self.smoke.append(p)

    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def col(self, tint, jit=None, m=None):
        e = .42 if m in GRAIN else 1.25 if m in ("Glow", "Crystal") else .74; c = tuple(v ** e for v in lin(tint)) if tint else (1, 1, 1); j = self.jit if jit is None else jit; k = 1 + self.r.uniform(-j, j * .6); return tuple(min(1, v * k) for v in c)

    def face(self, pts, m, tint=None, uv=None, n=None, u=None, off=(0, 0), smooth=False, c=None, raw=False, k=1.0):
        """pts เรียงทวนเข็มเมื่อมองจากด้านนอก (ใส่ n ช่วยกลับด้านให้) ; uv เป็นเมตร เว้นว่าง = คำนวณเอง ; raw = uv 0..1"""
        P = [Vector(p) for p in pts]; nn = Vector()
        for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; nn += a.cross(b)
        if nn.length < 1e-10: return
        nn.normalize()
        if n is not None and nn.dot(Vector(n)) < 0: P.reverse(); nn = -nn; uv = uv[::-1] if uv else None
        if uv is None:
            if u is not None: a = Vector(u)
            elif abs(nn.z) < .999: a = Vector((0, 0, 1)).cross(nn).normalized()
            else: a = Vector((1, 0, 0))
            b = nn.cross(a); uv = [(p.dot(a) + off[0], p.dot(b) + off[1]) for p in P]
        s = 1 if raw else SIZE[m] * k; b = len(self.V)
        self.V += [tuple(self.mx @ p) for p in P]; self.F.append(tuple(range(b, b + len(P)))); self.U += [(p[0] / s, p[1] / s) for p in uv]; self.C.append(c or self.col(tint, m=m)); self.M.append(self.mi(m)); self.S.append(smooth)

    def box(self, c, s, m, rot=(0, 0, 0), tint=None, bev=0, grain=None, skip="", taper=1, taper_y=None, jit=None):
        """c = กลางกล่อง, s = ขนาดเต็ม, skip = หน้าที่ไม่ต้องสร้าง เช่น 'B' ล่าง 'T' บน"""
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2; ty = taper if taper_y is None else taper_y; col = self.col(tint, jit, m); off = (self.r.random() * 3, self.r.random() * 3) if m in GRAIN else (c[0] + c[1], c[2])
        g = (grain or "xyz"[max(range(3), key=lambda i: s[i])]) if m in GRAIN else None; gv = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}.get(g)
        def P(x, y, z): k = z / hz * .5 + .5 if hz else 0; return (x * (1 - k + k * taper), y * (1 - k + k * ty), z)
        old = self.mx; self.mx = old @ Matrix.LocRotScale(Vector(c), Euler([a * D2R for a in rot]), None); b = min(bev, hx * .9, hy * .9, hz * .9)
        faces = {"F": ((0, -1, 0), (1, 0, 0), (0, 0, 1)), "K": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), "R": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "L": ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), "T": ((0, 0, 1), (1, 0, 0), (0, 1, 0)), "B": ((0, 0, -1), (-1, 0, 0), (0, 1, 0))}
        H = Vector((hx, hy, hz))
        for key, (n, a, e) in faces.items():
            if key in skip: continue
            n, a, e = Vector(n), Vector(a), Vector(e); d = abs(n.dot(H)); w = abs(a.dot(H)) - b; q = abs(e.dot(H)) - b
            pts = [P(*(n * d + a * w * i + e * q * j)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            uu = None if gv is None or abs(n.dot(Vector(gv))) > .5 else gv
            self.face(pts, m, c=col, off=off, u=uu, n=n)
        if b > 0:
            lit = tuple(min(1, v * 1.12) for v in col); A = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]; hh = (hx, hy, hz)
            for i in range(3):
                j, k = (i + 1) % 3, (i + 2) % 3
                for sj in (-1, 1):
                    for sk in (-1, 1):
                        l = A[i] * (hh[i] - b); p1 = A[j] * sj * hh[j] + A[k] * sk * (hh[k] - b); p2 = A[j] * sj * (hh[j] - b) + A[k] * sk * hh[k]
                        self.face([P(*(p1 - l)), P(*(p1 + l)), P(*(p2 + l)), P(*(p2 - l))], m, c=lit, off=off, n=A[j] * sj + A[k] * sk, u=A[i] if gv else None)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1): self.face([P(sx * hx, sy * (hy - b), sz * (hz - b)), P(sx * (hx - b), sy * hy, sz * (hz - b)), P(sx * (hx - b), sy * (hy - b), sz * hz)], m, c=lit, n=(sx, sy, sz))
        self.mx = old

    def beam(self, a, b, w, h, m="Timber", tint=None, bev=0, up=(0, 0, 1)):
        """ท่อนไม้จาก a ถึง b"""
        a, b = Vector(a), Vector(b); d = b - a; L = d.length; x = d.normalized(); y = Vector(up).cross(x)
        if y.length < 1e-4: y = Vector((0, 1, 0)).cross(x)
        y.normalize(); z = x.cross(y); old = self.mx; self.mx = old @ Matrix.Translation((a + b) / 2) @ Matrix((x, y, z)).transposed().to_4x4(); self.box((0, 0, 0), (L, w, h), m, tint=tint, bev=bev, grain="x"); self.mx = old

    def lathe(self, prof, m, n=12, c=(0, 0, 0), rot=(0, 0, 0), tint=None, smooth=True, fold=None, cap=True, arc=None, scale=(1, 1), jit=None, kuv=1.0):
        """หมุนรูปหน้าตัด [(r, z), ...] จากล่างขึ้นบน ; fold(a, z) ปรับรัศมี ทำจีบผ้าได้ ; arc=(องศาเริ่ม, จบ)"""
        old = self.mx; self.mx = old @ Matrix.LocRotScale(Vector(c), Euler([a * D2R for a in rot]), None); col = self.col(tint, jit, m); a0, a1 = (0, 360) if arc is None else arc; nr = len(prof); base = len(self.V); cols = n + 1
        ln = [0]
        for i in range(1, nr): ln.append(ln[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        R = max(p[0] for p in prof); s = SIZE[m] * kuv; per = 2 * math.pi * R * (a1 - a0) / 360; per = max(1, round(per / s)) if arc is None else per / s
        for i, (r, z) in enumerate(prof):
            for j in range(cols):
                a = (a0 + (a1 - a0) * (j % n if arc is None else j) / n) * D2R; q = r * (fold(a, z) if fold else 1); self.V.append(tuple(self.mx @ Vector((math.cos(a) * q * scale[0], math.sin(a) * q * scale[1], z))))
        k = self.mi(m)
        for i in range(nr - 1):
            for j in range(n):
                q = [base + i * cols + j, base + i * cols + j + 1, base + (i + 1) * cols + j + 1, base + (i + 1) * cols + j]; uv = [(j / n * per, ln[i] / s), ((j + 1) / n * per, ln[i] / s), ((j + 1) / n * per, ln[i + 1] / s), (j / n * per, ln[i + 1] / s)]
                if prof[i][0] < 1e-5: q.pop(1); uv.pop(1)
                elif prof[i + 1][0] < 1e-5: q.pop(2); uv.pop(2)
                self.F.append(tuple(q)); self.U += uv; self.C.append(col); self.M.append(k); self.S.append(smooth)
        if cap and arc is None:
            for i, nz in ((0, -1), (nr - 1, 1)):
                r, z = prof[i]
                if r > 1e-4: self.face([(math.cos(2 * math.pi * j / n) * r * (fold(2 * math.pi * j / n, z) if fold else 1) * scale[0], math.sin(2 * math.pi * j / n) * r * (fold(2 * math.pi * j / n, z) if fold else 1) * scale[1], z) for j in range(n)], m, c=col, n=(0, 0, nz))
        self.mx = old

    def cyl(self, c, r, h, m, rot=(0, 0, 0), n=12, r2=None, tint=None, smooth=True, cap=True, jit=None): self.lathe([(r, -h / 2), (r if r2 is None else r2, h / 2)], m, n, c, rot, tint, smooth, None, cap, jit=jit)

    def ball(self, c, r, m, tint=None, scale=(1, 1, 1), n=10, rings=6, rot=(0, 0, 0), jit=None):
        with self.at(*c, pitch=rot[0], roll=rot[1], yaw=rot[2], s=scale): self.lathe([(max(0, math.cos(t) * r) if 0 < i < rings else 0, math.sin(t) * r) for i in range(rings + 1) for t in [-math.pi / 2 + math.pi * i / rings]], m, n, tint=tint, cap=False, jit=jit)

    def tube(self, pts, r, m, n=6, tint=None, r2=None, cap=True):
        """ท่อโค้งตามจุด รัศมีไล่จาก r ไป r2"""
        P = [Vector(p) for p in pts]; col = self.col(tint, m=m); k = self.mi(m); s = SIZE[m]; base = len(self.V); L = 0; r2 = r if r2 is None else r2; T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]; x = T[0].orthogonal().normalized(); per = max(1, round(2 * math.pi * max(r, r2) / s)); Ls = []
        for i, p in enumerate(P):
            x = (x - T[i] * x.dot(T[i])).normalized(); y = T[i].cross(x); q = r + (r2 - r) * i / (len(P) - 1); L += (p - P[i - 1]).length if i else 0; Ls.append(L / s)
            for j in range(n + 1): a = 2 * math.pi * (j % n) / n; self.V.append(tuple(self.mx @ (p + (x * math.cos(a) + y * math.sin(a)) * q)))
        for i in range(len(P) - 1):
            for j in range(n):
                b = base + i * (n + 1) + j; self.F.append((b, b + 1, b + n + 2, b + n + 1)); self.C.append(col); self.M.append(k); self.S.append(True)
                q = [(j / n * per, Ls[i]), ((j + 1) / n * per, Ls[i]), ((j + 1) / n * per, Ls[i + 1]), (j / n * per, Ls[i + 1])]; self.U += [(v, u) for u, v in q] if m in GRAIN else q
        if cap:
            for i, sg in ((0, -1), (len(P) - 1, 1)):
                b = base + i * (n + 1); inv = self.mx.inverted(); self.face([inv @ Vector(self.V[b + j]) for j in range(n)], m, c=col, n=T[i] * sg)

    def extrude(self, poly, y0, y1, m, tint=None, u=None, edge=None, side=None):
        """รูปหน้าตัด (x, z) อัดตามแกน y"""
        col = self.col(tint, m=m); cx = sum(p[0] for p in poly) / len(poly); ar = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
        if ar < 0: poly = poly[::-1]
        self.face([(x, y0, z) for x, z in poly], m, c=col, n=(0, -1, 0), u=u); self.face([(x, y1, z) for x, z in poly], m, c=col, n=(0, 1, 0), u=u)
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]; self.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], side or m, c=edge or col, n=(b[1] - a[1], 0, a[0] - b[0]))

    def cloth(self, fn, nu, nv, m="Fabric", tint=None, uv=None, stripe=None):
        """ผืนผ้า fn(u,v)->จุด ; stripe = [สี, ...] สลับตามแถบ u"""
        cs = [self.col(t, .02) for t in (stripe or [tint])]; base = len(self.V); k = self.mi(m); uv = uv or (lambda u, v: (u * 4, v * 4)); S = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; self.V += [tuple(self.mx @ Vector(p)) for p in S]
        for j in range(nv):
            for i in range(nu):
                b = base + j * (nu + 1) + i; self.F.append((b, b + 1, b + nu + 2, b + nu + 1)); self.U += [uv(i / nu, j / nv), uv((i + 1) / nu, j / nv), uv((i + 1) / nu, (j + 1) / nv), uv(i / nu, (j + 1) / nv)]; self.C.append(cs[i % len(cs)] if stripe else cs[0]); self.M.append(k); self.S.append(True)

    # ------------------------------------------------------------ ใบไม้
    def leaves(self, c, R, count, size, cell=0, tint="#5f8f3a", tint2=None, scale=(1, 1, 1), droop=0, dens=.55):
        """พุ่มใบจากแผ่น alpha: normal ชี้ออกจากกลางพุ่มให้แสงนุ่ม ; cell = ช่องใน atlas 2x2"""
        C = Vector(c); ux, uy = (cell % 2) * .5, .5 - (cell // 2) * .5; k = self.mi("Foliage"); c1, c2 = lin(tint), lin(tint2 or tint)
        for i in range(count):
            z = self.r.uniform(-.75, 1); a = self.r.random() * 6.283; q = math.sqrt(max(0, 1 - z * z)); d = Vector((math.cos(a) * q, math.sin(a) * q, z)); rad = R * (dens + (1 - dens) * self.r.random() ** .5); p = C + Vector((d.x * scale[0], d.y * scale[1], d.z * scale[2])) * rad
            n = (d + Vector([self.r.uniform(-.7, .7) for _ in range(3)])).normalized(); x = n.orthogonal().normalized(); x = Matrix.Rotation(self.r.random() * 6.283, 3, n) @ x; y = n.cross(x); s = size * self.r.uniform(.75, 1.25) / 2; b = len(self.V)
            for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)): self.NV[len(self.V)] = tuple((self.mx.to_3x3() @ (d + Vector((0, 0, .35)))).normalized()); self.V.append(tuple(self.mx @ (p + x * du * s + y * dv * s - Vector((0, 0, droop * abs(du))))))
            self.F.append((b, b + 1, b + 2, b + 3)); self.U += [(ux, uy), (ux + .5, uy), (ux + .5, uy + .5), (ux, uy + .5)]; t = self.r.random(); lum = (.62 + .45 * (z * .5 + .5)) * (.55 + .45 * (rad / R)); self.C.append(tuple(min(1, (u * (1 - t) + v * t) * lum * 1.25) for u, v in zip(c1, c2))); self.M.append(k); self.S.append(True)

    def tuft(self, x, y, z, w, h, cell=2, tint="#7fae48", n=3, top=True):
        """แผ่นตั้งไขว้กัน: หญ้า ดอกไม้ เถา"""
        ux, uy = (cell % 2) * .5, .5 - (cell // 2) * .5; k = self.mi("Foliage"); a0 = self.r.random() * 3
        for i in range(n):
            a = a0 + math.pi * i / n; dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2; b = len(self.V)
            for sx, zz in ((-1, 0), (1, 0), (1, h), (-1, h)): self.NV[len(self.V)] = tuple((self.mx.to_3x3() @ Vector((0, 0, 1))).normalized()); self.V.append(tuple(self.mx @ Vector((x + dx * sx, y + dy * sx, z + zz))))
            self.F.append((b, b + 1, b + 2, b + 3)); self.U += [(ux + .004, uy + .004), (ux + .496, uy + .004), (ux + .496, uy + .496), (ux + .004, uy + .496)]; self.C.append(self.col(tint)); self.M.append(k); self.S.append(True)

    # ------------------------------------------------------------ กำแพงมีช่องเปิด (facade space)
    def wall(self, L, z0, z1, t, mo, mi=None, ops=(), to=None, ti=None, top=True, ends=False, reveal=None, x0=0):
        """ops = [(x0, x1, z0, z1, ชนิดโค้ง)] ; โค้ง: None | 'round' | 'point'"""
        mi = mi or mo; reveal = reveal or mo; co, ci = self.col(to, .03, mo), self.col(ti, .03, mi); xs = sorted({x0, L} | {v for o in ops for v in o[:2]}); zs = sorted({z0, z1} | {v for o in ops for v in o[2:4]})
        inside = lambda x, z: any(o[0] < x < o[1] and o[2] < z < o[3] for o in ops)
        for i in range(len(xs) - 1):
            j = 0
            while j < len(zs) - 1:
                if inside((xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2): j += 1; continue
                k = j + 1
                while k < len(zs) - 1 and not inside((xs[i] + xs[i + 1]) / 2, (zs[k] + zs[k + 1]) / 2): k += 1  # รวมช่องแนวตั้ง
                a, b, c, d = xs[i], xs[i + 1], zs[j], zs[k]; self.face([(a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d)], mo, c=co, n=(0, -1, 0)); self.face([(a, t, c), (b, t, c), (b, t, d), (a, t, d)], mi, c=ci, n=(0, 1, 0)); j = k
        for o in ops:
            a, b, c, d = o[:4]; arch = o[4] if len(o) > 4 else None; spring = d - ((b - a) / 2 if arch == "round" else (b - a) * .8) if arch else d
            self.face([(a, 0, c), (a, t, c), (a, t, spring), (a, 0, spring)], reveal, c=co, n=(1, 0, 0)); self.face([(b, 0, c), (b, t, c), (b, t, spring), (b, 0, spring)], reveal, c=co, n=(-1, 0, 0))
            if c > z0 + .01: self.face([(a, 0, c), (b, 0, c), (b, t, c), (a, t, c)], reveal, c=co, n=(0, 0, 1))
            if not arch:
                if d < z1 - .01: self.face([(a, 0, d), (b, 0, d), (b, t, d), (a, t, d)], reveal, c=co, n=(0, 0, -1))
                continue
            A = self.arc_pts(a, b, spring, d, arch); mid = len(A) // 2
            for y, n, m, cc in ((0, (0, -1, 0), mo, co), (t, (0, 1, 0), mi, ci)):
                for i in range(mid): self.face([(a, y, d), (A[i][0], y, A[i][1]), (A[i + 1][0], y, A[i + 1][1])], m, c=cc, n=n)
                for i in range(mid, len(A) - 1): self.face([(b, y, d), (A[i][0], y, A[i][1]), (A[i + 1][0], y, A[i + 1][1])], m, c=cc, n=n)
            cx = (a + b) / 2
            for i in range(len(A) - 1): p, q = A[i], A[i + 1]; self.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], t, q[1]), (p[0], t, p[1])], reveal, c=co, n=(cx - (p[0] + q[0]) / 2, 0, spring - (p[1] + q[1]) / 2 - .01))
        if top: self.face([(x0, 0, z1), (L, 0, z1), (L, t, z1), (x0, t, z1)], mo, c=co, n=(0, 0, 1))
        if ends: self.face([(x0, 0, z0), (x0, t, z0), (x0, t, z1), (x0, 0, z1)], mo, c=co, n=(-1, 0, 0)); self.face([(L, 0, z0), (L, t, z0), (L, t, z1), (L, 0, z1)], mo, c=co, n=(1, 0, 0))

    @staticmethod
    def arc_pts(a, b, spring, top, kind, n=8):
        w = b - a; h = top - spring; cx = (a + b) / 2
        if kind == "round": return [(cx - math.cos(math.pi * i / n) * w / 2, spring + math.sin(math.pi * i / n) * h) for i in range(n + 1)]
        f = lambda t: (t, 1 - (1 - math.sin(t * math.pi / 2)) ** 1 if 0 else math.sqrt(max(0, 1 - (1 - t) ** 2)) * .78 + t * .22)
        l = [(a + w / 2 * u, spring + h * v) for u, v in (f(i / (n // 2)) for i in range(n // 2 + 1))]; return l + [(2 * cx - x, z) for x, z in l[-2::-1]]

    def arch_trim(self, a, b, z0, d, kind, m, w=.22, y=-.06, depth=.12, tint=None):
        """กรอบหินรอบช่องโค้ง"""
        spring = d - ((b - a) / 2 if kind == "round" else (b - a) * .8) if kind else d; A = self.arc_pts(a, b, spring, d, kind) if kind else [(a, d), (b, d)]; cx = (a + b) / 2
        for s, x in ((-1, a), (1, b)):
            z, i = z0, 0
            while z < spring - .05: h = min(.42, spring - z); self.box((x + s * w * (.5 if i % 2 else .62), y, z + h / 2), (w * (1 if i % 2 else 1.25), depth, h - .015), m, tint=tint, bev=.018); z += h; i += 1
        for i in range(len(A) - 1):
            p, q = Vector((A[i][0], A[i][1])), Vector((A[i + 1][0], A[i + 1][1])); mid = (p + q) / 2; d2 = q - p; n = Vector((-d2.y, d2.x)).normalized(); c = mid + n * w * .5; self.box((c.x, y, c.y), (d2.length * 1.13 + .02, depth * (1.25 if kind and i in (len(A) // 2 - 1, len(A) // 2) else 1), w), m, (0, -math.degrees(math.atan2(d2.y, d2.x)), 0), tint=tint, bev=.018)

    # ------------------------------------------------------------ ส่งออกเป็น mesh
    def build(self, scale=1.0):
        me = bpy.data.meshes.new(self.name); ls = [len(f) for f in self.F]; nl = sum(ls); V = np.array(self.V, np.float32) * scale
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(nl); me.loops.foreach_set("vertex_index", np.fromiter((i for f in self.F for i in f), np.int32, nl))
        me.polygons.add(len(ls)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(ls)[:-1]]).astype(np.int32)); me.polygons.foreach_set("material_index", np.array(self.M, np.int32)); me.polygons.foreach_set("use_smooth", np.array(self.S, bool))
        for m in self.mats: me.materials.append(bpy.data.materials.get("FC_" + m) or bpy.data.materials.new("FC_" + m))
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array(self.U, np.float32).ravel())
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); C = np.repeat(np.array([(*c, 1) for c in self.C], np.float32), ls, 0); ca.data.foreach_set("color", C.ravel()); me.update(calc_edges=True)
        if self.NV:
            vi = np.fromiter((i for f in self.F for i in f), np.int32, nl); N = np.zeros((len(me.corner_normals), 3), np.float32); me.corner_normals.foreach_get("vector", N.ravel()); N = np.array([tuple(c.vector) for c in me.corner_normals], np.float32)
            for l, v in enumerate(vi):
                if int(v) in self.NV: N[l] = self.NV[int(v)]
            me.normals_split_custom_set(N)
        return me

    def tris(self): return sum(len(f) - 2 for f in self.F)
