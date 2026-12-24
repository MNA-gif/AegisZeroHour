"""GDD §21.4 (Karahan 23.12.2026) - reload and inspect moves of the five weapons, one of its own for each. exec() from setup_weapons.py (step "moves").
Weapon keys: (time, (forward, right, up) cm, (pitch up, yaw right, roll clockwise) deg). Hand keys: (time, spot, offset in model axes (left, barrel, up), turn, curl);
spot = "" the grip, "Magazine", a hand spot of SPOTS, "Away" = under the screen."""
SND = "/Game/Audio/Sounds/Weapons/"
S_ = lambda n: unreal.load_asset(n if n.startswith("/") else SND + n)
EN = "/Game/Aegis/Audio/SFX/EnergyWeapons/SFX_"          # setup_energy_weapon_sound.py
OUT, IN, BOLT, MECH, SGIN, SGMECH, CLOTH = "Rifle/Weapons_Rifle_ClipOut_01", "Rifle/Weapons_Rifle_ClipIn_01", "Rifle/Weapons_Rifle_Bolt_01", "Rifle/Weapons_Rifle_Mech_0%d", "Shotgun/Weapons_Shotgun_ClipIn_01", "Shotgun/Weapons_Shotgun_Mech_0%d", None


def move(dur, weapon, left=(), slide=(), heat=(), cam=(), sounds=(), mag=(0, 0, 0), flow=True):
    m = unreal.AegisFPMove(); s = m.set_editor_property; s("duration", dur); s("flow", flow); s("magazine_times", V(*mag))
    def pose(L):
        o = []
        for k in L:
            p = unreal.AegisFPPoseKey(); p.set_editor_property("time", k[0]); p.set_editor_property("location", V(*k[1])); p.set_editor_property("rotation", Rt(pitch=k[2][0], yaw=k[2][1], roll=k[2][2])); o.append(p)
        return o
    s("weapon", pose(weapon)); s("camera", pose(cam) or pose([(0, (0, 0, 0), (0, 0, 0)), (dur, (0, 0, 0), (0, 0, 0))])); H = []
    for k in left:
        h = unreal.AegisFPHandKey(); t, spot = k[:2]; off = k[2] if len(k) > 2 else (0, 0, 0); rot = k[3] if len(k) > 3 else (0, 0, 0)
        h.set_editor_property("time", t); h.set_editor_property("curl", k[4] if len(k) > 4 else (1.0 if spot == "" else 1.3))
        if spot == "Away": h.set_editor_property("space", unreal.AegisFPSpace.GRIP); h.set_editor_property("bone", "Magazine"); off = (off[0] - 14, off[1] - 6, off[2] - 34)
        elif spot == "": h.set_editor_property("space", unreal.AegisFPSpace.GRIP)
        else: h.set_editor_property("space", unreal.AegisFPSpace.WEAPON); h.set_editor_property("bone", spot)
        h.set_editor_property("location", V(*off)); h.set_editor_property("rotation", Rt(pitch=rot[0], yaw=rot[1], roll=rot[2])); H.append(h)
    s("left_hand", H)
    def scal(L):
        o = []
        for t, v in L: k = unreal.AegisFPScalarKey(); k.set_editor_property("time", t); k.set_editor_property("value", float(v)); o.append(k)
        return o
    s("slide", scal(slide)); s("heat", scal(heat)); E = []
    for t, n in sounds: e = unreal.AegisFPEventKey(); e.set_editor_property("time", t); e.set_editor_property("event", unreal.AegisFPEvent.SOUND); e.set_editor_property("sound", S_(n)); assert S_(n), n; E.append(e)
    s("events", E)
    return m


O3 = (0, 0, 0)
# hand spots: the point of the model the fingers close around (left, barrel, up) and the turn of the hand from the support grip / magazine hold (pitch, yaw, roll)
SPOTS = {
    "Wraith": {"Magazine": ((0, 1.6, -12.0), O3), "Bolt": ((4.6, 5.6, 6.2), (-20, 0, -60))},
    "Breacher": {"Magazine": ((0, 3.0, -2.2), O3), "Port": ((0, 3.0, -2.2), O3)},
    "Kodiak": {"Magazine": ((0, 4.0, -11.0), O3), "Release": ((3.6, -1.5, 3.6), (0, 0, 10))},
    "Vektor": {"Magazine": ((0, 2.6, -10.5), O3)},
    "ARC9": {"Magazine": ((0, 1.8, -9.5), O3)},
}
MAG_ROT = unreal.Quat(-0.241892, -0.908665, 0.317903, 0.121464).rotator()
HOOK = ML.less_less_vector_rotator(V(-8.8, 4.0, -.4), L_ROT)      # the hollow of the closed hand, seen from the hand bone


