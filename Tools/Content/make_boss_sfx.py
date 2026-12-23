# GDD §21.8 · sounds of the boss signatures (crane, chain, ice, lightning, the Wolf), layered from the CC0 recordings listed in
# ThirdPartyLicenses/CC0_Sounds.md; lightning, wind and low tones are computed. Same helpers as make_kolos_sfx.py.
#   python -I Tools/Content/make_boss_sfx.py <folder with dl/ and x/> [name part]
# Writes Tools/Content/Audio/BossMoves/SFX_*.wav; Tools/Content/setup_boss_moves.py (step "sound") imports them.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "make_kolos_sfx.py"), encoding="utf-8").read().split("# ---- the fist:")[0])
OUT = os.path.join(HERE, "Audio", "BossMoves"); rng = np.random.default_rng(2108)
hiss = [load("steam hisses - Marker #%d.wav" % i) for i in (1, 2, 3, 4, 5)]
room = lambda x, w=.18, s=1.2, d=5200: canyon(x, w, s, dark=d, tail=.7)
def T(sec): return np.arange(int(sec * SR)) / SR
def env(sec, up, down): t = T(sec); return (np.minimum(1, t / up) * np.minimum(1, (sec - t) / down))[:, None]


def sweep_noise(sec, f0, f1, width=.5):
    """wind whose tone moves from f0 to f1"""
    n = noise(sec); out = np.zeros_like(n); K = 16; w = len(n) // K
    for i in range(K + 1):
        f = f0 * (f1 / f0) ** (i / K); c = i * w; a, b = max(0, c - w), min(len(n), c + w)
        if b - a < 64: continue
        k = 1 - np.abs(np.arange(a, b) - c) / w; out[a:b] += band(n, f * (1 - width / 2), min(f * (1 + width / 2), 22000))[a:b] * k[:, None]
    return out / np.abs(out).max()


def shards(sec, count, late=1.8, lo=.8, hi=1.6):
    L = []; names = ["bfh1_glass_falling_0%d.ogg" % i for i in (1, 2, 3, 4)] + ["sfx100v2_glass_0%d.ogg" % i for i in (1, 3, 4, 5, 6)]
    for i in range(count):
        at = max(0, sec - .7) * rng.random() ** late; p = rng.uniform(.3, 1); L.append((at, rng.uniform(.25, .8) * (1 - .6 * at / sec), rate(load(names[rng.integers(len(names))]), rng.uniform(lo, hi)) * np.array([p, 1.3 - p])))
    return mix(sec, *L)


def crackle(sec, dens=120, tone=3000, seed=1):
    """electric arc: a buzz of 100 Hz torn into sparks"""
    r = np.random.default_rng(seed); t = T(sec); n = len(t); g = np.zeros(n)
    for i in r.integers(0, n - 400, int(dens * sec)): m = r.integers(60, 400); g[i:i + m] += r.uniform(.2, 1) * np.exp(-np.arange(m) / (m / 5))
    hiss_ = r.standard_normal((n, 2)); buzz = np.sign(np.sin(2 * np.pi * 100 * t + .8 * np.sin(2 * np.pi * 7 * t))) * (.5 + .5 * np.sin(2 * np.pi * 50 * t) ** 8)
    return high(hiss_ * np.minimum(1.4, g)[:, None], tone) * 1.1 + band(np.stack([buzz, np.roll(buzz, 300)], 1), 160, 2600) * .34 + band(hiss_ * np.minimum(1, g)[:, None], 600, 2400) * .5


# ---- Malik: crane motor, brake let go, container on concrete, chain, barrel round the head
write("SFX_Crane_Move", mix(3.4, (0, .8, shape(tile(rate(load("sfx100v2_loop_machine_03.ogg"), .7), 3.4), .25, .7)), (0, .5, shape(low(tile(rate(load("steamboat_engine.wav"), .8), 3.4), 1400), .3, .8)), (.1, .4, shape(tile(rate(load("metal_spring_01.ogg"), .4), 3.0), .2, .8)),
                               (0, .7, rate(load("metal_hit_04.ogg"), .6)), (1.4, .4, rate(load("bfh1_metal_hit_02.ogg"), .5))), peak=.7)
