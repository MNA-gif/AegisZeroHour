# GDD §7.3 / §10 · Chapter 3 "Crimson Temple" music, ambience and sounds, made in code (no download, no licence).
# Run with a Python 3 that has numpy + scipy (outside the editor):  python Tools/Content/make_ch3_audio.py [name part]
#   Music/MUS_Ch3_Explore      throat singing: a low drone whose overtones whistle a melody over desert wind
#   Music/MUS_Ch3_Combat       same length and tempo (84 BPM, 16 bars): heavy industrial rhythm, growled low voice
#   Ambience/AMB_Ch3_Desert    wind over sand, far drills
#   Ch3/SFX_*                  storm, drill, stone, server and sea sounds; Tools/Content/setup_ch3_data.py imports them
import os
import sys
import numpy as np
from scipy.signal import lfilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ch2_music as M
from make_ch2_music import RATE, n, t, noise, band, low, high, env, place, reverb, stereo, write, saw, kick, taiko

BEAT = 60.0 / 84.0
BARS = 16
LENGTH = BARS * 4 * BEAT
rng = np.random.default_rng(303)


def sm(x, sec):
    """Moving average (running sum: a plain convolution takes minutes here)."""
    k = max(1, int(sec * RATE)); c = np.cumsum(np.pad(x, (k // 2 + 1, k - k // 2 - 1), "edge")); return np.concatenate([[c[k - 1]], c[k:] - c[:-k]])[:len(x)] / k


def loop(x, fade=0.5):
    f = n(fade); w = np.linspace(0, 1, f); y = x[:-f].copy(); w = w if x.ndim == 1 else w[:, None]
    y[:f] = x[:f] * np.sqrt(w) + x[-f:] * np.sqrt(1 - w); return y


def reso(x, f, bw):
    r = np.exp(-np.pi * bw / RATE); a = [1, -2 * r * np.cos(2 * np.pi * f / RATE), r * r]
    return lfilter([1 - r], a, x)


def throat(f0, sec, melody=(), growl=0.0, seed=0):
    """A sung low note (pulse train through a throat); melody = [(start, length, harmonic)] is the whistle on top."""
    r = np.random.default_rng(seed); tt = t(sec); L = len(tt)
    wob = sm(r.standard_normal(L), 0.09); wob /= np.abs(wob).max() + 1e-9
    f = f0 * (1 + 0.004 * np.sin(2 * np.pi * 5.1 * tt) + 0.006 * wob); ph = np.cumsum(f) / RATE
    x = np.zeros(L)
    for h in range(1, 34):
        x += np.sin(2 * np.pi * ph * h + h * h * 0.31) / h ** 0.75
    if growl:                                   # kargyraa: the false folds beat at half the pitch
        x *= 1 + growl * np.sign(np.sin(np.pi * ph)) * 0.5 + growl * 0.5 * np.sin(np.pi * ph)
    x += 0.10 * high(r.standard_normal(L), 900)
    v = reso(x, 330, 70) * 1.0 + reso(x, 620, 90) * 0.55 + reso(x, 2500, 220) * 0.12
    for s, d, h in melody:
        k = n(d); i = n(s); j = min(L, i + k); k = j - i
        if k <= 0: continue
        e = np.clip(np.minimum(np.arange(k) / n(0.12), (k - np.arange(k)) / n(0.18)), 0, 1)
        vib = 1 + 0.0035 * np.sin(2 * np.pi * 5.6 * t(d)[:k])
        w = np.sin(2 * np.pi * np.cumsum(f[i:j] * h * vib) / RATE) + 0.18 * np.sin(4 * np.pi * np.cumsum(f[i:j] * h * vib) / RATE)
        v[i:j] += (w * 0.12 + band(r.standard_normal(k), f0 * h * 0.97, f0 * h * 1.03, 2) * 0.05) * e * np.abs(v).max()
    return v / (np.abs(v).max() + 1e-9)


def wind(sec, lo, hi, seed, move=0.12):
    r = np.random.default_rng(seed); x = band(r.standard_normal(n(sec)), lo, hi, 2)
    g = sm(r.standard_normal(n(sec)), 1.1); g = (g - g.min()) / (g.max() - g.min())
    return x * (move + g ** 2)


def explore():
    L = np.zeros(n(LENGTH)); R = np.zeros(n(LENGTH)); f0 = 73.42
    tune = [(0, 6), (2, 8), (3, 9), (5, 8), (6, 9), (8, 12), (11, 10), (12, 9), (14, 8), (16, 9), (18, 10), (19, 9), (21, 8), (22, 6), (26, 8), (28, 9)]
    for k, start in enumerate((0, 32)):
        mel = [((b * 1.0) * BEAT, BEAT * 1.9, h) for b, h in tune]
        v = throat(f0, 30 * BEAT, mel, seed=k); e = np.clip(np.minimum(t(30 * BEAT) / 2.2, (30 * BEAT - t(30 * BEAT)) / 2.5), 0, 1)
        place(L, v * e * 0.50, start * BEAT); place(R, v * e * 0.50, start * BEAT + 0.011)
    for k, start in enumerate((8, 40)):          # a second, lower singer answers
        v = throat(f0 / 2 * 1.5, 18 * BEAT, (), 0.7, 10 + k); e = np.clip(np.minimum(t(18 * BEAT) / 3, (18 * BEAT - t(18 * BEAT)) / 3), 0, 1)
        place(L, v * e * 0.15, start * BEAT); place(R, v * e * 0.26, start * BEAT)
    d = low(saw(36.71, LENGTH, 0.003), 170); L += d * 0.30; R += d * 0.30
    for k in range(8):                           # frame drum, far away
        h = taiko(58) * (0.30 if k % 2 == 0 else 0.18); place(L, h, k * 8 * BEAT); place(R, h, k * 8 * BEAT + 0.02)
        if k % 2: place(R, taiko(74) * 0.12, (k * 8 + 1.5) * BEAT)
    L = reverb(L, 4.2, 11, 0.40); R = reverb(R, 4.2, 12, 0.40)
    w = loop(np.pad(wind(LENGTH + 0.5, 180, 900, 5), (0, 8)))[:n(LENGTH)]; w = np.resize(w, n(LENGTH))
    return stereo(L + w * 0.10, R + np.roll(w, 9000) * 0.10)


def anvil(f, sec=0.9):
    tt = t(sec); return sum(np.sin(2 * np.pi * f * a * tt) * np.exp(-tt * d) * g for a, d, g in ((1, 7, 1), (2.76, 11, 0.6), (5.4, 17, 0.4), (8.9, 25, 0.3))) + high(noise(sec), 2500) * np.exp(-tt * 60) * 0.8


def clank():
    tt = t(0.5); return band(noise(0.5), 700, 3400) * np.exp(-tt * 19) + anvil(410, 0.5) * 0.35


def combat():
    L = np.zeros(n(LENGTH)); R = np.zeros(n(LENGTH)); k = np.tanh(kick() * 2.6) * 0.8; a1, a2, c = anvil(300), anvil(224), clank(); press = np.tanh(low(noise(0.55), 420) * env(n(0.55), 0.01, 9) * 6)
    roots = [36.71, 36.71, 43.65, 32.70]; tt8 = t(BEAT / 2)
    for bar in range(BARS):
        b = bar * 4 * BEAT; root = roots[(bar // 4) % 4]
        for at in ((0, 0.75, 2, 2.5) if bar % 2 == 0 else (0, 0.75, 1.5, 2.5, 3.25)):
            place(L, k * 0.95, b + at * BEAT); place(R, k * 0.95, b + at * BEAT)
        for at in (1, 3):
            place(L, c * 0.62 + np.pad(press, (0, max(0, len(c) - len(press))))[:len(c)] * 0.4, b + at * BEAT); place(R, c * 0.55, b + at * BEAT + 0.006)
        place(R if bar % 2 else L, a1 * 0.24, b + 1.5 * BEAT); place(L if bar % 2 else R, a2 * 0.20, b + 3.5 * BEAT)
        if bar % 4 == 3:
            for s in range(6): d = taiko(62 + 9 * (s % 3)) * 0.6; place(L, d, b + (2 + s / 3) * BEAT); place(R, d, b + (2 + s / 3) * BEAT)
        for s in range(8):                       # a saw that bites on every eighth
            x = np.tanh(low(saw(root * (2 if s in (3, 6) else 1), BEAT / 2, 0.004), 620) * 3) * np.exp(-tt8 * 6) * (0.34 if s % 2 == 0 else 0.22)
            place(L, x, b + s * BEAT / 2); place(R, x, b + s * BEAT / 2)
    for s, d in ((0, 8), (16, 8), (32, 8), (48, 8)):
        v = throat(73.42, d * BEAT, [(0, 2 * BEAT, 8), (2 * BEAT, 2 * BEAT, 9), (4 * BEAT, 3 * BEAT, 12)], 0.9, 40 + s); e = np.clip(np.minimum(t(d * BEAT) / 0.15, (d * BEAT - t(d * BEAT)) / 0.8), 0, 1)
        place(L, np.tanh(v * 1.8) * e * 0.34, s * BEAT); place(R, np.tanh(v * 1.8) * e * 0.34, s * BEAT + 0.009)
    return stereo(reverb(L, 1.4, 21, 0.18), reverb(R, 1.4, 22, 0.18))


def desert():
    s = 36.0; L, R = wind(s, 120, 700, 61) + wind(s, 700, 2600, 62) * 0.35, wind(s, 120, 700, 63) + wind(s, 700, 2600, 64) * 0.35
    hiss = wind(s, 4500, 11000, 65) * 0.10; tt = t(s); far = low(saw(41, s, 0.006) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.2 * tt)), 160) * 0.10
    return loop(stereo(L + hiss + far, R + np.roll(hiss, 7000) + far), 3)


def storm():
    s = 13.0; tt = t(s); x = wind(s, 90, 420, 71, 0.5) * 1.3 + wind(s, 500, 1900, 72, 0.35) + wind(s, 3500, 11000, 73, 0.4) * 0.55
    howl = band(noise(s), 380 , 520, 2) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.21 * tt)) * 1.4
    return loop(np.tanh((x + howl) * 0.9), 2)


def storm_warn():
    s = 6.5; tt = t(s); e = (tt / s) ** 1.7; x = (low(noise(s), 160) * 3 + band(noise(s), 200, 900) + high(noise(s), 4000) * 0.3) * e
    for a in (0.2, 2.2): place(x, np.sin(2 * np.pi * np.cumsum(180 + 26 * np.clip(t(1.7) * 3, 0, 1)) / RATE) * np.clip(np.minimum(t(1.7) / 0.2, (1.7 - t(1.7)) / 0.5), 0, 1) * 0.35, a)
    return x * np.clip((s - tt) / 0.5, 0, 1)


def drill():
    s = 5.0; tt = t(s); g = (tt * 7.5) % 1.0; grind = band(noise(s), 300, 2600) * (0.35 + 0.65 * np.exp(-g * 4)); m = np.tanh(saw(48, s, 0.01) * 2) * 0.5
    return loop(np.tanh(grind * 0.9 + low(m, 500) + low(noise(s), 120) * 1.6), 0.7)


def drill_hit():
    s = 0.8; tt = t(s); return np.tanh((band(noise(s), 200, 3800) * np.exp(-tt * 9) + kick()[:n(0.6)].sum() * 0 + np.sin(2 * np.pi * 62 * tt) * np.exp(-tt * 8)) * 2.2) + np.pad(anvil(180, 0.6) * 0.4, (0, n(s) - n(0.6)))


def stone(s, lvl=1.0, end=True):
    tt = t(s); g = sm(np.abs(rng.standard_normal(n(s))), 0.02); g = (g - g.min()) / (g.max() - g.min()); x = band(noise(s), 70, 900) * (0.25 + g ** 2) + low(noise(s), 90) * 1.6
    x *= np.clip(np.minimum(tt / 0.15, (s - tt) / 0.2), 0, 1) * lvl
    if end: place(x, low(noise(0.5), 260) * env(n(0.5), 0.002, 11) * 4.5, s - 0.55)
    return x


def lit():
    s = 2.2; tt = t(s); return sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((587, 2.0), (880, 2.4), (1174.7, 3.0), (1761, 4.0))) * np.clip(tt / 0.02, 0, 1) + high(noise(s), 6000) * np.exp(-tt * 6) * 0.12


