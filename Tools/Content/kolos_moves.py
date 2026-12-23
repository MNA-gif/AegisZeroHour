# GDD §21.9 KOLOS · every move, cue and camera of the colossus (exec'd by setup_kolos.py, step "data").
# Space: x = towards the arena, y = its right, z = up, 0 = arena floor = waist when it stands; the cliff edge is at x 1400, the shoulders at 2360.
# Moves are written for the right arm. The awakening is cut to "Colossal War Horn" (39.65 s): 2.4 first metal, 6.5-12 scraping, 12.5-16.5 silence,
# 17.0 impact, 26.2 second impact, 28-35 the horn, 35.5 sub drop.
import json
import vibeue
EV, EZ = unreal.AegisKolosEvent, unreal.AegisKolosEase
EASE = {"s": EZ.SMOOTH, "in": EZ.IN, "out": EZ.OUT, "lin": EZ.LINEAR}
FIELDS = dict(waist="waist", hip="hip", chest="chest", head="head", hr="hand_r", hl="hand_l", ar="aim_r", al="aim_l", fr="fingers_r", fl="fingers_l", br="back_r", bl="back_l", cr="curl_r", cl="curl_l",
              jaw="jaw", eyes="eyes", heat="heat", power="power", spike="spike", sand="sand", track="track")
V = lambda t: unreal.Vector(*[float(x) for x in t])
IDLE = dict(waist=(250, 0, 0), hip=(-8, 0, 0), chest=(-8, 0, 0), head=(6, 0, 0), hr=(1650, 1950, 760), hl=(1650, -1950, 760), ar=0, al=0, fr=(.35, 0, -1), fl=(.35, 0, -1), br=(.3, 1, 0), bl=(.3, -1, 0), cr=.35, cl=.35,
            jaw=.05, eyes=1, heat=0, power=1, spike=0, sand=0, track=1)
DOWN = dict(fr=(1, .1, -.12), br=(0, 0, 1), cr=.12)          # right palm flat on the ground
DOWNL = dict(fl=(1, -.1, -.12), bl=(0, 0, 1), cl=.12)
FISTUP = dict(fr=(.9, 0, .35), br=(-.35, .5, .9), cr=1); FISTUPL = dict(fl=(.9, 0, .35), bl=(-.35, -.5, .9), cl=1)
FIST = dict(fr=(.22, 0, -1), br=(.35, 1, .1), cr=1); FISTL = dict(fl=(.22, 0, -1), bl=(.35, -1, .1), cl=1)


def pose(*parts, **kw):
    d = dict(IDLE)
    for q in parts: d.update(q)
    d.update(kw); p = unreal.AegisKolosPose()
    for k, v in d.items():
        p.set_editor_property(FIELDS[k], unreal.Rotator(pitch=float(v[0]), yaw=float(v[1]), roll=float(v[2])) if k in ("hip", "chest", "head") else V(v) if isinstance(v, tuple) else float(v))
    return p


def key(t, ease, *parts, **kw):
    k = unreal.AegisKolosKey(); k.set_editor_property("time", float(t)); k.set_editor_property("ease", EASE[ease]); k.set_editor_property("pose", pose(*parts, **kw)); return k


def cue(t, typ, value=1.0, left=False, radius=0.0, damage=0.0, part=None, sound=None, vol=1.0, pitch=1.0):
    c = unreal.AegisKolosCue()
    for k, v in dict(time=float(t), type=getattr(EV, typ), left=left, value=float(value), radius=float(radius), damage=float(damage), volume=float(vol), pitch=float(pitch)).items(): c.set_editor_property(k, v)
    if part: c.set_editor_property("part", part)
    if sound: c.set_editor_property("sound", snd(sound))
    return c


def snd(n): return unreal.load_asset(SND + "/SFX_Kolos_" + n)


def move(name, keys, cues=(), blend=.5, loop=False):
    m = unreal.AegisKolosMove()
    for k, v in dict(name=name, keys=keys, cues=sorted(cues, key=lambda c: c.get_editor_property("time")), blend_in=blend, loop=loop).items(): m.set_editor_property(k, v)
    return m


