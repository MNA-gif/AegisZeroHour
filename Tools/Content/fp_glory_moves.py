# GDD §4.8 Glory Kill animation library · the 9 first-person execution moves (3 directions x 3 variations).
# Index = direction * 3 + variation; direction 0 front, 1 back (player behind), 2 air (player comes down from above);
# variation 0 wrist blade, 1 hydraulic fist, 2 weapon stock. Each is 0.8 s (GDD: "sert, hizli, tek kamera hareketi").
# Keys are camera space (X forward, Y right, Z up; cm / degrees). "Target" keys sit at a bone of the enemy (offset in
# camera axes), so the hands follow the body as it flinches. After the Kill event no hand key uses the target (the
# body is a ragdoll then). The wrist blade "enters" a body by sliding back into its housing while the hand pushes on
# (first-person arms are drawn over the world, so a blade cannot vanish inside a head).
# Used by Tools/Content/setup_fp_arms.py (build_glory_kills); can be exec'd in PIE to try keys live:
#   import builtins; builtins.glory_live = True; exec(open(r"<project>/Tools/Content/fp_glory_moves.py").read())

import unreal

D = 0.8   # GDD §4.8 animation length


def _v(t):
    return unreal.Vector(float(t[0]), float(t[1]), float(t[2]))


def hand_rot(side, fingers, palm):
    """Hand bone rotation (camera space) from where the fingers point and where the palm faces.
    Paragon hand bones: right fingers -X, palm +Y; left fingers +X, palm -Y (point-mirrored)."""
    f = _v(fingers).normal()
    p = _v(palm).normal()
    x, y = (f * -1.0, p) if side == "r" else (f, p * -1.0)
    r = unreal.MathLibrary.make_rot_from_xy(x, y)
    return (r.pitch, r.yaw, r.roll)


