"""วัสดุ Blender จากชุด texture เดียวกับที่ส่งเข้า Unreal + ฉากแสงสำหรับเรนเดอร์"""
import math, os
import bpy
from mathutils import Vector
import kit
T = kit.textures.OUT


def img(name, data=False):
    im = bpy.data.images.load(os.path.join(T, name), check_existing=True); im.colorspace_settings.name = "Non-Color" if data else "sRGB"; return im


def setup(m):
    """ต่อโหนดให้ material ชื่อ FC_*"""
    key = m.name.split(".")[0][3:]; base, glow = kit.EXTRA.get(key, (key, 0)); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    png = os.path.exists(os.path.join(T, f"T_FC_{base}_BC.png")); uv = N("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    def t(s, data, ext=".jpg"): n = N("ShaderNodeTexImage"); n.image = img(f"T_FC_{base}_{s}{ext}", data); L(uv.outputs[0], n.inputs[0]); return n
    bc = t("BC", False, ".png" if png else ".jpg"); nr = t("N", True); orm = t("ORM", True); vc = N("ShaderNodeVertexColor"); vc.layer_name = "Col"
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; L(bc.outputs[0], mx.inputs[6]); L(vc.outputs[0], mx.inputs[7]); col = mx.outputs[2]
    sp = N("ShaderNodeSeparateColor"); L(orm.outputs[0], sp.inputs[0]); L(sp.outputs[1], b.inputs["Roughness"]); L(sp.outputs[2], b.inputs["Metallic"])
    ao = N("ShaderNodeMix"); ao.data_type = "RGBA"; ao.blend_type = "MULTIPLY"; ao.inputs[0].default_value = .7; L(col, ao.inputs[6]); L(sp.outputs[0], ao.inputs[7]); col = ao.outputs[2]; L(col, b.inputs["Base Color"])
    inv = N("ShaderNodeVectorMath"); inv.operation = "MULTIPLY_ADD"; inv.inputs[1].default_value = (1, -1, 1); inv.inputs[2].default_value = (0, 1, 0); L(nr.outputs[0], inv.inputs[0]); nm = N("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; L(inv.outputs[0], nm.inputs[1])
    if base not in ("Foliage", "Smoke"): L(nm.outputs[0], b.inputs["Normal"])
    if png: L(bc.outputs[1], b.inputs["Alpha"])
    if base == "Smoke":  # จางหายที่ปลาย
        sx = N("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sx.inputs[0]); mr = N("ShaderNodeMapRange"); mr.inputs[1].default_value = 1; mr.inputs[2].default_value = .25; mr.inputs[4].default_value = .8; L(sx.outputs[1], mr.inputs[0]); mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(mr.outputs[0], mu.inputs[0]); L(bc.outputs[1], mu.inputs[1]); L(mu.outputs[0], b.inputs["Alpha"])
    if base in ("Foliage", "Fabric"): b.inputs["Specular IOR Level"].default_value = .1
    if base == "Foliage":
        tr = N("ShaderNodeBsdfTranslucent"); ms = N("ShaderNodeMixShader"); ms.inputs[0].default_value = .35; tp = N("ShaderNodeBsdfTransparent"); ma = N("ShaderNodeMixShader"); gt = N("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .4; L(col, tr.inputs[0]); L(bc.outputs[1], gt.inputs[0]); b.inputs["Alpha"].default_value = 1
        for l in list(b.inputs["Alpha"].links): nt.links.remove(l)
        L(b.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2]); L(gt.outputs[0], ma.inputs[0]); L(tp.outputs[0], ma.inputs[1]); L(ms.outputs[0], ma.inputs[2]); L(ma.outputs[0], out.inputs[0])
    if glow or key == "Lava" or key == "StainedGlass":
        L(col if key != "Lava" else bc.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = {"Lava": 2.2, "StainedGlass": .7}.get(key, glow)
    if key == "Water": b.inputs["Roughness"].default_value = .05; [nt.links.remove(l) for l in list(b.inputs["Roughness"].links)]; nm.inputs[0].default_value = .35


def terrain(m, size):
    """พื้น: หญ้าเป็นฐาน ผสมด้วย splat map 2 แผ่น"""
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0]); b.inputs["Roughness"].default_value = .9; b.inputs["Specular IOR Level"].default_value = .2
    uv = N("ShaderNodeUVMap"); uv.uv_map = "UVMap"; u2 = N("ShaderNodeUVMap"); u2.uv_map = "Splat"
    def tx(name, data, s=None):
        n = N("ShaderNodeTexImage"); n.image = img(name, data)
        if s: v = N("ShaderNodeVectorMath"); v.operation = "SCALE"; v.inputs[3].default_value = 1 / s; L(uv.outputs[0], v.inputs[0]); L(v.outputs[0], n.inputs[0])
        else: L(u2.outputs[0], n.inputs[0])
        return n
    col = nrm = None; sp = []
    for i in (1, 2): s = N("ShaderNodeSeparateColor"); L(tx(f"T_FC_Splat{i}.png", True).outputs[0], s.inputs[0]); sp += list(s.outputs)[:3]
    for i, k in enumerate(("Grass", "Dirt", "Cobble", "Rock", "Sand", "Snow", "Forest")):
        c, n = tx(f"T_FC_{k}_BC.jpg", False, kit.SIZE[k]).outputs[0], tx(f"T_FC_{k}_N.jpg", True, kit.SIZE[k]).outputs[0]
        if col is None: col, nrm = c, n; continue
        for a in (0, 1): x = N("ShaderNodeMix"); x.data_type = "RGBA"; L(sp[i - 1], x.inputs[0]); L((col, nrm)[a], x.inputs[6]); L((c, n)[a], x.inputs[7]); col, nrm = (x.outputs[2], nrm) if a == 0 else (col, x.outputs[2])
    L(col, b.inputs["Base Color"]); inv = N("ShaderNodeVectorMath"); inv.operation = "MULTIPLY_ADD"; inv.inputs[1].default_value = (1, -1, 1); inv.inputs[2].default_value = (0, 1, 0); L(nrm, inv.inputs[0]); nm = N("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; L(inv.outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"])


def setup_all():
    for m in bpy.data.materials:
        if m.name.startswith("FC_") and not m.name.startswith("FC_Terrain"): setup(m)


def scene(w, h, samples, sun=(-52, -38), energy=4.2, sky=1.0, exposure=0, warm=(1, .90, .76), horizon=(.80, .86, .93), zenith=(.22, .45, .85)):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = samples; c.use_denoising = True; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = exposure
    l = bpy.data.lights.new("sun", "SUN"); l.energy = energy; l.angle = .012; l.color = warm; o = bpy.data.objects.new("sun", l); sc.collection.objects.link(o); o.rotation_euler = (math.radians(90 + sun[0]), 0, math.radians(sun[1]))
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; N, L = nt.nodes.new, nt.links.new; bg = nt.nodes["Background"]; tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sp.inputs[0]); rp = N("ShaderNodeValToRGB"); L(sp.outputs[2], rp.inputs[0]); e = rp.color_ramp.elements; e[0].color = (*horizon, 1); e[0].position = .0; e[1].color = (*zenith, 1); e[1].position = .55
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 2.6); L(tc.outputs["Generated"], mp.inputs[0]); ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 2.6; ns.inputs["Detail"].default_value = 9; ns.inputs["Roughness"].default_value = .55; L(mp.outputs[0], ns.inputs["Vector"]); cr = N("ShaderNodeValToRGB"); L(ns.outputs[0], cr.inputs[0]); cr.color_ramp.elements[0].position = .50; cr.color_ramp.elements[1].position = .68; mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; L(cr.outputs[0], mx.inputs[0]); L(rp.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (1, .98, .95, 1); L(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = sky
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 3000; cam.data.clip_start = .05; return sc


def shoot(sc, pos, tgt, lens, path):
    sc.camera.location = pos; sc.camera.data.lens = lens; sc.camera.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = path; sc.render.image_settings.file_format = "JPEG" if path.endswith("jpg") else "PNG"; sc.render.image_settings.quality = 92; bpy.ops.render.render(write_still=True)
