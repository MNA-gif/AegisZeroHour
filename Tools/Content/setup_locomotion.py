"""GDD §21.7 - walking and running for characters driven by UAegisLocomotionAnim (Emre first): Paragon Murdock's clips retargeted to the Tripo skeleton
(RTG_Murdock_To_Tripo), then every cycle is measured (which part of it each foot stands on the ground and how fast the ground runs under it), so the
code can play it at the speed the character really moves: the feet do not slide. Fills DA_Loco_Rifle. PIE stopped. Run steps with STEPS = ("clips", "data")."""
import math
import unreal
EAL = unreal.EditorAssetLibrary; AR = unreal.AssetRegistryHelpers.get_asset_registry(); ASS = unreal.AnimSequenceService
OUT = "/Game/Aegis/Characters/Shared/Loco"; SRC = "/Game/ParagonMurdock/Characters/Heroes/Murdock/Animations/"; MESH = "/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai"
HERO = "/Game/ParagonMurdock/Characters/Heroes/Murdock/Meshes/Murdock"
CYCLES = {"walk": ("Walk_Fwd", "Walk_Bwd", "Walk_Left", "Walk_Right"), "jog": ("Jog_Fwd", "Jog_Bwd", "Jog_Left", "Jog_Right"), "sprint": ("Sprint", "Sprint_Bwd", "Sprint_Left", "Sprint_Right")}
SINGLE = ("Idle", "Jump_Start", "Jump_Apex", "Jump_Land", "HitReact_Fwd")


def clips():
    names = [n for g in CYCLES.values() for n in g] + list(SINGLE)
    todo = [n for n in names if not EAL.does_asset_exist(OUT + "/" + n + "_Loco")]
    if not todo:
        return print("CLIPS: all there")
    i = unreal.IKRetargetBatchOperationInputs()
    i.set_editor_property("assets_to_retarget", [AR.get_asset_by_object_path(SRC + n + "." + n) for n in todo])
    for k, v in (("source_mesh", unreal.load_asset(HERO)), ("target_mesh", unreal.load_asset(MESH)), ("ik_retarget_asset", unreal.load_asset("/Game/Aegis/Characters/Retarget/RTG_Murdock_To_Tripo")), ("suffix", "_Loco"), ("target_path", OUT), ("include_referenced_assets", False)):
        i.set_editor_property(k, v)
    print("CLIPS:", len(unreal.IKRetargetBatchOperation.run_batch_retarget(i)), "of", len(todo))


