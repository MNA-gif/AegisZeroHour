import unreal
# GDD §5 / §11 enemies on the Tripo cast (Emrecan 14.12.2026 import, docs/art/ART_PIPELINE.md step "IK retarget").
# Nebil 14.12.2026. Re-runnable. Run in the editor: exec(open(r".../Tools/Content/setup_tripo_enemies.py").read())
#  0. Tripo FBX exports scale the root bone x100 (metre units): bodies of a physics asset on such bones are 100x too
#     big and the auto ragdoll fit fails. Each Tripo mesh gets root scale 1 with the same bone world positions
#     (unreal.SkeletonModifier), then its skeleton asset takes the new reference pose (UAegisSkeletonTools).
#     The imported meshes came without a material in slot 0 (grey models); each gets the MI_* of its own folder.
#  1. IK rigs IK_Tripo / IK_Kallari / IK_Murdock / IK_Belica and RTG_<Hero>_To_Tripo retargeters (auto chains + align).
#  2. ABP_Enemy_<Arch> + its montages retargeted to the Tripo skeleton (<Arch>/Tripo/*_Tripo). Skipped if already there.
#  3. All 31 Tripo skeletons share one bone set: SK_Ch1_Fedai_Skeleton is the master, the others list it as compatible,
#     so the three ABPs run on every Tripo character.
#  4. PA_Ragdoll_Tripo from Tools/Content/build_ragdolls.py rules.
#     The retarget pose turns the Tripo pelvis so it faces the Paragon hero (Paragon +Y, Tripo +X) before the bones are
#     aligned (align_retarget_pose). Aligning with the two facing 90 degrees apart twisted every arm and leg (fixed 20.12.2026).
#  5. Every EnemyData in MAP gets its Tripo mesh, the Tripo ABP / montages, MeshYaw -90 (the retargeted clips face +Y,
#     like Paragon), MeshScale 1.8
#     (Tripo exports are 100 cm tall), MeshOffset -90 (feet at the capsule bottom), the Tripo ragdoll.
# Not in MAP (no Tripo model): DA_Enemy_Tank (test enemy), DA_Enemy_NanoRepairDrone (the drone is a static mesh).

ROOT = "/Game/Aegis/Characters"
RET = ROOT + "/Retarget"
MASTER_MESH = ROOT + "/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai"
MASTER_SKEL = MASTER_MESH + "_Skeleton"
HEROES = {"Kallari": "/Game/ParagonKallari/Characters/Heroes/Kallari/Meshes/Kallari",
          "Murdock": "/Game/ParagonMurdock/Characters/Heroes/Murdock/Meshes/Murdock",
          "Belica": "/Game/ParagonLtBelica/Characters/Heroes/Belica/Meshes/Belica"}