def spot(n, target, turn):
    rot = ML.compose_rotators(MAG_ROT if n in ("Magazine", "Port") else L_ROT, Rt(pitch=turn[0], yaw=turn[1], roll=turn[2]))
    return T(V(*target) - ML.greater_greater_vector_rotator(HOOK, rot), rot, V(1, 1, 1))


def reloads():
    R = {}
    R["Wraith"] = move(2.0, [(0, O3, O3), (.22, (-3, -3, 2.5), (9, 7, 27)), (.33, (-3, -3, 3.3), (12, 7, 23)), (.55, (-3, -3, 2.3), (9, 8, 29)), (1.02, (-3, -3, 2.6), (10, 8, 28)), (1.15, (-3, -3, 4.2), (14, 7, 25)), (1.28, (-3, -3, 2.6), (8, 6, 24)),
                             (1.46, (-4, -4, 3.2), (6, 10, 34)), (1.60, (-5.6, -4, 3.4), (8, 11, 35)), (1.70, (-3.0, -4, 2.8), (3, 9, 30)), (1.86, (-1, -1, .8), (1, 2, 8)), (2.0, O3, O3)],
                       [(0, ""), (.20, "Magazine", (0, 0, -1)), (.33, "Magazine", (0, -.5, -5)), (.52, "Away"), (.80, "Away"), (1.0, "Magazine", (.5, -1.5, -7)), (1.13, "Magazine"), (1.24, "Magazine", (1, 0, -1.5)), (1.45, "Bolt", (0, 1, .5)), (1.50, "Bolt"), (1.60, "Bolt", (0, -5.5, 0)), (1.68, "Bolt", (3, -8, 1.5), O3, .5), (1.98, "")],
                       slide=[(0, 0), (1.50, 0), (1.60, 1), (1.65, 1), (1.68, 0)], sounds=[(.30, OUT), (1.10, IN), (1.52, BOLT)], mag=(.31, .82, 1.13),
                       cam=[(0, O3, O3), (.33, O3, (-.4, 0, .5)), (1.13, O3, (.9, 0, -.5)), (1.3, O3, O3), (1.62, O3, (-.5, .3, .4)), (2.0, O3, O3)])
    push = lambda t: [(t, "Port", (3.5, -4.5, -8.5)), (t + .13, "Port", (.4, -1.0, -1.6)), (t + .22, "Port", (0, .6, 1.4))]
    P4 = [.34, .76, 1.18]
    R["Breacher"] = move(2.5, [(0, O3, O3), (.24, (-4, -2, 5), (24, 9, 24)), (.54, (-4, -2, 5.6), (26, 8, 25)), (.62, (-4, -2, 4.8), (23, 9, 26)), (.96, (-4, -2, 5.6), (26, 8, 25)), (1.04, (-4, -2, 4.8), (23, 9, 26)), (1.38, (-4, -2, 5.6), (26, 8, 25)), (1.48, (-4, -2, 4.8), (22, 9, 24)),
                               (1.78, (-2, -3, 2), (10, 4, 6)), (1.92, (-6, -3, 3.4), (17, 5, 4)), (2.05, (.5, -2, .6), (2, 1, 2)), (2.24, (0, -.4, 0), (1, 0, 0)), (2.5, O3, O3)],
                         [(0, "")] + [k for t in P4 for k in push(t)] + [(1.70, ""), (2.5, "")],
                         slide=[(0, 0), (1.80, 0), (1.92, 1), (1.97, 1), (2.06, 0)], sounds=[(.50, SGIN), (.92, SGIN), (1.34, SGIN), (1.80, SGMECH % 1)], mag=(.10, .30, 1.42), heat=[(0, 0), (1.9, 0), (2.0, .8), (2.4, 0)],
                         cam=[(0, O3, O3), (.55, O3, (.5, 0, -.3)), (.97, O3, (.5, 0, .3)), (1.4, O3, (.6, 0, -.3)), (1.8, O3, O3), (1.93, O3, (-.9, 0, .5)), (2.06, O3, (.5, 0, 0)), (2.3, O3, O3)])
    R["Kodiak"] = move(2.0, [(0, O3, O3), (.24, (-3, -3, 3), (12, 6, 24)), (.36, (-3, -3, 3.8), (16, 5, 18)), (.6, (-3, -3, 2.6), (12, 7, 26)), (1.0, (-3, -3, 2.8), (12, 7, 25)), (1.14, (-3, -3, 4.8), (18, 6, 21)), (1.26, (-3, -3, 2.8), (9, 5, 19)),
                             (1.42, (-3, -4, 2.4), (6, 8, 26)), (1.52, (-3, -1.6, 1.8), (3, 13, 20)), (1.66, (-3.4, -3, 2.0), (5, 7, 18)), (1.86, (0, -.8, .4), (0, 1, 4)), (2.0, O3, O3)],
                       [(0, ""), (.22, "Magazine", (0, 0, -1)), (.36, "Magazine", (0, -2.5, -5)), (.56, "Away"), (.80, "Away"), (.98, "Magazine", (.5, 3.5, -8), (0, 0, 12)), (1.12, "Magazine"), (1.22, "Magazine", (1, 0, -1.5)), (1.40, "Release", (7, -1, -1), O3, .5), (1.50, "Release", O3, O3, .6), (1.58, "Release", (.6, 0, 0), O3, .6), (1.98, "")],
                       slide=[(0, 0), (1.44, 0), (1.46, 1), (1.50, 1), (1.53, 0)], sounds=[(.33, OUT), (1.08, IN), (1.48, BOLT)], mag=(.34, .82, 1.12),
                       cam=[(0, O3, O3), (.36, O3, (-.5, 0, .6)), (1.13, O3, (1.1, 0, -.6)), (1.32, O3, O3), (1.52, O3, (.3, .7, -.5)), (1.7, O3, O3), (2.0, O3, O3)])
    R["Vektor"] = move(2.0, [(0, O3, O3), (.26, (-3, -4, 4), (26, 10, 20)), (.42, (-3, -4, 4.6), (29, 10, 16)), (.95, (-3, -4, 4.2), (27, 12, 22)), (1.10, (-3, -4, 5.4), (32, 10, 17)), (1.26, (-3, -4, 4.2), (25, 8, 12)), (1.55, (-2, -3, 3), (15, 0, -10)), (1.78, (.6, -1, .6), (2, 0, -3)), (2.0, O3, O3)],
                       [(0, ""), (.24, "Magazine", (0, 0, -1)), (.42, "Magazine", (0, 0, -9)), (.60, "Away"), (.80, "Away"), (.98, "Magazine", (0, 0, -8)), (1.10, "Magazine"), (1.24, "Magazine", (1, 0, -1.5)), (1.62, "", (0, 0, 0)), (2.0, "")],
                       heat=[(0, .3), (.3, 1), (1.05, 1), (1.12, .1), (1.3, 1), (1.7, .5), (2.0, 0)], sounds=[(.32, EN + "Energy_CellOut"), (1.04, EN + "Energy_CellIn"), (1.30, EN + "Vektor_Charge")], mag=(.30, .80, 1.10),
                       cam=[(0, O3, O3), (1.1, O3, (.8, 0, -.5)), (1.3, O3, O3), (2.0, O3, O3)])
    R["ARC9"] = move(2.0, [(0, O3, O3), (.26, (-4, -4, 3), (6, 10, 32)), (.44, (-4, -4, 4.4), (12, 9, 24)), (.70, (-4, -4, 2.6), (6, 10, 34)), (1.0, (-4, -4, 3), (7, 10, 32)), (1.14, (-4, -4, 5.6), (15, 8, 23)), (1.28, (-4, -4, 3), (6, 7, 22)), (1.56, (-3, -3, 3), (14, -4, -8)), (1.80, (.8, -1, .3), (0, 0, -2)), (2.0, O3, O3)],
                     [(0, ""), (.24, "Magazine", (0, 0, -1)), (.44, "Magazine", (0, 0, -8)), (.64, "Away"), (.82, "Away"), (1.0, "Magazine", (0, 0, -9)), (1.13, "Magazine"), (1.26, "Magazine", (1, 0, -2)), (1.62, ""), (2.0, "")],
                     heat=[(0, .2), (.4, 0), (1.12, 0), (1.35, 1), (1.65, .8), (2.0, 0)], sounds=[(.34, EN + "Energy_CellOut"), (1.06, EN + "Energy_CellIn"), (1.32, EN + "ARC9_Charge")], mag=(.32, .82, 1.13),
                     cam=[(0, O3, O3), (1.13, O3, (1.2, 0, -.6)), (1.34, O3, O3), (2.0, O3, O3)])
    return R


