"""วัสดุ cel-shade สำหรับพรีวิวใน Blender — สูตรเดียวกับ M_Toon ที่สร้างใน Unreal"""
import bpy, math, os
from mathutils import Vector

SUN = Vector((-.45, -.62, .64)).normalized()  # ทิศชี้ไปหาแสง (พิกัด Blender)

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

def cel(mat, base, shade, tex=None, sun=SUN):
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    geo = N("ShaderNodeNewGeometry"); dot = N("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = sun
    L(geo.outputs["Normal"], dot.inputs[0])
    rng = N("ShaderNodeMapRange"); rng.inputs[1].default_value = .02; rng.inputs[2].default_value = .08
    L(dot.outputs["Value"], rng.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"
    L(rng.outputs[0], mx.inputs["Factor"])
    b, s = lin(base), lin(shade)
    if tex:
        im = N("ShaderNodeTexImage"); im.image = bpy.data.images.load(tex, check_existing=True)
        ratio = tuple(min(1, s[i] / max(b[i], 1e-3)) for i in range(3)) + (1,)
        mul = N("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
        L(im.outputs[0], mul.inputs[6]); mul.inputs[7].default_value = ratio
        L(mul.outputs[2], mx.inputs[6]); L(im.outputs[0], mx.inputs[7])
    else:
        mx.inputs[6].default_value = s; mx.inputs[7].default_value = b
    em = N("ShaderNodeEmission"); L(mx.outputs[2], em.inputs[0])
    out = N("ShaderNodeOutputMaterial"); L(em.outputs[0], out.inputs[0])

def ink(name="Ink", color="#1a1416"):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new
    geo = N("ShaderNodeNewGeometry"); lp = N("ShaderNodeLightPath"); tr = N("ShaderNodeBsdfTransparent"); em = N("ShaderNodeEmission"); em.inputs[0].default_value = lin(color)
    mixs = N("ShaderNodeMixShader"); out = N("ShaderNodeOutputMaterial")
    nt.links.new(geo.outputs["Backfacing"], mixs.inputs[0]); nt.links.new(em.outputs[0], mixs.inputs[1]); nt.links.new(tr.outputs[0], mixs.inputs[2]); nt.links.new(mixs.outputs[0], out.inputs[0])
    return m

def setup(body, info, texdir, width=.32, sun=SUN):
    if body.get("toon"): return
    body["toon"] = 1
    for m in body.data.materials:
        d = info.get(m.name.split(".")[0])
        if d: cel(m, d["base"], d["shade"], os.path.join(texdir, d["tex"] + ".png") if d["tex"] else None, sun)
    n = len(body.data.materials)
    vg = body.vertex_groups.new(name="_ink")
    col = body.data.color_attributes.get("Col")
    if col:
        w = {}
        for li, lp in enumerate(body.data.loops): w[lp.vertex_index] = col.data[li].color[0]
        for lvl in range(11):
            ids = [v for v, x in w.items() if round(x * 10) == lvl]
            if ids: vg.add(ids, lvl / 10, "REPLACE")
    body.data.materials.append(ink())
    s = body.modifiers.new("ink", "SOLIDIFY"); s.thickness = width; s.offset = 1; s.use_flip_normals = True; s.use_rim = False
    s.material_offset = n; s.vertex_group = "_ink"

def scene(w=420, h=640, samples=8, sky=(.80, .87, .95)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.max_bounces = 3; sc.cycles.transparent_max_bounces = 12
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "Standard"
    if not sc.world:
        sc.world = bpy.data.worlds.new("w")
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (*sky, 1)
    if not sc.camera:
        c = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); sc.camera = o
        c.clip_end = 1e6
    return sc

def shots(arm, prefix, frames, yaw, dist=560, tgt=(0, 0, 88)):
    sc = scene(); co = sc.camera; co.data.lens = 62
    if "floor" not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=600); f = bpy.context.object; f.name = "floor"
        m = bpy.data.materials.new("floor"); cel(m, "#b9c4d2", "#b9c4d2"); f.data.materials.append(m)
    a = math.radians(yaw)
    co.location = (dist * math.sin(a), -dist * math.cos(a), 130)
    co.rotation_euler = (Vector(tgt) - co.location).to_track_quat("-Z", "Y").to_euler()
    for i, f in enumerate(frames):
        sc.frame_set(f); sc.render.filepath = f"{prefix}_{i}.png"; bpy.ops.render.render(write_still=True)