ARCH_HERO = {"Rusher": "Kallari", "GlassCannon": "Murdock", "Support": "Belica"}
MESH_SCALE = 1.8
MESH_YAW = -90.0     # the retargeted clips face +Y (Paragon facing), see align_retarget_pose
BODY_RADIUS = 22.0   # torso hit cylinder (cm): the Tripo arms sit close to the chest, 35 swallowed every arm shot
E = ROOT + "/Enemies/"
B = ROOT + "/Bosses/"
# EnemyData asset name -> (Tripo mesh, archetype whose animations it uses)
MAP = {
    "DA_Enemy_Rusher": (E + "Ch1_Cartel/Fedai/SK_Ch1_Fedai", "Rusher"),
    "DA_Enemy_Elite": (E + "Ch1_Cartel/ChainFedai/SK_Ch1_ChainFedai", "Rusher"),
    "DA_Enemy_Support": (E + "Ch1_Cartel/Technician/SK_Ch1_Technician", "Support"),
    "DA_Enemy_GlassCannon": (E + "Ch1_Cartel/Lookout/SK_Ch1_Lookout", "GlassCannon"),
    "DA_Enemy_Malik": (B + "Malik/SK_Boss_Malik", "Rusher"),
    "DA_Enemy_Frost": (B + "Frost/SK_Boss_Frost", "Rusher"),
    "DA_Enemy_Haddad": (B + "Haddad/SK_Boss_Haddad", "Rusher"),
    "DA_Enemy_Kastor": (B + "Kastor/SK_Boss_Kastor", "Rusher"),
    "DA_Enemy_Polluks": (B + "Polluks/SK_Boss_Polluks", "GlassCannon"),
    "DA_Enemy_Sterling": (B + "Sterling/SK_Boss_Sterling", "Rusher"),
    "DA_Enemy_Vural": (B + "Vural/SK_Boss_Vural", "Rusher"),
    "DA_Enemy_CryoJuggernaut": (E + "Ch2_Arctic/CryoJuggernaut/SK_Ch2_CryoJuggernaut", "Rusher"),
    "DA_Enemy_IceBreaker": (E + "Ch2_Arctic/IceBreaker/SK_Ch2_IceBreaker", "Rusher"),
    "DA_Enemy_RailSniper": (E + "Ch2_Arctic/RailSniper/SK_Ch2_RailSniper", "GlassCannon"),
    "DA_Enemy_ThermalMedic": (E + "Ch2_Arctic/ThermalMedic/SK_Ch2_ThermalMedic", "Support"),
    "DA_Enemy_PlasmaMortar": (E + "Ch3_Hazmat/PlasmaMortar/SK_Ch3_PlasmaMortar", "GlassCannon"),
    "DA_Enemy_SandClaw": (E + "Ch3_Hazmat/SandClaw/SK_Ch3_SandClaw", "Rusher"),
    "DA_Enemy_SandHunter": (E + "Ch3_Hazmat/SandHunter/SK_Ch3_SandHunter", "Rusher"),
    "DA_Enemy_TechnoPriest": (E + "Ch3_Hazmat/TechnoPriest/SK_Ch3_TechnoPriest", "Support"),
    "DA_Enemy_AdrenalineMutant": (E + "Ch4_BioOps/AdrenalineMutant/SK_Ch4_AdrenalineMutant", "Rusher"),
    "DA_Enemy_ArcBomber": (E + "Ch4_BioOps/ArcBomber/SK_Ch4_ArcBomber", "GlassCannon"),
    "DA_Enemy_FaultyPrototype": (E + "Ch4_BioOps/FaultyPrototype/SK_Ch4_FaultyPrototype", "Rusher"),
    "DA_Enemy_AngelRelay": (E + "Ch5_Elite/AngelRelay/SK_Ch5_AngelRelay", "Support"),
    "DA_Enemy_GoldenLegionnaire": (E + "Ch5_Elite/GoldenLegionnaire/SK_Ch5_GoldenLegionnaire", "Rusher"),
    "DA_Enemy_SeraphimKnight": (E + "Ch5_Elite/SeraphimKnight/SK_Ch5_SeraphimKnight", "Rusher"),
    "DA_Enemy_SolarGunner": (E + "Ch5_Elite/SunLanceGunner/SK_Ch5_SunLanceGunner", "GlassCannon"),
}
MONTAGES = ["telegraph_montage", "strike_montage", "stagger_montage", "death_montage", "glory_hit_front_montage",
            "glory_hit_back_montage"]

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
AR = unreal.AssetRegistryHelpers.get_asset_registry()
ST = unreal.RetargetSourceOrTarget


def fix_root_scale():
    n = 0
    for a in AR.get_assets_by_path(ROOT, True):
        if str(a.asset_class_path.asset_name) != "SkeletalMesh" or "/Retarget" in str(a.package_name):
            continue
        m = a.get_asset()
        sm = unreal.SkeletonModifier()
        sm.set_skeletal_mesh(m)
        names = [str(x) for x in sm.get_all_bone_names()]
        if "root" not in names or abs(sm.get_bone_transform("root", True).scale3d.x - 1.0) < 0.01:
            continue
        unit = lambda t: unreal.Transform(t.translation, t.rotation.rotator(), unreal.Vector(1, 1, 1))
        glob = {b: unit(sm.get_bone_transform(b, True)) for b in names}
        sm.set_bone_transform("root", unit(sm.get_bone_transform("root", False)), False)
        for b in names:
            if b != "root":
                sm.set_bone_transform(b, unreal.MathLibrary.make_relative_transform(glob[b], glob[str(sm.get_parent_name(b))]), False)
        sm.commit_skeleton_to_skeletal_mesh()
        unreal.AegisSkeletonTools.update_skeleton_ref_pose_from_mesh(m)
        EAL.save_loaded_asset(m, False)
        EAL.save_loaded_asset(m.skeleton, False)
        n += 1
    print("ROOT SCALE FIXED:", n, "meshes")