def measure(name, ahead, strides=1, scale=1.72):
    """ahead = where the body goes in clip space (clips look along +Y, right = -X). -> ground speed in the world (cm/s), part of the clip where the left foot lands"""
    s = unreal.load_asset(OUT + "/" + name + "_Loco"); n = unreal.AnimationLibrary.get_num_frames(s); T = unreal.AnimationLibrary.get_sequence_length(s); X = unreal.AnimPoseExtensions
    pos = {"l": [], "r": []}
    for f in range(n):
        pose = X.get_anim_pose_at_frame(s, f, unreal.AnimPoseEvaluationOptions())
        for side in "lr":
            v = X.get_bone_pose(pose, "ball_" + side, unreal.AnimPoseSpaces.WORLD).translation; pos[side].append((v.x * ahead[0] + v.y * ahead[1], v.z))
    dt = T / max(1, n - 1); back = []; land = 0.0; m = n - 1
    for side in "lr":
        q = pos[side]; low = min(z for _, z in q)
        for f in range(m):
            if q[f][1] < low + 2.0 and q[f + 1][1] < low + 2.0 and q[f + 1][0] < q[f][0]:
                back.append((q[f][0] - q[f + 1][0]) / dt)
        if side == "l":      # comes down: the first low frame after the foot was in the air
            down = [z < low + 2.6 for _, z in q]
            land = next((f / m for f in range(m) if down[f] and not down[(f - 1) % m] and not down[(f - 2) % m]), 0.0)
    back.sort(); mid = back[len(back) // 3:] or [0.0]
    return sum(mid) / len(mid) * scale, (land * strides % 1.0) / strides, T


def V(a): return unreal.Vector(float(a[0]), float(a[1]), float(a[2]))


def key(t, space="WEAPON", hand=(0, 0, 0), fingers=(1, 0, 0), palm=(0, 1, 0), curl=1.0, gun=(0, 0, 0), turn=(0, 0, 0), kneel=0.0, drop=0.0, torso=(0, 0, 0), head=(0, 0)):
    """turn = pitch, yaw, roll of the weapon; torso = bend, turn right, lean right; head = down, right"""
    k = unreal.AegisBodyKey()
    for n, v in (("time", t), ("space", getattr(unreal.AegisBodySpace, space)), ("hand", V(hand)), ("fingers", V(fingers)), ("palm", V(palm)), ("curl", curl), ("gun", V(gun)), ("gun_turn", unreal.Rotator(pitch=turn[0], yaw=turn[1], roll=turn[2])),
                 ("kneel", kneel), ("drop", drop), ("torso", V(torso)), ("head", unreal.Vector2D(head[0], head[1]))):
        k.set_editor_property(n, v)
    return k


def body_move(keys, blend_in=.12, blend_out=.25, loop=None):
    m = unreal.AegisBodyMove(); m.set_editor_property("keys", keys); m.set_editor_property("blend_in", blend_in); m.set_editor_property("blend_out", blend_out)
    if loop: m.set_editor_property("loop_start", loop[0]); m.set_editor_property("loop_end", loop[1])
    return m


def moves():
    IN, DOWN, UP = (0, 1, 0), (0, 0, -1), (0, 0, 1); T1 = (12, 14, -24); G1 = (-5, 0, 3); out = {}
    # old magazine out, a new one from the hip, seated with a slap, charging handle
    out["Reload"] = body_move([key(0), key(.22, "CHEST", (33, -3, -10), (.7, .6, .3), (0, .5, 1), gun=G1, turn=T1, head=(12, 4)), key(.34, "CHEST", (30, -6, -22), (.7, .6, .2), (0, .5, 1), gun=G1, turn=(16, 14, -28), head=(14, 4)),
        key(.62, "CHEST", (12, -22, -36), (.2, .1, -1), IN, .7, gun=G1, turn=T1, torso=(5, -7, 0), head=(16, -8)), key(.84, "CHEST", (11, -23, -39), (.2, .1, -1), IN, 1.2, gun=G1, turn=T1, torso=(6, -8, 0), head=(17, -10)),
        key(1.2, "CHEST", (30, -6, -24), (.7, .6, .3), (0, .5, 1), 1.2, gun=G1, turn=(15, 14, -26), head=(13, 4)), key(1.36, "CHEST", (33, -3, -11), (.7, .6, .3), (0, .5, 1), 1.2, gun=(-5, 0, 6), turn=(18, 13, -22), head=(11, 4)),
        key(1.58, "CHEST", (28, -9, 3), (.8, .8, .1), (-.3, .2, -1), .8, gun=(-3, 0, 4), turn=(8, 8, -8), head=(8, 3)), key(1.76, "CHEST", (17, -10, 4), (.8, .8, .1), (-.3, .2, -1), 1.2, gun=(-5, 0, 4), turn=(9, 8, -6), head=(6, 3)), key(2.2)])
    # a pack for the player: swings back, throws, follows through
    out["Throw"] = body_move([key(0, "CHEST", (22, -16, -6), (1, .1, .2), UP, .9), key(.17, "CHEST", (-10, -36, 10), (-.2, -.5, .9), (1, .2, .1), .9, gun=(-4, 4, -6), turn=(-14, 0, 0), torso=(-5, -26, 0)),
        key(.35, "CHEST", (46, -12, 22), (.8, .2, .6), (.5, .2, -.8), .3, gun=(-6, 5, -8), turn=(-18, 0, 0), torso=(12, 16, 0)), key(.55, "CHEST", (44, 2, -8), (1, .3, -.5), DOWN, .3, gun=(-6, 5, -8), turn=(-16, 0, 0), torso=(14, 18, 0)), key(.95)], .06)
    # GDD 21.7: the charge is armed, lifted over the head, slammed on the floor next to the player
    LOW = dict(gun=(-10, 10, -14), turn=(-34, 10, 0))
    out["Emp"] = body_move([key(0, "CHEST", (22, -18, -10), (1, .2, 0), UP, .9), key(.24, "CHEST", (34, -8, 6), (1, .3, .2), UP, .9, kneel=.1, head=(12, 0), **LOW), key(.44, "CHEST", (30, -14, 18), (.7, .2, .7), (.2, .3, .9), 1.0, kneel=.25, torso=(-3, -8, 0), head=(4, -4), **LOW),
        key(.72, "CHEST", (0, -24, 50), (-.5, .1, .9), (.9, .2, .4), 1.1, kneel=.55, torso=(-15, -16, 0), head=(-2, 6), **LOW), key(.80, "CHEST", (-1, -24, 51), (-.5, .1, .9), (.9, .2, .4), 1.1, kneel=.62, torso=(-16, -16, 0), head=(2, 6), **LOW),
        key(.95, "FLOOR", (62, -14, 17), (1, .2, -.25), DOWN, .9, kneel=1, torso=(46, 6, 0), head=(-14, 0), **LOW), key(1.12, "FLOOR", (62, -14, 17), (1, .2, -.25), DOWN, .7, kneel=1, torso=(47, 6, 0), head=(-20, 0), **LOW),
        key(1.45, "CHEST", (34, -14, -8), (1, .1, .2), IN, .4, kneel=1, torso=(18, 0, 0), head=(-6, 0), **LOW)], .07, .2)
    # GDD 21.7: on the knee, the hand held out, taken, a breath, then up with his whole weight
    H = dict(gun=(-12, 12, -16), turn=(-42, 14, 0)); O = (0, 0, 0)
    out["Help"] = body_move([key(0, "CHEST", (32, -14, -8), (1, .1, .2), IN, .4, kneel=.6, torso=(14, 0, 0), **H), key(.36, "CHEST", (30, -14, -4), (1, .1, .2), IN, .35, kneel=1, torso=(18, -4, 0), **H), key(.74, "TARGET", (-9, -3, 3), O, (.1, 1, -.1), .2, kneel=1, torso=(30, 8, 0), head=(-4, 0), **H),
        key(.95, "TARGET", (0, 0, 0), O, (.1, 1, -.1), 1.3, kneel=1, torso=(29, 9, 0), head=(-4, 0), **H), key(1.18, "TARGET", (0, 0, 0), O, (.1, 1, -.1), 1.35, kneel=1, torso=(29, 9, 0), head=(-6, 0), **H), key(1.55, "TARGET", (0, 0, 0), O, (.1, 1, -.1), 1.35, kneel=.72, torso=(16, 2, 0), head=(-4, 0), **H),
        key(1.95, "TARGET", (0, 0, 0), O, (.1, 1, -.1), 1.35, kneel=.08, drop=8, torso=(-7, -8, 0), head=(4, 0), **H), key(2.2, "TARGET", (-3, -2, 0), O, (.1, 1, -.1), .4, torso=(-2, -2, 0), gun=(-8, 8, -10), turn=(-28, 8, 0)), key(2.5)], .12, .25)
    # terminal: the fingers wander over the keys
    TY = dict(gun=(-10, 9, -12), turn=(-32, 14, 0)); f = (1, .15, -.3)
    out["Type"] = body_move([key(0, **TY)] + [key(.35 + .16 * i, "TARGET", (x, y, z), f, DOWN, c, torso=(11, 3, 0), head=(12, 0), **TY) for i, (x, y, z, c) in enumerate([(0, -6, 3, .8), (1, -8, 1, 1.0), (0, -4, 3, .7), (2, -3, 1, 1.05), (0, -7, 3, .8), (1, -10, 1, 1.0), (-1, -5, 4, .7), (1, -2, 1, 1.05), (0, -6, 3, .8)])] + [key(2.1, **TY)], .2, .3, (.35, 1.63))
    # "over there"
    out["Point"] = body_move([key(0), key(.24, "TARGET", O, O, (0, .3, -1), .15, torso=(4, -4, 0), gun=(-4, 2, -4)), key(.36, "TARGET", (4, 0, 1), O, (0, .3, -1), .15, torso=(6, -5, 0), gun=(-4, 2, -4)), key(.85, "TARGET", O, O, (0, .3, -1), .2, torso=(5, -4, 0), gun=(-4, 2, -4)), key(1.2)], .12, .25)
    return out


def data():
    p = "/Game/Aegis/Data/DA_Loco_Rifle"
    if not EAL.does_asset_exist(p):
        f = unreal.DataAssetFactory(); f.set_editor_property("data_asset_class", unreal.AegisLocomotionSet); unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_Loco_Rifle", "/Game/Aegis/Data", unreal.AegisLocomotionSet, f)
    d = unreal.load_asset(p); S = d.set_editor_property; L = lambda n: unreal.load_asset(OUT + "/" + n + "_Loco")
    S("idle", L("Idle")); S("air", L("Jump_Apex"))
    for g, names in CYCLES.items():
        gait = unreal.AegisLocoGait(); st = 2 if g == "sprint" else 1
        for n, slot, ahead in zip(names, ("forward", "backward", "left", "right"), ((0, 1), (0, -1), (1, 0), (-1, 0))):
            speed, land, T = measure(n, ahead, st); c = unreal.AegisLocoClip(); c.set_editor_property("anim", L(n)); c.set_editor_property("speed", speed); c.set_editor_property("land", land); c.set_editor_property("strides", st); gait.set_editor_property(slot, c)
            print("CYCLE %-14s %4.0f cm/s, lands at %.2f of %.2f s" % (n, speed, land, T))
        S(g, gait)
    for n, at, rot in (("ready", (39, 5, -7), (-24, -34, 0)), ("run", (38, 3, -3), (22, -42, 10)), ("aim", (43, 6, 15), (0, 0, 0))):
        c = unreal.AegisCarry(); c.set_editor_property("location", V(at)); c.set_editor_property("rotation", unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2])); S(n, c)
    S("moves", moves()); print("SET", EAL.save_loaded_asset(d, False), list(d.get_editor_property("moves").keys()))
    for a in EAL.list_assets(OUT): EAL.save_asset(a, True)


