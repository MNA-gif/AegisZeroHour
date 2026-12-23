# GDD §21.12 The executions behind the main menu (AAegisMenuShowcase, DA_MenuShow): poses made key by key with the helpers of
# setup_ch4_anims.py. Killer and victim are authored in one space (the killer's: x to the camera, y to his right, units of the 100-unit bodies),
# so his hands always meet the body they hold.
#   Alone   the suit with the Breacher          Crush   he presses a head between his hands until it bursts
#   Tear    boot on the ribs, the arm comes off  Blade   lifted by the throat, the wrist blade goes in twice
#   Trophy  the head is pulled off and held up
# Editor, PIE stopped. builtins.menu_steps = ("Alone", "Crush", "Tear", "Blade", "Trophy", "data"): two clips per call fit into the 30 s of VibeUE.
import builtins, unreal
builtins.CH4_ANIMS = ("none",)
_q = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/setup_ch4_anims.py"
exec(compile(open(_q, encoding="utf-8").read(), _q, "exec"), globals())
FOLDER = "/Game/Aegis/Characters/Story/Menu"
FEDAI = C + "Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai"
CHAIN = C + "Enemies/Ch1_Cartel/ChainFedai/SK_Ch1_ChainFedai"
LOOKOUT = C + "Enemies/Ch1_Cartel/Lookout/SK_Ch1_Lookout"
W = lambda t, sec, o=0.0: math.sin(TAU * t / sec + o)


def key(t, *k):
    """Value of a curve at t; k = (time, value) ... value a number or a tuple; eased between the keys."""
    if t <= k[0][0]: return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if t <= b:
            u = smooth((t - a) / max(b - a, 1e-4)); return lerp(x, y, u) if isinstance(x, tuple) and len(x) == 3 else x + (y - x) * u
    return k[-1][1]


def palms(b, l, want):
    """Turns forearm and hand about the forearm until the palm looks along want[side] (body space)."""
    for s, to in want.items():
        c = b.fk(l); ax = norm(sub(c["middle_01_" + s][0], c["hand_" + s][0])); q = qmul(c["hand_" + s][1], qconj(b.C0["hand_" + s][1])); p = qrot(q, (0.0, 0.0, -1.0))
        flat = lambda v: norm(sub(v, mul(ax, dot(v, ax)))); a, z = flat(p), flat(to)
        deg = math.degrees(math.atan2(dot(cross(a, z), ax), dot(a, z)))
        fa = norm(sub(c["hand_" + s][0], c["lowerarm_" + s][0])); par = b.parent["lowerarm_" + s]
        goal = qmul(qaxis(ax, deg), c["hand_" + s][1])                              # exact: the forearm takes half of the twist, the wrist the rest
        l["lowerarm_" + s][1] = qmul(qconj(c[par][1]), qmul(qaxis(fa, deg * 0.5), c["lowerarm_" + s][1]))
        c = b.fk(l); l["hand_" + s][1] = qmul(qconj(c[b.parent["hand_" + s]][1]), goal)
    return l


class Stage:
    """The victim's place in the killer's space."""
    def __init__(self, at, yaw): self.at, self.yaw = at, yaw
    def out(self, p): return add(qrot(qaxis(UP, self.yaw), p), self.at)            # victim space -> killer space
    def into(self, p): return qrot(qaxis(UP, -self.yaw), sub(p, self.at))
    def dir_in(self, d): return qrot(qaxis(UP, -self.yaw), d)


def foot(b, s, x=0.0, y=1.0, down=0.0, z=0.0):
    q = b.C0["foot_" + s][0]; return ((q[0] + x, q[1] * y, q[2] + z), (1.0, (-0.25 if s == "l" else 0.25), 0.0), down)


def knee(b, s, x=-17.0, y=0.8, spread=0.25):
    """Kneeling: shin on the ground behind the knee."""
    q = b.C0["foot_" + s][0]; return ((q[0] + x, q[1] * y, 4.5), (1.0, (-spread if s == "l" else spread), -0.8), 62.0)