def fix_master_material():
    """M_TripoPBR's Normal / Metallic / Roughness samplers had the sRGB DefaultTexture as default: the material
    failed to compile and every MI_* rendered with the engine default material (grey)."""
    MEL = unreal.MaterialEditingLibrary
    m = unreal.load_asset("/Game/Aegis/Materials/Tripo/M_TripoPBR")
    P = unreal.MaterialProperty
    want = {P.MP_NORMAL: "/Engine/EngineMaterials/DefaultNormal",
            P.MP_METALLIC: "/Engine/EngineMaterials/T_Default_Material_Grid_M",
            P.MP_ROUGHNESS: "/Engine/EngineMaterials/T_Default_Material_Grid_M"}
    changed = False
    for prop, path in want.items():
        node = MEL.get_material_property_input_node(m, prop)
        if node and node.get_editor_property("texture").get_path_name().split(".")[0] != path:
            node.set_editor_property("texture", unreal.load_asset(path))
            changed = True
    if changed:
        MEL.recompile_material(m)
        EAL.save_loaded_asset(m, False)
        print("MODIFIED: M_TripoPBR default textures")


def assign_materials():
    fix_master_material()
    n = 0
    for a in AR.get_assets_by_path(ROOT, True):
        if str(a.asset_class_path.asset_name) != "SkeletalMesh" or "/Retarget" in str(a.package_name):
            continue
        m = a.get_asset()
        mis = [x for x in AR.get_assets_by_path(str(a.package_path), False) if str(x.asset_class_path.asset_name) == "MaterialInstanceConstant"]
        if not mis:
            print("  NO MI next to", a.package_name)
            continue
        # MI_<Group>_<Name> belongs to SK_<Group>_<Name> (two meshes can share a folder: Haddad + DrillColossus)
        want = str(a.asset_name).replace("SK_", "MI_", 1)
        mi = next((x for x in mis if str(x.asset_name) == want), mis[0] if len(mis) == 1 else None)
        if mi is None:
            print("  NO MATCHING MI for", a.package_name, [str(x.asset_name) for x in mis])
            continue
        slots = m.get_editor_property("materials")   # copies: build a new list (editing the copies changes nothing)
        if all(sl.get_editor_property("material_interface") for sl in slots):
            continue
        new = [unreal.SkeletalMaterial(material_interface=sl.get_editor_property("material_interface") or mi.get_asset(),
                                       material_slot_name=sl.get_editor_property("material_slot_name")) for sl in slots]
        m.modify()
        m.set_editor_property("materials", new)
        if True:
            EAL.save_loaded_asset(m, False)
            n += 1
    print("MATERIALS ASSIGNED:", n, "meshes")


def ik_rig(name, mesh):
    p = RET + "/" + name
    r = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name, RET, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(r)
    c.set_skeletal_mesh(unreal.load_asset(mesh))
    c.apply_auto_generated_retarget_definition()
    c.apply_auto_fbik()
    EAL.save_loaded_asset(r, False)
    print("IK RIG:", p, len(c.get_retarget_chains()), "chains")
    return r


def ref_bones(mesh_path):
    """Reference pose of a mesh: bone name -> component-space transform."""
    sm = unreal.SkeletonModifier()
    sm.set_skeletal_mesh(unreal.load_asset(mesh_path))
    return lambda b: sm.get_bone_transform(b, True)


def facing_yaw(bone):
    """Yaw (degrees) the body faces in the reference pose: right (thigh_l -> thigh_r) x up."""
    r = bone("thigh_r").translation - bone("thigh_l").translation
    f = unreal.MathLibrary.cross_vector_vector(unreal.Vector(r.x, r.y, 0.0), unreal.Vector(0, 0, 1))
    return unreal.MathLibrary.radians_to_degrees(unreal.MathLibrary.atan2(f.y, f.x))


