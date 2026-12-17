# GDD §7.2 / §10 · Chapter 2 "White Silence" music, ambience and visor textures, made in code (no download, no licence).
# Run with any Python 3 that has numpy + scipy (outside the editor):  python Tools/Content/make_ch2_music.py
#   Music/MUS_Ch2_Explore.wav     sparse metallic echoes over a cold D minor drone (GDD: "Seyrek, metalik yankılar")
#   Music/MUS_Ch2_Combat.wav      combat layer in sync with Explore (90 BPM, 16 bars): heavy drums, percussion from
#                                 cracking ice, a pulsing bass (GDD: "ağır davullar + buzun çatırtısından perküsyon")
#   Ambience/AMB_Ch2_Facility.wav the facility room tone: cold air, distant metal groans, drips, far machinery
#   Ch2/SFX_Steam_Hiss.wav        loop: frozen steam leaking from the pipes
#   Ch2/SFX_Turbine_Whoosh.wav    loop: a big rotor turning
#   Ch2/SFX_Machine_Hum.wav       loop: the cryo pods' refrigeration
#   Textures/T_VisorFrost.png     frost growing in from the visor edges (alpha)
#   Textures/T_VisorBreath.png    the breath fogging the lower half of the visor (alpha)
# Tools/Content/setup_ch2_ambience.py imports them.
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

RATE = 44100
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(1217)
BPM = 90.0
BEAT = 60.0 / BPM
BARS = 16
LENGTH = BARS * 4 * BEAT          # 42.67 s, both music layers


def n(sec):
    return int(round(sec * RATE))


def t(sec):
    return np.arange(n(sec)) / RATE


def noise(sec):
    return rng.standard_normal(n(sec))


def band(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=RATE, output="sos"), x)


def low(x, f, order=4):
    return sosfilt(butter(order, f, "lowpass", fs=RATE, output="sos"), x)


def high(x, f, order=4):
    return sosfilt(butter(order, f, "highpass", fs=RATE, output="sos"), x)


def env(length, attack, decay):
    tt = np.arange(length) / RATE
    return np.clip(tt / max(attack, 1e-4), 0, 1) * np.exp(-tt * decay)


def place(dst, src, at, gain=1.0):
    i = n(at) % len(dst)
    j = min(len(dst), i + len(src))
    dst[i:j] += src[: j - i] * gain
    rest = len(src) - (j - i)
    if rest > 0:                     # wrap round: the loops stay seamless
        dst[:rest] += src[j - i:] * gain


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def reverb(x, seconds=2.8, seed=0, wet=0.35):
    r = np.random.default_rng(seed)
    ir = r.standard_normal(n(seconds)) * np.exp(-np.arange(n(seconds)) / RATE * (6.9 / seconds))
    ir = low(ir, 6000)
    ir /= np.sqrt(np.sum(ir ** 2))
    tail = fftconvolve(np.concatenate([x, x]), ir)[len(x):2 * len(x)]     # circular: the tail wraps into the loop start
    return x * (1 - wet) + tail * wet * 3.0


def stereo(l, r):
    return np.stack([l, r], axis=1)


def write(folder, name, x, peak=0.89):
    d = os.path.join(ROOT, folder)
    os.makedirs(d, exist_ok=True)
    m = np.max(np.abs(x)) or 1.0
    wavfile.write(os.path.join(d, name + ".wav"), RATE, (x / m * peak * 32767).astype(np.int16))
    print("wrote", folder + "/" + name, "%.2f s" % (x.shape[0] / RATE), "stereo" if x.ndim == 2 else "mono")


# ------------------------------------------------------------------------------------------------------------ music

def saw(f, sec, detune=0.0):
    tt = t(sec)
    out = np.zeros_like(tt)
    for d in (-detune, 0.0, detune):
        ph = (tt * f * (1 + d)) % 1.0
        out += 2 * ph - 1
    return out / 3


def bell(f, sec=3.5, ratio=3.47, index=2.2, decay=1.6):
    tt = t(sec)
    mod = np.sin(2 * np.pi * f * ratio * tt) * index * np.exp(-tt * decay * 1.5)
    return np.sin(2 * np.pi * f * tt + mod) * np.exp(-tt * decay)


