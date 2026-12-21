# GDD §18.6 Gore sounds - builds Tools/Content/Audio/Gore/*.wav from the CC0 recordings in ThirdPartyLicenses/CC0_Sounds.md.
# Run outside Unreal (needs ffmpeg on PATH):  python -X utf8 -I make_gore_mixes.py <folder with the unpacked packs>
# The folder holds: wet/ (Wet Break 1..10), deep/ (Deep Break 1..10), rip/ (rippingintomeat), slurp/ (impactsplat01..08),
# splat/ (crack11, crack12), squish/ (squish_01..06, squishpop, squishsplat_impact); sub-folders are searched.
# Each hit = bone + wet flesh + a low body thump. Then run setup_gore_sounds.py in the editor.
import array, math, os, random, struct, subprocess, sys

RATE = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Audio", "Gore")
OLD = os.path.join(HERE, "Audio")          # the older glory kill mixes are used as a quiet body layer
SRC = {}
for base in (sys.argv[1], OLD):
    for r, _, fs in os.walk(base):
        for f in fs:
            if f.lower().endswith((".wav", ".mp3", ".flac")) and os.path.abspath(r) != OUT:
                SRC.setdefault(f.lower().split(".")[0], os.path.join(r, f))
CACHE = {}


def read(name):
    if name not in CACHE:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC[name], "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        a = array.array("f"); a.frombytes(raw)
        CACHE[name] = a
    return CACHE[name]


def onepole(x, fc, high):
    k = 1 - math.exp(-2 * math.pi * fc / RATE); y = 0.0; out = []
    for v in x:
        y += k * (v - y); out.append(v - y if high else y)
    return out


def layer(name, at=0.0, db=0.0, pitch=1.0, start=None, length=0.0, lp=0, hp=0):
    """A recording, peak-normalised, its leading silence cut (start=None) so that the attack lands exactly on `at`."""
    x = read(name)
    if start is None:
        m = max(abs(v) for v in x); i = next(i for i, v in enumerate(x) if abs(v) > 0.18 * m)
        x = x[max(0, i - 48):]
    else:
        x = x[int(start * RATE):]
    if length: x = x[:int(length * pitch * RATE)]
    n = int(len(x) / pitch) - 1; y = []
    for i in range(n):
        p = i * pitch; j = int(p); f = p - j
        y.append(x[j] * (1 - f) + x[j + 1] * f)
    if lp: y = onepole(onepole(y, lp, False), lp, False)
    if hp: y = onepole(y, hp, True)
    m = max(abs(v) for v in y) or 1; g = 10 ** (db / 20) / m
    e = min(len(y), int(.03 * RATE))
    y = [v * g for v in y]
    for i in range(e): y[-1 - i] *= i / e
    return at, y


def thump(at=0.0, db=0.0, f0=95.0, f1=42.0, t=0.16):
    out = []; ph = 0.0
    for i in range(int(t * 2.2 * RATE)):
        s = i / RATE; ph += 2 * math.pi * (f1 + (f0 - f1) * math.exp(-s / .035)) / RATE
        out.append(math.sin(ph) * math.exp(-s / (t * .45)) * min(1, s / .002) * 10 ** (db / 20))
    return at, out


def loud(x):
    w = int(.1 * RATE); h = w // 4
    return 10 * math.log10(max(sum(v * v for v in x[i:i + w]) / w for i in range(0, max(1, len(x) - w + 1), h)) + 1e-12)


def save(name, length, target, *layers):
    x = [0.0] * int(length * RATE)
    for at, y in layers:
        a = int(at * RATE)
        for i in range(min(len(y), len(x) - a)): x[a + i] += y[i]
    x = onepole(x, 28, True)
    e = int(min(.12, length * .3) * RATE)
    for i in range(e): x[-1 - i] *= (i / e) ** 1.5
    g = 10 ** ((target - loud(x)) / 20)
    s = lambda v: v if abs(v) < .7 else math.copysign(.7 + .27 * math.tanh((abs(v) - .7) / .27), v)
    a = array.array("h", (int(s(v * g) * 32767) for v in x)); raw = a.tobytes()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(raw)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16) + b"data" + struct.pack("<I", len(raw)) + raw)
    print("%-26s %.2f s  %6.1f dB  peak %.2f" % (name, length, loud([v / 32767 for v in a]), max(abs(v) for v in a) / 32767))


