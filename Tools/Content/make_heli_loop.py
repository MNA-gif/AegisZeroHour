"""Helipad scene (Ch1): builds the seamless helicopter rotor loop and the fly-by from the CC0 recordings.

Sources (CC0, OpenGameArt, see ThirdPartyLicenses/CC0_Sounds.md):
  helicopter.wav = "Helicopter Sounds" by aquinn (helicopter.mp3, decoded by importing it into Unreal and exporting WAV)
  heli.wav       = "Helicopter SFX" by WuxiaScrub (heli.ogg, same way)
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_heli_loop.py <folder with the two WAVs>
Writes Tools/Content/Audio/SFX_Helicopter_Rotor_Loop.wav (mono, steady part 0.2-3.6 s, end crossfaded into the start)
and SFX_Helicopter_FlyBy.wav (mono, fades at both ends). Import them into /Game/Aegis/Audio/SFX.
"""
import array, math, os, struct, sys

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio")
LOOP_FROM, LOOP_TO = 0.2, 3.6      # s, the steadiest clip of helicopter.wav
XFADE = 0.35                       # s, end blended into the start
TARGET_DB = -16.0                  # RMS of the loop


def read(path):
    d = open(path, "rb").read()
    i, fmt, raw = 12, None, b""
    while i + 8 <= len(d):
        k, n = d[i:i + 4], struct.unpack("<I", d[i + 4:i + 8])[0]
        if k == b"fmt ": fmt = struct.unpack("<HHIIHH", d[i + 8:i + 24])
        if k == b"data": raw = d[i + 8:i + 8 + n]
        i += 8 + n + (n & 1)
    ch, rate = fmt[1], fmt[2]
    a = array.array("h", raw[:len(raw) // 2 * 2])
    return [sum(a[j + c] for c in range(ch)) / ch / 32768 for j in range(0, len(a) - ch + 1, ch)], rate


def write(path, x, rate):
    pk = array.array("h", [max(-32767, min(32767, int(v * 32767))) for v in x])
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(pk) * 2) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
        f.write(b"data" + struct.pack("<I", len(pk) * 2) + pk.tobytes())
    print("WROTE", path, "%.2f s" % (len(x) / rate))


def rms_db(x):
    return 20 * math.log10(math.sqrt(sum(v * v for v in x) / len(x)) + 1e-12)


def loop(x, rate):
    seg = x[int(LOOP_FROM * rate):int(LOOP_TO * rate)]
    f = int(XFADE * rate)
    head = seg[:f]
    # End point whose last XFADE best matches the start (search the last 0.3 s), so the rotor beat lines up.
    best, best_end = -2.0, len(seg)
    for end in range(len(seg) - int(0.3 * rate), len(seg) + 1, 32):
        tail = seg[end - f:end]
        c = sum(a * b for a, b in zip(tail[::8], head[::8])) / (math.sqrt(sum(a * a for a in tail[::8]) * sum(b * b for b in head[::8])) + 1e-12)
        if c > best: best, best_end = c, end
    seg = seg[:best_end]
    out = seg[f:]
    n = len(out)
    for i in range(f):          # equal-power crossfade of the end into the start
        t = i / f
        out[n - f + i] = seg[len(seg) - f + i] * math.cos(t * math.pi / 2) + head[i] * math.sin(t * math.pi / 2)
    g = 10 ** ((TARGET_DB - rms_db(out)) / 20)
    print("loop: end match %.2f, gain %.2f dB" % (best, 20 * math.log10(g)))
    return [v * g for v in out]


def flyby(x, rate):
    a, b = int(0.3 * rate), len(x) - int(0.3 * rate)
    y = x[a:b]
    f = int(1.0 * rate)
    for i in range(f):
        y[i] *= i / f; y[-1 - i] *= i / f
    g = 10 ** ((TARGET_DB + 2 - max(rms_db(y[k:k + rate]) for k in range(0, len(y) - rate, rate // 2))) / 20)
    return [v * g for v in y]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    x, r = read(os.path.join(SRC, "helicopter.wav"))
    write(os.path.join(OUT, "SFX_Helicopter_Rotor_Loop.wav"), loop(x, r), r)
    x, r = read(os.path.join(SRC, "heli.wav"))
    write(os.path.join(OUT, "SFX_Helicopter_FlyBy.wav"), flyby(x, r), r)
