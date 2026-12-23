# GDD §19.9 · thrown to the floor in an execution: a fall on the back and one on the face for every enemy skeleton, made from the
# Paragon death animations (they keep the feet on the floor and look right on every body of that skeleton). FullBody curve = 1, no
# root motion, UpperBody slot, holds the last frame; section "Go" = the body starts to tip, "Floor" = it lies.
# The Tripo bodies (all real enemies) get the same clips through the IK retargeters.
# Sets GloryFallBackMontage / GloryFallFaceMontage on the enemy data. Run in the editor (PIE stopped); safe to run again.
import unreal

EAL, AML, MS = unreal.EditorAssetLibrary, unreal.AnimationLibrary, unreal.AnimMontageService
AR = unreal.AssetRegistryHelpers.get_asset_registry()
P = "/Game/Paragon%s/Characters/Heroes/%s/Animations/%s"
E = "/Game/Aegis/Characters/Enemies/"
# skeleton: hero, hero mesh, role folder, {side: (animation, Go, Floor)}; measured from the head and pelvis height over time
SOURCES = {
    "Kallari_Skeleton": ("Kallari", "/Game/ParagonKallari/Characters/Heroes/Kallari/Meshes/Kallari", "Rusher",
                         {"Back": (P % ("Kallari", "Kallari", "Death_A"), 0.22, 0.92), "Face": (P % ("Kallari", "Kallari", "Death_B"), 0.70, 1.34)}),
    "Murdock_Skeleton": ("Murdock", "/Game/ParagonMurdock/Characters/Heroes/Murdock/Meshes/Murdock", "GlassCannon",
                         {"Back": (P % ("Murdock", "Murdock", "Death_Fwd"), 0.75, 1.50), "Face": (P % ("Murdock", "Murdock", "Death_Bwd"), 0.55, 1.20)}),
    "Belica_Skeleton": ("Belica", "/Game/ParagonLtBelica/Characters/Heroes/Belica/Meshes/Belica", "Support",
                        {"Back": (P % ("LtBelica", "Belica", "Death_B"), 0.10, 0.75)}),
}
TRIPO, TRIPO_MESH = "SK_Ch1_Fedai_Skeleton", E + "Ch1_Cartel/Fedai/SK_Ch1_Fedai"


def raw_clips():
    """The clips as Paragon made them (Tank, repair drone). Not in the public repository: init_unreal.py calls this on every computer."""
    out = []
    for hero, mesh, role, sides in SOURCES.values():
        for side, (src, go, lies) in sides.items():
            seq = "%s%s/Animations/A_%s_GloryFall_%s" % (E, role, role, side)
            if role != "GlassCannon" and not EAL.does_asset_exist(seq) and EAL.duplicate_asset(src, seq):
                clip(seq); out.append(seq)
    return out


def clip(path):
    seq = unreal.load_asset(path)
    seq.set_editor_property("enable_root_motion", False)
    if "FullBody" not in [str(c) for c in AML.get_animation_curve_names(seq, unreal.RawCurveTrackTypes.RCT_FLOAT)]:
        AML.add_curve(seq, "FullBody", unreal.RawCurveTrackTypes.RCT_FLOAT, False)
        AML.add_float_curve_keys(seq, "FullBody", [0.0, seq.get_play_length()], [1.0, 1.0])
    EAL.save_loaded_asset(seq)


def montage(seq_path, folder, name, go, lies):
    path = "%s/%s" % (folder, name)
    if not EAL.does_asset_exist(path):
        print("CREATED:", MS.create_montage_from_animation(seq_path, folder, name))
    MS.set_slot_name(path, 0, "UpperBody"); MS.set_blend_in(path, 0.06); MS.set_blend_out(path, 0.15)
    mon = unreal.load_asset(path)
    mon.set_editor_property("enable_auto_blend_out", False)
    have = [str(s.section_name) for s in MS.list_sections(path)]
    for n, t in (("Go", go), ("Floor", lies)):
        if n in have:
            MS.set_section_start_time(path, n, t)
        else:
            MS.add_section(path, n, t)
    for a, b in ((have[0] if have else None, "Go"), ("Go", "Floor")):
        if a and a != b:
            MS.set_next_section(path, a, b)
    EAL.save_loaded_asset(mon)
    return mon


def retarget(hero, mesh, seq_path, folder):
    out = "%s/%s_Tripo" % (folder, seq_path.split("/")[-1])
    if not EAL.does_asset_exist(out):
        i = unreal.IKRetargetBatchOperationInputs()
        for k, v in dict(assets_to_retarget=[AR.get_asset_by_object_path(seq_path + "." + seq_path.split("/")[-1])], source_mesh=unreal.load_asset(mesh), target_mesh=unreal.load_asset(TRIPO_MESH),
                         ik_retarget_asset=unreal.load_asset("/Game/Aegis/Characters/Retarget/RTG_%s_To_Tripo" % hero), suffix="_Tripo", target_path=folder, include_referenced_assets=False).items():
            i.set_editor_property(k, v)
        unreal.IKRetargetBatchOperation.run_batch_retarget(i); print("RETARGETED:", out)
    clip(out)
    return out


def run():
    made = {}
    for skel, (hero, mesh, role, sides) in SOURCES.items():
        for side, (src, go, lies) in sides.items():
            folder, name = E + role + "/Animations", "%s_GloryFall_%s" % (role, side)
            seq = folder + "/A_" + name
            if not EAL.does_asset_exist(seq):
                EAL.duplicate_asset(src, seq); print("CREATED:", seq)
            clip(seq)
            made[(skel, "", side)] = montage(seq, folder, "AM_" + name, go, lies)
            tf = E + role + "/Tripo"
            made[(TRIPO, role, side)] = montage(retarget(hero, mesh, seq, tf), tf, "AM_%s_Tripo" % name, go, lies)

    n = 0
    for a in AR.get_assets(unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisEnemyData")], package_paths=["/Game/Aegis"], recursive_paths=True)):
        d = a.get_asset(); stag = d.get_editor_property("stagger_montage")
        if not stag or not stag.get_skeleton():
            continue
        skel, role = stag.get_skeleton().get_name(), ""
        if skel == TRIPO:                                                     # the body language of its role
            role = next((r for r in ("GlassCannon", "Support") if r in stag.get_name()), "Rusher")
        back = made.get((skel, role, "Back"))
        if not back:
            continue
        d.set_editor_property("glory_fall_back_montage", back)
        d.set_editor_property("glory_fall_face_montage", made.get((skel, role, "Face")) or (made[(TRIPO, "Rusher", "Face")] if skel == TRIPO else None))
        EAL.save_loaded_asset(d); n += 1
    print("enemy data updated:", n)


if not globals().get("CLIPS_ONLY"):
    run()