def fight_moves():
    M = []
    M.append(move("Idle", [key(0, "s"), key(1.7, "s", waist=(270, 90, -45), hip=(-9, 0, 1.5), chest=(-9, 2, -1), hr=(1720, 1930, 690), hl=(1600, -2000, 830), cr=.5, cl=.28),
                           key(3.4, "s", waist=(240, 0, 15), hip=(-7, 0, 0), chest=(-7, 0, 0), hr=(1640, 1980, 800), hl=(1660, -1940, 740), cr=.3, cl=.4),
                           key(5.1, "s", waist=(265, -90, -45), hip=(-9, 0, -1.5), chest=(-9, -2, 1), hr=(1590, 2010, 840), hl=(1720, -1920, 680), cr=.28, cl=.55), key(6.8, "s")],
                  [cue(.2, "SOUND", sound="Servo_1", vol=.35), cue(3.5, "SOUND", left=True, sound="Servo_2", vol=.35), cue(2.6, "STEAM", .35)], .7, True))
    # -- a rock torn out of the floor: 1.6 s from the grip to the throw
    M.append(move("Rock", [key(0, "s"),
        key(.72, "s", waist=(430, 120, -190), hip=(-22, 12, 0), chest=(-16, 14, 4), head=(10, -8, 0), hr=(2200, 1500, 720), fr=(.25, -.1, -1), br=(.2, 1, 0), cr=.1, hl=(1600, -1800, 520)),
        key(.95, "in", waist=(450, 120, -240), hip=(-24, 12, 0), chest=(-18, 14, 4), head=(12, -8, 0), hr=(2230, 1480, 470), fr=(.2, -.1, -1), br=(.2, 1, 0), cr=.35, hl=(1600, -1800, 470), eyes=1.4),
        key(1.28, "s", waist=(400, 140, -200), hip=(-22, 14, 0), chest=(-15, 16, 4), head=(12, -8, 0), hr=(2200, 1500, 560), fr=(.2, -.1, -1), br=(.2, 1, 0), cr=.72, hl=(1600, -1800, 470), eyes=1.4, power=1.5),
        key(1.98, "s", waist=(-60, 230, 90), hip=(6, 20, 0), chest=(8, 22, 6), head=(-6, -30, 0), hr=(500, 2350, 3650), fr=(.35, .1, 1), br=(-1, .1, .3), cr=.72, hl=(2100, -1500, 1500), cl=.2, eyes=1.6, power=1.4, jaw=.3),
        key(2.36, "s", waist=(-120, 240, 120), hip=(8, 24, 0), chest=(10, 26, 6), head=(-8, -36, 0), hr=(200, 2400, 3720), fr=(.35, .1, 1), br=(-1, .1, .3), cr=.72, hl=(2200, -1400, 1650), cl=.1, eyes=1.8, power=1.4, jaw=.5),
        key(2.62, "in", waist=(560, -60, -80), hip=(-20, -18, 0), chest=(-20, -22, -4), head=(8, 26, 0), hr=(3150, 800, 2900), fr=(1, -.1, -.1), br=(0, .1, 1), cr=.15, hl=(900, -2300, 1300), eyes=1.8, jaw=.7),
        key(3.05, "out", waist=(600, -120, -160), hip=(-24, -24, 0), chest=(-22, -26, -4), head=(12, 30, 0), hr=(2700, -500, 1500), fr=(.8, -.5, -.6), br=(.4, .2, 1), cr=.3, hl=(1000, -2300, 1000)),
        key(4.0, "s")],
        [cue(0, "SOUND", sound="Servo_1", vol=.7), cue(.98, "GRAB"), cue(1.3, "SOUND", sound="Servo_2", vol=.8), cue(2.60, "THROW", 1.2, radius=390, damage=38), cue(2.62, "STEAM", .5)], .35))
    # -- the fist: shadow first, then forty tons
    up = dict(waist=(-160, 150, 130), hip=(8, 14, 0), chest=(10, 18, 4), head=(-8, -20, 0), hl=(1900, -1700, 900), cl=.7)
    dn = dict(waist=(560, -60, -280), hip=(-26, -10, 0), chest=(-24, -14, -4), head=(18, 14, 0), hl=(1500, -2100, 620), cl=.6)
    M.append(move("Punch", [key(0, "s"), key(.80, "s", up, FISTUP, hr=(-900, 480, 3850), ar=.55, eyes=1.5, power=1.4), key(1.18, "s", up, FISTUP, hr=(-1050, 480, 4080), ar=.55, eyes=1.9, power=1.5, jaw=.4),
        key(1.45, "in", dn, FIST, hr=(-40, 0, 600), ar=1, eyes=1.9, jaw=.6), key(1.75, "out", dn, FIST, hr=(-40, 0, 570), ar=1, eyes=1.4), key(2.65, "s", dn, FIST, hr=(-60, 0, 590), ar=1, head=(20, 10, 0)),
        key(3.1, "s", waist=(420, 40, -120), hip=(-18, 2, 0), chest=(-16, 2, 0), hr=(-700, 300, 1500), ar=.9, fr=(.5, 0, -1), cr=.7), key(3.8, "s")],
        [cue(0, "SOUND", sound="Servo_2", vol=.9), cue(.74, "LOCK", .78, radius=430), cue(1.16, "SOUND", sound="Whoosh", vol=1, pitch=.9), cue(1.51, "HIT", 22, radius=430, damage=46), cue(1.6, "STEAM", .5), cue(2.7, "SOUND", sound="Servo_1", vol=.6)], .35))
    # -- both fists, twice
    U = dict(waist=(-150, 0, 200), hip=(10, 0, 0), chest=(13, 0, 0), head=(-10, 0, 0)); L = dict(waist=(620, 0, -330), hip=(-30, 0, 0), chest=(-26, 0, 0), head=(24, 0, 0))
    M.append(move("Double", [key(0, "s"), key(.85, "s", U, FISTUP, FISTUPL, hr=(-900, 430, 3900), hl=(-900, -430, 3900), ar=.55, al=.55, eyes=1.6, power=1.5), key(1.36, "s", U, FISTUP, FISTUPL, hr=(-1050, 430, 4180), hl=(-1050, -430, 4180), ar=.55, al=.55, eyes=2.2, power=1.6, jaw=.8),
        key(1.64, "in", L, FIST, FISTL, hr=(-40, 390, 600), hl=(-40, -390, 600), ar=1, al=1, eyes=2, jaw=.8), key(1.86, "out", L, FIST, FISTL, hr=(-40, 390, 580), hl=(-40, -390, 580), ar=1, al=1, eyes=1.6),
        key(2.28, "s", FISTUP, FISTUPL, waist=(300, 0, -60), hip=(-14, 0, 0), chest=(-8, 0, 0), head=(6, 0, 0), hr=(-420, 400, 2250), hl=(-420, -400, 2250), ar=.95, al=.95, eyes=1.8, jaw=.5),
        key(2.52, "in", L, FIST, FISTL, hr=(-40, 390, 600), hl=(-40, -390, 600), ar=1, al=1, eyes=2, jaw=.9), key(3.45, "s", L, FIST, FISTL, hr=(-40, 390, 580), hl=(-40, -390, 580), ar=1, al=1), key(4.3, "s")],
        [cue(0, "SOUND", sound="Servo_1", vol=.9), cue(.2, "SOUND", left=True, sound="Servo_2", vol=.9), cue(.84, "LOCK", .87, radius=620), cue(1.34, "SOUND", sound="Whoosh", pitch=.75), cue(1.70, "HIT", 24, radius=620, damage=52),
         cue(1.75, "LOCK", .83, radius=560), cue(2.28, "SOUND", sound="Whoosh", pitch=.95), cue(2.58, "HIT", 24, radius=560, damage=46), cue(2.7, "STEAM", .9)], .35))
    # -- the sweeping arm: high = slide under it, low = the hand ploughs through the ground, double jump over it
    for name, z, val in (("SweepHigh", 300, 1), ("SweepLow", -30, 0)):
        lo = val == 0; flat = dict(br=(0, .1, 1), cr=.05 if not lo else .22)
        M.append(move(name, [key(0, "s"), key(.95, "s", flat, waist=(120, 260, -120), hip=(-12, 26, 0), chest=(-10, 34, 3), head=(6, -42, 0), hr=(-150, 3050, 1250 if not lo else 1500), ar=.5, fr=(.7, .7, -.1), hl=(1800, -1500, 500), eyes=1.5, power=1.4),
            key(1.40, "s", flat, waist=(200, 260, -300), hip=(-16, 30, 0), chest=(-12, 38, 3), head=(10, -46, 0), hr=(-150, 3150, z), ar=.5, fr=(.65, .75, -.05), hl=(1700, -1600, 420), eyes=1.8, power=1.5, jaw=.4),
            key(1.88, "in", flat, waist=(560, 0, -420), hip=(-24, -4, 0), chest=(-22, -10, 0), head=(16, 8, 0), hr=(-820, 200, z), ar=1, fr=(1, -.05, -.05), hl=(1500, -1900, 420), eyes=1.9, jaw=.7),
            key(2.34, "out", flat, waist=(380, -340, -320), hip=(-16, -32, 0), chest=(-14, -36, -4), head=(10, 44, 0), hr=(-350, -2550, z + 20), ar=.62, fr=(.55, -.85, 0), hl=(900, -2500, 900), eyes=1.6),
            key(2.75, "s", flat, waist=(330, -300, -250), hip=(-14, -30, 0), chest=(-12, -34, -4), head=(8, 40, 0), hr=(-500, -2500, 420), ar=.6, fr=(.5, -.85, 0), hl=(900, -2500, 900)), key(3.7, "s")],
            [cue(0, "SOUND", sound="Servo_2", vol=.9), cue(.9, "LOCK", 0, part="Depth"), cue(1.38, "SHAKE", 1.6), cue(1.42, "SOUND", sound="Grab" if lo else "Whoosh", vol=1, pitch=.8), cue(1.50, "SWEEP_ON", val, damage=34), cue(2.42, "SWEEP_OFF"), cue(2.4, "STEAM", .4)], .4))
    # -- the furnace behind the eyes
    P0 = dict(waist=(380, 0, -430), hip=(-22, 0, 0), chest=(-14, 0, 0), head=(4, 0, 0), hr=(1800, 1800, 190), hl=(1800, -1800, 190))
    M.append(move("Beam", [key(0, "s"), key(.85, "s", DOWN, DOWNL, P0, eyes=1.6, power=1.6), key(1.55, "s", DOWN, DOWNL, P0, head=(-4, 0, 0), waist=(260, 0, -360), eyes=2.6, heat=.7, power=1.9, jaw=.4),
        key(1.8, "in", DOWN, DOWNL, P0, eyes=4, heat=.8, power=2, jaw=1), key(4.0, "s", DOWN, DOWNL, P0, waist=(430, 60, -470), eyes=4, heat=.9, power=2, jaw=1), key(6.1, "s", DOWN, DOWNL, P0, waist=(400, -60, -440), eyes=4, heat=1, power=2, jaw=1),
        key(6.5, "s", DOWN, DOWNL, P0, eyes=.6, heat=.9, power=1.1, jaw=.3), key(7.5, "s")],
        [cue(0, "SOUND", sound="Servo_1"), cue(.82, "PLANT", 2.4, vol=.6, pitch=1.15), cue(.92, "PLANT", 2.4, left=True, vol=.6, pitch=1.1), cue(.95, "SOUND", sound="Eyes", vol=.9, part="Head"), cue(1.0, "EYES", 1), cue(1.82, "BEAM_ON"), cue(6.15, "BEAM_OFF"), cue(6.2, "STEAM", 1.2)], .4))
    # -- a third of him is gone: he shows what is left
    M.append(move("Rage", [key(0, "s"), key(.65, "s", FIST, FISTL, waist=(420, 0, -520), hip=(-26, 0, 0), chest=(-22, 0, 0), head=(-14, 0, 0), hr=(1650, 1700, 900), hl=(1650, -1700, 900), eyes=.5, power=.5, heat=.4, track=.3),
        key(1.25, "out", waist=(-60, 0, 260), hip=(10, 0, 0), chest=(18, 0, 0), head=(20, 0, 0), hr=(900, 3050, 2900), hl=(900, -3050, 2900), fr=(.2, .75, .6), fl=(.2, -.75, .6), br=(-.6, .1, .9), bl=(-.6, -.1, .9), cr=.25, cl=.25, eyes=2.6, power=2, heat=1, jaw=1, track=.2),
        key(2.75, "s", waist=(-20, 0, 210), hip=(8, 0, 0), chest=(15, 0, 0), head=(16, 0, 0), hr=(950, 3000, 2700), hl=(950, -3000, 2700), fr=(.2, .75, .6), fl=(.2, -.75, .6), br=(-.6, .1, .9), bl=(-.6, -.1, .9), cr=.35, cl=.35, eyes=2.4, power=2, heat=1, jaw=.9, track=.3),
        key(3.15, "in", DOWN, DOWNL, waist=(480, 0, -330), hip=(-26, 0, 0), chest=(-20, 0, 0), head=(20, 0, 0), hr=(1900, 1500, 190), hl=(1900, -1500, 190), eyes=2, power=1.6, heat=.8, jaw=.4), key(3.6, "s", DOWN, DOWNL, waist=(460, 0, -310), hip=(-25, 0, 0), chest=(-19, 0, 0), head=(20, 0, 0), hr=(1900, 1500, 190), hl=(1900, -1500, 190), eyes=1.6, power=1.5, heat=.6), key(4.3, "s")],
        [cue(.1, "SOUND", sound="Servo_2"), cue(1.15, "ROAR", 1.5), cue(1.2, "BURST", 2.5, part="Piston2", vol=.8), cue(1.7, "STEAM", 2), cue(3.2, "PLANT", 4.5), cue(3.24, "PLANT", 4.5, left=True), cue(3.25, "SLIDE", .8)], .3))
    # -- too hot: he bends down and the core comes out of his back
    O = dict(waist=(-250, 0, -720), hip=(-38, 0, 0), chest=(-34, 0, 0), head=(30, 0, 0), hr=(2150, 1650, 190), hl=(2150, -1650, 190), track=.1)
    M.append(move("CoreOut", [key(0, "s"), key(.55, "s", waist=(200, 0, 60), hip=(2, 0, 0), chest=(4, 0, 0), head=(-4, 0, 0), hr=(1400, 2100, 1300), hl=(1400, -2100, 1300), cr=.8, cl=.8, eyes=.8, heat=.8, power=2.1, jaw=.5),
        key(1.2, "in", DOWN, DOWNL, O, eyes=.55, heat=1, power=.6, jaw=.6), key(1.55, "s", DOWN, DOWNL, O, eyes=.45, heat=1, power=.35, jaw=.6, spike=.05), key(2.25, "out", DOWN, DOWNL, O, eyes=.45, heat=1, power=.3, jaw=.5, spike=1)],
        [cue(0, "SOUND", sound="Servo_1"), cue(.1, "STEAM", 1.2), cue(1.25, "PLANT", 3.6, vol=.8), cue(1.3, "PLANT", 3.6, left=True, vol=.8), cue(1.5, "SOUND", sound="Servo_2", part="Spike1"), cue(1.6, "STEAM", 2), cue(1.95, "SOUND", sound="Burst", part="Core", vol=.45, pitch=1.25)], .35))
    M.append(move("CoreHold", [key(0, "s", DOWN, DOWNL, O, eyes=.45, heat=1, power=.3, jaw=.5, spike=1), key(1.4, "s", DOWN, DOWNL, O, waist=(-235, 25, -755), chest=(-35.5, 1, 1), head=(26, 0, 0), eyes=.4, heat=1, power=.35, jaw=.35, spike=1),
        key(2.8, "s", DOWN, DOWNL, O, eyes=.45, heat=1, power=.3, jaw=.5, spike=1)], [cue(.3, "STEAM", .5), cue(1.7, "STEAM", .7)], .2, True))
    M.append(move("CoreIn", [key(0, "s", DOWN, DOWNL, O, eyes=.5, heat=1, power=.4, spike=1), key(.55, "in", DOWN, DOWNL, O, eyes=1, heat=.8, power=1, spike=0), key(1.6, "s")],
        [cue(.05, "SOUND", sound="Servo_1", part="Spike1"), cue(.5, "SOUND", sound="Clang", part="Spike1", vol=1, pitch=.5), cue(.55, "STEAM", 1)], .1))
    return M