def inspects():
    I = {}
    # Wraith: broadside, press check (bolt half back), then rolled over
    I["Wraith"] = move(3.6, [(0, O3, O3), (.45, (-4, -10, 6), (16, 38, 10)), (.95, (-5, -10, 6.4), (17, 41, 13)), (1.18, (-6.4, -10, 6.2), (18, 42, 14)), (1.45, (-5, -10, 6.2), (15, 40, 12)), (2.0, (-3, -9, 7), (20, -30, -34)), (2.75, (-3, -9.6, 7.4), (22, -34, -40)), (3.25, (-1, -2, 1.6), (4, -4, -6)), (3.6, O3, O3)],
                       [(0, ""), (.5, ""), (.85, "Bolt", (0, 1, .5)), (.98, "Bolt"), (1.18, "Bolt", (0, -3.6, 0)), (1.32, "Bolt", (0, -3.6, 0)), (1.42, "Bolt", (1.5, 0, 1), O3, .7), (1.85, ""), (3.6, "")],
                       slide=[(0, 0), (.98, 0), (1.18, .65), (1.32, .65), (1.38, 0)], sounds=[(1.02, MECH % 2), (1.36, MECH % 4)])
    # Breacher: muzzle up, one hard rack, flaps open and steam
    I["Breacher"] = move(3.6, [(0, O3, O3), (.45, (-5, -13, 4), (26, 44, -6)), (.95, (-5, -13.4, 4.4), (29, 46, -5)), (1.10, (-8, -13.4, 5.4), (35, 47, -5)), (1.26, (-3.5, -13, 3.6), (24, 44, -7)), (1.55, (-5, -13, 4.4), (26, 46, -4)), (2.1, (-5, -8, 6), (14, 46, 26)), (2.8, (-5, -8, 6.4), (13, 49, 30)), (3.25, (-1, -2, 1.5), (3, 7, 5)), (3.6, O3, O3)],
                         [(0, ""), (3.6, "")], slide=[(0, 0), (.98, 0), (1.10, 1), (1.18, 1), (1.27, 0)], heat=[(0, 0), (1.3, 0), (1.7, 1), (2.75, 1), (3.1, 0)], sounds=[(.98, SGMECH % 1), (1.62, "Rifle2/Weapons_Rifle2_Mech_05")])
    # Kodiak: heavy; laid flat to the left, slap on the magazine, bolt
    I["Kodiak"] = move(3.7, [(0, O3, O3), (.5, (-5, -11, 5), (12, 34, 22)), (1.0, (-5, -11, 5.4), (13, 37, 25)), (1.12, (-5, -11, 6.8), (16, 37, 23)), (1.3, (-5, -11, 5), (12, 36, 25)), (1.9, (-4, -9, 6.5), (22, -26, -32)), (2.35, (-4, -9, 6.6), (23, -28, -35)), (2.47, (-6.5, -9, 7), (25, -28, -35)), (2.62, (-3, -9, 6.2), (20, -26, -33)), (3.3, (-1, -2, 1.5), (4, -3, -5)), (3.7, O3, O3)],
                       [(0, ""), (.55, ""), (.88, "Magazine", (2, 0, -11), O3, .8), (1.10, "Magazine", (0, 0, -.6), O3, .8), (1.3, "Magazine", (2, 0, -5), O3, .8), (1.85, ""), (3.7, "")],
                       sounds=[(1.08, IN), (2.40, MECH % 5)])
    # Vektor: upright in front of the face, the jaws open and the ring spins up
    I["Vektor"] = move(3.6, [(0, O3, O3), (.5, (-5, -14, 3), (30, 46, -8)), (1.2, (-5, -14.5, 3.6), (33, 50, -5)), (1.75, (-5, -14, 3.4), (30, 48, -6)), (2.35, (-3, -9, 7), (20, -32, -36)), (2.95, (-3, -9.4, 7.3), (22, -36, -42)), (3.3, (-1, -2, 1.4), (3, 6, 3)), (3.6, O3, O3)],
                       [(0, ""), (3.6, "")], heat=[(0, 0), (.5, .1), (1.0, 1), (1.7, 1), (2.1, .2), (2.5, .9), (2.9, .9), (3.2, 0)], sounds=[(.8, "Rifle2/Weapons_Rifle2_Mech_03"), (1.8, EN + "Vektor_Charge")])
    # ARC-9: broadside, claws spread, rings race, a glance into the coil
    I["ARC9"] = move(3.8, [(0, O3, O3), (.5, (-5, -11, 5), (10, 42, 14)), (1.3, (-5, -11.5, 5.6), (12, 46, 18)), (1.9, (-8, -11, 3), (44, 22, -6)), (2.7, (-8, -11.4, 3.6), (47, 26, -2)), (3.35, (-1, -2, 1.5), (5, 4, 0)), (3.8, O3, O3)],
                     [(0, ""), (3.8, "")], heat=[(0, 0), (.6, .2), (1.6, .5), (2.0, 1), (2.7, 1), (3.2, 0)], sounds=[(.55, SGMECH % 3), (1.95, EN + "ARC9_Charge")])
    return I


def moves():
    R, I = reloads(), inspects()
    for w in HOLD:
        if ONLY and w not in ONLY: continue
        d = unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_" + w); sp = {n: spot(n, *v) for n, v in SPOTS[w].items()}
        d.set_editor_property("left_hand_magazine", sp.pop("Magazine"))
        d.set_editor_property("hand_spots", sp); d.set_editor_property("reload_move", R[w]); d.set_editor_property("inspect_move", I[w])
        print("MOVES", w, EAL.save_loaded_asset(d))


moves()
