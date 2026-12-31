"""แปลง GLB ต้นฉบับ -> FBX สำหรับ Unreal พร้อมแอนิเมชันต่อสู้ที่สร้างเพิ่ม
ใช้: python3 Tools/build_characters.py [--preview DIR] [--only Attack1,Run]
ต้องการ: pip install bpy
"""
import bpy, json, math, os, sys
from mathutils import Vector, Matrix, Quaternion

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anim_library import library

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "SourceArt", "Characters")
TEX = os.path.join(ROOT, "SourceArt", "Textures")
FPS = 30
S = 100.0  # เมตร -> เซนติเมตร

BONE = {"Hips": "pelvis", "Spine": "spine_01", "Chest": "spine_02", "Neck": "neck_01", "Head": "head"}
for s, t in (("L", "l"), ("R", "r")):
    BONE.update({f"Shoulder.{s}": f"clavicle_{t}", f"UpperArm.{s}": f"upperarm_{t}", f"LowerArm.{s}": f"lowerarm_{t}",
                 f"Hand.{s}": f"hand_{t}", f"UpperLeg.{s}": f"thigh_{t}", f"LowerLeg.{s}": f"calf_{t}", f"Foot.{s}": f"foot_{t}"})
    for f in ("Index", "Middle", "Pinky", "Ring", "Thumb"):
        for i in "123":
            BONE[f"{f}{i}.{s}"] = f"{f.lower()}_0{i}_{t}"


def P(f, l, u):
    """พิกัดตัวละคร: หน้า, ซ้าย, บน (เมตร) -> พิกัด Blender (cm)"""
    return Vector((l, -f, u)) * S


# --------------------------------------------------------------------------- โหลดตัวละคร
def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "SourceArt", "Original", name.lower() + ".glb"))
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.unit_settings.scale_length = 0.01
    arm = next(o for o in sc.objects if o.type == "ARMATURE")
    meshes = [o for o in sc.objects if o.type == "MESH" and o.vertex_groups]
    for o in [o for o in sc.objects if o.type == "MESH" and not o.vertex_groups]:
        bpy.data.objects.remove(o)  # ไอคอนกระดูกของตัว import

    # เก็บค่าท่าเดิมจาก GLB ก่อนปรับสเกล
    clips = {}
    for clip in ("Idle", "Walk", "Guard"):
        act = next(a for a in bpy.data.actions if a.name.startswith(clip))
        arm.animation_data_create()
        arm.animation_data.action = act
        if act.slots:
            arm.animation_data.action_slot = act.slots[0]
        a, b = (int(round(x)) for x in act.frame_range)
        frames = []
        for f in range(a, b + 1):
            sc.frame_set(f)
            frames.append({pb.name: pb.matrix.copy() for pb in arm.pose.bones})
        clips[clip] = frames
    arm.animation_data_clear()
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix()
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)

    # สี outline ต่อจุด: R = ความหนาเส้นขอบ
    for o in meshes:
        me = o.data
        mat = me.materials[0].name if me.materials else ""
        no_line = any(k in mat for k in ("Line", "Glow", "SkinShade", "Smile", "Nail", "Lace", "Button", "Buckle")) \
            or o.name.startswith(("Bracelet", "FaceShade", "BeltHoles"))
        src = me.attributes.get("_OUTLINE")
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        vals = [0.0] * len(me.vertices) if no_line else [1.0] * len(me.vertices)
        if src and not no_line:
            vals = [max(0.0, min(1.0, float(d.value))) if hasattr(d, "value") else 1.0 for d in src.data]
        for li, loop in enumerate(me.loops):
            v = vals[loop.vertex_index]
            col.data[li].color = (v, v, v, 1)
        me.color_attributes.active_color = col
        for uv in list(me.uv_layers):
            uv.name = "UVMap"
        if not me.uv_layers:
            me.uv_layers.new(name="UVMap")

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    body = next(o for o in meshes if o.name.startswith("Shirt") and "Line" not in o.name)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.name = body.data.name = f"SK_{name}"

    # x100 ทั้ง mesh และ armature ให้กระดูก root ใน Unreal มีสเกล 1
    mw = body.matrix_world.copy()
    body.parent = None
    body.matrix_world = mw
    for o in (body, arm):
        o.scale = [v * S for v in o.scale]
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True); arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for m in list(body.modifiers):
        if m.type == "ARMATURE":
            body.modifiers.remove(m)
    body.parent = arm
    mod = body.modifiers.new("Armature", "ARMATURE"); mod.object = arm
    for old, new in BONE.items():
        arm.data.bones[old].name = new
        if old in body.vertex_groups:
            body.vertex_groups[old].name = new
    arm.name = arm.data.name = "Armature"
    conv = {}
    for k, frames in clips.items():
        conv[k] = []
        for fr in frames:
            d = {}
            for b, m in fr.items():
                m = m.copy(); m.translation = m.translation * S
                d[BONE[b]] = m
            conv[k].append(d)
    return arm, body, conv


