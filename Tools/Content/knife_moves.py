# Poses and swings of the plasma blade for setup_sidearms.py (pk / ek / move / with_parts / axes / RT / TF come from there). Camera space: X forward, Y right, Z up.
# A key of the blade is written as bk(time, place of the fist from the rest place, where the blade points, where the burning edge looks): in every slash
# the edge looks where the blade goes.
OFFSET = (50, 16, -16)
ROLL = 10.0                                                          # the blade turned in the fist
REST = ((0.46, -0.28, 0.84), (0.72, -0.62, -0.30))                   # where the blade points, where the knuckles look
VIEW = TF(V(0, 0, 0), RT(0, ROLL, 0), V(1, 1, 1)).multiply(TF(V(0, 0, 0), axes(*REST), V(1, 1, 1)))


def bk(t, loc, blade, edge):
    q = VIEW.inverse().multiply(TF(V(0, 0, 0), axes(blade, edge), V(1, 1, 1))).rotation.rotator()
    return pk(t, loc, (q.pitch, q.yaw, q.roll))


MOVES = {
    "offset": OFFSET, "rest": REST, "roll": ROLL,
    "left": ((37, -17, -22), (0.6, 0.35, 0.7), (0.35, 0.8, -0.5), 1.9),   # free hand: place, fingers, palm, curl
    # Draw: the dead blade comes up from the hip, then it ignites with a jerk of the wrist.
    "draw": move("KnifeDraw", 0.62,
                 weapon=[pk(0.0, (-4, 3, -10), (-55, 0, 0)), pk(0.15, (0, -2, 0), (14, -8, 8)), pk(0.24, (2, -4, 1.5), (-6, -16, -12)), pk(0.33, (3, -5, 3), (-16, -20, -16)), pk(0.45, (0.5, -1.5, 0.8), (3, -4, 2)), pk(0.62)],
                 camera=[pk(0.0), pk(0.24, (0, 0, 0), (-0.2, 0.2, 0.2)), pk(0.34, (0, 0, 0), (0.4, -0.5, 0.5)), pk(0.62)],
                 events=[ek(0.10, "Sound", sound=sfx("Blade_Ignite"))]),
    "light": [
        # 1: from the upper right across to the lower left
        with_parts(move("KnifeSlash1", 0.54,
            weapon=[pk(0.0), bk(0.09, (-3, 9, 9), (0.18, 0.42, 0.89), (0.55, -0.80, 0.25)), bk(0.135, (7, 3, 10), (0.72, 0.10, 0.69), (0.25, -0.92, -0.30)), bk(0.17, (13, -8, 5), (0.86, -0.50, 0.10), (-0.10, -0.62, -0.78)),
                    bk(0.21, (9, -16, 0), (0.45, -0.86, -0.24), (-0.50, -0.30, -0.80)), bk(0.29, (5, -15, -4), (0.30, -0.92, -0.25), (-0.45, -0.20, -0.87)), pk(0.54)],
            camera=[pk(0.0), pk(0.09, (0, 0, 0), (0.4, 0.9, 0.9)), pk(0.18, (2, 0, 0), (-0.7, -1.7, -2.0)), pk(0.54)],
            events=[ek(0.05, "Sound", sound=sfx("Blade_Swing_01")), ek(0.15, "Strike")]), blend=0.07),
        # 2: back hand, from the lower left up to the right
        with_parts(move("KnifeSlash2", 0.52,
            weapon=[pk(0.0), bk(0.09, (3, -22, -2), (0.30, -0.93, 0.05), (0.62, 0.20, 0.75)), bk(0.135, (12, -13, 3), (0.80, -0.58, 0.16), (0.42, 0.60, 0.68)), bk(0.17, (13, -1, 7), (0.88, 0.12, 0.45), (-0.10, 0.93, 0.35)),
                    bk(0.21, (6, 9, 9), (0.48, 0.62, 0.62), (-0.55, 0.78, 0.0)), bk(0.29, (2, 9, 6), (0.30, 0.55, 0.78), (-0.35, 0.80, 0.0)), pk(0.52)],
            camera=[pk(0.0), pk(0.09, (0, 0, 0), (-0.4, -1.0, -1.0)), pk(0.18, (2, 0, 0), (0.7, 1.7, 2.0)), pk(0.52)],
            events=[ek(0.05, "Sound", sound=sfx("Blade_Swing_02")), ek(0.15, "Strike")]), blend=0.07),
        # 3: straight down from above
        with_parts(move("KnifeSlash3", 0.58,
            weapon=[pk(0.0), bk(0.11, (-5, -5, 17), (-0.15, -0.02, 0.99), (0.98, -0.10, 0.15)), bk(0.155, (10, -9, 15), (0.66, -0.10, 0.74), (0.72, -0.12, -0.66)), bk(0.19, (15, -12, 3), (0.94, -0.18, -0.10), (-0.10, -0.16, -0.98)),
                    bk(0.235, (11, -13, -7), (0.70, -0.28, -0.66), (-0.66, -0.10, -0.74)), bk(0.33, (6, -11, -8), (0.62, -0.34, -0.70), (-0.70, -0.10, -0.70)), pk(0.58)],
            camera=[pk(0.0), pk(0.11, (0, 0, 0), (1.2, 0, 0.4)), pk(0.20, (2.5, 0, -0.5), (-2.4, -0.3, -0.6)), pk(0.58)],
            events=[ek(0.07, "Sound", sound=sfx("Blade_Swing_03")), ek(0.17, "Strike")]), blend=0.07),
    ],
    # Heavy: drawn back to the shoulder, then the whole arm drives the point to the crosshair and twists it.
    "heavy": with_parts(move("KnifeStab", 0.85,
        weapon=[pk(0.0), bk(0.19, (-14, 7, 6), (0.93, -0.12, 0.34), (0.30, -0.25, -0.92)), bk(0.27, (-15, 7, 6), (0.93, -0.12, 0.34), (0.30, -0.25, -0.92)), bk(0.33, (9, -3, 3), (0.95, -0.24, 0.20), (0.18, -0.10, -0.97)),
                bk(0.42, (8, -3.5, 3), (0.95, -0.24, 0.20), (0.18, -0.75, -0.62)), bk(0.54, (1, -1, 1), (0.80, -0.26, 0.54), (0.50, -0.60, -0.55)), pk(0.85)],
        camera=[pk(0.0), pk(0.22, (-1, 0, 0), (0.7, 0.9, 0.9)), pk(0.33, (9, 0, -0.4), (-1.6, -1.1, -1.5)), pk(0.45, (6, 0, 0), (-0.9, -0.6, -0.9)), pk(0.85)],
        events=[ek(0.19, "Sound", sound=sfx("Blade_Thrust")), ek(0.32, "Strike", strength=1.6)]), blend=0.08),
}