def align_retarget_pose(c, src_mesh, tgt_mesh):
    """Retarget pose with both skeletons facing the same way, then the target bones aligned to the source.
    The FK chains copy world-space rotation deltas and auto align matches world-space bone directions, so a 90 degree
    facing difference (Paragon +Y, Tripo +X) put the arms and legs 50-105 degrees off the source clip. The target pelvis
    is turned by the facing difference (snapped to 90 degrees); root and pelvis are not aligned, so the turn stays.
    The Run IK Rig op is off: its hand goals pulled the arms 12-26 degrees away from the clip."""
    src, tgt = ref_bones(src_mesh), ref_bones(tgt_mesh)
    turn = round((facing_yaw(src) - facing_yaw(tgt)) / 90.0) * 90.0
    pelvis = tgt("pelvis").rotation
    world_turn = unreal.Rotator(0, 0, turn).quaternion()
    c.reset_retarget_pose(c.get_current_retarget_pose_name(ST.SOURCE), [], ST.SOURCE)
    c.reset_retarget_pose(c.get_current_retarget_pose_name(ST.TARGET), [], ST.TARGET)
    c.set_rotation_offset_for_retarget_pose_bone("pelvis", pelvis.inversed() * world_turn * pelvis, ST.TARGET)
    sm = unreal.SkeletonModifier()
    sm.set_skeletal_mesh(unreal.load_asset(tgt_mesh))
    bones = [str(b) for b in sm.get_all_bone_names() if str(b) not in ("root", "pelvis")]
    c.auto_align_bones(bones, unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN, ST.TARGET)
    for i in range(c.get_num_retarget_ops()):
        if str(c.get_op_name(i)) == "Run IK Rig":
            c.set_retarget_op_enabled(i, False)
    return turn


def retargeter(hero, src_rig, tgt_rig):
    n = "RTG_%s_To_Tripo" % hero
    p = RET + "/" + n
    r = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(n, RET, unreal.IKRetargeter, unreal.IKRetargetFactory())
    c = unreal.IKRetargeterController.get_controller(r)
    c.set_ik_rig(ST.SOURCE, src_rig)
    c.set_ik_rig(ST.TARGET, tgt_rig)
    c.set_preview_mesh(ST.SOURCE, unreal.load_asset(HEROES[hero]))
    c.set_preview_mesh(ST.TARGET, unreal.load_asset(MASTER_MESH))
    if c.get_num_retarget_ops() == 0:
        c.add_default_ops()
    c.assign_ik_rig_to_all_ops(ST.SOURCE, src_rig)
    c.assign_ik_rig_to_all_ops(ST.TARGET, tgt_rig)
    c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    align_retarget_pose(c, HEROES[hero], MASTER_MESH)
    EAL.save_loaded_asset(r, False)
    print("RETARGETER:", p)
    return r


def retarget_arch(arch, rtg):
    base = E + arch
    out = base + "/Tripo"
    abp = out + "/ABP_Enemy_%s_Tripo" % arch
    if EAL.does_asset_exist(abp):
        print("EXISTS:", abp)
    else:
        assets = [AR.get_asset_by_object_path(base + "/ABP_Enemy_%s.ABP_Enemy_%s" % (arch, arch))]
        assets += [a for a in AR.get_assets_by_path(base + "/Animations", False) if str(a.asset_class_path.asset_name) == "AnimMontage"]
        i = unreal.IKRetargetBatchOperationInputs()
        i.set_editor_property("assets_to_retarget", assets)
        i.set_editor_property("source_mesh", unreal.load_asset(HEROES[ARCH_HERO[arch]]))
        i.set_editor_property("target_mesh", unreal.load_asset(MASTER_MESH))
        i.set_editor_property("ik_retarget_asset", rtg)
        i.set_editor_property("suffix", "_Tripo")
        i.set_editor_property("target_path", out)
        i.set_editor_property("include_referenced_assets", True)
        res = unreal.IKRetargetBatchOperation.run_batch_retarget(i)
        print("RETARGETED:", arch, len(res), "assets ->", out)
    b = unreal.load_asset(abp)
    unreal.BlueprintEditorLibrary.compile_blueprint(b)
    EAL.save_loaded_asset(b, False)


def share_skeleton():
    master = unreal.load_asset(MASTER_SKEL)
    n = 0
    for a in AR.get_assets_by_path(ROOT, True):
        if str(a.asset_class_path.asset_name) != "Skeleton" or a.package_name == MASTER_SKEL or "/Retarget" in str(a.package_name):
            continue
        s = a.get_asset()
        cur = list(s.get_editor_property("compatible_skeletons"))
        if any("SK_Ch1_Fedai_Skeleton" in str(x) for x in cur):
            continue
        cur.append(master)
        s.set_editor_property("compatible_skeletons", cur)
        EAL.save_loaded_asset(s, False)
        n += 1
    print("COMPATIBLE SKELETONS added:", n)


