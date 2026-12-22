"""Malik's detailed head (MetaHuman) for the fight and the death scene. Run in the editor.
1. Mouth animations from his three recordings (MetaHuman audio-driven performance): A_Malik_Face_01..03
2. BP_Malik_Head: face + hair, beard, mustache, eyebrows of MHC_Malik (built with the MetaHuman editor subsystem, OPTIMIZED / HIGH)
3. DA_Enemy_Malik: headless body + the head on the head bone; DA_Boss_Malik: one face animation per line
By hand, not in this script: SK_Boss_Malik_Headless (head and painted beard triangles deleted) and, in ABP_Malik_Face_PostProcess, the two
Transform Bone nodes before the output (spine_01 scaled to 0.01 at the throat, neck_01 put back) that fold the MetaHuman chest away.
MALIK_HEAD_STEPS = "face", "bp", "data" (default: all; data needs setup_boss_death.py first). Needs the MetaHuman plugins only for step 1."""
import unreal

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = "/Game/Aegis/Characters/Bosses/Malik"
MH = ROOT + "/MetaHuman"
BUILT = MH + "/Built/MHC_Malik"
FACE = MH + "/Face"
BP = MH + "/BP_Malik_Head"
POST = MH + "/ABP_Malik_Face_PostProcess"
SKELETON = "/Game/Aegis/Characters/MetaHumanCommon/Face/Face_Archetype_Skeleton"
M = unreal.AudioDrivenAnimationMood if hasattr(unreal, "AudioDrivenAnimationMood") else None
MOODS = [("ANGER", 0.7), ("FEAR", 0.7), ("FEAR", 1.0)]     # curses / excuses / begs
# The skull of the old head (top z 100, brow x 9.66, body space) and of the MetaHuman (178.2 / 13.4) meet; 1.05 = real size x 1.05 on the 1.8 body.
SCALE = 1.05 / 1.8


def make_faces():
    for i, (mood, strength) in enumerate(MOODS, 1):
        name = "MHP_Malik_0%d" % i      # working asset, not saved
        p = unreal.load_asset(FACE + "/" + name) if EAL.does_asset_exist(FACE + "/" + name) else AT.create_asset(name, FACE, unreal.MetaHumanPerformance, unreal.MetaHumanPerformanceFactoryNew())
        p.set_editor_property("input_type", unreal.DataInputType.AUDIO)
        p.set_editor_property("audio", unreal.load_asset("/Game/Aegis/Audio/VO/Malik/VO_Malik_0%d" % i))
        o = unreal.AudioDrivenAnimationSolveOverrides(); o.mood = getattr(M, mood); o.mood_intensity = strength
        p.set_editor_property("audio_driven_animation_solve_overrides", o)
        p.set_editor_property("head_movement_mode", unreal.PerformanceHeadMovementMode.DISABLED)
        p.set_blocking_processing(True)
        print("processed", i, p.start_pipeline(), p.get_number_of_processed_frames())
        s = unreal.MetaHumanPerformanceExportAnimationSettings()
        s.show_export_dialog = False
        s.package_path = FACE; s.asset_name = "A_Malik_Face_0%d" % i
        s.target_skeleton_or_skeletal_mesh = unreal.load_asset(SKELETON)
        s.enable_head_movement = False
        s.auto_save_anim_sequence = False
        s.export_range = unreal.PerformanceExportRange.WHOLE_SEQUENCE
        a = unreal.MetaHumanPerformanceExportUtils.export_animation_sequence(p, s)
        print("CREATED:", a.get_path_name(), a.get_play_length(), EAL.save_loaded_asset(a))


def fix_post_process():
    """The MetaHuman face copies the pose of the skeletal mesh it hangs on (Malik's body: the face slid down to his hips). Own copy without that."""
    if not EAL.does_asset_exist(POST): print("CREATED:", EAL.duplicate_asset("/Game/Aegis/Characters/MetaHumanCommon/Face/ABP_Face_PostProcess", POST))
    abp = unreal.load_asset(POST)
    for o in unreal.ObjectIterator(unreal.AnimGraphNode_CopyPoseFromMesh):
        if o.get_outermost() == abp.get_outermost():
            n = o.get_editor_property("node"); n.set_editor_property("use_attached_parent", False); o.set_editor_property("node", n)
    unreal.BlueprintEditorLibrary.compile_blueprint(abp); EAL.save_loaded_asset(abp)
    sk = unreal.load_asset(BUILT + "/Face/SKM_MHC_Malik_FaceMesh")
    sk.set_editor_property("post_process_anim_blueprint", abp.generated_class())
    print("MODIFIED:", sk.get_name(), EAL.save_loaded_asset(sk))


