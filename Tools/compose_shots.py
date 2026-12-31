"""จัดฉากพรีวิวจากไฟล์ FBX ชุดเดียวกับที่ Unreal จะ import (ตรวจไฟล์ไปในตัว)
python3 Tools/compose_shots.py <campus|town|stadium> out.png"""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toon
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "SourceArt")
J = lambda n: json.load(open(os.path.join(SRC, n)))

# (mesh, คลิป, วินาที, x, y, yaw, scale) หน่วยเมตร yaw 0 = หันมาทาง -y
SHOTS = {
    "campus": dict(area="campus", cam=((-.2, -20.6, 1.25), (.35, -14, 1.35), 40), actors=[("Pokpong", "IdleBand", 1.2, -.05, -15.4, 0, 1), ("Min", "M_Victory", 1.5, 1.35, -15.2, -8, 1)]),
    "town": dict(area="town", cam=((-3.6, -9.6, 1.1), (.5, -3.4, 1.25), 30), actors=[("Pokpong", "P_Heavy", .46, -.55, -5.6, 90, 1), ("Sentinel", "HitF", .13, .85, -5.55, -90, 1.12), ("Min", "M_Atk3", .27, -2.1, -2.3, 90, 1), ("Sentinel", "R_Swing", .55, -.75, -2.2, -90, 1.12)]),
    "stadium": dict(area="stadium", cam=((-3.0, -10.6, .9), (.45, -2.6, 1.75), 27), actors=[("Kerberos", "R_Smash", .62, .6, -2.6, -24, 1.95), ("Pokpong", "Block", .5, 1.75, -5.2, 200, 1), ("Min", "M_Skill2", .36, -2.1, -3.3, 104, 1)]),
}


def load(path):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in old]


def actor(name, clip, t, x, y, yaw, scale):
    new = load(os.path.join(SRC, "Characters", f"SK_{name}.fbx"))
    arm = next(o for o in new if o.type == "ARMATURE"); body = next(o for o in new if o.type == "MESH")
    src = load(os.path.join(SRC, "Characters", f"A_{clip}.fbx")); sa = next(o for o in src if o.type == "ARMATURE")
    f = t * 30 + 1
    bpy.context.scene.frame_set(int(f), subframe=f % 1); bpy.context.view_layer.update()
    pose = {b.name: b.matrix.copy() for b in sa.pose.bones}
    for b in arm.data.bones:  # เรียงพ่อก่อนลูกอยู่แล้ว
        if b.name in pose: arm.pose.bones[b.name].matrix = pose[b.name]; bpy.context.view_layer.update()
    info = J("character_materials.json").get(name) or J("robot_materials.json")
    toon.setup(body, info, os.path.join(SRC, "Textures"), .32)
    for o in src: bpy.data.objects.remove(o)
    dg = bpy.context.evaluated_depsgraph_get(); H = max((body.evaluated_get(dg).matrix_world @ Vector(c)).z for c in body.bound_box)
    print(name, clip, "top z", round(H, 2))
    arm.matrix_world = Matrix.Translation((x * 100, y * 100, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(scale, 4) @ Matrix.Scale(100 if H < 10 else 1, 4) @ arm.matrix_world


def main(kind, out, w=1600, h=900, samples=32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shot = SHOTS[kind]; sc = toon.scene(w, h, samples, (.50, .72, .96) if kind != "stadium" else (.62, .40, .42))
    for a in shot["actors"]: actor(*a)
    area = json.load(open(os.path.join(ROOT, "Content", "AVAData", "level.json")))[shot["area"]]; O = area["origin"]
    mats, cache = J("env_materials.json"), {}
    for it in area["items"]:
        if it["m"] not in cache:
            o = next(o for o in load(os.path.join(SRC, "Env", it["m"] + ".fbx")) if o.type == "MESH"); cache[it["m"]] = (o.data, o.matrix_world.copy()); bpy.data.objects.remove(o)
        d, mw = cache[it["m"]]
        k = 100 if mw.to_scale().x < 5 and max(v for c in d.vertices[:200] for v in map(abs, c.co)) * mw.to_scale().x < 60 else 1
        o = bpy.data.objects.new("i", d); sc.collection.objects.link(o)
        o.matrix_world = Matrix.Translation((it["x"] - O[0], -(it["y"] - O[1]), it["z"])) @ Matrix.Rotation(math.radians(-it["yaw"]), 4, "Z") @ Matrix.Diagonal((*it["s"], 1)) @ Matrix.Scale(100, 4) @ mw
    for m in bpy.data.materials:
        e = mats.get(m.name.split(".")[0])
        if not e: continue
        m.use_nodes = True; m.node_tree.nodes.clear(); b = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled"); u = m.node_tree.nodes.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(b.outputs[0], u.inputs[0])
        b.inputs["Base Color"].default_value = toon.lin(e["color"]); b.inputs["Roughness"].default_value = e["rough"]; b.inputs["Metallic"].default_value = e["metal"]
        if e["glow"]: b.inputs["Emission Color"].default_value = toon.lin(e["color"]); b.inputs["Emission Strength"].default_value = min(e["glow"], 2.5) * .6
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 3.2 if kind != "stadium" else 2.4; l.angle = .02; s = bpy.data.objects.new("sun", l); sc.collection.objects.link(s); s.rotation_euler = toon.SUN.to_track_quat("Z", "Y").to_euler()
    p, t, lens = shot["cam"]; c = sc.camera; c.data.lens = lens; c.data.clip_end = 1e6; c.location = [v * 100 for v in p]; c.rotation_euler = (Vector(t) * 100 - c.location).to_track_quat("-Z", "Y").to_euler()
    sc.cycles.use_denoising = True; sc.render.image_settings.file_format = "PNG"; sc.render.filepath = out; bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], os.path.abspath(a[2]), *(int(v) for v in a[3:]))
