import unreal, math
# GDD §5 enemies - real jointed ragdolls (Nebil 13.12.2026: limbs stretched, corpses turned to slime).
# Builds /Game/Aegis/Characters/Physics/PA_Ragdoll_<Hero> with unreal.AegisRagdollBuilder and sets it on every
# EnemyData that uses that hero mesh. Knee / elbow hinge axis and bend sign come from the hero's Jog_Fwd anim.
# Run in the editor (execute_python_code / exec(open(...).read())). Safe to run again (rebuilds in place).

HEROES = {
    "Kallari": ("/Game/ParagonKallari/Characters/Heroes/Kallari/Meshes/Kallari",
                "/Game/ParagonKallari/Characters/Heroes/Kallari/Animations/Jog_Fwd",
                ["dagger", "weapon", "sword", "pivot", "extension", "thruster", "hood", "tentacle_spring"]),
    "Belica": ("/Game/ParagonLtBelica/Characters/Heroes/Belica/Meshes/Belica",
               "/Game/ParagonLtBelica/Characters/Heroes/Belica/Animations/Jog_Fwd",
               ["weapon", "pistol", "smg", "binoculars", "hologram", "datapad", "hair"]),
    "Murdock": ("/Game/ParagonMurdock/Characters/Heroes/Murdock/Meshes/Murdock",
                "/Game/ParagonMurdock/Characters/Heroes/Murdock/Animations/Jog_Fwd",
                ["gun", "sniper", "trap", "pack_hose"]),
}
# GDD §19.3 (Karahan 22.12.2026): tighter limits (a spine and a neck, not rope); damping comes from the joints now.
LINEAR_DAMPING = 0.05
ANGULAR_DAMPING = 0.7

# bone: (swing1 about Z, swing2 about Y, twist about X, mass scale, radius scale); hinge bones are set below
BODY = {
    "pelvis": (0, 0, 0, 1.0, 1.0),
    "spine_01": (13, 15, 9, 1.0, 1.0),
    "spine_03": (15, 17, 11, 1.0, 1.0),
    "head": (26, 30, 32, 1.0, 1.0),
    "upperarm_l": (62, 62, 32, 1.0, 1.0), "upperarm_r": (62, 62, 32, 1.0, 1.0),
    "hand_l": (35, 25, 15, 0.8, 1.0), "hand_r": (35, 25, 15, 0.8, 1.0),
    "thigh_l": (48, 32, 14, 1.0, 1.0), "thigh_r": (48, 32, 14, 1.0, 1.0),
    "foot_l": (25, 20, 8, 0.8, 1.0), "foot_r": (25, 20, 8, 0.8, 1.0),
}
# hinge bone: (bend range deg, twist deg)
HINGE = {"lowerarm_l": (135, 30), "lowerarm_r": (135, 30), "calf_l": (130, 4), "calf_r": (130, 4)}
# extra chains per hero: bone -> (swing1, swing2, twist, mass, radius). Kallari's back cables would stand out straight
# in the reference pose after death without bodies; as a loose chain they fall and lie on the floor.
EXTRA = {"Kallari": {"tentacle_%s_%s" % (side, n): (40, 40, 10, 0.35, 0.8) for side in "lr" for n in ("01", "03", "05", "07", "09")}}
HINGE_SIDE = 3.0   # small play on the locked swing axis (a fully locked one jitters)


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)


def qinv(a):
    return (-a[0], -a[1], -a[2], a[3])


def tq(t):
    q = t.rotation
    return (q.x, q.y, q.z, q.w)


def bend_axis(skel, anim, bone):
    """Mean bend axis of the bone in its own local frame over the jog cycle (unit vector, sign = bend direction)."""
    ref = unreal.AnimPoseExtensions.get_reference_pose(skel)
    qr = tq(unreal.AnimPoseExtensions.get_bone_pose(ref, bone, unreal.AnimPoseSpaces.LOCAL))
    opts = unreal.AnimPoseEvaluationOptions()
    length = anim.get_editor_property("sequence_length") if hasattr(anim, "get_editor_property") else 1.0
    try:
        length = unreal.AnimationLibrary.get_sequence_length(anim)
    except Exception:
        pass
    acc = [0.0, 0.0, 0.0]
    best = 0.0
    for i in range(16):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, length * i / 16.0, opts)
        qa = tq(unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL))
        d = qmul(qinv(qr), qa)
        if d[3] < 0:
            d = tuple(-c for c in d)
        ang = 2.0 * math.acos(max(-1.0, min(1.0, d[3])))
        s = math.sqrt(max(1e-9, 1.0 - d[3] * d[3]))
        for k in range(3):
            acc[k] += d[k] / s * ang
        best = max(best, math.degrees(ang))
    n = math.sqrt(sum(c * c for c in acc)) or 1.0
    return [c / n for c in acc], best


