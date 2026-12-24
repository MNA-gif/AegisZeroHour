# Chapter 4 cutscene animations, made key by key with the helpers of setup_heli_ride.py (Body, aim, write). None of these poses is in the project.
#   A_Choke_Hold / A_Choke_Victim   Vural holds Emre up by the throat        A_Kneel_Hold      Kaelen beside him on the floor
#   A_Stand_Smoke                   Vural waits with a cigarette             A_Stand_Back      hands behind the back, looks out of the window
#   A_Throne_Slumped / _Wake        the prisoner on the throne               A_Cable_Pull      Kaelen tears the cables out
#   A_Carry_Walk_K / _L, A_Carry_Stand_K / _L   arm over the shoulder, side by side
# All face +X, origin between the feet (throne: the cushion). builtins.CH4_ANIMS = ("A_Choke_Hold", ...) makes only these. Re-runnable.
import builtins, math, unreal
builtins.HELI_STEPS = ()
_p = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/setup_heli_ride.py"
exec(compile(open(_p, encoding="utf-8").read(), _p, "exec"), globals())
FOLDER = "/Game/Aegis/Characters/Story/Ch4"
LANTERN, VURAL, STERLING = C + "Story/Lantern/SK_Lantern", C + "Bosses/Vural/SK_Boss_Vural", C + "Bosses/Sterling/SK_Boss_Sterling"
sin, TAU = math.sin, 2 * math.pi


def pose(b, hips=(0.0, 0.0, 0.0), turn=(0.0, 0.0, 0.0), spine=(0.0, 0.0, 0.0), feet=None, hands=None, head=(0.0, 0.0, 0.0), grip=0.35):
    """hips = moved from the reference; turn = pelvis yaw, lean, side; spine = lean (+ forward), side (+ right), yaw; head = yaw, pitch (+ up), roll (+ right).
    feet / hands = {"l"/"r": (ankle or wrist, pole of the knee / elbow[, foot: toes down deg | hand: finger direction])}."""
    l = {n: [b.ref[n][0], b.ref[n][1]] for n in b.names}

    def spin(bone, axis, deg):
        c = b.fk(l); l[bone][1] = qmul(qconj(c[b.parent[bone]][1]), qmul(qaxis(axis, deg), c[bone][1]))

    def aim(bone, child, to):
        c = b.fk(l); q = qbetween(sub(c[child][0], c[bone][0]), sub(to, c[bone][0])); l[bone][1] = qmul(qconj(c[b.parent[bone]][1]), qmul(q, c[bone][1]))

    def limb(a, m, e, goal, pole):
        c = b.fk(l); S, E, H = c[a][0], c[m][0], c[e][0]; A, B = length(sub(E, S)), length(sub(H, E)); d = sub(goal, S); D = min(length(d), A + B - 0.05); dn = norm(d)
        x = (A * A - B * B + D * D) / (2 * D); h = math.sqrt(max(A * A - x * x, 0.0)); perp = norm(sub(pole, mul(dn, dot(pole, dn))))
        aim(a, m, add(add(S, mul(dn, x)), mul(perp, h))); aim(m, e, add(S, mul(dn, D)))

    r = b.fk(l)[b.parent["pelvis"]]; l["pelvis"][0] = qrot(qconj(r[1]), sub(add(b.C0["pelvis"][0], hips), r[0]))
    spin("pelvis", UP, turn[0]); spin("pelvis", RIGHT, turn[1]); spin("pelvis", FWD, turn[2])
    for bone in ("spine_01", "spine_03", "spine_05"): spin(bone, RIGHT, spine[0] / 3.0); spin(bone, FWD, spine[1] / 3.0); spin(bone, UP, spine[2] / 3.0)
    for s, side in (("l", -1.0), ("r", 1.0)):
        f = (feet or {}).get(s) or (b.C0["foot_" + s][0], (1.0, side * 0.15, 0.0)); limb("thigh_" + s, "calf_" + s, "foot_" + s, f[0], f[1])
        c = b.fk(l); l["foot_" + s][1] = qmul(qconj(c["calf_" + s][1]), qmul(qaxis(RIGHT, f[2] if len(f) > 2 else 0.0), b.C0["foot_" + s][1]))
    for s, side in (("l", -1.0), ("r", 1.0)):
        spin("clavicle_" + s, FWD, side * 5.0); c = b.fk(l); S = c["upperarm_" + s][0]
        h = (hands or {}).get(s) or (add(S, (3.0, side * 5.0, -27.0)), (-1.0, side * 0.4, 0.0)); limb("upperarm_" + s, "lowerarm_" + s, "hand_" + s, h[0], h[1])
        if len(h) > 2: c = b.fk(l); aim("hand_" + s, "middle_01_" + s, add(c["hand_" + s][0], mul(norm(h[2]), 6.0)))
        for fg in ("index", "middle", "ring", "pinky"):
            for k in ("_01_", "_02_"):
                n = fg + k + s
                if n in b.names: c = b.fk(l); ax = norm(sub(c["pinky_01_" + s][0], c["index_01_" + s][0])); l[n][1] = qmul(qconj(c[b.parent[n]][1]), qmul(qaxis(ax, side * 60.0 * grip), c[n][1]))
    for bone, k in (("neck_01", 0.4), ("head", 0.6)): spin(bone, UP, head[0] * k); spin(bone, RIGHT, -head[1] * k); spin(bone, FWD, head[2] * k)
    return l


