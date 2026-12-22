# Run Tools/Content/setup_weapon_models.py (WEAPON_STEPS "data") after this script: it sets the hands, sights and muzzles of the own weapon models.
import unreal, math
# GDD §4.8 Glory Kill animations · first-person arms (Karahan 13.12.2026: the main character's arms must be visible,
# the weapon must move, melee = stock bash). Builds /Game/Aegis/Data/DA_FPRig (UAegisFPRigData): arms, wrist blade,
# melee / reload moves the 9 glory kills and the 3 takedowns (Tools/Content/fp_glory_moves.py); sets hand grips and hip-carry view
# offsets on every weapon data and puts DA_FPRig on BP_AegisPlayer. Imports the glory SFX (make_gore_sfx.py).
# Safe to run again (PIE stopped).
#
# Arms: Belica's heavy-armour suit, only its sleeves + gloves (material slot M04_arms) drawn. Hand angles and knuckle
# centres come from her rifle Idle relative to her `weapon` bone (its space equals our weapon model space: +X left,
# +Y barrel, +Z up); the knuckle centres are then put on each model's pistol grip / handguard (PROFILES, measured from
# mesh slices).
ARMS = "/Game/ParagonLtBelica/Characters/Heroes/Belica/Skins/HeavyArmor/Meshes/Belica_HeavyArmor"
GRIP_ANIM = "/Game/ParagonLtBelica/Characters/Heroes/Belica/Animations/Idle"

# Knuckle-line centre targets on each model (model space, cm; X = model left, Y = barrel, Z = up) and the left hand's
# finger direction (wrist -> knuckles). Both hands keep Belica's idle hold rotation; the left hand is laid
# under the handguard: palm up, fingers wrapping the far (right) side, index finger toward the muzzle.
# Measured from the meshes (4 cm slices): rifle grip y -24..-12, magazine -8..3 (z to -18), handguard 3..23 (z -4.3
# bottom); shotgun grip -14..-6, drum -2..13 (x +-9.4, z to -22), pump 13..29 (z -4.5); pistol grip -12..-4 (z -12.8).
# "grip" = pistol-grip centre (Belica's weapon bone sits there), "left" = support-hand knuckle centre.
PROFILES = {
    "SM_Rifle": {"grip": (0.0, -18.0, -7.0), "left": (0.0, 14.0, -6.0), "mag": (1.0, -3.0, -16.0), "pistol": False},
    "SM_Shotgun": {"grip": (0.0, -10.0, -7.0), "left": (0.0, 18.5, -6.5), "mag": (9.0, 6.0, -14.0), "pistol": False},
    "SM_Pistol": {"grip": (0.0, -8.0, -5.0), "left": (1.5, -5.0, -10.0), "mag": (0.5, -9.0, -15.0), "pistol": True},
}

HIDDEN = ["head", "neck_01", "binoculars", "hair_ponytail_01", "collar_mid", "collar_l", "collar_r"]
HIDDEN_SLOTS = ["M00_upperbody", "M01_lowerbody", "M02_guns", "M03_facemask"]   # only M04_arms (sleeves + gloves) is drawn
MESH_SCALE = 1.0

# Where each model sits in front of the camera (cm; yaw -90 = barrel forward). High enough that the grip hand shows in
# the bottom-right corner, the support hand under the handguard.
VIEW = {   # (offset, yaw, roll): roll < 0 lifts the muzzle so the stock runs down to the shoulder, off screen
    "SM_Rifle": ((63, 12, -12), -94, -10),
    "SM_Shotgun": ((57, 13, -13), -95, -12),
    "SM_Pistol": ((48, 10, -10), -94, 0),
}


def hand_knuckles(side):
    """Knuckle-line centre in the hand bone's own space (reference pose)."""
    m = unreal.load_asset(ARMS)
    ref = unreal.AnimPoseExtensions.get_reference_pose(m.skeleton)
    W = unreal.AnimPoseSpaces.WORLD
    h = unreal.AnimPoseExtensions.get_bone_pose(ref, "hand_" + side, W)
    ks = [h.inverse_transform_location(unreal.AnimPoseExtensions.get_bone_pose(ref, f + "_01_" + side, W).translation) for f in ("index", "middle", "pinky")]
    return unreal.Vector(sum(k.x for k in ks) / 3, sum(k.y for k in ks) / 3, sum(k.z for k in ks) / 3)


