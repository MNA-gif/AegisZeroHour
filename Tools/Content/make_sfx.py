# REPLACED by make_real_sfx.py (16.12.2026). Do not run: it overwrites the real recordings in Tools/Content/Audio.
# GDD §5.1 Glass Cannon telegraph sound, GDD §5.2 off-screen warning, GDD §5.3 Ch1 Elite chain · procedural placeholder SFX (no download, no licence)
# Writes 16-bit mono 44.1 kHz WAVs to Tools/Content/Audio/. Import them into /Game/Aegis/Audio/SFX/ (SC_World).
# Run: <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_sfx.py

import math, os, random, struct, wave

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio")


def write(name, samples):
    os.makedirs(OUT, exist_ok=True)
    peak = max(1e-6, max(abs(s) for s in samples))
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(32767 * 0.89 * s / peak)) for s in samples))
    print("wrote", name, round(len(samples) / RATE, 2), "s")


def charge(seconds=1.2):
    """Rising electronic whine: 280 -> 1500 Hz glide, tremolo speeding up 10 -> 34 Hz, louder towards the shot."""
    out, phase, trem = [], 0.0, 0.0
    n = int(RATE * seconds)
    for i in range(n):
        t = i / n
        freq = 280.0 * (1500.0 / 280.0) ** (t ** 1.4)
        phase += 2 * math.pi * freq / RATE
        trem += 2 * math.pi * (10.0 + 24.0 * t) / RATE
        tone = math.sin(phase) + 0.35 * math.sin(2 * phase) + 0.15 * math.sin(3 * phase + 0.3)
        amp = (0.25 + 0.75 * t ** 1.5) * (0.7 + 0.3 * math.sin(trem))
        amp *= min(1.0, i / (0.03 * RATE)) * min(1.0, (n - i) / (0.01 * RATE))
        out.append(tone * amp)
    return out


def warning():
    """Two short high beeps (off-screen shooter)."""
    out = []
    for freq in (1650.0, 2200.0):
        n = int(RATE * 0.09)
        for i in range(n):
            env = min(1.0, i / 200.0) * min(1.0, (n - i) / 400.0)
            ph = 2 * math.pi * freq * i / RATE
            out.append(env * (math.sin(ph) + 0.2 * math.sin(3 * ph)))
        out.extend([0.0] * int(RATE * 0.06))
    return out


def shot(seconds=0.45):
    """Heavy energy rifle crack: noise burst + falling zap + low thump."""
    rnd = random.Random(7)
    out, phase = [], 0.0
    n = int(RATE * seconds)
    for i in range(n):
        t = i / RATE
        noise = rnd.uniform(-1, 1) * math.exp(-t * 28.0)
        freq = 400.0 + 2800.0 * math.exp(-t * 18.0)
        phase += 2 * math.pi * freq / RATE
        zap = math.sin(phase) * math.exp(-t * 9.0) * 0.6
        thump = math.sin(2 * math.pi * 75.0 * t) * math.exp(-t * 11.0)
        out.append((noise + zap + thump) * min(1.0, i / 30.0))
    return out


def clank(rnd, freq):
    """One metal chain link hit: a few inharmonic partials that ring out fast."""
    n = int(RATE * 0.12)
    parts = [(freq, 1.0), (freq * 2.76, 0.6), (freq * 5.4, 0.35), (freq * 8.9, 0.2)]
    return [sum(a * math.sin(2 * math.pi * f * i / RATE) for f, a in parts) * math.exp(-i / RATE * 38.0)
            + rnd.uniform(-1, 1) * 0.3 * math.exp(-i / RATE * 120.0) for i in range(n)]


def chain_windup(seconds=0.8):
    """Chain swung around: link rattles that come faster and louder, over a low whoosh."""
    rnd = random.Random(11)
    n = int(RATE * seconds)
    out = [0.0] * n
    for i in range(n):   # whoosh: noise with a slow swell (the swing)
        t = i / n
        swing = 0.5 + 0.5 * math.sin(2 * math.pi * (3.0 + 5.0 * t) * i / RATE)
        out[i] = rnd.uniform(-1, 1) * 0.12 * (0.3 + 0.7 * t) * swing
    pos = 0
    while pos < n:   # rattles: 70 ms apart at the start, 25 ms at the end
        t = pos / n
        for j, v in enumerate(clank(rnd, rnd.uniform(1400, 2600))):
            if pos + j < n:
                out[pos + j] += v * (0.35 + 0.65 * t) * 0.5
        pos += int(RATE * (0.07 - 0.045 * t))
    fade = int(RATE * 0.01)
    return [v * min(1.0, i / fade) * min(1.0, (n - i) / fade) for i, v in enumerate(out)]


def chain_hit(seconds=0.5):
    """Chain hooks the player: a heavy clank, a link rattle and a low thud."""
    rnd = random.Random(23)
    n = int(RATE * seconds)
    out = [0.0] * n
    for k, (start, freq, amp) in enumerate([(0, 900.0, 1.0), (0.04, 1700.0, 0.5), (0.07, 2300.0, 0.4), (0.11, 1500.0, 0.3)]):
        s0 = int(RATE * start)
        for j, v in enumerate(clank(rnd, freq)):
            if s0 + j < n:
                out[s0 + j] += v * amp
    for i in range(n):
        t = i / RATE
        out[i] += math.sin(2 * math.pi * 70.0 * t) * math.exp(-t * 9.0) * 0.9
    return out


if __name__ == "__main__":
    write("SFX_Chain_Windup", chain_windup())
    write("SFX_Chain_Hit", chain_hit())
    write("SFX_GlassCannon_Charge", charge())
    write("SFX_GlassCannon_Shot", shot())
    write("SFX_OffScreenWarning", warning())
