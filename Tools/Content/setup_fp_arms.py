import unreal, math
# GDD §4.8 Glory Kill animations · first-person arms (Karahan 13.12.2026: the main character's arms must be visible,
# the weapon must move, melee = stock bash). Builds /Game/Aegis/Data/DA_FPRig (UAegisFPRigData), sets hand grips on
# every weapon data and puts DA_FPRig on BP_AegisPlayer. Safe to run again.
#
# Hand grips come from Murdock's own Idle hold: the hand pose relative to his gun bone, carried over to our weapon
# models (gun -Z = barrel -> model +Y, gun -Y = up -> model +Z, gun X -> model -X), then moved so the knuckles sit on
# each model's pistol grip / handguard.

# Arms: Belica's heavy-armour suit (two armoured human hands; Murdock's right hand is a machine fused to his gun and
# breaks apart once the gun is hidden). Finger curl comes from her rifle idle; the grip-hand angle from Murdock's
# rifle hold (same Paragon bone frames).
ARMS = "/Game/ParagonLtBelica/Characters/Heroes/Belica/Skins/HeavyArmor/Meshes/Belica_HeavyArmor"
GRIP_ANIM = "/Game/ParagonLtBelica/Characters/Heroes/Belica/Animations/Idle"
IDLE = "/Game/ParagonMurdock/Characters/Heroes/Murdock/Animations/Idle"

# Knuckle-line centre targets on each model (model space, cm; X = model left, Y = barrel, Z = up) and the left hand's
# finger direction (wrist -> knuckles). The right hand keeps Murdock's own pistol-grip rotation; the left hand is laid
# under the handguard: palm up, fingers wrapping the far (right) side, index finger toward the muzzle.
# Measured from the meshes (4 cm slices): rifle grip y -24..-12, magazine -8..3 (z to -18), handguard 3..23 (z -4.3
# bottom); shotgun grip -14..-6, drum -2..13 (x +-9.4, z to -22), pump 13..29 (z -4.5); pistol grip -12..-4 (z -12.8).
PROFILES = {
    "SM_Rifle": {"right": (-1.5, -16.5, -8.0), "left": (-2.5, 14.0, -5.5), "left_dir": (-0.75, 0.3, 0.45), "mag": (1.0, -3.0, -16.0), "pistol": False},
    "SM_Shotgun": {"right": (-1.5, -8.0, -8.0), "left": (-3.0, 26.0, -5.5), "left_dir": (-0.75, 0.3, 0.45), "mag": (9.0, 6.0, -14.0), "pistol": False},
    "SM_Pistol": {"right": (-1.5, -5.5, -6.5), "left": (3.0, -3.5, -9.5), "left_dir": (-0.1, 0.9, -0.4), "left_up": (0, 0, -1), "mag": (0.5, -9.0, -15.0), "pistol": True},
}

HIDDEN = ["head", "neck_01", "thigh_l", "thigh_r", "weapon", "weapon_l", "binoculars", "pistol", "pistol_holster",
          "smg_butt", "smg_clip", "hologram", "datapad", "hair_ponytail_01", "collar_mid", "collar_l", "collar_r"]
MESH_SCALE = 1.0

# Where each model sits in front of the camera (cm; yaw -90 = barrel forward). High enough that the grip hand shows in
# the bottom-right corner, the support hand under the handguard.
VIEW = {
    "SM_Rifle": ((62, 13, -11), -94),
    "SM_Shotgun": ((54, 14, -12), -97),
    "SM_Pistol": ((48, 10, -10), -94),
}


def gun_to_model(v):
    return unreal.Vector(-v.x, -v.z, -v.y)


def hand_knuckles(side):
    """Knuckle-line centre in the hand bone's own space (reference pose)."""
    m = unreal.load_asset(ARMS)
    ref = unreal.AnimPoseExtensions.get_reference_pose(m.skeleton)
    W = unreal.AnimPoseSpaces.WORLD
    h = unreal.AnimPoseExtensions.get_bone_pose(ref, "hand_" + side, W)
    ks = [h.inverse_transform_location(unreal.AnimPoseExtensions.get_bone_pose(ref, f + "_01_" + side, W).translation) for f in ("index", "middle", "pinky")]
    return unreal.Vector(sum(k.x for k in ks) / 3, sum(k.y for k in ks) / 3, sum(k.z for k in ks) / 3)


