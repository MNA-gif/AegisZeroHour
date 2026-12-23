"""GDD 21.12 - what a bullet sounds like in every surface, and the blasts of the shock grenade and the singularity. Only CC0 recordings
(ThirdPartyLicenses/CC0_Sounds.md), cut and layered: python make_impact_sfx.py <folder with the unpacked packs>
-> Tools/Content/Audio/Impacts/SFX_Impact_<Surface>_<n>.wav, SFX_Blast_*.wav (48 kHz mono)."""
import os, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SRC, OUT, SR = sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "Impacts"), 48000
A, M, B, S2, G, F = "100-CC0-SFX_0/", "100-CC0-wood-metal-SFX/", "sfx_breaking_and_falling/bfh1_", "sfx_100_v2/sfx100v2_", "25-CC0-bang-sfx/", "sci-fi-sfx/"
rng = np.random.default_rng(21)
CACHE = {}


def load(name):
    if name not in CACHE:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(SRC, name + ".ogg"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        CACHE[name] = np.frombuffer(raw, np.float32).astype(np.float64)
    return CACHE[name]


def band(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, "highpass", fs=SR, output="sos"), x)
    if hi: x = sosfilt(butter(o, min(hi, SR * .47), "lowpass", fs=SR, output="sos"), x)
    return x


def piece(name, length, pitch=1.0, lo=None, hi=None, gain=1.0, decay=None, skip=0.0):
    """From the hardest attack on: resampled, filtered, faded away, peak = gain."""
    x = load(name); w = int(SR * .004); env = np.convolve(np.abs(x), np.ones(w) / w, "same"); rise = env[w:] - env[:-w]
    i = max(0, int(np.argmax(rise)) - int(.002 * SR) + int(skip * SR)); x = x[i:i + int((length * pitch + .05) * SR)]
    n = int(len(x) / pitch); x = np.interp(np.arange(n) * pitch, np.arange(len(x)), x)[:int(length * SR)]
    x = band(x, lo, hi); t = np.arange(len(x)) / SR; x = x * np.exp(-t / (decay or length / 3.2)); k = min(len(x), int(.012 * SR)); x[-k:] *= np.linspace(1, 0, k)
    return x / max(1e-6, np.abs(x).max()) * gain


def mix(*parts):
    """(delay s, samples)"""
    out = np.zeros(max(int(d * SR) + len(p) for d, p in parts))
    for d, p in parts: i = int(d * SR); out[i:i + len(p)] += p
    return out


def crack(gain, dur=.012, lo=1800):
    n = int(dur * 5 * SR); return band(rng.standard_normal(n) * np.exp(-np.arange(n) / (dur * SR)), lo, 11000) * gain * .12


def save(name, x, peak=.7, drive=1.6):
    x = np.tanh(x / max(1e-6, np.abs(x).max()) * drive); x = x / np.abs(x).max() * peak
    os.makedirs(OUT, exist_ok=True); wavfile.write(os.path.join(OUT, name + ".wav"), SR, (x * 32767).astype(np.int16)); rms = np.sqrt((x ** 2).mean())
    print("%-28s %.2f s  rms %.1f dB  centre %.0f Hz" % (name, len(x) / SR, 20 * np.log10(rms), (lambda f: (np.fft.rfftfreq(len(x), 1 / SR) * f).sum() / f.sum())(np.abs(np.fft.rfft(x)))))