# --------------------------------------------------------------------------- ตัวแก้ท่า (IK 2 ท่อน)
class Rig:
    def __init__(self, arm):
        self.arm = arm
        self.bones = [b.name for b in arm.data.bones]
        self.order = []
        def walk(b):
            self.order.append(b.name)
            for c in b.children: walk(c)
        for b in arm.data.bones:
            if not b.parent: walk(b)
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.head = {n: m.translation.copy() for n, m in self.rest.items()}

    def deltas(self, mats):
        """matrix ใน armature space -> การหมุนเทียบกระดูกแม่"""
        q = {n: (mats[n].to_quaternion() @ self.rest[n].to_quaternion().inverted()) for n in self.order}
        return {n: (q[self.parent[n]].inverted() @ q[n] if self.parent[n] else q[n]) for n in self.order}

    @staticmethod
    def frame(d, pole):
        d = d.normalized()
        n = d.cross(pole).normalized()
        return Matrix((d, n, d.cross(n))).transposed()

    def solve(self, pose, base):
        Q, X = {}, {}
        def euler(v):  # yaw(ซ้าย+), pitch(ก้มหน้า+), roll(เอียงขวา+)
            y, p, r = (math.radians(a) for a in v)
            return Quaternion((0, 0, 1), y) @ Quaternion((1, 0, 0), p) @ Quaternion((0, 1, 0), r)
        over = {
            "pelvis": euler(pose["hips_r"]),
            "spine_01": euler([a * .5 for a in pose["spine"]]),
            "spine_02": euler([a * .5 for a in pose["spine"]]),
            "neck_01": euler([a * .4 for a in pose["head"]]),
            "head": euler([a * .6 for a in pose["head"]]),
        }
        ik = {}
        for n in self.order:
            p = self.parent[n]
            if not p:
                Q[n] = over[n]; X[n] = self.head[n] + P(*pose["hips"]); continue
            X[n] = X[p] + Q[p] @ (self.head[n] - self.head[p])
            if n in over:
                Q[n] = Q[p] @ over[n]; continue
            if n.startswith("clavicle"):
                s = n[-1]; sg = 1 if s == "l" else -1
                f, u = pose["clav_" + s]
                Q[n] = Q[p] @ euler((-f * sg, 0, -u * sg)); continue
            if n.startswith(("upperarm", "thigh")):
                s = n[-1]; isarm = n.startswith("upperarm")
                a, b, c = (n, f"lowerarm_{s}", f"hand_{s}") if isarm else (n, f"calf_{s}", f"foot_{s}")
                pole0 = Vector((0, 1, 0)) if isarm else Vector((0, -1, 0))
                tgt = P(*pose[("hand_" if isarm else "foot_") + s])
                pole = P(*pose[("elbow_" if isarm else "knee_") + s]).normalized()
                loc = pose.get("local")
                if loc:  # เป้าหมายอ้างอิงสะโพก
                    tgt = X["pelvis"] + Q["pelvis"] @ tgt; pole = Q["pelvis"] @ pole
                l1 = (self.head[b] - self.head[a]).length; l2 = (self.head[c] - self.head[b]).length
                v = tgt - X[a]; dist = max(min(v.length, (l1 + l2) * .999), abs(l1 - l2) * 1.05); v.normalize()
                ca = max(-1, min(1, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)))
                perp = (pole - v * pole.dot(v)).normalized()
                mid = X[a] + v * (l1 * ca) + perp * (l1 * math.sqrt(max(0, 1 - ca * ca)))
                end = X[a] + v * dist
                d1, d2 = mid - X[a], end - mid
                r1, r2 = self.head[b] - self.head[a], self.head[c] - self.head[b]
                q1 = (self.frame(d1, perp) @ self.frame(r1, pole0).inverted()).to_quaternion()
                q2 = (self.frame(d2, perp) @ self.frame(r2, pole0).inverted()).to_quaternion()
                if isarm:
                    tw = math.radians(pose["twist_" + s])
                    ik[b] = Quaternion(d2.normalized(), tw * .5) @ q2
                    wr = pose["wrist_" + s]
                    ik[c] = Quaternion(d2.normalized(), tw) @ q2 @ (base[c] if wr is None else euler(wr))
                else:
                    ik[b] = q2
                    ik[c] = (Q["pelvis"] @ euler(pose["footr_" + s])) if loc else euler(pose["footr_" + s])
                Q[n] = q1; continue
            Q[n] = ik[n] if n in ik else Q[p] @ base[n]
        return {n: Matrix.Translation(X[n]) @ (Q[n] @ self.rest[n].to_quaternion()).to_matrix().to_4x4() for n in self.order}


