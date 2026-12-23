# GDD §21.10 · sounds of SERAPHIM. Heaven here is bronze and air, no synthesiser: recorded bells and gongs, slowed, reversed and rung out in a hall
# under a wide choir (`chord`), recorded swishes for blade and wings, impacts from the CC0 packs in ThirdPartyLicenses/CC0_Sounds.md.
#   python -I Tools/Content/make_seraphim_sfx.py <folder with dl/ and x/> [name part]
# Writes Tools/Content/Audio/Seraphim/SFX_Seraph_*.wav; Tools/Content/setup_seraphim.py (step "sound") imports them.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "make_boss_sfx.py"), encoding="utf-8").read().split("# ---- Malik:")[0])
OUT = os.path.join(HERE, "Audio", "Seraphim"); rng = np.random.default_rng(2110)
BELL, BELL2, BELL3, GONG, GONG2 = "bell_01.ogg", "bell_02.ogg", "bell_03.ogg", "gong_01.ogg", "gong_02.ogg"
hall = lambda x, w=.3, s=2.6, d=7000: canyon(x, w, s, dark=d, tail=1.4)
st = lambda n: 2 ** (n / 12)


def fit(x, sec):
    n = int(sec * SR); return x[:n] if len(x) >= n else np.concatenate([x, np.zeros((n - len(x), 2))])


def chord(sec, notes, root=1.0, bright=5200):
    """a choir of many voices on "ah": every harmonic is a band as wide as an ensemble is out of tune, random phase (PADsynth), the formants of a sung vowel. root 1 = D4"""
    n = int(sec * SR); f = np.fft.rfftfreq(n, 1 / SR); out = np.zeros((n, 2)); form = lambda q: .10 + sum(g * np.exp(-((q - c) / w) ** 2) for c, w, g in ((620, 190, 1), (1120, 230, .75), (2650, 420, .28), (3500, 500, .16)))
    for k, g in notes:
        f0 = 293.66 * root * st(k); mag = np.zeros(len(f)); h = 1
        while h * f0 < min(bright, 7000) and h < 40:
            c = h * f0; w = c * .0075 + .8; i0, i1 = np.searchsorted(f, (c - 5 * w, c + 5 * w)); mag[i0:i1] += np.exp(-((f[i0:i1] - c) / w) ** 2) / np.sqrt(w) * form(c) / h ** .55; h += 1
        for ear in (0, 1):
            y = np.fft.irfft(mag * np.exp(2j * np.pi * rng.random(len(f))), n); out[:, ear] += g * y / np.sqrt(np.mean(y ** 2))
    return out / np.abs(out).max()


def flap(size=1.0, body=1.0):
    """one stroke of great wings: air pressed down, then many feathers"""
    L = [(0, .9 * body, sweep_noise(.5 * size, 420, 90, .9) * env(.5 * size, .10, .32)), (.02, .7 * body, boom(.4 * size, 85, 38, .07, .12)), (.03, .55, low(rate(load("swish-10.wav"), .42 / size), 1800))]
    L += [(.05 + .2 * size * rng.random(), rng.uniform(.10, .22), high(rate(load("swish-%d.wav" % rng.integers(1, 14)), rng.uniform(.8, 1.3)), 1400)) for _ in range(7)]
    return mix(.95 * size, *L)


