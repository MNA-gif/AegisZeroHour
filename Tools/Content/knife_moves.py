# Poses, swings and executions of the plasma greatsword for setup_sidearms.py (pk / ek / move / with_parts / axes / RT / TF come from there).
# Camera space: X forward, Y right, Z up (cm). A key of the sword is bp(time, place of the right fist, where the blade points, where the leading edge
# looks): in every cut the edge looks where the blade goes. All moves flow (bFlow): one curve through the keys, a repeated key is a hold.
OFFSET = (52, 26, -27)
ROLL = 0.0
REST = ((0.52, -0.06, 0.85), (0.60, -0.76, -0.42))                   # held upright at the right side, the flat half turned to the eye
VIEW = TF(V(0, 0, 0), axes(*REST), V(1, 1, 1))
STAND = 112.0                                                        # the sword kills from this far (eye to target bone)


def bp(t, at, blade, edge):
    q = VIEW.inverse().multiply(TF(V(0, 0, 0), axes(blade, edge), V(1, 1, 1))).rotation.rotator()
    return pk(t, [a - o for a, o in zip(at, OFFSET)], (q.pitch, q.yaw, q.roll))


def turned(blade, edge, deg):
    """The edge turned about the blade: a cut whose plane goes through the eye would show the sword as a thin line."""
    b, e = V(*blade).normal(), V(*edge).normal(); c = KM.greater_greater_vector_rotator(e, KM.rotator_from_axis_and_angle(b, deg))
    return (c.x, c.y, c.z)


def shift(keys, t0):
    """The same keys, t0 seconds later."""
    out = []
    for k in keys:
        c = k.copy(); c.set_editor_property("time", k.get_editor_property("time") + t0); out.append(c)
    return out


def flow(m, cut=0.0, blend=0.0):
    with_parts(m, blend=blend); m.set_editor_property("flow", True); m.set_editor_property("cut_angle", cut)
    return m


# ---- the three cuts of the chain: (keys, time of the blow)
CUT1 = [bp(0.13, (40, 31, -2), (-0.22, 0.42, 0.88), (0.80, -0.50, 0.30)), bp(0.19, (53, 20, -4), (0.52, 0.34, 0.78), (0.45, -0.88, 0.10)), bp(0.23, (60, 3, -11), (0.94, -0.22, 0.26), (-0.05, -0.82, -0.57)),
        bp(0.275, (56, -14, -24), (0.60, -0.76, -0.24), (-0.55, -0.35, -0.75)), bp(0.36, (47, -22, -36), (0.10, -0.95, -0.30), (-0.70, -0.10, -0.70))]
CUT2 = [bp(0.13, (44, -23, -24), (0.05, -0.97, -0.24), (0.80, 0.05, 0.60)), bp(0.19, (55, -14, -20), (0.66, -0.75, -0.04), (0.58, 0.55, 0.60)), bp(0.23, (60, 5, -13), (0.95, 0.14, 0.26), (-0.22, 0.86, 0.46)),
        bp(0.275, (52, 21, -7), (0.52, 0.70, 0.48), (-0.66, 0.68, 0.30)), bp(0.36, (42, 29, -8), (0.02, 0.76, 0.65), (-0.86, 0.40, 0.10))]
CUT3 = [bp(0.17, (40, 30, -15), (-0.14, 0.98, 0.14), (0.98, 0.14, 0.02)), bp(0.235, (53, 22, -15), (0.66, 0.75, 0.06), (0.74, -0.66, 0.0)), bp(0.275, (61, 2, -15), (0.99, -0.10, 0.04), (-0.10, -0.99, 0.0)),
        bp(0.32, (53, -18, -17), (0.55, -0.83, 0.0), (-0.83, -0.55, 0.0)), bp(0.42, (47, -24, -30), (0.0, -0.99, -0.06), (-0.99, 0.0, 0.0))]