def step(b, s, p, stride=12.0, lift=5.0, wide=1.0):
    """Ankle on a walk cycle; p = phase 0..1 (first half on the ground, moving back)."""
    p %= 1.0; x0, y0, z0 = b.C0["foot_" + s][0]
    if p < 0.55: u = p / 0.55; return ((x0 + stride * (1 - 2 * u), y0 * wide, z0), (1.0, 0.0, 0.0), 0.0)
    u = (p - 0.55) / 0.45; return ((x0 - stride + 2 * stride * smooth(u), y0 * wide, z0 + lift * sin(math.pi * u)), (1.0, 0.0, 0.0), 28.0 * (1 - u) - 10 * u)


def make():
    k, e, v, l_, s_ = Body(KAELEN), Body(EMRE), Body(VURAL), Body(LANTERN), Body(STERLING)
    W = lambda t, sec, n=1, o=0.0: sin(TAU * n * t / sec + o)

    def foot(b, s, x, y=1.0, down=0.0): q = b.C0["foot_" + s][0]; return ((q[0] + x, q[1] * y, q[2]), (1.0, (-0.2 if s == "l" else 0.2), 0.0), down)

    A = {}
    A["A_Choke_Hold"] = (v, 4.0, lambda t: pose(v, (0, 0, -3), (0, 0, 0), (-3 + W(t, 4), 0, -14), {"l": foot(v, "l", 7, 1.5), "r": foot(v, "r", -6, 1.5)},
        {"l": ((25.0, -5.0, 87.0 + 0.4 * W(t, 4, 3)), (0.0, -0.5, -1.0), (1.0, 0.1, 0.35)), "r": ((14.0, 9.0, 60.0), (-1.0, 0.7, 0.0), (1.0, -0.4, 0.0))}, (12, 6, 0), 0.8))
    A["A_Choke_Victim"] = (e, 4.0, lambda t: pose(e, (0, 0, 0), (0, 4, 2 * W(t, 4, 2)), (-6, 2 * W(t, 4), 0), {"l": ((-3 + 5 * W(t, 4, 4), -6, 7), (1, 0, 0), 42.0), "r": ((-2 - 6 * W(t, 4, 4, 0.4), 6, 9 + 2 * W(t, 4, 3)), (1, 0, 0), 38.0)},
        {"l": ((7.5, -4.5, 80.5), (0.2, -1.0, -0.6), (0.3, 0.8, 0.5)), "r": ((8.0, 4.0, 79.0 + 0.6 * W(t, 4, 5)), (0.2, 1.0, -0.6), (0.3, -0.8, 0.5))}, (6 * W(t, 4, 2), 24, 4 * W(t, 4, 3)), 0.9))
    A["A_Kneel_Hold"] = (k, 6.0, lambda t: pose(k, (-2, 0, -26.5), (0, 8, 0), (24 + 1.2 * W(t, 6), 0, 0), {"l": ((-20.0, -6.5, 4.0), (1, 0, -0.9), 62.0), "r": ((14.0, 9.5, k.C0["foot_r"][0][2]), (1, 0.2, 0.6), 0.0)},
        {"l": ((21.0, -5.0, 17.0), (-0.4, -1.0, 0.0), (1, 0.4, -0.2)), "r": ((22.0, 8.0, 22.0 + 0.3 * W(t, 6)), (-0.4, 1.0, 0.0), (1, -0.4, -0.3))}, (0, -26 - 1.5 * W(t, 6, 1, 1), 0), 0.4))

    def smoke(t):
        on = bump(t, 1.0, 2.0, 3.2, 4.2)
        return pose(v, (0, 1.5, -1), (0, 0, 2), (-2 + W(t, 8), 0, 0), {"l": foot(v, "l", 3, 1.5), "r": foot(v, "r", -4, 1.5)}, {"r": (lerp((6.0, 14.0, 50.0), (11.5, 3.5, 84.0), on), (-0.4, 1.0, -0.6), lerp((1, 0, -0.6), (-0.2, -0.8, 0.6), on)),
            "l": ((7.0, -7.0, 56.0), (-0.6, -1.0, 0.0), (0.6, 0.9, 0.0))}, (4 * W(t, 8), 3 - 3 * on, -3), 0.7)
    A["A_Stand_Smoke"] = (v, 8.0, smoke)
    A["A_Stand_Back"] = (s_, 8.0, lambda t: pose(s_, (0, 0, -0.5), (0, 0, 0), (-3 + 0.8 * W(t, 8), 0, 0), {"l": foot(s_, "l", 0, 1.1), "r": foot(s_, "r", -1, 1.1)}, {"l": ((-9.0, 1.5, 53.0), (-0.6, -1.0, 0.0), (0, 1, 0.2)), "r": ((-10.5, -1.5, 51.5), (-0.6, 1.0, 0.0), (0, -1, 0.2))},
        (5 * W(t, 8), 3, 0), 0.5))
    A["A_Stand_Arms"] = (s_, 6.0, lambda t: pose(s_, (0, 0, -0.5), (0, 0, 0), (-5 + W(t, 6), 0, 0), {"l": foot(s_, "l", 2, 1.3), "r": foot(s_, "r", -2, 1.3)}, {"l": ((12.0, -27.0 + W(t, 6), 68.0), (0, -0.3, -1.0), (0.8, -0.6, 0.5)), "r": ((12.0, 27.0 - W(t, 6), 68.0), (0, 0.3, -1.0), (0.8, 0.6, 0.5))},
        (0, 10, 0), 0.1))
    rest = {"l": ((9.0, -13.0, 11.0), 1.0, "chest"), "r": ((9.0, 13.0, 11.0), 1.0, "chest")}

    def throne(t, up=0.0, look=0.0): return seated(l_, W(t, 6), lean=9 - 5 * up, chest_yaw=0, head=(look, -40 + 44 * up + 1.5 * W(t, 6, 1, 1), 9 * (1 - up)), knees=(6.5, 6.5), hands={"l": ((13.0, -12.5, -27.0), 1.0, "chest"), "r": ((13.0, 12.5, -27.0), 1.0, "chest")})
    A["A_Throne_Slumped"] = (l_, 6.0, throne)
    A["A_Throne_Wake"] = (l_, 6.0, lambda t: throne(t, smooth((t - 1.6) / 2.2) * 0.75, 0.0))

    def pull(t):
        a = bump(t, 0.0, 0.7, 1.1, 1.35); c = bump(t, 2.0, 2.7, 3.1, 3.35); on = max(a, c); s = 1.0 if t < 1.9 else -1.0
        rh = lerp((13.0, 8.0, 66.0), (25.0, 3.0, 73.0), a) if t < 1.7 else (13.0, 8.0, 66.0); lh = lerp((13.0, -8.0, 66.0), (25.0, -3.0, 73.0), c) if t > 1.7 else (13.0, -8.0, 66.0)
        jerk = bump(t, 1.1, 1.3, 1.4, 1.9) + bump(t, 3.1, 3.3, 3.4, 3.9)
        return pose(k, (0, 0, -3), (0, 0, 0), (12 + 8 * on - 12 * jerk, 0, 10 * s * jerk), {"l": foot(k, "l", 6, 1.3), "r": foot(k, "r", -6, 1.3)}, {"r": (add(rh, (-6 * jerk, 4 * jerk, 6 * jerk)), (-0.3, 1, -0.6), (1, -0.2, 0.1)), "l": (add(lh, (-6 * jerk, -4 * jerk, 6 * jerk)), (-0.3, -1, -0.6), (1, 0.2, 0.1))}, (0, -14, 0), 0.8)
    A["A_Cable_Pull"] = (k, 4.0, pull)

    def walk(t):
        p = t / 1.3; bob = 0.8 * sin(2 * TAU * p + 0.6)
        return pose(k, (0, 0.7 * sin(TAU * p), -2.2 + bob), (4 * sin(TAU * p), 1, 0), (3, 0, -5 * sin(TAU * p)), {q: step(k, q, p + (0.0 if q == "l" else 0.5), 13.0, 5.0) for q in "lr"},
                    {"l": ((2 - 8 * sin(TAU * p), -13, 45), (-1, -0.4, 0)), "r": ((2 + 8 * sin(TAU * p), 13, 45), (-1, 0.4, 0))}, (0, -3, 0), 0.5)
    A["A_Walk_Slow"] = (k, 5.2, walk)

    def carry_k(t, go):
        p = t / 1.4; bob = 0.9 * sin(2 * TAU * p + 0.6) * go; f = {q: step(k, q, p + (0.0 if q == "l" else 0.5), 11.0, 4.5) for q in "lr"} if go else {"l": foot(k, "l", 4, 1.2), "r": foot(k, "r", -4, 1.2)}
        # He goes low and leans forward: the friend's arm lies behind his neck, not in his shoulder armour. Right arm round the friend's back, left hand on his wrist.
        return pose(k, (0, 0.8 * sin(TAU * p) * go, -6.0 + bob), (4 * sin(TAU * p) * go, 4, 0), (13 + 0.6 * W(t, 5.6), -4, 0), f, {"r": ((-7.5, 28.0, 56.0 + bob), (-1.0, 0.5, -0.6), (0.5, 1.0, 0.0)), "l": ((13.0, -10.5, 69.0 + bob), (0.1, -1.0, -0.9), (0.1, 0.4, 0.9))}, (4 * (1 - go), 10 + W(t, 5.6), 0), 0.6)

    def carry_l(t, go, up=0.0):
        p = t / 1.4 + 0.5; bob = 0.9 * sin(2 * TAU * p + 0.6) * go; f = {q: step(l_, q, p + (0.0 if q == "l" else 0.5), 9.0, 2.5) for q in "lr"} if go else {"l": foot(l_, "l", 1, 0.9), "r": foot(l_, "r", -6, 1.1, 18.0)}
        return pose(l_, (0, -1.5, -2.0 + bob), (3 * sin(TAU * p) * go, 4, -5), (11 - 4 * up + 0.8 * W(t, 5.6), -7, 0), f, {"l": ((9.0, -34.5, 77.5 + bob), (-1.0, -0.3, 0.7), (0.9, -0.3, -0.6)), "r": ((5.0 + 2 * sin(TAU * p) * go, 11.0, 44.0), (-1.0, 0.4, 0.0))},
                    (-14 * (1 - up), -26 + 27 * up + 2 * sin(2 * TAU * p) * go, -16 + 12 * up), 0.3)
    A["A_Carry_Walk_K"] = (k, 5.6, lambda t: carry_k(t, 1.0)); A["A_Carry_Walk_L"] = (l_, 5.6, lambda t: carry_l(t, 1.0))
    A["A_Carry_Stand_K"] = (k, 5.6, lambda t: carry_k(t, 0.0)); A["A_Carry_Stand_L"] = (l_, 5.6, lambda t: carry_l(t, 0.0))
    A["A_Carry_Ask_L"] = (l_, 5.6, lambda t: carry_l(t, 0.0, smooth((t - 0.3) / 1.6)))
    A["A_Carry_Face_L"] = (l_, 5.6, lambda t: carry_l(t, 1.0, 0.95))
    only = getattr(builtins, "CH4_ANIMS", None)
    for n, (b, sec, f) in A.items():
        if not only or n in only: write(b, n, sec, f)


make()
