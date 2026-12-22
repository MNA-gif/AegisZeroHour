# Not in GDD (Emrecan 22.12.2026) · the sound of the opening sequence in one file, cut to the times of UAegisIntroSettings (own synthesis, no samples).
# Python with numpy:  python -I make_intro_sfx.py <out.wav>
import sys, wave
import numpy as np

SR = 48000
START, TEAM, SHOTS, COUNT, LOGO = 0.7, 3.5, (3.0, 2.8, 2.8), 1.6, 3.9          # UAegisIntroSettings defaults
CUTS = [START + TEAM + sum(SHOTS[:i]) for i in range(len(SHOTS) + 1)]
ZERO = CUTS[-1] + COUNT
N = int((ZERO + LOGO + 2.0) * SR)
rng = np.random.default_rng(9)
dry, wet = np.zeros((N, 2)), np.zeros((N, 2))


def tt(sec): return np.arange(int(sec * SR)) / SR


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR); X = np.fft.rfft(x)
    return np.fft.irfft(X * (1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)) * (1 / (1 + (f / hi) ** 4)), len(x))


def add(at, x, gain=1.0, pan=0.0, send=0.3):
    i = int(at * SR); x = x[:max(0, N - i)]
    st = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * 1.414 * gain
    dry[i:i + len(x)] += st; wet[i:i + len(x)] += st * send


def thump(f0, f1, sec, decay, drive=1.0):
    t = tt(sec); f = f1 + (f0 - f1) * np.exp(-t * 18)
    return np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * decay) * drive) * np.minimum(1, t / 0.002)


def noise(sec, lo, hi, decay, attack=0.002):
    t = tt(sec); return band(rng.standard_normal(len(t)), lo, hi) * np.exp(-t * decay) * np.minimum(1, t / attack)


def metal(sec, base, decay):
    t = tt(sec); return sum(np.sin(2 * np.pi * base * r * t + p) * np.exp(-t * decay * (0.6 + 0.35 * r)) / (1 + i * 0.6)
                            for i, (r, p) in enumerate(zip((1, 1.52, 2.09, 2.76, 3.51, 5.43, 6.87), rng.uniform(0, 6, 7))))


# --- bed: a low drone that opens up until zero, and wet night air
t = np.arange(N) / SR
rise = np.clip(t / ZERO, 0, 1)
gate = np.minimum(np.clip(t / 1.5, 0, 1), np.clip((ZERO - 0.16 - t) / 0.05, 0, 1))
for side, det in ((0, 0.997), (1, 1.003)):
    d = sum(np.sin(2 * np.pi * f * det * t + k) * g for k, (f, g) in enumerate(((36.7, 1.0), (55.0, 0.7), (73.4, 0.45), (110.1, 0.28), (146.9, 0.16), (220.4, 0.07))))
    d = np.tanh(d * (0.5 + 1.6 * rise ** 2)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.23 * t + side))
    air = band(rng.standard_normal(N), 500, 4200)
    dry[:, side] += (0.10 + 0.17 * rise ** 1.5) * d * gate + 0.020 * air * gate * (0.6 + 0.8 * rise)
    wet[:, side] += 0.05 * d * gate
# --- clock: a tick on every full second that is left, with a heartbeat under it that gets stronger
for left in range(int(ZERO), 0, -1):
    at = ZERO - left
    if at < 0.15 or at >= CUTS[-1] - 0.05: continue
    g = 0.35 + 0.65 * (at / ZERO)
    add(at, noise(0.09, 2500, 9000, 130) * 0.5 + metal(0.09, 1900, 60) * 0.12, 0.30 * g, 0.25 if left % 2 else -0.25, 0.5)
    add(at, thump(95, 44, 0.45, 9), 0.42 * g, 0, 0.1); add(at + 0.21, thump(80, 40, 0.35, 12), 0.24 * g, 0, 0.1)
