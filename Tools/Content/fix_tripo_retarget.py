import unreal, math
# Tripo enemies: arms and legs twisted (Nebil 20.12.2026, "every enemy's left arm sits too far back").
# Cause: RTG_<Hero>_To_Tripo were aligned with auto_align_all_bones while Paragon faces +Y and Tripo +X, so the
# retarget pose turned the Tripo arms toward the wrong side; every *_Tripo clip was 50-105 degrees off on the arms.
# This script, safe to run again:
#   1. rebuilds the retarget pose of every RTG_*_To_Tripo with align_retarget_pose (setup_tripo_enemies.py),
#   2. prints how far a test clip of each hero is from its source (arm / leg bone directions in the body frame),
#   3. retargets every existing *_Tripo AnimSequence again over itself (same asset, so ABPs, blend spaces and
#      montages keep their references; the ABPs themselves are not touched),
#   4. sets MeshYaw -90 on every EnemyData that uses a Tripo ABP (the new clips face +Y, like Paragon).
# Run in the editor (no PIE): exec(open(r"<project>/Tools/Content/fix_tripo_retarget.py", encoding="utf-8").read())
EAL = unreal.EditorAssetLibrary
AR = unreal.AssetRegistryHelpers.get_asset_registry()
AL = unreal.AnimationLibrary
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LIB = {"__name__": "aegis_tripo_lib"}
exec(open(PROJECT + "Tools/Content/setup_tripo_enemies.py", encoding="utf-8").read(), LIB)

HEROES = dict(LIB["HEROES"])
HEROES.update({"Steel": "/Game/ParagonSteel/Characters/Heroes/Steel/Meshes/Steel",
               "Grux": "/Game/ParagonGrux/Characters/Heroes/Grux/Meshes/Grux",
               "Howitzer": "/Game/ParagonHowitzer/Characters/Heroes/Howitzer/Meshes/Howitzer_GDC"})
# Tripo clip folder (its parent folder name) -> hero whose clips it holds (first place to look for the source clip).
FOLDER_HERO = {"Rusher": "Kallari", "Elite": "Kallari", "GlassCannon": "Murdock", "Support": "Belica", "Malik": "Murdock",
               "Frost": "Steel", "IceBreaker": "Steel", "CryoJuggernaut": "Steel", "SandClaw": "Grux",
               "PlasmaMortar": "Howitzer", "Haddad": "Howitzer"}
TEST_CLIP = {"Kallari": "Jog_Fwd", "Belica": "Jog_Fwd", "Murdock": "Jog_Fwd", "Steel": "Jog_Fwd", "Grux": "Jog_Fwd",
             "Howitzer": "Jog_Fwd"}
MASTER = LIB["MASTER_MESH"]


def hero_root(hero):
    return "/".join(HEROES[hero].split("/")[:3])


def source_clips(hero):
    """Clips on the hero's skeleton: the Paragon pack, plus the archetype clips made from it (Enemies/<Arch>/Animations,
    A_<Arch>_Death ... the sources of the AM_<Arch>_* montages)."""
    out = {}
    paths = [hero_root(hero)] + ["/Game/Aegis/Characters/Enemies/%s/Animations" % a for a, h in LIB["ARCH_HERO"].items() if h == hero]
    for path in paths:
        for a in AR.get_assets_by_path(path, True):
            if str(a.asset_class_path.asset_name) == "AnimSequence":
                out.setdefault(str(a.asset_name), a)
    return out


def fix_retargeters():
    for hero, mesh in HEROES.items():
        p = LIB["RET"] + "/RTG_%s_To_Tripo" % hero
        if not EAL.does_asset_exist(p) or not EAL.does_asset_exist(mesh):
            print("SKIPPED retargeter:", p)
            continue
        r = unreal.load_asset(p)
        turn = LIB["align_retarget_pose"](unreal.IKRetargeterController.get_controller(r), mesh, MASTER)
        EAL.save_loaded_asset(r, False)
        print("MODIFIED:", p, "target pelvis turned", turn)


def _pos(anim, bone, t):
    xf = unreal.Transform()
    for b in reversed(list(AL.find_bone_path_to_root(anim, bone))):
        xf = unreal.MathLibrary.compose_transforms(AL.get_bone_pose_for_time(anim, b, t, False), xf)
    return xf.translation


def _limbs(anim, t):
    """Bone directions of arms and legs in a body frame (hips right, pelvis -> neck up)."""
    right = (_pos(anim, "thigh_r", t) - _pos(anim, "thigh_l", t)).normal()
    up = _pos(anim, "neck_01", t) - _pos(anim, "pelvis", t)
    up = (up - right * up.dot(right)).normal()
    fwd = right.cross(up).normal()
    f = lambda v: unreal.Vector(v.dot(fwd), v.dot(right), v.dot(up))
    out = []
    for a, b, c in (("upperarm_l", "lowerarm_l", "hand_l"), ("upperarm_r", "lowerarm_r", "hand_r"),
                    ("thigh_l", "calf_l", "foot_l"), ("thigh_r", "calf_r", "foot_r")):
        pa, pb, pc = _pos(anim, a, t), _pos(anim, b, t), _pos(anim, c, t)
        out += [f((pb - pa).normal()), f((pc - pb).normal())]
    return out


