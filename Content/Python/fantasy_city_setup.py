"""ติดตั้งเมืองแฟนตาซีจาก SourceArt/FantasyCity เข้า Unreal แล้วสร้างแผนที่ /Game/FantasyCity/L_FantasyCity
สั่งในช่อง Python ของ Output Log:
    import fantasy_city_setup as fc; fc.run()          # ติดตั้ง + สร้างแผนที่
    fc.build_level()                                    # สร้างแผนที่ใหม่อย่างเดียว (หลังแก้ city_layout.json)
ไม่แตะ asset และด่านเดิมของ AVA
"""
import json
import os
import traceback

import unreal

from ava_setup import CTF, EAL, MEL, Graph, create, import_file, instance, linear, load, set_props, slot_name

ROOT = "/Game/FantasyCity"
MAP = ROOT + "/L_FantasyCity"
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "SourceArt", "FantasyCity")
MP = unreal.MaterialProperty
# ของที่เดินทะลุได้
NO_COLLISION = ("Grass", "Fern", "Reeds", "Carpet", "Smoke", "Waterfall", "Water", "Bunting", "LanternString", "Laundry", "Candle", "FairyLantern", "LilyPads", "Seagull", "Mug", "Plate", "FoodSet", "TeaSet", "WallBanner", "Painting", "HangLantern", "Chandelier", "FloatCrystal", "Cushion", "CropRow", "Fire", "Scale")
SIMPLE_HULL = ("NPC_", "Oak", "Blossom", "Autumn", "Pine", "Palm", "Bush", "Horse", "Cow", "Sheep", "Camel", "Dog", "Cat", "Chicken")
MOVING = ("WindmillBlades", "WaterWheel", "Seagull", "RowBoat", "Ship")
FOLDERS = {"": "Props"}


def is_any(name, keys):
    return any(name.startswith(k) for k in keys)