K, V = Body(KAELEN), Body(FEDAI)
CLIPS = {}


# ------------------------------------------------------------------ alone: weight on one leg, the shotgun low in the right hand
def alone(t):
    b = 0.5 * W(t, 6.0)
    l = pose(K, (0.0, 1.2, -2.2 + 0.15 * W(t, 6.0)), (-7, 0, 1.5), (3 + b, -2, 6), {"l": foot(K, "l", 5, 1.35), "r": foot(K, "r", -5, 1.25)},
             {"r": ((6.0, 18.0, 50.0 + 0.3 * b), (-1.0, 0.5, 0.0), (0.75, 0.05, -0.65)), "l": ((5.0, -18.5, 50.5 + 0.3 * b), (-0.9, -0.7, 0.0), (0.35, 0.25, -0.9))}, (7 * W(t, 12.0), -4 + 0.8 * W(t, 6.0, 1.0), 0), 0.95)
    return palms(K, l, {"r": (0.0, -1.0, 0.0), "l": (0.0, 1.0, 0.0)})
CLIPS["Alone"] = [(K, "A_Menu_Alone_K", 12.0, alone)]


# ------------------------------------------------------------------ crush
ST_CRUSH = Stage((17.0, 5.0, 0.0), 0.0)
HIT = 3.3

def crush_v(t):
    dead = smooth((t - HIT) / 0.35); fall = smooth((t - 4.3) / 1.0) ** 1.6; fight = (1 - dead); lift = key(t, (0, 0.0), (1.6, 1.5), (HIT, 4.0), (HIT + 0.3, 0.0))
    shake = fight * (0.6 + 0.8 * smooth(t / HIT))
    hips = (key(t, (4.3, 0.0), (5.3, 13.0)), 0.7 * shake * W(t, 0.31), -30.0 + lift - 21.0 * fall)
    # the hands claw at his wrists, then they drop
    hands = {}
    for s, y in (("l", -1.0), ("r", 1.0)):
        claw = (2.0 + 0.9 * W(t, 0.27, y), y * 9.5, 63.0 + lift + 0.8 * W(t, 0.23, y)); hang = (6.0 + 26 * fall, y * (15.0 + 5 * fall), 24.0 - 19 * fall)
        hands[s] = (lerp(claw, hang, dead), (0.3, y, -0.5 + 0.5 * fall), lerp((-0.6, -y * 0.5, 0.8), (0.5, 0, -0.8 + 0.8 * fall), dead))
    l = pose(V, hips, (0, 6 + 72 * fall, 2 * shake * W(t, 0.37)), (key(t, (0, -4.0), (HIT - 0.4, -13.0), (HIT, -16.0), (HIT + 0.5, 14.0), (5.3, 6.0)), 3 * shake * W(t, 0.41), 0),
             {"l": knee(V, "l"), "r": knee(V, "r")}, hands, (0, key(t, (0, 4.0), (HIT, 16.0)), 0), 0.25 + 0.7 * fight)
    return l

def head_at(st, t, vic): c = V.fk(vic(t)); return st.out(add(c["head"][0], qrot(qmul(c["head"][1], qconj(V.C0["head"][1])), (1.0, 0.0, 5.5))))