write("SFX_Crane_Release", room(mix(1.3, (0, 1, rate(load("metal_slam_01.ogg"), .75)), (0, .7, rate(load("sfx100v2_metal_hit_01.ogg"), .7)), (.03, .7, shape(rate(hiss[2], 1.0), .005, .3)[:int(.9 * SR)]), (.06, .5, rate(load("metal_spring_02.ogg"), .7))), .2), drive=1.5)
write("SFX_Container_Crash", canyon(mix(3.4, (0, 1.2, boom(1.3, 105, 30, .09, .34)), (0, 1, rate(load("metal_slam_01.ogg"), .42)), (0, .9, rate(load("bang_03.ogg"), .55)), (.01, .8, rate(load("metal_sheet_03.ogg"), .45)), (.02, .75, rate(load("cannon_02.ogg"), .6)),
                                           (.09, .7, rate(load("bfh1_metal_falling_01.ogg"), .55)), (.35, .5, rate(load("bfh1_metal_falling_04.ogg"), .5)), (.05, .6, rate(load("bfh1_metal_hit_05.ogg"), .4)), (.12, .45, rubble(2.6, 9, .6, 1.2))), .3, 2.2, 3000), drive=2.2)
write("SFX_Malik_Chain", mix(1.5, *[(at, g, rate(load(n), r)) for at, g, n, r in ((0, .9, "metal_05.ogg", .8), (.07, .7, "keys_03.ogg", .55), (.2, .7, "keys_05.ogg", .5), (.36, .7, "metal_08.ogg", .8), (.5, .6, "keys_02.ogg", .5), (.72, .6, "metal_11.ogg", .7), (.86, .4, "keys_06.ogg", .5))]), drive=1.4, peak=.8)
t = T(.62); write("SFX_Malik_Swing", mix(.7, (0, 1, sweep_noise(.62, 240, 520, .9) * (np.sin(np.pi * t / .62) ** 2)[:, None]), (.05, .8, low(rate(load("swish-10.wav"), .42), 2600)), (.06, .3, rate(load("keys_05.ogg"), .6))), peak=.8)

# ---- Frost: the cold gathers, the wall runs, spikes break out of the floor, his fist on the ice
write("SFX_Frost_Charge", mix(1.35, (0, .9, sweep_noise(1.3, 320, 2600, .5) * (T(1.3) / 1.3)[:, None] ** 1.6), (0, .5, shape(rate(load("gong_02.ogg"), 1.9)[::-1][-int(1.3 * SR):], .4, .05)), (.1, .5, shards(1.2, 9, .6, 1.3, 2.2)), (0, .4, shape(low(noise(1.3), 160) * 3, .8, .1))), peak=.8)
write("SFX_Frost_Wave", canyon(mix(2.7, (0, .9, boom(.9, 120, 40, .08, .24)), (0, .8, rate(load("cannon_04.ogg"), .7)), (0, .9, sweep_noise(2.4, 1800, 420, .8) * env(2.4, .03, 1.8)), (.02, .9, rate(load("bfh1_glass_breaking_03.ogg"), .55)), (.18, .8, rate(load("bfh1_glass_breaking_05.ogg"), .6)),
                                       (.42, .7, rate(load("bfh1_glass_breaking_02.ogg"), .52)), (.05, .9, shards(2.5, 30, 1.2, .7, 1.4)), (.05, .5, rate(load("bfh1_rock_breaking_02.ogg"), .8))), .22, 1.8, 6000), drive=1.6)
