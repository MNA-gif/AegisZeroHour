# GDD §21.8 · body language of the bosses: keyed poses for UAegisLocomotionAnim (hands from the chest, body axes: x ahead, y right, z up, cm, for a
# body of 1.8 m). Used by setup_boss_moves.py. A move that belongs to FAegisBossAttack::BodyMove is written with the blow at 1.0 of 1.6 seconds.
import unreal

UP, DN, FW, IN_L, IN_R = (0, 0, 1), (0, 0, -1), (1, 0, 0), (0, 1, 0), (0, -1, 0)


GRIP = [1.0]   # clips of a body that already holds something: less curl on top


def _v(a): return unreal.Vector(float(a[0]), float(a[1]), float(a[2]))


def k(t, L=None, R=None, torso=(0, 0, 0), head=(0, 0), drop=0.0, kneel=0.0, fl=(0, 0, 0), fr=(0, 0, 0), gun=(0, 0, 0), turn=(0, 0, 0)):
    """L / R = (space, place[, fingers[, palm[, curl]]]); space: C chest, F floor, T the player; None = as in the clip"""
    q = unreal.AegisBodyKey(); S = q.set_editor_property; SPACE = dict(C="CHEST", F="FLOOR", T="TARGET")
    for h, a, names, palm in (("L", L, ("space", "hand", "fingers", "palm", "curl"), IN_L), ("R", R, ("right_space", "right_hand", "right_fingers", "right_palm", "right_curl"), IN_R)):
        a = a or ("", (0, 0, 0)); a = tuple(a) + (None, None, None)[len(a) - 2:]
        S(names[0], getattr(unreal.AegisBodySpace, SPACE.get(a[0], "WEAPON"))); S(names[1], _v(a[1])); S(names[2], _v(a[2] or FW)); S(names[3], _v(a[3] or palm)); S(names[4], 1 + ((1.4 if a[4] is None else float(a[4])) - 1) * (GRIP[0] if a[4] is None or a[4] > 1 else 1))
    for n, v in (("time", t), ("torso", _v(torso)), ("head", unreal.Vector2D(*map(float, head))), ("drop", float(drop)), ("kneel", float(kneel)), ("left_foot", _v(fl)), ("right_foot", _v(fr)), ("gun", _v(gun)),
                 ("gun_turn", unreal.Rotator(pitch=turn[0], yaw=turn[1], roll=turn[2]))): S(n, v)
    return q


def move(keys, a=.1, b=.25, loop=None):
    m = unreal.AegisBodyMove(); m.set_editor_property("keys", keys); m.set_editor_property("blend_in", a); m.set_editor_property("blend_out", b)
    if loop: m.set_editor_property("loop_start", loop[0]); m.set_editor_property("loop_end", loop[1])
    return m


C = lambda *a: ("C",) + a
F = lambda *a: ("F",) + a


def hurt():
    return move([k(0), k(.12, C((20, -34, 26), UP, FW, .3), C((14, 38, 20), UP, FW, .3), torso=(-22, -12, 0), head=(-14, -8), fr=(-26, 0, 0)), k(.42, C((16, -10, 4), (.4, .6, .7), (-1, 0, 0), .6), C((8, 32, -26), (.4, 0, -1), IN_R, .6), torso=(26, 14, 8), head=(24, 12), drop=16, fr=(-26, 0, 0)),
                 k(1.0, C((15, -9, 2), (.4, .6, .7), (-1, 0, 0), .8), C((6, 30, -30), (.3, 0, -1), IN_R, .7), torso=(32, 8, -6), head=(26, 0), drop=22, fr=(-26, 0, 0)), k(1.5)], .06, .3)