def crush_k(t):
    h = head_at(ST_CRUSH, min(t, HIT), crush_v); near = key(t, (0, 9.4), (0.5, 8.6), (HIT - 0.5, 7.4), (HIT - 0.06, 6.6), (HIT + 0.05, 2.6), (HIT + 0.9, 3.6), (5.2, 15.0)); q = smooth(t / HIT) * (1 - smooth((t - HIT) / 0.2))
    back = smooth((t - HIT - 0.9) / 1.4); tremble = 0.28 * q * W(t, 0.11)
    hands, want = {}, {}
    for s, y in (("l", -1.0), ("r", 1.0)):
        p = add(h, (-3.5, y * near + tremble, -1.0)); rest = (10.0, y * 17.0, 53.0 + 0.4 * W(t, 5.0))
        hands[s] = (lerp(p, rest, back), (-0.35 - 0.3 * back, y, -0.25), lerp((0.75, -y * 0.12, 0.35), (0.55, -y * 0.2, -0.75), back)); want[s] = lerp((0, -y, 0), (0.3, -y * 0.8, 0.4), back)
    l = pose(K, (key(t, (0, -1.0), (HIT, 1.5), (5.4, -1.0)), 0, key(t, (0, -5.0), (HIT, -8.0), (5.4, -2.5))), (0, 2, 0), (key(t, (0, 14.0), (HIT - 0.1, 24.0), (HIT + 0.15, 19.0), (5.4, 1.0)) + 0.8 * W(t, 5.0), 0, 0),
             {"l": foot(K, "l", 4, 1.55), "r": foot(K, "r", -6, 1.5)}, hands, (key(t, (0, 5.0), (HIT, 0.0), (5.0, -3.0), (6.4, -10.0)), key(t, (0, -20.0), (HIT, -26.0), (4.6, -22.0), (6.0, 2.0)), 0), key(t, (0, 0.35), (HIT, 0.55), (HIT + 0.05, 0.95), (4.4, 0.95), (5.4, 0.55)))
    return palms(K, l, want)
CLIPS["Crush"] = [(V, "A_Menu_Crush_V", 6.6, crush_v), (K, "A_Menu_Crush_K", 8.0, crush_k)]


# ------------------------------------------------------------------ tear: boot on the ribs, his wrist in both hands
ST_TEAR = Stage((15.0, 33.0, 0.0), -62.0)
RIP = 3.1

def wrist_t(t):                       # where the wrist is (killer space): the pull
    return key(t, (0, (12.0, 8.0, 63.0)), (1.0, (10.0, 5.5, 64.5)), (1.5, (10.5, 6.5, 64.0)), (RIP - 0.15, (8.5, 2.5, 67.0)), (RIP + 0.18, (4.0, -11.0, 74.0)), (RIP + 0.9, (8.0, -13.0, 70.0)), (5.6, (15.0, -21.0, 90.0)))

def tear_v(t):
    off = smooth((t - RIP) / 0.25); fall = smooth((t - RIP - 0.05) / 0.9); j = (1 - off) * W(t, 0.29)
    w = ST_TEAR.into(wrist_t(min(t, RIP)))
    hips = (key(t, (0, 0.0), (RIP, 2.0), (RIP + 0.9, -14.0)), 0.6 * j, -28.0 - 22.0 * fall)
    l = pose(V, hips, (6 * j, -4 - 68 * fall, key(t, (0, 4.0), (RIP, 9.0), (RIP + 0.9, 4.0))), (key(t, (0, 5.0), (RIP, 11.0), (RIP + 0.9, -4.0)), key(t, (0, 8.0), (RIP, 15.0), (RIP + 0.8, 0.0)), 8),
             {"l": knee(V, "l"), "r": knee(V, "r", -12.0, 1.2)}, {"r": (w, (0.0, 1.0, 0.6), sub(ST_TEAR.into(add(wrist_t(min(t, RIP)), (-2.0, -6.0, 1.0))), w)),
              "l": (key(t, (0, (17.0, 2.0, 46.0)), (RIP, (18.0, 3.0, 48.0)), (RIP + 0.7, (2.0, 10.0, 26.0)), (6.0, (3.0, 9.0, 20.0))), (0.2, -1.0, -0.2), (0.4, 0.8, 0.4))}, (8 * j, key(t, (0, 14.0), (RIP, 30.0), (RIP + 0.8, 10.0)), 8 * j), 0.6)
    return l