t = T(1.9)
write("SFX_Seraph_Ignite", hall(mix(2.6, (0, .9, rate(load(BELL), .45)), (0, .7, rate(load("sfx100v2_metal_03.ogg"), 1.2)), (.02, .8, sweep_noise(.9, 260, 3400, .7) * env(.9, .5, .35)), (.10, .5, high(rate(load(BELL3), .55), 900)), (.05, .7, boom(.6, 60, 150, .2, .25)), (.25, .45, shape(chord(1.9, ((0, 1), (7, .8), (12, .6)), 1.0), .5, 1.0))), .3, 2.4), peak=.8)
hum = chord(6.6, ((-24, 1), (-17, .6), (-12, .6)), 1.0, 1500); h = T(6.6)
write("SFX_Seraph_Hum_Loop", loop(mix(6.6, (0, .8, hum * (.8 + .2 * np.sin(2 * np.pi * h / 2.2))[:, None]), (0, .22, band(noise(6.6), 900, 3200) * (.5 + .5 * np.sin(2 * np.pi * h / 1.1))[:, None] ** 2 * .5), (0, .35, low(noise(6.6), 110) * 2)), .6), peak=.5, looped=True)
write("SFX_Seraph_WingOpen", hall(mix(6.4, (0, .8, shape(rate(load(GONG2), 1.25)[::-1][-int(.95 * SR):], .5, .02)), (.92, 1.0, rate(load(GONG), .8)), (.92, 1.0, boom(1.3, 100, 32, .1, .42)), (.90, 1.0, flap(1.7, 1.2)), (1.0, .8, shape(chord(5.0, ((0, 1), (7, .9), (12, .8), (16, .6), (19, .5))), .7, 2.6)),
      *[(.95 + 1.5 * (i / 34) ** 1.25, .13 + .10 * rng.random(), high(rate(load("swish-%d.wav" % (1 + i % 13)), rng.uniform(1.0, 1.7)), 2000)) for i in range(34)], *[(1.0 + .11 * i, .14, high(rate(load(BELL3), st(k - 14)), 900)) for i, k in enumerate((0, 4, 7, 12, 16, 19))]), .34, 3.2), peak=.92)
