"""ประกอบด่านจาก level layout แล้วเรนเดอร์ เพื่อตรวจผังก่อนเข้า Unreal"""
import bpy, math, os
from mathutils import Vector
import toon
from meshlib import Mesh

CAMS = {
    "campus": [("a", (9, -34, 7), (0, 10, 6), 24), ("b", (-34, -26, 20), (6, 12, 3), 24), ("top", (0, -8, 110), (0, 2, 0), 40)],
    "town": [("a", (3, -12, 2.6), (-2, 25, 4), 22), ("b", (30, -34, 34), (0, 4, 0), 26), ("top", (0, -1, 170), (0, 0, 0), 40)],
    "stadium": [("a", (6, -22, 3), (0, 8, 5), 20), ("b", (30, -30, 26), (0, 0, 0), 24)],
}

def render(objs, Z, marks, mats, outdir, only=None, chars=None):
    sc = toon.scene(960, 540, 24, (.55, .74, .95)); sc.camera.data.clip_end = 1e6
    for n, (c, r, mt, g) in mats.items():
        m = bpy.data.materials.get(n)
        if not m: continue
        m.use_nodes = True; b = m.node_tree.nodes.get("Principled BSDF")
        if not b:
            m.node_tree.nodes.clear(); b = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled"); o = m.node_tree.nodes.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(b.outputs[0], o.inputs[0])
        b.inputs["Base Color"].default_value = toon.lin(c); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = mt
        if g: b.inputs["Emission Color"].default_value = toon.lin(c); b.inputs["Emission Strength"].default_value = min(g, 2.5) * .6
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 3.2; l.angle = .02; lo = bpy.data.objects.new("sun", l); sc.collection.objects.link(lo); lo.rotation_euler = toon.SUN.to_track_quat("Z", "Y").to_euler()
    for o in objs.values(): o.hide_render = True
    for z, cams in CAMS.items():
        if only and z not in only: continue
        made = []
        for it in Z[z]:
            o = bpy.data.objects.new("i", objs[it["mesh"]].data); sc.collection.objects.link(o); o.location = [v * 100 for v in it["p"]]; o.rotation_euler = (0, 0, math.radians(it["yaw"])); o.scale = it["s"]; made.append(o)
        for k, (x, y, yaw) in marks[z].items():
            bpy.ops.mesh.primitive_cone_add(radius1=40, radius2=20, depth=170, location=(x * 100, y * 100, 85)); made.append(bpy.context.object)
        for tag, p, t, lens in cams:
            sc.camera.location = [v * 100 for v in p]; sc.camera.data.lens = lens
            sc.camera.rotation_euler = (Vector(t) * 100 - sc.camera.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(outdir, f"{z}_{tag}.png"); bpy.ops.render.render(write_still=True)
        for o in made: bpy.data.objects.remove(o)
