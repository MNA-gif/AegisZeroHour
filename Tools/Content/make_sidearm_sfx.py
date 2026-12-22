"""GDD §10 Sound - the pistol's reload and draw, and the plasma blade on key 3 (Emrecan 22.12.2026).

Pistol: single clicks cut out of CC0 recordings (ThirdPartyLicenses/CC0_Sounds.md) with a short steel body under them, so every step of the
reload is heard. Blade: own synthesis (hum loop, ignition, swings, burning hits). Sounds are mastered to one loudness: reload steps under the shot.

Run (needs numpy and the "aud" decoder, both inside Blender):
  blender -b --factory-startup --python Tools/Content/make_sidearm_sfx.py -- <folder with the source recordings>
then Tools/Content/setup_sidearms.py in the editor."""
import glob, os, sys, wave
import aud
import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = HERE + "/Audio/Sidearms/"; SRC = sys.argv[sys.argv.index("--") + 1]
FILES = {os.path.basename(f): f for e in ("wav", "ogg", "mp3") for f in glob.glob(SRC + "/**/*." + e, recursive=True)}
rng = np.random.default_rng(22)
tt = lambda s: np.arange(int(s * SR)) / SR


def band(x, lo, hi):
    n = len(x) + 4096; f = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, n) / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** 4) / np.sqrt(1 + (f / hi) ** 4), n)[:len(x)]