def tear_k(t):
    c = V.fk(tear_v(min(t, RIP))); real = ST_TEAR.out(c["hand_r"][0]); el = ST_TEAR.out(c["lowerarm_r"][0])      # his fists close where the wrist really is
    grab = add(lerp(real, el, 0.12), (0, 0, 1.0)); w = lerp(grab, wrist_t(t), smooth((t - RIP - 0.02) / 0.5)) if t > RIP else grab
    chest = ST_TEAR.out(add(c["spine_04"][0], qrot(qmul(c["spine_04"][1], qconj(V.C0["spine_04"][1])), (9.0, 2.0, -4.0))))
    boot = smooth((t - RIP - 0.15) / 0.55); q = smooth(t / RIP) * (1 - smooth((t - RIP) / 0.15)); up = smooth((t - 4.4) / 1.2)
    r = foot(K, "r", 2, 1.5); fr = (lerp(chest, r[0], boot), (0.6, 1.0, 0.6), key(t, (0, -52.0), (RIP, -48.0), (RIP + 0.7, 0.0)))
    lh = add(w, (-1.5, -3.5, 1.5)); rh = lerp(add(w, (1.5, 4.0, -1.5)), (9.0, 17.0, 52.0), smooth((t - RIP - 0.35) / 0.9))
    l = pose(K, (key(t, (0, -2.0), (RIP, -4.0), (RIP + 0.2, -7.0), (4.6, 0.0)), key(t, (0, -4.0), (RIP, -7.0), (RIP + 0.25, -9.0), (4.6, 0.0)), key(t, (0, -4.0), (RIP, -7.0), (RIP + 0.3, -8.0), (4.8, -2.5))),
             (key(t, (0, 26.0), (RIP, 30.0), (4.8, 4.0)), key(t, (0, -4.0), (RIP, -12.0), (RIP + 0.3, -8.0), (4.8, 0.0)), 0), (key(t, (0, 8.0), (RIP - 0.1, 2.0), (RIP + 0.2, -6.0), (4.8, -2.0)), key(t, (0, -3.0), (RIP, -10.0), (4.8, 3.0)), key(t, (0, 14.0), (RIP, 6.0), (RIP + 0.3, -20.0), (4.8, -4.0)) + 0.5 * q * W(t, 0.13)),
             {"l": foot(K, "l", -5, 1.5), "r": fr}, {"l": (lh, (-0.4, -1.0, 0.1), lerp((0.45, 0.8, -0.1), (0.3, 0.5, -0.8), up)), "r": (rh, (-0.5, 0.8, -0.7), lerp((0.5, -0.75, 0.2), (0.6, 0.0, -0.75), smooth((t - RIP - 0.35) / 0.9)))},
             (key(t, (0, 18.0), (RIP, 22.0), (4.9, -14.0), (6.2, -8.0)), key(t, (0, -16.0), (RIP, -12.0), (4.9, 16.0), (6.2, 2.0)) + 0.7 * W(t, 5.0), 0), 0.95)
    return palms(K, l, {"l": lerp((0.0, -0.12, -1.0), (0.4, -0.85, -0.38), up), "r": (0.3, 0.3, 0.9) if t < RIP + 0.3 else (0.0, -1.0, 0.0)})
CLIPS["Tear"] = [(V, "A_Menu_Tear_V", 6.6, tear_v), (K, "A_Menu_Tear_K", 8.0, tear_k)]


# ------------------------------------------------------------------ blade: held up by the throat, the blade goes in twice (the whole stage is turned: profile)
ST_BLADE = Stage((27.0, 0.0, 0.0), 180.0)
IN1, IN2, LIMP = 1.7, 3.3, 4.2