# ---- the great cleave: over the head, a held breath, straight down
DOWN = ((52, -5, -33), (0.74, -0.38, -0.55), turned((0.74, -0.38, -0.55), (-0.55, -0.50, -0.66), 48))
CLEAVE = [bp(0.26, (42, 12, 12), (-0.42, 0.30, 0.85), (0.85, -0.10, 0.45)), bp(0.33, (40, 13, 14), (-0.52, 0.32, 0.79), (0.80, -0.10, 0.55)), bp(0.40, (56, 10, 12), (0.42, 0.20, 0.88), (0.86, -0.30, -0.35)),
          bp(0.44, (62, 5, -10), (0.95, -0.06, 0.30), (0.20, -0.50, -0.84)), bp(0.475, (58, -1, -26), (0.84, -0.24, -0.48), turned((0.84, -0.24, -0.48), (-0.40, -0.55, -0.73), 30)), bp(0.58, *DOWN), bp(0.68, *DOWN)]
NECK = [k.copy() for k in CUT3]                                      # the level cut at the height of the neck
for _k in NECK:
    _l = _k.get_editor_property("location"); _k.set_editor_property("location", V(_l.x, _l.y, _l.z + 11))
swing = lambda n: ek(0.07, "Sound", sound=sfx("Blade_Swing_0%d" % n))

_g = {"__name__": "glory"}
exec(open(ROOT_ + "Tools/Content/fp_glory_moves.py", encoding="utf-8").read(), _g)
GS_ = _g["sounds"](); FOOT, FOOT_REST = _g["ft"], (-46, 15, 14)
SLICE, RIP, POP, STAB, CRACK = (GS_.get(k) for k in ("slice", "rip", "pop", "stab", "crack"))
HIT, HEAVY = sfx("Blade_Hit_01"), sfx("Blade_HitHeavy")


def kill(name, direction, duration, bone, pitch, weapon, camera, events, body=(), bury=(), foot=(), cut=0.0, stand=STAND):
    m = flow(move(name, duration, weapon=[pk(0.0)] + list(weapon) + [pk(duration)], camera=[pk(0.0)] + list(camera) + [pk(duration)], events=list(events), target_bone=bone), cut)
    for k, v in dict(direction=direction, stand_off=stand, look_pitch=pitch, body=list(body), bury=slide_keys(*bury), foot=list(foot)).items():
        m.set_editor_property(k, v)
    return m