SLEEP = dict(waist=(0, 0, -2900), hip=(-4, 0, 0), chest=(-4, 0, 0), head=(-2, 0, 0), hr=(700, 2250, -3100), hl=(700, -2250, -3100), jaw=0, eyes=0, heat=0, power=0, sand=1, track=0)


def scene_moves():
    GR = dict(DOWN, hr=(1830, 1560, 190), track=0); GL = dict(DOWNL, hl=(1830, -1560, 190))
    A = [key(0, "s", SLEEP), key(2.35, "s", SLEEP),
         key(2.75, "out", SLEEP, head=(1, 2, 2), eyes=.10), key(3.5, "s", SLEEP, head=(0, 1.5, 1.5), eyes=.02), key(6.5, "s", SLEEP, head=(0, 1.5, 1.5), eyes=0),
         key(7.4, "s", SLEEP, head=(1, -2, 1), power=.22, sand=.95, eyes=0), key(9.2, "s", SLEEP, waist=(20, 0, -2860), chest=(-2, 3, 0), head=(3, -5, -1), power=.45, sand=.9, heat=.12), key(12.0, "s", SLEEP, waist=(10, 0, -2885), head=(-3, 0, 0), power=.4, sand=.88, heat=.16),
         key(12.7, "s", SLEEP, waist=(0, 0, -2900), head=(-7, 0, 0), power=0, sand=.86, heat=.05), key(14.9, "s", SLEEP, head=(-7, 0, 0), power=0, sand=.86, eyes=0), key(15.1, "out", SLEEP, head=(-7, 0, 0), power=0, sand=.86, eyes=.16), key(15.45, "s", SLEEP, head=(-7, 0, 0), power=0, sand=.86, eyes=.02),
         key(16.0, "s", SLEEP, head=(-7, 0, 0), power=0, sand=.86, eyes=.10, hr=(700, 2000, -1800)),
         key(16.75, "s", SLEEP, DOWN, head=(-7, 0, 0), sand=.85, hr=(1500, 1700, 1500), fr=(.9, 0, .5), cr=.1),
         # 17.0 the eyes, the hand on the edge
         key(17.02, "in", SLEEP, GR, waist=(60, 60, -2850), head=(-2, 0, 0), eyes=2.2, power=.8, sand=.8, heat=.3), key(17.5, "out", SLEEP, GR, waist=(120, 140, -2800), chest=(-6, 4, 0), head=(4, -4, 0), eyes=1.6, power=.9, sand=.78, heat=.3),
         key(18.4, "s", SLEEP, GR, waist=(140, 180, -2760), chest=(-8, 6, 0), head=(3, -6, 0), eyes=1.4, power=.7, sand=.76, heat=.3),
         key(19.3, "in", SLEEP, GR, waist=(260, 260, -2430), hip=(-8, 6, 0), chest=(-12, 10, 5), head=(8, -10, -3), eyes=1.5, power=1.3, sand=.6, heat=.4), key(20.1, "s", SLEEP, GR, waist=(250, 250, -2480), hip=(-8, 6, 0), chest=(-11, 10, 5), head=(8, -10, -3), eyes=1.4, power=.8, sand=.55, heat=.35),
         key(21.2, "in", SLEEP, GR, waist=(330, 280, -1880), hip=(-10, 8, 0), chest=(-14, 12, 6), head=(12, -12, -4), hl=(900, -2400, -2300), eyes=1.6, power=1.4, sand=.4, heat=.45), key(22.4, "s", SLEEP, GR, waist=(310, 260, -1960), hip=(-10, 8, 0), chest=(-13, 12, 6), head=(8, -10, -4), hl=(900, -2400, -2300), eyes=1.4, power=.6, sand=.36, heat=.35),
         key(25.2, "s", SLEEP, GR, waist=(300, 240, -1930), hip=(-10, 6, 0), chest=(-12, 8, 4), head=(4, -4, -2), hl=(900, -2300, -900), eyes=1.4, power=.5, sand=.33, heat=.3),
         key(25.95, "s", SLEEP, GR, waist=(280, 160, -1900), hip=(-10, 2, 0), chest=(-10, -2, 0), head=(2, 4, 0), hl=(1500, -1750, 1900), fl=(.9, 0, .5), bl=(-.4, 0, 1), cl=.1, eyes=1.5, power=.9, sand=.32, heat=.35),
         # 26.2 the other hand
         key(26.22, "in", SLEEP, GR, GL, waist=(330, 0, -1900), hip=(-14, 0, 0), chest=(-14, 0, 0), head=(8, 0, 0), eyes=2, power=1.2, sand=.3, heat=.45), key(27.0, "s", SLEEP, GR, GL, waist=(380, 0, -1840), hip=(-18, 0, 0), chest=(-18, 0, 0), head=(14, 0, 0), eyes=1.6, power=1.1, sand=.28, heat=.5),
         # 28.0 the horn: he stands up into it
         key(28.6, "in", SLEEP, GR, GL, waist=(420, 0, -1350), hip=(-22, 0, 0), chest=(-20, 0, 0), head=(18, 0, 0), eyes=1.8, power=1.7, sand=.2, heat=.6, jaw=.2),
         key(30.2, "s", SLEEP, GR, GL, waist=(330, 0, -520), hip=(-22, 0, 0), chest=(-12, 0, 0), head=(14, 0, 0), eyes=2, power=1.9, sand=.1, heat=.75, jaw=.6),
         key(31.8, "s", waist=(60, 0, 160), hip=(-2, 0, 0), chest=(-2, 0, 0), head=(2, 0, 0), hr=(1100, 2700, 1500), hl=(1100, -2700, 1500), fr=(.4, .5, -.6), fl=(.4, -.5, -.6), cr=.3, cl=.3, eyes=2.4, power=2.1, sand=.04, heat=.9, jaw=1, track=0),
         key(32.9, "out", waist=(120, 0, 280), hip=(-6, 0, 0), chest=(-8, 0, 0), head=(3, 0, 0), hr=(700, 3150, 2700), hl=(700, -3150, 2700), fr=(.1, .8, .5), fl=(.1, -.8, .5), br=(-.6, 0, .9), bl=(-.6, 0, .9), cr=.2, cl=.2, eyes=2.8, power=2.2, heat=1, jaw=1, track=0),
         key(35.0, "s", waist=(130, 0, 250), hip=(-7, 0, 0), chest=(-9, 0, 0), head=(4, 0, 0), hr=(750, 3100, 2550), hl=(750, -3100, 2550), fr=(.1, .8, .5), fl=(.1, -.8, .5), br=(-.6, 0, .9), bl=(-.6, 0, .9), cr=.35, cl=.35, eyes=2.6, power=2, heat=1, jaw=.9, track=0),
         # 35.5 he comes down to look at who woke him
         key(35.55, "in", GR, GL, waist=(560, 0, -420), hip=(-26, 0, 0), chest=(-22, 0, 0), head=(20, 0, 0), eyes=2.6, power=1.6, heat=.7, jaw=.5, track=.2), key(36.4, "out", GR, GL, waist=(640, 0, -500), hip=(-29, 0, 0), chest=(-24, 0, 0), head=(26, 0, 0), eyes=2.2, power=1.3, heat=.6, jaw=.3, track=.4),
         key(38.2, "s", GR, GL, waist=(620, 0, -470), hip=(-28, 0, 0), chest=(-23, 0, 0), head=(26, 0, 6), eyes=2, power=1.2, heat=.4, jaw=.15, track=.6), key(39.65, "s")]
    AC = [cue(2.4, "SAND", .8), cue(2.42, "SHAKE", 1.2), cue(6.6, "SAND", .8), cue(6.7, "SHAKE", .7), cue(7.4, "SOUND", sound="Servo_1", part="Head", vol=.5, pitch=.7), cue(8.4, "STEAM", .4), cue(9.2, "SAND", 1), cue(10.2, "STEAM", .6), cue(11.2, "SAND", .8),
          cue(16.98, "EYES", 2), cue(17.06, "PLANT", 7), cue(17.08, "SLIDE", 1.4), cue(17.1, "SAND", 2), cue(17.3, "STEAM", 1.2),
          cue(18.5, "SAND", 2), cue(18.7, "SLIDE", 1), cue(19.25, "SHAKE", 3), cue(19.3, "STEAM", 1.2), cue(20.3, "SAND", 1.6), cue(20.6, "SLIDE", 1), cue(21.15, "SHAKE", 3.4), cue(21.2, "SAND", 2), cue(21.3, "STEAM", 1.4), cue(22.6, "SAND", 1), cue(23.6, "STEAM", .4),
          cue(26.24, "PLANT", 7, left=True), cue(26.26, "SLIDE", 1.4), cue(26.3, "SAND", 1.6), cue(28.0, "STEAM", 1.6), cue(28.2, "SLIDE", 1.2), cue(28.6, "SHAKE", 3), cue(29.4, "SAND", 2), cue(30.2, "STEAM", 2), cue(30.6, "SHAKE", 3), cue(31.4, "SAND", 1.4),
          cue(32.4, "ROAR", 1.6, vol=0), cue(33.2, "STEAM", 2.4), cue(34.2, "STEAM", 2), cue(34.4, "SHAKE", 2.4), cue(35.58, "PLANT", 8), cue(35.6, "PLANT", 8, left=True), cue(35.62, "SLIDE", 1.4), cue(36.4, "STEAM", 1)]
    # the end: the cylinders burst, the eyes die, the weight takes him
    F = [key(0, "s"), key(.35, "out", waist=(-40, -160, 60), hip=(4, -10, -4), chest=(8, -14, -6), head=(12, 10, 4), hr=(900, 2700, 1900), hl=(700, -2300, 2300), cr=.2, cl=.15, eyes=3, power=2.2, heat=1, jaw=1, track=0),
         key(1.3, "s", waist=(60, 120, -80), hip=(-4, 10, 3), chest=(-2, 12, 5), head=(6, -14, -5), hr=(1000, 2600, 1500), hl=(1100, -2100, 1300), cr=.4, cl=.3, eyes=1.6, power=1.7, heat=1, jaw=.6, track=0),
         key(2.4, "s", waist=(200, -60, -160), hip=(-10, -6, -3), chest=(-8, -8, -4), head=(-4, 8, 6), hr=(1500, 2200, 900), hl=(1500, -2000, 900), eyes=.8, power=.9, heat=.8, jaw=.4, track=0),
         key(3.5, "s", waist=(180, 0, -60), hip=(-4, 0, 0), chest=(-2, 0, 0), head=(10, 0, 0), hr=(1200, 2300, 1500), hl=(1200, -2300, 1500), cr=.2, cl=.2, eyes=.35, power=.35, heat=.6, jaw=.7, track=0),
         key(4.35, "in", DOWN, DOWNL, waist=(420, 0, -900), hip=(-30, 0, 0), chest=(-26, 3, 2), head=(-6, 6, 8), hr=(2300, 1600, 170), hl=(2300, -1500, 170), eyes=.1, power=.1, heat=.45, jaw=.9, track=0),
         key(5.6, "s", DOWN, DOWNL, waist=(380, 0, -1050), hip=(-30, 0, 0), chest=(-26, 3, 2), head=(-12, 6, 9), hr=(2260, 1600, 170), hl=(2260, -1500, 170), eyes=0, power=0, heat=.35, jaw=.8, track=0),
         key(7.4, "in", DOWN, DOWNL, waist=(-250, 0, -2700), hip=(-18, 0, 0), chest=(-16, 0, 3), head=(-4, 4, 6), hr=(1560, 1560, 170), hl=(1520, -1480, 170), cr=.5, cl=.5, eyes=0, power=0, heat=.2, jaw=.7, track=0),
         key(8.0, "in", DOWN, waist=(-700, 0, -4300), hip=(4, 0, 0), chest=(6, 0, 4), head=(10, 0, 8), hr=(1100, 1500, -1500), hl=(1000, -1500, -1700), fr=(.4, 0, 1), fl=(.4, 0, 1), cr=.3, cl=.3, eyes=0, power=0, heat=.1, jaw=.6, track=0),
         key(9.6, "lin", DOWN, waist=(-1200, 0, -12500), hip=(12, 0, 0), chest=(14, 0, 10), head=(14, 0, 10), hr=(500, 1700, -9400), hl=(400, -1700, -9600), fr=(.4, 0, 1), fl=(.4, 0, 1), eyes=0, power=0, heat=0, jaw=.6, track=0), key(11.6, "lin", waist=(-1200, 0, -16000), hr=(500, 1700, -13000), hl=(400, -1700, -13000), eyes=0, power=0, track=0)]
    FC = [cue(.02, "BURST", 5, part="Piston1"), cue(.05, "SOUND", sound="CoreHit", part="Chest"), cue(.55, "BURST", 4, part="Piston3"), cue(1.05, "BURST", 3.5, part="Flywheel"), cue(1.2, "STEAM", 2), cue(1.9, "BURST", 4, part="Turbine"), cue(2.5, "STEAM", 1.6), cue(2.8, "BURST", 3, part="Piston4"),
          cue(3.3, "SOUND", sound="Roar", part="Head", vol=.8, pitch=.62), cue(4.4, "PLANT", 8), cue(4.42, "PLANT", 8, left=True), cue(4.45, "SLIDE", 1.6), cue(4.5, "SAND", 1), cue(5.7, "SLIDE", 1), cue(5.8, "SOUND", sound="Grab", vol=1, pitch=.6), cue(6.5, "SLIDE", 1.4), cue(7.2, "SLIDE", 1.8), cue(7.3, "SHAKE", 3),
          cue(8.9, "SLIDE", 1), cue(10.3, "SHAKE", 7), cue(10.4, "SLIDE", 2.4), cue(10.3, "SOUND", sound="Impact_1", vol=.9, pitch=.55)]
    return [move("Dormant", [key(0, "s", SLEEP), key(4, "s", SLEEP)], [], .4, True), move("Awaken", A, AC, .1), move("Fall", F, FC, .25)]