r = lambda a, b: rng.uniform(a, b)
for n in range(4):
    i = n + 1
    save("SFX_Impact_Concrete_%d" % i, mix((0, crack(.8)), (0, piece(B + "rock_breaking_0%d" % (n % 3 + 1), .30, r(1.2, 1.6), 180, 9000, .9, .07)), (0, piece(G + "bang_0%d" % (n + 1), .12, r(1.5, 1.9), 120, 3500, .55, .03)),
                                           (r(.05, .09), piece(B + "rock_falling_0%d" % (n + 3), .42, r(1.3, 1.7), 900, None, .20, .16))))
    save("SFX_Impact_Metal_%d" % i, mix((0, crack(.9, .007, 2500)), (0, piece(B + "metal_hit_0%d" % (n + 1), .50, r(1.25, 1.7), 350, None, 1.0, .10)), (0, piece(M + "metal_hit_0%d" % (n + 1), .35, r(1.5, 2.1), 700, None, .5, .07)), (0, piece(G + "bang_0%d" % (n + 5), .08, 1.8, 150, 4000, .4, .02))))
    save("SFX_Impact_Wood_%d" % i, mix((0, crack(.55)), (0, piece(M + "wood_hit_0%d" % (n + 1), .24, r(1.2, 1.5), 140, 9000, 1.0, .06)), (0, piece(B + "wood_breaking_0%d" % (n + 1), .30, r(1.4, 1.9), 500, None, .55, .08))))
    save("SFX_Impact_Sand_%d" % i, mix((0, piece(S2 + "stones_0%d" % (n % 3 + 1), .30, r(.8, 1.0), 200, 4200, .7, .08)), (0, piece(B + "hit_0%d" % (n + 1), .16, r(.9, 1.1), 70, 1200, .9, .05)), (0, crack(.35, .035, 900))), .62)
    save("SFX_Impact_Snow_%d" % i, mix((0, piece(A + "paper_0%d" % (n + 1), .26, r(.7, .9), 350, 6000, .6, .07)), (0, piece(B + "hit_0%d" % (n + 5), .15, r(.85, 1.05), 70, 1000, .9, .045)), (0, crack(.3, .03, 1500))), .6)
    save("SFX_Impact_Ice_%d" % i, mix((0, crack(.8, .006, 3000)), (0, piece(B + "glass_hit_0%d" % (n % 2 + 1), .30, r(.8, 1.1), 700, None, .7, .07)), (0, piece(B + "rock_breaking_0%d" % (n % 3 + 1), .22, r(1.7, 2.1), 600, None, .7, .06)), (r(.05, .1), piece(B + "glass_falling_0%d" % (n + 1), .4, r(1.1, 1.4), 1800, None, .16, .16))))
    save("SFX_Impact_Glass_%d" % i, mix((0, crack(.7, .006, 3000)), (0, piece(B + "glass_breaking_0%d" % (n + 1), .55, r(1.0, 1.3), 500, None, 1.0, .15)), (r(.09, .14), piece(B + "glass_falling_0%d" % (n + 1), .5, r(.95, 1.2), 900, None, .3, .2))))
    save("SFX_Impact_Water_%d" % i, mix((0, piece(A + "splash_0%d" % (n % 2 + 1), .45, r(1.2, 1.7), 150, 9000, .9, .13)), (0, piece(A + "plop_0%d" % (n % 2 + 1), .16, r(.7, 1.1), 90, 3000, .7, .05)), (0, crack(.25, .02, 1500))), .62)
for n in range(2):
    save("SFX_Blast_Shock_%d" % (n + 1), mix((0, piece(G + "cannon_0%d" % (n + 1), 1.3, .95, 35, 6000, 1.0, .33)), (0, piece(F + "explosion_0%d" % (n + 1), 1.2, r(.9, 1.1), 200, None, .5, .3)), (.01, piece(F + "shoot_0%d" % (n + 1), .5, r(.55, .7), 500, None, .35, .14)),
                                            *[(.07 + .075 * k + r(0, .04), piece(S2 + "misc_%02d" % (3 + k), .07, r(1.4, 2.2), 2200, None, r(.10, .22), .02)) for k in range(6)]), .85, 2.0)
save("SFX_Blast_Singularity", mix((0, piece(A + "explosion", 2.4, .62, 28, 5000, 1.0, .65)), (0, piece(G + "cannon_04", 1.4, .7, 30, 3500, .8, .4)), (0, piece(F + "teleport_01", 1.2, .5, 250, None, .32, .4)), (.05, piece(S2 + "thunder_01", 2.2, .8, 60, 3500, .4, .8))), .9, 2.2)
save("SFX_Singularity_Open", mix((0, piece(F + "teleport_02", 1.4, .45, 90, 6000, .9, .5)), (0, piece(A + "gong_01", 1.6, .4, 40, 900, .7, .6))), .7)
save("SFX_Gravity_Wave", mix((0, piece(G + "cannon_03", 1.0, .8, 35, 2600, 1.0, .22)), (0, piece(F + "shoot_02", .7, .42, 120, 5000, .55, .2)), (.02, piece(S2 + "air_01", .9, .7, 200, 7000, .5, .25)), (.05, piece(F + "misc_04", .5, .7, 900, None, .16, .12))), .85, 2.0)
save("SFX_Gravity_Grab", mix((0, piece(F + "teleport_01", .7, .7, 100, 6000, .8, .22)), (0, piece(B + "hit_06", .25, .7, 40, 900, .8, .08))), .6)
save("SFX_Gravity_Throw", mix((0, piece(G + "cannon_05", .8, 1.0, 45, 4000, .9, .16)), (0, piece(F + "shoot_01", .5, .55, 200, 6000, .5, .14)), (0, piece(S2 + "air_02", .6, .9, 300, None, .4, .16))), .8, 1.8)