def rips(count, size=.8):
    """The strongest separate tears in the long meat recording: start times just before an attack."""
    x = read("rippingintomeat"); w = int(.05 * RATE)
    env = [math.sqrt(sum(v * v for v in x[i:i + w]) / w) for i in range(0, len(x) - w, w)]
    k = int(size / .05); rate = []
    for i in range(1, len(env) - k):
        rate.append((sum(env[i:i + k]) * max(0.0, env[i + 1] + env[i] - 2 * env[i - 1]), i))
    out = []
    for _, i in sorted(rate, reverse=True):
        if all(abs(i - j) > k for j in out): out.append(i)
        if len(out) == count: break
    return [max(0, i * .05 - .02) for i in out]


L = layer
R = rips(8)
print("tears at", ["%.2f" % r for r in R])
rip = lambda i, at, db, pitch=1.0, length=.75: L("rippingintomeat", at, db, pitch, start=R[i % len(R)], length=length)
wet = lambda i: "wet break %d" % i
deep = lambda i: "deep break %d" % i
imp = lambda i: "impactsplat0%d" % i
sq = lambda i: ["squish_01_0", "squish_02", "squish_03", "squish_04", "squish_05", "squish_06"][i - 1]

for i, (d, w, p) in enumerate([(1, 2, .92), (6, 1, .88), (2, 7, .95), (8, 4, .9), (4, 10, .94), (7, 6, .9)], 1):
    save("SFX_Gore_BoneCrack_%02d" % i, .85, -11, L(deep(d), 0, 0, p), L(wet(w), .004, -4, .95), thump(0, -7))
for i, (w, d, m, p) in enumerate([(3, 1, 6, .9), (4, 6, 5, .86), (8, 2, 1, .92), (6, 8, 2, .88), (7, 4, 5, .95)], 1):
    save("SFX_Gore_LimbTear_%02d" % i, 1.25, -10, L("sfx_glory_rip", 0, -6), rip(i - 1, 0, -3, .95), L(wet(w), .05, 0, p), L(deep(d), .10, -2, p), L(imp(m), .14, -4, .92), thump(.10, -6),
         L(sq(1 + i), .55, -13, .8))
for i, (m, d, w, p) in enumerate([(1, 6, 9, .9), (2, 1, 5, .85), (3, 8, 2, .92), (5, 2, 10, .88)], 1):
    save("SFX_Gore_HeadPop_%02d" % i, 1.2, -9, L("sfx_glory_headpop", 0, -4), L(imp(m), .004, 0, p), L(deep(d), 0, -2, .85), L(wet(w), .03, -5), thump(0, -3, 110, 40, .2),
         L("squishsplat_impact", .22, -10, .8), L(sq(1 + i), .42, -13, .8))
for i, (n, st, m) in enumerate([("crack11", .62, 5), ("crack12", 1.0, 2), ("crack11", 4.1, 6), ("crack12", 4.35, 4)], 1):
    save("SFX_Gore_BloodSpurt_%02d" % i, 1.5, -20, L(imp(m), 0, -2, .8, lp=5200), L(n, .18, -6, .8, start=st, length=1.1, lp=3800, hp=180), L(sq(i), .5, -7, .7, lp=4500), L(sq(i + 2), .85, -10, .65, lp=4000),
         L(sq(6 - i), 1.1, -13, .7, lp=4000))
for i, (n, p) in enumerate([("squish_02", .85), ("squish_03", .8), ("squishsplat_impact", .75), ("squish_05", .8), ("squishpop", .72), ("squish_01_0", .78)], 1):
    save("SFX_Gore_BloodSplat_%02d" % i, .42, -24, L(n, 0, 0, p, lp=6500), L(imp(1 + i), 0, -9, 1.15, length=.2, lp=5000))
for i, (s, m, p) in enumerate([(1, 7, 1.0), (2, 3, 1.1), (3, 4, 1.05), (4, 6, 1.0), (5, 8, .95), (6, 1, 1.15)], 1):
    save("SFX_Gore_FleshHit_%02d" % i, .38, -15, L(sq(s), 0, -1, p), L(imp(m), 0, -3, p, length=.26, lp=7000), thump(0, -4, 140, 60, .09))
for i, (m, s) in enumerate([(4, 6), (6, 1), (7, 3), (2, 5)], 1):
    save("SFX_Gore_Grab_%02d" % i, .5, -16, L(imp(m), 0, -2, .85, length=.35, lp=2600), L(sq(s), .02, -7, .75, lp=3500), thump(0, -2, 120, 55, .11))
for i, (m, w, s) in enumerate([(3, 9, 4), (7, 3, 2), (1, 10, 6), (5, 5, 1)], 1):
    save("SFX_Gore_Slice_%02d" % i, .8, -13, L("sfx_glory_stab", 0, -4), rip(i + 3, .01, -2, 1.12, .5), L(imp(m), .02, -3, 1.05), L(wet(w), .05, -10, 1.1), L(sq(s), .35, -11, .85))