def shot(t, eye, look, fov=50, face=0, cut=False, roll=0, sway=.25, lamp=0):
    s = unreal.AegisKolosShot()
    for k, v in dict(time=float(t), eye=V(eye), look=V(look), fov=float(fov), face=float(face), cut=cut, roll=float(roll), sway=float(sway), lamp=float(lamp)).items(): s.set_editor_property(k, v)
    return s


AWAKEN = [
    # far away; ten metres closer in twelve seconds
    shot(0, (6300, -850, 250), (0, 0, 420), 40, cut=True), shot(6.5, (5300, -620, 270), (0, 0, 400), 38),
    shot(6.5, (1250, 2650, 560), (-60, 1520, 60), 50, cut=True, sway=.5, lamp=2.4), shot(9.3, (1100, 2250, 470), (-60, 1480, 90), 44, lamp=2.4),
    shot(9.3, (1350, -2700, 620), (-40, -1420, 60), 46, cut=True, sway=.5, lamp=2.4), shot(12.4, (1180, -2300, 520), (-20, -1420, 90), 40, lamp=2.4),
    # silence: the camera hangs in front of the dead eye
    shot(12.4, (2350, -620, 470), (0, 0, 0), 32, 1, True, sway=.3, lamp=2), shot(17.0, (1850, -420, 480), (0, 0, 0), 27, 1, sway=.2, lamp=1.6),
    # the blow throws it back over the floor
    shot(17.45, (4000, 1050, 190), (1300, 700, 500), 62, .35, roll=-3, sway=.6), shot(22.4, (4500, 1300, 170), (900, 300, 900), 58, .55, roll=0, sway=.4, lamp=0.8),
    # quiet: from behind him, the arena far below his shoulder
    shot(22.4, (-1500, 3700, 1500), (1700, 700, 500), 55, cut=True, lamp=3.2), shot(25.7, (-1250, 3450, 1350), (1900, 300, 350), 52, lamp=3.2),
    shot(25.7, (3700, -900, 130), (1650, -1500, 620), 62, cut=True, sway=.5, lamp=2.4), shot(27.9, (4000, -700, 120), (1500, -900, 700), 60, .45, sway=.5, lamp=2.4),
    # the horn
    shot(27.9, (5700, 500, 130), (0, 0, 900), 60, .75, True, sway=.3, lamp=1.2), shot(35.4, (6300, 250, 150), (0, 0, 1500), 64, .7, sway=.4, lamp=1.2),
    shot(35.4, (4700, -350, 165), (0, 0, 0), 64, 1, True, sway=.6, lamp=1.2), shot(39.7, (4450, -250, 170), (0, 0, 0), 52, 1, sway=.3, lamp=0.8)]
