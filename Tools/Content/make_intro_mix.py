# GDD §21.12 opening sequence: one sound file cut to the times of UAegisIntroSettings, mixed only from recordings (CC0, see
# ThirdPartyLicenses/CC0_Sounds.md): rain, thunder, a heart, a clock, struck steel. No oscillators: the drones and risers are stretched steel.
# Python with numpy:  python -I make_intro_mix.py <folder with the 48 kHz float WAVs> <out folder>
# Writes SFX_Intro_Opening.wav and the two sounds of the change in the main menu: SFX_Menu_LampFail.wav, SFX_Menu_Thunder.wav
import sys, wave, struct, os
import numpy as np

SR = 48000
SRC, OUT = sys.argv[1], sys.argv[2]
START, TEAM, SHOTS, COUNT, LOGO = 0.7, 3.5, (3.0, 2.8, 2.8), 1.6, 3.9          # UAegisIntroSettings defaults
CUTS = [START + TEAM + sum(SHOTS[:i]) for i in range(len(SHOTS) + 1)]
ZERO = CUTS[-1] + COUNT
rng = np.random.default_rng(23)


def load(name):
    d = open(os.path.join(SRC, name + ".wav"), "rb").read(); i = 12
    while i + 8 <= len(d):
        n = struct.unpack("<I", d[i + 4:i + 8])[0]
        if d[i:i + 4] == b"data": return np.frombuffer(d[i + 8:i + 8 + n - n % 8], "<f4").reshape(-1, 2).astype(float)
        i += 8 + n + (n & 1)


def cut(x, a, b=None): return x[int(a * SR):None if b is None else int(b * SR)].copy()


def norm(x): return x / max(1e-9, np.abs(x).max())


def speed(x, r):
    """Tape speed: r < 1 is deeper and longer; an array r (one value per output sample) glides."""
    pos = np.arange(0, len(x) - 1, r) if np.isscalar(r) else np.minimum(np.cumsum(r), len(x) - 2)
    i = pos.astype(int); f = (pos - i)[:, None]
    return x[i] * (1 - f) + x[i + 1] * f


def band(x, lo=0.0, hi=30000.0):
    f = np.fft.rfftfreq(len(x), 1 / SR)[:, None]; g = 1 / (1 + (f / hi) ** 4)
    if lo > 0: g = g / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * g, len(x), axis=0)


def fade(x, a=0.005, b=0.03):
    n = len(x); t = np.arange(n) / SR; return x * (np.minimum(1, t / a) * np.minimum(1, (n / SR - t) / b))[:, None]


def stretch(x, times, win=0.35):
    """Long smear of a short sound (random phases, overlapping windows): struck steel becomes a bowed plate."""
    W = int(win * SR) // 2 * 2; hop = W // 2; x = np.pad(x, ((W, W), (0, 0))); n = int(len(x) * times / hop); w = np.hanning(W)[:, None]; out = np.zeros(((n + 2) * hop, 2))
    for k in range(n):
        i = int(k * hop / times)
        if i + W > len(x): break
        S = np.abs(np.fft.rfft(x[i:i + W] * w, axis=0)); ph = np.exp(2j * np.pi * rng.random(S.shape)); out[k * hop:k * hop + W] += np.fft.irfft(S * ph, W, axis=0) * w
    return norm(out)


def crisp(x, gain=2.2, above=1800):
    """More of the attack: steel is heard by what is above 2 kHz."""
    return x + (gain - 1) * band(x, above)


