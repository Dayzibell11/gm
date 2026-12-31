"""ตัวช่วยสร้าง mesh แบบ low-poly มีชื่อวัสดุ (หน่วยเมตรตอนเขียน -> cm ตอนส่งออก)"""
import bpy, bmesh, math, os
from mathutils import Matrix, Vector, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Mesh:
    def __init__(self, name):
        self.name = name; self.bm = bmesh.new(); self.mats = []
        self.bone = None; self.bones = []; self.lay = self.bm.verts.layers.int.new("bone")

    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)

    def _tag(self, vs):
        if not self.bone: return
        if self.bone not in self.bones: self.bones.append(self.bone)
        k = self.bones.index(self.bone) + 1
        for v in vs: v[self.lay] = k

    def _fin(self, geom_v, m, mat, smooth=False):
        fs = {f for v in geom_v for f in v.link_faces}
        i = self.mi(m)
        for f in fs: f.material_index = i; f.smooth = smooth
        bmesh.ops.transform(self.bm, matrix=mat, verts=list(geom_v))
        self._tag(geom_v)
        return geom_v

    @staticmethod
    def T(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        return Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), Vector(scale))

    def box(self, c, s, m, rot=(0, 0, 0), bev=0, taper=None, seg=1):
        """c = จุดกึ่งกลาง, s = ขนาดเต็ม, taper=(x,y) สเกลด้านบน"""
        r = bmesh.ops.create_cube(self.bm, size=1)["verts"]
        for v in r:
            v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
            if taper and v.co.z > 0: v.co.x *= taper[0]; v.co.y *= taper[1]
        if bev:
            es = list({e for v in r for e in v.link_edges})
            o = bmesh.ops.bevel(self.bm, geom=es, offset=bev, segments=seg, affect="EDGES", profile=.6)
            r = list({v for f in o["faces"] for v in f.verts} | {v for v in r if v.is_valid})
            seen = set(r); st = list(r)
            while st:
                v = st.pop()
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in seen: seen.add(w); st.append(w)
            r = list(seen)
        return self._fin(r, m, self.T(c, rot))

    def cyl(self, c, r, h, m, rot=(0, 0, 0), n=12, r2=None, smooth=True, caps=True):
        v = bmesh.ops.create_cone(self.bm, cap_ends=caps, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)["verts"]
        self._fin(v, m, self.T(c, rot), smooth)
        for f in {f for x in v for f in x.link_faces}:
            if len(f.verts) > 4: f.smooth = False
        return v

    def ball(self, c, r, m, scale=(1, 1, 1), sub=2, rot=(0, 0, 0), smooth=True):
        v = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=r)["verts"]
        return self._fin(v, m, self.T(c, rot, scale), smooth)

    def poly(self, pts, faces, m, smooth=False):
        vs = [self.bm.verts.new(p) for p in pts]; i = self.mi(m)
        for f in faces:
            x = self.bm.faces.new([vs[k] for k in f]); x.material_index = i; x.smooth = smooth
        self._tag(vs)
        return vs

    def prism(self, prof, y0, y1, m):
        """อัดรูปหน้าตัด (x,z) ตามแกน y"""
        n = len(prof)
        self.poly([(x, y0, z) for x, z in prof] + [(x, y1, z) for x, z in prof],
                  [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], m)

    def text(self, s, c, size, m, rot=(90, 0, 0), depth=.03, font="Kanit-Bold.ttf"):
        cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = size; cu.extrude = depth; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.resolution_u = 2
        cu.font = bpy.data.fonts.load(os.path.join(ROOT, "Content", "Fonts", font), check_existing=True)
        o = bpy.data.objects.new("t", cu); bpy.context.collection.objects.link(o)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        k = len(self.bm.verts); self.bm.from_mesh(me); self.bm.verts.ensure_lookup_table()
        v = self.bm.verts[k:]; self._fin(v, m, self.T(c, rot)); bpy.data.objects.remove(o)

    def add(self, other, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        """รวม Mesh อื่นเข้ามา"""
        me = bpy.data.meshes.new("tmp"); other.bm.to_mesh(me); k, kf = len(self.bm.verts), len(self.bm.faces)
        self.bm.from_mesh(me); self.bm.verts.ensure_lookup_table(); self.bm.faces.ensure_lookup_table()
        remap = [self.mi(m) for m in other.mats]
        for f in self.bm.faces[kf:]: f.material_index = remap[f.material_index]
        bmesh.ops.transform(self.bm, matrix=self.T(loc, rot, scale), verts=self.bm.verts[k:])

    def build(self, scale=100.0, fix=True):
        if fix: bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        bmesh.ops.scale(self.bm, vec=(scale,) * 3, verts=self.bm.verts)
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me)
        uv = me.uv_layers.new(name="UVMap")
        for p in me.polygons:  # box-mapping 1 UV = 1 เมตร
            n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            a, b = [(1, 2), (0, 2), (0, 1)][ax]
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co[a] / 100, co[b] / 100)
        for m in self.mats:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        o = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(o)
        if self.bones:
            at = me.attributes["bone"].data
            for k, b in enumerate(self.bones):
                o.vertex_groups.new(name=b).add([i for i in range(len(me.vertices)) if at[i].value == k + 1], 1.0, "REPLACE")
        if "bone" in me.attributes: me.attributes.remove(me.attributes["bone"])
        self.bm.free()
        return o


def export_static(o, path):
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, bake_anim=False, mesh_smooth_type="FACE",
                             path_mode="STRIP", axis_forward="-Z", axis_up="Y")
