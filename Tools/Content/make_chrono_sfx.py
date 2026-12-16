# REPLACED by make_real_sfx.py (16.12.2026). Do not run: it overwrites the real recordings in Tools/Content/Audio.
# GDD §4.5 Chrono-Reflex sound package · procedural SFX (no download, no licence)
# SFX_Chrono_Enter: suction "vuuum" (air pulled in, pitch falling, sub drop, a soft hit at the end).
# SFX_Chrono_Exit: the reverse - air released, pitch rising, short bright tail.
# SFX_Chrono_Heartbeat: one slow deep "lub-dub" (48 bpm), loops seamlessly.
# Writes 16-bit mono 44.1 kHz WAVs to Tools/Content/Audio/ (imported by Tools/Content/import_chrono_sfx.py).
# Run: <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_chrono_sfx.py

import math, os, random, struct, wave

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio")


def write(name, samples, peak_level=0.89):
    os.makedirs(OUT, exist_ok=True)
    peak = max(1e-6, max(abs(s) for s in samples))
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(32767 * peak_level * s / peak)) for s in samples))
    print("wrote", name, round(len(samples) / RATE, 2), "s")


class Resonator:
    """2-pole band-pass (state-variable filter) for swept noise."""

    def __init__(self):
        self.low = 0.0
        self.band = 0.0

    def run(self, x, freq, q):
        f = 2.0 * math.sin(math.pi * min(freq, RATE * 0.24) / RATE)
        self.low += f * self.band
        high = x - self.low - q * self.band
        self.band += f * high
        return self.band


def suction(seconds, rising):
    """Swept band-passed noise + a gliding tone + sub. rising=False: enter (falls, pulls in), True: exit."""
    rnd = random.Random(5 if rising else 3)
    n = int(RATE * seconds)
    res_a, res_b = Resonator(), Resonator()
    out, ph, sub = [], 0.0, 0.0
    for i in range(n):
        t = i / n
        u = t if rising else 1.0 - t            # 1 -> 0 on enter
        sweep = 180.0 * (3200.0 / 180.0) ** u    # filter centre
        noise = rnd.uniform(-1, 1)
        air = res_a.run(noise, sweep, 0.35) * 0.9 + res_b.run(noise, sweep * 1.9, 0.5) * 0.35
        tone_f = 90.0 + 520.0 * u ** 1.6
        ph += 2 * math.pi * tone_f / RATE
        tone = math.sin(ph) * 0.18 + math.sin(2.01 * ph) * 0.06
        sub += 2 * math.pi * (38.0 + 30.0 * u) / RATE
        if rising:
            env = math.sin(math.pi * min(1.0, t * 1.15)) ** 0.8 * (1.0 - t) ** 0.5
            subamp = 0.35 * (1.0 - t)
        else:
            env = (t ** 2.2) * (1.0 - max(0.0, (t - 0.93) / 0.07)) + 0.02   # swells in, cuts at the end
            subamp = 0.6 * t ** 3
        out.append((air * 1.4 + tone) * env + math.sin(sub) * subamp)
    if not rising:
        # the "click" of time locking in: soft low hit right at the end
        hit_start = int(n * 0.92)
        for j in range(int(RATE * 0.35)):
            k = hit_start + j
            tt = j / RATE
            v = math.sin(2 * math.pi * 52.0 * tt) * math.exp(-tt * 9.0) * 0.9 + rnd.uniform(-1, 1) * math.exp(-tt * 60.0) * 0.25
            if k < len(out):
                out[k] += v
            else:
                out.append(v)
    fade = int(RATE * 0.01)
    return [v * min(1.0, i / fade) * min(1.0, (len(out) - i) / fade) for i, v in enumerate(out)]


def thump(t, freq, decay):
    if t < 0:
        return 0.0
    f = freq * (1.0 + 0.6 * math.exp(-t * 40.0))   # quick pitch drop = chest thump
    return math.sin(2 * math.pi * f * t) * math.exp(-t * decay) * min(1.0, t / 0.004)


def heartbeat(bpm=48.0):
    period = 60.0 / bpm
    n = int(RATE * period)
    out = []
    for i in range(n):
        t = i / RATE
        v = thump(t - 0.02, 46.0, 11.0) * 1.0 + thump(t - 0.30, 40.0, 13.0) * 0.7
        v += thump(t - 0.02, 92.0, 30.0) * 0.12 + thump(t - 0.30, 80.0, 32.0) * 0.08   # a little body so small speakers hear it
        out.append(v)
    return out   # starts and ends near silence -> seamless loop


if __name__ == "__main__":
    write("SFX_Chrono_Enter", suction(0.85, rising=False))
    write("SFX_Chrono_Exit", suction(0.6, rising=True))
    write("SFX_Chrono_Heartbeat", heartbeat(), 0.95)
