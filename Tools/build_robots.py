"""หุ่นฝึก Sentinel และบอส KERBEROS — ผูกกระดูกชุดเดียวกับนักเรียน จึงใช้แอนิเมชัน/montage ร่วมกันได้"""
import bpy, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_characters as bc
from meshlib import Mesh, ROOT
from mathutils import Vector

MATS = {
    "BotShell": ("#e9edf2", "#a7b2c4"), "BotDark": ("#2b3038", "#171a20"), "BotAccent": ("#ff8a1f", "#c4560a"), "BotJoint": ("#5a6472", "#39414d"),
    "BotGlow": ("#3fd0ff", "#3fd0ff"), "KShell": ("#3a2231", "#1f1019"), "KArmor": ("#8e1f2e", "#560f1c"), "KDark": ("#17151b", "#0b0a0e"), "KGlow": ("#ff3b2f", "#ff3b2f"), "KBone": ("#d9cfc4", "#9b8d85"),
}


def robot(name, arm, boss):
    H = {b.name: b.head_local / 100 for b in arm.data.bones}; TL = {b.name: b.tail_local / 100 for b in arm.data.bones}
    m = Mesh(name)
    SH, DK, AC, JT, GL = ("KShell", "KDark", "KArmor", "KBone", "KGlow") if boss else ("BotShell", "BotDark", "BotAccent", "BotJoint", "BotGlow")
    w = 1.35 if boss else 1.0

    def seg(bone, a, b, s, mat, bev=.02, off=(0, 0, 0), t0=0., t1=1., taper=None):
        """กล่องยาวตามกระดูกจาก a ไป b"""
        a, b = Vector(a), Vector(b); d = b - a; m.bone = bone
        c = a + d * (t0 + t1) / 2 + Vector(off); L = d.length * (t1 - t0)
        e = d.to_track_quat("Z", "Y").to_euler()
        m.box(c, (s[0], s[1], L), mat, tuple(__import__("math").degrees(x) for x in e), bev, taper)

    # ลำตัว
    m.bone = "pelvis"
    m.box((0, .0, .90), (.26 * w, .20 * w, .15), DK, bev=.03); m.box((0, -.10 * w, .90), (.12, .05, .14), AC, bev=.015)
    for s in (-1, 1): m.box((s * .14 * w, 0, .86), (.06, .16, .16), SH, (0, s * -10, 0), .02)
    m.bone = "spine_01"
    for i in range(3): m.cyl((0, .0, 1.0 + i * .055), .095 * w - .006 * i, .038, JT if i % 2 else DK, n=14)
    m.bone = "spine_02"
    m.box((0, .0, 1.27), (.40 * w, .25 * w, .24), SH, bev=.05, taper=(1.1, 1)); m.box((0, -.125 * w, 1.27), (.20 * w, .05, .16), DK, (8, 0, 0), .02)
    m.cyl((0, -.155 * w, 1.28), .045 * w, .03, GL, (90, 0, 0), 16); m.cyl((0, -.15 * w, 1.28), .062 * w, .028, AC, (90, 0, 0), 16)
    m.box((0, .15 * w, 1.29), (.24 * w, .11, .24), DK, bev=.03)
    for s in (-1, 1):
        m.cyl((s * .07 * w, .22 * w, 1.21), .036, .10, JT, (30, 0, 0)); m.cyl((s * .07 * w, .245 * w, 1.165), .026, .012, GL, (30, 0, 0))
        m.box((s * .12 * w, -.10 * w, 1.37), (.12, .12, .03), AC, (0, s * 12, 0), .01)
    m.bone = "neck_01"; m.cyl((0, .01, 1.43), .05, .10, JT)
    m.bone = "head"
    if boss:
        for x, y, z, k, yaw in ((0, -.05, 1.60, 1.25, 0),):
            m.box((x, y, z), (.17 * k, .20 * k, .16 * k), SH, bev=.03, taper=(.8, .8)); m.box((x, y - .16 * k, z - .03), (.11 * k, .18 * k, .07 * k), AC, (8, 0, 0), .02, taper=(.8, .9))
            m.box((x, y - .15 * k, z - .085), (.09 * k, .16 * k, .035 * k), JT, (-6, 0, 0), .008)
            for s in (-1, 1):
                m.box((x + s * .06 * k, y - .10 * k, z + .03), (.045, .03, .018), GL, (0, s * -24, s * 18))
                m.cyl((x + s * .075 * k, y + .05, z + .13 * k), .035, .16, AC, (-20, s * 18, 0), 4, 0, False)
    else:
        m.box((0, -.01, 1.59), (.17, .20, .17), SH, bev=.045); m.box((0, -.105, 1.60), (.15, .03, .055), DK, bev=.01); m.box((0, -.122, 1.60), (.11, .012, .02), GL)
        m.cyl((.10, 0, 1.60), .04, .03, AC, (0, 90, 0)); m.cyl((-.10, 0, 1.60), .04, .03, AC, (0, 90, 0)); m.cyl((.08, .06, 1.73), .006, .14, DK, n=6)
    for t, s in (("l", 1), ("r", -1)):
        ua, la, ha = H["upperarm_" + t], H["lowerarm_" + t], H["hand_" + t]
        m.bone = "clavicle_" + t
        m.ball(tuple(ua), .055 * w, JT)
        m.box((ua.x + s * .035 * w, ua.y, ua.z + .035), (.17 * w, .20 * w, .12 * w), SH, (0, s * 16, 0), .04); m.box((ua.x + s * .05 * w, ua.y, ua.z + .10 * w), (.11 * w, .21 * w, .025), AC, (0, s * 16, 0), .01)
        if boss:  # หัวสุนัขบนไหล่ + หนาม
            hx = ua.x + s * .10
            m.box((hx, -.06, 1.50), (.15, .18, .13), SH, (0, 0, s * 12), .025, taper=(.85, .8)); m.box((hx + s * .02, -.20, 1.475), (.09, .17, .06), AC, (8, 0, s * 12), .015)
            m.box((hx + s * .02, -.19, 1.43), (.075, .14, .025), JT, (-8, 0, s * 12), .006)
            for q in (-1, 1): m.box((hx + q * .045, -.155, 1.515), (.03, .02, .014), GL, (0, q * -20, s * 12)); m.cyl((hx + q * .05, .02, 1.60), .022, .10, AC, (-18, q * 14, 0), 4, 0, False)
        seg("upperarm_" + t, ua, la, (.085 * w, .085 * w), DK, .02, t0=.1, t1=.95); seg("upperarm_" + t, ua, la, (.11 * w, .12 * w), SH, .025, t0=.35, t1=.82, off=(s * .01, 0, 0))
        m.bone = "lowerarm_" + t; m.cyl(tuple(la), .05 * w, .11 * w, JT, (0, 90, 0), 12)
        seg("lowerarm_" + t, la, ha, (.075 * w, .075 * w), DK, .015, t0=.05, t1=.98); seg("lowerarm_" + t, la, ha, (.14 * w, .15 * w), SH, .035, t0=.25, t1=.92, taper=(1.12, 1.12)); seg("lowerarm_" + t, la, ha, (.155 * w, .16 * w), GL if not boss else AC, .01, t0=.62, t1=.70)
        m.bone = "hand_" + t; k = 1.5 if boss else 1.2
        hc = ha + Vector((0, -.01, -.075 * k)); m.box(tuple(hc), (.085 * k, .115 * k, .12 * k), DK, bev=.02); m.box((hc.x + s * .04 * k, hc.y, hc.z), (.025, .12 * k, .10 * k), AC, bev=.008)
        for i in range(3):
            y = hc.y + (i - 1) * .038 * k
            if boss: m.cyl((hc.x, y, hc.z - .10 * k), .017 * k, .11 * k, JT, (180, 0, 0), 5, .001, False)
            else: m.box((hc.x - s * .01, y, hc.z - .07 * k), (.06 * k, .032 * k, .05 * k), JT, bev=.008)
        th, cf, ft = H["thigh_" + t], H["calf_" + t], H["foot_" + t]
        m.bone = "thigh_" + t; m.ball(tuple(th), .065 * w, JT)
        seg("thigh_" + t, th, cf, (.10 * w, .11 * w), DK, .02, t0=.08, t1=.95); seg("thigh_" + t, th, cf, (.145 * w, .16 * w), SH, .035, t0=.18, t1=.75, taper=(.85, .85)); seg("thigh_" + t, th, cf, (.05, .17 * w), AC, .008, t0=.3, t1=.55, off=(s * .055 * w, 0, 0))
        m.bone = "calf_" + t; m.cyl(tuple(cf), .06 * w, .12 * w, JT, (0, 90, 0), 12); m.box((cf.x, cf.y - .065 * w, cf.z), (.10 * w, .05, .13), AC, bev=.02)
        seg("calf_" + t, cf, ft, (.085 * w, .09 * w), DK, .015, t0=.05, t1=.98); seg("calf_" + t, cf, ft, (.13 * w, .17 * w), SH, .035, t0=.2, t1=.9, off=(0, .015, 0), taper=(1.1, 1.05))
        m.bone = "foot_" + t
        m.box((ft.x + s * .01, ft.y - .05, .05), (.12 * w, .27 * w, .085), DK, (0, 0, s * 10), .025); m.box((ft.x + s * .02, ft.y - .13, .055), (.13 * w, .11 * w, .09), SH, (0, 0, s * 10), .03); m.box((ft.x, ft.y + .07, .07), (.09 * w, .06, .11), AC, bev=.015)
    m.bone = None
    o = m.build()
    col = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    glow = [i for i, x in enumerate(o.data.materials) if "Glow" in x.name]
    for p in o.data.polygons:
        for li in p.loop_indices: v = 0 if p.material_index in glow else 1; col.data[li].color = (v, v, v, 1)
    o.parent = arm; md = o.modifiers.new("Armature", "ARMATURE"); md.object = arm
    return o