def neutral_rotator(axis_index, sign, deg):
    a = math.radians(deg) * 0.5
    v = [0.0, 0.0, 0.0]
    v[axis_index] = sign * math.sin(a)
    return unreal.Quat(v[0], v[1], v[2], math.cos(a)).rotator()


def joint(bone, s1, s2, tw, mass=1.0, radius=1.0, neutral=None):
    j = unreal.AegisRagdollJoint()
    j.set_editor_property("bone", bone)
    j.set_editor_property("swing1", float(s1))
    j.set_editor_property("swing2", float(s2))
    j.set_editor_property("twist", float(tw))
    j.set_editor_property("mass_scale", float(mass))
    j.set_editor_property("radius_scale", float(radius))
    if neutral is not None:
        j.set_editor_property("neutral", neutral)
    return j


def build_hero(hero):
    mesh_path, anim_path, exclude = HEROES[hero]
    mesh = unreal.load_asset(mesh_path)
    anim = unreal.load_asset(anim_path)
    joints = [joint(b, *v) for b, v in list(BODY.items()) + list(EXTRA.get(hero, {}).items())]
    for bone, (rng, twist) in HINGE.items():
        axis, seen = bend_axis(mesh.skeleton, anim, bone)
        # hinge on the dominant local axis: Z = swing1, Y = swing2 (X would be twist: not a hinge)
        k = 2 if abs(axis[2]) >= abs(axis[1]) else 1
        sign = 1.0 if axis[k] > 0 else -1.0
        half = rng * 0.5
        s1, s2 = (half, HINGE_SIDE) if k == 2 else (HINGE_SIDE, half)
        joints.append(joint(bone, s1, s2, twist, 0.9, 1.0, neutral_rotator(k, sign, rng * 0.5)))
        print("  %s %s axis=(%.2f %.2f %.2f) jog max %.0f deg -> %s%s" % (hero, bone, axis[0], axis[1], axis[2], seen, "+-"[sign < 0], "ZY"[k == 1]))
    path = "/Game/Aegis/Characters/Physics/PA_Ragdoll_" + hero
    pa, report = unreal.AegisRagdollBuilder.build_ragdoll(mesh, path, joints, exclude, LINEAR_DAMPING, ANGULAR_DAMPING)
    print("BUILT:", path, "constraints:", len(pa.get_constraints(False)) if pa else None)
    print("  " + report.replace("; ", "\n  ")[:600])
    unreal.EditorAssetLibrary.save_loaded_asset(pa)
    return mesh, pa


def run():
    built = {}
    for hero in HEROES:
        mesh, pa = build_hero(hero)
        built[mesh.get_path_name()] = pa
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for a in ar.get_assets_by_path("/Game/Aegis/Characters/Enemies", True):
        if str(a.asset_class_path.asset_name) != "AegisEnemyData":
            continue
        d = a.get_asset()
        m = d.get_editor_property("character_mesh")
        if not m or m.get_path_name() not in built:
            continue
        d.set_editor_property("ragdoll_physics_asset", built[m.get_path_name()])
        if d.get_editor_property("corpse_life_span") < 25.0:
            d.set_editor_property("corpse_life_span", 25.0)
        unreal.EditorAssetLibrary.save_loaded_asset(d)
        print("MODIFIED:", a.package_name)


run() if not globals().get("SKIP_BUILD") else None


def phys_material():
    """PM_Ragdoll: corpses grip the floor (no ice-skating bodies) and do not bounce."""
    path = "/Game/Aegis/Characters/Physics/PM_Ragdoll"
    pm = unreal.load_asset(path)
    if not pm:
        pm = unreal.AssetToolsHelpers.get_asset_tools().create_asset("PM_Ragdoll", "/Game/Aegis/Characters/Physics", unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
        print("CREATED:", path)
    pm.set_editor_property("friction", 1.1)
    pm.set_editor_property("static_friction", 1.4)
    pm.set_editor_property("restitution", 0.02)
    pm.set_editor_property("override_friction_combine_mode", True)
    pm.set_editor_property("friction_combine_mode", unreal.FrictionCombineMode.MAX)
    unreal.EditorAssetLibrary.save_loaded_asset(pm)
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for a in ar.get_assets_by_path("/Game/Aegis/Characters/Enemies", True):
        if str(a.asset_class_path.asset_name) == "AegisEnemyData":
            d = a.get_asset()
            if d.get_editor_property("ragdoll_physics_asset"):
                d.set_editor_property("ragdoll_phys_material", pm)
                unreal.EditorAssetLibrary.save_loaded_asset(d)


phys_material()
