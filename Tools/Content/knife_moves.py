# Knife poses and swings for setup_sidearms.py (pk / hk / ek / move / with_parts / RT come from there). Camera space: X forward, Y right, Z up;
# a weapon key turns the knife about its fist: rot = (pitch, yaw, roll).
MOVES = {
    "offset": (50, 16, -16),
    "rest": ((0.42, -0.42, 0.80), (0.9, 0.2, -0.37)),               # where the blade points, where the knuckles look
    "roll": -52.0,                                                   # the knife turned in the fist, so its flat side is seen
    "left": ((37, -17, -22), (0.6, 0.35, 0.7), (0.35, 0.8, -0.5), 1.9),   # free hand: place, fingers, palm, curl
    # Draw: the knife spins once forward round the finger and slaps into the palm.
    "draw": move("KnifeDraw", 0.55,
                 weapon=[pk(0.0, (-4, 3, -8), (-60, 0, 0)), pk(0.16, (0, -2, 1), (20, -10, 10)), pk(0.30, (2, -3, 2.5), (-14, -16, -14)), pk(0.40, (0, -1, 0.5), (5, -4, 4)), pk(0.55)],
                 camera=[pk(0.0), pk(0.3, (0, 0, 0), (0.2, -0.4, 0.4)), pk(0.55)],
                 events=[ek(0.05, "Sound", sound=unreal.load_asset("/Game/Aegis/Audio/SFX/SFX_Glory_BladeOut"))]),
    "light": [
        # 1: from the right across to the left
        with_parts(move("KnifeSlash1", 0.52,
            weapon=[pk(0.0), pk(0.09, (-3, 9, 5), (6, 38, 22)), pk(0.17, (12, -8, 6), (-8, -28, -52)), pk(0.22, (9, -24, 1), (-12, -62, -72)), pk(0.31, (4, -20, -4), (-8, -50, -52)), pk(0.52)],
            camera=[pk(0.0), pk(0.09, (0, 0, 0), (0.3, 0.8, 0.8)), pk(0.18, (2, 0, 0), (-0.5, -1.5, -1.8)), pk(0.52)],
            events=[ek(0.08, "Sound", sound=W(1)), ek(0.15, "Strike")]), blend=0.07),
        # 2: back from the left to the right, higher
        with_parts(move("KnifeSlash2", 0.50,
            weapon=[pk(0.0), pk(0.09, (2, -24, 6), (4, -58, -66)), pk(0.17, (13, -4, 8), (-4, 6, 10)), pk(0.22, (7, 12, 3), (-10, 42, 48)), pk(0.30, (2, 11, -2), (-8, 34, 36)), pk(0.50)],
            camera=[pk(0.0), pk(0.09, (0, 0, 0), (0.2, -0.9, -0.9)), pk(0.18, (2, 0, 0), (-0.4, 1.5, 1.8)), pk(0.50)],
            events=[ek(0.08, "Sound", sound=W(2)), ek(0.15, "Strike")]), blend=0.07),
        # 3: down from above
        with_parts(move("KnifeSlash3", 0.56,
            weapon=[pk(0.0), pk(0.11, (-5, -4, 15), (42, -8, 4)), pk(0.19, (14, -12, 4), (-42, -12, -14)), pk(0.24, (12, -15, -8), (-72, -14, -20)), pk(0.34, (7, -11, -9), (-58, -10, -14)), pk(0.56)],
            camera=[pk(0.0), pk(0.11, (0, 0, 0), (1.0, 0, 0.4)), pk(0.20, (2.5, 0, -0.5), (-2.0, -0.3, -0.6)), pk(0.56)],
            events=[ek(0.10, "Sound", sound=W(3)), ek(0.17, "Strike")]), blend=0.07),
    ],
    # Heavy: pulled back to the hip, then the whole arm drives the point through the middle.
    "heavy": with_parts(move("KnifeStab", 0.85,
        weapon=[pk(0.0), pk(0.20, (-13, 4, 1), (-38, 14, 10)), pk(0.27, (-13, 4, 1), (-40, 14, 10)), pk(0.34, (7, -11, 7), (-50, 16, 14)), pk(0.44, (6.5, -10.5, 6), (-52, 18, 32)),
                pk(0.55, (6, -5, 0), (-34, 10, 14)), pk(0.85)],
        camera=[pk(0.0), pk(0.22, (-1, 0, 0), (0.6, 0.8, 0.8)), pk(0.34, (8, 0, -0.4), (-1.4, -1.0, -1.4)), pk(0.46, (6, 0, 0), (-0.9, -0.6, -0.9)), pk(0.85)],
        events=[ek(0.26, "Sound", sound=W(4)), ek(0.33, "Strike", strength=1.6)]), blend=0.08),
}