def murdock_hold_rotation():
    idle = unreal.load_asset(IDLE)
    pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(idle, 0.0, unreal.AnimPoseEvaluationOptions())
    W = unreal.AnimPoseSpaces.WORLD
    gun = unreal.AnimPoseExtensions.get_bone_pose(pose, "gun", W)
    r = unreal.AnimPoseExtensions.get_bone_pose(pose, "hand_r", W).make_relative(gun).rotation.rotator()
    return unreal.MathLibrary.make_rot_from_xz(gun_to_model(r.get_forward_vector()), gun_to_model(r.get_up_vector()))


def hand_at(knuckles_target, rot, k_local):
    """Hand bone transform whose knuckle centre lands on the target (the rig draws the arms MESH_SCALE larger)."""
    off = unreal.MathLibrary.greater_greater_vector_rotator(k_local, rot) * MESH_SCALE
    return unreal.Transform(unreal.Vector(*knuckles_target) - off, rot, unreal.Vector(1, 1, 1))


def left_rotation(finger_dir, up=(0, -1, 0)):
    # left hand bone: X = fingers, -Z = index side, -Y = palm. Rifles: index toward the muzzle (+Y) -> local Z = -Y
    # model, palm up under the handguard. Pistol: index side up (local Z = -Z), palm on the grip's left side.
    f = unreal.Vector(*finger_dir)
    f.normalize()
    return unreal.MathLibrary.make_rot_from_xz(f, unreal.Vector(*up))


def grips_for(mesh_name, hold):
    prof = PROFILES.get(mesh_name)
    if not prof:
        return None
    kr, kl = hold["kr"], hold["kl"]
    right = hand_at(prof["right"], hold["rr"], kr)
    lrot = left_rotation(prof["left_dir"], prof.get("left_up", (0, -1, 0)))
    left = hand_at(prof["left"], lrot, kl)
    mag = hand_at(prof["mag"], left_rotation((-0.2, 0.2, 0.95)), kl)   # fingers up into the magazine well
    return right, left, mag, prof["pistol"]


def murdock_hold():
    return {"rr": murdock_hold_rotation(), "kr": hand_knuckles("r"), "kl": hand_knuckles("l")}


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
    # Stock bash: weapon pulled back-right, then turned sideways and driven forward-left so the stock leads, hold, recover.
    return move("Melee", 0.52,
                weapon=[pk(0.0), pk(0.09, (-6, 6, -3), (-6, -18, 20)), pk(0.16, (22, -9, 5), (8, 72, -25)), pk(0.24, (20, -8, 4), (6, 68, -22)),
                        pk(0.52)],
                camera=[pk(0.0), pk(0.09, (0, 0, 0), (0.6, 1.2, 1.5)), pk(0.17, (3, 0, 0), (-1.8, -2.4, -3.5)), pk(0.52)],
                events=[ek(0.16, "Strike")])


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


def run():
    hold = murdock_hold()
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
    rig.set_editor_property("collapse_bones", ["spine_01"])
    rig.set_editor_property("keep_bones", ["clavicle_l", "clavicle_r"])
    rig.set_editor_property("melee_move", melee_move())
    rig.set_editor_property("reload_move", reload_move(False))
    rig.set_editor_property("pistol_reload_move", reload_move(True))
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
        vo, yaw = VIEW[mesh.get_name()]
        d.set_editor_property("view_offset", unreal.Vector(*vo))
        d.set_editor_property("view_rotation", unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        unreal.EditorAssetLibrary.save_loaded_asset(d)
        print("MODIFIED:", a.package_name, mesh.get_name())

    import vibeue, json
    bp = "/Game/Aegis/Characters/Player/BP_AegisPlayer"
    r = vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties",
                         {"instance": {"refPath": bp + ".Default__BP_AegisPlayer_C"}, "values": json.dumps({"FPRigData": rig_path + ".DA_FPRig"})})
    print("player:", r)
    unreal.EditorAssetLibrary.save_asset(bp, False)


run()
