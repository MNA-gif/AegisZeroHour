# REPLACED by make_real_sfx.py (16.12.2026). Do not run: it overwrites the real recordings in Tools/Content/Audio.
# GDD §4.8 Glory Kill · procedural SFX for the animated executions (no download, no licence):
# wrist blade out (servo + metal shing), blade stab (wet thrust + metal scrape), hydraulic punch (piston hiss + heavy
# body thud + crunch), stock hit (hard polymer smack + crack), limb rip (servo strain + tear + squelch + sparks),
# head pop (skull crack + wet burst + hydraulic spray).
# Writes 16-bit mono 44.1 kHz WAVs to Tools/Content/Audio/. Run with the engine's python -I; then import with
# Tools/Content/setup_fp_arms.py (it imports missing SFX_Glory_* into /Game/Aegis/Audio/SFX).

import math, os, random, struct, wave

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio")
random.seed(4808)


def write(name, samples):
    os.makedirs(OUT, exist_ok=True)
    peak = max(1e-6, max(abs(s) for s in samples))
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(32767 * 0.9 * s / peak)) for s in samples))
    print("wrote", name, round(len(samples) / RATE, 2), "s")


def n(seconds):
    return int(RATE * seconds)


def mix(*layers):
    size = max(len(l) for l in layers)
    out = [0.0] * size
    for l in layers:
        for i, s in enumerate(l):
            out[i] += s
    return out


def delay(samples, seconds):
    return [0.0] * n(seconds) + samples


def lowpass(x, cutoff):
    a = 1.0 - math.exp(-2.0 * math.pi * cutoff / RATE)
    y, out = 0.0, []
    for s in x:
        y += a * (s - y)
        out.append(y)
    return out


def highpass(x, cutoff):
    lp = lowpass(x, cutoff)
    return [a - b for a, b in zip(x, lp)]


def bandpass(x, lo, hi):
    return lowpass(highpass(x, lo), hi)


def env(length, attack, decay_rate, hold=0.0):
    out = []
    for i in range(length):
        t = i / RATE
        if t < attack:
            out.append(t / max(attack, 1e-6))
        elif t < attack + hold:
            out.append(1.0)
        else:
            out.append(math.exp(-(t - attack - hold) * decay_rate))
    return out


def noise(length):
    return [random.uniform(-1.0, 1.0) for _ in range(length)]


def apply(x, e, gain=1.0):
    return [a * b * gain for a, b in zip(x, e)]


def thud(freq0, freq1, seconds, decay, gain=1.0):
    """Body-impact sine sweep down (the low punch of a blow)."""
    out, phase, L = [], 0.0, n(seconds)
    for i in range(L):
        t = i / L
        f = freq1 + (freq0 - freq1) * math.exp(-t * 6.0)
        phase += 2 * math.pi * f / RATE
        out.append(math.sin(phase) * math.exp(-i / RATE * decay) * gain)
    return out


def crack(seconds=0.09, gain=1.0, lo=1800, hi=9000):
    """Bone / skull crack: a few sharp clicks over filtered noise."""
    L = n(seconds)
    base = apply(bandpass(noise(L), lo, hi), env(L, 0.0008, 55.0), 0.9 * gain)
    for k in range(5):
        at = int(random.uniform(0.0, 0.025) * RATE)
        for j in range(n(0.004)):
            if at + j < L:
                base[at + j] += (1.0 - j / n(0.004)) * random.choice((-1, 1)) * 1.2 * gain
    return base


def squelch(seconds=0.35, gain=1.0, rate=9.0):
    """Wet flesh: low band noise with a fast wobbling (bubbling) filter."""
    L = n(seconds)
    raw = noise(L)
    out, y = [], 0.0
    for i, s in enumerate(raw):
        t = i / RATE
        cutoff = 380 + 900 * (0.5 + 0.5 * math.sin(2 * math.pi * (rate + 14 * t) * t + 1.3 * math.sin(2 * math.pi * 31 * t)))
        a = 1.0 - math.exp(-2.0 * math.pi * cutoff / RATE)
        y += a * (s - y)
        out.append(y)
    return apply(out, env(L, 0.004, 9.0), 2.6 * gain)


def metal(freqs, seconds, decay, gain=1.0):
    """Ringing metal partials (inharmonic)."""
    L = n(seconds)
    out = [0.0] * L
    for f, amp in freqs:
        ph = random.uniform(0, 6.28)
        for i in range(L):
            out[i] += math.sin(ph + 2 * math.pi * f * i / RATE) * amp * math.exp(-i / RATE * decay * (1 + f / 6000))
    return [s * gain for s in out]


