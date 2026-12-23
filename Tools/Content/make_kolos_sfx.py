# GDD §21.9 KOLOS · sounds of the colossus, layered from CC0 recordings (list and authors: ThirdPartyLicenses/CC0_Sounds.md).
# A small recording played slowly is a big thing: rocks, chains, steam and a paddle steamer at a quarter to half speed.
# Needs numpy, scipy, ffmpeg and the unpacked packs:  python -I Tools/Content/make_kolos_sfx.py <folder with dl/ and x/> [name part]
# Writes Tools/Content/Audio/Kolos/SFX_Kolos_*.wav; Tools/Content/setup_kolos.py (step "sound") imports them.
import glob
import os
import subprocess
import sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
from fractions import Fraction

SRC = sys.argv[1]
ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "Kolos")
SR = 48000
rng = np.random.default_rng(2109)
cache = {}


def load(name):
    if name not in cache:
        hit = [p for p in glob.glob(os.path.join(glob.escape(SRC), "**", name), recursive=True) if not os.path.basename(p).startswith("._")]
        assert hit, name
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", hit[0], "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
        cache[name] = x / (np.abs(x).max() + 1e-9)
    return cache[name].copy()


def rate(x, r):
    f = Fraction(1.0 / r).limit_denominator(60)
    return resample_poly(x, f.numerator, f.denominator, axis=0)


def flt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=0)


def low(x, f): return flt(x, "low", f)
def high(x, f): return flt(x, "high", f)
def band(x, a, b): return flt(x, "band", [a, b])


def shape(x, attack=0.002, release=0.05, hold=None):
    n = len(x); t = np.arange(n) / SR
    e = np.minimum(1, t / max(attack, 1e-4)) * np.minimum(1, (n / SR - t) / max(release, 1e-4))
    if hold is not None:
        e *= np.where(t < hold, 1, np.exp(-(t - hold) / release))
    return x * e[:, None]


def noise(sec): return rng.standard_normal((int(sec * SR), 2))


def boom(sec, f0, f1, drop, decay):
    """Falling low tone: what the chest feels."""
    t = np.arange(int(sec * SR)) / SR
    ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / drop)) / SR
    x = np.tanh(1.7 * np.sin(ph)) * np.exp(-t / decay) * np.minimum(1, t / 0.003)
    return np.stack([x, x], 1)


def mix(sec, *layers):
    y = np.zeros((int(sec * SR), 2))
    for at, gain, x in layers:
        i = int(at * SR); n = min(len(x), len(y) - i)
        if n > 0: y[i:i + n] += x[:n] * gain
    return y


def canyon(x, wet=0.25, sec=2.4, dark=2600, tail=1.6):
    """The pit answers: early slaps from the walls and a dark tail."""
    n = int(sec * SR); t = np.arange(n) / SR
    ir = low(rng.standard_normal((n, 2)), dark) * np.exp(-t / (sec / 4.5))[:, None] * np.minimum(1, t / 0.05)[:, None]
    for d, g in ((0.061, 9), (0.097, 7), (0.143, 5), (0.211, 3.4)):
        ir[int(d * SR)] += g * np.array([1, 0.6]) * (1 if rng.random() < 0.5 else 0.8)
    ir /= np.sqrt((ir ** 2).sum(0)).max()
    dry = np.concatenate([x, np.zeros((int(tail * SR), 2))])
    w = np.stack([fftconvolve(dry[:, c], ir[:, c])[:len(dry)] for c in (0, 1)], 1)
    return dry + w * wet


def loop(x, fade=0.4):
    f = int(fade * SR); w = np.linspace(0, 1, f)[:, None]
    y = x[:-f].copy(); y[:f] = x[:f] * np.sqrt(w) + x[-f:] * np.sqrt(1 - w)
    return y


def tile(x, sec, fade=0.06):
    """Repeats a short recording with crossfades until it is long enough."""
    f = int(min(fade, len(x) / SR / 4) * SR); w = np.linspace(0, 1, f)[:, None]; y = x.copy()
    while len(y) < sec * SR:
        y = np.concatenate([y[:-f], y[-f:] * (1 - w) + x[:f] * w, x[f:]])
    return y[:int(sec * SR)]