def level(x, sec=0.8):
    """Evens the loudness of a stretched sound, so that the mix decides how it grows."""
    n = int(sec * SR); c = np.cumsum(np.pad((x ** 2).mean(1), (n // 2 + 1, n - n // 2))); e = np.sqrt(np.maximum(0, c[n:n + len(x)] - c[:len(x)]) / n); return norm(x / np.maximum(e, e.max() * 0.08)[:, None])


class Mix:
    def __init__(s, sec): s.n = int(sec * SR); s.dry = np.zeros((s.n, 2)); s.wet = np.zeros((s.n, 2))

    def add(s, at, x, gain=1.0, pan=0.0, send=0.25):
        i = int(at * SR)
        if i < 0: x = x[-i:]; i = 0
        x = x[:max(0, s.n - i)] * gain * np.array([min(1, 1 - pan), min(1, 1 + pan)])
        s.dry[i:i + len(x)] += x; s.wet[i:i + len(x)] += x * send

    def render(s, sec=3.8, dark=3600, amount=0.5, drive=1.0, low=140):
        s.wet = band(s.wet, low); t = np.arange(int(sec * SR)) / SR; out = s.dry.copy()
        for c in (0, 1):
            a = band(rng.standard_normal((len(t), 1)), low, dark)[:, 0] * np.exp(-t * 6.9 / sec) * np.minimum(1, t / 0.018)
            b = band(rng.standard_normal((len(t), 1)), low, dark * 0.35)[:, 0] * np.exp(-t * 4.2 / sec)      # the low end rings longest, like in a real hall
            ir = a + 0.5 * b; ir /= np.sqrt((ir ** 2).sum()); n = s.n + len(ir)
            out[:, c] += np.fft.irfft(np.fft.rfft(s.wet[:, c], n) * np.fft.rfft(ir, n), n)[:s.n] * amount
        return np.tanh(out * drive)


def save(name, x, peak=0.93):
    x = x * peak / np.abs(x).max()
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    return x


R = {k: norm(load(k)) for k in (f[:-4] for f in os.listdir(SRC) if f.endswith(".wav"))}
strike = cut(R["rainthunder"], 20.0, 42.0)                                     # one strike close by and fifteen seconds of rolling
strike = strike[max(0, int(np.argmax(np.abs(strike[:, 0]) > 0.35)) - 240):]
heart = band(cut(R["heart"], 0.0, 1.1), 25, 420); ticks = [norm(R["tick%d" % i]) for i in (1, 3, 2, 4)]

# =====================================================================================================================
# The opening
# =====================================================================================================================
bed, hit, end = (Mix(ZERO + LOGO + 2.0) for _ in range(3)); m = bed; t = np.arange(m.n) / SR; breath = np.clip((ZERO - 0.20 - t) / 0.05, 0, 1); after = np.clip((t - ZERO) / 0.8, 0, 1)
rise = np.clip(t / ZERO, 0, 1)
env = lambda *k: np.interp(t, [a for a, _ in k], [b for _, b in k])[:, None]

# --- rain: behind a wall while the names stand there, in the open with the first picture
shut, near = band(R["rain"][:m.n], 60, 650), R["gutter"][int(4 * SR):][:m.n]
m.add(0, shut * env((0, 0), (1.6, 0.30), (CUTS[0], 0.30), (CUTS[0] + 0.05, 0.12), (ZERO, 0.10)) * breath[:, None], 1.0, 0, 0.2)
m.add(0, near * env((0, 0), (CUTS[0] - 0.02, 0.0), (CUTS[0] + 0.03, 0.17), (CUTS[-1], 0.13), (ZERO, 0.09)) * breath[:, None], 1.0, 0, 0.08)
end.add(0, near * (0.15 * after)[:, None] * env((0, 1), (ZERO + 3.4, 1), (ZERO + 5.6, 0)), 1.0, 0, 0.1)
m.add(0, R["storm"][int(5 * SR):][:m.n] * env((0, 0.0), (2, 0.35), (ZERO, 0.55)) * breath[:, None], 0.6, 0, 0.1)

# --- bowed steel: two plates, the deep one from the start, the thin one with the pictures
deep = level(band(stretch(speed(R["wm_metal_slam_01"], 0.42), 14.0), 32, 420)); thin = level(band(stretch(speed(R["wm_metal_sheet_06"], 0.7), 22.0), 260, 2600))
d = np.zeros((m.n, 2)); k = min(m.n, len(deep)); d[:k] = deep[:k]; m.add(0, d * env((0, 0), (2.5, 0.16), (CUTS[0], 0.2), (CUTS[-1], 0.27), (ZERO, 0.34)) * breath[:, None], 1.0, 0, 0.25)
d = np.zeros((m.n, 2)); k = min(m.n, len(thin)); d[:k] = thin[:k]; m.add(0, d * env((0, 0), (CUTS[0], 0.0), (CUTS[1], 0.05), (CUTS[-1], 0.13), (ZERO, 0.17)) * breath[:, None], 1.0, 0, 0.6)

m = hit
# --- the clock: a real tick on every second that is left, with a heart under it; both come closer
for left in range(int(ZERO), 0, -1):
    at = ZERO - left
    if at < 0.2 or at >= CUTS[-1] - 0.05: continue
    g = 0.30 + 0.70 * (at / CUTS[-1]) ** 1.3; tick = ticks[left % 2]
    m.add(at - 0.012, tick, 0.55 * g, 0.22 if left % 2 else -0.22, 0.55); m.add(at - 0.02, speed(tick, 0.45), 0.42 * g, 0, 0.7)
    m.add(at + 0.05, speed(heart, 0.92), 0.60 * g, 0, 0.12)

# --- the names: steel springs, far away in the hall
for i in range(4): m.add(START + 0.22 + i * 0.2, fade(speed(band(R["wm_metal_spring_0%d" % (1 + i % 2)], 300, 5000), 0.34 + 0.05 * i)), 0.10, (-0.55, 0.55, -0.3, 0.3)[i], 1.5)
m.add(START - 0.05, speed(R["v2_door_03"], 0.5), 0.34, 0, 0.9)

# --- the pictures: every cut is pulled in by a reversed plate and lands on a heavy door, steel and thunder
pull = norm(band(speed(R["wm_metal_sheet_01"], 0.55), 200, 6000))[::-1] ** 1
for i, at in enumerate(CUTS[:-1]):
    p = pull[-int(0.55 * SR):]; m.add(at - len(p) / SR, fade(p, 0.3, 0.004), 0.20 + 0.03 * i, (-0.4, 0.4, 0)[i], 0.5)
    m.add(at - 0.03, speed(R["v2_door_03"], 0.62 - 0.05 * i), 0.62, 0, 0.45); m.add(at, crisp(speed(R["wm_metal_slam_01"], (0.62, 0.52, 0.46)[i]), 3.0), 0.55 + 0.06 * i, (0.25, -0.25, 0.0)[i], 0.7)
    m.add(at, speed(R["b_cannon_01"], 0.42), 0.42 + 0.07 * i, 0, 0.2); m.add(at, speed(R["wm_metal_close_01"], (0.55, 0.5, 0.62)[i]), 0.34, (-0.3, 0.3, 0.1)[i], 0.9)
    m.add(at + 0.05, speed(band(R["v2_thunder_01"], 60, 3000), (0.90, 0.78, 0.68)[i]), 0.34, (-0.35, 0.45, -0.1)[i], 0.5)

m = bed
# --- up to zero: thunder and a falling sheet run backwards, and the sheet climbs
L = ZERO - 0.20 - (CUTS[-2] + 0.4); n = int(L * SR); u = np.arange(n) / n
roll = band(strike[:n], 40, 2500)[::-1]; m.add(CUTS[-2] + 0.4, fade(roll * (u ** 2.0)[:, None], 0.2, 0.01), 0.55, 0, 0.3)
climb = stretch(R["wm_metal_falling_02"], 16.0, 0.16); climb = level(climb, 0.5)
climb = np.tile(climb, (3, 1))[:, :]; glide = speed(climb, 0.10 * 2 ** (2.4 * u ** 1.6)); m.add(CUTS[-2] + 0.4, fade(glide[:n] * (u ** 2.6)[:, None], 0.1, 0.01), 0.42, 0, 0.35)
m = hit
for k in range(4):                                                             # the beats of the big digits
    at = CUTS[-1] + 0.4 * k; g = 0.80 + 0.12 * k
    m.add(at, speed(R["b_cannon_01"], 0.55 - 0.02 * k), g, 0, 0.18); m.add(at, crisp(speed(R["wm_metal_slam_01"], 0.95 - 0.08 * k), 2.6), 0.62 * g, 0, 0.35); m.add(at, speed(R["wm_metal_hit_01"], 0.6), 0.30, (-0.2, 0.2, -0.2, 0.2)[k], 0.5)

m = end
# --- zero: a breath of nothing, then everything at once
m.add(ZERO, speed(R["chunky"], 0.62), 0.95, 0, 0.35); m.add(ZERO, speed(R["b_cannon_01"], 0.36), 1.0, 0, 0.25); m.add(ZERO, speed(R["b_bang_09"], 0.5), 0.7, 0, 0.4)
m.add(ZERO, crisp(speed(R["wm_metal_slam_01"], 0.36), 3.5), 0.9, 0, 0.9); m.add(ZERO + 0.004, speed(R["wm_metal_sheet_06"], 0.40), 0.42, -0.4, 1.0); m.add(ZERO + 0.011, speed(R["wm_metal_sheet_01"], 0.46), 0.36, 0.4, 1.0)
m.add(ZERO + 0.02, band(strike, 45, 9000) * np.exp(-np.arange(len(strike)) / SR * 0.28)[:, None], 0.52, 0, 0.25); m.add(ZERO + 0.25, speed(band(R["cave"], 30, 1500), 0.7), 0.35, 0.15, 0.3)
tail = np.zeros((m.n, 2)); a = int(ZERO * SR); k = min(len(deep) - SR, m.n - a); tail[a:a + k] = deep[SR:SR + k]; m.add(0, tail * env((0, 0), (ZERO, 0), (ZERO + 0.4, 0.22), (ZERO + 5.5, 0.0)), 1.0, 0, 0.4)
for k, dt_ in enumerate((0.46, 0.55, 0.71)): m.add(ZERO + dt_, R["v2_switch_0%d" % (1 + k % 2)], 0.16, (0.3, -0.3, 0)[k], 0.7)     # the flicker of "ZERO HOUR"
duck = np.ones(m.n)                                                             # the bed makes room for every blow
for at, deep_ in [(c, 0.75) for c in CUTS[:-1]] + [(CUTS[-1] + 0.4 * k, 0.6) for k in range(4)]:
    x = t - at; duck = np.minimum(duck, np.where(x < -0.03, 1, 1 - deep_ * np.exp(-np.maximum(0, x) * 4.0)))
stop = np.clip((ZERO - 0.17 - t) / 0.035, 0, 1)                                  # a breath of real silence before zero
out = ((bed.render(3.4, 3800, 0.45) * duck[:, None] + hit.render(3.0, 4200, 0.55, 1.25)) * stop[:, None]) * 0.72 + end.render(4.6, 3600, 0.6, 1.35)
out *= np.clip((m.n / SR - t) / 1.4, 0, 1)[:, None]; out = save("SFX_Intro_Opening", np.tanh(out * 1.1), 0.82)
q = lambda x, y: 20 * np.log10(np.sqrt((out[int(x * SR):int(y * SR)] ** 2).mean()) + 1e-9)
print("INTRO %.1f s, zero at %.2f s | dB: team %.1f, shots %.1f %.1f %.1f, count %.1f, breath %.1f, hit %.1f, tail %.1f" % (m.n / SR, ZERO, q(1, 4), *(q(CUTS[i], CUTS[i + 1]) for i in range(3)), q(CUTS[-1], ZERO), q(ZERO - 0.12, ZERO - 0.02), q(ZERO, ZERO + 1), q(ZERO + 2, ZERO + 4)))

# =====================================================================================================================
# Main menu: the lamps fail (0.5 s of stutter, then dark), thunder in the dark
# =====================================================================================================================
m = Mix(2.2); t = np.arange(m.n) / SR; hum = norm(band(R["v2_loop_machine_01"], 90, 5000))[:m.n]; g = np.zeros(m.n); a = 0.0
while a < 0.5:
    on, off = rng.uniform(0.02, 0.07), rng.uniform(0.015, 0.05); g[int(a * SR):int((a + on) * SR)] = rng.uniform(0.5, 1); m.add(a, speed(R["v2_switch_01"], rng.uniform(0.9, 1.4)), 0.12, rng.uniform(-0.4, 0.4), 0.5); a += on + off
g = np.convolve(g, np.ones(96) / 96, "same"); m.dry[:len(hum)] += hum * g[:len(hum), None] * 0.45; m.wet[:len(hum)] += hum * g[:len(hum), None] * 0.2
m.add(0.5, speed(R["v2_door_05"], 0.55), 0.55, 0, 0.6); m.add(0.5, speed(R["wm_metal_hit_05"], 0.5), 0.22, 0, 0.8)
save("SFX_Menu_LampFail", m.render(1.8, 3000, 0.5) * np.clip((2.2 - t) / 0.4, 0, 1)[:, None], 0.7)
m = Mix(9.0); t = np.arange(m.n) / SR; m.add(0.0, fade(strike, 0.002, 1.0), 0.9, 0, 0.2); save("SFX_Menu_Thunder", m.render(3.0, 2500, 0.4) * np.clip((9.0 - t) / 3.0, 0, 1)[:, None], 0.85)