write("SFX_Frost_Spike", room(mix(1.2, (0, .7, boom(.3, 180, 60, .04, .08)), (0, .9, rate(load("bfh1_rock_breaking_01.ogg"), 1.0)), (0, .9, rate(load("bfh1_glass_breaking_01.ogg"), .7)), (.02, .6, rate(load("bfh1_glass_breaking_06.ogg"), .85)), (.04, .7, shards(1.0, 8))), .15), drive=1.5)
write("SFX_Frost_Slam", canyon(mix(1.8, (0, 1.1, boom(.9, 110, 34, .07, .22)), (0, .9, rate(load("bfh1_metal_hit_04.ogg"), .5)), (0, .8, rate(load("cannon_02.ogg"), .75)), (.02, .8, rate(load("bfh1_glass_breaking_04.ogg"), .6)), (.05, .6, shards(1.5, 12))), .2, 1.6), drive=1.8)
# ---- the player in the ice: it closes, a crack per blow, it bursts; the cold sings
write("SFX_Ice_Close", room(mix(1.7, (0, .9, sweep_noise(1.1, 3800, 700, .6) * env(1.1, .02, .9)), (0, .8, rate(load("sfx100v2_glass_02.ogg"), .8)), (.05, .9, rate(load("bfh1_glass_breaking_04.ogg"), 1.3)), (.16, .7, shards(1.2, 16, .8, 1.2, 2.2)), (.08, .8, shape(tile(rate(load("wood_cracking_02.ogg"), 1.3), 1.0), .01, .6)), (0, .5, boom(.4, 150, 60, .05, .1))), .15), drive=1.4)
write("SFX_Ice_Crack", room(mix(.95, (0, .9, boom(.22, 210, 80, .03, .06)), (0, 1, rate(load("sfx100v2_hit_02.ogg"), .8)), (0, .9, rate(load("bfh1_glass_hit_01.ogg"), .6)), (.008, 1, rate(load("bfh1_rock_hit_01.ogg"), 1.1)), (.01, .8, rate(load("wood_cracking_03.ogg"), 1.2)), (.05, .6, shards(.8, 6, 1, 1.2, 2))), .12), drive=1.7)
write("SFX_Ice_Burst", room(mix(2.2, (0, 1, boom(.5, 170, 48, .05, .12)), (0, 1, rate(load("bfh1_glass_breaking_06.ogg"), .75)), (0, .9, rate(load("bfh1_glass_breaking_02.ogg"), .9)), (.01, .8, rate(load("bfh1_rock_breaking_01.ogg"), 1.1)), (.03, .7, rate(load("Chunky_Explosion.mp3"), 1.5)), (.05, 1, shards(2.0, 34, 1.7, .8, 1.8))), .18), drive=1.8)
t = T(6.6); sing = sum(np.sin(2 * np.pi * f * t + p) * (.6 + .4 * np.sin(2 * np.pi * v * t + p)) for f, p, v in ((1244, 0, .31), (1867, 1, .23), (2490, 2, .41), (311, 3, .19)))
write("SFX_Ice_Cold_Loop", loop(mix(6.6, (0, .16, np.stack([sing, np.roll(sing, 900)], 1) / 4), (0, .5, band(noise(6.6), 300, 900) * (.6 + .4 * np.sin(2 * np.pi * t / 3.3))[:, None]), (0, .5, low(noise(6.6), 130) * 2.2)), .6), peak=.5, looped=True)