def tower_hit():
    s = 0.7; tt = t(s); return np.sign(np.sin(2 * np.pi * (240 - 120 * tt) * tt)) * np.exp(-tt * 7) * 0.5 + band(noise(s), 1500, 8000) * np.exp(-tt * 14) * (np.sin(2 * np.pi * 47 * tt) > 0) + anvil(330, s) * 0.3


def download_done():
    x = np.zeros(n(2.0))
    for i, f in enumerate((440, 587, 740, 1175)): place(x, np.sin(2 * np.pi * f * t(0.9)) * np.exp(-t(0.9) * 4) + 0.3 * np.sin(4 * np.pi * f * t(0.9)) * np.exp(-t(0.9) * 7), 0.11 * i)
    return x


def dive():
    s = 1.6; tt = t(s); return np.tanh(low(noise(s), 240) * np.exp(-tt * 3) * 5 + high(noise(s), 2500) * np.exp(-((tt - 0.35) / 0.3) ** 2) * 0.7 + np.sin(2 * np.pi * np.cumsum(70 - 26 * tt) / RATE) * np.exp(-tt * 2))


def wave():
    s = 4.0; tt = t(s); return loop(np.tanh(low(noise(s), 110) * 4 + band(noise(s), 900, 6000) * 0.35 * (0.6 + 0.4 * np.sin(2 * np.pi * 5 * tt)) + low(saw(39, s, 0.01), 200) * 0.6), 0.6)