def belica_hold():
    """Belica's rifle idle, hands relative to her weapon bone (= the pistol grip). Her weapon space is our model space
    (+X left, +Y barrel, +Z up), so the hand rotations carry over as they are."""
    idle = unreal.load_asset(GRIP_ANIM)
    pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(idle, 0.0, unreal.AnimPoseEvaluationOptions())
    W = unreal.AnimPoseSpaces.WORLD
    gun = unreal.AnimPoseExtensions.get_bone_pose(pose, "weapon", W)
    out = {}
    for side in ("r", "l"):
        hand = unreal.AnimPoseExtensions.get_bone_pose(pose, "hand_" + side, W).make_relative(gun)
        ks = [gun.inverse_transform_location(unreal.AnimPoseExtensions.get_bone_pose(pose, f + "_01_" + side, W).translation)
              for f in ("index", "middle", "pinky")]
        out["rot_" + side] = hand.rotation.rotator()
        out["knuckles_" + side] = unreal.Vector(sum(k.x for k in ks) / 3, sum(k.y for k in ks) / 3, sum(k.z for k in ks) / 3)
    return out


def hand_at(knuckles_target, rot, k_local):
    """Hand bone transform whose knuckle centre lands on the target (the rig draws the arms MESH_SCALE larger)."""
    off = unreal.MathLibrary.greater_greater_vector_rotator(k_local, rot) * MESH_SCALE
    t = knuckles_target if isinstance(knuckles_target, unreal.Vector) else unreal.Vector(*knuckles_target)
    return unreal.Transform(t - off, rot, unreal.Vector(1, 1, 1))


def grips_for(mesh_name, hold):
    prof = PROFILES.get(mesh_name)
    if not prof:
        return None
    kr, kl = hand_knuckles("r"), hand_knuckles("l")
    grip = unreal.Vector(*prof["grip"])
    right = hand_at(grip + hold["knuckles_r"], hold["rot_r"], kr)
    left = hand_at(prof["left"], hold["rot_l"], kl)
    mag = hand_at(prof["mag"], hold["rot_l"], kl)
    return right, left, mag, prof["pistol"]


