# GDD §21.11 · sounds of the light puzzle in the temple of Chapter 3: heavy stone that turns, an eye that takes fire, a mirror that climbs out of the floor.
# Mixed from recordings of the CC0 packs in ThirdPartyLicenses/CC0_Sounds.md.
#   python -I Tools/Content/make_temple_sfx.py <folder with dl/ and x/> [name part]
# Writes Tools/Content/Audio/Ch3/SFX_*.wav; Tools/Content/setup_ch3_data.py (part "sounds") imports them.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "make_boss_sfx.py"), encoding="utf-8").read().split("# ---- Malik:")[0])
OUT = os.path.join(HERE, "Audio", "Ch3"); rng = np.random.default_rng(2111)
hall = lambda x, w=.25, s=2.2, d=5200: canyon(x, w, s, dark=d, tail=1.2)


def rub(sec, grains, lo=.5, hi=.95):
    """stone on stone: many short pieces of dropped and rolling stones, close together, under a low rumble"""
    st = [load("sfx100v2_stones_0%d.ogg" % i) for i in (1, 2, 3)] + [load("rolling.ogg")]
    L = [(rng.uniform(0, sec - .3), rng.uniform(.12, .5), rate(st[rng.integers(0, 4)], rng.uniform(lo, hi))) for _ in range(grains)]
    return mix(sec, *L)


t = T(4.0)
write("SFX_Mirror_Grind_Loop", loop(mix(4.0, (0, 2.0, band(rub(4.0, 90, .8, 1.5), 350, 5200)), (0, .4, low(tile(rate(load("move_boulder_0.ogg"), .55), 4.0), 1100)), (0, .3, band(noise(4.0), 160, 700) * (.55 + .45 * np.sin(2 * np.pi * t * 5.0) * np.sin(2 * np.pi * t * 1.75))[:, None])), .5), peak=.6)
write("SFX_Sun_Eye", hall(mix(3.4, (0, .8, sweep_noise(.55, 300, 2600, .8) * env(.55, .42, .13)), (.42, .45, boom(1.4, 95, 34, .1, .5)), (.42, 1.0, high(rate(load("gong_01.ogg"), 1.5), 120)), (.42, .5, rate(load("bell_02.ogg"), .75)),
      (.45, .9, sweep_noise(1.8, 1900, 320, .8) * env(1.8, .04, .9)), (.5, .25, rub(1.4, 14, .8, 1.3)))), peak=.85)