def emre():
    """his body, weapon and EMP in DA_CompanionTuning, BP_Emre on the new animation (its mesh turned like every other body with these clips)"""
    ns = {"HS_ONLY": False, "unreal": unreal}; root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); exec(open(root + "Tools/Content/setup_hard_surface.py", encoding="utf-8").read(), ns)
    t = unreal.load_asset("/Game/Aegis/Data/DA_CompanionTuning"); D = "/Game/Aegis/Characters/Companions/Emre/Emp"
    m = ns["hs_set"](D, "Emp", unreal.load_asset(ns["HS"] + "/M_HardSurface"), {"Glow": ((.1, .55, 1), 0, .4, (.1, .55, 1), 14)}, skip=("Mark",)); emp = ns["mesh"](D, "SM_Emre_Emp", root + "Saved/Models/Props/SM_Emre_Emp.fbx", m)
    A = "/Game/Aegis/Audio/SFX/"; snd = lambda *n: next((unreal.load_asset(A + x) for x in n if EAL.does_asset_exist(A + x)), None)
    for k, v in (("locomotion", unreal.load_asset("/Game/Aegis/Data/DA_Loco_Rifle")), ("gun_data", unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_Wraith")), ("emp_mesh", emp), ("emp_material", None), ("emp_scale", 1.0),
                 ("shot_sound", (unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_Wraith").get_editor_property("fire_sounds") or [None])[0] or t.get_editor_property("shot_sound")),
                 ("emp_arm_sound", snd("SFX_Slam_Hydraulic")), ("hand_clasp_sound", snd("SFX_Gore_Grab"))):
        t.set_editor_property(k, v)
    print("TUNING", EAL.save_loaded_asset(t, False))
    g = {}; exec(open(root + "Tools/Content/fp_glory_moves.py", encoding="utf-8").read(), g); cam, pk = g["cam"], g["pk"]; F, P = (.75, .35, .5), (.25, 1, .1)
    r = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
    r.set_editor_property("help_up_move", g["move"]("HelpUp", "head", 0, 0, weapon=[pk(0, hide=1), pk(2.2, hide=1), pk(2.5)], duration=2.5,
        left=[cam("l", 0, (26, -26, -52), F, P, .5), cam("l", .55, (30, -24, -40), F, P, .5), cam("l", .80, (43, -11, -19), F, P, .25), cam("l", .95, (46, -7, -15), F, P, 1.5), cam("l", 1.18, (45, -7, -16), F, P, 1.6), cam("l", 1.5, (41, -8, -13), F, P, 1.6), cam("l", 1.95, (44, -8, -17), F, P, 1.6), cam("l", 2.15, (38, -13, -26), F, P, .5), cam("l", 2.5, (24, -26, -54), F, P, .6)],
        camera=[pk(0), pk(.95), pk(1.02, (1.5, 0, 0), (-1.5, 0, 2)), pk(1.3, (-1, 0, 0), (1, 0, -2)), pk(1.75, (2, 0, 1), (-3, 0, 1.5)), pk(2.2)]))
    print("HELP", EAL.save_loaded_asset(r, False))
    import vibeue
    ot = lambda props, inst: vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties", inst)
    bp = unreal.load_asset("/Game/Aegis/Characters/Companions/Emre/BP_Emre"); cdo = unreal.get_default_object(bp.generated_class()); me = cdo.get_editor_property("mesh")
    me.set_editor_property("relative_rotation", unreal.Rotator(pitch=0, yaw=-90, roll=0)); me.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT); me.set_editor_property("anim_class", unreal.AegisLocomotionAnim.static_class())
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); print("BP", EAL.save_loaded_asset(bp, False), me.get_editor_property("anim_class"), me.get_editor_property("relative_rotation"))


for step in globals().get("STEPS", ("clips", "data", "emre")):
    globals()[step]()