def melee(right=False, out=70):
    """the plain blow of a boss who has something in the other hand: a step in, the forearm through the target. 1.0 of 1.6 = blow"""
    def side(t, near, far, **kw): return k(t, *((far, near) if right else (near, far)), **kw)
    s = 1 if right else -1; y = lambda v: v * s; I = IN_R if right else IN_L
    G = {} if right else dict(gun=(-6, 6, -12), turn=(-28, 8, 0)); rest = C((14, y(-34), -12), (.6, 0, .8), IN_L if right else IN_R, 1.4) if right else None
    return move([k(0), side(.55, C((-26, y(46), 12), (-.3, y(.5), .8), FW, 1.7), rest, torso=(-10, y(40), 0), head=(0, y(-26)), drop=12, fr=(-24, 8, 0), fl=(8, -6, 0), **G), side(.88, C((-32, y(44), 18), (-.4, y(.5), .8), FW, 1.7), rest, torso=(-14, y(46), 0), head=(0, y(-30)), drop=14, fr=(-26, 8, 0), fl=(14, -6, 0), **G),
        side(1.0, C((out - 8, y(10), 10), (.8, y(-.6), .1), I, 1.7), rest, torso=(24, y(-20), 0), head=(-12, y(14)), drop=20, fr=(-30, 8, 0), fl=(38, -4, 0), **G), side(1.12, C((44, y(-34), -4), (.3, y(-1), -.1), I, 1.7), rest, torso=(30, y(-42), 0), head=(-12, y(28)), drop=22, fr=(-30, 8, 0), fl=(38, -4, 0), **G),
        side(1.28, C((38, y(-34), -10), (.3, y(-1), -.2), I, 1.6), rest, torso=(28, y(-40), 0), head=(-10, y(26)), drop=22, fr=(-30, 8, 0), fl=(38, -4, 0), **G), k(1.6)], .1, .3)


def frost():
    GRIP[0] = 1.0; out = {"Hurt": hurt(), "Melee": melee()}; flat = .25
    # the cold is drawn in with both arms, lifted over the head, thrown down in front of him: the wall runs from there
    out["Wave"] = move([k(0), k(.36, C((-6, -50, -34), (.3, -.5, -1), IN_L, .5), C((-6, 50, -34), (.3, .5, -1), IN_R, .5), torso=(16, 0, 0), head=(-6, 0), drop=16, fr=(-18, 6, 0)), k(.80, C((2, -30, 52), (-.2, .2, 1), FW, .3), C((2, 30, 52), (-.2, -.2, 1), FW, .3), torso=(-20, 0, 0), head=(-10, 0), drop=2, fr=(-24, 8, 0)),
        k(.92, C((-4, -28, 55), (-.4, .2, 1), FW, .5), C((-4, 28, 55), (-.4, -.2, 1), FW, .5), torso=(-24, 0, 0), head=(-12, 0), fr=(-24, 8, 0)), k(1.03, F((78, -20, 26), (1, .1, -.5), DN, flat), F((78, 20, 26), (1, -.1, -.5), DN, flat), torso=(44, 0, 0), head=(-24, 0), drop=30, fl=(34, -4, 0), fr=(-30, 8, 0)),
        k(1.42, F((78, -22, 22), (1, .1, -.5), DN, flat), F((78, 22, 22), (1, -.1, -.5), DN, flat), torso=(46, 0, 0), head=(-26, 0), drop=32, fl=(34, -4, 0), fr=(-30, 8, 0)), k(1.85)], .12, .3)
    # one knee, the fist into the ice
    P = ((.55, 0, -1), (-.8, -.5, -.3), 1.6)
    out["Spikes"] = move([k(0), k(.24, C((24, -30, -6), FW, IN_L, .8), C((-22, 34, 40), (.1, .1, 1), FW, 1.6), torso=(-14, 26, 0), head=(6, -14), fl=(26, 0, 0)), k(.40, C((10, -46, -8), (.2, -.8, -.3), DN, .5), F((56, 12, 13), *P), torso=(46, -12, 0), head=(-26, 0), kneel=1.0),
        k(1.25, C((10, -46, -10), (.2, -.8, -.3), DN, .5), F((56, 12, 11), *P), torso=(48, -12, 0), head=(-34, 0), kneel=1.0), k(1.85)], .08, .3)
    out["Slam"] = move([k(0), k(.55, C((-2, -24, 54), (-.3, .2, 1), FW, 1.6), C((-2, 24, 54), (-.3, -.2, 1), FW, 1.6), torso=(-22, 0, 0), head=(-10, 0)), k(.9, C((-6, -22, 56), (-.4, .2, 1), FW, 1.6), C((-6, 22, 56), (-.4, -.2, 1), FW, 1.6), torso=(-25, 0, 0)),
        k(1.0, F((62, -14, 16), (.5, 0, -1), IN_L, 1.6), F((62, 14, 16), (.5, 0, -1), IN_R, 1.6), torso=(52, 0, 0), head=(-26, 0), drop=34, fl=(20, -8, 0), fr=(-20, 10, 0)), k(1.3, F((62, -14, 15), (.5, 0, -1), IN_L, 1.6), F((62, 14, 15), (.5, 0, -1), IN_R, 1.6), torso=(53, 0, 0), head=(-26, 0), drop=35, fl=(20, -8, 0), fr=(-20, 10, 0)), k(1.6)], .1, .3)
    return out