def write(name, x, peak=0.93, drive=1.0, looped=False):
    if ONLY and ONLY.lower() not in name.lower(): return
    x = high(x, 24) if not looped else x - x.mean(0)
    x = x / np.abs(x).max()
    if drive > 1: x = np.tanh(x * drive) / np.tanh(drive)
    if not looped:
        n = int(0.05 * SR); x[-n:] *= np.linspace(1, 0, n)[:, None]
    x = x / np.abs(x).max() * peak
    os.makedirs(OUT, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ac", "2", "-ar", str(SR), "-i", "-", "-c:a", "pcm_s16le", os.path.join(OUT, name + ".wav")], input=x.astype(np.float64).tobytes(), check=True)
    m = x.mean(1); sp = np.abs(np.fft.rfft(m)) ** 2; fr = np.fft.rfftfreq(len(m), 1 / SR); tot = sp.sum()
    b = [100 * sp[(fr >= a) & (fr < c)].sum() / tot for a, c in ((0, 80), (80, 300), (300, 1500), (1500, 6000), (6000, 24000))]
    print("%-24s %.2f s  rms %.1f dB  bands <80 %d  <300 %d  <1.5k %d  <6k %d  top %d" % (name, len(x) / SR, 20 * np.log10(np.sqrt((x ** 2).mean())), *b))


ROCKS = ["bfh1_rock_breaking_%02d.ogg" % i for i in (1, 2, 3)] + ["bfh1_rock_falling_%02d.ogg" % i for i in range(1, 10)]


def rubble(sec, count, lo=0.4, hi=0.9, late=1.6):
    """Stones that keep falling after the blow."""
    L = []
    for i in range(count):
        at = (sec - 1.2) * rng.random() ** late
        x = rate(load(ROCKS[rng.integers(len(ROCKS))]), rng.uniform(lo, hi)); p = rng.uniform(0.35, 1)
        L.append((at, rng.uniform(0.35, 1.0) * (1 - 0.6 * at / sec), x * np.array([p, 1.35 - p])))
    return mix(sec, *L)


def groan(sec, name, r, a, b):
    return shape(band(tile(rate(load(name), r), sec), a, b), 0.12, 0.4)


# ---- the fist: iron on stone, the ground gives way, stones rain down
for v, (r, c) in enumerate(((0.52, "cannon_01.ogg"), (0.46, "cannon_02.ogg"), (0.58, "cannon_04.ogg")), 1):
    write("SFX_Kolos_Impact_%d" % v, canyon(mix(3.6,
        (0, 1.25, boom(1.5, 92, 27, 0.10, 0.42)),
        (0, 0.95, rate(load(c), r)),
        (0, 0.75, rate(load("Chunky_Explosion.mp3"), 0.62)),
        (0.012, 0.6, rate(load("metal_slam_01.ogg"), 0.40)),
        (0.02, 0.5, high(rate(load("bfh1_metal_hit_0%d.ogg" % (v + 1)), 0.42), 120)),
        (0.05, 0.85, rate(load("cave_in_-_starninjas_0.ogg"), 0.82)),
        (0.16, 0.7, rubble(3.3, 16))), 0.32), drive=2.2)

# ---- a thrown rock bursts
write("SFX_Kolos_Rock", canyon(mix(2.6,
    (0, 0.9, boom(0.9, 120, 38, 0.06, 0.2)), (0, 0.9, rate(load("boulder_drop_0.ogg"), 0.6)), (0, 0.7, rate(load("cannon_04.ogg"), 0.8)),
    (0.02, 0.9, rate(load("bfh1_rock_breaking_01.ogg"), 0.55)), (0.05, 0.8, rate(load("bfh1_rock_breaking_02.ogg"), 0.7)),
    (0.07, 0.55, rate(load("cave_in_-_starninjas_0.ogg"), 1.2)), (0.12, 0.8, rubble(2.4, 14, 0.6, 1.2))), 0.26), drive=1.8)

# ---- fingers dig a block out of the floor
write("SFX_Kolos_Grab", canyon(mix(2.8,
    (0, 0.7, boom(0.8, 80, 34, 0.08, 0.2)), (0, 0.8, shape(tile(rate(load("move_boulder_0.ogg"), 0.45), 1.7), 0.02, 0.5)),
    (0.1, 0.55, shape(rate(load("shake.flac"), 0.8)[: int(2.2 * SR)], 0.1, 0.8)), (0.3, 0.75, rubble(2.4, 20, 0.45, 1.0, 1.0)),
    (0.05, 0.35, groan(1.5, "metal_spring_01.ogg", 0.22, 60, 1400))), 0.22), drive=1.6)

# ---- an arm of forty tons cuts the air
t = np.arange(int(1.9 * SR)) / 1.9 / SR
sw = (np.sin(np.pi * t ** 0.8) ** 2.2)[:, None]
air = low(noise(1.9), 900) * 1.0 + band(noise(1.9), 60, 260) * 2.2
write("SFX_Kolos_Whoosh", mix(1.9, (0, 1.0, air / np.abs(air).max() * sw), (0.25, 0.7, low(rate(load("swish-10.wav"), 0.22), 1500)), (0.35, 0.6, low(rate(load("swish-4.wav"), 0.18), 900)),
                              (0.1, 0.25, groan(1.6, "metal_spring_02.ogg", 0.2, 70, 900))), peak=0.8)

# ---- boilers blow off
hiss = [load("steam hisses - Marker #%d.wav" % i) for i in (1, 2, 3, 4, 5)]
write("SFX_Kolos_Steam", canyon(mix(3.0,
    (0, 1.0, shape(rate(hiss[0], 0.62), 0.01, 0.9)), (0.04, 0.8, shape(rate(hiss[2], 0.5), 0.02, 1.2)), (0.5, 0.5, shape(rate(hiss[4], 0.55), 0.05, 1.4)),
    (0, 0.45, rate(load("sfx100v2_air_02.ogg"), 0.5)), (0, 0.35, boom(0.5, 70, 40, 0.05, 0.12))), 0.2, dark=5000), peak=0.8)

# ---- his voice: the horn of a ship, bent iron and a furnace under it
def horn(sec, f, seed):
    r = np.random.default_rng(seed); tt = np.arange(int(sec * SR)) / SR
    wob = np.cumsum(r.standard_normal(len(tt))); wob = low(np.stack([wob, wob], 1), 6)[:, 0]; wob /= np.abs(wob).max()
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.018 * wob) * (0.82 + 0.18 * np.minimum(1, tt / 0.45)) * (1 - 0.13 * np.clip((tt - sec + 0.9) / 0.9, 0, 1))) / SR
    y = sum(np.sin(ph * h + h * h * 0.4) / h ** 0.85 * np.exp(-((h * f - 420) / 900) ** 2 * 0.4) for h in range(1, 26))
    return y / np.abs(y).max()