def load_json(name):
    with open(os.path.join(SRC, name), encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ texture + วัสดุ
def import_textures(step):
    out = {}
    folder = os.path.join(SRC, "Textures")
    TC = unreal.TextureCompressionSettings
    for f in sorted(os.listdir(folder)):
        name, ext = os.path.splitext(f)
        if ext not in (".jpg", ".png"):
            continue
        step("texture " + name)
        t = import_file(os.path.join(folder, f), ROOT + "/Textures", name)
        if not t:
            raise RuntimeError("import %s ไม่สำเร็จ" % f)
        if name.endswith("_N"):
            set_props(t, srgb=False, compression_settings=TC.TC_NORMALMAP, lod_group=unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
        elif name.endswith("_ORM") or "Splat" in name:
            set_props(t, srgb=False, compression_settings=TC.TC_MASKS)
        else:
            set_props(t, srgb=True)
        if "Splat" in name:
            set_props(t, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP)
        out[name] = t
    return out


class G(Graph):
    """Graph เดิมของ AVA แต่เก็บใน /Game/FantasyCity"""

    def __init__(self, name, **props):
        self.mat = create(name, ROOT + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
        MEL.delete_all_material_expressions(self.mat)
        set_props(self.mat, **props)
        self.x = -2400

    def tex(self, param, t, kind="color", uv=None):
        ST = unreal.MaterialSamplerType
        n = self.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name=param, texture=t, sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS,
                      sampler_type={"color": ST.SAMPLERTYPE_COLOR, "normal": ST.SAMPLERTYPE_NORMAL, "mask": ST.SAMPLERTYPE_MASKS}[kind])
        if uv:
            self.link(uv, n, "UVs")
        return n

    def pan(self, u, v, tiling=1.0):
        c = self.node(unreal.MaterialExpressionTextureCoordinate, u_tiling=tiling, v_tiling=tiling)
        p = self.node(unreal.MaterialExpressionPanner, speed_x=u, speed_y=v)
        self.link(c, p, "Coordinate")
        return p

    def mask(self, a, ch):
        m = self.node(unreal.MaterialExpressionComponentMask, r=ch == "r", g=ch == "g", b=ch == "b", a=False)
        self.link(a, m, "")
        return m

    def wind(self, strength, speed, weight=None):
        """แกว่งตามลมด้วย World Position Offset"""
        pos = self.node(unreal.MaterialExpressionWorldPosition)
        t = self.mul(self.node(unreal.MaterialExpressionTime), self.const(speed))
        wave = self.node(unreal.MaterialExpressionSine, period=6.283)
        self.link(self.add(self.mul(self.mask(pos, "r"), self.const(.006)), t), wave, "")
        amt = self.mul(wave, self.scalar("Wind", strength))
        if weight:
            amt = self.mul(amt, weight)
        d = self.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(1, .5, .12, 0))
        self.out(self.mul(amt, d), MP.MP_WORLD_POSITION_OFFSET)


def masters(tx, tile):
    bc, nr, orm = tx["T_FC_Paint_BC"], tx["T_FC_Paint_N"], tx["T_FC_Paint_ORM"]
    out = {}

    def surface(name, wind=0.0, **props):
        g = G(name, **props)
        vc = g.node(unreal.MaterialExpressionVertexColor)
        c = g.mul(g.tex("BaseColor", bc), vc)
        o = g.tex("ORM", orm, "mask")
        g.out(c, MP.MP_BASE_COLOR)
        g.out(g.tex("Normal", nr, "normal"), MP.MP_NORMAL)
        g.out(g.mask(o, "r"), MP.MP_AMBIENT_OCCLUSION)
        g.out(g.mask(o, "g"), MP.MP_ROUGHNESS)
        g.out(g.mask(o, "b"), MP.MP_METALLIC)
        g.out(g.mul(c, g.scalar("Glow", 0.0)), MP.MP_EMISSIVE_COLOR)
        if wind:
            g.wind(wind, 2.2)
        return g.done()

    out["opaque"] = surface("M_FC_Surface")
    out["two_sided"] = surface("M_FC_SurfaceTwoSided", two_sided=True)
    out["cloth"] = surface("M_FC_Banner", wind=4.0, two_sided=True)

    g = G("M_FC_Foliage", blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    t = g.tex("BaseColor", tx["T_FC_Foliage_BC"])
    c = g.mul(t, g.node(unreal.MaterialExpressionVertexColor))
    g.out(c, MP.MP_BASE_COLOR)
    g.out(g.mul(c, g.const(.6)), MP.MP_SUBSURFACE_COLOR)
    g.out(t, MP.MP_OPACITY_MASK, "A")
    g.out(g.const(.85), MP.MP_ROUGHNESS)
    g.out(g.const(.15), MP.MP_SPECULAR)
    g.wind(3.0, 1.6)
    out["foliage"] = g.done()

    for key, name, v, glow in (("smoke", "M_FC_Smoke", .05, .75), ("falls", "M_FC_Falls", -.45, .9)):
        g = G(name, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
        t = g.tex("BaseColor", tx["T_FC_%s_BC" % key.capitalize()], uv=g.pan(0.0, v))
        g.out(g.mul(t, g.scalar("Glow", glow)), MP.MP_EMISSIVE_COLOR)
        k = g.const(.9)
        if key == "smoke":  # จางที่ปลายบน
            uv = g.node(unreal.MaterialExpressionTextureCoordinate)
            k = g.mul(g.sat(g.mask(uv, "g")), g.const(.6))
        a = g.node(unreal.MaterialExpressionMultiply)
        g.link(t, a, "A", "A")
        g.link(k, a, "B")
        g.out(a, MP.MP_OPACITY)
        out[key] = g.done()

    g = G("M_FC_Water")
    c = g.mul(g.tex("BaseColor", tx["T_FC_Water_BC"], uv=g.pan(.008, .005)), g.const(.8))
    n1 = g.tex("Normal", tx["T_FC_Water_N"], "normal", g.pan(.012, .01))
    n2 = g.tex("Normal2", tx["T_FC_Water_N"], "normal", g.pan(-.015, .007, 1.7))
    flat = g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0, 0, 1, 0))
    g.out(c, MP.MP_BASE_COLOR)
    g.out(g.lerp(g.mul(g.add(n1, n2), g.const(.5)), flat, g.const(.45)), MP.MP_NORMAL)
    g.out(g.const(.08), MP.MP_ROUGHNESS)
    out["water"] = g.done()

    g = G("M_FC_Terrain")  # UV0 = เมตร, UV1 = splat ทั้งแผนที่
    uv1 = g.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=1)
    s1, s2 = g.tex("Splat1", tx["T_FC_Splat1"], "mask", uv1), g.tex("Splat2", tx["T_FC_Splat2"], "mask", uv1)
    w = [g.mask(s, ch) for s in (s1, s2) for ch in "rgb"]
    col = nrm = None
    for i, k in enumerate(("Grass", "Dirt", "Cobble", "Rock", "Sand", "Snow", "Forest")):
        uv = g.node(unreal.MaterialExpressionTextureCoordinate, u_tiling=1.0 / tile[k], v_tiling=1.0 / tile[k])
        a, b = g.tex(k, tx["T_FC_%s_BC" % k], "color", uv), g.tex(k + "N", tx["T_FC_%s_N" % k], "normal", uv)
        col, nrm = (a, b) if i == 0 else (g.lerp(col, a, w[i - 1]), g.lerp(nrm, b, w[i - 1]))
    g.out(col, MP.MP_BASE_COLOR)
    g.out(nrm, MP.MP_NORMAL)
    g.out(g.const(.9), MP.MP_ROUGHNESS)
    g.out(g.const(.2), MP.MP_SPECULAR)
    out["terrain"] = g.done()
    return out