def groom_materials():
    """Grey hair: the built instances on the hair, beard, mustache and eyebrows (the grooms themselves carry the brown defaults)."""
    ME = unreal.MaterialEditingLibrary
    mis = {a.split(".")[-1]: unreal.load_asset(a) for a in EAL.list_assets(BUILT + "/Grooms", False) if "/MI_WI_" in a}
    for k, x in mis.items():
        w = 0.8 if "Beard" in k or "Hair_S" in k else 0.55 if "Mustache" in k else 0.4
        have = [str(n) for n in ME.get_scalar_parameter_names(x)]
        for n, v in (("WhiteAmount", w), ("hairMelanin", 0.45), ("hairRedness", 0.12)):
            if n in have: ME.set_material_instance_scalar_parameter_value(x, n, v)
        ME.update_material_instance(x); EAL.save_loaded_asset(x)
    bp = unreal.load_asset(BP)
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        g = lib.get_object(lib.get_data(h))
        if not isinstance(g, unreal.GroomComponent): continue
        g.set_editor_property("override_materials", [])
        name = g.get_editor_property("groom_asset").get_name()
        out = []
        for m in g.get_materials():
            suffix = m.get_name()[2:]      # MI_Facial_Hair -> _Facial_Hair
            out += [v for k, v in mis.items() if name in k and k.endswith(suffix) and (suffix != "_Hair" or not k.endswith("_Facial_Hair"))][:1]
        if len(out) != len(g.get_materials()): raise RuntimeError("groom materials of " + name)
        g.set_editor_property("override_materials", out)
        print(name, [x.get_name() for x in out])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    print("MODIFIED:", BP, EAL.save_loaded_asset(bp))


def make_bp():
    if EAL.does_asset_exist(BP):
        print("exists:", BP); return
    f = unreal.BlueprintFactory(); f.set_editor_property("ParentClass", unreal.Actor)
    bp = AT.create_asset("BP_Malik_Head", MH, unreal.Blueprint, f)
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    root = sub.k2_gather_subobject_data_for_blueprint(bp)[0]

    def add(parent, cls, name):
        h, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=bp))
        sub.rename_subobject(h, unreal.Text(name))
        return h, lib.get_object(lib.get_data(h))
    fh, face = add(root, unreal.SkeletalMeshComponent, "Face")
    face.set_skeletal_mesh_asset(unreal.load_asset(BUILT + "/Face/SKM_MHC_Malik_FaceMesh"))
    face.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    face.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    face.set_editor_property("bounds_scale", 1.5)
    for name, asset in (("Hair", "Hair_S_BaldingStubble"), ("Eyebrows", "Eyebrows_M_Unruly"), ("Beard", "Beard_S_Full"), ("Mustache", "Mustache_S_Full")):
        _, g = add(fh, unreal.GroomComponent, name)
        g.set_editor_property("groom_asset", unreal.load_asset(BUILT + "/Grooms/" + asset))
        g.set_editor_property("binding_asset", unreal.load_asset(BUILT + "/Grooms/" + asset + "_Binding"))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    print("CREATED:", BP, EAL.save_loaded_asset(bp))


def head_transform():
    m = unreal.DynamicMesh()
    unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(unreal.load_asset(ROOT + "/SK_Boss_Malik_Headless"), m, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    bones = [q for q in unreal.GeometryScript_BoneWeights.get_all_bones_info(m) if isinstance(q, (unreal.Array, list))][0]
    head = [b for b in bones if str(b.name) == "head"][0].world_transform
    face = unreal.Transform(location=unreal.Vector(9.66 - 13.44 * SCALE, -0.18, 100 - 178.24 * SCALE), rotation=unreal.Rotator(yaw=-90), scale=unreal.Vector(SCALE, SCALE, SCALE))
    return unreal.MathLibrary.make_relative_transform(face, head)


def set_data():
    en = unreal.load_asset(ROOT + "/DA_Enemy_Malik")
    en.set_editor_property("character_mesh", unreal.load_asset(ROOT + "/SK_Boss_Malik_Headless"))
    en.set_editor_property("head_actor_class", EAL.load_blueprint_class(BP))
    en.set_editor_property("head_actor_transform", head_transform())
    print("MODIFIED: DA_Enemy_Malik", EAL.save_loaded_asset(en))
    da = unreal.load_asset(ROOT + "/DA_Boss_Malik")
    lines = list(da.get_editor_property("death_lines"))
    for i, l in enumerate(lines, 1): l.set_editor_property("face_anim", unreal.load_asset(FACE + "/A_Malik_Face_0%d" % i))
    da.set_editor_property("death_lines", lines)
    print("MODIFIED: DA_Boss_Malik", [str(l.face_anim.get_name()) for l in da.get_editor_property("death_lines")], EAL.save_loaded_asset(da))


STEPS = globals().get("MALIK_HEAD_STEPS") or ("face", "bp", "data")
if "face" in STEPS: make_faces()
if "bp" in STEPS: make_bp(); fix_post_process(); groom_materials()
if "data" in STEPS: set_data()