def collapse():
    s = 3.0; x = low(noise(s), 200) * env(n(s), 0.02, 1.7) * 2.5
    for _ in range(26): place(x[:], (anvil(rng.uniform(140, 520), 0.6) * 0.35 + clank()[:n(0.5)].sum() * 0) * rng.uniform(0.3, 1), min(2.3, rng.exponential(0.6)))
    return np.tanh(x)[:n(s)]


def torch_out():
    s = 0.9; tt = t(s); return band(noise(s), 700, 5200) * np.exp(-tt * 5.5) * np.clip(tt / 0.01, 0, 1) + low(noise(s), 300) * np.exp(-tt * 22) * 2


def lock():
    s = 2.4; x = np.zeros(n(s))
    for a in (0.1, 0.32, 0.55, 0.95, 1.2, 1.32, 1.9): place(x, high(noise(0.05), 2200) * env(n(0.05), 0.0004, 90) + np.sin(2 * np.pi * rng.uniform(900, 1700) * t(0.05)) * env(n(0.05), 0.001, 60) * 0.5, a)
    place(x, clank() * 0.8, 1.88); return x


def vault_open():
    s = 2.4; tt = t(s); x = high(noise(s), 1500) * np.exp(-tt * 1.9) * np.clip(tt / 0.05, 0, 1) * 0.6 + np.sin(2 * np.pi * np.cumsum(90 + 40 * tt) / RATE) * 0.3 * np.clip((s - tt) / 0.3, 0, 1); place(x, clank(), 0.0); place(x, kick() * 0.8, 1.75); return x