write("SFX_Seraph_WingBeat", mix(1.0, (0, 1, flap())), peak=.62)
write("SFX_Seraph_Ascend", hall(mix(6.2, (0, 1.0, flap(1.8, 1.3)), (0, .7, boom(1.2, 90, 34, .12, .4)), (.1, .9, sweep_noise(4.6, 160, 950, .9) * env(4.6, 1.2, 2.6)), (1.15, .7, flap(1.4)), (2.1, .55, flap(1.4)), (.2, .9, shape(chord(5.6, ((-5, .8), (0, 1), (4, .7), (7, .9), (12, .6))), 1.6, 2.4))), .32, 3.0), peak=.88)
ch = T(1.5)
write("SFX_Seraph_Charge", hall(mix(1.9, (0, .9, sweep_noise(1.45, 300, 4200, .5) * (ch[:int(1.45 * SR)] / 1.45)[:, None] ** 1.5), (0, .8, shape(rate(load(GONG), .95)[::-1][-int(1.42 * SR):], .6, .02)), (0, .5, crackle(1.4, 70, 2600, 3) * (T(1.4) / 1.4)[:, None]), (0, .6, shape(chord(1.5, ((0, 1), (7, .8), (12, .7)), 1.0), 1.1, .08))), .16, 1.6), peak=.75)
write("SFX_Seraph_Wave", hall(mix(2.6, (0, 1.1, boom(.9, 150, 40, .07, .22)), (0, .7, rate(load(BELL), .4)), (0, .9, rate(load("swish-10.wav"), .6)), (0, .8, rate(load("explosion_01.ogg"), 1.0)[:int(1.4 * SR)]), (.02, .9, sweep_noise(1.6, 2600, 260, .7) * env(1.6, .02, 1.3)), (0, .4, crackle(.6, 260, 2000, 9) * np.exp(-T(.6) / .16)[:, None])), .28, 2.2), drive=1.4)
write("SFX_Seraph_Orb", mix(.55, (0, .9, boom(.2, 420, 110, .025, .05)), (0, .5, high(shape(rate(load(BELL3), .8), .001, .2)[:int(.4 * SR)] * np.exp(-T(.4) / .07)[:, None], 700)), (0, .7, rate(load("swish-9.wav"), 1.6)), (0, .5, sweep_noise(.22, 3200, 700, .6) * env(.22, .004, .2))), peak=.7)
write("SFX_Seraph_OrbHit", room(mix(.7, (0, .9, boom(.22, 240, 70, .03, .06)), (0, .6, rate(load("explosion_01.ogg"), 1.9)[:int(.5 * SR)]), (0, .5, high(rate(load("sfx100v2_glass_03.ogg"), 1.6), 1800)), (0, .5, crackle(.3, 300, 2200, 4) * np.exp(-T(.3) / .07)[:, None])), .16, .9), peak=.75)
write("SFX_Seraph_Swing", mix(.8, (0, 1, rate(load("swish-4.wav"), .72)), (0, .8, low(rate(load("swish-10.wav"), .6), 2400)), (.05, .22, high(rate(load(BELL3), .8), 1600)[:int(.6 * SR)]), (.03, .5, sweep_noise(.34, 700, 2100, .6) * env(.34, .12, .2))), peak=.78)
write("SFX_Seraph_Heavy", room(mix(1.2, (0, 1, rate(load("swish-10.wav"), .45)), (.04, .9, rate(load("swish-12.wav"), .55)), (.10, .36, high(rate(load(BELL), .6), 900)), (.02, .8, sweep_noise(.5, 300, 1500, .8) * env(.5, .2, .28)), (.05, .6, boom(.5, 110, 45, .08, .14))), .16, 1.0), peak=.85)
write("SFX_Seraph_DiveFall", hall(mix(1.6, (0, .8, sweep_noise(1.4, 700, 3600, .4) * (T(1.4) / 1.4)[:, None] ** 1.2), (0, .7, shape(rate(load(GONG2), 1.6)[::-1][-int(1.35 * SR):], .6, .02)), (0, .45, high(shape(rate(load(GONG), 1.05)[::-1][-int(1.3 * SR):], .7, .02), 900))), .14, 1.2), peak=.75)
write("SFX_Seraph_DiveHit", hall(mix(3.4, (0, 1.3, boom(1.4, 120, 30, .08, .36)), (0, 1, rate(load("bfh1_rock_breaking_01.ogg"), .5)), (0, .9, rate(load("cannon_04.ogg"), .55)), (0, .9, rate(load("metal_slam_01.ogg"), .8)), (.01, .8, rate(load(GONG), .9)), (.02, .8, rate(load("explosion_01.ogg"), .6)), (.12, .5, rate(load("bfh1_rock_breaking_03.ogg"), .7))), .28, 2.4), drive=1.7)
write("SFX_Seraph_Blink", hall(mix(1.5, (0, 1, sweep_noise(.7, 2600, 200, .8) * env(.7, .006, .62)), (0, .7, rate(load("swish-4.wav"), .6)), (0, .55, high(rate(load(BELL3), .7), 800)), (0, .6, boom(.35, 170, 50, .05, .1)), *[(.03 * i, .16, high(rate(load("swish-%d.wav" % (1 + i)), 1.5), 2400)) for i in range(8)]), .24, 1.6), peak=.82)
write("SFX_Seraph_Rain", hall(mix(4.6, (0, .9, shape(rate(load(GONG), .62), .01, 1.6)), (0, .8, boom(1.6, 80, 34, .2, .6)), (.05, 1, shape(chord(4.2, ((-12, .8), (-5, .8), (0, 1), (3, .8), (7, .8), (12, .5))), .35, 2.2)), (.1, .6, sweep_noise(2.6, 240, 1900, .8) * env(2.6, .9, 1.4))), .34, 3.0), peak=.9)
write("SFX_Seraph_RainFall", mix(1.3, (0, .5, high(rate(load(BELL2), .7), 900)[:int(.9 * SR)]), (.85, .8, shape(sweep_noise(.34, 900, 4200, .4), .28, .03))), peak=.5)
write("SFX_Seraph_RainHit", room(mix(1.1, (0, 1, boom(.5, 170, 48, .04, .12)), (0, .8, rate(load("bfh1_rock_breaking_02.ogg"), .9)), (0, .7, rate(load("sfx100v2_metal_hit_01.ogg"), .9)), (0, .5, high(rate(load(BELL), .5), 700)[:int(.9 * SR)]), (0, .5, crackle(.3, 260, 2400, 6) * np.exp(-T(.3) / .08)[:, None])), .18, 1.2), peak=.8)
write("SFX_Seraph_Throne", hall(mix(5.0, (0, .8, low(tile(rate(load("sfx100v2_loop_machine_03.ogg"), .45), 4.6), 700) * env(4.6, .5, 1.4)), (0, .8, shape(rate(load("bfh1_rock_breaking_01.ogg"), .3), .1, 1.0)), (.2, .7, shape(chord(4.4, ((-24, 1), (-17, .7), (-12, .7)), 1.0, 2600), 1.0, 2.0)), (3.7, .8, boom(.9, 80, 32, .1, .3))), .24, 2.2), peak=.8)
write("SFX_Seraph_Wind_Loop", loop(mix(9.0, (0, 1, sweep_noise(9.0, 260, 420, .9)), (0, .5, sweep_noise(9.0, 900, 620, .4) * (.5 + .5 * np.sin(2 * np.pi * T(9.0) / 4.5))[:, None]), (0, .5, low(noise(9.0), 140) * 1.6)), .8), peak=.5, looped=True)