def blade_v(t):
    lift = key(t, (0, 3.5), (1.0, 5.0), (IN1, 6.0), (IN2, 6.0), (IN2 + 0.2, 9.5), (8.0, 8.0)); alive = 1 - smooth((t - LIMP) / 1.6); hit = bump(t, IN1, IN1 + 0.08, IN1 + 0.15, IN1 + 0.7) + bump(t, IN2, IN2 + 0.08, IN2 + 0.2, IN2 + 1.0)
    kick = lambda o, a: a * alive * W(t, 0.62, o) + 2.0 * (1 - alive) * W(t, 3.1, o)
    fl, fr = V.C0["foot_l"][0], V.C0["foot_r"][0]
    feet = {"l": ((-9 + kick(0, 8) + 9 * hit, fl[1] * 0.8, lift + 5 + abs(kick(0.5, 4))), (1, -0.1, 0), 38.0), "r": ((-8 + kick(3.0, 8) + 9 * hit, fr[1] * 0.8, lift + 6 + abs(kick(2.2, 4))), (1, 0.1, 0), 42.0)}
    hands = {}
    for s, y in (("l", -1.0), ("r", 1.0)):
        grab = (13.0, y * 4.5 + 0.5 * W(t, 0.3, y), 77.0 + lift); hang = (2.0, y * 13.0 + W(t, 3.1), 44.0 + lift)
        hands[s] = (lerp(grab, hang, 1 - alive), (0.2, y, -0.5), lerp((0.4, -y * 0.8, 0.4), (0.1, 0, -1), 1 - alive))
    return pose(V, (-3.5 * hit, 0, lift), (0, key(t, (0, 4.0), (IN1, 2.0), (IN2 + 0.2, -8.0), (8.0, -3.0)) + W(t, 3.1) * (1 - alive), 3 * alive * W(t, 0.9)), (key(t, (0, -8.0), (IN1, -8.0), (IN1 + 0.1, 14.0), (IN1 + 0.9, -4.0), (IN2, -6.0), (IN2 + 0.12, 18.0), (6.0, 9.0)), 0, 0),
                feet, hands, (4 * alive * W(t, 0.8), key(t, (0, 22.0), (IN1, 26.0), (IN1 + 0.15, 10.0), (LIMP, 18.0), (LIMP + 1.4, -22.0)), key(t, (LIMP, 0.0), (LIMP + 1.4, -16.0))), key(t, (0, 0.8), (LIMP, 0.7), (LIMP + 1.0, 0.25)))

def blade_k(t):
    c = V.fk(blade_v(t)); neck = ST_BLADE.out(add(c["neck_01"][0], (0, 0, 1.5))); belly = ST_BLADE.out(add(c["spine_01"][0], (3.0, 0.0, 2.0)))
    rh = add(neck, (-8.0, 1.0, -2.5)); inn = max(bump(t, IN1 - 0.16, IN1, IN1 + 0.3, IN1 + 0.75), smooth((t - IN2 + 0.16) / 0.16)); wind = bump(t, IN1 - 0.8, IN1 - 0.25, IN1 - 0.16, IN1) + bump(t, IN2 - 0.8, IN2 - 0.25, IN2 - 0.16, IN2)
    deep = add(belly, (-12.5, -1.5, -4.0 + key(t, (IN2, 0.0), (IN2 + 1.0, 5.0)))); lh = lerp(lerp((3.0, -17.0, 50.0), (-9.0, -18.0, 49.0), min(1, wind)), deep, inn); look = smooth((t - LIMP - 0.9) / 1.5)
    l = pose(K, (key(t, (0, 0.0), (IN1, 2.0), (IN2, 2.0), (IN2 + 0.2, 4.0), (7.0, 1.0)), 0, -3.5), (-10 * wind + 8 * inn, 0, 0), (3 + 6 * inn - 4 * wind, 0, -10 * wind + 12 * inn - 10 * look + 0.6 * W(t, 4.0)),
             {"r": foot(K, "r", 9, 1.3), "l": foot(K, "l", -9, 1.4)}, {"r": (rh, (-0.2, 1.0, -0.5), (0.8, -0.1, 0.55)), "l": (lh, (-0.9, -0.7, -0.2), lerp((0.8, 0.0, 0.1), (1.0, 0.05, 0.3), inn))},
             (-58 * look, key(t, (0, 12.0), (LIMP + 1.0, 10.0), (6.6, -4.0)) + 0.6 * W(t, 4.0), 0), 0.95)
    return palms(K, l, {"r": (0.6, -0.8, 0.0), "l": (0.0, 0.0, -1.0)})