# ---- twins
write("SFX_Arc_Charge", mix(1.25, (0, .8, crackle(1.2, 60, 2500, 3) * (T(1.2) / 1.2)[:, None] ** 1.4), (0, .8, np.stack([np.sin(2 * np.pi * np.cumsum(90 + 420 * (T(1.2) / 1.2) ** 2) / SR)] * 2, 1) * .5 * (T(1.2) / 1.2)[:, None]), (0, .4, sweep_noise(1.2, 300, 1800, .4) * (T(1.2) / 1.2)[:, None])), peak=.75)
write("SFX_Arc_Loop", loop(mix(4.6, (0, 1, crackle(4.6, 150, 2600, 5)), (0, .5, low(noise(4.6), 220))), .4), peak=.6, looped=True)
write("SFX_Arc_Zap", room(mix(1.0, (0, .9, boom(.25, 240, 70, .03, .07)), (0, 1.2, crackle(.7, 420, 1800, 7) * np.exp(-T(.7) / .16)[:, None]), (0, .8, rate(load("explosion_01.ogg"), 1.3)), (0, .7, rate(load("sfx100v2_hit_01.ogg"), 1.1))), .14), drive=1.9)
write("SFX_Twin_Take", canyon(mix(2.2, (0, 1.1, boom(1.0, 130, 36, .08, .26)), (0, .9, rate(load("metal_slam_01.ogg"), .6)), (0, .9, rate(load("sfx100v2_thunder_01.ogg"), 1.5)[:int(2 * SR)]), (0, 1, crackle(1.6, 260, 1800, 9) * np.exp(-T(1.6) / .5)[:, None]), (.02, .5, rate(load("bfh1_metal_hit_02.ogg"), .7))), .25, 1.8), drive=1.9)

# ---- the Wolf: gone in smoke, there again, the knife, a false image, the landing, breath through the teeth
write("SFX_Wolf_Vanish", room(mix(1.1, (0, 1, sweep_noise(.8, 1500, 180, .8) * env(.8, .01, .7)), (0, .7, rate(load("swish-4.wav"), .6)), (0, .7, low(rate(load("sfx100v2_air_02.ogg"), .9), 3000)), (0, .7, boom(.35, 120, 46, .05, .1))), .16), peak=.85)
write("SFX_Wolf_Appear", room(mix(.8, (0, 1, sweep_noise(.42, 200, 1700, .8) * env(.42, .36, .04)), (.36, .8, boom(.3, 130, 50, .04, .08)), (.34, .7, rate(load("swish-9.wav"), .8))), .16), peak=.85)
t = T(.9); ringk = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((3150, .32), (4720, .2), (7030, .13), (1980, .1)))
write("SFX_Wolf_Knife", mix(.95, (0, .35, np.stack([ringk, np.roll(ringk, 40)], 1) * np.minimum(1, t / .02)[:, None]), (0, .7, high(shape(rate(load("sfx100v2_metal_03.ogg"), 1.4), .003, .3), 1500)), (0, .6, high(sweep_noise(.25, 2500, 7000, .5), 1500) * env(.25, .1, .1))), peak=.7)
write("SFX_Wolf_Image", mix(.9, (0, 1, sweep_noise(.7, 1100, 260, .9) * env(.7, .005, .65)), (0, .5, rate(load("swish-12.wav"), .7)), (0, .35, high(shards(.5, 4, 1, 1.8, 2.6), 2500))), peak=.7)
write("SFX_Wolf_Land", canyon(mix(1.9, (0, 1.1, boom(.8, 120, 36, .06, .2)), (0, .9, rate(load("bfh1_rock_breaking_03.ogg"), .7)), (0, .8, rate(load("cannon_04.ogg"), .85)), (0, .5, high(rate(load("sfx100v2_metal_hit_02.ogg"), 1.0), 900)), (.08, .6, rubble(1.6, 8, .7, 1.3))), .2, 1.4), drive=1.9)
t = T(1.1); f = 78 + 14 * np.sin(2 * np.pi * 1.4 * t) - 22 * t; rough = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(f) / SR + 1.8 * np.sin(2 * np.pi * 27 * t))) * (.7 + .3 * np.sin(2 * np.pi * 31 * t))
write("SFX_Wolf_Growl", room(mix(1.2, (0, .8, band(np.stack([rough, np.roll(rough, 200)], 1), 90, 900) * env(1.1, .12, .5)), (0, .3, band(noise(1.1), 500, 1900) * env(1.1, .1, .6) * (.5 + .5 * np.sin(2 * np.pi * 27 * t))[:, None])), .15), drive=1.5, peak=.75)