def malik():
    GRIP[0] = 1.0; out = {"Hurt": hurt(), "Melee": melee()}; G = dict(gun=(-8, 6, -14), turn=(-34, 8, 0))
    # two turns of the hand over the head (up there!), then down: let it go
    ring = lambda t, a: k(t, C((12 + 13 * unreal.MathLibrary.deg_cos(a), -24 + 13 * unreal.MathLibrary.deg_sin(a), 62), (.1, .1, 1), FW, .35), torso=(-6, 6, 0), head=(-20, 0), **G)
    out["Signal"] = move([k(0)] + [ring(.26 + .085 * i, 60 * i) for i in range(9)] + [k(1.06, C((60, -14, -2), (1, .1, -.2), DN, .2), torso=(15, 12, 0), head=(4, 0), fl=(14, 0, 0), **G), k(1.35)], .1, .25)
    # the chain comes up from behind, round over the head, faster and faster; then the whole back goes into the throw. 1.5 of 2.25 = release
    turns = []; t, a = .30, 180.0
    while t < 1.24:
        q = (t - .3) / .94; r = 17 + 5 * q; turns.append(k(t, C((2 + r * unreal.MathLibrary.deg_cos(a), -10 + r * unreal.MathLibrary.deg_sin(a), 58), (.2 * unreal.MathLibrary.deg_cos(a), .2 * unreal.MathLibrary.deg_sin(a), 1), FW, 1.6),
                                                         torso=(-6 - 5 * unreal.MathLibrary.deg_cos(a), 6 * unreal.MathLibrary.deg_sin(a), 5 * unreal.MathLibrary.deg_sin(a)), head=(-4, 0), drop=8, fr=(-20, 8, 0), fl=(10, -6, 0), **G)); t += .10; a += 60 + 40 * q
    # the hook: arm far back (windup .8), thrown, then hauled in over the hip
    B = dict(gun=(-8, 6, -14), turn=(-34, 8, 0)); far = dict(fl=(30, -4, 0), fr=(-24, 8, 0))
    out["Hook"] = move([k(0), k(.42, C((-30, -46, 6), (-.7, -.4, .3), DN, 1.5), torso=(-6, -34, 0), head=(0, 22), drop=12, fr=(-24, 8, 0), **B), k(.72, C((-36, -42, 16), (-.8, -.3, .4), DN, 1.6), torso=(-10, -40, 0), head=(0, 26), drop=14, fr=(-24, 8, 0), **B),
        k(.86, C((68, -6, 12), (1, .15, .05), DN, .3), torso=(20, 28, 0), head=(-8, -14), drop=16, **B, **far), k(1.7, C((64, -8, 8), (1, .1, 0), DN, 1.2), torso=(16, 22, 0), head=(-8, -10), drop=16, **B, **far), k(2.0)], .1, .25)
    out["Pull"] = move([k(0, C((64, -6, 8), (1, .1, 0), DN, 1.8), torso=(14, 22, 0), drop=16, **B, **far), k(.14, C((4, -42, -20), (.8, .1, .2), DN, 1.8), torso=(-16, -26, 0), head=(4, 16), drop=20, **B, **far), k(.34, C((52, -10, 4), (1, .1, .1), DN, 1.5), torso=(8, 14, 0), drop=16, **B, **far),
        k(.50, C((2, -44, -18), (.8, .1, .2), DN, 1.8), torso=(-18, -30, 0), head=(4, 18), drop=20, **B, **far), k(.95, C((-2, -44, -16), (.8, .1, .2), DN, 1.8), torso=(-18, -30, 0), head=(4, 18), drop=20, **B, **far), k(1.2)], .05, .25)
    out["Swing"] = move([k(0, C((-14, -40, -44), (-.2, -.2, -1), IN_L, 1.6), torso=(18, -26, 0), drop=14)] + turns + [k(1.34, C((-26, -34, 46), (-.6, -.3, .8), FW, 1.6), torso=(-18, -34, 0), drop=6, fr=(-24, 8, 0), fl=(26, 0, 0), **G),
        k(1.5, C((64, -2, 24), (1, .2, .1), DN, .3), torso=(26, 32, 0), head=(-10, -16), drop=16, fr=(-24, 8, 0), fl=(34, 0, 0), **G), k(1.75, C((44, 14, -22), (.8, .4, -.6), DN, .4), torso=(32, 38, 0), head=(-14, -18), drop=16, fr=(-24, 8, 0), fl=(34, 0, 0), **G), k(2.25)], .15, .3)
    return out