CLIPS["Blade"] = [(V, "A_Menu_Blade_V", 8.0, blade_v), (K, "A_Menu_Blade_K", 8.0, blade_k)]


# ------------------------------------------------------------------ trophy: one hand on the shoulder, the other pulls the head off
ST_TROPHY = Stage((15.0, 7.0, 0.0), 8.0)
OFF = 3.0

def trophy_v(t):
    dead = smooth((t - OFF) / 0.3); fall = smooth((t - 4.9) / 1.0) ** 1.5; up = key(t, (0, 0.0), (1.2, 2.0), (OFF, 6.5), (OFF + 0.2, 0.0)); j = (1 - dead) * W(t, 0.3)
    hands = {}
    for s, y in (("l", -1.0), ("r", 1.0)):
        claw = (4.0 + 0.8 * W(t, 0.26, y), y * 7.5, 68.0 + up); hang = (4.0 + 6 * fall, y * (14.5 + 9 * fall), 24.0 - 18 * fall)
        hands[s] = (lerp(claw, hang, dead), (0.3, y, -0.4), lerp((-0.5, -y * 0.5, 0.8), (0.3, 0, -0.9 + 0.9 * fall), dead))
    return pose(V, (0, 0.6 * j - 12 * fall, -30.0 + up - 20 * fall), (0, 2, -78 * fall + 2 * j), (key(t, (0, -3.0), (OFF, -10.0), (OFF + 0.4, 9.0)), 3 * j, 0), {"l": knee(V, "l"), "r": knee(V, "r")}, hands, (12 * j, key(t, (0, 10.0), (OFF, 28.0)), 0), 0.3 + 0.6 * (1 - dead))

def trophy_k(t):
    s0 = min(t, OFF); c = V.fk(trophy_v(s0)); hd = ST_TROPHY.out(add(c["head"][0], qrot(qmul(c["head"][1], qconj(V.C0["head"][1])), (0.0, 0.0, 12.0)))); sh = ST_TROPHY.out(add(V.fk(trophy_v(min(t, 4.0)))["upperarm_l"][0], (0.0, 1.0, 4.5)))
    free = smooth((t - 3.9) / 1.0); q = smooth(t / OFF) * (1 - smooth((t - OFF) / 0.12))
    top = add(hd, (-4.0, 0.5, 3.5)); rh = key(t, (OFF, top), (OFF + 0.16, (6.0, 12.0, 88.0)), (OFF + 0.8, (7.0, 14.0, 84.0)), (4.9, (14.0, 22.0, 98.0)), (8.0, (14.0, 22.0, 97.0))) if t > OFF else top
    rh = add(rh, (0.25 * q * W(t, 0.12), 0, 0)); lh = lerp(add(sh, (-3.5, 0.0, 0.0)), (8.0, -18.0, 52.0), free)
    l = pose(K, (key(t, (0, 0.0), (OFF, -1.5), (4.9, 0.0)), 0, key(t, (0, -7.0), (OFF - 0.1, -4.0), (OFF + 0.2, -2.0), (4.9, -2.5))), (key(t, (0, -4.0), (4.9, 6.0)), 0, 0), (key(t, (0, 17.0), (OFF - 0.1, 8.0), (OFF + 0.2, -7.0), (4.9, -4.0)) + 0.6 * W(t, 5.0), key(t, (0, 0.0), (4.9, -5.0)), key(t, (0, -6.0), (OFF, 0.0), (OFF + 0.2, 12.0), (4.9, 10.0))),
             {"l": foot(K, "l", 4, 1.5), "r": foot(K, "r", -6, 1.5)}, {"r": (rh, (-0.6, 1.0, -0.3), lerp((0.85, 0.0, -0.5), (0.68, 0.0, -0.73), free)), "l": (lh, (-0.4, -1.0, 0.1), lerp((0.6, 0.0, -0.75), (0.4, 0.2, -0.85), free))},
             (key(t, (0, 4.0), (OFF, 2.0), (4.8, 24.0), (6.4, 22.0), (7.4, 0.0)), key(t, (0, -22.0), (OFF, -14.0), (4.8, 20.0), (6.4, 18.0), (7.4, -2.0)), 0), 0.85)
    return palms(K, l, {"r": lerp((-0.5, 0.0, -0.85), (-0.73, 0.0, -0.68), free), "l": (0.4, 0.3, -0.8) if free < 0.5 else (0.0, 1.0, 0.0)})