def ragdoll():
    g = {"SKIP_BUILD": True, "__name__": "aegis_ragdoll_lib"}
    exec(open(unreal.Paths.project_dir() + "Tools/Content/build_ragdolls.py", encoding="utf-8").read(), g)
    g["HEROES"]["Tripo"] = (MASTER_MESH, E + "Rusher/Tripo/Jog_Fwd_Tripo", [])
    # Tripo has spine_01..05: without a chest body the neck / shoulder vertices made spine_03 so fat (r 16.6 of a 100 cm
    # figure) that it covered the arms held in front, and arm shots never took an arm (suite gore). Chest body on
    # spine_05, slimmer torso and upper arms.
    body = dict(g["BODY"])
    body["spine_03"] = (22, 22, 15, 1.0, 0.75)
    body["spine_05"] = (20, 20, 12, 1.0, 0.75)
    body["upperarm_l"] = body["upperarm_r"] = (70, 70, 40, 1.0, 0.8)
    g["BODY"] = body
    mesh, pa = g["build_hero"]("Tripo")
    return pa


def montage(arch, cur):
    """The _Tripo copy of the montage the data uses now (same slot, same timing); None stays None."""
    if not cur:
        return None
    p = E + "%s/Tripo/%s_Tripo" % (arch, cur.get_name().replace("_Tripo", ""))
    if not EAL.does_asset_exist(p):
        print("  NO TRIPO MONTAGE for", cur.get_path_name())
        return cur
    return unreal.load_asset(p)


def missing_refs(package):
    """/Game/ packages the asset on disk points to that are not in the project (Lyra / Paragon packs not added)."""
    o = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True)
    return [str(d) for d in (AR.get_dependencies(package, o) or [])
            if str(d).startswith("/Game/") and not EAL.does_asset_exist(str(d))]


def set_data(pa):
    found = {}
    for a in AR.get_assets_by_path("/Game/Aegis", True):
        if str(a.asset_class_path.asset_name) == "AegisEnemyData" and str(a.asset_name) in MAP:
            found[str(a.asset_name)] = a
    for name, (mesh_path, arch) in MAP.items():
        if name not in found:
            print("MISSING DATA:", name)
            continue
        # A missing pack loads as null references and saving would wipe them for good (it happened 16.12.2026).
        lost = missing_refs(found[name].package_name)
        if lost:
            print("SKIPPED, add the missing pack first:", name, lost[:4])
            continue
        d = found[name].get_asset()
        d.set_editor_property("character_mesh", unreal.load_asset(mesh_path))
        d.set_editor_property("anim_class", unreal.load_asset(E + "%s/Tripo/ABP_Enemy_%s_Tripo" % (arch, arch)).generated_class())
        for prop in MONTAGES:
            d.set_editor_property(prop, montage(arch, d.get_editor_property(prop)))
        d.set_editor_property("mesh_offset", unreal.Vector(0, 0, -90))
        d.set_editor_property("mesh_yaw", MESH_YAW)
        d.set_editor_property("mesh_scale", MESH_SCALE)
        d.set_editor_property("body_radius", BODY_RADIUS)
        d.set_editor_property("ragdoll_physics_asset", pa)
        EAL.save_loaded_asset(d, False)
        print("MODIFIED:", found[name].package_name, "->", mesh_path.split("/")[-1], arch)


def run():
    fix_root_scale()
    assign_materials()
    tgt = ik_rig("IK_Tripo", MASTER_MESH)
    for arch, hero in ARCH_HERO.items():
        rtg = retargeter(hero, ik_rig("IK_" + hero, HEROES[hero]), tgt)
        retarget_arch(arch, rtg)
    share_skeleton()
    set_data(ragdoll())
    # Bosses get their own clips on top of the archetype set (otherwise set_data above would leave them on it).
    import os
    exec(open(os.path.join(os.path.dirname(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())),
                           "Tools", "Content", "setup_boss_anims.py"), encoding="utf-8").read(), {})


if __name__ != "aegis_tripo_lib":
    run()