def cut(name, a, b, p=1.0):
    """Seconds a..b of a recording, peak 1, short fades, p = pitch."""
    d = np.asarray(aud.Sound(FILES[name]).resample(SR, 1).data(), float); m = d.reshape(len(d), -1).mean(1)[int(a * SR):int(b * SR)]
    m = np.interp(np.arange(0, len(m) - 1, p), np.arange(len(m)), m); m = band(m, 90, 15000)
    m[:48] *= np.linspace(0, 1, 48); n = min(len(m) // 2, int(0.02 * SR)); m[-n:] *= np.linspace(1, 0, n)
    return m / (np.abs(m).max() + 1e-9)


def body(f, sec, decay, g=1.0):
    """The weight of steel in the hand: a short low knock."""
    t = tt(sec); return g * np.sin(2 * np.pi * (f * t + 14 * (1 - np.exp(-t * 60)) / 60)) * np.exp(-t * decay) * np.minimum(1, t / 0.001)


def ring(f, sec, decay, g=1.0):
    t = tt(sec); return g * sum(np.sin(2 * np.pi * f * r * t + k) * np.exp(-t * decay * (1 + 0.5 * k)) / (1 + k) for k, r in enumerate((1, 1.51, 2.32, 3.17, 4.4)))


def scrape(sec, lo, hi, g=1.0):
    t = tt(sec); return g * band(rng.standard_normal(len(t)), lo, hi) * np.sin(np.pi * t / sec) ** 0.7 * (0.7 + 0.3 * np.sin(2 * np.pi * 140 * t))


def mix(sec, *parts):
    x = np.zeros(int(sec * SR))
    for at, p, g in parts:
        i = int(at * SR); p = p[:max(0, len(x) - i)]; x[i:i + len(p)] += p * g
    return x


def save(name, x, peak=0.9, drive=1.6, fade=0.03, room=0.10):
    x = np.atleast_2d(x.T).T if x.ndim > 1 else np.stack([x, x], 1)
    x = np.tanh(x / np.abs(x).max() * drive)
    if room:                                                       # a hint of the room, wide
        n = int(0.16 * SR); k = np.exp(-np.arange(n) / SR * 34)
        for c in (0, 1):
            ir = band(rng.standard_normal(n), 300, 6000) * k; ir /= np.sqrt((ir ** 2).sum()); L = len(x) + n
            x[:, c] += room * np.fft.irfft(np.fft.rfft(x[:, c], L) * np.fft.rfft(ir, L), L)[:len(x)]
    if fade:
        f = int(fade * SR); x[-f:] *= np.linspace(1, 0, f)[:, None]
    x *= peak / np.abs(x).max()
    with wave.open(OUT + name + ".wav", "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(2400) / 2400, "same")).max()
    print("SFX %-26s %.2f s  loudest 50 ms %.1f dB" % (name, len(x) / SR, 20 * np.log10(e + 1e-9)))


# ---- pistol
release = cut("equipment_clicks3.wav", 1.50, 1.62)
out = cut("gunreload1.wav", 0.15, 0.42, 0.95); seat = cut("clipload1.wav", 0.06, 0.26, 0.85); snap = cut("clipload2.wav", 0.055, 0.2)
back = cut("gun_reload.1.ogg", 0.27, 0.52, 0.95); home = cut("gun_reload.2.ogg", 1.09, 1.33, 0.95); full = cut("gunreload1.wav", 1.25, 1.55)
save("SFX_Pistol_MagOut", mix(0.42, (0, release, 0.75), (0.035, out, 0.9), (0.04, scrape(0.12, 1200, 6500), 0.16), (0.03, body(210, 0.12, 45), 0.35)), 0.80)
save("SFX_Pistol_MagIn", mix(0.42, (0, scrape(0.10, 900, 5200), 0.20), (0.085, seat, 1.0), (0.088, snap, 0.55), (0.086, body(135, 0.2, 26), 0.95)), 0.92)
save("SFX_Pistol_SlideBack", mix(0.34, (0, scrape(0.09, 1500, 7500), 0.20), (0.02, back, 1.0), (0.025, body(240, 0.12, 40), 0.35)), 0.82)
save("SFX_Pistol_SlideHome", mix(0.42, (0, home, 1.0), (0.003, full, 0.5), (0.002, body(165, 0.2, 28), 0.85), (0.004, ring(2150, 0.25, 26), 0.06)), 0.92)
save("SFX_Pistol_MagDrop", mix(0.75, (0, cut("clipload1.wav", 0.06, 0.26, 0.7), 0.7), (0.0, ring(930, 0.3, 17), 0.20), (0.14, cut("clipload2.wav", 0.055, 0.2, 0.8), 0.4), (0.142, ring(1180, 0.25, 22), 0.13), (0.23, release, 0.22), (0.30, release, 0.10)), 0.42, 1.2)
save("SFX_Pistol_Dry", mix(0.2, (0, cut("equipment_clicks3.wav", 5.08, 5.2, 0.9), 0.9), (0.001, body(300, 0.08, 60), 0.4)), 0.6)

# ---- plasma blade: detuned saws with a slow beating and electric crackle
saw = lambda f, t, p=0.0: 2 * ((f * t + p) % 1) - 1


def voice(t, f, det):
    return sum(saw(1, np.cumsum(f * m) / SR, p) * g for m, g, p in ((1 - det, 0.5, 0.1), (1 + det, 0.5, 0.6), (2.0, 0.22, 0.3), (0.5, 0.5, 0.0), (3.01, 0.10, 0.8)))


def crackle(n, rate, lo=2500, hi=11000):
    x = np.zeros(n); i = rng.integers(0, n, int(rate * n / SR)); x[i] = rng.normal(0, 1, len(i)) * rng.random(len(i)) ** 2
    k = np.exp(-np.arange(400) / 60) * rng.standard_normal(400); return band(np.convolve(x, k)[:n], lo, hi)


L = 4.0; t = tt(L + 0.5); hum = np.zeros((len(t), 2))                # loop: every partial has a whole number of turns in 4 s, noise is cross-faded
for c in (0, 1):
    f = 55.0
    v = sum(saw(1, (f * m + k) * t + 0.3 * c) * g for m, k, g in ((1, 0.25, 0.5), (1, -0.5, 0.5), (2, 0.75, 0.2), (0.5, 0.0, 0.5), (3, -0.25, 0.12)))
    v = band(np.tanh(v * 1.2), 45, 900) + 0.22 * band(v, 900, 3800) * (0.6 + 0.4 * np.sin(2 * np.pi * 6.5 * t + c))
    hiss = band(rng.standard_normal(len(t)), 2500, 9000) * 0.05 + 0.45 * crackle(len(t), 22); n = int(0.5 * SR); w = np.linspace(0, 1, n)
    hiss[:n] = hiss[:n] * np.sqrt(w) + hiss[int(L * SR):int(L * SR) + n] * np.sqrt(1 - w); hum[:, c] = v + hiss
save("SFX_Blade_Hum_Loop", hum[:int(L * SR)], 0.55, 1.1, 0, 0)

t = tt(0.75); u = np.clip(t / 0.18, 0, 1); f = 40 + 90 * u ** 2 - 75 * np.clip((t - 0.18) / 0.4, 0, 1) ** 0.6
v = band(np.tanh(voice(t, f, 0.006) * 1.8), 50, 3200) * np.minimum(1, t / 0.02) * np.exp(-np.maximum(0, t - 0.2) * 5)
jet = band(rng.standard_normal(len(t)), 700, 8500) * (u ** 2 * (t < 0.18) + (t >= 0.18) * np.exp(-(t - 0.18) * 13))
save("SFX_Blade_Ignite", v * 0.8 + jet * 1.0 + mix(0.75, (0.17, body(62, 0.45, 9), 1.5), (0.17, crackle(int(0.4 * SR), 300), 1.6)), 0.88, 1.5, 0.1)


def swing(sec, at, f0, amount, width):
    """A pass of the blade: it is loudest and highest at `at`, then falls away."""
    t = tt(sec); e = np.exp(-((t - at) / np.where(t < at, width * 0.75, width * 1.5)) ** 2); out = np.zeros((len(t), 2)); pan = np.tanh((t - at) / width)
    v = band(np.tanh(voice(t, f0 * (1 + amount * e) * (1 - 0.18 * np.clip((t - at) / width, 0, 1.5)), 0.007) * 2.0), 60, 4200)
    air = band(rng.standard_normal(len(t)), 500, 3800) * e ** 1.6 + 0.5 * band(rng.standard_normal(len(t)), 4000, 11000) * e ** 3
    for c, s in ((0, -1), (1, 1)):
        out[:, c] = (v * e * 0.75 + air * 0.95 + crackle(len(t), 130) * e * 0.7) * (1 + 0.35 * s * pan)
    return out


for i, (sec, f0, am) in enumerate(((0.66, 54, 1.05), (0.66, 60, 1.1), (0.74, 47, 1.2)), 1):          # a greatsword: low, wide and slow
    x = swing(sec, 0.16, f0, am, 0.090); x = x / np.abs(x).max() + mix(sec, (0.08, body(41 + 3 * i, 0.45, 8), 0.8))[:, None]
    save("SFX_Blade_Swing_%02d" % i, x[:, ::-1] if i != 2 else x, 0.88, 1.7, 0.12)
x = swing(1.0, 0.18, 42, 1.7, 0.11); b = mix(1.0, (0.12, body(38, 0.7, 5), 1.0)); save("SFX_Blade_Thrust", x / np.abs(x).max() + b[:, None] * 0.9, 0.94, 2.0, 0.15)
x = swing(1.5, 0.12, 38, 2.4, 0.26); b = mix(1.5, (0, body(34, 1.1, 3.5), 1.0), (0, crackle(int(1.2 * SR), 500), 1.0)); save("SFX_Blade_Wave", x / np.abs(x).max() + b[:, None] * 0.9, 0.94, 2.0, 0.5)


def burn(sec, low, decay, wet):
    n = int(sec * SR); t = tt(sec); zap = band(np.tanh(voice(t, 70 + 260 * np.exp(-t * 28), 0.01) * 2.5), 80, 5200) * np.exp(-t * 15)
    siz = band(rng.standard_normal(n), 2800, 10500) * np.exp(-t * decay) * (0.55 + 0.45 * band(rng.standard_normal(n), 1, 45) * 6) + 1.5 * crackle(n, 420) * np.exp(-t * decay)
    return zap * 0.9 + siz * wet + body(low, sec, 16) * 1.2 + band(rng.standard_normal(n), 900, 7000) * np.exp(-t * 90) * 1.2


for i in range(1, 4):
    save("SFX_Blade_Hit_%02d" % i, burn(0.75, 66 - 6 * i, 7, 0.9), 0.92, 1.8, 0.1)
save("SFX_Blade_HitHeavy", burn(1.2, 42, 4.2, 1.0), 0.95, 2.1, 0.15)
for i in range(1, 4):
    save("SFX_Blade_Wall_%02d" % i, burn(0.6, 120, 8, 1.0) + mix(0.6, (0, ring(700 + 130 * i, 0.5, 11), 0.35), (0, cut("gun_reload.2.ogg", 0.21, 0.4, 0.8), 0.7)), 0.82, 1.5, 0.1)
