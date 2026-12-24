# (Nebil 24.12.2026) The clips that were retargeted to the Tripo skeleton have broken finger tracks: joints bend backwards, every finger another way. In
# cutscenes that is plain to see. This gives the fingers of a clip one natural, half closed pose: the reference pose with every joint bent to the palm.
# FINGER_CLIPS = (paths) picks clips; without it: every clip that a story scene, a boss, the menu or Emre's body uses. Re-runnable (the result is the same).
import builtins, unreal
builtins.HELI_STEPS = ()
_p = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/setup_heli_ride.py"
exec(compile(open(_p, encoding="utf-8").read(), _p, "exec"), globals())
MESH, CURL = "/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai", (30.0, 34.0, 22.0)      # degrees per joint
ROOTS = ("/Game/Aegis/Data/Story", "/Game/Aegis/Characters/Bosses", "/Game/Aegis/Characters/Companions/Emre", "/Game/Aegis/Characters/Story", "/Game/Aegis/Data/DA_Loco_Emre")


def finger_pose():
    b = Body(MESH); l = {n: [b.ref[n][0], b.ref[n][1]] for n in b.names}; out = {}
    for s, side in (("l", -1.0), ("r", 1.0)):
        for f, more in (("index", 0.75), ("middle", 1.0), ("ring", 1.1), ("pinky", 1.15)):
            for i, deg in enumerate(CURL):
                n = "%s_0%d_%s" % (f, i + 1, s); c = b.fk(l); ax = norm(sub(c["pinky_01_" + s][0], c["index_01_" + s][0]))
                l[n][1] = qmul(qconj(c[b.parent[n]][1]), qmul(qaxis(ax, side * deg * more), c[n][1]))
    for n in b.names:
        if n.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb"): out[n] = l[n]
    return out


def used_clips():
    reg = unreal.AssetRegistryHelpers.get_asset_registry(); o = unreal.AssetRegistryDependencyOptions(); seen, todo, clips = set(), [], set()
    for r in ROOTS: todo += [str(x.package_name) for x in reg.get_assets_by_path(r, True)] or [r]
    while todo:
        p = todo.pop()
        if p in seen: continue
        seen.add(p)
        for a in reg.get_assets_by_package_name(p):
            k = str(a.asset_class_path.asset_name)
            if k == "AnimSequence" and "SK_Ch1_Fedai_Skeleton" in str(a.get_tag_value("Skeleton")): clips.add(p)
            if k in ("AnimMontage", "AegisLocomotionSet", "AegisBossData") or p.startswith(ROOTS): todo += [str(d) for d in (reg.get_dependencies(p, o) or []) if str(d).startswith("/Game/Aegis/Characters")]
    return sorted(clips)


def fix(path, pose):
    a = unreal.load_asset(path); c = a.controller; have = {str(x) for x in ASS.get_animated_bones(path)}; n = unreal.AnimationLibrary.get_num_frames(a) + 1; c.open_bracket("Fingers", False)
    for bone, (pos, q) in pose.items():
        if bone not in have: c.add_bone_track(bone, False)
        c.set_bone_track_keys(bone, [unreal.Vector(*pos)] * n, [unreal.Quat(*q)] * n, [unreal.Vector(1, 1, 1)] * n, False)
    c.close_bracket(False); return EAL.save_loaded_asset(a, False)


FINGERS = finger_pose()
CLIPS = globals().get("FINGER_CLIPS") or used_clips()
if not globals().get("FINGER_LIST_ONLY"):
    for p in CLIPS: print("MODIFIED:", p, fix(p, FINGERS))
