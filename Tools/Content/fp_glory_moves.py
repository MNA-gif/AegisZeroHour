# GDD §4.8 Glory Kill animation library · the 9 first-person execution moves (3 directions x 3 variations).
# Index = direction * 3 + variation; direction 0 front, 1 back (player behind), 2 air (player comes down from above);
# back / air: variation 0 wrist blade, 1 bare hands, 2 weapon stock. Front (GDD 18.8): head rip, arm rip, hydraulic fist.
# 0.8 .. 1.1 s each. "body" keys pull the enemy's model along with the hands (FAegisFPMove::Body).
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


def move(name, target_bone, stand_off, look_pitch, weapon=(), camera=(), right=(), left=(), events=(), blade=(), body=(), duration=D, hold=None):
    m = unreal.AegisFPMove()
    m.set_editor_property("name", name)
    m.set_editor_property("duration", duration)
    m.set_editor_property("body", list(body))
    if hold:
        m.set_editor_property("hold_offset", _v(hold))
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


def ft(t, loc, bone=None, slam=False):
    """The player's right boot (GDD 19.9). loc = sole, X forward / Y right / Z up in the flat view direction; from the bone, or
    from the player's feet. slam: it speeds up into this key instead of easing."""
    k = unreal.AegisFPHandKey()
    k.set_editor_property("time", t)
    k.set_editor_property("space", unreal.AegisFPSpace.TARGET if bone else unreal.AegisFPSpace.CAMERA)
    if bone:
        k.set_editor_property("bone", bone)
    k.set_editor_property("location", _v(loc))
    k.set_editor_property("curl", 2.0 if slam else 1.0)
    return k


def sk(t, v):
    s = unreal.AegisFPScalarKey()
    s.set_editor_property("time", t)
    s.set_editor_property("value", v)
    return s


def floor(m, direction, foot=(), room=0.0, follow=(), distance=45.0, bone="head"):
    """GDD 19.9 fields of a move: direction 0 front / 1 back / 2 air, boot keys, floor room, the walk after the falling body."""
    m.set_editor_property("direction", direction)
    m.set_editor_property("foot", list(foot))
    m.set_editor_property("floor_room", room)
    m.set_editor_property("follow", [sk(t, v) for t, v in follow])
    m.set_editor_property("follow_distance", distance)
    m.set_editor_property("follow_bone", bone)
    return m


def hidden_weapon(t_in=0.1, t_out=0.64, end=D):
    """Weapon dropped out of view for the empty-hand moves, raised again at the end."""
    return [pk(0.0), pk(t_in, hide=1.0), pk(t_out, hide=1.0), pk(end)]


# Directions as (fingers, palm) pairs, camera space.
FIST_FWD_R = ((1, -0.1, 0.05), (0, -0.25, -1))       # straight right punch, palm down
FIST_HOOK_R = ((0.8, -0.6, 0.0), (-0.3, -0.4, -1))    # right hook from the side
FIST_DOWN_R = ((0.45, -0.05, -1), (-0.2, -1, 0.1))    # hammer fist down, little finger first
STAB_UP_R = ((0.55, -0.1, 0.85), (0, -1, 0.1))         # blade up under the chin
STAB_FWD_R = ((1, -0.15, 0.05), (0, -0.2, -1))        # blade straight in
STAB_DOWN_R = ((0.35, -0.1, -1), (-0.3, -1, 0))        # blade plunged down
# Air moves: the camera looks down at the target bone (in the centre), so a straight camera-space thrust goes down into it.
CUT_SIDE_R = ((0.3, 1, 0.25), (0, 0.2, -1))            # blade ripped out to the right
OPEN_L = ((1, 0.3, 0.1), (0.2, 0.2, -1))               # open left hand reaching, palm down
GRAB_NECK_L = ((0.3, 1, 0), (1, 0, 0))                  # left hand round the neck, palm forward
GRAB_TOP_L = ((0.5, 0.4, -0.8), (0, 0, -1))             # left hand over the head from behind / above
GRAB_ARM_L = ((0.2, 0.3, -1), (1, 0.4, 0))              # left hand closing round an upper arm
HAIR_L = ((0.75, 0.35, -0.55), (0.15, 0.1, -1))         # left hand sunk into the hair / helmet from the front, palm down
HEAD_R = ((1, -0.15, 0.25), (0, -1, 0))                # flat right hand on the right side of the head
HEAD_L = ((1, 0.15, 0.25), (0, 1, 0))                  # flat left hand on the left side of the head
PUSH_R = ((0.35, -0.1, 0.95), (1, 0, -0.2))            # right palm planted on the chest
CARRY_L = ((0.5, 0.45, -0.75), (0.1, 0.2, -1))         # left fist holding something up by the hair
CLUB_L = ((0.9, 0.35, 0.1), (0.2, 0.2, -1))            # left fist swinging a torn-off arm