def pk(t, loc=(0, 0, 0), rot=(0, 0, 0), hide=0.0):
    """Pose key: rot = (pitch, yaw, roll)."""
    k = unreal.AegisFPPoseKey()
    k.set_editor_property("time", t)
    k.set_editor_property("location", unreal.Vector(*loc))
    k.set_editor_property("rotation", unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    k.set_editor_property("hide", hide)
    return k


def hk(t, space="Grip", loc=(0, 0, 0), rot=(0, 0, 0), curl=1.0, bone="None"):
    k = unreal.AegisFPHandKey()
    k.set_editor_property("time", t)
    k.set_editor_property("space", getattr(unreal.AegisFPSpace, space.upper()))
    k.set_editor_property("location", unreal.Vector(*loc))
    k.set_editor_property("rotation", unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    k.set_editor_property("curl", curl)
    k.set_editor_property("bone", bone)
    return k


def ek(t, event, bone="None", strength=1.0, sound=None):
    k = unreal.AegisFPEventKey()
    k.set_editor_property("time", t)
    k.set_editor_property("event", getattr(unreal.AegisFPEvent, event.upper()))
    k.set_editor_property("bone", bone)
    k.set_editor_property("strength", strength)
    if sound:
        k.set_editor_property("sound", sound)
    return k


def move(name, duration, weapon=(), camera=(), right=(), left=(), events=(), blade=(), target_bone="head"):
    m = unreal.AegisFPMove()
    m.set_editor_property("name", name)
    m.set_editor_property("duration", duration)
    m.set_editor_property("target_bone", target_bone)
    m.set_editor_property("weapon", list(weapon))
    m.set_editor_property("camera", list(camera))
    m.set_editor_property("right_hand", list(right))
    m.set_editor_property("left_hand", list(left))
    m.set_editor_property("events", list(events))
    bl = []
    for t, v in blade:
        s = unreal.AegisFPScalarKey()
        s.set_editor_property("time", t)
        s.set_editor_property("value", v)
        bl.append(s)
    m.set_editor_property("blade", bl)
    return m


def melee_move():
    # Stock jab: wind up back-right (stock swings out), then the weapon turns ~50 deg so the butt drives in from the
    # right to the crosshair (Strike), short hold, recover. Butt end = 44 cm behind the grip.
    return move("Melee", 0.5,
                weapon=[pk(0.0), pk(0.08, (-6, 8, -4), (-4, -20, 15)), pk(0.15, (14, 20, 13), (0, 50, 16)),
                        pk(0.24, (12, 18, 11), (0, 46, 14)), pk(0.5)],
                camera=[pk(0.0), pk(0.08, (0, 0, 0), (0.6, 1.0, 1.5)), pk(0.16, (3, 0, 0), (-1.6, -1.8, -3.0)), pk(0.5)],
                events=[ek(0.15, "Strike")])


def reload_move(pistol):
    # Normalised 0..1 (played over the weapon's reload time). Weapon cants and lifts, left hand drops out of view for a
    # fresh magazine, seats it, slaps it home, back to the grip.
    tilt = (-6, 4, -28) if pistol else (8, 6, 32)
    lift = (-2, -3, 2) if pistol else (-2, -4, 3)
    return move("Reload", 1.0,
                weapon=[pk(0.0), pk(0.14, lift, tilt), pk(0.7, lift, tilt), pk(0.74, (lift[0], lift[1], lift[2] + 1.2), (tilt[0] + 4, tilt[1], tilt[2])),
                        pk(0.82, lift, tilt), pk(1.0)],
                camera=[pk(0.0), pk(0.72), pk(0.74, (0, 0, 0), (-0.8, 0, 0.4)), pk(0.85), pk(1.0)],
                left=[hk(0.0), hk(0.12, loc=(-3, 0, -8)), hk(0.3, loc=(-8, -6, -48), curl=1.3), hk(0.45, loc=(-8, -6, -48), curl=1.3),
                      hk(0.6, loc=(-3, 0, -14), bone="Magazine"), hk(0.7, bone="Magazine"), hk(0.74, loc=(0, 0, 2.5), bone="Magazine", curl=0.4),
                      hk(0.84, loc=(-2, 0, -4)), hk(1.0)])


GLORY_SFX = ("SFX_Glory_BladeOut", "SFX_Glory_Stab", "SFX_Glory_Punch", "SFX_Glory_StockHit", "SFX_Glory_Rip", "SFX_Glory_HeadPop")


def import_glory_sounds():
    """Procedural execution SFX from make_gore_sfx.py -> /Game/Aegis/Audio/SFX (SC_Player)."""
    import os
    audio = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Content", "Audio")
    tasks = []
    for name in GLORY_SFX:
        t = unreal.AssetImportTask()
        t.filename = os.path.join(audio, name + ".wav")
        t.destination_path = "/Game/Aegis/Audio/SFX"
        t.replace_existing = True
        t.automated = True
        t.save = False
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    sc = unreal.load_asset("/Game/Aegis/Audio/Mix/SC_Player")
    for name in GLORY_SFX:
        snd = unreal.load_asset("/Game/Aegis/Audio/SFX/" + name)
        if sc:
            snd.set_editor_property("sound_class_object", sc)
        snd.set_editor_property("volume", 0.85 if name.endswith("BladeOut") else 1.0)
        unreal.EditorAssetLibrary.save_loaded_asset(snd)
    print("IMPORTED: glory SFX", len(GLORY_SFX))


def blade_setup(rig):
    """Wrist blade on hand_r: housing on the back of the wrist, blade along the fist (hand -X), edge toward the palm
    side, sliding 30 cm back into the arm when in."""
    x = unreal.Vector(-1, 0, 0)     # mesh +X (blade) -> fingers
    z = unreal.Vector(0, -1, 0)     # mesh +Z (top panel) -> back of the hand
    rot = unreal.MathLibrary.make_rot_from_xz(x, z)
    rig.set_editor_property("blade_mesh", unreal.load_asset("/Game/Aegis/Meshes/Props/SM_WristBlade_Blade"))
    rig.set_editor_property("blade_housing_mesh", unreal.load_asset("/Game/Aegis/Meshes/Props/SM_WristBlade_Housing"))
    rig.set_editor_property("blade_bone", "hand_r")
    rig.set_editor_property("blade_transform", unreal.Transform(unreal.Vector(7.0, -5.0, 0.0), rot, unreal.Vector(1, 1, 1)))
    rig.set_editor_property("blade_travel", 30.0)
    rig.set_editor_property("blade_out_sound", unreal.load_asset("/Game/Aegis/Audio/SFX/SFX_Glory_BladeOut"))


def build_glory_kills(rig):
    import os
    src = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Content", "fp_glory_moves.py")
    ns = {}
    exec(open(src, encoding="utf-8").read(), ns)
    moves = ns["build_all"](ns["sounds"]())
    rig.set_editor_property("glory_kills", moves)
    rig.set_editor_property("takedowns", ns["build_takedowns"](ns["sounds"]()))
    print("glory kills:", len(moves), [str(m.get_editor_property("name")) for m in moves])


def run():
    import_glory_sounds()
    hold = belica_hold()
    rig_path = "/Game/Aegis/Data/DA_FPRig"
    rig = unreal.load_asset(rig_path)
    if not rig:
        rig = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_FPRig", "/Game/Aegis/Data", unreal.AegisFPRigData, unreal.DataAssetFactory())
        print("CREATED:", rig_path)
    rig.set_editor_property("arms_mesh", unreal.load_asset(ARMS))
    rig.set_editor_property("grip_pose_anim", unreal.load_asset(GRIP_ANIM))
    rig.set_editor_property("grip_pose_time", 0.0)
    rig.set_editor_property("mesh_rotation", unreal.Rotator(roll=0, pitch=0, yaw=-90))
    rig.set_editor_property("mesh_scale", MESH_SCALE)
    rig.set_editor_property("shoulder_center", unreal.Vector(16, 0, -27))
    rig.set_editor_property("body_yaw", 38.0)
    rig.set_editor_property("hidden_bones", HIDDEN)
    rig.set_editor_property("hidden_material_slots", HIDDEN_SLOTS)
    rig.set_editor_property("left_fingers_from_right", False)   # her rifle idle closes the support hand itself
    rig.set_editor_property("collapse_bones", ["spine_01"])
    rig.set_editor_property("keep_bones", ["clavicle_l", "clavicle_r"])
    rig.set_editor_property("melee_move", melee_move())
    rig.set_editor_property("reload_move", reload_move(False))
    rig.set_editor_property("pistol_reload_move", reload_move(True))
    blade_setup(rig)
    build_glory_kills(rig)
    unreal.EditorAssetLibrary.save_loaded_asset(rig)
    print("MODIFIED:", rig_path)

    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for a in ar.get_assets_by_path("/Game/Aegis/Data/Weapons", True):
        d = a.get_asset()
        if not isinstance(d, unreal.AegisWeaponData):
            continue
        mesh = d.get_editor_property("view_mesh")
        g = grips_for(mesh.get_name() if mesh else "", hold)
        if not g:
            print("no grip profile for", a.asset_name, mesh.get_name() if mesh else None)
            continue
        d.set_editor_property("right_hand_grip", g[0])
        d.set_editor_property("left_hand_grip", g[1])
        d.set_editor_property("left_hand_magazine", g[2])
        d.set_editor_property("pistol_grip", g[3])
        vo, yaw, roll = VIEW[mesh.get_name()]
        d.set_editor_property("view_offset", unreal.Vector(*vo))
        d.set_editor_property("view_rotation", unreal.Rotator(roll=roll, pitch=0, yaw=yaw))
        unreal.EditorAssetLibrary.save_loaded_asset(d)
        print("MODIFIED:", a.package_name, mesh.get_name())

    import vibeue, json
    bp = "/Game/Aegis/Characters/Player/BP_AegisPlayer"
    r = vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties",
                         {"instance": {"refPath": bp + ".Default__BP_AegisPlayer_C"}, "values": json.dumps({"FPRigData": rig_path + ".DA_FPRig"})})
    print("player:", r)
    unreal.EditorAssetLibrary.save_asset(bp, False)


run()


def depth_scale():
    rules = unreal.load_asset("/Game/Aegis/Data/DA_WeaponRules")
    rules.set_editor_property("view_model_depth_scale", 0.45)
    unreal.EditorAssetLibrary.save_loaded_asset(rules)
    print("MODIFIED: DA_WeaponRules view_model_depth_scale 0.45")


depth_scale()

# The feel pass (Karahan 21.12.2026) owns the final view offsets, recoil and sights: put them back after the grips above.
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Env/tune_weapon_feel.py", encoding="utf-8").read(), {})
