"""GDD §10 Sound - footstep sets for the player, enemies and bosses, mixed from real recordings (Emrecan 22.12.2026).

Every step = heel contact (click + body) + ball of the foot 45-75 ms later + the surface, cut to its onset (no delay between
the foot and the sound) and mastered to one level, so all surfaces are equally clear. Eight variants per set.
Also the air loop of the jet glide. Sources and licences: ThirdPartyLicenses/CC0_Sounds.md.

Run (needs numpy and the "aud" decoder, both inside Blender):
  blender -b --factory-startup --python Tools/Content/make_footsteps.py -- <folder with the source recordings>
then Tools/Content/setup_footsteps.py in the editor.
"""
import glob, os, sys, wave
import aud
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[sys.argv.index("--") + 1]
OUT = os.path.join(HERE, "Audio", "Footsteps")
RATE = 48000
rng = np.random.default_rng(2212)
FILES = {os.path.splitext(os.path.basename(f))[0]: f for e in ("ogg", "wav", "flac", "mp3") for f in glob.glob(SRC + "/**/*." + e, recursive=True)}
CACHE = {}


def rec(name):
    """A recording: mono, 48 kHz, cut to its onset, peak 1."""
    if name not in CACHE:
        path = FILES.get(name) or os.path.join(OUT, name + ".wav")
        d = np.asarray(aud.Sound(path).resample(RATE, 2).data(), dtype=np.float64)
        m = d.mean(axis=1) if d.ndim > 1 else d
        env = np.sqrt(np.convolve(m * m, np.ones(96) / 96, "same"))
        on = max(0, int(np.argmax(env > env.max() * 0.12)) - 48)
        m = m[on:]
        CACHE[name] = m / (np.abs(m).max() + 1e-9)
    return CACHE[name].copy()


def pitch(x, p):
    return np.interp(np.arange(0, len(x) - 1, p), np.arange(len(x)), x)


def band(x, lo=0.0, hi=0.0, order=2):
    """Zero-phase Butterworth-shaped filter."""
    n = len(x) + 4096
    f = np.fft.rfftfreq(n, 1 / RATE)
    h = np.ones_like(f)
    if lo: h *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    if hi: h *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x, n) * h, n)[:len(x)]


def part(name, at=0.0, db=0.0, p=1.0, lo=0, hi=0, length=0.0, decay=0.0):
    x = pitch(rec(name), p * rng.uniform(0.97, 1.03))
    if length: x = x[:int(length * RATE)]
    if lo or hi: x = band(x, lo, hi)
    if decay: x = x * np.exp(-np.arange(len(x)) / (decay * RATE))
    x = x / (np.abs(x).max() + 1e-9) * 10 ** (db / 20)
    n = min(len(x), int(0.03 * RATE)); x[-n:] *= np.linspace(1, 0, n)
    n = min(len(x), 24); x[:n] *= np.linspace(0, 1, n)
    return int(at * RATE), x


def mix(length, *parts):
    out = np.zeros(int(length * RATE))
    for at, x in parts:
        n = min(len(x), len(out) - at)
        if n > 0: out[at:at + n] += x[:n]
    n = int(0.05 * RATE); out[-n:] *= np.linspace(1, 0, n) ** 2
    return out


def loud(x, win=0.05):
    n = int(win * RATE)
    return 10 * np.log10(np.convolve(band(x, 150) ** 2, np.ones(n) / n, "same").max() + 1e-12)   # sub bass does not count as loudness


