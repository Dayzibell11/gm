"""สร้างเมืองแฟนตาซีทั้งหมด (รันใน Blender 5 แบบโมดูล: pip install bpy numpy scipy pillow)
  python3 Tools/fantasy_city/build.py textures     สร้าง texture ใหม่
  python3 Tools/fantasy_city/build.py export       ส่งออก FBX + ผังเมืองให้ Unreal
  python3 Tools/fantasy_city/build.py blend OUT    ประกอบทั้งเมืองเป็นไฟล์ .blend
  python3 Tools/fantasy_city/build.py render OUT_DIR กล้อง[,กล้อง] [กว้าง สูง samples]"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit, textures, shading
from kit import Vector

SRC = kit.SRC


def raw_mesh(name, V, F, uv, uv2, N):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); li = F.ravel()
    for n, d in (("UVMap", uv), ("Splat", uv2)): l = me.uv_layers.new(name=n); l.data.foreach_set("uv", d[li].astype(np.float32).ravel())
    me.materials.append(bpy.data.materials.get("FC_Terrain") or bpy.data.materials.new("FC_Terrain")); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(); me.normals_split_custom_set_from_vertices(N.tolist()); return me


def assemble():
    """คืน (ชื่อ -> mesh, รายการวาง)"""
    import layout as L
    bpy.ops.wm.read_factory_settings(use_empty=True); L.build(); ME = {}; items = list(L.ITEMS)
    walls = L.river_walls()
    for p in walls.props: items.append(dict(m=p["m"], p=p["p"], yaw=p["yaw"], s=p["s"], tag="RiverWalls"))
    for n in sorted({i["m"] for i in items} | {d["m"] for d in L.DOORS} | {"SmokeCard"}): ME[n] = L.kitof(n).build()
    for k in (walls, L.water(), L.waterfall()): ME[k.name] = k.build(); items.append(dict(m=k.name, p=(0, 0, 0), yaw=0, s=1, tag="World"))
    tiles, hm = L.terrain_tiles()
    for n, *d in tiles: ME[n] = raw_mesh(n, *d); items.append(dict(m=n, p=(0, 0, 0), yaw=0, s=1, tag="World"))
    for q in L.SMOKE: items.append(dict(m="SmokeCard", p=tuple(round(v, 2) for v in q), yaw=L.R.uniform(0, 360), s=.8, tag="Smoke"))
    L.splat(textures.OUT); return ME, items, L, hm


def place(ME, items, doors):
    col = {}
    def c(tag): col[tag] = col.get(tag) or bpy.data.collections.new(tag); return col[tag]
    for i in items + [dict(d, yaw=d["yaw"] + d["open"], s=1) for d in doors]:
        o = bpy.data.objects.new("SM_FC_" + i["m"], ME[i["m"]]); o.location = i["p"]; o.rotation_euler = (0, 0, math.radians(i["yaw"])); o.scale = i["s"] if isinstance(i["s"], tuple) else (i["s"],) * 3; c(i.get("tag") or i["m"]).objects.link(o)
    for x in col.values(): bpy.context.scene.collection.children.link(x)


def lamps(L, pos=None, rad=60, k=55):
    for l in L.LIGHTS:
        if pos is not None and (Vector(l["p"]) - Vector(pos)).length > rad: continue
        d = bpy.data.lights.new("l", "POINT"); d.energy = l["e"] * k; d.color = kit.lin(l["c"]); d.shadow_soft_size = .12; o = bpy.data.objects.new("l", d); o.location = l["p"]; bpy.context.scene.collection.objects.link(o)


def export():
    ME, items, L, hm = assemble(); out = os.path.join(SRC, "Meshes"); os.makedirs(out, exist_ok=True)
    for f in os.listdir(out): f.endswith(".fbx") and os.remove(os.path.join(out, f))
    for n, me in ME.items():
        o = bpy.data.objects.new("SM_FC_" + n, me); bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=os.path.join(out, f"SM_FC_{n}.fbx"), use_selection=True, object_types={"MESH"}, bake_anim=False, mesh_smooth_type="FACE", path_mode="STRIP", axis_forward="-Z", axis_up="Y", colors_type="LINEAR"); bpy.data.objects.remove(o)
    ue = lambda p: [round(p[0] * 100, 1), round(-p[1] * 100, 1), round(p[2] * 100, 1)]; yaw = lambda a: round(-a % 360, 2)  # Blender -> Unreal: กลับแกน y
    S = lambda s: list(s) if isinstance(s, tuple) else [s] * 3
    data = dict(version=1, buildings=sorted(L.buildings.B), items=[dict(m=i["m"], p=ue(i["p"]), yaw=yaw(i["yaw"]), s=S(i["s"]), tag=i.get("tag") or "Props") for i in items],
                doors=[dict(m=d["m"], p=ue(d["p"]), yaw=yaw(d["yaw"]), open=-d["open"], tag=d["tag"]) for d in L.DOORS], lights=[dict(p=ue(l["p"]), e=l["e"], c=l["c"], tag=l["tag"]) for l in L.LIGHTS],
                walkers=[dict(m=w["m"], s=[w["s"]] * 3, path=[ue(q) for q in w["path"]]) for w in L.walkers()])
    with open(os.path.join(SRC, "city_layout.json"), "w", encoding="utf-8") as f: f.write('{"version":1,\n"buildings":' + json.dumps(data["buildings"]) + "".join(',\n"%s":[\n%s]' % (k, ",\n".join(json.dumps(r, separators=(",", ":"), ensure_ascii=False) for r in data[k])) for k in ("items", "doors", "lights", "walkers")) + ',\n"start":' + json.dumps(dict(p=ue(L.START["p"]), yaw=yaw(L.START["yaw"]))) + "}\n")
    used = sorted({m.name[3:] for me in ME.values() for m in me.materials}); mats = {}
    for m in used:
        b, g = kit.EXTRA.get(m, (m, 0)); png = os.path.exists(os.path.join(textures.OUT, f"T_FC_{b}_BC.png")); mats[m] = dict(tex=b, png=png, glow={"Lava": 3.0, "StainedGlass": .8}.get(m, g), two_sided=m in kit.TWO_SIDED, kind={"Terrain": "terrain", "Water": "water", "Smoke": "smoke", "Falls": "falls", "Foliage": "foliage", "Banner": "cloth", "Cloth": "opaque"}.get(m, "opaque"))
    with open(os.path.join(SRC, "fc_materials.json"), "w") as f: json.dump(dict(materials=mats, tile={k: kit.SIZE[k] for k in ("Grass", "Dirt", "Cobble", "Rock", "Sand", "Snow", "Forest")}), f, indent=1)
    print("export", len(ME), "meshes", len(items), "items")


CAMS = {  # ชื่อ: (ตำแหน่ง, มองไป, เลนส์ มม., ไฟในอาคาร, exposure)
    "aerial": ((-150, -235, 118), (22, 30, -6), 30, 0, 0), "market": ((9.5, -18.5, 3.2), (-9, 12, 5.2), 21, 0, .1), "street": ((-50, -2.2, 2.1), (-10, 1.5, 5.5), 26, 1, .15), "harbor": ((-4, -172, 9), (-20, -100, 9), 26, 0, 0), "castle": ((-3.5, 84, 9.5), (3, 160, 26), 23, 0, 0), "elf": ((-157.5, 27.5, 3.6), (-186, 54, 7.5), 20, 1, .35), "desert": ((134, -25, 5.2), (176, -8, 9), 24, 0, 0), "snow": ((152, 139, 13.2), (136, 172, 15.5), 20, 1, .0), "farm": ((-138, -40, 9), (-186, -92, 5), 24, 0, 0), "river": ((64, -44, 6), (52, 26, 5), 24, 0, 0),
}


def interior(L, n, off, tgt, which=0):
    """กล้องในอาคาร n ตามพิกัดในบ้าน"""
    i = [i for i in L.ITEMS if i["m"] == n][which]; a = math.radians(i["yaw"]); w = lambda p: (i["p"][0] + math.cos(a) * p[0] - math.sin(a) * p[1], i["p"][1] + math.sin(a) * p[0] + math.cos(a) * p[1], i["p"][2] + p[2]); return w(off), w(tgt)


INSIDE = {"in_tavern": ("Tavern", (4.3, -4.6, 2.3), (-3.2, 2.6, 1.3), 18, .5), "in_cathedral": ("Cathedral", (1.5, -14, 3.2), (0, 12, 5), 18, .3), "in_castle": ("CastleKeep", (2.6, -11, 2.8), (0, 11, 3.6), 18, .3), "in_home": ("Townhouse1", (1.9, -3.5, 2.1), (-2.4, 2.8, 1.1), 17, .5), "in_mage": ("MageTower", (2.2, -2.0, 6.4), (-1.4, 1.8, 5.6), 16, .6), "in_shop": ("Apothecary", (-2.6, -3.6, 2.2), (.6, 3.4, 1.2), 17, .6), "in_forge": ("DwarfForge", (1.6, -8.4, 3.0), (-.3, 6, 2.0), 17, .2), "in_palace": ("Palace", (2.2, -7.4, 2.5), (-.8, 5, 3.6), 16, .2), "in_tree": ("TreeHouse", (3.5, 1.9, 8.0), (-.2, -4.2, 7.0), 15, .5), "in_bed": ("Townhouse0", (1.3, -3.6, 5.2), (-2.3, 3, 4.1), 17, .5)}


def setup_mats():
    shading.setup_all(); shading.terrain(bpy.data.materials["FC_Terrain"], 560)


def render(out, names, w=1600, h=900, spp=48):
    ME, items, L, hm = assemble(); place(ME, items, L.DOORS); setup_mats(); sc = shading.scene(w, h, spp); wd = sc.world; os.makedirs(out, exist_ok=True)
    fogs(sc)
    for n in names:
        for o in [o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith("l")]: bpy.data.objects.remove(o)
        if n in INSIDE: b, p, t, lens, ex = INSIDE[n]; p, t = interior(L, b, p, t); lamps(L, p, 32, 150)
        else: p, t, lens, lit, ex = CAMS[n]; lit and lamps(L, p, 60, 60)
        sc.view_settings.exposure = ex; shading.shoot(sc, p, t, lens, os.path.join(out, n + ".jpg")); print("shot", n, flush=True)


def fogs(sc):
    """หมอกระยะไกลจาง ๆ ด้วย compositor-free: ผสมในวัสดุผ่านระยะกล้อง"""
    for m in bpy.data.materials:
        if not m.name.startswith("FC_") or not m.node_tree: continue
        nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket; N, K = nt.nodes.new, nt.links.new
        cd = N("ShaderNodeCameraData"); mp = N("ShaderNodeMapRange"); mp.inputs[1].default_value = 90; mp.inputs[2].default_value = 900; mp.inputs[4].default_value = .5; em = N("ShaderNodeEmission"); em.inputs[0].default_value = (.60, .74, .92, 1); em.inputs[1].default_value = .95; lp = N("ShaderNodeLightPath"); mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; mx = N("ShaderNodeMixShader"); K(cd.outputs["View Distance"], mp.inputs[0]); K(mp.outputs[0], mu.inputs[0]); K(lp.outputs["Is Camera Ray"], mu.inputs[1]); K(mu.outputs[0], mx.inputs[0]); K(src, mx.inputs[1])
        if m.name[3:] in ("Foliage", "Smoke", "Falls"):  # รักษา alpha
            a = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and "_BC" in n.image.name); tr = N("ShaderNodeBsdfTransparent"); m2 = N("ShaderNodeMixShader"); K(a.outputs[1], m2.inputs[0]); K(tr.outputs[0], m2.inputs[1]); K(em.outputs[0], m2.inputs[2]); K(m2.outputs[0], mx.inputs[2])
        else: K(em.outputs[0], mx.inputs[2])
        K(mx.outputs[0], out.inputs[0])


def blend(path):
    ME, items, L, hm = assemble(); place(ME, items, L.DOORS); setup_mats(); lamps(L); shading.scene(1600, 900, 64); bpy.context.scene.camera.location = CAMS["aerial"][0]; bpy.context.scene.camera.rotation_euler = (Vector(CAMS["aerial"][1]) - Vector(CAMS["aerial"][0])).to_track_quat("-Z", "Y").to_euler()
    path = os.path.abspath(path); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


if __name__ == "__main__":
    a = sys.argv[1:] or ["export"]
    if a[0] == "textures": textures.main(a[1:] or None)
    if a[0] == "export": export()
    if a[0] == "blend": blend(a[1])
    if a[0] == "render": render(a[1], a[2].split(",") if a[2] != "all" else list(CAMS) + list(INSIDE), *(int(v) for v in a[3:]))