def holo():
    s = 3.2; tt = t(s); gate = (np.repeat(rng.random(int(s * 18) + 2), int(RATE / 18) + 1)[:len(tt)] > 0.28) * 1.0
    voice = sum(reso(np.sign(np.sin(2 * np.pi * np.cumsum(118 + 14 * np.sin(2 * np.pi * 1.7 * tt)) / RATE)) * (sm(rng.standard_normal(len(tt)), 0.06) > 0), f, 90) for f in (520, 1150, 2300))
    return (band(voice, 350, 3000) * 0.9 / (np.abs(voice).max() + 1e-9) + band(noise(s), 900, 7000) * 0.10) * sm(gate, 0.004) * np.clip((3.0 - tt) / 0.01, 0, 1)


def sea():
    s = 17.0; tt = t(s); x = wind(s, 60, 380, 81, 0.35) * 1.5 + wind(s, 500, 3000, 82, 0.25) * 0.8
    for a in np.arange(0.7, 14.5, 2.75): place(x, (band(noise(2.4), 250, 5200) * np.clip(t(2.4) / 0.22, 0, 1) * np.exp(-t(2.4) * 2.1) + low(noise(2.4), 130) * np.exp(-t(2.4) * 4) * 2.4) * rng.uniform(0.7, 1.15), a + rng.uniform(-0.3, 0.3))
    return loop(np.tanh(x * 0.8), 2)