def save(name, x, target, folder=OUT, peak=0.89):
    x = x * 10 ** ((target - loud(x)) / 20)
    k = 0.6
    x = np.where(np.abs(x) > k, np.sign(x) * (k + (peak - k) * np.tanh((np.abs(x) - k) / (peak - k))), x)
    with wave.open(os.path.join(folder, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    P = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / RATE)
    b = [100 * P[(f >= a) & (f < c)].sum() / P.sum() for a, c in ((0, 120), (120, 500), (500, 2000), (2000, 6000), (6000, 24000))]
    print("STEP %-26s %.2f s  loud %6.1f  peak %5.2f  bands %s" % (name, len(x) / RATE, loud(x), np.abs(x).max(), " ".join("%2.0f" % v for v in b)))


# ---------- source groups ----------
STONE = ["Fantozzi-Stone%s%d" % (s, i) for i in (1, 2, 3) for s in "LR"]
SAND = ["Fantozzi-Sand%s%d" % (s, i) for i in (1, 2, 3) for s in "LR"]
BODY = ["SFX_Footstep_BaseLayer_%02d" % i for i in (2, 3, 7, 9, 10, 11, 5, 6)]
TICK = ["metal_steps_%02d" % i for i in (3, 9, 10, 11, 7, 12, 23, 24)]
RING = ["SFX_Step_Metal_%02d" % i for i in (1, 2, 3, 6)]
SPLASH = ["SFX_Step_Splash_%02d" % i for i in range(1, 7)]
SNOW = ["Corsica_S-Walking_on_snow_covered_gravel_%02d" % i for i in (4, 10, 12, 9, 5, 14, 8, 7)]
WET = ["snow_step_wet-%02d" % i for i in (1, 2, 4, 5, 6, 7, 9, 3)]
WOOD = ["SFX_Step_Wood_%02d" % i for i in (1, 2, 3, 5, 6)]
FOLEY = ["Lyra_FoleyStep_%02d" % i for i in (1, 2, 3, 5, 7, 8, 9, 4)]
LAND = ["Lyra_Plyr_Land_Generic_%02d" % i for i in (1, 2, 3, 4)]
at = lambda g, i: g[i % len(g)]


def step(i, body_db=-3, click_db=-4, click_hi=6500, toe_db=-9, body_lo=55, extra=()):
    """Boot on hard ground: weight (body), heel click, then the ball of the foot."""
    toe = rng.uniform(0.050, 0.072)
    return [part(at(BODY, i), 0, body_db, 1.0, lo=body_lo, hi=1000, length=.26, decay=.11),
            part(at(STONE, i), 0, click_db, 0.92, lo=350, hi=click_hi, length=.22, decay=.07),
            part(at(STONE, i + 3), toe, toe_db, 0.98, lo=400, hi=click_hi * .8, length=.2, decay=.08), *extra]


def make():
    for i in range(8):
        n = i + 1
        save("SFX_Foot_Concrete_%02d" % n, mix(.34, *step(i)), -17)
        save("SFX_Foot_Metal_%02d" % n, mix(.42, *step(i, -4, -6, 5500, -11), part(at(TICK, i), 0, -4, .8, lo=140, hi=5000, length=.2),
                                             part(at(RING, i), .002, -8, .9, lo=180, hi=4500, length=.36, decay=.12)), -17)
        save("SFX_Foot_Wood_%02d" % n, mix(.38, *step(i, -5, -8, 4200, -13), part(at(WOOD, i), 0, -1, 1.1, lo=70, hi=2400, length=.3, decay=.1)), -17)
        save("SFX_Foot_Wet_%02d" % n, mix(.42, *step(i, -3, -5, 6000, -11), part(at(SPLASH, i), .006, -7, .95, lo=700, hi=9000, length=.36, decay=.14)), -17)
        save("SFX_Foot_Snow_%02d" % n, mix(.5, part(at(SNOW, i), 0, 0, 1.12, lo=90, hi=7000, length=.42, decay=.16), part(at(WET, i), .012, -5, 1.0, lo=900, hi=9000, length=.36, decay=.16),
                                            part(at(BODY, i), 0, -9, .85, lo=50, hi=500, length=.22, decay=.08)), -18)
        save("SFX_Foot_Sand_%02d" % n, mix(.42, part(at(SAND, i), 0, -1, .86, lo=200, hi=6500, length=.36, decay=.13), part(at(SAND, i + 2), rng.uniform(.06, .08), -8, .92, lo=300, hi=6000, length=.3, decay=.12),
                                            part(at(BODY, i), 0, -4, .85, lo=50, hi=500, length=.24, decay=.09)), -18)
        # Suit and gear of the player: cloth, straps, small plates moving with every step.
        save("SFX_Foot_Gear_%02d" % n, mix(.4, part(at(FOLEY, i), 0, 0, 1.05, lo=450, hi=10000, length=.38, decay=.2)), -27)
        # Big ones (tanks, bosses): mass first, then armour, then the ground giving way.
        save("SFX_Foot_Heavy_%02d" % n, mix(.8, part(at(LAND, i), 0, 0, .62, lo=32, hi=1400, length=.6, decay=.2), part(at(BODY, i), 0, -4, .6, lo=35, hi=1500, length=.5, decay=.18),
                                             part(at(STONE, i), .004, -9, .62, lo=250, hi=3500, length=.4, decay=.12), part(at(RING, i), .02, -12, .55, lo=110, hi=2600, length=.6, decay=.2),
                                             part(at(SAND, i), .05, -17, .7, lo=600, hi=5000, length=.5, decay=.2)), -14)
    for i in range(4):
        n = i + 1
        # Push-off: a short scuff with the gear. Landing: both feet, close together, plus the suit.
        save("SFX_Foot_Jump_%02d" % n, mix(.36, part(at(SAND, i), 0, -5, 1.15, lo=500, hi=6500, length=.16, decay=.05), part(at(BODY, i), 0, -4, 1.12, lo=70, hi=1800, length=.2, decay=.06),
                                            part(at(FOLEY, i + 2), .01, -5, 1.1, lo=450, hi=9000, length=.3, decay=.14)), -20)
        save("SFX_Foot_Land_%02d" % n, mix(.55, part(at(LAND, i), 0, 0, .92, lo=45, hi=3000, length=.35, decay=.13), part(at(STONE, i), 0, -5, .85, lo=300, hi=6000, length=.24, decay=.08),
                                            part(at(BODY, i + 1), .028, -5, .9, lo=50, hi=2400, length=.3, decay=.11), part(at(STONE, i + 2), .032, -9, .8, lo=350, hi=5000, length=.22, decay=.08),
                                            part(at(FOLEY, i), .02, -9, .95, lo=450, hi=9000, length=.45, decay=.2)), -14)
    # Jet glide: air rushing past the helmet with a soft low jet under it; the end is crossfaded into the start.
    wind, hiss = rec("SFX_Wind_Blizzard"), rec("SFX_Steam_Hiss")
    n, xf = int(4 * RATE), int(.8 * RATE)
    need = n + xf
    tile = lambda x: np.tile(x, need // len(x) + 1)[:need]
    g = np.random.default_rng(7).standard_normal(need)
    norm = lambda x: x / (np.sqrt((x * x).mean()) + 1e-9)
    f = np.arange(need) / RATE
    breath = 1 + .16 * np.sin(2 * np.pi * f * .5) + .08 * np.sin(2 * np.pi * f * 1.25)
    air = norm(band(tile(wind), 260, 2600)) * .55 + norm(band(g, 420, 1900, 1)) * .45 * breath + norm(band(tile(hiss), 2800, 7500)) * .13 + norm(band(g, 55, 130)) * .5
    t = np.linspace(0, np.pi / 2, xf)
    y = air[xf:n + xf].copy(); y[-xf:] = air[n:n + xf] * np.cos(t) + air[:xf] * np.sin(t)
    save("SFX_Jet_Glide_Loop", y, -20)


make()