def hiss(seconds, gain=1.0, lo=2500, hi=11000, attack=0.01, decay=10.0):
    L = n(seconds)
    return apply(bandpass(noise(L), lo, hi), env(L, attack, decay), gain)


def servo(seconds, f0, f1, gain=1.0):
    out, ph, L = [], 0.0, n(seconds)
    for i in range(L):
        t = i / L
        f = f0 + (f1 - f0) * t
        ph += 2 * math.pi * f / RATE
        s = math.sin(ph) + 0.4 * math.sin(2 * ph) + 0.25 * math.sin(3.01 * ph)
        out.append(s * gain * min(1.0, i / n(0.01)) * min(1.0, (L - i) / n(0.02)))
    return out


def blade_out():
    """Servo whirr + the blade's metal shing."""
    shing = mix(hiss(0.32, 0.5, 4000, 14000, 0.002, 12.0), metal([(2210, 0.5), (3470, 0.35), (5120, 0.25), (7340, 0.15)], 0.45, 7.0, 0.7))
    lock = apply(bandpass(noise(n(0.03)), 1500, 6000), env(n(0.03), 0.0005, 120.0), 1.5)
    return mix(servo(0.12, 300, 900, 0.35), delay(shing, 0.07), delay(lock, 0.16), delay(metal([(1180, 0.6), (1870, 0.3)], 0.2, 25.0, 0.5), 0.16))


def stab():
    """Fast thrust into a body: whoosh, wet puncture, metal scrape on armour, low thud."""
    whoosh = hiss(0.12, 0.35, 600, 3000, 0.06, 30.0)
    punct = mix(crack(0.05, 0.5, 2500, 9000), squelch(0.32, 1.0, 11.0))
    scrape = apply(bandpass(noise(n(0.18)), 3000, 9000), env(n(0.18), 0.01, 18.0), 0.35)
    return mix(whoosh, delay(punct, 0.08), delay(scrape, 0.09), delay(thud(140, 55, 0.25, 16.0, 0.9), 0.08))


def punch():
    """Hydraulic fist: piston hiss, heavy thud, crunch."""
    piston = hiss(0.1, 0.5, 1500, 9000, 0.005, 25.0)
    body = thud(190, 42, 0.38, 9.0, 1.3)
    return mix(piston, delay(body, 0.05), delay(crack(0.08, 0.9, 1500, 7000), 0.05), delay(squelch(0.18, 0.5, 7.0), 0.06))


def stock_hit():
    """Hard polymer stock to armour / skull: smack, crack, short ring."""
    smack = apply(bandpass(noise(n(0.06)), 600, 5000), env(n(0.06), 0.0005, 70.0), 1.4)
    return mix(smack, thud(230, 70, 0.22, 18.0, 1.0), crack(0.07, 0.8, 2000, 9000), metal([(950, 0.4), (1730, 0.25)], 0.25, 22.0, 0.4))


def rip():
    """Torn limb: servo strain, cable snap, long tear, squelch, sparks."""
    strain = servo(0.28, 160, 120, 0.35)
    tear = apply(bandpass(noise(n(0.42)), 300, 4500), [0.3 + 0.7 * abs(math.sin(i / RATE * 2 * math.pi * 17)) * min(1, i / n(0.2)) * math.exp(-max(0, i / RATE - 0.25) * 9) for i in range(n(0.42))], 1.0)
    snap = mix(crack(0.08, 1.2, 1800, 9000), metal([(3100, 0.4), (4700, 0.3)], 0.15, 30.0, 0.5))
    sparks = mix(*[delay(apply(highpass(noise(n(0.015)), 5000), env(n(0.015), 0.0005, 200.0), 0.5), 0.33 + 0.03 * k) for k in range(6)])
    return mix(strain, delay(tear, 0.12), delay(snap, 0.3), delay(squelch(0.45, 1.2, 6.0), 0.3), sparks)


def head_pop():
    """Skull crack, wet burst, hydraulic spray."""
    burst = mix(squelch(0.55, 1.6, 5.0), apply(lowpass(noise(n(0.3)), 900), env(n(0.3), 0.002, 11.0), 1.4))
    spray = hiss(0.45, 0.35, 2500, 9000, 0.02, 6.0)
    return mix(crack(0.12, 1.4, 1200, 8000), thud(160, 45, 0.3, 12.0, 1.0), delay(burst, 0.02), delay(spray, 0.04))


if __name__ == "__main__":
    write("SFX_Glory_BladeOut", blade_out())
    write("SFX_Glory_Stab", stab())
    write("SFX_Glory_Punch", punch())
    write("SFX_Glory_StockHit", stock_hit())
    write("SFX_Glory_Rip", rip())
    write("SFX_Glory_HeadPop", head_pop())
