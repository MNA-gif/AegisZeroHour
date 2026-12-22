"""GDD §4.8 Glory Kill, heavy finish: ElevenLabs takes (flow rGHmmjS6cuh7jAgfNLe2, 23.12.2026) -> Tools/Content/Audio/GloryHeavy.

Cuts the silence at the start (the hit must land on the frame), keeps the loudest stretch, levels, fades out.
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_glory_heavy_el.py <folder of 48 kHz mono WAVs named Tear_01.wav ...>
then: Tools/Content/setup_glory_heavy.py in the editor. make_glory_heavy.py makes the interim versions from our own recordings.
"""
import array, math, os, struct, sys

OUT, RATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "GloryHeavy"), 48000
#            length s, level dB, seconds kept before the peak
KIND = {"Strain": (.60, -15, .45), "Tear": (1.7, -7, .12), "Crush": (1.6, -7, .05), "BladeRip": (1.3, -9, .25), "BoneSnap": (1.2, -8, .04)}


def loud(x):
    w = RATE // 10
    return 10 * math.log10(max(sum(v * v for v in x[i:i + w]) / w for i in range(0, max(1, len(x) - w), w // 4)) + 1e-12)


for f in sorted(os.listdir(sys.argv[1])):
    name = f[:-4]; length, target, lead = KIND[name.split("_")[0]]
    d = open(os.path.join(sys.argv[1], f), "rb").read(); i = d.index(b"data") + 8
    a = array.array("h"); a.frombytes(d[i:i + (len(d) - i) // 2 * 2]); x = [v / 32768 for v in a]
    peak = max(range(len(x)), key=lambda k: abs(x[k]))
    s = max(0, peak - int(lead * RATE)); n = min(int(length * RATE), len(x) - s); y = x[s:s + n]
    # the sound starts where it is first heard: not later than 12 ms into the file
    gate = 0.06 * max(map(abs, y)); k = next(j for j, v in enumerate(y) if abs(v) > gate); y = y[max(0, k - 200):]
    for j in range(200): y[j] *= j / 200
    e = int(len(y) * .25)
    for j in range(e): y[-1 - j] *= j / e
    g, dry = 10 ** ((target - loud(y)) / 20), y
    for _ in range(4):          # the soft limiter takes some level away again
        y = [math.tanh(v * g) * .97 for v in dry]; g *= 10 ** (max(-3, min(3, target - loud(y))) / 20)
    raw = array.array("h", (int(v * 32767) for v in y)).tobytes()
    open(os.path.join(OUT, "SFX_GloryHeavy_%s.wav" % name), "wb").write(b"RIFF" + struct.pack("<I", 36 + len(raw)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16) + b"data" + struct.pack("<I", len(raw)) + raw)
    print("%-12s peak at %.2f of %.2f s -> %.2f s, %.1f dB, clip %.1f%%" % (name, peak / RATE, len(x) / RATE, len(y) / RATE, loud(y), 100 * sum(abs(v) > .95 for v in y) / len(y)))