# --------------------------------------------------------------------------- เขียนคีย์ + ส่งออก
def apply_clip(arm, rig, name, mats):
    act = bpy.data.actions.new(name)
    arm.animation_data_create(); arm.animation_data.action = act
    prev = {}
    for f, fr in enumerate(mats):
        for n in rig.order:
            pb = arm.pose.bones[n]; p = rig.parent[n]
            local = (rig.rest[p].inverted() @ rig.rest[n]) if p else rig.rest[n]
            basis = local.inverted() @ (fr[p].inverted() @ fr[n] if p else fr[n])
            q = basis.to_quaternion()
            if n in prev and prev[n].dot(q) < 0: q.negate()
            prev[n] = q.copy()
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.location = basis.translation if not p else (0, 0, 0)
            if not p or f == 0: pb.keyframe_insert("location", frame=f)
    bpy.context.scene.frame_start = 0; bpy.context.scene.frame_end = len(mats) - 1
    return act


def export(path, objs, anim):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
                             bake_anim=anim, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
                             bake_anim_simplify_factor=0.0, mesh_smooth_type="FACE", use_mesh_modifiers=False, use_armature_deform_only=False,
                             colors_type="LINEAR", path_mode="STRIP", axis_forward="-Z", axis_up="Y")


def materials(name, body):
    info = {}
    for m in body.data.materials:
        key = m.name.split(".")[0]
        d = {"base": m.get("base", "#ffffff"), "shade": m.get("shade", m.get("base", "#cccccc")), "ink": m.get("ink", "#1a1416"), "tex": ""}
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    t = f"T_{name}_{key}"
                    img = n.image
                    img.filepath_raw = os.path.join(TEX, t + ".png"); img.file_format = "PNG"; img.save()
                    d["tex"] = t
        m.name = key
        info[key] = d
    return info


def preview(arm, body, info, name, outdir, clip, mats, picks, yaw=35):
    import toon
    toon.setup(body, info, TEX)
    toon.shots(arm, os.path.join(outdir, f"{name}_{clip}"), picks, yaw)


def main():
    argv = sys.argv[1:]
    def opt(k): return argv[argv.index(k) + 1] if k in argv else None
    pv = opt("--preview"); only = opt("--only"); only = only.split(",") if only else None
    yaw = float(opt("--yaw") or 35)
    allinfo = {}
    for name in (opt("--chars") or "Min,Pokpong").split(","):
        arm, body, clips = load(name)
        info = materials(name, body); allinfo[name] = info
        rig = Rig(arm)
        # ใช้คลิปเดิมแค่ "รูปนิ้วมือ" (แบ/กำ) — การเคลื่อนไหวทั้งหมดมาจาก anim_library
        base = {"open": rig.deltas(clips["Idle"][0]), "fist": rig.deltas(clips["Guard"][0])}
        if not pv:
            export(os.path.join(OUT, f"SK_{name}.fbx"), [arm, body], False)
        elif opt("--nomesh"): pass
        lib = library(); meta = {}
        for c, clip in lib.items():
            meta[c] = clip["meta"]
            if only and c not in only: continue
            if not pv and name != "Min": continue  # โครงกระดูกเดียวกัน ใช้คลิปชุดเดียว
            mats = [rig.solve(p, base[clip["hand"]]) for p in clip["frames"]]
            act = apply_clip(arm, rig, c, mats)
            if pv:
                n = len(mats) - 1; k = 5
                hit = clip["meta"].get("hit")
                picks = [round(n * i / k) for i in range(k)]
                if hit: picks[2] = round((hit[0] + hit[1]) / 2 * FPS)
                preview(arm, body, info, name, pv, c, mats, sorted(picks), yaw)
            else:
                export(os.path.join(OUT, f"A_{c}.fbx"), [arm], True)
            arm.animation_data_clear(); bpy.data.actions.remove(act)
        print("OK", name, len(lib), "clips")
    if not pv:
        json.dump(allinfo, open(os.path.join(ROOT, "SourceArt", "character_materials.json"), "w"), indent=1, ensure_ascii=False)
        json.dump(meta, open(os.path.join(ROOT, "SourceArt", "anim_meta.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