def explore():
    L = np.zeros(n(LENGTH))
    R = np.zeros(n(LENGTH))
    tt = t(LENGTH)
    # Drone: D2 + A2, slowly breathing.
    drone = low(saw(midi(38), LENGTH, 0.004) + 0.6 * saw(midi(45), LENGTH, 0.003), 420)
    drone *= 0.55 + 0.15 * np.sin(2 * np.pi * tt / LENGTH * 2)
    L += drone * 0.5
    R += drone * 0.5
    # Pad: Dm - Bb - F - C, four bars each, very soft and dark.
    chords = [(50, 53, 57), (46, 50, 53), (53, 57, 60), (48, 52, 55)]
    seg = 4 * 4 * BEAT
    for k, ch in enumerate(chords):
        pad = sum(saw(midi(m), seg + 1.5, 0.006) for m in ch) / 3
        pad = low(pad, 900) * np.minimum(1, np.minimum(t(seg + 1.5) / 2.0, (seg + 1.5 - t(seg + 1.5)) / 1.5))
        place(L, pad * 0.22, k * seg)
        place(R, pad * 0.22, k * seg + 0.013)
    # Metallic pings (pentatonic D minor), sparse, panned.
    notes = [74, 77, 79, 81, 84, 86]
    at = 0.0
    while at < LENGTH - 0.1:
        f = midi(int(rng.choice(notes)))
        b = bell(f) * rng.uniform(0.15, 0.32)
        pan = rng.uniform(0.15, 0.85)
        place(L, b * (1 - pan), at)
        place(R, b * pan, at)
        at += BEAT * rng.choice([2, 3, 3, 4, 5])
    # Ice creaks: a few grainy bursts.
    for _ in range(10):
        c = band(noise(0.6), 1500, 6000) * env(n(0.6), 0.15, 5) * rng.uniform(0.04, 0.09)
        c *= 1 + np.sin(2 * np.pi * rng.uniform(30, 60) * t(0.6))
        place(L if rng.random() < 0.5 else R, c, rng.uniform(0, LENGTH))
    L = reverb(L, 3.2, 1, 0.45)
    R = reverb(R, 3.2, 2, 0.45)
    return stereo(L, R)


def kick():
    tt = t(0.6)
    f = 42 + 90 * np.exp(-tt * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-tt * 6) + low(noise(0.6), 200) * np.exp(-tt * 30) * 0.3


def taiko(f0=70):
    tt = t(0.9)
    f = f0 + 40 * np.exp(-tt * 15)
    body = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-tt * 4.5)
    return body + band(noise(0.9), 150, 900) * np.exp(-tt * 18) * 0.5


def ice_crack():
    x = high(noise(0.08), 1500) * env(n(0.08), 0.0003, 50) * 1.2
    tt = t(0.7)
    ring = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((2850, 14), (4310, 20), (6120, 28))) * 0.18
    out = np.zeros(n(0.7))
    out[: len(x)] += x
    return out + ring + band(noise(0.7), 300, 2000) * np.exp(-tt * 25) * 0.4


def tick():
    return high(noise(0.05), 6000) * env(n(0.05), 0.0005, 90)