FALL = [shot(0, (5200, -1900, 220), (0, 0, 1700), 62, .6, True, sway=.5, lamp=1.2), shot(3.3, (4800, -1500, 200), (0, 0, 1700), 56, .85, lamp=1.2),
        # he drops onto the edge with both hands
        shot(3.3, (6500, -900, 210), (900, 0, 900), 58, .45, True, roll=1, sway=.6, lamp=2), shot(5.7, (6100, -700, 180), (900, 0, 600), 52, .6, sway=.4, lamp=2),
        # the weight pulls him back, face to face
        shot(5.7, (5300, 1500, 140), (900, 0, 300), 44, .85, True, sway=.5, lamp=5), shot(7.4, (4900, 1250, 150), (600, 0, 100), 46, .85, lamp=5),
        # from above the floor: he slides over the edge and is gone, only the dust comes back
        shot(7.4, (4300, 900, 1500), (900, 0, 0), 64, .5, True, sway=.4, lamp=3), shot(8.35, (4200, 880, 1500), (1100, 0, 0), 62, .2, sway=.4, lamp=3),
        shot(8.35, (5900, 350, 150), (1400, 0, 520), 58, 0, True, sway=.4, lamp=1), shot(11.6, (5300, 250, 160), (1400, 0, 620), 54, 0, sway=.4, lamp=1)]