# --- team card: a soft glass note for each name
for i, f in enumerate((293.7, 440.0, 587.3, 880.0)):
    s = tt(2.4); add(START + 0.25 + i * 0.2, (np.sin(2 * np.pi * f * s) + 0.35 * np.sin(2 * np.pi * f * 2.76 * s) * np.exp(-s * 5)) * np.exp(-s * 2.4) * np.minimum(1, s / 0.006), 0.085, (-0.5, 0.5, -0.25, 0.25)[i], 0.9)
# --- cuts: far thunder, metal
for i, at in enumerate(CUTS[:-1]):
    add(at, thump(120, 34, 1.6, 3.2, 1.6), 0.42 + 0.1 * i, 0, 0.35); add(at, noise(2.2, 40, 520, 2.4), 1.1, (-0.3, 0.4, -0.1)[i], 0.6); add(at, metal(1.8, 210 - 18 * i, 3.0), 0.045, (0.4, -0.4, 0.2)[i], 0.9)
# --- riser into zero, then a breath of silence
a = CUTS[-2] + 0.6; L = ZERO - 0.16 - a; s = tt(L); u = s / L
sweep = np.sin(2 * np.pi * np.cumsum(90 * 2 ** (3.2 * u ** 1.6)) / SR)
hiss = sum(band(rng.standard_normal(len(s)), 300 * 2 ** k, 900 * 2 ** k) * np.exp(-((u * 4 - k) ** 2) * 1.2) for k in range(5))
add(a, (0.5 * np.tanh(sweep * 1.5) * u ** 2.2 + 0.75 * hiss * u ** 1.8) * np.minimum(1, (L - s) / 0.02), 0.30, 0, 0.3)
for k in range(4):                                                             # the beats of the big digits
    add(CUTS[-1] + 0.4 * k, thump(150, 46, 0.36, 9, 2.0), 0.55 + 0.09 * k, 0, 0.12); add(CUTS[-1] + 0.4 * k, noise(0.08, 1500, 8000, 70), 0.22, 0, 0.5)
# --- zero
add(ZERO, thump(190, 31, 4.2, 1.15, 3.0), 1.0, 0, 0.12); add(ZERO, noise(1.4, 60, 3800, 5.5), 1.0, 0, 0.7); add(ZERO, noise(0.12, 2000, 12000, 45), 0.7, 0, 0.8)
add(ZERO, metal(4.5, 146.8, 1.1), 0.15, -0.35, 1.0); add(ZERO + 0.004, metal(4.5, 220.2, 1.25), 0.10, 0.35, 1.0)
add(ZERO + 0.5, noise(0.35, 3000, 11000, 12, 0.05), 0.10, 0, 0.8)               # the flicker of "ZERO HOUR"
# --- hall
ir_t = tt(3.4)
for c in (0, 1):
    ir = band(rng.standard_normal(len(ir_t)), 120, 5200) * np.exp(-ir_t * 2.0) * np.minimum(1, ir_t / 0.012); ir /= np.sqrt((ir ** 2).sum())
    n = N + len(ir); dry[:, c] += np.fft.irfft(np.fft.rfft(wet[:, c], n) * np.fft.rfft(ir, n), n)[:N] * 0.55
out = np.tanh(dry * 1.15) * 0.94
fade = np.clip((N / SR - t) / 1.2, 0, 1); out *= fade[:, None]
out *= 0.93 / np.abs(out).max()
with wave.open(sys.argv[-1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
q = lambda x, y: 20 * np.log10(np.sqrt((out[int(x * SR):int(y * SR)] ** 2).mean()) + 1e-9)
print("INTRO %.1f s, zero at %.2f s | dB: team %.1f, shots %.1f %.1f %.1f, count %.1f, hit %.1f, tail %.1f" % (N / SR, ZERO, q(1, 4), *(q(CUTS[i], CUTS[i + 1]) for i in range(3)), q(CUTS[-1], ZERO), q(ZERO, ZERO + 1), q(ZERO + 2, ZERO + 4)))