CLIPS["Trophy"] = [(V, "A_Menu_Trophy_V", 7.0, trophy_v), (K, "A_Menu_Trophy_K", 8.0, trophy_k)]


# ------------------------------------------------------------------ data
def data():
    CUE, KIND, EXE = unreal.AegisMenuCueData, unreal.AegisMenuCue, unreal.AegisMenuExecution
    A = "/Game/Aegis/Audio/SFX/"; L = unreal.load_asset; g = lambda n: L("%sSFX_GloryHeavy_%s" % (A, n)); GIB = C + "Enemies/Ch1_Cartel/%s/Gibs/SM_Ch1_%s_Gib_%s"

    def cue(t, kind, bone="", d=(0, 0, 1), s=1.0, sec=2.0, sound=None, piece=None, hold="", grip=""):
        c = CUE()
        for k, v in dict(time=t, kind=kind, bone=bone, dir=unreal.Vector(*d), strength=s, seconds=sec, sound=sound, piece=piece, hold_bone=hold, grip_bone=grip).items(): c.set_editor_property(k, v)
        return c

    def exe(name, mesh=None, st=None, cues=(), sec=9.0, prop=None, yaw=0.0):
        e = EXE(); v = dict(name=name, yaw=yaw, killer_anim=L("%s/A_Menu_%s_K" % (FOLDER, name)), cues=list(cues), seconds=sec)
        if mesh: v.update(victim_mesh=L(mesh), victim_anim=L("%s/A_Menu_%s_V" % (FOLDER, name)), victim_at=unreal.Transform(unreal.Vector(*st.at), unreal.Rotator(roll=0, pitch=0, yaw=st.yaw), unreal.Vector(1, 1, 1)))
        if prop: v.update(prop=L(prop[0]), prop_bone=prop[1], prop_at=prop[2])
        for k, x in v.items(): e.set_editor_property(k, x)
        return e

    T = lambda p, r, s: unreal.Transform(unreal.Vector(*p), unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]), unreal.Vector(s, s, s))
    # The grip of the shotgun lies in the fist: barrel (+Y) along the fingers (-Y of the hand), its top on the thumb's side (-X).
    rot = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(0, 0, -1), unreal.Vector(-1, 0, 0)); g0 = unreal.MathLibrary.greater_greater_vector_rotator(unreal.Vector(0, -11.0, -7.0), rot)
    gun = unreal.Transform(unreal.Vector(0.0 - g0.x * 0.55, -5.0 - g0.y * 0.55, -1.8 - g0.z * 0.55), rot, unreal.Vector(0.55, 0.55, 0.55))
    path = "/Game/Aegis/Data/DA_MenuShow"
    d = L(path) if EAL.does_asset_exist(path) else None
    if not d:
        f = unreal.DataAssetFactory(); f.set_editor_property("data_asset_class", unreal.AegisMenuShowData); d = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_MenuShow", "/Game/Aegis/Data", None, f)
    P, B, S, N, H, SH, SV = KIND.POOL, KIND.BLOOD, KIND.STREAM, KIND.SOUND, KIND.HEAD_BURST, KIND.SHAKE, KIND.SEVER
    crush = [cue(0.9, N, sound=g("Strain")), cue(2.0, B, "head", (0.6, -0.8, 0.2), 0.25, sound=g("BoneSnap")), cue(2.2, S, "head", (0.8, 0.3, 0.1), 0.35, 1.1), cue(2.75, B, "head", (0.7, 0.8, 0.3), 0.4, sound=g("BoneSnap")),
             cue(HIT, H, "head", (0.9, 0.1, 0.45), 2.4, 2.6, sound=g("Crush")), cue(HIT, SH, s=1.0), cue(HIT + 0.02, N, sound=L(A + "SFX_Glory_HeadPop")), cue(5.25, P, "neck_01", s=1.0), cue(5.2, SH, s=0.35)]
    tear = [cue(0.7, N, sound=g("Strain")), cue(1.6, B, "upperarm_r", (0.4, -0.4, 0.4), 0.3, sound=g("BoneSnap")), cue(1.8, S, "upperarm_r", (0.6, -0.3, 0.2), 0.4, 1.3), cue(RIP - 0.05, SV, "upperarm_r", (0.5, -0.8, 0.3), 2.0, 5.0, sound=g("Tear"), piece=L(GIB % ("Fedai", "Fedai", "ArmR")), hold="hand_l", grip="hand_r"),
            cue(RIP, SH, s=0.9), cue(RIP + 0.7, SH, s=0.3), cue(RIP + 0.9, P, "spine_03", s=1.1)]
    blade = [cue(0.5, N, sound=g("Strain")), cue(IN1, B, "spine_02", (1.0, 0.0, 0.1), 1.6, sound=L(A + "SFX_Glory_Stab")), cue(IN1, SH, s=0.6), cue(IN1 + 0.35, B, "spine_02", (-0.7, -0.4, 0.1), 0.9, sound=L(A + "SFX_Glory_Rip")), cue(IN1 + 0.3, S, "spine_02", (0.1, -0.2, -0.6), 0.5, 2.0),
             cue(IN2, B, "spine_03", (1.0, 0.0, 0.35), 2.6, sound=g("BladeRip")), cue(IN2, SH, s=0.85), cue(IN2 + 0.1, S, "spine_02", (0.2, -0.1, -0.8), 0.9, 4.5), cue(IN2 + 0.4, B, "head", (-0.7, -0.5, 0.0), 0.6), cue(5.0, P, "", s=0.9)]
    trophy = [cue(0.7, N, sound=g("Strain")), cue(1.7, B, "neck_01", (0.8, -0.3, 0.2), 0.35, sound=g("BoneSnap")), cue(1.9, S, "neck_01", (0.9, 0.2, 0.0), 0.5, 1.1), cue(2.6, N, sound=g("BoneSnap")), cue(OFF - 0.03, SV, "head", (0.6, 0.2, 0.9), 2.2, 5.0, sound=g("Tear"), piece=L(GIB % ("Lookout", "Lookout", "Head")), hold="hand_r"),
              cue(OFF, SH, s=1.0), cue(5.8, P, "neck_01", s=1.0), cue(5.8, SH, s=0.3)]
    d.set_editor_property("alone", exe("Alone", sec=99.0, prop=("/Game/Aegis/Weapons/Breacher/SM_Breacher_World", "hand_r", gun)))
    d.set_editor_property("executions", [exe("Crush", FEDAI, ST_CRUSH, crush), exe("Tear", FEDAI, ST_TEAR, tear), exe("Blade", FEDAI, ST_BLADE, blade, yaw=98.0, prop=("/Game/Aegis/Meshes/Props/SM_WristBlade", "hand_l", T((0, 4.0, 1.6), (0, 0, -90), 0.62))), exe("Trophy", LOOKOUT, ST_TROPHY, trophy)])
    d.set_editor_property("gore", L("/Game/Aegis/Data/DA_Gore"))
    d.set_editor_property("thunder_sound", L("/Game/Aegis/Audio/UI/SFX_Menu_Thunder")); d.set_editor_property("lamp_fail_sound", L("/Game/Aegis/Audio/UI/SFX_Menu_LampFail"))
    print("DATA", EAL.save_loaded_asset(d, False))


for n in getattr(builtins, "menu_steps", ("data",)):
    if n == "data": data()
    else:
        for b, name, sec, f in CLIPS[n]: write(b, name, sec, f)