def kastor():
    GRIP[0] = .15; out = twin(); out["Melee"] = melee(True, 74); H = (FW, IN_R, 1.8)
    # a fist round a haft: the tool leaves on the thumb's side. haft((x, y, z) of the tool, palm) -> fingers. Left hand 25 cm behind the right one.
    def two(sp, at, tool, gap=-25):
        n = sum(a * a for a in tool) ** .5; d = [a / n for a in tool]; f = (d[2], 0, -d[0]); return (sp, tuple(at[i] + d[i] * gap for i in range(3)), f, IN_L, 1.7), (sp, at, f, IN_R, 1.8)
    ov, ov2 = two("C", (-6, 8, 52), (-.55, .1, .8)), two("C", (-14, 8, 54), (-.95, .1, .3)); hit, rest = two("F", (54, 6, 48), (1, 0, -.58)), two("F", (54, 6, 45), (1, 0, -.58)); wide = dict(fl=(34, -6, 0), fr=(-26, 8, 0))
    out["Slam"] = move([k(0), k(.5, *ov, torso=(-18, 8, 0), head=(-8, -6), fr=(-22, 8, 0)), k(.88, *ov2, torso=(-25, 10, 0), head=(-6, -6), fr=(-22, 8, 0)), k(1.0, *hit, torso=(46, -4, 0), head=(-24, 0), drop=34, **wide), k(1.3, *rest, torso=(48, -4, 0), head=(-26, 0), drop=36, **wide), k(1.6)], .1, .3)
    # over the shoulder, he leans into the run; swept across at the end
    S = C((8, 36, 16), (.45, 0, .9), IN_R, 1.8)
    out["Rush"] = move([k(0), k(.45, C((40, -20, 2), (.8, .3, .4), FW, .6), S, torso=(18, 24, 0), head=(-8, -16), drop=20, fl=(24, 0, 0), fr=(-28, 8, 0)), k(1.0, C((40, -22, 4), (.8, .3, .4), FW, .6), S, torso=(28, 28, 0), head=(-12, -18), drop=22, fl=(28, 0, 0), fr=(-32, 8, 0)),
        k(1.25, C((-10, -44, -20), (-.3, -.4, -1), IN_L, 1.2), C((56, -2, -8), (0, 0, -1), (-.5, -.85, 0), 1.8), torso=(26, -34, 0), head=(-10, 18)), k(1.6)], .1, .3)
    return out


def twin():
    """both of them: the bond, and what the survivor does"""
    out = {"Hurt": hurt()}; hold = dict(torso=(10, 14, 0), head=(-4, -6), drop=15, fl=(12, -8, 0), fr=(-14, 10, 0)); L = lambda x, z: C((x, -10, z), (.35, .05, 1), FW, .15)
    out["Tether"] = move([k(0), k(.28, C((14, -34, 40), (0, 0, 1), FW, .4), C((-12, 38, -22), (0, .3, -1), IN_R, 1.8), torso=(-12, -14, 0), head=(-8, 6)), k(.62, L(58, -8), C((-18, 38, -20), (-.2, .3, -1), IN_R, 1.8), **hold)] +
        [k(.62 + .7 * i, L(58 + (i % 2) * 3, -8 + (i % 3) * 2.5), C((-18, 38, -20 + (i % 2) * 3), (-.2, .3, -1), IN_R, 1.8), **hold) for i in range(1, 10)] + [k(7.6)], .15, .3)
    out["Take"] = move([k(0), k(.42, C((50, -18, 14), (.8, 0, .7), FW, .1), C((-8, 40, -26), (0, .3, -1), IN_R, 1.8), torso=(6, 14, 0), head=(2, -6), drop=10, fr=(-18, 6, 0)), k(1.02, C((56, -18, 18), (.8, 0, .7), FW, .1), C((-8, 40, -26), (0, .3, -1), IN_R, 1.8), torso=(9, 16, 0), drop=12, fr=(-18, 6, 0)),
        k(1.12, C((24, -34, 6), (.4, -.2, 1), IN_L, 1.8), C((6, 42, 0), (.4, .2, 1), IN_R, 1.8), torso=(-14, -10, 0), head=(-10, 0), drop=16), k(1.45, C((6, -46, 40), (.1, -.3, 1), IN_L, 1.8), C((6, 46, 40), (.1, .3, 1), IN_R, 1.8), torso=(-22, 0, 0), head=(-22, 0), drop=4, fl=(6, -8, 0), fr=(-6, 8, 0)), k(1.9)], .1, .3)
    return out