def combat():
    L = np.zeros(n(LENGTH))
    R = np.zeros(n(LENGTH))
    k, tk, tk2, ic, tc = kick(), taiko(72), taiko(55), ice_crack(), tick()
    for bar in range(BARS):
        b0 = bar * 4 * BEAT
        for beat in (0, 1.5, 2, 3.75 if bar % 2 else 3):      # heavy, a little syncopated
            place(L, k * 0.9, b0 + beat * BEAT)
            place(R, k * 0.9, b0 + beat * BEAT)
        for beat in (1, 3):                                     # ice cracks on the backbeat
            place(L, ic * 0.7, b0 + beat * BEAT)
            place(R, ic * 0.6, b0 + beat * BEAT + 0.008)
        if bar % 4 == 3:                                        # taiko fill at the end of each phrase
            for s, drum in enumerate([tk, tk, tk2, tk, tk2, tk2]):
                place(L, drum * 0.6, b0 + (2 + s * 0.333) * BEAT)
                place(R, drum * 0.6, b0 + (2 + s * 0.333) * BEAT)
        for e in range(8):
            g = 0.25 if e % 2 else 0.4
            place(L if e % 2 else R, tc * g, b0 + e * 0.5 * BEAT)
    # Pulsing bass: D1 sixteenths following the chords, ducked under the kick.
    roots = [26, 22, 29, 24]
    tt16 = t(BEAT / 4)
    for bar in range(BARS):
        root = midi(roots[(bar // 4) % 4])
        for s in range(16):
            note = low(saw(root, BEAT / 4, 0.002), 260) * np.exp(-tt16 * 9) * (0.35 if s % 4 else 0.2)
            place(L, note, bar * 4 * BEAT + s * BEAT / 4)
            place(R, note, bar * 4 * BEAT + s * BEAT / 4)
    L = reverb(L, 1.6, 3, 0.22)
    R = reverb(R, 1.6, 4, 0.22)
    return stereo(L, R)


# ------------------------------------------------------------------------------------------------------------ ambience

def loop_xfade(x, fade=1.0):
    f = n(fade)
    w = np.linspace(0, 1, f)
    head = x[:f].copy()
    y = x[:-f].copy()
    y[:f] = head * w + x[-f:] * (1 - w)
    return y


def facility():
    sec = 32.0
    tt = t(sec)
    tone = low(noise(sec), 180) * 0.5 + band(noise(sec), 300, 900) * 0.08
    hum = (np.sin(2 * np.pi * 50 * tt) * 0.12 + np.sin(2 * np.pi * 100 * tt) * 0.05) * (0.7 + 0.3 * np.sin(2 * np.pi * tt / 16))
    L = tone + hum
    R = np.roll(tone, n(0.37)) + hum
    for _ in range(6):                                        # distant metal groans
        g = t(2.5)
        f = rng.uniform(70, 140) * (1 + 0.15 * np.sin(2 * np.pi * rng.uniform(0.3, 0.8) * g))
        s = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.hanning(len(g)) * 0.12
        s = band(s + band(noise(2.5), 200, 700) * np.hanning(len(g)) * 0.05, 60, 1200)
        place(L if rng.random() < 0.5 else R, s, rng.uniform(0, sec))
    for _ in range(22):                                       # drips
        d = t(0.35)
        f = rng.uniform(900, 1800)
        s = np.sin(2 * np.pi * (f + 900 * np.exp(-d * 40)) * d) * np.exp(-d * 22) * rng.uniform(0.05, 0.14)
        place(L if rng.random() < 0.5 else R, s, rng.uniform(0, sec))
    L = reverb(L, 2.5, 5, 0.4)
    R = reverb(R, 2.5, 6, 0.4)
    return stereo(loop_xfade(L), loop_xfade(R))


def steam():
    sec = 6.0
    tt = t(sec)
    x = high(noise(sec), 2500) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.6 * tt)) + band(noise(sec), 600, 2000) * 0.3
    return loop_xfade(x, 0.5)


def turbine():
    sec = 7.5                                                 # one blade passes every 2.5 s (48 deg/s, 3 blades)
    tt = t(sec)
    whoosh = band(noise(sec), 150, 1400) * (0.25 + 0.75 * np.maximum(0, np.sin(2 * np.pi * tt / 2.5)) ** 3)
    hum = np.sin(2 * np.pi * 38 * tt) * 0.25 + np.sin(2 * np.pi * 76 * tt) * 0.1
    return loop_xfade(whoosh + hum, 0.5)


def machine():
    sec = 8.0
    tt = t(sec)
    x = sum(np.sin(2 * np.pi * f * tt) * a for f, a in ((60, 0.3), (120, 0.2), (180, 0.08), (240, 0.05)))
    x *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.5 * tt)
    x += band(noise(sec), 800, 3000) * 0.03
    return loop_xfade(x, 0.5)