def limb_error(src, dst):
    """Largest angle (degrees) between source and retargeted arm bones, and leg bones, over 3 frames."""
    arms = legs = 0.0
    for t in (0.1, 0.3, 0.5):
        for i, (a, b) in enumerate(zip(_limbs(src, t), _limbs(dst, t))):
            d = math.degrees(math.acos(max(-1.0, min(1.0, a.dot(b)))))
            if i < 4:
                arms = max(arms, d)
            else:
                legs = max(legs, d)
    return arms, legs


def _batch(hero, assets, out, additive, overwrite=True, suffix="_Tripo"):
    i = unreal.IKRetargetBatchOperationInputs()
    i.set_editor_property("assets_to_retarget", assets)
    i.set_editor_property("source_mesh", unreal.load_asset(HEROES[hero]))
    i.set_editor_property("target_mesh", unreal.load_asset(MASTER))
    i.set_editor_property("ik_retarget_asset", unreal.load_asset(LIB["RET"] + "/RTG_%s_To_Tripo" % hero))
    i.set_editor_property("suffix", suffix)
    i.set_editor_property("target_path", out)
    i.set_editor_property("include_referenced_assets", False)
    i.set_editor_property("overwrite_existing_files", overwrite)
    i.set_editor_property("retain_additive_flags", additive)
    return unreal.IKRetargetBatchOperation.run_batch_retarget(i)


def measure(scratch="/Game/Aegis/_Scratch/RetargetCheck"):
    for hero, clip in TEST_CLIP.items():
        src = source_clips(hero).get(clip) if EAL.does_asset_exist(HEROES[hero]) else None
        if not src:
            print("NO TEST CLIP:", hero, clip)
            continue
        _batch(hero, [src], scratch + "/" + hero, False)
        arms, legs = limb_error(src.get_asset(), unreal.load_asset(scratch + "/" + hero + "/" + clip + "_Tripo"))
        print("CHECK %-9s %-10s arms max %5.1f deg  legs max %5.1f deg" % (hero, clip, arms, legs))


def regenerate():
    groups, missing, total = {}, [], 0
    cache = {h: source_clips(h) for h in HEROES if EAL.does_asset_exist(HEROES[h])}
    for a in AR.get_assets_by_path("/Game/Aegis/Characters", True):
        name, folder = str(a.asset_name), str(a.package_path)
        if str(a.asset_class_path.asset_name) != "AnimSequence" or not name.endswith("_Tripo") or not folder.endswith("/Tripo"):
            continue
        owner = folder.split("/")[-2]
        # A folder of a known hero takes clips of that hero only: when its pack is missing, the same clip name in
        # another pack (Jump_Land, Death_A, Cast ...) is a different animation, so the old clip is kept.
        order = [FOLDER_HERO[owner]] if owner in FOLDER_HERO else list(cache)
        clip = name[:-len("_Tripo")]
        hero = next((h for h in order if h in cache and clip in cache[h]), None)
        if not hero:
            missing.append(folder + "/" + name)
            continue
        seq = a.get_asset()
        additive = seq.get_editor_property("additive_anim_type") != unreal.AdditiveAnimationType.AAT_NONE
        groups.setdefault((hero, folder, additive), []).append(cache[hero][clip])
        total += 1
    for (hero, folder, additive), assets in sorted(groups.items(), key=lambda g: (g[0][1], g[0][0])):
        res = _batch(hero, assets, folder, additive)
        for r in res:
            EAL.save_asset(str(r.package_name), False)
        print("RETARGETED: %2d clips %-9s additive=%s -> %s" % (len(res), hero, additive, folder))
    print("REGENERATED:", total, "clips;", "no source found for:", missing)


def set_mesh_yaw():
    f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisEnemyData")], recursive_classes=True)
    for a in AR.get_assets(f):
        d = a.get_asset()
        abp = d.get_editor_property("anim_class")
        if not abp or "_Tripo" not in abp.get_name():
            continue
        lost = LIB["missing_refs"](a.package_name)
        if lost:
            print("SKIPPED, add the missing pack first:", a.asset_name, lost[:4])
            continue
        old = d.get_editor_property("mesh_yaw")
        if abs(old - LIB["MESH_YAW"]) > 0.01:
            d.set_editor_property("mesh_yaw", LIB["MESH_YAW"])
            EAL.save_loaded_asset(d, False)
            print("MODIFIED:", a.package_name, "mesh_yaw", old, "->", LIB["MESH_YAW"])


def run():
    fix_retargeters()
    measure()
    regenerate()
    set_mesh_yaw()


if __name__ != "aegis_fix_tripo_lib":
    run()