def engine():
    s = 4.0; tt = t(s); return loop(np.tanh(low(saw(58, s, 0.008) + saw(87, s, 0.006) * 0.6, 700) * 1.6 * (0.8 + 0.2 * np.sin(2 * np.pi * 14.5 * tt)) + low(noise(s), 300) * 0.8), 0.6)


def thunder():
    s = 5.0; tt = t(s); r = sm(np.abs(rng.standard_normal(n(s))), 0.08); r = (r - r.min()) / (r.max() - r.min()); return np.tanh((low(noise(s), 150) * (0.3 + r) * np.exp(-tt * 0.9) * 5 + band(noise(s), 200, 2600) * np.exp(-tt * 6) * 1.3) * np.clip(tt / 0.01, 0, 1)) * np.clip((s - tt) / 0.8, 0, 1)


def pull():
    s = 2.6; tt = t(s); f = 90 + 340 * (tt / s) ** 1.4; return (np.sin(2 * np.pi * np.cumsum(f) / RATE) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / RATE)) * np.clip(np.minimum(tt / 0.3, (s - tt) / 0.5), 0, 1) * (0.75 + 0.25 * np.sin(2 * np.pi * 21 * tt))


def servers():
    s = 6.0; tt = t(s); return loop(low(noise(s), 420) * 0.8 + band(noise(s), 1800, 5200) * 0.16 + sum(np.sin(2 * np.pi * f * tt) for f in (100, 200, 301, 1204)) * 0.10, 0.8)


JOBS = [("Audio/Music", "MUS_Ch3_Explore", explore, 0.85), ("Audio/Music", "MUS_Ch3_Combat", combat, 0.89), ("Audio/Ambience", "AMB_Ch3_Desert", desert, 0.8)] + [("Audio/Ch3", "SFX_" + a, f, p) for a, f, p in (
    ("Sandstorm_Loop", storm, 0.85), ("Sandstorm_Warning", storm_warn, 0.85), ("Drill_Loop", drill, 0.8), ("Drill_Hit", drill_hit, 0.9), ("Mirror_Turn", lambda: stone(0.75, 0.8, False), 0.7), ("Mirror_Lit", lit, 0.6),
    ("Seal_Open", lambda: stone(5.2), 0.9), ("Tower_Hit", tower_hit, 0.8), ("Download_Done", download_done, 0.7), ("Colossus_Dive", dive, 0.9), ("Sand_Wave_Loop", wave, 0.85), ("Scaffold_Collapse", collapse, 0.9),
    ("Torch_Out", torch_out, 0.7), ("Vault_Lock", lock, 0.6), ("Vault_Open", vault_open, 0.8), ("Holo_Record", holo, 0.6), ("Sea_Storm_Loop", sea, 0.85), ("Boat_Engine_Loop", engine, 0.7), ("Thunder", thunder, 0.9), ("Vektor_Pull", pull, 0.6), ("Server_Hum_Loop", servers, 0.6))]
if __name__ == "__main__":
    for folder, name, make, peak in JOBS:
        if len(sys.argv) < 2 or sys.argv[1] in name:
            write(folder, name, make(), peak)
