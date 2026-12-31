"""ติดตั้ง asset ของเกม AVA: First Pulse จากโฟลเดอร์ SourceArt
รันเองอัตโนมัติครั้งแรก หรือสั่งใหม่ในช่อง Python ของ Output Log:
    import ava_setup; ava_setup.run(force=True)
สร้าง: material -> texture -> ตัวละคร/หุ่น -> แอนิเมชัน -> montage + AnimNotifyState -> DataAsset -> ฉาก -> เสียง
"""
import json
import os
import traceback

import unreal

VERSION = "1"
ROOT = "/Game/AVA"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(PROJECT, "SourceArt")
STAMP = os.path.join(PROJECT, "Content", "AVA", "setup_version.txt")

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ANIM = unreal.AnimationLibrary
CTF = unreal.CollisionTraceFlag

HEROES = ("Min", "Pokpong")
# mesh ที่ต้องชนตามรูปทรงจริง (มีช่องเดินผ่าน/พื้น)
SOLID_SIMPLE = {"SM_Car", "SM_TukTuk", "SM_Vending", "SM_FoodKiosk", "SM_TableSet", "SM_Crate", "SM_TrashBin", "SM_Bench", "SM_TrafficLight",
                "SM_Planter", "SM_Barrier", "SM_Lamp", "SM_Tree", "SM_Palm", "SM_ArenaPylon", "SM_FlagPole", "SM_PowerPole", "SM_FX_Shard"}


def needs_setup():
    try:
        with open(STAMP) as f:
            return f.read().strip() != VERSION
    except OSError:
        return True


def load_json(name):
    with open(os.path.join(SRC, name), encoding="utf-8") as f:
        return json.load(f)


def linear_rgb(hex_color):
    def ch(i):
        c = int(hex_color[i:i + 2], 16) / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return ch(1), ch(3), ch(5)


def linear(hex_color):
    return unreal.LinearColor(*linear_rgb(hex_color), 1.0)


def blend(seconds):
    b = unreal.AlphaBlend()
    b.set_editor_property("blend_time", seconds)
    return b


def load(path):
    return EAL.load_asset(path) if EAL.does_asset_exist(path) else None


def set_props(obj, **kw):
    for k, v in kw.items():
        try:
            obj.set_editor_property(k, v)
        except Exception as e:  # property บางตัวเปลี่ยนชื่อระหว่างรุ่น engine
            unreal.log_warning("[AVA] ข้าม %s.%s: %s" % (type(obj).__name__, k, e))


def create(name, folder, cls, factory):
    path = "%s/%s" % (folder, name)
    old = load(path)
    if old:
        return old
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, factory)


def import_file(filename, folder, name, options=None):
    task = unreal.AssetImportTask()
    set_props(task, filename=filename, destination_path=folder, destination_name=name, automated=True, replace_existing=True, save=False)
    if options:
        task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return load("%s/%s" % (folder, name))


