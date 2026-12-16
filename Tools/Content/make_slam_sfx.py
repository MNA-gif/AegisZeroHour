# REPLACED by make_real_sfx.py (16.12.2026). Do not run: it overwrites the real recordings in Tools/Content/Audio.
# GDD §4.2 Movement system · procedural SFX for landings and breakable props (no download, no licence):
#   SFX_Slam_Hydraulic   shock wave: hydraulic piston "puff" (GDD: "kaskta hidrolik puff") + deep impact boom +
#                        concrete crack + debris rattle.
#   SFX_Land_Metal       landing under 600 cm: metallic armoured step (GDD: "metalik ayak sesi").
#   SFX_Break_Wood       crate breaking: splinter crack + plank clatter.
#   SFX_Break_Concrete   barrier breaking: heavy crunch + crumble + rubble.
#   SFX_Break_Metal      locker breaking: bent sheet clang + rattle.
# Writes 16-bit mono 44.1 kHz WAVs to Tools/Content/Audio/; Tools/Content/setup_slam.py imports them.
import math, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_gore_sfx import write, n, mix, delay, lowpass, highpass, bandpass, env, noise, apply, RATE  # noqa: E402

random.seed(4202)


def sine_sweep(length, f0, f1, decay):
    out, ph = [], 0.0
    for i in range(length):
        t = i / RATE
        f = f1 + (f0 - f1) * math.exp(-t * 6.0)
        ph += 2 * math.pi * f / RATE
        out.append(math.sin(ph) * math.exp(-t * decay))
    return out


def clicks(length, count, decay, lo, hi, gain=1.0):
    out = [0.0] * length
    for _ in range(count):
        at = random.randint(0, max(1, length - n(0.05)))
        g = random.uniform(0.3, 1.0) * gain
        burst = bandpass(noise(n(0.03)), lo, hi)
        e = env(len(burst), 0.0005, decay)
        for i, s in enumerate(burst):
            if at + i < length:
                out[at + i] += s * e[i] * g
    return out


def partials(length, freqs, decays, gains):
    out = [0.0] * length
    for f, d, g in zip(freqs, decays, gains):
        for i in range(length):
            t = i / RATE
            out[i] += math.sin(2 * math.pi * f * t) * math.exp(-t * d) * g
    return out


def slam():
    L = n(1.6)
    hiss = apply(bandpass(noise(L), 1800, 7000), env(L, 0.004, 7.0, 0.05), 0.55)        # hydraulic release
    puff = apply(lowpass(noise(L), 700), env(L, 0.002, 12.0), 0.9)                        # air push
    boom = apply(sine_sweep(L, 95, 34, 3.2), [1.0] * L, 1.4)                              # body of the impact
    thud = apply(lowpass(noise(L), 160), env(L, 0.001, 9.0), 1.6)
    crack = apply(highpass(noise(n(0.12)), 2500), env(n(0.12), 0.0003, 45.0), 0.9)
    rubble = delay(clicks(n(1.0), 38, 60.0, 900, 5000, 0.35), 0.05)
    servo = delay(apply([math.sin(2 * math.pi * (420 - 260 * i / n(0.35)) * i / RATE) for i in range(n(0.35))], env(n(0.35), 0.01, 9.0), 0.12), 0.08)
    return mix(hiss, puff, boom, thud, crack, rubble, servo)


def land_metal():
    L = n(0.6)
    clank = partials(L, [310, 870, 1630, 2790], [22, 30, 38, 50], [0.5, 0.35, 0.22, 0.12])
    thud = apply(lowpass(noise(L), 220), env(L, 0.001, 18.0), 1.0)
    scuff = apply(bandpass(noise(L), 1500, 6000), env(L, 0.002, 30.0), 0.25)
    return mix(clank, thud, scuff)


def break_wood():
    L = n(1.3)
    snap = apply(bandpass(noise(L), 600, 5000), env(L, 0.0005, 25.0), 1.0)
    splinter = clicks(n(0.5), 30, 90.0, 1500, 7000, 0.5)
    body = apply(sine_sweep(L, 160, 80, 14.0), [1.0] * L, 0.6)
    clatter = delay(clicks(n(0.9), 22, 40.0, 300, 2500, 0.5), 0.25)
    return mix(snap, splinter, body, clatter)


def break_concrete():
    L = n(1.8)
    crunch = apply(bandpass(noise(L), 200, 3000), env(L, 0.001, 10.0), 1.2)
    boom = apply(sine_sweep(L, 80, 40, 5.0), [1.0] * L, 0.9)
    crumble = delay(clicks(n(1.4), 70, 55.0, 700, 4500, 0.4), 0.08)
    dust = apply(lowpass(noise(L), 1200), env(L, 0.08, 3.0), 0.18)
    return mix(crunch, boom, crumble, dust)


def break_metal():
    L = n(1.5)
    clang = partials(L, [180, 523, 977, 1490, 2210], [6, 9, 12, 16, 20], [0.5, 0.4, 0.3, 0.2, 0.12])
    bend = apply(bandpass(noise(L), 300, 2500), env(L, 0.004, 12.0), 0.6)
    rattle = delay(clicks(n(1.0), 30, 35.0, 1200, 6000, 0.45), 0.12)
    return mix(clang, bend, rattle)


if __name__ == "__main__":
    write("SFX_Slam_Hydraulic", slam())
    write("SFX_Land_Metal", land_metal())
    write("SFX_Break_Wood", break_wood())
    write("SFX_Break_Concrete", break_concrete())
    write("SFX_Break_Metal", break_metal())