def polluks():
    GRIP[0] = 1.0; out = twin(); out["Melee"] = melee(); A = C((52, 10, 8), (1, -.05, .05), IN_R, 1.7)
    out["Mortar"] = move([k(0), k(.4, C((14, -34, -34), (.4, -.2, -1), IN_L, .8), C((18, 32, -28), (.4, .2, -1), IN_R, 1.8), torso=(24, 0, 0), head=(-18, 0), drop=26, fl=(16, -10, 0), fr=(-16, 10, 0)), k(1.0, C((12, -36, -36), (.4, -.2, -1), IN_L, .8), C((16, 34, -30), (.4, .2, -1), IN_R, 1.8), torso=(28, 0, 0), head=(-24, 0), drop=30, fl=(16, -10, 0), fr=(-16, 10, 0)),
        k(1.1, C((18, -32, -24), (.4, -.2, -1), IN_L, .8), C((22, 30, -20), (.4, .2, -1), IN_R, 1.8), torso=(12, 0, 0), head=(-14, 0), drop=14, fl=(16, -10, 0), fr=(-16, 10, 0)), k(1.6)], .12, .3)
    out["Shoot"] = move([k(0), k(.5, C((34, -6, 0), (.8, .6, .1), (0, .6, -.8), .9), A, torso=(4, -18, 0), head=(0, 10), drop=8, fl=(14, 0, 0), fr=(-16, 8, 0)), k(1.0, C((34, -6, 0), (.8, .6, .1), (0, .6, -.8), .9), A, torso=(4, -18, 0), head=(0, 10), drop=8, fl=(14, 0, 0), fr=(-16, 8, 0)),
        k(1.08, C((28, -6, 2), (.8, .6, .1), (0, .6, -.8), .9), C((42, 10, 14), (1, -.05, .25), IN_R, 1.7), torso=(-4, -14, 0), head=(0, 10), drop=8, fl=(14, 0, 0), fr=(-16, 8, 0)), k(1.4, C((34, -6, 0), (.8, .6, .1), (0, .6, -.8), .9), A, torso=(4, -18, 0), head=(0, 10), drop=8, fl=(14, 0, 0), fr=(-16, 8, 0)), k(1.6)], .12, .3)
    return out