def build(s):
    """s: dict of sounds (stab, punch, stock, rip, pop) or None values."""
    moves = []

    # ---- 0 FRONT / HEAD RIP (GDD §18.8 #1): hand in the hair, fist in the chest, palm on the chest, the head is torn off
    #      upwards, held up in front of the eyes, the body kicked away, the head thrown aside
    moves.append(move(
        "GK_Front_HeadRip", "head", 56.0, -5.0, duration=1.1, hold=(3, 4, -12),
        weapon=hidden_weapon(0.1, 0.92, 1.1),
        body=[pk(0.0), pk(0.14), pk(0.22, (-6, -2, 0), (10, 0, -4)), pk(0.33, (9, 0, -2), (-9, 0, 3)), pk(0.42, (0, 0, -3), (3, 0, -3)),
              pk(0.50, (0, 1, -1), (5, 2, 3)), pk(0.57, (1, -1, -2), (2, -2, -4)), pk(0.63, (0, 0, 1), (6, 2, 3)), pk(0.67, (8, 0, -6), (-7, 0, 0)),
              pk(0.82, (12, 0, -10), (-9, 0, 4)), pk(1.1, (12, 0, -10), (-9, 0, 4))],
        camera=[pk(0.0), pk(0.14, (0, 0, 0), (0.5, 2.0, 1.5)), pk(0.22, (2, 0, 0), (-1.5, -1.0, -2.5)), pk(0.33, (8, 0, -2), (-2.5, -2.0, -4.0)),
                pk(0.42, (3, 0, 0), (0, 1.0, 1.0)), pk(0.50, (5, 0, -1), (-1.5, 0.6, 2.5)), pk(0.57, (6, 0, -2), (-2.0, -0.8, -2.0)), pk(0.63, (6, 0, -2), (-1.0, 0.5, 2.0)),
                pk(0.69, (-7, 0, 3), (5.0, -2.0, -5.0)), pk(0.82, (-3, 0, 1), (1.5, -2.0, -2.0)), pk(0.95, (0, 0, 0), (0, -3.0, 2.0)), pk(1.1)],
        left=[grip(0.0), cam("l", 0.12, (34, -10, 4), *OPEN_L, curl=0.2), tgt("l", 0.21, "head", (-7, -4, 15), *HAIR_L, curl=1.3),
              tgt("l", 0.62, "head", (-8, -4, 16), *HAIR_L, curl=1.7), cam("l", 0.69, (38, -9, 12), *CARRY_L, curl=1.8),
              cam("l", 0.80, (36, -8, 7), *CARRY_L, curl=1.8), cam("l", 0.90, (34, -10, 6), *CARRY_L, curl=1.8),
              cam("l", 0.96, (40, -30, 2), *CARRY_L, curl=0.6), grip(1.1)],
        right=[grip(0.0), cam("r", 0.14, (8, 24, -20), *FIST_FWD_R, curl=1.9), cam("r", 0.24, (4, 25, -18), *FIST_FWD_R, curl=1.9),
               tgt("r", 0.33, "spine_03", (-17, 4, 4), *FIST_FWD_R, curl=1.9), cam("r", 0.38, (22, 16, -20), *FIST_FWD_R, curl=1.2),
               tgt("r", 0.45, "spine_03", (-15, 7, 9), *PUSH_R, curl=0.4), tgt("r", 0.67, "spine_03", (-15, 7, 9), *PUSH_R, curl=0.4),
               cam("r", 0.74, (26, 20, -20), *PUSH_R, curl=0.6), cam("r", 0.82, (46, 12, -18), *PUSH_R, curl=0.4), cam("r", 0.94, (24, 20, -24), *FIST_FWD_R, curl=1.2), grip(1.1)],
        events=[ek(0.21, "Strike", "head", 0.3, s.get("grab")), ek(0.33, "Strike", "spine_03", 1.2, s.get("punch")),
                ek(0.50, "Strike", "neck_01", 0.7, s.get("crack")), ek(0.59, "Strike", "neck_01", 0.9, s.get("crack")),
                ek(0.66, "Grab", "head", 1.6, s.get("rip")), ek(0.82, "Kill", "spine_03", 1.0, s.get("punch")), ek(0.95, "Throw")]))

    # ---- 1 FRONT / ARM RIP (GDD §18.8 #4): the arm is twisted out of its shoulder, then the enemy is clubbed with it
    moves.append(move(
        "GK_Front_ArmRip", "head", 58.0, -7.0, duration=1.05, hold=(14, 5, 8),
        weapon=hidden_weapon(0.1, 0.88, 1.05),
        body=[pk(0.0), pk(0.16), pk(0.24, (-5, 0, 0), (6, -8, -6)), pk(0.34, (0, 2, -2), (2, 10, 5)), pk(0.41, (-3, -3, -3), (6, -16, -10)),
              pk(0.48, (6, 5, -4), (-6, 14, 8)), pk(0.62, (2, 2, -6), (4, 6, 6)), pk(0.70, (12, 10, -8), (-10, 24, 16)), pk(1.05, (12, 10, -8), (-10, 24, 16))],
        camera=[pk(0.0), pk(0.14, (0, 0, 0), (0.5, -3.0, 1.0)), pk(0.24, (4, -2, 0), (-1.5, -4.0, -2.0)), pk(0.34, (4, -3, -1), (-1.0, -5.0, 3.0)),
                pk(0.41, (2, -4, -1), (0, -7.0, -3.0)), pk(0.48, (-6, -2, 2), (3.0, -4.0, 6.0)), pk(0.60, (-2, 0, 1), (1.0, -8.0, 3.0)),
                pk(0.70, (11, 2, -2), (-3.0, 7.0, -7.0)), pk(0.84, (4, 1, 0), (-1.0, 3.0, -2.0)), pk(1.05)],
        left=[grip(0.0), cam("l", 0.12, (34, -16, -12), *OPEN_L, curl=0.3), tgt("l", 0.22, "upperarm_r", (-8, -6, -8), *GRAB_ARM_L, curl=1.7),
              tgt("l", 0.46, "upperarm_r", (-9, -7, -9), *GRAB_ARM_L, curl=1.8), cam("l", 0.52, (30, -30, -2), *CLUB_L, curl=1.8),
              cam("l", 0.62, (22, -36, 8), *CLUB_L, curl=1.8), cam("l", 0.70, (50, -6, -4), *CLUB_L, curl=1.8), cam("l", 0.80, (44, 16, -16), *CLUB_L, curl=1.6),
              cam("l", 0.88, (30, -4, -26), *CLUB_L, curl=0.5), grip(1.05)],
        right=[grip(0.0), cam("r", 0.16, (22, 18, -16), *PUSH_R, curl=0.5), tgt("r", 0.26, "spine_03", (-15, 6, 14), *PUSH_R, curl=0.5),
               tgt("r", 0.46, "spine_03", (-15, 6, 14), *PUSH_R, curl=0.6), cam("r", 0.56, (22, 22, -22), *FIST_FWD_R, curl=1.6),
               cam("r", 0.86, (20, 20, -26), *FIST_FWD_R, curl=1.3), grip(1.05)],
        events=[ek(0.22, "Strike", "upperarm_r", 0.3, s.get("grab")), ek(0.36, "Strike", "upperarm_r", 0.8, s.get("crack")),
                ek(0.47, "Grab", "upperarm_r", 1.4, s.get("rip")), ek(0.70, "Strike", "head", 1.6, s.get("punch")), ek(0.70, "Gore", "head", 1.8, s.get("pop")),
                ek(0.72, "Kill", "head", 1.0), ek(0.84, "Throw")]))

    # ---- 2 FRONT / HYDRAULIC FIST (GDD §18.8 #2): pulled in by the collar, the piston fist goes through the face
    moves.append(move(
        "GK_Front_HydraulicFist", "head", 56.0, -5.0, duration=0.9,
        weapon=hidden_weapon(0.1, 0.74, 0.9),
        body=[pk(0.0), pk(0.13), pk(0.22, (-7, 0, 0), (11, 0, 0)), pk(0.38, (-4, 0, -2), (8, -3, -3)), pk(0.44, (-9, 0, -2), (13, 0, 0)),
              pk(0.50, (12, 0, 0), (-16, 0, 4)), pk(0.9, (12, 0, 0), (-16, 0, 4))],
        camera=[pk(0.0), pk(0.13, (0, 0, 0), (0, 3.0, 1.0)), pk(0.22, (2, 0, 0), (0, 4.0, 2.0)), pk(0.40, (-7, 2, 0), (1.5, 8.0, 5.0)),
                pk(0.49, (15, -1, -1), (-3.0, -4.0, -6.0)), pk(0.58, (10, 0, 0), (-1.5, -3.0, -4.0)), pk(0.72, (2, 0, 0), (0, -1, -1)), pk(0.9)],
        left=[grip(0.0), cam("l", 0.11, (34, -12, -10), *OPEN_L, curl=0.3), tgt("l", 0.20, "neck_01", (-9, -5, -10), *GRAB_NECK_L, curl=1.8),
              tgt("l", 0.47, "neck_01", (-9, -5, -10), *GRAB_NECK_L, curl=1.9), cam("l", 0.60, (30, -22, -18), *OPEN_L, curl=0.6), grip(0.9)],
        right=[grip(0.0), cam("r", 0.16, (10, 25, -20), *FIST_FWD_R, curl=1.9), cam("r", 0.30, (0, 28, -14), *FIST_FWD_R, curl=2.0),
               cam("r", 0.42, (-6, 29, -12), *FIST_FWD_R, curl=2.0), tgt("r", 0.49, "head", (-6, 1, 6), *FIST_FWD_R, curl=2.0),
               cam("r", 0.58, (58, 2, -2), *FIST_FWD_R, curl=2.0), cam("r", 0.72, (30, 18, -18), *FIST_FWD_R, curl=1.4), grip(0.9)],
        events=[ek(0.20, "Strike", "neck_01", 0.2, s.get("grab")), ek(0.30, "Sound", "None", 1.0, s.get("charge")),
                ek(0.485, "Strike", "head", 1.8, s.get("punch")), ek(0.49, "Gore", "head", 2.2, s.get("pop")), ek(0.50, "Kill", "head", 1.0)]))

    # ---- 3 BACK / BLADE: hand over the head, pull it back, blade into the neck, then the spine
    moves.append(move(
        "GK_Back_Blade", "neck_01", 50.0, -8.0,
        weapon=hidden_weapon(),
        body=[pk(0.0), pk(0.14), pk(0.21, (-5, 0, 0), (9, 0, 0)), pk(0.28, (3, 0, -1), (-4, 4, 2)), pk(0.38, (-3, 0, -3), (7, 0, 0)), pk(0.47, (6, 0, -6), (-9, 5, 4)), pk(0.8, (6, 0, -6), (-9, 5, 4))],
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

    # ---- 4 BACK / NECK TEAR: both hands on the head from behind, twisted once, twisted back, torn off
    moves.append(move(
        "GK_Back_NeckTear", "head", 64.0, -7.0, duration=1.0, hold=(3, 5, -12),
        weapon=hidden_weapon(0.1, 0.84, 1.0),
        body=[pk(0.0), pk(0.14), pk(0.22, (-3, 0, 0), (5, 0, 0)), pk(0.33, (-2, 0, -2), (4, 26, 5)), pk(0.40, (-2, 0, -2), (4, 20, 3)),
              pk(0.48, (-2, 0, -3), (4, -34, -6)), pk(0.55, (-3, 0, -1), (6, -26, -3)), pk(0.60, (8, 0, -8), (-9, -20, 0)), pk(1.0, (12, 0, -12), (-12, -20, 0))],
        camera=[pk(0.0), pk(0.14), pk(0.22, (3, 0, 0), (-1, 0, 0)), pk(0.33, (4, 0, 0), (-1.0, 3.0, 5.0)), pk(0.48, (5, 0, 0), (-1.5, -4.0, -7.0)),
                pk(0.55, (6, 0, -2), (-2.5, -2.0, -4.0)), pk(0.62, (-7, 0, 3), (5.0, -1.0, 3.0)), pk(0.80, (-2, 0, 0), (1.0, -2.0, 1.0)), pk(1.0)],
        left=[grip(0.0), cam("l", 0.12, (34, -16, 0), *HEAD_L, curl=0.2), tgt("l", 0.20, "head", (-4, -11, 8), *HEAD_L, curl=0.6),
              tgt("l", 0.33, "head", (-9, -9, 9), *HEAD_L, curl=0.7), tgt("l", 0.48, "head", (3, -11, 10), *HEAD_L, curl=0.8),
              tgt("l", 0.56, "head", (-6, -7, 15), *HAIR_L, curl=1.6), cam("l", 0.62, (38, -9, 12), *CARRY_L, curl=1.8), cam("l", 0.80, (35, -9, 6), *CARRY_L, curl=1.8),
              cam("l", 0.87, (40, -30, 2), *CARRY_L, curl=0.6), grip(1.0)],
        right=[grip(0.0), cam("r", 0.12, (34, 18, 0), *HEAD_R, curl=0.2), tgt("r", 0.20, "head", (-4, 11, 8), *HEAD_R, curl=0.6),
               tgt("r", 0.33, "head", (3, 11, 10), *HEAD_R, curl=0.8), tgt("r", 0.48, "head", (-9, 9, 9), *HEAD_R, curl=0.7),
               tgt("r", 0.57, "neck_01", (-10, 9, -4), *PUSH_R, curl=0.5), cam("r", 0.66, (30, 20, -18), *PUSH_R, curl=0.5),
               cam("r", 0.84, (24, 20, -24), *FIST_FWD_R, curl=1.2), grip(1.0)],
        events=[ek(0.20, "Strike", "head", 0.2, s.get("grab")), ek(0.32, "Strike", "neck_01", 0.5, s.get("crack")), ek(0.47, "Strike", "neck_01", 0.9, s.get("crack")),
                ek(0.59, "Grab", "head", 1.6, s.get("rip")), ek(0.70, "Kill", "spine_03", 1.0), ek(0.87, "Throw")]))

    # ---- 5 BACK / STOCK: butt to the back of the head, then a chop down onto the neck
    moves.append(move(
        "GK_Back_Stock", "head", 66.0, -8.0,
        weapon=[pk(0.0), pk(0.10, (-8, 8, -5), (-4, -22, 16)), pk(0.21, (18, 18, 14), (0, 52, 16)), pk(0.29, (14, 16, 12), (0, 48, 14)),
                pk(0.37, (-6, 8, 14), (-20, -24, 26)), pk(0.47, (20, 18, 8), (12, 54, 14)), pk(0.56, (16, 18, 8), (8, 50, 14)), pk(D)],
        body=[pk(0.0), pk(0.16), pk(0.22, (8, 0, 0), (-10, -8, -5)), pk(0.36, (4, 0, -6), (-4, -4, -2)), pk(0.48, (10, 0, -16), (-22, 6, 6)), pk(0.8, (10, 0, -16), (-22, 6, 6))],
        camera=[pk(0.0), pk(0.10, (0, 0, 0), (0.6, 1.2, 1.5)), pk(0.21, (5, 0, 0), (-1.8, -2.0, -3.0)), pk(0.37, (0, 0, 3), (1.5, 2.0, 2.5)),
                pk(0.47, (9, 0, -3), (-4.0, -2.0, -4.0)), pk(0.6, (3, 0, 0)), pk(D)],
        events=[ek(0.21, "Strike", "head", 1.1, s.get("stock")), ek(0.47, "Strike", "neck_01", 1.7, s.get("stock")), ek(0.47, "Kill", "neck_01", 1.0)]))

    # ---- 6 AIR / BLADE: drop onto the enemy, blade plunged down behind the collarbone, torn out
    AIR_CAM = [pk(0.0, (-6, 0, 30), (-10.0, 0, 0)), pk(0.17, (0, 0, -8), (4.0, 0, 0))]
    moves.append(move(
        "GK_Air_Blade", "neck_01", 64.0, 0.0,
        weapon=hidden_weapon(0.06, 0.64),
        body=[pk(0.0), pk(0.16), pk(0.22, (2, 0, -18), (10, 0, 5)), pk(0.36, (0, 0, -20), (6, 0, 2)), pk(0.44, (5, 4, -20), (-6, 12, 8)), pk(0.8, (5, 4, -20), (-6, 12, 8))],
        camera=AIR_CAM + [pk(0.21, (6, 0, -10), (-2.0, 0, -3.0)), pk(0.36, (4, 0, -4), (1.0, 2.0, 1.0)),
                          pk(0.42, (6, 3, 0), (-1.0, 4.0, -4.0)), pk(0.58, (2, 0, 0)), pk(D)],
        right=[grip(0.0), cam("r", 0.10, (12, 25, -12), *STAB_FWD_R), cam("r", 0.20, (52, 6, -6), *STAB_FWD_R),
               cam("r", 0.36, (54, 6, -7), *STAB_FWD_R), cam("r", 0.44, (28, 30, 4), *CUT_SIDE_R),
               cam("r", 0.6, (22, 22, -16), *FIST_FWD_R, curl=1.4), grip(0.8)],
        left=[grip(0.0), cam("l", 0.08, (30, -12, 6), *OPEN_L, curl=0.3), tgt("l", 0.18, "head", (-6, -8, 8), *GRAB_TOP_L, curl=1.4),
              tgt("l", 0.40, "head", (-8, -8, 8), *GRAB_TOP_L, curl=1.6), cam("l", 0.54, (32, -18, -14), *OPEN_L, curl=0.6), grip(0.8)],
        blade=[(0.0, 0.0), (0.05, 0.0), (0.12, 1.0), (0.18, 1.0), (0.24, 0.6), (0.36, 0.6), (0.44, 1.0), (0.6, 1.0), (0.74, 0.0)],
        events=[ek(0.20, "Strike", "neck_01", 1.5, s.get("stab")), ek(0.30, "Strike", "spine_03", 0.6),
                ek(0.43, "Kill", "neck_01", 1.0), ek(0.43, "Strike", "neck_01", 1.0, s.get("rip"))]))

    # ---- 7 AIR / FIST: come down with a hammer fist on the head, second blow crushes it
    moves.append(move(
        "GK_Air_Fist", "head", 64.0, 0.0,
        weapon=hidden_weapon(0.06, 0.64),
        body=[pk(0.0), pk(0.17), pk(0.22, (2, 0, -16), (-8, 0, 0)), pk(0.34, (0, 0, -14), (2, 0, 0)), pk(0.46, (4, 0, -24), (-14, 0, 0)), pk(0.8, (4, 0, -24), (-14, 0, 0))],
        camera=AIR_CAM + [pk(0.21, (6, 0, -12), (-3.0, 0, -2.0)), pk(0.34, (0, 0, 2), (2.0, 1.0, 2.0)),
                          pk(0.45, (8, 0, -6), (-5.0, -1.0, -4.0)), pk(0.6, (2, 0, 0)), pk(D)],
        right=[grip(0.0), cam("r", 0.10, (8, 26, -16), *FIST_FWD_R, curl=1.9), cam("r", 0.19, (56, 2, -3), *FIST_FWD_R, curl=1.9),
               cam("r", 0.34, (0, 28, -10), *FIST_FWD_R, curl=2.0), cam("r", 0.44, (60, 2, -3), *FIST_FWD_R, curl=2.0),
               cam("r", 0.58, (50, 4, -10), *FIST_FWD_R, curl=1.8), cam("r", 0.7, (24, 18, -20), *FIST_FWD_R, curl=1.3), grip(0.8)],
        left=[grip(0.0), cam("l", 0.08, (28, -14, 4), *OPEN_L, curl=0.3), tgt("l", 0.18, "upperarm_r", (-6, -4, 4), *GRAB_ARM_L, curl=1.6),
              tgt("l", 0.44, "upperarm_r", (-6, -4, 4), *GRAB_ARM_L, curl=1.7), cam("l", 0.56, (30, -18, -16), *OPEN_L, curl=0.6), grip(0.8)],
        events=[ek(0.20, "Strike", "head", 1.6, s.get("punch")), ek(0.45, "Gore", "head", 2.0, s.get("pop")), ek(0.45, "Kill", "head", 1.0)]))

    # ---- 8 AIR / STOCK: come down butt-first on the head, then a second slam
    moves.append(move(
        "GK_Air_Stock", "head", 48.0, -22.0,
        weapon=[pk(0.0), pk(0.07, (-14, -6, 30), (55, -10, 0)), pk(0.20, (4, -8, 14), (62, -8, 0)), pk(0.30, (-6, -8, 26), (55, -10, 0)),
                pk(0.44, (8, -8, 10), (66, -6, 0)), pk(0.54, (4, -6, 12), (60, -6, 0)), pk(D)],
        body=[pk(0.0), pk(0.17), pk(0.22, (2, 0, -16), (-8, 5, 0)), pk(0.32, (0, 0, -14), (2, 0, 0)), pk(0.45, (4, 0, -24), (-16, -6, 0)), pk(0.8, (4, 0, -24), (-16, -6, 0))],
        camera=AIR_CAM + [pk(0.21, (6, 0, -12), (-3.0, 0, -3.0)), pk(0.32, (0, 0, 2), (2.0, 0, 2.0)),
                          pk(0.44, (8, 0, -6), (-5.0, 0, -4.0)), pk(0.6, (2, 0, 0)), pk(D)],
        events=[ek(0.20, "Strike", "head", 1.6, s.get("stock")), ek(0.44, "Strike", "head", 1.8, s.get("stock")), ek(0.44, "Kill", "head", 1.0)]))
    return moves


def build_floor(s):
    """GDD 19.9 (Karahan 22.12.2026): six more executions in the style of the head rip - thrown to the floor and stomped, leg torn
    off, both arms torn off, knee broken from behind, arm torn off from behind, landed on. Longer than the 0.8 s of GDD 4.8."""
    REST = (-46, 15, 14)
    LOW_R, LOW_L = (30, 27, -27), (30, -27, -27)
    out = []

    # ---- 9 FRONT / STOMP: shoved on the back, a boot breaks the face, the second one bursts the head
    out.append(floor(move(
        "GK_Front_Stomp", "head", 58.0, -4.0, duration=1.8,
        weapon=hidden_weapon(0.1, 1.58, 1.8),
        body=[pk(0.0), pk(0.14), pk(0.22, (-6, 0, 0), (8, 0, 0)), pk(0.34, (6, 0, 0), (-6, 0, 0)), pk(0.6)],
        camera=[pk(0.0), pk(0.14, (-3, 0, 0), (1.0, 2.0, 1.5)), pk(0.26, (12, 0, -2), (-3.0, -1.0, -3.0)), pk(0.45, (4, 0, 0), (0, 0, 1.0)), pk(0.80, (-4, -3, 0), (3.0, 1.5, 3.5)), pk(0.93, (-5, -3, 0), (3.5, 1.5, 4.0)),
                pk(1.0, (12, 0, 0), (-4.0, -0.5, -3.0)), pk(1.10, (8, 0, 0), (-2.0, 0, -2.0)), pk(1.28, (-5, -3, 0), (4.0, 2.0, 5.0)), pk(1.37, (16, 0, 0), (-5.0, -1.0, -5.0)), pk(1.52, (11, 0, 0), (-3.0, 0, -3.0)), pk(1.8)],
        left=[grip(0.0), cam("l", 0.12, (32, -14, -12), *OPEN_L, curl=0.3), tgt("l", 0.20, "clavicle_r", (-13, -4, -4), *OPEN_L, curl=0.8), cam("l", 0.32, (62, -10, -8), *OPEN_L, curl=0.4),
              cam("l", 0.60, LOW_L, *OPEN_L, curl=0.8), cam("l", 0.93, (32, -30, -20), *OPEN_L, curl=0.6), cam("l", 1.0, (34, -28, -30), *OPEN_L, curl=1.4), cam("l", 1.28, (32, -31, -18), *OPEN_L, curl=0.6),
              cam("l", 1.38, (34, -28, -30), *OPEN_L, curl=1.7), cam("l", 1.55, LOW_L, *OPEN_L, curl=1.2), grip(1.8)],
        right=[grip(0.0), cam("r", 0.13, (20, 18, -16), *PUSH_R, curl=0.5), tgt("r", 0.21, "spine_03", (-15, 5, 8), *PUSH_R, curl=0.4), cam("r", 0.32, (64, 8, -10), *PUSH_R, curl=0.3),
               cam("r", 0.60, LOW_R, *FIST_FWD_R, curl=1.3), cam("r", 0.93, (30, 32, -18), *FIST_FWD_R, curl=1.6), cam("r", 1.0, (32, 28, -30), *FIST_FWD_R, curl=1.9), cam("r", 1.28, (30, 33, -16), *FIST_FWD_R, curl=1.6),
               cam("r", 1.38, (32, 28, -30), *FIST_FWD_R, curl=2.0), cam("r", 1.55, LOW_R, *FIST_FWD_R, curl=1.4), grip(1.8)],
        events=[ek(0.22, "Strike", "spine_03", 0.9, s.get("punch")), ek(0.23, "Fall", "Back", 0.42), ek(0.64, "Strike", "head", 0.5, s.get("stock")),
                ek(1.0, "Strike", "head", 1.5, s.get("crack")), ek(1.37, "Strike", "head", 1.6, s.get("stock")), ek(1.372, "Burst", "head", 2.2, s.get("pop")), ek(1.40, "Kill", "head", 1.0)]),
        0, room=195, distance=44, follow=[(0.0, 0.0), (0.34, 0.0), (0.74, 1.0), (1.8, 1.0)],
        foot=[ft(0.56, REST), ft(0.80, (-12, 5, 64), "head"), ft(0.92, (-12, 5, 68), "head"), ft(1.0, (-1, 0, 5), "head", True), ft(1.09, (-1, 0, 4), "head"), ft(1.27, (-12, 5, 72), "head"),
              ft(1.37, (0, 0, -7), "head", True), ft(1.55, (1, 1, -8), "head"), ft(1.78, REST)]))

    # ---- 10 FRONT / LEG RIP: kicked down, boot on the hip, the leg is twisted out and swung into the face
    out.append(floor(move(
        "GK_Front_LegRip", "head", 60.0, -4.0, duration=1.95, hold=(26, 4, 6),
        weapon=hidden_weapon(0.1, 1.74, 1.95),
        body=[pk(0.0), pk(0.20), pk(0.30, (6, 0, 0), (-5, 0, 0)), pk(0.6), pk(0.96), pk(1.04, (-9, 0, 3), (0, 4, 0)), pk(1.14, (-3, 3, 2), (0, -5, 0)), pk(1.22, (-14, -3, 5), (0, 5, 0)), pk(1.30, (6, 0, 0), (0, -2, 0)), pk(1.95, (6, 0, 0))],
        camera=[pk(0.0), pk(0.14, (-8, 0, 0), (3.0, 0, 2.0)), pk(0.24, (4, 0, 0), (-2.0, 0, -2.0)), pk(0.45), pk(0.82, (52, 0, 6), (0, 2.0, 2.0)), pk(0.95, (56, 0, 6), (-2.0, 2.0, 3.0)), pk(1.04, (48, 0, 6), (2.0, -2.0, -3.0)),
                pk(1.14, (55, 2, 6), (-1.0, 2.0, 4.0)), pk(1.22, (44, 0, 8), (4.0, -1.0, -5.0)), pk(1.29, (14, -2, 8), (9.0, -4.0, -8.0)), pk(1.42, (2, 0, 4), (12.0, -5.0, -4.0)), pk(1.54, (34, 4, 0), (12.0, 5.0, 7.0)), pk(1.68, (16, 2, 0), (6.0, 2.0, 3.0)), pk(1.95)],
        left=[grip(0.0), cam("l", 0.14, (32, -24, -18), *OPEN_L, curl=0.8), cam("l", 0.5, LOW_L, *OPEN_L, curl=0.5), cam("l", 0.72, (46, -8, -6), *OPEN_L, curl=0.2), tgt("l", 0.88, "calf_l", (-9, -4, 3), *GRAB_NECK_L, curl=1.7),
              tgt("l", 1.26, "calf_l", (-9, -4, 3), *GRAB_NECK_L, curl=1.9), cam("l", 1.32, (32, -16, -4), *CLUB_L, curl=1.9), cam("l", 1.44, (24, -30, 6), *CLUB_L, curl=1.9), cam("l", 1.54, (56, -2, -8), *CLUB_L, curl=1.9),
              cam("l", 1.64, (48, 14, -20), *CLUB_L, curl=1.6), cam("l", 1.74, (32, -8, -28), *CLUB_L, curl=0.5), grip(1.95)],
        right=[grip(0.0), cam("r", 0.14, (24, 26, -18), *FIST_FWD_R, curl=1.6), cam("r", 0.5, LOW_R, *FIST_FWD_R, curl=1.0), cam("r", 0.72, (46, 12, -4), *PUSH_R, curl=0.3), tgt("r", 0.90, "foot_l", (-8, 6, 2), *HEAD_R, curl=1.5),
               tgt("r", 1.26, "foot_l", (-8, 6, 2), *HEAD_R, curl=1.8), cam("r", 1.36, (30, 24, -20), *FIST_FWD_R, curl=1.5), cam("r", 1.70, LOW_R, *FIST_FWD_R, curl=1.3), grip(1.95)],
        events=[ek(0.24, "Strike", "spine_02", 1.4, s.get("punch")), ek(0.245, "Fall", "Back", 0.40), ek(0.64, "Strike", "spine_03", 0.4, s.get("stock")), ek(0.88, "Strike", "calf_l", 0.3, s.get("grab")),
                ek(1.04, "Strike", "thigh_l", 0.8, s.get("crack")), ek(1.14, "Strike", "thigh_l", 1.0, s.get("crack")), ek(1.27, "Grab", "thigh_l", 1.7, s.get("rip")),
                ek(1.54, "Strike", "head", 1.5, s.get("punch")), ek(1.545, "Burst", "head", 1.8, s.get("pop")), ek(1.56, "Kill", "head", 1.0), ek(1.70, "Throw")]),
        0, room=195, distance=62, bone="pelvis", follow=[(0.0, 0.0), (0.36, 0.0), (0.76, 1.0), (1.95, 1.0)],
        foot=[ft(0.10, REST), ft(0.17, (22, 9, 62)), ft(0.24, (-14, 0, -4), "spine_02", True), ft(0.32, (-16, 0, -6), "spine_02"), ft(0.52, (0, 14, 6)), ft(0.78, (-4, 8, 40), "pelvis"), ft(0.88, (4, 8, 10), "pelvis", True),
              ft(1.27, (4, 8, 9), "pelvis"), ft(1.50, REST)]))

    # ---- 11 FRONT / BOTH ARMS: a boot against the chest, both arms pulled until they give, then the kick
    out.append(floor(move(
        "GK_Front_BothArms", "head", 60.0, -9.0, duration=1.5, hold=(14, 5, 8),
        weapon=hidden_weapon(0.1, 1.28, 1.5),
        body=[pk(0.0), pk(0.16), pk(0.24, (-7, 0, 0), (9, 0, 0)), pk(0.40, (3, 0, 0), (-5, 0, 0)), pk(0.50, (-4, 0, -1), (5, 3, 2)), pk(0.60, (3, 0, 0), (-6, -4, -3)), pk(0.68, (-6, 0, -1), (8, 3, 2)), pk(0.75, (12, 0, -4), (-14, 0, 0)),
              pk(0.88, (8, 3, -6), (4, 8, 6)), pk(1.0, (4, -2, -8), (10, -6, -5)), pk(1.5, (4, -2, -8), (10, -6, -5))],
        camera=[pk(0.0), pk(0.14, (0, 0, 0), (0.5, 0, 1.0)), pk(0.24, (4, 0, 0), (-2.0, 0, -1.5)), pk(0.40, (-3, 0, 0), (1.0, 0, 1.0)), pk(0.50, (-5, 0, 0), (2.0, 1.0, 2.5)), pk(0.60, (-2, 0, 0), (0, -1.0, -2.5)), pk(0.68, (-7, 0, 0), (3.0, 1.0, 3.0)),
                pk(0.75, (-14, 0, 2), (6.0, 0, -5.0)), pk(0.90, (-6, 0, 0), (1.0, 0, 1.0)), pk(0.98, (-8, 0, 0), (3.0, 0, 3.0)), pk(1.06, (9, 0, -1), (-3.0, 0, -4.0)), pk(1.22, (3, 0, 0), (0, 0, -1.0)), pk(1.5)],
        left=[grip(0.0), cam("l", 0.12, (34, -20, -12), *OPEN_L, curl=0.3), tgt("l", 0.22, "upperarm_r", (-8, -7, -12), *GRAB_ARM_L, curl=1.7), tgt("l", 0.72, "upperarm_r", (-9, -9, -12), *GRAB_ARM_L, curl=1.9),
              cam("l", 0.80, (28, -32, 0), *CLUB_L, curl=1.9), cam("l", 1.0, (30, -28, -8), *CLUB_L, curl=1.8), cam("l", 1.10, (30, -30, -6), *CLUB_L, curl=1.8), cam("l", 1.20, (38, -36, -6), *CLUB_L, curl=0.6), grip(1.5)],
        right=[grip(0.0), cam("r", 0.13, (34, 20, -12), *PUSH_R, curl=0.3), tgt("r", 0.23, "upperarm_l", (-8, 7, -12), *HEAD_R, curl=1.6), tgt("r", 0.72, "upperarm_l", (-9, 9, -12), *HEAD_R, curl=1.9),
               cam("r", 0.80, (26, 36, 0), *FIST_HOOK_R, curl=1.9), cam("r", 0.90, (30, 34, -6), *FIST_HOOK_R, curl=0.6), cam("r", 1.10, LOW_R, *FIST_FWD_R, curl=1.6), grip(1.5)],
        events=[ek(0.22, "Strike", "spine_03", 0.3, s.get("grab")), ek(0.40, "Strike", "spine_03", 0.8, s.get("stock")), ek(0.50, "Strike", "upperarm_l", 0.7, s.get("crack")), ek(0.61, "Strike", "upperarm_r", 0.9, s.get("crack")),
                ek(0.735, "Gore", "upperarm_l", 1.5, s.get("rip")), ek(0.74, "Grab", "upperarm_r", 1.7, s.get("rip")), ek(1.05, "Strike", "spine_03", 1.8, s.get("punch")), ek(1.055, "Kill", "spine_03", 2.0), ek(1.17, "Throw")]),
        0, foot=[ft(0.20, REST), ft(0.32, (16, 6, 70)), ft(0.40, (-15, 1, -20), "spine_03", True), ft(0.73, (-15, 1, -20), "spine_03"), ft(0.90, (4, 12, 40)), ft(0.98, (6, 9, 66)), ft(1.05, (-10, 0, -10), "spine_03", True),
                 ft(1.14, (64, 4, 92)), ft(1.36, REST)]))

    # ---- 12 BACK / KNEE + STOMP: the knee is kicked out from behind, the face goes into the floor, the boot into the neck
    out.append(floor(move(
        "GK_Back_KneeStomp", "head", 58.0, -6.0, duration=1.7,
        weapon=hidden_weapon(0.1, 1.48, 1.7),
        body=[pk(0.0), pk(0.24), pk(0.32, (-4, 0, -14), (7, 0, 5)), pk(0.46, (0, 0, -16), (4, 0, 2)), pk(0.62)],
        camera=[pk(0.0), pk(0.16, (-6, 0, 0), (2.5, 1.0, 2.0)), pk(0.26, (4, 0, -2), (-3.0, 0, -3.0)), pk(0.42, (0, 0, -4), (0, 1.0, 1.0)), pk(0.52, (12, 0, -4), (-4.0, 0, -3.0)), pk(0.72), pk(0.96, (-6, -3, 0), (4.5, 2.0, 5.0)),
                pk(1.05, (-7, -3, 0), (5.0, 2.0, 5.5)), pk(1.13, (17, 0, 0), (-6.0, -1.0, -5.0)), pk(1.24, (12, 0, 0), (-3.0, 1.5, 3.0)), pk(1.36, (13, 0, 0), (-3.5, -1.5, -3.0)), pk(1.7)],
        left=[grip(0.0), cam("l", 0.16, (34, -14, 0), *OPEN_L, curl=0.3), tgt("l", 0.34, "head", (-9, -5, 9), *GRAB_TOP_L, curl=1.4), tgt("l", 0.46, "head", (-9, -5, 9), *GRAB_TOP_L, curl=1.6), cam("l", 0.56, (60, -8, -16), *OPEN_L, curl=0.5),
              cam("l", 0.78, LOW_L, *OPEN_L, curl=0.8), cam("l", 1.04, (32, -31, -18), *OPEN_L, curl=0.6), cam("l", 1.14, (34, -28, -30), *OPEN_L, curl=1.7), cam("l", 1.42, LOW_L, *OPEN_L, curl=1.2), grip(1.7)],
        right=[grip(0.0), cam("r", 0.18, (26, 26, -18), *FIST_FWD_R, curl=1.6), cam("r", 0.38, (30, 20, -12), *PUSH_R, curl=0.5), tgt("r", 0.46, "spine_03", (-15, 7, 6), *PUSH_R, curl=0.4), cam("r", 0.56, (60, 12, -18), *PUSH_R, curl=0.3),
               cam("r", 0.78, LOW_R, *FIST_FWD_R, curl=1.3), cam("r", 1.04, (30, 33, -16), *FIST_FWD_R, curl=1.6), cam("r", 1.14, (32, 28, -30), *FIST_FWD_R, curl=2.0), cam("r", 1.42, LOW_R, *FIST_FWD_R, curl=1.4), grip(1.7)],
        events=[ek(0.26, "Strike", "calf_r", 1.2, s.get("crack")), ek(0.35, "Strike", "head", 0.2, s.get("grab")), ek(0.47, "Fall", "Face", 0.32), ek(0.50, "Strike", "head", 0.7, s.get("punch")), ek(0.78, "Strike", "head", 0.6, s.get("stock")),
                ek(1.13, "Strike", "head", 1.7, s.get("stock")), ek(1.132, "Burst", "head", 2.2, s.get("pop")), ek(1.15, "Kill", "head", 1.0)]),
        1, room=195, distance=44, follow=[(0.0, 0.0), (0.52, 0.0), (0.86, 1.0), (1.7, 1.0)],
        foot=[ft(0.08, REST), ft(0.18, (20, 10, 50)), ft(0.26, (-9, 0, 2), "calf_r", True), ft(0.36, (-8, 0, -4), "calf_r"), ft(0.56, REST), ft(0.70, (-8, 14, 10)), ft(0.94, (-12, 5, 68), "head"), ft(1.05, (-12, 5, 74), "head"),
              ft(1.13, (0, 0, -7), "head", True), ft(1.24, (1, 3, -8), "head"), ft(1.36, (1, -1, -8), "head"), ft(1.66, REST)]))

    # ---- 13 BACK / ARM RIP: a boot in the spine, the arm comes out backwards, one swing takes the head
    out.append(floor(move(
        "GK_Back_ArmRip", "head", 60.0, -8.0, duration=1.35, hold=(14, 5, 8),
        weapon=hidden_weapon(0.1, 1.14, 1.35),
        body=[pk(0.0), pk(0.16), pk(0.24, (-6, 0, 0), (8, 6, -4)), pk(0.36, (5, 0, 0), (-8, -4, 3)), pk(0.46, (-3, -2, -2), (6, 12, -6)), pk(0.56, (2, 2, -2), (-4, -8, 5)), pk(0.62, (9, 3, -4), (-12, -16, 8)), pk(0.78, (6, 0, -6), (-4, 6, -6)), pk(0.96, (10, 0, -8), (-9, 10, 8)), pk(1.35, (10, 0, -8), (-9, 10, 8))],
        camera=[pk(0.0), pk(0.14, (0, 0, 0), (0.5, -2.0, 1.0)), pk(0.24, (3, -1, 0), (-1.0, -3.0, -2.0)), pk(0.36, (-2, -2, 0), (1.0, -3.0, 2.0)), pk(0.46, (-4, -3, 0), (2.0, -6.0, -3.0)), pk(0.56, (-3, -2, 0), (0, -4.0, 3.0)), pk(0.63, (-12, -2, 2), (5.0, -3.0, 6.0)),
                pk(0.80, (-6, 0, 1), (2.0, -8.0, 4.0)), pk(0.95, (12, 2, -2), (-3.0, 7.0, -7.0)), pk(1.10, (4, 1, 0), (-1.0, 3.0, -2.0)), pk(1.35)],
        left=[grip(0.0), cam("l", 0.12, (34, -18, -12), *OPEN_L, curl=0.3), tgt("l", 0.22, "upperarm_l", (-8, -6, -10), *GRAB_ARM_L, curl=1.7), tgt("l", 0.60, "upperarm_l", (-9, -8, -11), *GRAB_ARM_L, curl=1.9), cam("l", 0.68, (28, -32, 0), *CLUB_L, curl=1.9),
              cam("l", 0.82, (22, -37, 8), *CLUB_L, curl=1.9), cam("l", 0.95, (52, -6, -4), *CLUB_L, curl=1.9), cam("l", 1.05, (44, 16, -16), *CLUB_L, curl=1.6), cam("l", 1.14, (30, -4, -26), *CLUB_L, curl=0.5), grip(1.35)],
        right=[grip(0.0), cam("r", 0.14, (22, 18, -14), *PUSH_R, curl=0.5), tgt("r", 0.24, "clavicle_r", (-13, 5, 0), *PUSH_R, curl=0.6), tgt("r", 0.58, "clavicle_r", (-13, 5, 0), *PUSH_R, curl=0.8), cam("r", 0.70, (24, 26, -20), *FIST_FWD_R, curl=1.6), cam("r", 1.1, LOW_R, *FIST_FWD_R, curl=1.3), grip(1.35)],
        events=[ek(0.22, "Strike", "upperarm_l", 0.3, s.get("grab")), ek(0.36, "Strike", "spine_02", 0.9, s.get("stock")), ek(0.47, "Strike", "upperarm_l", 0.9, s.get("crack")), ek(0.61, "Grab", "upperarm_l", 1.6, s.get("rip")),
                ek(0.95, "Strike", "head", 1.7, s.get("punch")), ek(0.952, "Burst", "head", 2.0, s.get("pop")), ek(0.97, "Kill", "head", 1.4), ek(1.10, "Throw")]),
        1, foot=[ft(0.18, REST), ft(0.28, (16, 8, 66)), ft(0.36, (-14, 2, 0), "spine_01", True), ft(0.61, (-14, 2, 0), "spine_01"), ft(0.86, REST)]))

    # ---- 14 AIR / LANDING STOMP: both feet on the chest, down it goes, the boot finishes it
    out.append(floor(move(
        "GK_Air_Stomp", "head", 48.0, -10.0, duration=1.4,
        weapon=hidden_weapon(0.08, 1.18, 1.4),
        body=[pk(0.0), pk(0.10, (3, 0, -4), (-6, 0, 0)), pk(0.3)],
        camera=[pk(0.0), pk(0.10, (0, 0, 0), (-3.0, 0, 1.0)), pk(0.30, (22, 0, 0), (-4.0, 0, -4.0)), pk(0.42, (14, 0, 0), (-2.0, 0, -2.0)), pk(0.66, (-5, -3, 0), (4.0, 2.0, 5.0)), pk(0.76, (-6, -3, 0), (4.5, 2.0, 5.0)), pk(0.84, (18, 0, 0), (-6.0, -1.0, -5.0)), pk(1.0, (12, 0, 0), (-3.0, 0, -3.0)), pk(1.4)],
        left=[grip(0.0), cam("l", 0.12, (34, -28, -6), *OPEN_L, curl=0.4), cam("l", 0.30, (36, -26, -28), *OPEN_L, curl=1.0), cam("l", 0.74, (32, -31, -18), *OPEN_L, curl=0.6), cam("l", 0.85, (34, -28, -30), *OPEN_L, curl=1.7), cam("l", 1.1, LOW_L, *OPEN_L, curl=1.2), grip(1.4)],
        right=[grip(0.0), cam("r", 0.12, (32, 30, -4), *FIST_FWD_R, curl=1.4), cam("r", 0.30, (34, 28, -28), *FIST_FWD_R, curl=1.8), cam("r", 0.74, (30, 33, -16), *FIST_FWD_R, curl=1.6), cam("r", 0.85, (32, 28, -30), *FIST_FWD_R, curl=2.0), cam("r", 1.1, LOW_R, *FIST_FWD_R, curl=1.4), grip(1.4)],
        events=[ek(0.10, "Strike", "spine_03", 1.4, s.get("punch")), ek(0.105, "Fall", "Back", 0.22), ek(0.32, "Strike", "spine_03", 1.6, s.get("crack")),
                ek(0.84, "Strike", "head", 1.7, s.get("stock")), ek(0.842, "Burst", "head", 2.3, s.get("pop")), ek(0.86, "Kill", "head", 1.0)]),
        2, room=195, distance=44, follow=[(0.0, 0.0), (0.12, 0.0), (0.34, 1.0), (1.4, 1.0)],
        foot=[ft(0.02, (10, 10, 60)), ft(0.10, (-6, 2, 8), "spine_03", True), ft(0.32, (-4, 2, 10), "spine_03"), ft(0.46, (-4, 2, 10), "spine_03"), ft(0.66, (-12, 5, 66), "head"), ft(0.76, (-12, 5, 72), "head"), ft(0.84, (0, 0, -7), "head", True),
              ft(1.05, (1, 1, -8), "head"), ft(1.36, REST)]))
    return out


def build_new(s):
    """GDD §21.6 (Karahan 23.12.2026): six more executions. Keys at a natural speed, weigh() and HEAVY add the weight."""
    LOW_R, LOW_L = (30, 27, -27), (30, -27, -27)
    REST = (-46, 15, 14)
    out = []

    # ---- 15 FRONT / SKULL CRUSH: both palms on the helmet, pressed together until it gives way
    out.append(floor(move(
        "GK_Front_SkullCrush", "head", 82.0, -3.0, duration=1.5,
        weapon=hidden_weapon(0.12, 1.28, 1.5),
        body=[pk(0.0), pk(0.24), pk(0.34, (-4, 0, 4), (-10, 0, 0)), pk(0.62, (-4, 0, 0), (-12, 0, 3)), pk(0.92, (-5, 0, -4), (-14, 0, -3)), pk(0.98, (4, 0, -9), (-20, 0, 2)), pk(1.5, (4, 0, -9), (-20, 0, 2))],
        camera=[pk(0.0), pk(0.22, (-2, 0, 0), (1.0, 0, 1.0)), pk(0.36, (2, 0, 0), (-0.5, 0, -1.5)), pk(0.62, (4, 0, -3), (-1.0, 1.0, 1.5)), pk(0.92, (8, 0, -8), (-1.0, -1.0, -2.0)),
                pk(0.97, (-6, 0, -3), (3.0, 0, 2.5)), pk(1.12, (-3, 0, 0), (1.0, 0, 1.0)), pk(1.5)],
        left=[grip(0.0), cam("l", 0.18, (30, -30, 2), *HEAD_L, curl=0.2), tgt("l", 0.32, "head", (-3, -12, 5), *HEAD_L, curl=0.6), tgt("l", 0.62, "head", (-3, -11, 5), *HEAD_L, curl=0.7),
              tgt("l", 0.92, "head", (-3, -8, 5), *HEAD_L, curl=0.8), tgt("l", 0.955, "head", (-4, -3, 3), *HEAD_L, curl=1.3), cam("l", 1.12, (42, -13, -9), *HEAD_L, curl=0.9), cam("l", 1.30, LOW_L, *OPEN_L, curl=0.6), grip(1.5)],
        right=[grip(0.0), cam("r", 0.18, (30, 30, 2), *HEAD_R, curl=0.2), tgt("r", 0.32, "head", (-3, 12, 5), *HEAD_R, curl=0.6), tgt("r", 0.62, "head", (-3, 11, 5), *HEAD_R, curl=0.7),
               tgt("r", 0.92, "head", (-3, 8, 5), *HEAD_R, curl=0.8), tgt("r", 0.955, "head", (-4, 3, 3), *HEAD_R, curl=1.3), cam("r", 1.12, (42, 13, -9), *HEAD_R, curl=0.9), cam("r", 1.30, LOW_R, *FIST_FWD_R, curl=0.9), grip(1.5)],
        events=[ek(0.32, "Strike", "head", 0.8, s.get("punch")), ek(0.60, "Strike", "head", 0.4, s.get("crack")), ek(0.80, "Strike", "head", 0.5, s.get("crack")),
                ek(0.95, "Gore", "head", 2.4, s.get("pop")), ek(0.97, "Kill", "head", 1.0)]), 0))

    # ---- 16 FRONT / HEADBUTT: held by both shoulders, two blows with the helmet, the second one goes through
    out.append(floor(move(
        "GK_Front_Headbutt", "head", 70.0, -3.0, duration=1.5,
        weapon=hidden_weapon(0.12, 1.28, 1.5),
        body=[pk(0.0), pk(0.24), pk(0.34, (-5, 0, 3), (-4, 0, 0)), pk(0.50, (6, 0, 0), (-18, 0, 3)), pk(0.70, (-4, 0, 1), (-4, 0, -2)), pk(0.86, (-5, 0, 2), (-4, 0, -2)), pk(0.95, (8, 0, -2), (-15, 0, 2)), pk(1.5, (8, 0, -2), (-15, 0, 2))],
        camera=[pk(0.0), pk(0.20, (-2, 0, 0), (1.0, 0, 0)), pk(0.38, (-9, 0, 3), (9.0, 0, 2.0)), pk(0.48, (20, 0, -1), (-9.0, 0, -2.0)), pk(0.60, (2, 0, 0), (2.0, 0, 1.0)), pk(0.84, (-15, 0, 5), (13.0, 0, -3.0)),
                pk(0.94, (24, 0, -2), (-12.0, 0, 3.0)), pk(1.06, (4, 0, 0), (-2.0, 0, 1.0)), pk(1.20, (6, 0, 0), (-1.0, 0, -1.0)), pk(1.5)],
        left=[grip(0.0), cam("l", 0.16, (34, -24, -10), *OPEN_L, curl=0.3), tgt("l", 0.30, "upperarm_r", (-8, -3, 7), *OPEN_L, curl=1.4), tgt("l", 0.96, "upperarm_r", (-8, -3, 7), *OPEN_L, curl=1.7),
              cam("l", 1.08, (40, -18, -14), *OPEN_L, curl=0.6), cam("l", 1.18, (62, -12, -12), *OPEN_L, curl=0.3), cam("l", 1.34, LOW_L, *OPEN_L, curl=0.6), grip(1.5)],
        right=[grip(0.0), cam("r", 0.16, (34, 24, -10), *PUSH_R, curl=0.3), tgt("r", 0.30, "upperarm_l", (-8, 3, 6), (1, -0.3, 0.1), (-0.2, -0.2, -1), curl=1.4), tgt("r", 0.96, "upperarm_l", (-8, 3, 6), (1, -0.3, 0.1), (-0.2, -0.2, -1), curl=1.7),
               cam("r", 1.08, (40, 18, -14), *PUSH_R, curl=0.6), cam("r", 1.18, (62, 12, -12), *PUSH_R, curl=0.3), cam("r", 1.34, LOW_R, *FIST_FWD_R, curl=0.9), grip(1.5)],
        events=[ek(0.30, "Strike", "spine_03", 0.3, s.get("grab")), ek(0.48, "Strike", "head", 1.5, s.get("stock")), ek(0.94, "Strike", "head", 1.7, s.get("stock")), ek(0.945, "Gore", "head", 2.2, s.get("pop")),
                ek(1.18, "Kill", "spine_03", 1.6, s.get("punch"))]), 0))

    # ---- 17 FRONT / UPPERCUT: held by the shoulder, two piston blows in the ribs, the third comes from below and takes the head with it
    out.append(floor(move(
        "GK_Front_Uppercut", "head", 60.0, -5.0, duration=1.6,
        weapon=hidden_weapon(0.12, 1.36, 1.6),
        body=[pk(0.0), pk(0.22), pk(0.30, (-5, 0, 0), (6, 0, 0)), pk(0.42, (5, 0, 2), (9, 0, -4)), pk(0.56, (-2, 0, 0), (6, 0, 0)), pk(0.68, (6, 0, 3), (12, 0, 4)), pk(0.92, (-2, 0, -4), (10, 0, 0)), pk(1.00, (3, 0, 9), (-16, 0, 2)), pk(1.6, (6, 0, 4), (-16, 0, 2))],
        camera=[pk(0.0), pk(0.18, (0, 0, 0), (0, 1.0, 1.0)), pk(0.41, (5, 0, -1), (-3.0, -2.0, -3.0)), pk(0.55, (0, 0, 0), (0, 2.0, 1.0)), pk(0.67, (6, 0, -1), (-3.0, -2.0, -3.5)), pk(0.90, (-6, 2, -7), (-6.0, 4.0, 5.0)),
                pk(1.00, (3, 0, 3), (7.0, -2.0, -5.0)), pk(1.14, (1, 0, 3), (12.0, -1.0, -2.0)), pk(1.34, (0, 0, 0), (3.0, 0, 0)), pk(1.6)],
        left=[grip(0.0), cam("l", 0.14, (34, -18, -10), *OPEN_L, curl=0.3), tgt("l", 0.26, "clavicle_r", (-12, -3, 2), *OPEN_L, curl=1.4), tgt("l", 0.96, "clavicle_r", (-12, -3, 2), *OPEN_L, curl=1.7),
              cam("l", 1.12, (36, -24, -20), *OPEN_L, curl=0.8), grip(1.6)],
        right=[grip(0.0), cam("r", 0.20, (12, 25, -22), *FIST_FWD_R, curl=1.9), cam("r", 0.30, (8, 26, -22), *FIST_FWD_R, curl=2.0), tgt("r", 0.41, "spine_03", (-17, 5, -2), *FIST_FWD_R, curl=2.0), cam("r", 0.56, (8, 26, -22), *FIST_FWD_R, curl=2.0),
               tgt("r", 0.67, "spine_03", (-17, 4, 0), *FIST_FWD_R, curl=2.0), cam("r", 0.90, (16, 20, -34), (0.75, -0.2, 0.6), (-0.6, -0.3, 0.75), curl=2.0), tgt("r", 0.99, "head", (-9, 0, -4), (0.25, -0.1, 1), (-1, -0.1, 0.25), curl=2.0),
               cam("r", 1.08, (42, 6, 20), (0.2, -0.1, 1), (-1, -0.1, 0.2), curl=2.0), cam("r", 1.22, (38, 10, 8), (0.3, -0.1, 1), (-1, -0.1, 0.3), curl=1.8), cam("r", 1.38, LOW_R, *FIST_FWD_R, curl=1.4), grip(1.6)],
        events=[ek(0.26, "Strike", "spine_03", 0.2, s.get("grab")), ek(0.41, "Strike", "spine_03", 1.2, s.get("punch")), ek(0.67, "Strike", "spine_03", 1.4, s.get("crack")), ek(0.74, "Sound", "None", 1.0, s.get("charge")),
                ek(0.985, "Strike", "head", 1.8, s.get("punch")), ek(0.99, "Gore", "head", 2.8, s.get("pop")), ek(1.02, "Kill", "head", 1.0)]), 0))

    # ---- 18 BACK / BACKBREAKER: a boot between the shoulder blades, both arms pulled back until the spine snaps, then kicked away
    out.append(floor(move(
        "GK_Back_Backbreaker", "head", 74.0, -27.0, duration=1.7,
        weapon=hidden_weapon(0.12, 1.46, 1.7),
        body=[pk(0.0), pk(0.24), pk(0.34, (-6, 0, 0), (8, 0, 0)), pk(0.46, (4, 0, 0), (-4, 0, 0)), pk(0.70, (0, 0, -1), (10, 0, 3)), pk(0.96, (-1, 0, -3), (16, 0, -3)), pk(1.02, (2, 0, -9), (24, 0, 5)), pk(1.18, (2, 0, -10), (22, 0, 6)), pk(1.7, (2, 0, -10), (22, 0, 6))],
        camera=[pk(0.0), pk(0.20, (-3, 0, 0), (1.0, 0, 1.0)), pk(0.44, (-4, 0, 0), (1.0, 0, -1.0)), pk(0.70, (-9, 0, 0), (3.0, 0, 2.0)), pk(0.96, (-13, 0, 1), (5.0, 0, -2.5)), pk(1.02, (-17, 0, 1), (7.0, 0, 4.0)),
                pk(1.16, (-10, 0, 0), (3.0, 0, 1.0)), pk(1.26, (4, 0, -1), (-3.0, 0, -3.0)), pk(1.42, (2, 0, 0)), pk(1.7)],
        left=[grip(0.0), cam("l", 0.16, (34, -22, -8), *OPEN_L, curl=0.3), tgt("l", 0.32, "upperarm_l", (-9, -6, -6), *GRAB_ARM_L, curl=1.7), tgt("l", 1.12, "upperarm_l", (-11, -7, -7), *GRAB_ARM_L, curl=1.9),
              cam("l", 1.26, (34, -28, -14), *OPEN_L, curl=0.5), cam("l", 1.46, LOW_L, *OPEN_L, curl=0.8), grip(1.7)],
        right=[grip(0.0), cam("r", 0.16, (34, 22, -8), *PUSH_R, curl=0.3), tgt("r", 0.32, "upperarm_r", (-9, 6, -6), *HEAD_R, curl=1.6), tgt("r", 1.12, "upperarm_r", (-11, 7, -7), *HEAD_R, curl=1.9),
               cam("r", 1.26, (34, 28, -14), *FIST_HOOK_R, curl=0.8), cam("r", 1.46, LOW_R, *FIST_FWD_R, curl=1.3), grip(1.7)],
        events=[ek(0.32, "Strike", "spine_03", 0.3, s.get("grab")), ek(0.45, "Strike", "spine_03", 0.9, s.get("stock")), ek(0.72, "Strike", "spine_02", 0.6, s.get("crack")), ek(1.0, "Strike", "spine_02", 1.8, s.get("crack")),
                ek(1.25, "Strike", "spine_03", 1.6, s.get("punch")), ek(1.255, "Kill", "spine_03", 2.0)]),
        1, foot=[ft(0.20, REST), ft(0.35, (16, 8, 74)), ft(0.45, (-15, 1, -14), "spine_03", True), ft(1.08, (-14, 1, -14), "spine_03"), ft(1.17, (8, 8, 78)), ft(1.25, (-12, 0, -8), "spine_03", True), ft(1.34, (62, 4, 92)), ft(1.60, REST)]))

    # ---- 19 BACK / BEHEAD: the head pulled back by the hair, the wrist blade sawn through the neck, the head stays in the hand
    SAW = ((0.35, -1, 0.05), (0.55, 0.2, -0.8))
    out.append(floor(move(
        "GK_Back_Behead", "head", 78.0, -7.0, duration=1.6, hold=(3, 4, -12),
        weapon=hidden_weapon(0.12, 1.38, 1.6),
        body=[pk(0.0), pk(0.22), pk(0.32, (-4, 0, 0), (7, 0, 0)), pk(0.50, (-4, 1, 0), (7, -4, 4)), pk(0.66, (-4, -1, -1), (7, 5, -4)), pk(0.82, (-4, 1, -1), (8, -5, 4)), pk(0.96, (-4, 0, -2), (9, 4, -2)), pk(1.02, (6, 0, -6), (-6, 0, 0)),
              pk(1.6, (10, 0, -8), (-9, 0, 0))],
        camera=[pk(0.0), pk(0.20, (0, 0, 0), (0, 1.0, 1.0)), pk(0.34, (3, 0, 0), (0.5, -1.0, -1.5)), pk(0.50, (5, 1, 0), (-1.0, 1.5, 3.0)), pk(0.66, (5, -1, 0), (-1.0, -1.5, -3.0)), pk(0.82, (6, 1, 0), (-1.5, 1.5, 3.5)),
                pk(0.98, (5, -1, 0), (-1.0, -2.0, -4.0)), pk(1.06, (-7, 0, 2), (3.0, 1.0, 3.0)), pk(1.24, (-2, 0, 0), (1.0, -1.5, 0)), pk(1.6)],
        left=[grip(0.0), cam("l", 0.14, (34, -12, 4), *OPEN_L, curl=0.2), tgt("l", 0.28, "head", (-5, -11, 5), *HEAD_L, curl=1.2), tgt("l", 0.99, "head", (-6, -10, 5), *HEAD_L, curl=1.5),
              cam("l", 1.08, (38, -9, 12), *CARRY_L, curl=1.8), cam("l", 1.26, (36, -8, 7), *CARRY_L, curl=1.8), cam("l", 1.38, (40, -30, 2), *CARRY_L, curl=0.6), grip(1.6)],
        right=[grip(0.0), cam("r", 0.18, (22, 26, -8), *SAW, curl=1.8), tgt("r", 0.36, "neck_01", (-9, 20, 2), *SAW, curl=1.8), tgt("r", 0.50, "neck_01", (-9, 11, 2), *SAW, curl=1.8), tgt("r", 0.66, "neck_01", (-8, 19, 2), *SAW, curl=1.8),
               tgt("r", 0.82, "neck_01", (-7, 10, 2), *SAW, curl=1.8), tgt("r", 0.98, "neck_01", (-5, 24, 3), *SAW, curl=1.8), cam("r", 1.08, (38, 34, -6), *SAW, curl=1.8), cam("r", 1.28, (26, 26, -20), *FIST_FWD_R, curl=1.5), grip(1.6)],
        blade=[(0.0, 0.0), (0.18, 0.0), (0.28, 1.0), (1.20, 1.0), (1.36, 0.0)],
        events=[ek(0.28, "Strike", "head", 0.2, s.get("grab")), ek(0.50, "Strike", "neck_01", 0.9, s.get("slice")), ek(0.66, "Strike", "neck_01", 0.5, s.get("slice")), ek(0.82, "Strike", "neck_01", 0.9, s.get("slice")),
                ek(0.985, "Grab", "head", 1.8, s.get("rip")), ek(1.14, "Kill", "spine_03", 1.0), ek(1.38, "Throw")]), 1))

    # ---- 20 AIR / HEAD RIP: comes down with both hands on the head, forces it down, tears it out upwards
    AIR_CAM = [pk(0.0, (-6, 0, 30), (-10.0, 0, 0)), pk(0.20, (0, 0, -8), (4.0, 0, 0))]
    out.append(floor(move(
        "GK_Air_HeadRip", "head", 76.0, -6.0, duration=1.5, hold=(3, 4, -12),
        weapon=hidden_weapon(0.08, 1.28, 1.5),
        body=[pk(0.0), pk(0.20), pk(0.30, (2, 0, -20), (12, 0, 0)), pk(0.52, (0, 0, -24), (16, 0, 3)), pk(0.84, (0, 0, -16), (4, 0, -4)), pk(0.92, (4, 0, -26), (-6, 0, 0)), pk(1.10, (8, 0, -28), (-10, 0, 0)), pk(1.5, (8, 0, -28), (-10, 0, 0))],
        camera=AIR_CAM + [pk(0.28, (6, 0, -12), (-7.0, 0, -2.0)), pk(0.52, (4, 0, -10), (-9.0, 0, 1.5)), pk(0.84, (6, 0, -6), (-7.0, 0, -2.0)), pk(0.92, (-7, 0, 3), (4.0, -2.0, 4.0)), pk(1.10, (-2, 0, 0), (1.0, -1.0, 1.0)), pk(1.5)],
        left=[grip(0.0), cam("l", 0.12, (34, -20, 4), *HEAD_L, curl=0.2), tgt("l", 0.24, "head", (-3, -10, 8), *HEAD_L, curl=0.8), tgt("l", 0.52, "head", (-3, -10, 8), *HEAD_L, curl=1.0), tgt("l", 0.60, "head", (-7, -5, 14), *HAIR_L, curl=1.5),
              tgt("l", 0.88, "head", (-8, -4, 15), *HAIR_L, curl=1.8), cam("l", 0.96, (38, -9, 13), *CARRY_L, curl=1.8), cam("l", 1.14, (36, -8, 7), *CARRY_L, curl=1.8), cam("l", 1.28, (40, -30, 2), *CARRY_L, curl=0.6), grip(1.5)],
        right=[grip(0.0), cam("r", 0.12, (34, 20, 4), *HEAD_R, curl=0.2), tgt("r", 0.24, "head", (-3, 10, 8), *HEAD_R, curl=0.8), tgt("r", 0.52, "head", (-3, 10, 8), *HEAD_R, curl=1.0), tgt("r", 0.62, "clavicle_l", (-10, 4, 6), *PUSH_R, curl=0.6),
               tgt("r", 0.88, "clavicle_l", (-10, 4, 6), *PUSH_R, curl=0.8), cam("r", 1.0, (34, 22, -20), *PUSH_R, curl=0.6), cam("r", 1.10, (52, 14, -20), *PUSH_R, curl=0.4), cam("r", 1.28, LOW_R, *FIST_FWD_R, curl=1.2), grip(1.5)],
        events=[ek(0.24, "Strike", "head", 1.5, s.get("punch")), ek(0.52, "Strike", "neck_01", 0.6, s.get("crack")), ek(0.74, "Strike", "neck_01", 0.8, s.get("crack")), ek(0.90, "Grab", "head", 1.8, s.get("rip")),
                ek(1.10, "Kill", "spine_03", 1.0, s.get("punch")), ek(1.28, "Throw")]), 2))
    return out


# ---------- Heavy finish (Nebil 22.12.2026) ----------
# The moves above are keyed at their old speed; heavy() slows the end of each one down: the body resists (slow, trembling),
# then gives way at the old speed, then the view stays on the result. Times are the old times of the move.
#   strain (from, to, slower): the pull or the wind-up;  after (from, to, slower): what is left;  tremble 0..1
#   sounds: (old time, key of sounds()), played on top of the sounds of the move
#   kill: new old-time of the Kill key (the body stays on the blade until then)
HEAVY = {
    "GK_Front_HeadRip": dict(strain=(0.50, 0.62, 3.0), after=(0.67, 0.80, 2.0), tremble=1.0, sounds=[(0.50, "strain"), (0.66, "tear")]),
    "GK_Front_ArmRip": dict(strain=(0.34, 0.43, 3.4), after=(0.71, 0.84, 2.0), tremble=1.0, sounds=[(0.34, "strain"), (0.47, "tear"), (0.70, "crush")]),
    "GK_Front_HydraulicFist": dict(strain=(0.24, 0.42, 1.9), after=(0.50, 0.62, 2.4), tremble=0.4, sounds=[(0.485, "crush")]),
    "GK_Back_Blade": dict(strain=(0.28, 0.36, 2.2), after=(0.475, 0.56, 3.2), tremble=0.5, sounds=[(0.47, "bone"), (0.50, "bladerip")], kill=0.555),
    "GK_Back_NeckTear": dict(strain=(0.48, 0.56, 3.6), after=(0.61, 0.76, 1.9), tremble=1.0, sounds=[(0.48, "strain"), (0.59, "tear")]),
    "GK_Back_Stock": dict(strain=(0.27, 0.38, 1.8), after=(0.475, 0.60, 2.2), tremble=0.0, sounds=[(0.47, "bone")]),
    "GK_Air_Blade": dict(strain=(0.24, 0.37, 2.4), after=(0.44, 0.56, 2.0), tremble=0.8, sounds=[(0.24, "strain"), (0.42, "bladerip")]),
    "GK_Air_Fist": dict(strain=(0.25, 0.36, 1.8), after=(0.455, 0.60, 2.3), tremble=0.0, sounds=[(0.45, "crush")]),
    "GK_Air_Stock": dict(strain=(0.24, 0.35, 1.8), after=(0.445, 0.60, 2.1), tremble=0.0, sounds=[(0.44, "bone")]),
    "GK_Front_Stomp": dict(strain=(1.12, 1.28, 1.8), after=(1.375, 1.55, 2.0), tremble=0.0, sounds=[(1.0, "bone"), (1.37, "crush")]),
    "GK_Front_LegRip": dict(strain=(1.08, 1.22, 2.8), after=(1.55, 1.68, 1.9), tremble=1.0, sounds=[(1.08, "strain"), (1.27, "tear"), (1.54, "crush")]),
    "GK_Front_BothArms": dict(strain=(0.54, 0.68, 2.9), after=(0.755, 0.90, 1.8), tremble=1.0, sounds=[(0.54, "strain"), (0.735, "tear"), (1.05, "bone")]),
    "GK_Back_KneeStomp": dict(strain=(0.92, 1.05, 1.8), after=(1.135, 1.32, 2.0), tremble=0.0, sounds=[(0.26, "bone"), (1.13, "crush")]),
    "GK_Back_ArmRip": dict(strain=(0.46, 0.57, 3.2), after=(0.96, 1.10, 1.9), tremble=1.0, sounds=[(0.46, "strain"), (0.61, "tear"), (0.95, "crush")]),
    "GK_Front_SkullCrush": dict(strain=(0.40, 0.92, 2.1), after=(0.96, 1.12, 2.2), tremble=1.0, sounds=[(0.42, "strain"), (0.80, "bone"), (0.95, "crush")]),
    "GK_Front_Headbutt": dict(strain=(0.62, 0.86, 1.7), after=(0.95, 1.08, 2.2), tremble=0.3, sounds=[(0.48, "bone"), (0.94, "crush")]),
    "GK_Front_Uppercut": dict(strain=(0.72, 0.91, 2.0), after=(1.00, 1.14, 2.4), tremble=0.4, sounds=[(0.67, "bone"), (0.985, "tear")]),
    "GK_Back_Backbreaker": dict(strain=(0.50, 0.97, 2.3), after=(1.02, 1.14, 2.0), tremble=1.0, sounds=[(0.52, "strain"), (1.0, "bone")]),
    "GK_Back_Behead": dict(strain=(0.84, 0.97, 2.4), after=(1.00, 1.14, 2.0), tremble=0.6, sounds=[(0.50, "bladerip"), (0.84, "strain"), (0.985, "tear")]),
    "GK_Air_HeadRip": dict(strain=(0.58, 0.88, 2.4), after=(0.92, 1.08, 1.9), tremble=1.0, sounds=[(0.60, "strain"), (0.90, "tear")]),
    "GK_Air_Stomp": dict(strain=(0.62, 0.76, 1.8), after=(0.845, 1.05, 1.9), tremble=0.0, sounds=[(0.32, "bone"), (0.84, "crush")]),
}
TREMBLE_STEP = 0.034                 # s between two jerks
TREMBLE_CAMERA, TREMBLE_BODY = (0.5, 0.9), (0.9, 2.6)      # (cm, degrees) at tremble 1, at the end of the strain


# GDD §21.6 (Karahan 23.12.2026): nothing moves faster than a heavy suit can. Average speeds between two keys (peaks are 1.5 x):
REACH_SPEED, STRIKE_SPEED, FOOT_SPEED = 150.0, 330.0, 300.0      # cm/s: a hand that reaches / carries, a hand that hits or tears, the boot
HAND_TURN, VIEW_TURN = 420.0, 85.0                                # degrees/s
LONGEST = 2.8                                                     # s
STRAIN_LONGER, MAX_SLOWER = 1.55, 2.6                             # the resistance before the tear; limit of one stretch
# where the bones of the enemy are, seen from the eye (cm to the side, cm down from the target); only for the speeds
BONE_AT = {"head": (0, 0), "neck_01": (0, -12), "spine_03": (0, -36), "spine_02": (0, -48), "spine_01": (0, -60), "clavicle_r": (-8, -18), "clavicle_l": (8, -18), "upperarm_r": (-19, -22), "upperarm_l": (19, -22), "pelvis": (0, -72), "calf_l": (10, -30), "foot_l": (12, -20), "calf_r": (-10, -110)}


def _spot(m, k):
    p = k.get_editor_property("location"); s = k.get_editor_property("space")
    if s == unreal.AegisFPSpace.GRIP: return (28.0, 10.0, -20.0)
    if s != unreal.AegisFPSpace.TARGET: return (p.x, p.y, p.z)
    y, z = BONE_AT.get(str(k.get_editor_property("bone")), (0, 0)); return (m.get_editor_property("stand_off") + p.x, y + p.y, z + p.z)


def weigh(m, h):
    """Slowness of every stretch of the move, as [(from, to, factor)] in old times."""
    hits = [e.get_editor_property("time") for e in m.get_editor_property("events") if e.get_editor_property("event") in (unreal.AegisFPEvent.STRIKE, unreal.AegisFPEvent.GORE, unreal.AegisFPEvent.GRAB, unreal.AegisFPEvent.KILL)
            and e.get_editor_property("strength") > 0.75]
    need, cuts = [], {0.0, m.get_editor_property("duration")}
    for prop in ("right_hand", "left_hand", "foot"):
        keys = list(m.get_editor_property(prop))
        for a, b in zip(keys, keys[1:]):
            ta, tb = a.get_editor_property("time"), b.get_editor_property("time")
            if tb <= ta: continue
            p, q = _spot(m, a), _spot(m, b); d = sum((x - y) ** 2 for x, y in zip(p, q)) ** 0.5
            hit = any(-0.09 <= t - tb <= 0.03 or 0 <= t - ta <= 0.04 for t in hits); v = FOOT_SPEED if prop == "foot" else STRIKE_SPEED if hit else REACH_SPEED
            grips = unreal.AegisFPSpace.GRIP in (a.get_editor_property("space"), b.get_editor_property("space"))
            turn = 0.0 if prop == "foot" or grips else a.get_editor_property("rotation").quaternion().angular_distance(b.get_editor_property("rotation").quaternion()) * 57.3
            need.append((ta, tb, max(d / v, turn / (HAND_TURN * (2 if hit else 1))) / (tb - ta))); cuts |= {ta, tb}
    keys = list(m.get_editor_property("camera"))
    for a, b in zip(keys, keys[1:]):
        ta, tb = a.get_editor_property("time"), b.get_editor_property("time"); r, q = a.get_editor_property("rotation"), b.get_editor_property("rotation")
        hit = any(ta - 0.01 <= t <= tb + 0.03 for t in hits)
        if tb > ta: need.append((ta, tb, max(abs(r.pitch - q.pitch), abs(r.yaw - q.yaw), abs(r.roll - q.roll)) / (VIEW_TURN * (1.8 if hit else 1)) / (tb - ta))); cuts |= {ta, tb}
    for a, b, k in ((h["strain"][0], h["strain"][1], h["strain"][2] * STRAIN_LONGER), h["after"]): need.append((a, b, k)); cuts |= {a, b}
    cuts = sorted(cuts); out = []
    for a, b in zip(cuts, cuts[1:]):
        c = (a + b) / 2; strain = h["strain"][0] <= c <= h["strain"][1]
        k = max([1.0] + [v if strain else min(v, MAX_SLOWER) for ta, tb, v in need if ta <= c <= tb]); out.append((a, b, k))
    extra = sum((b - a) * (k - 1.0) for a, b, k in out); room = max(0.3, LONGEST - m.get_editor_property("duration"))      # a fight must not stand still
    return [(a, b, 1.0 + (k - 1.0) * min(1.0, room / max(extra, 1e-6))) for a, b, k in out]


def heavy_time(w, t):
    """Old time -> new time."""
    return t + sum((min(max(t, a), b) - a) * (k - 1.0) for a, b, k in w)


def _trembling(keys, t0, t1, amount):
    """Extra keys between t0 and t1 (new time): the pose of the move plus small jerks that grow until it gives way."""
    if amount[0] <= 0.0 or len(keys) < 2:
        return keys
    n = int((t1 - t0) / TREMBLE_STEP)
    extra = []
    for i in range(1, n):
        t = t0 + i * (t1 - t0) / n
        j = max(k for k in range(len(keys)) if keys[k].get_editor_property("time") <= t)
        a, b = keys[j], keys[min(j + 1, len(keys) - 1)]
        ta, tb = a.get_editor_property("time"), b.get_editor_property("time")
        u = 0.0 if tb <= ta else (t - ta) / (tb - ta)
        g = (0.35 + 0.65 * i / n) * (1 if i % 2 else -1)
        la, lb, ra, rb = (x.get_editor_property(p) for p in ("location", "rotation") for x in (a, b))
        mix = lambda x, y: x + (y - x) * u
        extra.append(pk(t, (mix(la.x, lb.x) - abs(g) * amount[0], mix(la.y, lb.y) + g * amount[0], mix(la.z, lb.z)),
                        (mix(ra.pitch, rb.pitch) + g * amount[1] * 0.4, mix(ra.yaw, rb.yaw) - g * amount[1] * 0.5, mix(ra.roll, rb.roll) + g * amount[1]),
                        mix(a.get_editor_property("hide"), b.get_editor_property("hide"))))
    return sorted(keys + extra, key=lambda k: k.get_editor_property("time"))


def heavy(moves, s):
    for m in moves:
        h = HEAVY.get(str(m.get_editor_property("name")))
        if not h:
            continue
        ev = [e.copy() for e in m.get_editor_property("events")]
        for e in ev:
            if "kill" in h and e.get_editor_property("event") == unreal.AegisFPEvent.KILL:
                e.set_editor_property("time", h["kill"])
        ev += [ek(t, "Sound", "None", 1.0, s[key]) for t, key in h["sounds"] if s.get(key)]
        m.set_editor_property("events", ev)
        name = str(m.get_editor_property("name")); d = 0 if "_Front_" in name else 1 if "_Back_" in name else 2
        if "_Stock" not in name:          # GDD 21.6: room to see it (the new arms are thick, hoods and hats are wide)
            m.set_editor_property("stand_off", max(m.get_editor_property("stand_off"), (76.0, 78.0, 72.0)[d]))
        if d == 0:                        # the face stays up: a pull towards the player does not bow the head
            body = [k.copy() for k in m.get_editor_property("body")]
            for k in body:
                r = k.get_editor_property("rotation")
                if r.pitch > 0: k.set_editor_property("rotation", unreal.Rotator(pitch=r.pitch * -0.6, yaw=r.yaw, roll=r.roll))
            m.set_editor_property("body", body)
        w = weigh(m, h)
        for prop in ("weapon", "camera", "body", "right_hand", "left_hand", "events", "blade", "foot", "follow"):
            keys = [k.copy() for k in m.get_editor_property(prop)]
            for k in keys:
                k.set_editor_property("time", heavy_time(w, k.get_editor_property("time")))
            if prop in ("camera", "body"):
                cm, deg = TREMBLE_CAMERA if prop == "camera" else TREMBLE_BODY
                a, b = heavy_time(w, h["strain"][0]), heavy_time(w, h["strain"][1])
                keys = _trembling(keys, a, b, (cm * h["tremble"], deg * h["tremble"]))
            m.set_editor_property(prop, keys)
        m.set_editor_property("duration", heavy_time(w, m.get_editor_property("duration")))
    return moves


def build_all(s):
    """The 21 glory kills as the game plays them."""
    return heavy(build(s) + build_floor(s) + build_new(s), s)


def build_takedowns(s):
    """GDD §4.9 / §18.7: silent takedowns from behind, 1.2 s. The body is held, then sinks down limp in the player's hands."""
    T = 1.2
    out = []
    SINK = lambda a, b: [pk(a, (-2, 0, -4), (10, 0, 0)), pk(b, (4, 0, -34), (24, 0, 6)), pk(T, (4, 0, -34), (24, 0, 6))]
    CAM_DOWN = [pk(0.92, (2, 0, -10), (-9, 0, -1)), pk(1.04, (1, 0, -6), (-6, 0, 0)), pk(T)]

    # ---- 0 NECK BLADE: head pulled back, the wrist blade into the side of the neck, drawn out forward
    out.append(move(
        "TD_NeckBlade", "head", 50.0, -6.0, duration=T,
        weapon=hidden_weapon(0.12, 0.98, T),
        body=[pk(0.0), pk(0.16), pk(0.28, (-7, 0, 0), (12, 0, -3)), pk(0.42, (-6, 0, 0), (13, 3, -4)), pk(0.47, (-5, -2, 0), (12, -4, -8)),
              pk(0.60, (-6, 0, -2), (13, 5, -3)), pk(0.68, (-4, 0, -2), (10, 9, 2))] + SINK(0.78, 1.0),
        camera=[pk(0.0), pk(0.16, (0, 0, 0), (0, 1.0, 1.0)), pk(0.28, (2, 0, 0), (1.0, 0, 1.5)), pk(0.45, (4, 1, 0), (0, -2.5, -3.0)), pk(0.60, (4, 0, 0), (0, -1.5, -2.0)),
                pk(0.68, (3, 0, 0), (-1.0, 2.0, 2.0))] + CAM_DOWN,
        left=[grip(0.0), cam("l", 0.14, (32, -16, -2), *HEAD_L, curl=0.3), tgt("l", 0.25, "head", (3, -10, 5), *HEAD_L, curl=1.1),
              tgt("l", 0.72, "head", (3, -10, 5), *HEAD_L, curl=1.2), tgt("l", 0.92, "head", (0, -10, 5), *HEAD_L, curl=0.9), cam("l", 1.02, (28, -20, -22), *OPEN_L, curl=0.5), grip(T)],
        right=[grip(0.0), cam("r", 0.18, (14, 24, -16), *STAB_FWD_R), cam("r", 0.34, (12, 27, -8), (0.75, -0.65, 0.05), (0, -0.2, -1)),
               tgt("r", 0.44, "neck_01", (-12, 13, 5), (0.75, -0.65, 0.05), (0, -0.2, -1)), tgt("r", 0.60, "neck_01", (-11, 12, 5), (0.7, -0.7, 0.1), (0.3, -0.2, -1)),
               tgt("r", 0.68, "neck_01", (-4, 24, 8), (0.9, 0.2, 0.2), (0, 0.2, -1)), cam("r", 0.80, (30, 26, -14), *CUT_SIDE_R), cam("r", 1.0, (22, 22, -24), *FIST_FWD_R, curl=1.2), grip(T)],
        blade=[(0.0, 0.0), (0.18, 0.0), (0.28, 1.0), (0.42, 1.0), (0.48, 0.35), (0.61, 0.35), (0.68, 1.0), (0.84, 1.0), (0.96, 0.0)],
        events=[ek(0.25, "Strike", "head", 0.0, s.get("grab")), ek(0.45, "Strike", "neck_01", 0.9, s.get("stab")), ek(0.57, "Strike", "neck_01", 0.4),
                ek(0.67, "Strike", "neck_01", 1.3, s.get("slice")), ek(0.86, "Kill", "neck_01")]))

    # ---- 1 NECK SNAP: both hands on the head, a short turn, then the hard one
    out.append(move(
        "TD_NeckSnap", "head", 49.0, -6.0, duration=T,
        weapon=hidden_weapon(0.12, 0.98, T),
        body=[pk(0.0), pk(0.16), pk(0.28, (-7, 0, 0), (11, 0, 0)), pk(0.44, (-6, 0, -1), (11, 14, 4)), pk(0.50, (-6, 0, -1), (11, 14, 4)),
              pk(0.56, (-5, -2, -3), (9, -40, -10)), pk(0.68, (-5, 0, -4), (10, -30, -6)), pk(0.78, (-2, 0, -6), (10, -26, -4)), pk(1.0, (4, 0, -34), (24, -20, 4)), pk(T, (4, 0, -34), (24, -20, 4))],
        camera=[pk(0.0), pk(0.16, (0, 0, 0), (0, 0, 0.5)), pk(0.28, (2, 0, 0), (0.5, 0, 0)), pk(0.46, (3, 1, 0), (0, 2.5, 3.5)), pk(0.56, (5, -1, -1), (-1.5, -5.0, -7.0)),
                pk(0.68, (4, 0, -1), (-1.0, -2.0, -3.0))] + CAM_DOWN,
        left=[grip(0.0), cam("l", 0.14, (32, -17, 0), *HEAD_L, curl=0.3), tgt("l", 0.25, "head", (0, -11, 7), *HEAD_L, curl=0.8),
              tgt("l", 0.46, "head", (-7, -10, 8), *HEAD_L, curl=0.9), tgt("l", 0.56, "head", (6, -9, 11), *HEAD_L, curl=1.0), tgt("l", 0.70, "head", (4, -10, 9), *HEAD_L, curl=0.8),
              tgt("l", 0.90, "head", (0, -11, 6), *HEAD_L, curl=0.6), cam("l", 1.02, (28, -20, -22), *OPEN_L, curl=0.5), grip(T)],
        right=[grip(0.0), cam("r", 0.14, (32, 18, 0), *HEAD_R, curl=0.3), tgt("r", 0.25, "head", (0, 11, 5), *HEAD_R, curl=0.8),
               tgt("r", 0.46, "head", (6, 10, 5), *HEAD_R, curl=1.0), tgt("r", 0.56, "head", (-9, 9, 3), *HEAD_R, curl=1.0), tgt("r", 0.70, "head", (-6, 10, 4), *HEAD_R, curl=0.8),
               tgt("r", 0.90, "head", (-2, 11, 4), *HEAD_R, curl=0.6), cam("r", 1.02, (26, 20, -24), *FIST_FWD_R, curl=0.8), grip(T)],
        events=[ek(0.25, "Strike", "head", 0.0, s.get("grab")), ek(0.545, "Strike", "neck_01", 0.0, s.get("crack")), ek(0.86, "Kill", "neck_01")]))

    # ---- 2 SPINE BLADE: held by the shoulder, the blade low into the back, a second time under the shoulder blade
    out.append(move(
        "TD_SpineBlade", "neck_01", 52.0, -14.0, duration=T,
        weapon=hidden_weapon(0.12, 0.98, T),
        body=[pk(0.0), pk(0.16), pk(0.28, (-5, 0, 0), (8, 0, -2)), pk(0.40, (3, 0, 1), (-3, 3, 2)), pk(0.50, (-4, 0, -2), (8, 0, -2)), pk(0.60, (4, 0, 2), (-4, 4, 3)),
              pk(0.70, (-3, 0, -3), (8, 3, 0))] + SINK(0.80, 1.0),
        camera=[pk(0.0), pk(0.16, (0, 0, 0), (0, 0.5, 1.0)), pk(0.30, (0, 0, 0), (0.5, 1.5, 2.0)), pk(0.40, (6, 0, -2), (-1.5, -1.5, -3.0)), pk(0.50, (0, 0, 0), (0.5, 1.5, 1.5)),
                pk(0.60, (7, 0, -1), (-1.5, -1.5, -3.5)), pk(0.70, (3, 0, 0), (0, 0, -1))] + CAM_DOWN,
        left=[grip(0.0), cam("l", 0.14, (32, -16, -8), *OPEN_L, curl=0.3), tgt("l", 0.25, "upperarm_l", (-7, 6, 8), *GRAB_NECK_L, curl=1.5),
              tgt("l", 0.72, "upperarm_l", (-7, 6, 8), *GRAB_NECK_L, curl=1.6), tgt("l", 0.92, "upperarm_l", (-7, 6, 8), *GRAB_NECK_L, curl=1.2), cam("l", 1.02, (28, -20, -22), *OPEN_L, curl=0.5), grip(T)],
        right=[grip(0.0), cam("r", 0.18, (10, 22, -26), *STAB_FWD_R), cam("r", 0.32, (4, 24, -26), *STAB_FWD_R), tgt("r", 0.40, "spine_02", (-15, 6, 0), *STAB_FWD_R),
               cam("r", 0.50, (6, 24, -22), *STAB_FWD_R), tgt("r", 0.60, "spine_03", (-14, 7, 4), *STAB_UP_R), tgt("r", 0.72, "spine_03", (-14, 7, 4), *STAB_UP_R),
               cam("r", 0.82, (22, 24, -20), *STAB_FWD_R), cam("r", 1.0, (22, 22, -24), *FIST_FWD_R, curl=1.2), grip(T)],
        blade=[(0.0, 0.0), (0.18, 0.0), (0.28, 1.0), (0.37, 1.0), (0.42, 0.35), (0.48, 1.0), (0.57, 1.0), (0.62, 0.35), (0.74, 0.35), (0.80, 1.0), (0.88, 1.0), (0.98, 0.0)],
        events=[ek(0.25, "Strike", "neck_01", 0.0, s.get("grab")), ek(0.40, "Strike", "spine_02", 0.9, s.get("stab")), ek(0.60, "Strike", "spine_03", 1.2, s.get("stab")),
                ek(0.78, "Strike", "spine_03", 0.5, s.get("slice")), ek(0.86, "Kill", "spine_03")]))
    return out


def sounds():
    out = {}
    for key, name in (("stab", "SFX_Glory_Stab"), ("punch", "SFX_Glory_Punch"), ("stock", "SFX_Glory_StockHit"),
                      ("rip", "SFX_Glory_Rip"), ("pop", "SFX_Glory_HeadPop")):
        out[key] = unreal.load_asset("/Game/Aegis/Audio/SFX/" + name)
    for key, name, fallback in (("crack", "SFX_Gore_BoneCrack", "rip"), ("grab", "SFX_Gore_Grab", "stock"), ("slice", "SFX_Gore_Slice", "stab"),
                                ("rip", "SFX_Gore_LimbTear", "rip"), ("pop", "SFX_Gore_HeadPop", "pop"), ("charge", "SFX_Slam_Hydraulic", None)):
        path = "/Game/Aegis/Audio/SFX/" + name
        out[key] = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else out.get(fallback)
    # Nebil 22.12.2026: ElevenLabs layers on top (setup_glory_heavy.py); None until they are imported.
    for key, name in (("strain", "Strain"), ("tear", "Tear"), ("crush", "Crush"), ("bladerip", "BladeRip"), ("bone", "BoneSnap")):
        path = "/Game/Aegis/Audio/SFX/SFX_GloryHeavy_" + name
        out[key] = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    return out


import builtins
if getattr(builtins, "glory_live", False):
    rig = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
    rig.set_editor_property("glory_kills", build_all(sounds()))
    rig.set_editor_property("takedowns", build_takedowns(sounds()))
    print("glory moves set live:", len(rig.get_editor_property("glory_kills")), "takedowns", len(rig.get_editor_property("takedowns")))