BACK = ((28, 17, -20), (0.98, -0.13, 0.10), (0.10, -0.25, -0.96))            # drawn back for a thrust
DEEP = ((56, 5, -14), (0.99, -0.05, 0.06), (0.06, -0.25, -0.96))
LIFT = ((54, 4, -6), (0.93, -0.04, 0.36), (0.36, -0.25, -0.90))
KILLS = [
    # 0 front: the head comes off with a level cut, the way back takes both arms and throws the body away
    kill("GS_Beheader", 0, 1.35, "head", -2.0,
         NECK + [bp(0.52, (41, -25, -24), (0.0, -0.98, -0.18), (0.80, 0.05, 0.60))] + shift(CUT2[1:], 0.44),
         [pk(0.17, (0, 0, 0), (0.5, 2.5, 2.0)), pk(0.275, (6, 0, 0), (-1.0, -3.0, -4.5)), pk(0.50, (2, 0, 0), (0, -3.0, -2.0)), pk(0.67, (8, 0, 0), (-1.0, 3.0, 5.0)), pk(0.95, (2, 0, 0), (0, 1.0, 1.0))],
         [swing(3), ek(0.262, "Strike", "head", 1.4, HIT), ek(0.268, "Gore", "head", 1.6, SLICE), ek(0.50, "Sound", sound=sfx("Blade_Swing_02")), ek(0.655, "Gore", "upperarm_r", 1.3, HEAVY), ek(0.66, "Gore", "upperarm_l", 1.3, RIP), ek(0.67, "Kill", "spine_03", 1.5)],
         body=[pk(0.0), pk(0.262), pk(0.34, (3, -3, 0), (-5, -9, -8)), pk(0.60, (-2, 0, -7), (6, 4, 4))]),
    # 1 front: run through, lifted off the floor, kicked from the blade
    kill("GS_Impaler", 0, 1.85, "spine_03", 1.0,
         [bp(0.17, *BACK), bp(0.23, *BACK), bp(0.31, *DEEP), bp(0.42, *DEEP), bp(0.66, *LIFT), bp(1.0, (55, 4, -5), (0.92, -0.04, 0.38), (0.38, 0.35, -0.85)), bp(1.10, (56, 4, -5), (0.92, -0.04, 0.38), (0.38, 0.35, -0.85)), bp(1.24, (30, 14, -18), (0.95, -0.10, 0.28), (0.28, -0.3, -0.9)), bp(1.42, (44, 22, -22), (0.62, -0.04, 0.78), (0.62, -0.65, -0.44))],
         [pk(0.20, (-6, 0, 0), (0.5, 1.5, 1.5)), pk(0.32, (16, 0, -2), (-2.0, -1.5, -3.0)), pk(0.44, (12, 0, -1), (-1.0, -1.0, -2.0)), pk(0.68, (9, 0, 2), (3.0, 0, -1.0)), pk(1.0, (9, 0, 2), (2.6, 0.6, 1.5)), pk(1.13, (10, 0, 0), (-3.0, 0, 3.0)), pk(1.4, (0, 0, 0), (0, 0, 0.5))],
         [ek(0.13, "Sound", sound=sfx("Blade_Thrust")), ek(0.295, "Strike", "spine_03", 1.8, HEAVY), ek(0.30, "Sound", sound=STAB), ek(0.62, "Strike", "spine_03", 0.8, CRACK), ek(0.95, "Strike", "spine_03", 1.0, SLICE), ek(1.12, "Strike", "spine_03", 1.6, GS_.get("punch")), ek(1.13, "Kill", "spine_03", 1.8)],
         body=[pk(0.0), pk(0.285), pk(0.34, (14, 0, 2), (9, 0, 2)), pk(0.44, (12, 0, 2), (12, 0, 0)), pk(0.68, (8, 0, 24), (-6, 2, 2)), pk(0.95, (8, 0, 23), (-4, -3, -3)), pk(1.10, (8, 0, 23), (-6, 4, 3))],
         bury=((0.0, 0), (0.24, 0), (0.29, 1), (1.13, 1), (1.18, 0)),
         foot=[FOOT(0.86, (10, 8, 40)), FOOT(1.02, (-24, 6, 10), "spine_01"), FOOT(1.12, (-3, 2, 6), "spine_01", True), FOOT(1.22, (-6, 3, 4), "spine_01"), FOOT(1.5, FOOT_REST)]),
    # 2 front: split from the crown down
    kill("GS_Splitter", 0, 1.35, "head", -8.0,
         CLEAVE[:1] + shift(CLEAVE[1:6], 0.03) + shift(CLEAVE[6:], 0.16),
         [pk(0.34, (-4, 0, 4), (5.0, 0, 1.0)), pk(0.50, (12, 0, -6), (-7.0, 0, -1.5)), pk(0.68, (8, 0, -5), (-5.0, 0, -1.0)), pk(0.95, (2, 0, -1), (-1.0, 0, 0))],
         [ek(0.30, "Sound", sound=sfx("Blade_Thrust")), ek(0.465, "Strike", "head", 1.8, HEAVY), ek(0.468, "Burst", "head", 2.2, POP), ek(0.50, "Gore", "upperarm_l", 1.4, RIP), ek(0.505, "Gore", "upperarm_r", 1.4), ek(0.53, "Kill", "spine_03", 1.0, CRACK)],
         body=[pk(0.0), pk(0.36, (4, 0, 0), (-8, 0, 0)), pk(0.462, (4, 0, 0), (-8, 0, 0)), pk(0.53, (2, 0, -20), (10, 0, 0))], cut=90.0),
    # 3 front: a low sweep takes both legs, then the point goes down through the chest
    kill("GS_Reaper", 0, 1.95, "spine_03", -4.0,
         [bp(0.17, (40, 31, -26), (0.0, 0.97, -0.20), (0.95, 0.05, -0.20)), bp(0.235, (53, 22, -28), (0.62, 0.66, -0.42), (0.70, -0.72, -0.05)), bp(0.275, (59, 2, -29), (0.86, -0.08, -0.50), (-0.08, -0.99, 0.02)), bp(0.32, (52, -18, -28), (0.50, -0.78, -0.36), (-0.80, -0.58, 0.05)),
          bp(0.46, (40, -20, -22), (0.10, -0.85, 0.50), (-0.6, -0.3, -0.7)), bp(0.76, *BACK), bp(0.84, *BACK), bp(0.93, *DEEP), bp(1.08, *DEEP), bp(1.20, (57, 5, -14), (0.99, -0.05, 0.06), (0.10, 0.80, 0.55)), bp(1.36, (57, 5, -14), (0.99, -0.05, 0.06), (0.10, 0.80, 0.55)), bp(1.52, (34, 16, -18), (0.90, -0.10, 0.35), (0.3, -0.6, -0.7))],
         [pk(0.17, (0, 0, -2), (-1.0, 2.5, 2.0)), pk(0.28, (6, 0, -4), (-2.0, -3.0, -4.5)), pk(0.46, (2, 0, -2), (0, -1.0, -1.0)), pk(0.84, (-6, 0, 3), (1.0, 1.0, 1.0)), pk(0.95, (16, 0, -8), (-2.5, -0.5, -2.0)), pk(1.12, (12, 0, -6), (-1.0, 0, 0)), pk(1.24, (13, 0, -7), (-1.5, 0, 3.0)), pk(1.40, (8, 0, -4), (0, 0, 1.0)), pk(1.65, (0, 0, 0), (0, 0, 0))],
         [swing(1), ek(0.265, "Gore", "thigh_l", 1.0, HIT), ek(0.27, "Gore", "thigh_r", 1.0, SLICE), ek(0.275, "Strike", "spine_01", 1.2), ek(0.48, "Strike", "spine_01", 0.4, CRACK), ek(0.82, "Sound", sound=sfx("Blade_Thrust")), ek(0.93, "Strike", "spine_03", 1.9, HEAVY), ek(1.20, "Strike", "spine_03", 1.2, RIP), ek(1.24, "Kill", "spine_03", 1.0)],
         body=[pk(0.0), pk(0.265), pk(0.46, (2, 0, -52), (4, 0, 3)), pk(0.52, (2, 0, -50), (-3, 0, 1)), pk(0.92, (3, 0, -51), (-6, 0, 0)), pk(0.98, (6, 0, -58), (-16, 0, 0)), pk(1.20, (6, 0, -58), (-15, 5, 2))],
         bury=((0.0, 0), (0.90, 0), (0.935, 1), (1.36, 1), (1.44, 0)), cut=0.0),
    # 4 back: through the spine, then torn out upwards through the skull
    kill("GS_SpineRipper", 1, 1.65, "spine_03", 2.0,
         [bp(0.17, *BACK), bp(0.22, *BACK), bp(0.30, *DEEP), bp(0.58, (56, 5, -15), (0.98, -0.05, 0.16), (-0.16, 0.0, 0.98)), bp(0.66, (56, 5, -17), (0.97, -0.05, 0.20), (-0.20, 0.0, 0.97)), bp(0.76, (54, 5, 4), (0.55, -0.02, 0.83), (-0.83, 0.0, 0.55)), bp(0.84, (44, 8, 13), (-0.10, 0.10, 0.98), (-0.98, 0.0, -0.10)), bp(1.0, (42, 14, 6), (-0.15, 0.18, 0.95), (-0.9, 0.3, -0.10))],
         [pk(0.20, (-5, 0, 0), (0.5, 1.5, 1.5)), pk(0.31, (15, 0, -2), (-2.0, -1.0, -3.0)), pk(0.62, (11, 0, -4), (-4.0, 0, -1.0)), pk(0.80, (6, 0, 5), (8.0, 0, 2.0)), pk(1.1, (0, 0, 0), (1.5, 0, 0))],
         [ek(0.13, "Sound", sound=sfx("Blade_Thrust")), ek(0.285, "Strike", "spine_03", 1.8, HEAVY), ek(0.29, "Sound", sound=STAB), ek(0.55, "Strike", "spine_03", 0.8, CRACK), ek(0.64, "Sound", sound=sfx("Blade_Swing_03")), ek(0.755, "Burst", "head", 2.3, POP), ek(0.765, "Kill", "spine_03", 1.0, RIP)],
         body=[pk(0.0), pk(0.275), pk(0.33, (13, 0, 3), (-9, 0, 2)), pk(0.56, (8, 0, -3), (6, 0, 0)), pk(0.66, (8, 0, -5), (8, 0, 0)), pk(0.76, (8, 0, 14), (-6, 0, 0))],
         bury=((0.0, 0), (0.23, 0), (0.28, 1), (0.70, 1), (0.76, 0)), cut=90.0),
    # 5 back: the head flies, the body drops to its knees and is cut down
    kill("GS_Executioner", 1, 1.50, "head", -2.0,
         NECK + [bp(0.56, (38, -10, 6), (-0.40, -0.40, 0.82), (0.80, 0.10, 0.50))] + shift(CLEAVE[1:6], 0.36),
         [pk(0.17, (0, 0, 0), (0.5, 2.5, 2.0)), pk(0.275, (6, 0, 0), (-1.0, -3.0, -4.5)), pk(0.60, (-2, 0, 3), (0, -0.5, 0)), pk(0.83, (12, 0, -6), (-11.0, 0, -1.0)), pk(1.0, (8, 0, -4), (-8.0, 0, 0)), pk(1.25, (0, 0, 0), (-1.0, 0, 0))],
         [swing(3), ek(0.262, "Strike", "head", 1.4, HIT), ek(0.268, "Gore", "head", 1.5, SLICE), ek(0.62, "Sound", sound=sfx("Blade_Thrust")), ek(0.80, "Gore", "upperarm_r", 1.4, HEAVY), ek(0.805, "Strike", "spine_03", 1.8, RIP), ek(0.82, "Kill", "spine_03", 1.1)],
         body=[pk(0.0), pk(0.262), pk(0.34, (3, 0, 0), (-4, 8, 6)), pk(0.62, (2, 0, -36), (3, 0, 0)), pk(0.79, (2, 0, -38), (0, 0, 0))], cut=0.0),
    # 6 air: down on it with the point first
    kill("GS_Skyfall", 2, 1.45, "spine_03", 2.0,
         [bp(0.10, *BACK), bp(0.16, *BACK), bp(0.235, *DEEP), bp(0.46, *DEEP), bp(0.60, (57, 5, -13), (0.98, -0.05, 0.10), (0.05, -0.90, -0.40)), bp(0.72, (57, 5, -13), (0.98, -0.05, 0.10), (0.05, -0.90, -0.40)), bp(0.84, (48, -14, -10), (0.55, -0.75, 0.30), (-0.65, -0.65, -0.2)), bp(1.02, (44, -18, -16), (0.10, -0.80, 0.55), (-0.4, -0.7, -0.5))],
         [pk(0.15, (-3, 0, 4), (3.0, 0, 1.0)), pk(0.25, (14, 0, -8), (-7.0, 0, -2.0)), pk(0.48, (10, 0, -5), (-5.0, 0, -1.0)), pk(0.64, (11, 0, -6), (-5.0, 0, 2.0)), pk(0.84, (4, 0, 0), (0, -3.0, -4.0)), pk(1.1, (0, 0, 0), (0, 0, 0))],
         [ek(0.08, "Sound", sound=sfx("Blade_Thrust")), ek(0.23, "Strike", "spine_03", 2.0, HEAVY), ek(0.24, "Sound", sound=STAB), ek(0.60, "Strike", "spine_03", 1.0, CRACK), ek(0.80, "Gore", "head", 1.8, SLICE), ek(0.805, "Gore", "upperarm_l", 1.3, RIP), ek(0.82, "Kill", "spine_03", 1.2)],
         body=[pk(0.0), pk(0.225), pk(0.32, (6, 0, -22), (-8, 0, 0)), pk(0.48, (5, 0, -30), (-6, 0, 2)), pk(0.62, (5, 0, -30), (-6, 9, 4)), pk(0.80, (5, 0, -30), (-6, 4, 2))],
         bury=((0.0, 0), (0.20, 0), (0.235, 1), (0.76, 1), (0.81, 0))),
    # 7 air: the fall itself drives the cleave
    kill("GS_Meteor", 2, 1.25, "head", -9.0,
         shift(CLEAVE[1:], -0.17) + shift(CLEAVE[6:], 0.04),
         [pk(0.15, (-4, 0, 5), (5.0, 0, 1.0)), pk(0.30, (14, 0, -10), (-9.0, 0, -1.5)), pk(0.50, (9, 0, -7), (-6.0, 0, -1.0)), pk(0.85, (2, 0, -1), (-1.0, 0, 0))],
         [ek(0.10, "Sound", sound=sfx("Blade_Thrust")), ek(0.265, "Strike", "head", 2.0, HEAVY), ek(0.268, "Burst", "head", 2.4, POP), ek(0.29, "Gore", "upperarm_l", 1.6, RIP), ek(0.295, "Gore", "upperarm_r", 1.6), ek(0.31, "Kill", "spine_03", 1.0, CRACK)],
         body=[pk(0.0), pk(0.262), pk(0.31, (2, 0, -24), (8, 0, 0))], cut=90.0),
]
SINK = [pk(0.90, (6, 0, -8), (8, 0, 0)), pk(1.12, (8, 0, -38), (20, 0, 4))]
TAKEDOWNS = [
    # quiet: through the back, held up by the blade, let down
    kill("GS_TD_Pierce", 1, 1.45, "spine_03", 2.0,
         [bp(0.20, *BACK), bp(0.27, *BACK), bp(0.36, *DEEP), bp(0.66, (56, 5, -13), (0.98, -0.05, 0.10), (0.10, 0.20, -0.96)), bp(0.86, (56, 5, -14), (0.98, -0.05, 0.02), (0.02, -0.25, -0.96)), bp(1.02, (52, 6, -24), (0.92, -0.05, -0.30), (-0.30, -0.25, -0.90)), bp(1.18, (34, 16, -24), (0.94, -0.10, -0.10), (0.0, -0.3, -0.95))],
         [pk(0.22, (-5, 0, 0), (0.5, 1.0, 1.0)), pk(0.37, (12, 0, -1), (-1.0, -0.8, -1.5)), pk(0.70, (10, 0, -1), (-1.0, 0, 0)), pk(1.05, (8, 0, -6), (-8.0, 0, 0))],
         [ek(0.20, "Sound", sound=sfx("Blade_Swing_01")), ek(0.345, "Strike", "spine_03", 1.4, STAB), ek(0.35, "Sound", sound=HIT), ek(0.66, "Strike", "spine_03", 0.5, SLICE), ek(1.08, "Kill", "spine_03")],
         body=[pk(0.0), pk(0.335), pk(0.40, (11, 0, 3), (-8, 0, 2)), pk(0.66, (9, 0, 2), (-4, 4, 2))] + SINK, bury=((0.0, 0), (0.28, 0), (0.34, 1), (1.06, 1), (1.14, 0))),
    # quiet: one level cut, the head drops, the body follows
    kill("GS_TD_Behead", 1, 1.30, "head", -2.0, shift(NECK, 0.08),
         [pk(0.25, (0, 0, 0), (0.5, 2.0, 1.5)), pk(0.36, (5, 0, 0), (-1.0, -2.0, -3.0)), pk(0.80, (3, 0, -3), (-7.0, 0, 0))],
         [ek(0.15, "Sound", sound=sfx("Blade_Swing_03")), ek(0.342, "Strike", "neck_01", 1.3, HIT), ek(0.348, "Gore", "head", 0.35, SLICE), ek(0.95, "Kill", "neck_01")],
         body=[pk(0.0), pk(0.342), pk(0.42, (2, -2, 0), (-3, -5, -4)), pk(0.60, (3, 0, -4), (3, 0, 0)), pk(0.95, (5, 0, -40), (16, 0, 5))]),
]