def vural():
    GRIP[0] = .15; out = {"Hurt": hurt()};  N = lambda x, y, z, f=(1, -.3, .1): C((x, y, z), f, (0, -.3, -1), 1.8)
    low = dict(torso=(26, 8, 0), head=(-18, -4), drop=26, fl=(24, -10, 0), fr=(-22, 12, 0))
    out["Vanish"] = move([k(0), k(.22, C((24, 12, 20), (.1, .9, .4), (-1, 0, 0), .5), N(26, -10, 14, (.1, -1, .2)), torso=(12, 0, 0), head=(14, 0), drop=16), k(.42, C((-10, -52, -14), (-.3, -.9, -.2), DN, .4), N(-10, 52, -14, (-.2, 1, -.2)), torso=(20, 0, 0), head=(-10, 0), drop=30), k(.8)], .06, .2)
    s = lambda t, d: k(t, C((36, -22 + d, -2), (.8, .3, .5), DN, .5), N(20 + d, 30, -10), **dict(low, torso=(26 + d * .4, 8 + d, d * .6)))
    out["Stalk"] = move([k(0)] + [s(.35 + .6 * i, (-2.5, 2.5)[i % 2]) for i in range(9)] + [k(5.6)], .15, .2)
    out["Stab"] = move([k(0, C((30, -20, 4), (.8, .3, .4), DN, .5), N(-14, 34, 6), **low), k(.40, C((38, -14, 10), (.8, .4, .4), DN, .4), N(-30, 32, 24, (.8, -.1, -.3)), torso=(8, 34, 0), head=(-2, -22), drop=18, fl=(18, -6, 0), fr=(-22, 12, 0)), k(.52, C((36, -16, 10), (.8, .4, .4), DN, .4), N(-32, 32, 26, (.8, -.1, -.4)), torso=(4, 38, 0), head=(-2, -24), drop=18, fl=(18, -6, 0), fr=(-22, 12, 0)),
        k(.59, C((-14, -40, -8), (-.4, -.6, -.6), IN_L, 1.2), N(68, 0, -2, (1, -.05, -.1)), torso=(30, -34, 0), head=(-14, 20), drop=26, fl=(46, -4, 0), fr=(-34, 12, 0)), k(.75, C((-14, -40, -10), (-.4, -.6, -.6), IN_L, 1.2), N(66, -8, -8, (1, -.3, -.2)), torso=(32, -38, 0), head=(-14, 22), drop=27, fl=(46, -4, 0), fr=(-34, 12, 0)), k(1.0)], .08, .2)
    out["Leap"] = move([k(0), k(.30, C((-22, -40, -34), (-.5, -.2, -.8), IN_L, .8), N(-22, 40, -34, (-.4, .2, -.8)), torso=(42, 0, 0), head=(-26, 0), drop=44), k(.42, C((8, -26, 62), (0, 0, 1), FW, .4), N(6, 26, 64, (0, 0, 1)), torso=(-10, 0, 0), head=(-24, 0), fl=(-6, 0, 0), fr=(-34, 0, 14)), k(.6, C((8, -26, 62), (0, 0, 1), FW, .4), N(6, 26, 64, (0, 0, 1)), torso=(-8, 0, 0), fr=(-34, 0, 14))], .06, .1)
    D = ((0, -.2, -1), (.9, -.2, 0), 1.9)
    out["Dive"] = move([k(0, C((20, 6, 56), (.1, .2, 1), IN_L, 1.8), C((16, 12, 60), *D), torso=(-10, 0, 0), head=(24, 0), fl=(18, 0, 26), fr=(-26, 0, 20)), k(.15, C((20, 6, 54), (.1, .2, 1), IN_L, 1.8), C((16, 12, 58), *D), torso=(-4, 0, 0), head=(26, 0), fl=(18, 0, 26), fr=(-26, 0, 20)),
        k(.20, F((44, -10, 34), (.4, .4, -1), IN_L, 1.8), F((46, 8, 40), *D), torso=(52, 0, 0), head=(-24, 0), kneel=1), k(1.15, F((44, -10, 32), (.4, .4, -1), IN_L, 1.8), F((46, 8, 38), *D), torso=(54, 0, 0), head=(-30, 0), kneel=1), k(1.66)], .02, .3)
    # two cuts of the knife: in from outside, back across
    out["Melee"] = move([k(0), k(.5, C((38, -14, 12), (.8, .4, .4), DN, .4), N(-18, 48, 26, (-.2, .6, .7)), torso=(2, 40, 0), head=(-2, -26), drop=18, fl=(18, -6, 0), fr=(-22, 12, 0)), k(.88, C((38, -14, 12), (.8, .4, .4), DN, .4), N(-24, 48, 30, (-.3, .6, .7)), torso=(-2, 44, 0), head=(-2, -28), drop=18, fl=(18, -6, 0), fr=(-22, 12, 0)),
        k(1.0, C((-8, -40, -4), (-.3, -.6, -.4), IN_L, 1.2), N(64, 4, 2, (1, -.4, -.1)), torso=(28, -18, 0), head=(-12, 10), drop=26, fl=(42, -4, 0), fr=(-32, 12, 0)), k(1.1, C((-12, -42, -8), (-.4, -.6, -.6), IN_L, 1.2), N(38, -38, -12, (.3, -1, -.2)), torso=(32, -44, 0), head=(-14, 26), drop=28, fl=(42, -4, 0), fr=(-32, 12, 0)),
        k(1.3, C((-10, -44, 0), (-.4, -.6, -.2), IN_L, 1.0), N(58, 34, 14, (.7, .7, .2)), torso=(18, 22, 0), head=(-8, -14), drop=22, fl=(42, -4, 0), fr=(-32, 12, 0)), k(1.6)], .08, .28)
    return out