def build_materials(tx, info):
    m = masters(tx, info["tile"])
    table = {}
    for name, d in info["materials"].items():
        kind = d["kind"]
        if kind in ("terrain", "water", "foliage", "smoke", "falls"):
            table["FC_" + name] = m[kind]
            continue
        parent = m["cloth"] if kind == "cloth" else m["two_sided"] if d["two_sided"] else m["opaque"]
        base = "T_FC_" + d["tex"]
        table["FC_" + name] = instance("MI_FC_" + name, ROOT + "/Materials", parent, {"Glow": float(d["glow"])}, None, {"BaseColor": tx[base + "_BC"], "Normal": tx[base + "_N"], "ORM": tx[base + "_ORM"]})
    return table


def import_meshes(table, step):
    folder = os.path.join(SRC, "Meshes")
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".fbx"):
            continue
        name = f[:-4]
        short = name[len("SM_FC_"):]
        step(name)
        hull = is_any(short, SIMPLE_HULL)
        o = unreal.FbxImportUI()
        set_props(o, import_as_skeletal=False, import_mesh=True, import_animations=False, import_materials=False, import_textures=False, automated_import_should_detect_type=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        set_props(o.get_editor_property("static_mesh_import_data"), combine_meshes=True, auto_generate_collision=hull, generate_lightmap_u_vs=False, build_nanite=False,
                  normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
        mesh = import_file(os.path.join(folder, f), ROOT + "/Meshes", name, o)
        if not mesh:
            raise RuntimeError("import %s ไม่สำเร็จ" % name)
        for i, sm in enumerate(mesh.get_editor_property("static_materials")):
            key = slot_name(sm)
            if key in table:
                mesh.set_material(i, table[key])
            else:
                unreal.log_warning("[FantasyCity] ไม่พบวัสดุ %s ใน %s" % (key, name))
        body = mesh.get_editor_property("body_setup")
        if body and not hull:  # ชนตามรูปทรงจริง: เดินเข้าประตู ขึ้นบันไดได้
            body.set_editor_property("collision_trace_flag", CTF.CTF_USE_COMPLEX_AS_SIMPLE)


# ------------------------------------------------------------------ แผนที่
def vec(p):
    return unreal.Vector(p[0], p[1], p[2])


def spawn_mesh(actors, name, d, yaw, folder, movable=False):
    mesh = load("%s/Meshes/SM_FC_%s" % (ROOT, name))
    a = actors.spawn_actor_from_object(mesh, vec(d["p"]), unreal.Rotator(roll=0, pitch=0, yaw=yaw)) if mesh else None
    if not a:
        unreal.log_warning("[FantasyCity] วาง %s ไม่ได้" % name)
        return None
    s = d.get("s", [1, 1, 1])
    a.set_actor_scale3d(unreal.Vector(s[0], s[1], s[2]))
    a.set_folder_path("FantasyCity/" + folder)
    a.set_actor_label(name)
    c = a.static_mesh_component
    if movable:
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
    if movable or is_any(name, NO_COLLISION):
        c.set_collision_profile_name("NoCollision")
    return a


def spawn_instanced(actors, groups):
    """ของชิ้นเล็กใช้ Hierarchical Instanced Static Mesh ตัวเดียวต่อ mesh"""
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    holder = actors.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    holder.set_actor_label("FC_Instances")
    holder.set_folder_path("FantasyCity")
    root = sub.k2_gather_subobject_data_for_instance(holder)[0]
    for name, items in groups.items():
        mesh = load("%s/Meshes/SM_FC_%s" % (ROOT, name))
        if not mesh:
            unreal.log_warning("[FantasyCity] ไม่พบ mesh %s" % name)
            continue
        handle, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
        comp = lib.get_object(lib.get_data(handle))
        if not comp:
            raise RuntimeError("สร้าง HISM ไม่ได้: %s" % fail)
        comp.set_static_mesh(mesh)
        r = mesh.get_bounds().sphere_radius
        if r < 160:
            comp.set_cull_distances(int(3500 + r * 25), int(4500 + r * 30))
        comp.set_collision_profile_name("NoCollision" if is_any(name, NO_COLLISION) else "BlockAll")
        comp.add_instances([unreal.Transform(vec(i["p"]), unreal.Rotator(roll=0, pitch=0, yaw=i["yaw"]), unreal.Vector(*i["s"])) for i in items], False, True)


def build_sky(actors):
    sp = lambda cls, z=0: actors.spawn_actor_from_class(cls, unreal.Vector(0, 0, z))
    sun = sp(unreal.DirectionalLight, 5000)
    sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=-38, yaw=52), False)
    c = sun.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    set_props(c, intensity=6.0, light_color=unreal.Color(r=255, g=236, b=210), atmosphere_sun_light=True, dynamic_shadow_distance_movable_light=20000.0)
    sky = sp(unreal.SkyLight, 4000)
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    set_props(sky.light_component, real_time_capture=True, intensity=1.1)
    fog = sp(unreal.ExponentialHeightFog)
    set_props(fog.component, fog_density=.008, fog_height_falloff=.08, start_distance=6000.0, fog_max_opacity=.6)
    out = [sun, sky, fog, sp(unreal.SkyAtmosphere), sp(unreal.VolumetricCloud)]
    pp = sp(unreal.PostProcessVolume)
    pp.set_editor_property("unbound", True)
    s = pp.get_editor_property("settings")
    set_props(s, override_auto_exposure_min_brightness=True, auto_exposure_min_brightness=.5, override_auto_exposure_max_brightness=True, auto_exposure_max_brightness=2.0, override_bloom_intensity=True, bloom_intensity=.5)
    pp.set_editor_property("settings", s)
    for a in out + [pp]:
        a.set_folder_path("FantasyCity/Sky")