if __name__ == "__main__":
    pv = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    for name, boss in (("SK_Sentinel", False), ("SK_Kerberos", True)):
        arm, body, clips = bc.load("Min"); bpy.data.objects.remove(body)
        for mt in list(bpy.data.materials): bpy.data.materials.remove(mt)
        o = robot(name, arm, boss)
        if pv:
            import toon
            rig = bc.Rig(arm); lib = bc.library(); base = rig.deltas(clips["Guard"][0])
            info = {k: dict(base=v[0], shade=v[1], tex="") for k, v in MATS.items()}
            for c in ("R_Idle", "R_Swing", "R_Smash"):
                mats = [rig.solve(p, base) for p in lib[c]["frames"]]; act = bc.apply_clip(arm, rig, c, mats)
                toon.setup(o, info, "", .45); hit = lib[c]["meta"].get("hit", (.3, .5)); toon.shots(arm, os.path.join(pv, f"{name}_{c}"), [0, int(.6 * 30), int(hit[1] * 30)], 30)
        else:
            bc.export(os.path.join(bc.OUT, name + ".fbx"), [arm, o], False)
        print("OK", name, len(o.data.polygons), "polys")
    if not pv:
        json.dump({k: dict(base=v[0], shade=v[1], ink="#0d0b10", tex="") for k, v in MATS.items()}, open(os.path.join(ROOT, "SourceArt", "robot_materials.json"), "w"), indent=1)
