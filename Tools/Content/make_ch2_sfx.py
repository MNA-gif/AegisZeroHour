# GDD §7.2 Chapter 2 · procedural SFX for the White Silence mechanics (no download, no licence). Run with any Python 3
# that has numpy + scipy (outside the editor):  python Tools/Content/make_ch2_sfx.py
#   SFX_Ice_Freeze       nitrogen frost creeping over a body: crackle + rising glassy shimmer
#   SFX_Ice_Shatter      frozen enemy shattering: sharp glass crack + tinkling shards + low thud
#   SFX_Nitrogen_Burst   tank bursting: metal pop + long cold hiss
#   SFX_Laser_Off        laser strip switching off: falling buzz + relay click
#   SFX_Laser_Hum        loop: electric hum of a live laser grid
#   SFX_Door_Open        heavy security door sinking: latch clank + hydraulic slide + stop thump
#   SFX_Elevator_Hum     loop: freight elevator motor and cable rattle
#   SFX_Wind_Blizzard    loop: arctic wind for the snowfield
# Writes 16-bit mono 44.1 kHz WAVs to Tools/Content/Audio/Ch2/; Tools/Content/setup_ch2_mechanics.py imports them.
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "Ch2")
rng = np.random.default_rng(1712)


def t(sec):
    return np.arange(int(sec * RATE)) / RATE


def noise(sec):
    return rng.standard_normal(int(sec * RATE))


def band(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=RATE, output="sos"), x)


def low(x, f, order=4):
    return sosfilt(butter(order, f, "lowpass", fs=RATE, output="sos"), x)


def high(x, f, order=4):
    return sosfilt(butter(order, f, "highpass", fs=RATE, output="sos"), x)


def env(n, attack, decay):
    tt = np.arange(n) / RATE
    a = np.clip(tt / max(attack, 1e-4), 0, 1)
    return a * np.exp(-tt * decay)


def place(dst, src, at):
    i = int(at * RATE)
    j = min(len(dst), i + len(src))
    if i < len(dst):
        dst[i:j] += src[: j - i]


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def loopable(x, fade=0.25):
    """Crossfade the tail into the head so the loop has no click."""
    f = int(fade * RATE)
    head, tail = x[:f].copy(), x[-f:].copy()
    w = np.linspace(0, 1, f)
    x = x[:-f].copy()
    x[:f] = head * w + tail * (1 - w)
    return x


def write(name, x):
    os.makedirs(OUT, exist_ok=True)
    wavfile.write(os.path.join(OUT, name + ".wav"), RATE, (norm(x) * 32767).astype(np.int16))
    print("wrote", name, "%.2f s" % (len(x) / RATE))


def crackles(sec, count, lo, hi, decay, gain=1.0, spread=1.0):
    out = np.zeros(int(sec * RATE))
    for _ in range(count):
        c = band(noise(0.03), lo, hi) * env(int(0.03 * RATE), 0.0004, decay) * rng.uniform(0.3, 1.0) * gain
        place(out, c, rng.uniform(0, sec * spread - 0.03))
    return out


def tinkle(sec, count, at0=0.0):
    out = np.zeros(int(sec * RATE))
    for _ in range(count):
        f = rng.uniform(2500, 7500)
        d = rng.uniform(0.05, 0.25)
        tt = t(d)
        s = np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(25, 60)) + 0.5 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 80)
        place(out, s * rng.uniform(0.15, 0.6), at0 + rng.uniform(0, sec - at0 - d))
    return out


def ice_freeze():
    sec = 1.2
    x = crackles(sec, 90, 1800, 9000, 120, 0.8, 0.9)
    tt = t(sec)
    shimmer = sum(np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) for f in (2200, 3310, 4870, 6100)) * 0.05
    x += shimmer * np.clip(tt / sec, 0, 1) ** 2 * np.exp(-np.maximum(tt - 0.9, 0) * 12)
    x += high(noise(sec), 5000) * 0.05 * np.exp(-tt * 2)
    return x


def ice_shatter():
    sec = 1.6
    x = np.zeros(int(sec * RATE))
    crack = high(noise(0.08), 1200) * env(int(0.08 * RATE), 0.0002, 45)
    place(x, crack * 1.4, 0.0)
    place(x, crackles(0.25, 60, 2000, 12000, 90, 0.9), 0.005)
    place(x, tinkle(sec, 70, 0.02), 0.0)
    tt = t(0.4)
    thud = np.sin(2 * np.pi * (70 + 60 * np.exp(-tt * 20)) * tt) * np.exp(-tt * 10)
    place(x, thud * 0.9, 0.0)
    place(x, low(noise(0.6), 900) * env(int(0.6 * RATE), 0.01, 7) * 0.35, 0.05)
    return x