def bp(folder, name, parent, props):
    path = folder + "/" + name
    b = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
    if not b:
        f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", parent); b = AT.create_asset(name, folder, unreal.Blueprint, f)
    cdo = b.generated_class().get_path_name().replace(name + "_C", "Default__" + name + "_C")
    if props: vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties", {"instance": {"refPath": cdo}, "values": json.dumps(props)})
    unreal.BlueprintEditorLibrary.compile_blueprint(b); EAL.save_loaded_asset(b); return b


def step_data():
    HAD = "/Game/Aegis/Characters/Bosses/Haddad/"; ref = lambda n: "%s/%s.%s" % (KF, n, n)
    d = asset(KF, "DA_Kolos", unreal.AegisKolosData, unreal.DataAssetFactory()); parts = []
    for n, q in LAYOUT.items():
        flip = n.endswith("L") or n.startswith("Piston"); x, y, z = q["pivot"]
        if flip and n != "PauldronL": y = -y                       # pieces under the mirrored shoulder
        p = unreal.AegisKolosPart(); par = LAYOUT[q["parent"]] if q["parent"] else None
        for k, v in dict(name=n, parent=q["parent"] or "None", mesh=unreal.load_asset(KF + "/Meshes/" + q["mesh"]), pivot=V((x, y, z)), flip=flip).items(): p.set_editor_property(k, v)
        parts.append(p)
    atk = []
    for n, ph, w, mn, mx, mir in (("Rock", 0, 1.25, 0, 1e5, True), ("Punch", 0, 1.35, 0, 1e5, True), ("SweepHigh", 0, .85, 0, 4900, True), ("SweepLow", 0, .75, 0, 4900, True), ("Double", 1, 1.2, 0, 1e5, False), ("Beam", 2, 1.3, 0, 1e5, False)):
        a = unreal.AegisKolosAttack()
        for k, v in dict(move=n, min_phase=ph, weight=w, min_x=float(mn), max_x=float(mx), mirror=mir).items(): a.set_editor_property(k, v)
        atk.append(a)
    DIG = "/Game/Aegis/Environment/Desert/Dig/"; L = unreal.load_asset
    vals = dict(parts=parts, moves=fight_moves() + scene_moves(), attacks=atk, awaken_shots=AWAKEN, fall_shots=FALL, puffs=L("/Game/Aegis/Data/DA_PuffFX"), slam_fx=L("/Game/Aegis/Data/DA_SandBurstFX"), rock_meshes=[L(DIG + "SM_Canyon_Rock_A"), L(DIG + "SM_Canyon_Rock_B")],
                ring_mesh=L("/Game/Aegis/Meshes/Slam/SM_ShockWall"), ring_material=L(KM + "/M_KolosRing"), beam_mesh=L("/Engine/BasicShapes/Cylinder"), beam_material=L(KM + "/M_KolosBeam"), shadow_decal=L(KM + "/M_KolosShadow"), burn_decal=L(KM + "/M_KolosBurn"),
                horn=L(MUS + "/MUS_Kolos_Awakening"), song=L(MUS + "/MUS_Kolos_Battle"), engine_loop=snd("Engine_Loop"), core_loop=snd("Core_Loop"), beam_loop=snd("Beam_Loop"), impact_sounds=[snd("Impact_%d" % i) for i in (1, 2, 3)], rock_sound=snd("Rock"), grab_sound=snd("Grab"),
                whoosh_sound=snd("Whoosh"), steam_sound=snd("Steam"), roar_sound=snd("Roar"), burst_sound=snd("Burst"), clang_sound=snd("Clang"), core_hit_sound=snd("CoreHit"), card_time=35.6, short_from=33.6, eye_light=1500.0, furnace_light=5000.0, core_light=14000.0, exposure_gain=0.92)
    for k, v in vals.items(): d.set_editor_property(k, v)
    for k in ("slam_fx", "ring_mesh", "puffs", "horn", "song"): assert d.get_editor_property(k), k
    EAL.save_loaded_asset(d)
    # health, enemy and boss data
    for src, dst in (("DA_Vitals_Haddad", "DA_Vitals_Kolos"), ("DA_Enemy_Haddad", "DA_Enemy_Kolos")):
        if not EAL.does_asset_exist(KF + "/" + dst): EAL.duplicate_asset(HAD + src, KF + "/" + dst)
    vit = L(KF + "/DA_Vitals_Kolos"); vit.set_editor_property("max_health", 11000.0); vit.set_editor_property("max_armor", 0.0); vit.set_editor_property("armor_plate_count", 0); EAL.save_loaded_asset(vit)
    scene = bp(KF, "BP_KolosIntro", unreal.AegisKolosIntro, {}); ph = []
    for start, label, dmg, tr in ((1.0, "FAZ 1 - UYANIŞ", 1.0, 0.0), (.66, "FAZ 2 - ÖFKE", 1.1, 4.0), (.33, "FAZ 3 - ERİYEN GÖZLER", 1.2, 4.0)):
        q = unreal.AegisBossPhase()
        for k, v in dict(start_fraction=start, label=unreal.Text(label), speed_multiplier=1.0, damage_multiplier=dmg, attack_interval=2.0, transition_seconds=tr, attacks=[], adds_on_start=0).items(): q.set_editor_property(k, v)
        ph.append(q)
    b = asset(KF, "DA_Boss_Kolos", unreal.AegisBossData, unreal.DataAssetFactory())
    for k, v in dict(boss_name=unreal.Text("KOLOS"), title=unreal.Text("KIZIL KANYONUN UYUYAN DEVİ"), phases=ph, engage_radius=5600.0, intro_class=scene.generated_class(), intro_seconds=39.65, max_adds=0).items(): b.set_editor_property(k, v)
    EAL.save_loaded_asset(b)
    e = L(KF + "/DA_Enemy_Kolos")
    for k, v in dict(vitals=vit, boss=b, elite=False, can_be_staggered=False, can_be_glory_killed=False, hit_knockback=0.0).items(): e.set_editor_property(k, v)
    for k in ("character_mesh", "anim_class", "death_montage", "alert_sound", "attack_sound", "death_sound", "pain_sound"): e.set_editor_property(k, None)     # nothing human in it
    for k in ("armor_chip_meshes", "shed_plate_meshes"): e.set_editor_property(k, [])
    e.set_editor_property("ragdoll_on_death", False); EAL.save_loaded_asset(e)
    bp(KF, "BP_Boss_Kolos", unreal.AegisKolos, {"EnemyData": ref("DA_Enemy_Kolos"), "Data": ref("DA_Kolos")})
    print("KOLOS DATA", len(parts), "parts", len(vals["moves"]), "moves")