MOVES = {
    "offset": OFFSET, "rest": REST, "roll": ROLL, "kills": KILLS, "takedowns": TAKEDOWNS,
    # Draw: the dead hilt is swung up from the hip with both hands, the fire runs up the blade, a turn of the wrists shows it.
    "draw": flow(move("KnifeDraw", 0.95,
                 weapon=[bp(0.0, (40, 10, -52), (0.55, -0.70, -0.40), (0.4, 0.6, -0.6)), bp(0.17, (50, 2, -24), (0.60, -0.62, 0.42), (0.6, 0.74, 0.2)), bp(0.33, (54, 4, -15), (0.42, -0.18, 0.88), (0.10, -0.97, -0.20)), bp(0.50, (54, 7, -13), (0.34, 0.02, 0.94), (0.05, -0.99, 0.0)),
                         bp(0.66, (52, 18, -20), (0.48, 0.02, 0.87), (0.45, -0.85, -0.25)), pk(0.95)],
                 camera=[pk(0.0), pk(0.17, (0, 0, 0), (-0.8, 0.5, 0.8)), pk(0.36, (0, 0, 0), (0.9, -0.6, -0.8)), pk(0.52, (0, 0, 0), (0.4, 0.2, 0.2)), pk(0.95)],
                 events=[ek(0.12, "Sound", sound=sfx("Blade_Ignite"))])),
    "light": [
        flow(move("KnifeSlash1", 0.74, weapon=[pk(0.0)] + CUT1 + [pk(0.74)],
             camera=[pk(0.0), pk(0.13, (-1, 0, 0), (0.9, 1.8, 1.8)), pk(0.24, (4, 0, 0), (-1.4, -2.8, -3.4)), pk(0.38, (1, 0, 0), (-0.4, -0.8, -0.8)), pk(0.74)],
             events=[swing(1), ek(0.215, "Strike")]), cut=38.0, blend=0.09),
        flow(move("KnifeSlash2", 0.74, weapon=[pk(0.0)] + CUT2 + [pk(0.74)],
             camera=[pk(0.0), pk(0.13, (-1, 0, 0), (-0.8, -1.8, -1.8)), pk(0.24, (4, 0, 0), (1.2, 2.8, 3.4)), pk(0.38, (1, 0, 0), (0.4, 0.8, 0.8)), pk(0.74)],
             events=[swing(2), ek(0.215, "Strike")]), cut=28.0, blend=0.09),
        flow(move("KnifeSlash3", 0.84, weapon=[pk(0.0)] + CUT3 + [pk(0.84)],
             camera=[pk(0.0), pk(0.17, (-2, 0, 0), (0.4, 3.0, 2.0)), pk(0.285, (6, 0, 0), (-0.8, -4.0, -4.6)), pk(0.44, (1, 0, 0), (-0.2, -1.2, -1.0)), pk(0.84)],
             events=[ek(0.10, "Sound", sound=sfx("Blade_Swing_03")), ek(0.26, "Strike")]), cut=0.0, blend=0.09),
    ],
    "heavy": flow(move("KnifeStab", 1.10, weapon=[pk(0.0)] + CLEAVE + [pk(1.10)],
        camera=[pk(0.0), pk(0.30, (-4, 0, 3), (3.0, 0.4, 1.0)), pk(0.46, (9, 0, -4), (-5.5, 0, -1.5)), pk(0.62, (5, 0, -2), (-3.0, 0, -0.6)), pk(1.10)],
        events=[ek(0.24, "Sound", sound=sfx("Blade_Thrust")), ek(0.435, "Strike", strength=1.6)]), cut=62.0, blend=0.10),
}