# ------------------------------------------------------------------ วัสดุ
class Graph:
    """ตัวช่วยต่อโหนด material"""

    def __init__(self, name, **props):
        self.mat = create(name, ROOT + "/Materials", unreal.Material, unreal.MaterialFactoryNew())
        MEL.delete_all_material_expressions(self.mat)
        set_props(self.mat, **props)
        self.x = -1800

    def node(self, cls, **props):
        self.x += 60
        e = MEL.create_material_expression(self.mat, cls, self.x, (self.x * 7) % 900)
        set_props(e, **props)
        return e

    def scalar(self, name, v):
        return self.node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=v)

    def vector(self, name, c):
        return self.node(unreal.MaterialExpressionVectorParameter, parameter_name=name, default_value=c)

    def const(self, v):
        return self.node(unreal.MaterialExpressionConstant, r=v)

    def link(self, a, b, pin, out=""):
        if not MEL.connect_material_expressions(a, out, b, pin):
            unreal.log_error("[AVA] ต่อโหนดไม่สำเร็จ %s -> %s.%s" % (a.get_name(), b.get_name(), pin))

    def op(self, cls, a, b):
        n = self.node(cls)
        self.link(a, n, "A")
        self.link(b, n, "B")
        return n

    def mul(self, a, b): return self.op(unreal.MaterialExpressionMultiply, a, b)
    def add(self, a, b): return self.op(unreal.MaterialExpressionAdd, a, b)
    def sub(self, a, b): return self.op(unreal.MaterialExpressionSubtract, a, b)
    def dot(self, a, b): return self.op(unreal.MaterialExpressionDotProduct, a, b)

    def sat(self, a):
        n = self.node(unreal.MaterialExpressionSaturate)
        self.link(a, n, "")
        return n

    def lerp(self, a, b, t):
        n = self.op(unreal.MaterialExpressionLinearInterpolate, a, b)
        self.link(t, n, "Alpha")
        return n

    def out(self, node, prop, pin=""):
        if not MEL.connect_material_property(node, pin, prop):
            unreal.log_error("[AVA] ต่อ output ไม่สำเร็จ %s" % prop)

    def done(self, skeletal=False):
        if skeletal:
            MEL.set_material_usage(self.mat, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
        MEL.recompile_material(self.mat)
        return self.mat


def build_materials():
    MP = unreal.MaterialProperty
    white = unreal.LinearColor(1, 1, 1, 1)
    out = {}

    # M_Toon: cel-shade สองระดับ + rim + แฟลชตอนโดนตี (สูตรเดียวกับ Tools/toon.py)
    g = Graph("M_Toon", shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    tex = g.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name="Tex",
                 texture=unreal.load_asset("/Engine/EngineResources/WhiteSquareTexture"))
    base, shade = g.vector("BaseColor", white), g.vector("ShadeColor", unreal.LinearColor(.6, .6, .7, 1))
    n = g.node(unreal.MaterialExpressionVertexNormalWS)
    sun = g.vector("SunDir", unreal.LinearColor(-.451, .621, .641, 0))
    lit = g.sat(g.mul(g.sub(g.dot(n, sun), g.const(.02)), g.const(16.0)))
    col = g.mul(tex, g.lerp(shade, base, lit))
    fres = g.node(unreal.MaterialExpressionFresnel, exponent=4.0, base_reflect_fraction=0.0)
    rim = g.mul(g.sat(g.mul(g.sub(fres, g.const(.35)), g.const(8.0))), g.mul(lit, g.scalar("Rim", .16)))
    col = g.add(col, rim)
    col = g.mul(col, g.vector("Tint", white))
    col = g.lerp(col, g.vector("FlashColor", white), g.scalar("Flash", 0.0))
    g.out(g.mul(col, g.scalar("Glow", 1.0)), MP.MP_EMISSIVE_COLOR)
    out["toon"] = g.done(True)

    # M_Ink: เส้นขอบแบบ inverted hull (เห็นเฉพาะด้านหลังของผิวที่ขยายออก)
    g = Graph("M_Ink", shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True)
    vc = g.node(unreal.MaterialExpressionVertexColor)
    mask = g.node(unreal.MaterialExpressionComponentMask, r=True, g=False, b=False, a=False)
    g.link(vc, mask, "")
    side = g.node(unreal.MaterialExpressionTwoSidedSign)
    keep = g.sat(g.mul(g.sub(mask, g.const(.05)), g.const(20.0)))
    g.out(g.mul(g.sat(g.mul(side, g.const(-1.0))), keep), MP.MP_OPACITY_MASK)
    g.out(g.vector("InkColor", linear("#1a1416")), MP.MP_EMISSIVE_COLOR)
    nrm = g.node(unreal.MaterialExpressionVertexNormalWS)
    g.out(g.mul(nrm, g.mul(mask, g.scalar("Thickness", .32))), MP.MP_WORLD_POSITION_OFFSET)
    out["ink"] = g.done(True)

    # M_Env: ฉาก (รับแสง Lumen ตามจริง)
    g = Graph("M_Env")
    c = g.vector("Color", white)
    g.out(c, MP.MP_BASE_COLOR)
    g.out(g.scalar("Roughness", .85), MP.MP_ROUGHNESS)
    g.out(g.scalar("Metallic", 0.0), MP.MP_METALLIC)
    g.out(g.const(.25), MP.MP_SPECULAR)
    g.out(g.mul(c, g.scalar("Glow", 0.0)), MP.MP_EMISSIVE_COLOR)
    out["env"] = g.done()

    # M_FX: เอฟเฟกต์โปร่งแสงแบบแบน
    g = Graph("M_FX", shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True)
    g.out(g.mul(g.vector("Color", unreal.LinearColor(.25, .8, 1, 1)), g.scalar("Intensity", 2.0)), MP.MP_EMISSIVE_COLOR)
    g.out(g.sat(g.scalar("Opacity", 1.0)), MP.MP_OPACITY)
    out["fx"] = g.done()
    return out


def instance(name, folder, parent, scalars=None, vectors=None, textures=None):
    mi = create(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    for k, v in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, v)
    for k, v in (textures or {}).items():
        MEL.set_material_instance_texture_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    return mi


def toon_instances(owner, info, parent):
    folder = "%s/Materials/%s" % (ROOT, owner)
    result = {}
    for slot, d in info.items():
        base, shade = linear(d["base"]), linear(d["shade"])
        tex = {}
        if d["tex"]:
            t = import_file(os.path.join(SRC, "Textures", d["tex"] + ".png"), ROOT + "/Textures", d["tex"])
            if t:
                tex["Tex"] = t
                ratio = [min(1.0, s / max(b, .001)) for s, b in zip(linear_rgb(d["shade"]), linear_rgb(d["base"]))]
                shade = unreal.LinearColor(ratio[0], ratio[1], ratio[2], 1)
                base = unreal.LinearColor(1, 1, 1, 1)
        glow = 3.0 if "Glow" in slot else 1.0
        result[slot] = instance("MI_%s_%s" % (owner, slot), folder, parent, {"Glow": glow}, {"BaseColor": base, "ShadeColor": shade}, tex)
    return result


# ------------------------------------------------------------------ ตัวละคร + แอนิเมชัน
def fbx_options(skeleton=None, anim=False):
    o = unreal.FbxImportUI()
    set_props(o, import_as_skeletal=True, import_mesh=not anim, import_animations=anim, import_materials=False, import_textures=False,
              create_physics_asset=not anim, automated_import_should_detect_type=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION if anim else unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    if skeleton:
        o.set_editor_property("skeleton", skeleton)
    if anim:
        set_props(o.get_editor_property("anim_sequence_import_data"), import_bone_tracks=True, remove_redundant_keys=False,
                  animation_length=unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    else:
        set_props(o.get_editor_property("skeletal_mesh_import_data"), import_morph_targets=False, use_t0_as_ref_pose=False,
                  normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
                  vertex_color_import_option=unreal.VertexColorImportOption.REPLACE)
    return o


def slot_name(material_entry):
    for prop in ("material_slot_name", "imported_material_slot_name"):
        s = str(material_entry.get_editor_property(prop))
        if s and s != "None":
            return s.split(".")[0]
    return ""


def assign_skeletal(mesh, table):
    mats = mesh.get_editor_property("materials")
    fixed = []
    for m in mats:
        key = slot_name(m)
        if key in table:
            m.set_editor_property("material_interface", table[key])
        else:
            unreal.log_warning("[AVA] ไม่พบวัสดุของช่อง %s ใน %s" % (key, mesh.get_name()))
        fixed.append(m)
    mesh.set_editor_property("materials", fixed)


def import_characters(mats, step):
    folder = ROOT + "/Characters"
    info, robots = load_json("character_materials.json"), load_json("robot_materials.json")
    skeleton = None
    for name in ("Min", "Pokpong", "Sentinel", "Kerberos"):
        step("ตัวละคร " + name)
        mesh = import_file(os.path.join(SRC, "Characters", "SK_%s.fbx" % name), folder, "SK_" + name, fbx_options(skeleton))
        if not mesh:
            raise RuntimeError("import SK_%s ไม่สำเร็จ ดูรายละเอียดใน Output Log" % name)
        if skeleton is None:
            skeleton = mesh.get_editor_property("skeleton")
        owner = name if name in info else "Robot"
        assign_skeletal(mesh, toon_instances(owner, info.get(name, robots), mats["toon"]))
        if name in HEROES:  # ต้นฉบับ ~170k สามเหลี่ยม: ทำ LOD ให้ตัวประกอบไกล ๆ
            try:
                unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(mesh, 4)
            except Exception as e:
                unreal.log_warning("[AVA] สร้าง LOD ไม่ได้: %s" % e)
    return skeleton


def import_animations(skeleton, meta, step):
    out = {}
    for name in meta:
        step("แอนิเมชัน " + name)
        seq = import_file(os.path.join(SRC, "Characters", "A_%s.fbx" % name), ROOT + "/Animations", "A_" + name, fbx_options(skeleton, True))
        if not seq:
            raise RuntimeError("import A_%s ไม่สำเร็จ" % name)
        out[name] = seq
    return out


def notify_class(name):
    return unreal.load_class(None, "/Script/AVA." + name)


def build_montages(skeleton, seqs, meta, step):
    out = {}
    for name, m in meta.items():
        if m["loop"] or name in ("Jump", "Fall"):
            continue
        step("montage " + name)
        path = "%s/Montages/AM_%s" % (ROOT, name)
        if EAL.does_asset_exist(path):
            EAL.delete_asset(path)
        f = unreal.AnimMontageFactory()
        set_props(f, target_skeleton=skeleton, source_animation=seqs[name])
        mt = create("AM_" + name, ROOT + "/Montages", unreal.AnimMontage, f)
        hold = name in ("KO", "Knockdown")  # ค้างท่านอนไว้
        set_props(mt, blend_in=blend(.06), blend_out=blend(.14), enable_auto_blend_out=not hold)
        track = unreal.Name("Combat")
        ANIM.add_animation_notify_track(mt, track)

        def window(cls, start, end, **props):
            st = ANIM.add_animation_notify_state_event(mt, track, start, max(.02, end - start), notify_class(cls))
            if st:
                set_props(st, **props)
            else:
                unreal.log_error("[AVA] ใส่ %s ใน %s ไม่ได้" % (cls, name))

        if "hit" in m:
            s, e, bone, radius = m["hit"]
            window("ANS_HitboxWindow", s, e, bone_name=unreal.Name(bone), radius=float(radius))
        if "combo" in m:
            window("ANS_ComboWindow", m["combo"][0], min(m["combo"][1], m["length"] - .01))
        if "iframe" in m:
            window("ANS_InvincibilityFrame", max(.0, m["iframe"][0]), min(m["iframe"][1], m["length"] - .01))
        if "move" in m:
            mv = m["move"]
            window("ANS_MoveWindow", mv["start"], mv["end"], speed=float(mv["speed"]), sideways=mv.get("axis") == "side")
        for t, ev in m.get("events", []):
            an = ANIM.add_animation_notify_event(mt, track, t, notify_class("AN_AVAEvent"))
            if an:
                set_props(an, event_name=unreal.Name(ev))
        out[name] = mt
    return out


# (ดาเมจ, stamina, แรงผลัก, hitstop, recoil, กล้องสั่น)
ATTACKS = {
    "P_Atk1": (11, 6, 260, .05, 0, .35), "P_Atk2": (14, 7, 340, .06, 0, .45), "P_Atk3": (18, 9, 300, .08, 0, .7), "P_Atk4": (26, 12, 900, .11, 0, 1.0),
    "P_Heavy": (34, 20, 1000, .13, 0, 1.2), "P_Air": (20, 10, 420, .08, 0, .7), "P_Skill1": (30, 10, 1100, .12, 16, 1.1), "P_Skill2": (30, 0, 1200, .12, 24, 1.6), "P_Ult": (110, 0, 1700, .16, 45, 2.4),
    "M_Atk1": (9, 5, 240, .04, 0, .3), "M_Atk2": (12, 7, 380, .05, 0, .4), "M_Atk3": (16, 8, 620, .07, 0, .6), "M_Atk4": (20, 11, 1100, .10, 6, .9),
    "M_Heavy": (26, 18, 500, .10, 8, .9), "M_Air": (17, 9, 480, .07, 0, .6), "M_Skill1": (15, 0, 420, .04, 8, .3), "M_Skill2": (24, 0, 1500, .09, 22, 1.4), "M_Ult": (95, 0, 1500, .15, 45, 2.2),
    "R_Swing": (15, 0, 520, .07, 0, .8), "R_Smash": (26, 0, 900, .10, 0, 1.4), "R_Charge": (22, 0, 1200, .09, 0, 1.2),
}


def data_asset(name, cls_name):
    cls = unreal.load_class(None, "/Script/AVA." + cls_name)
    if not cls:
        raise RuntimeError("ไม่พบคลาส %s — คอมไพล์โมดูล C++ 'AVA' ก่อน" % cls_name)
    path = "%s/Data/%s" % (ROOT, name)
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    f = unreal.DataAssetFactory()
    f.set_editor_property("data_asset_class", cls)
    return create(name, ROOT + "/Data", cls, f)


def build_data(seqs, montages, meta):
    atk = {}
    for name, (dmg, st, kb, hs, rc, shake) in ATTACKS.items():
        d = data_asset("DA_" + name, "AVAAttackData")
        set_props(d, attack_montage=montages[name], base_damage=float(dmg), damage_multiplier=1.0, stamina_cost=float(st), knockback_force=float(kb),
                  hitstop_duration=hs, recoil_cost=float(rc), camera_shake_scale=shake, camera_shake_class=unreal.load_class(None, "/Script/AVA.AVAHitShake"),
                  launches=bool(meta[name].get("launch")), knocks_down=bool(meta[name].get("knock")))
        atk[name] = d

    def moveset(tag, asset, idle="Idle", walk="Walk", run="Run", sprint="Sprint", ci=None, robot=False):
        d = data_asset("DA_MoveSet_" + asset, "AVAMoveSet")
        c = tag + "_Combat"
        set_props(d, idle=seqs[idle], walk=seqs[walk], run=seqs[run], sprint=seqs[sprint], jump=seqs["Jump"], fall=seqs["Fall"],
                  combat_idle=seqs[ci or c + "Idle"], combat_forward=seqs[walk if robot else c + "F"], combat_back=seqs[walk if robot else c + "B"],
                  combat_left=seqs[walk if robot else c + "L"], combat_right=seqs[walk if robot else c + "R"],
                  block=seqs["Block"], exhausted=seqs["Exhausted"], rescue=seqs["Rescue"], talk=seqs["Talk"],
                  walk_ref_speed=meta[walk]["speed"], run_ref_speed=meta[run]["speed"], sprint_ref_speed=meta[sprint]["speed"],
                  combat_ref_speed=meta[walk if robot else c + "F"]["speed"], combat_side_ref_speed=meta[walk if robot else c + "L"]["speed"],
                  roll=montages["Roll"], dodge_back=montages["DodgeB"], dodge_left=montages["DodgeL"], dodge_right=montages["DodgeR"], land=montages["Land"],
                  block_hit=montages["BlockHit"], hit_front=montages["HitF"], hit_back=montages["HitB"], knockdown=montages["Knockdown"], get_up=montages["GetUp"],
                  ko=montages["KO"], overload=montages["Overload"], idle_band=montages["IdleBand"], point=montages["Point"])
        if robot:
            set_props(d, combo=[atk["R_Swing"]], heavy=atk["R_Smash"], skill1=atk["R_Charge"], victory=montages["R_Roar"])
        else:
            set_props(d, combo=[atk["%s_Atk%d" % (tag, i)] for i in (1, 2, 3, 4)], heavy=atk[tag + "_Heavy"], air=atk[tag + "_Air"],
                      skill1=atk[tag + "_Skill1"], skill2=atk[tag + "_Skill2"], ultimate=atk[tag + "_Ult"], victory=montages[tag + "_Victory"])

    moveset("P", "Pokpong")
    moveset("M", "Min")
    moveset("R", "Robot", "R_Idle", "R_Walk", "R_Walk", "R_Walk", "R_Idle", True)


# ------------------------------------------------------------------ ฉาก + เสียง
def import_env(mats, step):
    table = {}
    for name, d in load_json("env_materials.json").items():
        table[name] = instance("MI_" + name, ROOT + "/Materials/Env", mats["env"],
                               {"Roughness": d["rough"], "Metallic": d["metal"], "Glow": float(d["glow"])}, {"Color": linear(d["color"])})
    table["FX"] = instance("MI_FX", ROOT + "/Materials/Env", mats["fx"])
    for f in sorted(os.listdir(os.path.join(SRC, "Env"))):
        if not f.endswith(".fbx"):
            continue
        name = f[:-4]
        step("ฉาก " + name)
        o = unreal.FbxImportUI()
        set_props(o, import_as_skeletal=False, import_mesh=True, import_animations=False, import_materials=False, import_textures=False,
                  automated_import_should_detect_type=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH)
        set_props(o.get_editor_property("static_mesh_import_data"), combine_meshes=True, auto_generate_collision=True, generate_lightmap_u_vs=False,
                  build_nanite=False, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        mesh = import_file(os.path.join(SRC, "Env", f), ROOT + "/Env", name, o)
        if not mesh:
            raise RuntimeError("import %s ไม่สำเร็จ" % name)
        for i, sm in enumerate(mesh.get_editor_property("static_materials")):
            key = slot_name(sm)
            if key in table:
                mesh.set_material(i, table[key])
        body = mesh.get_editor_property("body_setup")
        if body and name not in SOLID_SIMPLE:
            body.set_editor_property("collision_trace_flag", CTF.CTF_USE_COMPLEX_AS_SIMPLE)


def import_audio(step):
    for f in sorted(os.listdir(os.path.join(SRC, "Audio"))):
        name = f[:-4]
        step("เสียง " + name)
        s = import_file(os.path.join(SRC, "Audio", f), ROOT + "/Audio", "S_" + name)
        if s and name.startswith("bgm"):
            s.set_editor_property("looping", True)


def run(force=False):
    if not force and not needs_setup():
        return True
    if not unreal.load_class(None, "/Script/AVA.AVAMoveSet"):
        unreal.log_error("[AVA] ยังไม่ได้คอมไพล์โมดูล C++ 'AVA' — build โปรเจกต์ก่อน แล้วเปิดใหม่")
        return False
    # ตัว import FBX แบบเดิมให้ผลกระดูก/ชื่อช่องวัสดุคงเส้นคงวาที่สุดในทุกรุ่นของ UE5
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX False")
    meta = load_json("anim_meta.json")
    total = 4 + len(meta) * 2 + len(os.listdir(os.path.join(SRC, "Env"))) + len(os.listdir(os.path.join(SRC, "Audio"))) + 3
    ok = False
    with unreal.ScopedSlowTask(total, "AVA: ติดตั้ง asset ครั้งแรก (หลายนาที)") as slow:
        slow.make_dialog(False)

        def step(msg):
            slow.enter_progress_frame(1, "AVA: " + msg)
        try:
            step("วัสดุ")
            mats = build_materials()
            skeleton = import_characters(mats, step)
            seqs = import_animations(skeleton, meta, step)
            montages = build_montages(skeleton, seqs, meta, step)
            step("DataAsset ท่าต่อสู้")
            build_data(seqs, montages, meta)
            import_env(mats, step)
            import_audio(step)
            step("บันทึก")
            EAL.save_directory(ROOT, only_if_is_dirty=False, recursive=True)
            os.makedirs(os.path.dirname(STAMP), exist_ok=True)
            with open(STAMP, "w") as f:
                f.write(VERSION)
            ok = True
        except Exception:
            unreal.log_error("[AVA] ติดตั้งไม่สำเร็จ:\n" + traceback.format_exc())
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX True")
    unreal.EditorDialog.show_message("AVA: First Pulse", "ติดตั้ง asset เสร็จแล้ว กด Play ได้เลย" if ok else "ติดตั้งไม่สำเร็จ ดูบรรทัด [AVA] ใน Output Log", unreal.AppMsgType.OK)
    return ok