s = 3.6
L = np.tanh(2.2 * (horn(s, 49, 1) + 0.8 * horn(s, 49.7, 2) + 0.6 * horn(s, 73.6, 3))); R = np.tanh(2.2 * (horn(s, 49.2, 4) + 0.8 * horn(s, 48.6, 5) + 0.6 * horn(s, 73.2, 6)))
voice = np.stack([L, R], 1) * (1 + 0.25 * low(noise(s), 28) / 0.05 * 0.05)
write("SFX_Kolos_Roar", canyon(mix(4.0,
    (0, 0.75, shape(voice, 0.16, 0.8)), (0, 0.5, groan(3.4, "gong_01.ogg", 0.33, 50, 1600)), (0.05, 0.55, shape(rate(load("shake.flac"), 0.7)[: int(3.6 * SR)], 0.2, 1.0)),
    (0.1, 0.45, shape(rate(hiss[1], 0.5), 0.1, 1.5)), (0, 0.5, groan(3.2, "metal_sheet_03.ogg", 0.16, 60, 2200)), (0, 0.4, shape(low(noise(3.6), 420) * 0.4, 0.3, 1.0))), 0.38, 3.4, tail=2.2), drive=2.0)

# ---- a cylinder bursts
write("SFX_Kolos_Burst", canyon(mix(3.4,
    (0, 1.1, boom(1.2, 130, 34, 0.07, 0.3)), (0, 0.95, rate(load("Chunky_Explosion.mp3"), 0.8)), (0, 0.6, rate(load("bang_03.ogg"), 0.6)),
    (0.03, 0.6, rate(load("metal_sheet_03.ogg"), 0.4)), (0.12, 0.6, rate(load("bfh1_metal_falling_01.ogg"), 0.5)), (0.4, 0.5, rate(load("bfh1_metal_falling_03.ogg"), 0.45)),
    (0.08, 0.6, shape(rate(hiss[3], 0.55), 0.01, 1.2)), (0.5, 0.5, rubble(2.8, 8))), 0.3), drive=2.0)

# ---- bullets on armour that does not care
write("SFX_Kolos_Clang", mix(0.55, (0, 0.8, shape(rate(load("bfh1_metal_hit_03.ogg"), 0.72), 0.001, 0.2)), (0, 0.4, shape(rate(load("metal_hit_02.ogg"), 0.6), 0.001, 0.2)), (0, 0.35, boom(0.2, 170, 90, 0.03, 0.05))), peak=0.7)