# ------------------------------------------------------------------------------------------------------------ textures

def write_png(name, rgba):
    from PIL import Image
    d = os.path.join(ROOT, "Textures")
    os.makedirs(d, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(os.path.join(d, name + ".png"))
    print("wrote Textures/" + name, rgba.shape)


def blur(a, r):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(a, r)


def visor_frost():
    h, w = 576, 1024
    y, x = np.mgrid[0:h, 0:w]
    # Distance from the visor edge (an oval, like the helmet frame): frost only in the outer rim.
    nx, ny = (x - w / 2) / (w / 2), (y - h / 2) / (h / 2)
    rr = np.sqrt(nx ** 2 * 0.85 + ny ** 2 * 1.2)
    r = np.random.default_rng(5)
    # Patchy coverage: frost gathers in clumps along the rim.
    patch = blur(r.random((h, w)), 28)
    patch = (patch - patch.min()) / (patch.max() - patch.min())
    edge = np.clip((rr - 0.80 + 0.12 * patch) / 0.32, 0, 1) ** 1.6
    grain = blur(r.random((h, w)), 1.2)
    grain = (grain - grain.min()) / (grain.max() - grain.min())
    # Fern-like crystals growing inward from the rim: a main stem with side branches at +-60 degrees.
    ferns = np.zeros((h, w))

    def stroke(px, py, ang, length, inten, depth):
        for k in range(int(length)):
            ix, iy = int(px + np.cos(ang) * k), int(py + np.sin(ang) * k)
            if not (0 <= ix < w and 0 <= iy < h):
                return
            ferns[iy, ix] = max(ferns[iy, ix], inten * (1 - k / length))
            if depth > 0 and k % 5 == 2 and k < length * 0.8:
                for side in (-1, 1):
                    stroke(ix, iy, ang + side * np.pi / 3, length * 0.35, inten * 0.8, depth - 1)

    for _ in range(140):
        t0 = r.uniform(0, 2 * np.pi)
        ex, ey = w / 2 + np.cos(t0) * w * 0.62, h / 2 + np.sin(t0) * h * 0.58
        ex, ey = np.clip(ex, 0, w - 1), np.clip(ey, 0, h - 1)
        ang = np.arctan2(h / 2 - ey, w / 2 - ex) + r.normal(0, 0.35)
        stroke(ex, ey, ang, r.uniform(40, 110), r.uniform(0.6, 1.0), 2)
    ferns = blur(ferns, 0.6)
    alpha = np.clip(edge * (0.35 + 0.4 * grain) + ferns * np.clip(edge * 2.2, 0, 1) * 0.9, 0, 1)
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., 0] = 232
    rgba[..., 1] = 242
    rgba[..., 2] = 255
    rgba[..., 3] = (alpha * 255).astype(np.uint8)
    write_png("T_VisorFrost", rgba)


def visor_breath():
    h, w = 512, 1024
    y, x = np.mgrid[0:h, 0:w]
    nx, ny = (x - w / 2) / (w * 0.42), (y - h * 0.95) / (h * 0.8)
    blob = np.exp(-(nx ** 2 + ny ** 2) * 2.2)
    r = np.random.default_rng(9)
    cloud = blur(r.random((h, w)), 18)
    cloud = (cloud - cloud.min()) / (cloud.max() - cloud.min())
    alpha = np.clip(blob * (0.6 + 0.6 * cloud), 0, 1)
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = 245
    rgba[..., 3] = (alpha * 255).astype(np.uint8)
    write_png("T_VisorBreath", rgba)


if __name__ == "__main__":
    write("Audio/Music", "MUS_Ch2_Explore", explore())
    write("Audio/Music", "MUS_Ch2_Combat", combat())
    write("Audio/Ambience", "AMB_Ch2_Facility", facility(), 0.8)
    write("Audio/Ch2", "SFX_Steam_Hiss", steam(), 0.7)
    write("Audio/Ch2", "SFX_Turbine_Whoosh", turbine(), 0.85)
    write("Audio/Ch2", "SFX_Machine_Hum", machine(), 0.7)
    visor_frost()
    visor_breath()