def build_lights(actors, lights):
    for l in lights:
        a = actors.spawn_actor_from_class(unreal.PointLight, vec(l["p"]))
        a.set_folder_path("FantasyCity/Lights")
        c = a.point_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        rgb = linear(l["c"])
        c.set_light_color(rgb)
        set_props(c, intensity_units=unreal.LightUnits.CANDELAS, intensity=6.0 * l["e"], attenuation_radius=700.0 + 160.0 * l["e"], cast_shadows=False, max_draw_distance=5000.0, max_distance_fade_range=1200.0)


def build_life(actors, moving, walkers):
    """Level Sequence วนลูป: กังหันหมุน เรือโยก นกบิน ชาวเมืองเดิน"""
    FPS, DUR = 30, 120
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    path = ROOT + "/LS_CityLife"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    seq = tools.create_asset("LS_CityLife", ROOT, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(FPS, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(FPS * DUR)
    LIN, CUB = unreal.MovieSceneKeyInterpolation.LINEAR, unreal.MovieSceneKeyInterpolation.AUTO

    def track(actor, keys, interp):
        """keys = [(วินาที, x, y, z, roll, pitch, yaw)]"""
        sec = seq.add_possessable(actor).add_track(unreal.MovieScene3DTransformTrack).add_section()
        sec.set_range(0, FPS * DUR)
        ch = sec.get_all_channels()
        for k in keys:
            for i in range(6):
                ch[i].add_key(unreal.FrameNumber(int(k[0] * FPS)), float(k[i + 1]), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, interp)
        sc = actor.get_actor_scale3d()
        for i, v in enumerate((sc.x, sc.y, sc.z)):
            ch[6 + i].set_default(float(v))

    import math
    for n, (name, a) in enumerate(moving):
        p, r = a.get_actor_location(), a.get_actor_rotation()
        if name in ("WindmillBlades", "WaterWheel"):  # หมุนรอบแกน y ของตัวเอง = pitch ; ใช้ roll หลังหันแกนไปหา x ไม่ได้ จึงใส่คีย์ถี่
            turns = 12 if name == "WindmillBlades" else 16
            keys = []
            for i in range(turns * 12 + 1):
                q = unreal.MathLibrary.compose_rotators(unreal.Rotator(roll=0, pitch=i * 30.0, yaw=0), r)
                keys.append((DUR * i / (turns * 12.0), p.x, p.y, p.z, q.roll, q.pitch, q.yaw))
            for i in range(1, len(keys)):  # คลายมุมให้ต่อเนื่อง
                k = list(keys[i])
                for c in (4, 5, 6):
                    while k[c] - keys[i - 1][c] > 180:
                        k[c] -= 360
                    while k[c] - keys[i - 1][c] < -180:
                        k[c] += 360
                keys[i] = tuple(k)
            track(a, keys, LIN)
        elif name == "Seagull":
            rad, t0 = 900 + (n * 137) % 1400, (n * 53) % 360
            track(a, [(DUR * i / 48.0, p.x + math.cos(math.radians(t0 + i * 30)) * rad, p.y + math.sin(math.radians(t0 + i * 30)) * rad, p.z + 150 * math.sin(i), 18, 0, t0 + i * 30) for i in range(49)], LIN)
        else:
            amp = 14 if name == "Ship" else 7
            track(a, [(DUR * i / 48.0, p.x, p.y, p.z + amp * math.sin(i * math.pi / 2 + n), 2.0 * math.sin(i * math.pi / 2 + n + 1), 0, r.yaw) for i in range(49)], CUB)
    for w in walkers:
        pts = w["path"]
        a = spawn_mesh(actors, w["m"], dict(p=pts[0], s=w["s"]), 0, "Walkers", True)
        if not a:
            continue
        L = [0.0]
        for q0, q1 in zip(pts, pts[1:]):
            L.append(L[-1] + math.dist(q0, q1))
        keys, yaw = [], None
        for i, q in enumerate(pts):
            j = min(i, len(pts) - 2)
            y = math.degrees(math.atan2(pts[j + 1][1] - pts[j][1], pts[j + 1][0] - pts[j][0])) - 90  # mesh หันหน้า +y ใน Unreal
            if yaw is not None:
                while y - yaw > 180:
                    y -= 360
                while y - yaw < -180:
                    y += 360
            yaw = y
            keys.append((DUR * L[i] / L[-1], q[0], q[1], q[2], 0, 0, y))
        track(a, keys, LIN)
    player = actors.spawn_actor_from_class(unreal.LevelSequenceActor, unreal.Vector(0, 0, 0))
    player.set_actor_label("CityLife")
    player.set_folder_path("FantasyCity")
    player.set_sequence(seq)
    st = player.get_editor_property("playback_settings")
    loop = unreal.MovieSceneSequenceLoopCount()
    loop.set_editor_property("value", -1)
    set_props(st, auto_play=True, loop_count=loop)
    player.set_editor_property("playback_settings", st)
    EAL.save_loaded_asset(seq)


def build_level(step=lambda m: None):
    data = load_json("city_layout.json")
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    step("แผนที่")
    if EAL.does_asset_exist(MAP):
        levels.load_level(MAP)
        actors.destroy_actors([a for a in actors.get_all_level_actors() if str(a.get_folder_path()).startswith("FantasyCity")])
    else:
        levels.new_level(MAP)
    build_sky(actors)
    solid, groups, moving = set(data["buildings"]), {}, []
    step("อาคาร")
    for i in data["items"]:
        m = i["m"]
        if m in solid or i["tag"] == "World":
            spawn_mesh(actors, m, i, i["yaw"], "Buildings" if m in solid else "World")
        elif m in MOVING:
            a = spawn_mesh(actors, m, i, i["yaw"], "Moving", True)
            if a:
                moving.append((m, a))
        else:
            groups.setdefault(m, []).append(i)
    for d in data["doors"]:
        spawn_mesh(actors, d["m"], d, d["yaw"] + d["open"], "Doors")
    step("ของตกแต่ง")
    try:
        spawn_instanced(actors, groups)
    except Exception as e:  # รุ่น engine ที่ API ต่างไป: วางเป็น actor แยกแทน
        unreal.log_warning("[FantasyCity] ใช้ HISM ไม่ได้ (%s) จะวางทีละชิ้นแทน" % e)
        actors.destroy_actors([a for a in actors.get_all_level_actors() if a.get_actor_label() == "FC_Instances"])
        for m, items in groups.items():
            for i in items:
                spawn_mesh(actors, m, i, i["yaw"], "Props")
    step("แสงในอาคาร")
    build_lights(actors, data["lights"])
    step("ความเคลื่อนไหว")
    try:
        build_life(actors, moving, data["walkers"])
    except Exception:
        unreal.log_warning("[FantasyCity] สร้าง Level Sequence ไม่ได้ เมืองยังใช้ได้แต่ไม่ขยับ:\n" + traceback.format_exc())
    start = actors.spawn_actor_from_class(unreal.PlayerStart, vec(data["start"]["p"]), unreal.Rotator(roll=0, pitch=0, yaw=data["start"]["yaw"]))
    start.set_folder_path("FantasyCity")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    mode = unreal.load_class(None, "/Script/AVA.FantasyCityGameMode") or unreal.GameModeBase  # เดินสำรวจ ; ไม่ให้ด่านของ AVA ถูกสร้างทับ
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    levels.save_current_level()


def run():
    info = load_json("fc_materials.json")
    n = len(os.listdir(os.path.join(SRC, "Textures"))) + len(os.listdir(os.path.join(SRC, "Meshes"))) + 8
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX False")
    ok = False
    with unreal.ScopedSlowTask(n, "เมืองแฟนตาซี: กำลังติดตั้ง") as slow:
        slow.make_dialog(False)

        def step(msg):
            slow.enter_progress_frame(1, "เมืองแฟนตาซี: " + msg)
        try:
            tx = import_textures(step)
            step("วัสดุ")
            table = build_materials(tx, info)
            import_meshes(table, step)
            EAL.save_directory(ROOT, only_if_is_dirty=False, recursive=True)
            build_level(step)
            ok = True
        except Exception:
            unreal.log_error("[FantasyCity] ติดตั้งไม่สำเร็จ:\n" + traceback.format_exc())
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX True")
    unreal.EditorDialog.show_message("เมืองแฟนตาซี", "เสร็จแล้ว แผนที่อยู่ที่ %s" % MAP if ok else "ติดตั้งไม่สำเร็จ ดูบรรทัด [FantasyCity] ใน Output Log", unreal.AppMsgType.OK)
    return ok