# ---- the core is hit: glass, plasma, a ringing cage
write("SFX_Kolos_CoreHit", canyon(mix(1.1,
    (0, 0.7, rate(load("sfx100v2_glass_02.ogg"), 0.75)), (0, 0.7, rate(load("explosion_01.ogg"), 0.9)), (0, 0.5, rate(load("bfh1_metal_hit_05.ogg"), 0.9)),
    (0, 0.6, boom(0.4, 210, 70, 0.05, 0.1)), (0.02, 0.45, shape(rate(hiss[2], 1.1), 0.005, 0.4)[: int(0.7 * SR)])), 0.12, 1.0, tail=0.4), drive=1.6)

# ---- the engine room: a paddle steamer an octave down, pumps, the turn of the wheel
base = tile(rate(load("steamboat_engine.wav"), 0.5)[int(0.3 * SR):], 14.0, 0.3)
write("SFX_Kolos_Engine_Loop", loop(mix(14.0, (0, 0.85, low(base, 1500)), (0, 0.45, low(tile(rate(load("pump_01.ogg"), 0.5), 14.0, 0.2), 900)), (0, 0.4, low(tile(rate(load("loop.flac"), 0.4), 14.0, 0.3), 500)),
                                         (0, 0.2, tile(rate(load("rolling.ogg"), 0.3), 14.0, 0.2))), 1.0), peak=0.75, looped=True)

# ---- the open core: boiling metal and a hard hum that beats
tt = np.arange(int(9 * SR)) / SR
hum = np.tanh(1.8 * (np.sin(2 * np.pi * 58 * tt) + 0.6 * np.sin(2 * np.pi * 116.6 * tt) + 0.35 * np.sin(2 * np.pi * 233.5 * tt))) * (0.72 + 0.28 * np.sin(2 * np.pi * 2.0 * tt) ** 3)
write("SFX_Kolos_Core_Loop", loop(mix(9.0, (0, 0.5, np.stack([hum, np.roll(hum, 300)], 1)), (0, 0.55, tile(rate(load("water_boiling.ogg"), 0.55), 9.0, 0.3)), (0, 0.4, tile(rate(load("fw_loop.ogg"), 0.6), 9.0, 0.3)),
                                       (0, 0.4, tile(shape(rate(hiss[1], 0.45), 0.4, 0.8), 9.0, 0.5))), 1.0), peak=0.75, looped=True)

# ---- the eye beam: a furnace jet with a torn edge
jet = low(high(noise(7), 90), 2600) * 0.12
bz = np.sin(2 * np.pi * np.cumsum(92 + 3 * np.sin(2 * np.pi * 3.7 * tt[: 7 * SR])) / SR); bz = np.tanh(6 * bz + 2 * np.sin(4.02 * np.pi * np.cumsum(np.full(7 * SR, 92.0)) / SR))
write("SFX_Kolos_Beam_Loop", loop(mix(7.0, (0, 2.0, jet), (0, 0.4, low(np.stack([bz, np.roll(bz, 200)], 1), 1900)), (0, 0.6, tile(rate(load("fw_loop.ogg"), 0.45), 7.0, 0.3)), (0, 0.45, tile(rate(load("loop.flac"), 0.8), 7.0, 0.3))), 0.6), peak=0.8, looped=True)

# ---- the furnace behind the eyes lights
write("SFX_Kolos_Eyes", canyon(mix(1.9, (0, 1.0, boom(1.4, 150, 41, 0.09, 0.45)), (0, 0.7, rate(load("rocket_01.ogg"), 0.5)), (0, 0.6, rate(load("Chunky_Explosion.mp3"), 0.7)[: int(1.6 * SR)]), (0.02, 0.5, shape(rate(hiss[0], 0.5), 0.01, 0.9))), 0.4, 3.0, tail=2.0), drive=1.9)

# ---- tons of iron move: the lift of an arm
for v, (n1, n2) in enumerate((("metal_spring_01.ogg", "sfx100v2_door_03.ogg"), ("metal_sheet_06.ogg", "sfx100v2_door_05.ogg")), 1):
    write("SFX_Kolos_Servo_%d" % v, canyon(mix(1.9, (0, 0.75, groan(1.5, n1, 0.17, 50, 1300)), (0, 0.5, shape(low(rate(load(n2), 0.35), 1800), 0.05, 0.5)), (0.05, 0.5, shape(low(tile(rate(load("move_boulder_0.ogg"), 0.3), 1.5), 700), 0.1, 0.5)),
                                          (1.15, 0.55, rate(load("metal_slam_01.ogg"), 0.35)), (1.2, 0.35, shape(rate(hiss[3], 0.8), 0.01, 0.5))), 0.24), peak=0.75, drive=1.4)