def nitrogen_burst():
    sec = 3.0
    x = np.zeros(int(sec * RATE))
    tt = t(0.25)
    pop = np.sin(2 * np.pi * (150 * np.exp(-tt * 18) + 45) * tt) * np.exp(-tt * 16)
    place(x, pop * 1.2, 0.0)
    place(x, band(noise(0.12), 500, 5000) * env(int(0.12 * RATE), 0.0005, 30), 0.0)
    tt = t(sec)
    hiss = high(noise(sec), 2500) * (np.clip(tt / 0.05, 0, 1) * np.exp(-tt * 1.1)) * 0.6
    hiss += band(noise(sec), 300, 1500) * np.exp(-tt * 2.0) * 0.4
    x += hiss
    x += crackles(sec, 40, 2500, 9000, 150, 0.35, 0.8)
    return x


def laser_off():
    sec = 0.9
    tt = t(sec)
    f = 120 * np.exp(-tt * 3.5) + 30
    ph = 2 * np.pi * np.cumsum(f) / RATE
    buzz = np.sign(np.sin(ph)) * 0.4 + np.sin(ph * 3) * 0.3
    x = low(buzz, 3000) * np.exp(-tt * 4)
    place(x, band(noise(0.02), 2000, 8000) * env(int(0.02 * RATE), 0.0002, 200) * 1.5, 0.0)
    return x


def laser_hum():
    sec = 4.25
    tt = t(sec)
    x = np.sin(2 * np.pi * 60 * tt) * 0.5 + np.sin(2 * np.pi * 120 * tt) * 0.3 + np.sin(2 * np.pi * 180 * tt) * 0.15
    x += band(noise(sec), 2000, 6000) * 0.04 * (1 + 0.5 * np.sin(2 * np.pi * 7 * tt))
    return loopable(x)


def door_open():
    sec = 2.4
    x = np.zeros(int(sec * RATE))
    tt = t(0.3)
    clank = (np.sin(2 * np.pi * 410 * tt) + 0.6 * np.sin(2 * np.pi * 1130 * tt)) * np.exp(-tt * 18)
    place(x, clank * 0.9, 0.0)
    place(x, band(noise(0.05), 1000, 6000) * env(int(0.05 * RATE), 0.0002, 70), 0.0)
    slide = band(noise(1.5), 200, 1200) * np.hanning(int(1.5 * RATE)) * 0.6
    tt = t(1.5)
    slide += np.sin(2 * np.pi * (90 + 20 * tt) * tt) * np.hanning(int(1.5 * RATE)) * 0.25
    place(x, slide, 0.25)
    tt = t(0.5)
    place(x, np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 12) * 1.0, 1.75)
    return x


def elevator_hum():
    sec = 5.25
    tt = t(sec)
    x = np.sin(2 * np.pi * 48 * tt) * 0.5 + np.sin(2 * np.pi * 96 * tt) * 0.25
    x *= 1 + 0.15 * np.sin(2 * np.pi * 0.8 * tt)
    x += low(noise(sec), 400) * 0.25
    x += crackles(sec, 25, 600, 3000, 60, 0.4, 0.95)   # cable / chain rattle
    return loopable(x, 0.4)


def wind():
    sec = 12.0
    tt = t(sec)
    base = low(noise(sec), 700) * 0.6
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * 0.07 * tt + 1.0) * np.sin(2 * np.pi * 0.19 * tt)
    whistle = band(noise(sec), 900, 1400, 2) * (0.25 + 0.25 * np.sin(2 * np.pi * 0.11 * tt))
    hiss = high(noise(sec), 3000) * 0.08
    return loopable((base + whistle) * gust + hiss, 1.0)


if __name__ == "__main__":
    for name, fn in [("SFX_Ice_Freeze", ice_freeze), ("SFX_Ice_Shatter", ice_shatter), ("SFX_Nitrogen_Burst", nitrogen_burst),
                     ("SFX_Laser_Off", laser_off), ("SFX_Laser_Hum", laser_hum), ("SFX_Door_Open", door_open),
                     ("SFX_Elevator_Hum", elevator_hum), ("SFX_Wind_Blizzard", wind)]:
        write(name, fn())