def pk(t, loc=(0, 0, 0), rot=(0, 0, 0), hide=0.0):
    k = unreal.AegisFPPoseKey()
    k.set_editor_property("time", t)
    k.set_editor_property("location", _v(loc))
    k.set_editor_property("rotation", unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    k.set_editor_property("hide", hide)
    return k


def grip(t, curl=1.0, loc=(0, 0, 0)):
    k = unreal.AegisFPHandKey()
    k.set_editor_property("time", t)
    k.set_editor_property("space", unreal.AegisFPSpace.GRIP)
    k.set_editor_property("location", _v(loc))
    k.set_editor_property("curl", curl)
    return k


def cam(side, t, loc, fingers, palm, curl=1.7):
    k = unreal.AegisFPHandKey()
    k.set_editor_property("time", t)
    k.set_editor_property("space", unreal.AegisFPSpace.CAMERA)
    k.set_editor_property("location", _v(loc))
    p, y, r = hand_rot(side, fingers, palm)
    k.set_editor_property("rotation", unreal.Rotator(roll=r, pitch=p, yaw=y))
    k.set_editor_property("curl", curl)
    return k


def tgt(side, t, bone, off, fingers, palm, curl=1.7):
    k = cam(side, t, off, fingers, palm, curl)
    k.set_editor_property("space", unreal.AegisFPSpace.TARGET)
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


def move(name, target_bone, stand_off, look_pitch, weapon=(), camera=(), right=(), left=(), events=(), blade=()):
    m = unreal.AegisFPMove()
    m.set_editor_property("name", name)
    m.set_editor_property("duration", D)
    m.set_editor_property("target_bone", target_bone)
    m.set_editor_property("stand_off", stand_off)
    m.set_editor_property("look_pitch", look_pitch)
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


def hidden_weapon(t_in=0.1, t_out=0.64):
    """Weapon dropped out of view for the empty-hand moves, raised again at the end."""
    return [pk(0.0), pk(t_in, hide=1.0), pk(t_out, hide=1.0), pk(D)]


# Directions as (fingers, palm) pairs, camera space.
FIST_FWD_R = ((1, -0.1, 0.05), (0, -0.25, -1))       # straight right punch, palm down
FIST_HOOK_R = ((0.8, -0.6, 0.0), (-0.3, -0.4, -1))    # right hook from the side
FIST_DOWN_R = ((0.45, -0.05, -1), (-0.2, -1, 0.1))    # hammer fist down, little finger first
STAB_UP_R = ((0.55, -0.1, 0.85), (0, -1, 0.1))         # blade up under the chin
STAB_FWD_R = ((1, -0.15, 0.05), (0, -0.2, -1))        # blade straight in
STAB_DOWN_R = ((0.35, -0.1, -1), (-0.3, -1, 0))        # blade plunged down
CUT_SIDE_R = ((0.3, 1, 0.25), (0, 0.2, -1))            # blade ripped out to the right
OPEN_L = ((1, 0.3, 0.1), (0.2, 0.2, -1))               # open left hand reaching, palm down
GRAB_NECK_L = ((0.3, 1, 0), (1, 0, 0))                  # left hand round the neck, palm forward
GRAB_TOP_L = ((0.5, 0.4, -0.8), (0, 0, -1))             # left hand over the head from behind / above
GRAB_ARM_L = ((0.2, 0.3, -1), (1, 0.4, 0))              # left hand closing round an upper arm


def build(s):
    """s: dict of sounds (stab, punch, stock, rip, pop) or None values."""
    moves = []

    # ---- 0 FRONT / BLADE: grab the throat, blade up under the chin, rip it out sideways (head comes off)
    moves.append(move(
        "GK_Front_Blade", "head", 52.0, -6.0,
        weapon=hidden_weapon(),
        camera=[pk(0.0), pk(0.12, (0, 0, 0), (1.0, -1.5, 2.5)), pk(0.26, (9, 0, 0), (3.0, 0, -2.0)),
                pk(0.40, (9, 1, 0), (2.0, 1.0, -1.0)), pk(0.47, (11, 4, 0), (1.0, 5.0, -6.0)), pk(0.6, (4, 1, 0), (0, 2, -2)), pk(D)],
        right=[grip(0.0), cam("r", 0.12, (14, 22, -28), *STAB_UP_R), tgt("r", 0.26, "head", (-15, 2, -15), *STAB_UP_R),
               tgt("r", 0.40, "head", (-12, 2, -12), *STAB_UP_R), tgt("r", 0.47, "head", (-10, 26, 4), *CUT_SIDE_R),
               cam("r", 0.58, (30, 34, -8), *CUT_SIDE_R), cam("r", 0.68, (24, 18, -20), *FIST_FWD_R, curl=1.2), grip(0.8)],
        left=[grip(0.0), cam("l", 0.12, (34, -14, -10), *OPEN_L, curl=0.3), tgt("l", 0.22, "neck_01", (-9, -9, -4), *GRAB_NECK_L, curl=1.5),
              tgt("l", 0.44, "neck_01", (-9, -9, -4), *GRAB_NECK_L, curl=1.6), cam("l", 0.56, (34, -20, -16), *OPEN_L, curl=0.6), grip(0.8)],
        blade=[(0.0, 0.0), (0.10, 0.0), (0.17, 1.0), (0.24, 1.0), (0.30, 0.45), (0.40, 0.4), (0.47, 1.0), (0.62, 1.0), (0.74, 0.0)],
        events=[ek(0.26, "Strike", "head", 1.2, s.get("stab")), ek(0.36, "Strike", "neck_01", 0.5),
                ek(0.46, "Gore", "head", 1.4, s.get("rip")), ek(0.46, "Kill", "head", 1.0)]))

    # ---- 1 FRONT / FIST: tear the right arm off, hydraulic cross to the face
    moves.append(move(
        "GK_Front_Fist", "head", 52.0, -6.0,
        weapon=hidden_weapon(),
        camera=[pk(0.0), pk(0.14, (0, 0, 0), (0.5, -4.0, 2.0)), pk(0.30, (-3, -2, 0), (-1.0, -7.0, 5.0)),
                pk(0.40, (-2, 0, 0), (0, 2.0, 1.0)), pk(0.47, (12, 0, 0), (-1.5, 2.5, -4.0)), pk(0.6, (4, 0, 0), (0, 1, -1)), pk(D)],
        left=[grip(0.0), tgt("l", 0.14, "upperarm_r", (-8, -4, 2), *OPEN_L, curl=0.4), tgt("l", 0.22, "upperarm_r", (-4, -2, 0), *GRAB_ARM_L, curl=1.7),
              cam("l", 0.32, (26, -40, -14), *GRAB_ARM_L, curl=1.8), cam("l", 0.46, (18, -34, -30), *GRAB_ARM_L, curl=1.6), grip(0.78)],
        right=[grip(0.0), cam("r", 0.16, (10, 22, -24), *FIST_FWD_R), cam("r", 0.38, (2, 26, -16), *FIST_FWD_R, curl=1.9),
               tgt("r", 0.47, "head", (-19, 0, -2), *FIST_FWD_R, curl=1.9), cam("r", 0.58, (40, 8, -6), *FIST_FWD_R, curl=1.8),
               cam("r", 0.7, (26, 18, -18), *FIST_FWD_R, curl=1.3), grip(0.8)],
        events=[ek(0.22, "Strike", "upperarm_r", 0.6, s.get("punch")), ek(0.31, "Gore", "upperarm_r", 1.3, s.get("rip")),
                ek(0.47, "Strike", "head", 1.6, s.get("punch")), ek(0.47, "Kill", "head", 1.0)]))

    # ---- 2 FRONT / STOCK: butt to the face, re-cock, harder butt through the face
    moves.append(move(
        "GK_Front_Stock", "head", 56.0, -5.0,
        weapon=[pk(0.0), pk(0.10, (-8, 8, -5), (-4, -22, 16)), pk(0.20, (18, 20, 14), (0, 52, 16)), pk(0.28, (14, 18, 12), (0, 48, 14)),
                pk(0.37, (-12, 10, -8), (-6, -30, 22)), pk(0.47, (24, 22, 16), (2, 58, 18)), pk(0.56, (20, 20, 14), (0, 52, 16)), pk(D)],
        camera=[pk(0.0), pk(0.10, (0, 0, 0), (0.6, 1.2, 1.5)), pk(0.20, (5, 0, 0), (-1.8, -2.0, -3.0)), pk(0.37, (0, 0, 0), (0.8, 2.0, 2.5)),
                pk(0.47, (10, 0, 0), (-2.5, -3.0, -5.0)), pk(0.6, (4, 0, 0)), pk(D)],
        events=[ek(0.20, "Strike", "head", 1.0, s.get("stock")), ek(0.47, "Strike", "head", 1.7, s.get("stock")), ek(0.47, "Kill", "head", 1.0)]))

    # ---- 3 BACK / BLADE: hand over the head, pull it back, blade into the neck, then the spine
    moves.append(move(
        "GK_Back_Blade", "neck_01", 50.0, -8.0,
        weapon=hidden_weapon(),
        camera=[pk(0.0), pk(0.14, (0, 0, 0), (1.0, 1.0, 1.5)), pk(0.28, (8, 0, 0), (-1.0, -1.5, -2.5)), pk(0.38, (6, 0, 0), (0.5, 0, 0)),
                pk(0.47, (11, 0, 0), (-2.0, -1.0, -4.0)), pk(0.6, (3, 0, 0)), pk(D)],
        left=[grip(0.0), cam("l", 0.12, (36, -10, 0), *OPEN_L, curl=0.3), tgt("l", 0.2, "head", (-6, -6, 8), *GRAB_TOP_L, curl=1.3),
              tgt("l", 0.44, "head", (-12, -6, 6), *GRAB_TOP_L, curl=1.5), cam("l", 0.56, (34, -16, -12), *OPEN_L, curl=0.6), grip(0.8)],
        right=[grip(0.0), cam("r", 0.14, (8, 22, -20), *STAB_FWD_R), tgt("r", 0.28, "neck_01", (-16, 8, -3), *STAB_FWD_R),
               tgt("r", 0.36, "neck_01", (-13, 8, -3), *STAB_FWD_R), cam("r", 0.40, (16, 24, -18), *STAB_FWD_R),
               tgt("r", 0.47, "spine_03", (-15, 6, 2), *STAB_FWD_R), cam("r", 0.6, (20, 22, -16), *STAB_FWD_R, curl=1.6), grip(0.8)],
        blade=[(0.0, 0.0), (0.10, 0.0), (0.17, 1.0), (0.26, 1.0), (0.31, 0.45), (0.37, 0.45), (0.41, 1.0), (0.45, 1.0),
               (0.50, 0.45), (0.58, 1.0), (0.74, 0.0)],
        events=[ek(0.28, "Strike", "neck_01", 1.2, s.get("stab")), ek(0.47, "Strike", "spine_03", 1.4, s.get("stab")),
                ek(0.47, "Kill", "spine_03", 1.0)]))

    # ---- 4 BACK / FIST: grab the collar, hammer fist on the back of the head, second one pops it
    moves.append(move(
        "GK_Back_Fist", "head", 50.0, -8.0,
        weapon=hidden_weapon(),
        camera=[pk(0.0), pk(0.14, (0, 0, 4), (2.0, 1.0, 1.5)), pk(0.24, (6, 0, -2), (-3.0, -1.0, -2.0)), pk(0.36, (0, 0, 4), (2.5, 1.0, 2.0)),
                pk(0.47, (9, 0, -4), (-5.0, -1.0, -4.0)), pk(0.6, (3, 0, 0)), pk(D)],
        left=[grip(0.0), cam("l", 0.12, (34, -12, -6), *OPEN_L, curl=0.3), tgt("l", 0.2, "neck_01", (-8, -7, -3), *GRAB_NECK_L, curl=1.6),
              tgt("l", 0.46, "neck_01", (-8, -7, -3), *GRAB_NECK_L, curl=1.7), cam("l", 0.58, (30, -18, -16), *OPEN_L, curl=0.6), grip(0.8)],
        right=[grip(0.0), cam("r", 0.14, (12, 16, 12), *FIST_DOWN_R), tgt("r", 0.24, "head", (-13, 2, 8), *FIST_DOWN_R, curl=1.9),
               cam("r", 0.36, (14, 18, 16), *FIST_DOWN_R, curl=1.9), tgt("r", 0.47, "head", (-11, 1, 6), *FIST_DOWN_R, curl=1.9),
               cam("r", 0.58, (34, 8, -16), *FIST_DOWN_R, curl=1.7), cam("r", 0.7, (24, 18, -20), *FIST_FWD_R, curl=1.3), grip(0.8)],
        events=[ek(0.24, "Strike", "head", 1.1, s.get("punch")), ek(0.47, "Gore", "head", 1.8, s.get("pop")), ek(0.47, "Kill", "head", 1.0)]))

    # ---- 5 BACK / STOCK: butt to the back of the head, then a chop down onto the neck
    moves.append(move(
        "GK_Back_Stock", "head", 54.0, -8.0,
        weapon=[pk(0.0), pk(0.10, (-8, 8, -5), (-4, -22, 16)), pk(0.21, (18, 18, 14), (0, 52, 16)), pk(0.29, (14, 16, 12), (0, 48, 14)),
                pk(0.37, (-6, 8, 14), (-20, -24, 26)), pk(0.47, (20, 18, 8), (12, 54, 14)), pk(0.56, (16, 18, 8), (8, 50, 14)), pk(D)],
        camera=[pk(0.0), pk(0.10, (0, 0, 0), (0.6, 1.2, 1.5)), pk(0.21, (5, 0, 0), (-1.8, -2.0, -3.0)), pk(0.37, (0, 0, 3), (1.5, 2.0, 2.5)),
                pk(0.47, (9, 0, -3), (-4.0, -2.0, -4.0)), pk(0.6, (3, 0, 0)), pk(D)],
        events=[ek(0.21, "Strike", "head", 1.1, s.get("stock")), ek(0.47, "Strike", "neck_01", 1.7, s.get("stock")), ek(0.47, "Kill", "neck_01", 1.0)]))

    # ---- 6 AIR / BLADE: drop onto the enemy, blade plunged down behind the collarbone, torn out
    AIR_CAM = [pk(0.0, (-6, 0, 30), (-10.0, 0, 0)), pk(0.17, (0, 0, -8), (4.0, 0, 0))]
    moves.append(move(
        "GK_Air_Blade", "neck_01", 46.0, -24.0,
        weapon=hidden_weapon(0.06, 0.64),
        camera=AIR_CAM + [pk(0.21, (6, 0, -10), (-2.0, 0, -3.0)), pk(0.36, (4, 0, -4), (1.0, 2.0, 1.0)),
                          pk(0.42, (6, 3, 0), (-1.0, 4.0, -4.0)), pk(0.58, (2, 0, 0)), pk(D)],
        right=[grip(0.0), cam("r", 0.08, (18, 16, 16), *STAB_DOWN_R), tgt("r", 0.20, "neck_01", (-6, 5, 17), *STAB_DOWN_R),
               tgt("r", 0.36, "neck_01", (-6, 5, 14), *STAB_DOWN_R), cam("r", 0.44, (28, 30, 4), *CUT_SIDE_R),
               cam("r", 0.6, (22, 22, -16), *FIST_FWD_R, curl=1.4), grip(0.8)],
        left=[grip(0.0), cam("l", 0.08, (30, -12, 6), *OPEN_L, curl=0.3), tgt("l", 0.18, "head", (-6, -8, 8), *GRAB_TOP_L, curl=1.4),
              tgt("l", 0.40, "head", (-8, -8, 8), *GRAB_TOP_L, curl=1.6), cam("l", 0.54, (32, -18, -14), *OPEN_L, curl=0.6), grip(0.8)],
        blade=[(0.0, 0.0), (0.05, 0.0), (0.12, 1.0), (0.18, 1.0), (0.24, 0.4), (0.36, 0.4), (0.44, 1.0), (0.6, 1.0), (0.74, 0.0)],
        events=[ek(0.20, "Strike", "neck_01", 1.5, s.get("stab")), ek(0.30, "Strike", "spine_03", 0.6),
                ek(0.43, "Kill", "neck_01", 1.0), ek(0.43, "Strike", "neck_01", 1.0, s.get("rip"))]))

    # ---- 7 AIR / FIST: come down with a hammer fist on the head, second blow crushes it
    moves.append(move(
        "GK_Air_Fist", "head", 46.0, -24.0,
        weapon=hidden_weapon(0.06, 0.64),
        camera=AIR_CAM + [pk(0.21, (6, 0, -12), (-3.0, 0, -2.0)), pk(0.34, (0, 0, 2), (2.0, 1.0, 2.0)),
                          pk(0.45, (8, 0, -6), (-5.0, -1.0, -4.0)), pk(0.6, (2, 0, 0)), pk(D)],
        right=[grip(0.0), cam("r", 0.08, (16, 12, 22), *FIST_DOWN_R, curl=1.9), tgt("r", 0.20, "head", (-6, 1, 11), *FIST_DOWN_R, curl=1.9),
               cam("r", 0.34, (16, 14, 20), *FIST_DOWN_R, curl=1.9), tgt("r", 0.45, "head", (-5, 1, 9), *FIST_DOWN_R, curl=1.9),
               cam("r", 0.58, (34, 8, -18), *FIST_DOWN_R, curl=1.7), cam("r", 0.7, (24, 18, -20), *FIST_FWD_R, curl=1.3), grip(0.8)],
        left=[grip(0.0), cam("l", 0.08, (28, -14, 4), *OPEN_L, curl=0.3), tgt("l", 0.18, "upperarm_r", (-6, -4, 4), *GRAB_ARM_L, curl=1.6),
              tgt("l", 0.44, "upperarm_r", (-6, -4, 4), *GRAB_ARM_L, curl=1.7), cam("l", 0.56, (30, -18, -16), *OPEN_L, curl=0.6), grip(0.8)],
        events=[ek(0.20, "Strike", "head", 1.6, s.get("punch")), ek(0.45, "Gore", "head", 2.0, s.get("pop")), ek(0.45, "Kill", "head", 1.0)]))

    # ---- 8 AIR / STOCK: come down butt-first on the head, then a second slam
    moves.append(move(
        "GK_Air_Stock", "head", 48.0, -22.0,
        weapon=[pk(0.0), pk(0.07, (-14, -6, 30), (55, -10, 0)), pk(0.20, (4, -8, 14), (62, -8, 0)), pk(0.30, (-6, -8, 26), (55, -10, 0)),
                pk(0.44, (8, -8, 10), (66, -6, 0)), pk(0.54, (4, -6, 12), (60, -6, 0)), pk(D)],
        camera=AIR_CAM + [pk(0.21, (6, 0, -12), (-3.0, 0, -3.0)), pk(0.32, (0, 0, 2), (2.0, 0, 2.0)),
                          pk(0.44, (8, 0, -6), (-5.0, 0, -4.0)), pk(0.6, (2, 0, 0)), pk(D)],
        events=[ek(0.20, "Strike", "head", 1.6, s.get("stock")), ek(0.44, "Strike", "head", 1.8, s.get("stock")), ek(0.44, "Kill", "head", 1.0)]))
    return moves


def sounds():
    out = {}
    for key, name in (("stab", "SFX_Glory_Stab"), ("punch", "SFX_Glory_Punch"), ("stock", "SFX_Glory_StockHit"),
                      ("rip", "SFX_Glory_Rip"), ("pop", "SFX_Glory_HeadPop")):
        out[key] = unreal.load_asset("/Game/Aegis/Audio/SFX/" + name)
    return out


import builtins
if getattr(builtins, "glory_live", False):
    rig = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
    rig.set_editor_property("glory_kills", build(sounds()))
    print("glory moves set live:", len(rig.get_editor_property("glory_kills")))
