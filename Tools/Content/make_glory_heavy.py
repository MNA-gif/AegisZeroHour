"""GDD §4.8 Glory Kill, heavy finish (Nebil 22.12.2026): the extra sound layer of the tear / crush moments.

INTERIM: built from our own gore mixes (Tools/Content/Audio/Gore, CC0 recordings, ThirdPartyLicenses/CC0_Sounds.md), pitched
down and stacked. ElevenLabs effects are meant to replace them: put WAVs with the same names in Audio/GloryHeavy.
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_glory_heavy.py
then: Tools/Content/setup_glory_heavy.py in the editor.
"""
import array, math, os, random, struct

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT, RATE = os.path.join(HERE, "Audio", "Gore"), os.path.join(HERE, "Audio", "GloryHeavy"), 48000
random.seed(2212)


def read(name):
    d = open(os.path.join(SRC, "SFX_Gore_%s.wav" % name), "rb").read()
    i = d.index(b"data") + 8
    a = array.array("h", d[i:i + (len(d) - i) // 2 * 2])
    return [v / 32768 for v in a]


def pitch(x, p):
    out = []
    for i in range(int((len(x) - 2) / p)):
        t = i * p; k = int(t); out.append(x[k] + (x[k + 1] - x[k]) * (t - k))
    return out


def lowpass(x, fc):
    k, y, out = 1 - math.exp(-2 * math.pi * fc / RATE), 0.0, []
    for v in x:
        y += k * (v - y); out.append(y)
    return out


def thump(f0, f1, t):
    out, ph = [], 0.0
    for i in range(int(t * 2.2 * RATE)):
        s = i / RATE; ph += 2 * math.pi * (f1 + (f0 - f1) * math.exp(-s / .04)) / RATE
        out.append(math.sin(ph) * math.exp(-s / (t * .45)) * min(1, s / .002))
    return out


def loud(x):
    w = RATE // 10
    return 10 * math.log10(max(sum(v * v for v in x[i:i + w]) / w for i in range(0, max(1, len(x) - w), w // 4)) + 1e-12)


def save(name, length, target, *layers):
    """layers: (start s, gain, samples)"""
    x = [0.0] * int(length * RATE)
    for at, g, y in layers:
        m = max(map(abs, y)) or 1; a = int(at * RATE)
        for i in range(min(len(y), len(x) - a)): x[a + i] += y[i] * g / m
    e = int(length * .25 * RATE)
    for i in range(e): x[-1 - i] *= i / e
    g = 10 ** ((target - loud(x)) / 20)
    x = [math.tanh(v * g) * .97 for v in x]
    raw = array.array("h", (int(v * 32767) for v in x)).tobytes()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "SFX_GloryHeavy_%s.wav" % name), "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(raw)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16) + b"data" + struct.pack("<I", len(raw)) + raw)
    print("%-12s %.2f s %6.1f dB" % (name, length, loud(x)))


tear, bone, pop, cut = ([read("%s_%02d" % (k, i)) for i in range(1, n + 1)] for k, n in (("LimbTear", 5), ("BoneCrack", 6), ("HeadPop", 4), ("Slice", 4)))
for i in range(3):
    # Slow fibres: short grains of the tears, closer and louder until it gives way.
    layers, t = [(0, .30, lowpass(pitch(tear[i], .45), 1800))], 0.0
    while t < .36:
        src = random.choice(tear); a = random.randrange(int(.05 * RATE), int(.5 * RATE)); n = int(.045 * RATE)
        grain = [v * math.sin(math.pi * k / n) for k, v in enumerate(src[a:a + n])]
        layers.append((t, .25 + .75 * t / .36, pitch(grain, random.uniform(.55, .8)))); t += random.uniform(.02, .05) * (1.3 - t)
    save("Strain_%02d" % (i + 1), .55, -15, *layers)
for i in range(4):
    save("Tear_%02d" % (i + 1), 1.6, -7, (0, 1.0, pitch(tear[i], .74)), (.02, .8, pitch(bone[i], .72)), (.09, .6, pitch(cut[i], .7)), (.16, .5, pitch(tear[i + 1], .6)), (0, .7, thump(85, 36, .24)))
for i in range(4):
    save("Crush_%02d" % (i + 1), 1.5, -7, (0, 1.0, pitch(pop[i], .72)), (0, .9, pitch(bone[i + 2], .66)), (.05, .6, pitch(bone[i], .85)), (.12, .5, pitch(tear[i], .65)), (0, 1.0, thump(95, 32, .30)))
for i in range(3):
    save("BladeRip_%02d" % (i + 1), 1.2, -9, (0, 1.0, pitch(cut[i], .78)), (.05, .7, pitch(tear[i + 2], .85)), (.10, .4, pitch(bone[i], .9)))
for i in range(3):
    save("BoneSnap_%02d" % (i + 1), 1.1, -8, (0, 1.0, pitch(bone[i * 2], .74)), (.03, .7, pitch(bone[i * 2 + 1], .9)), (0, .8, thump(100, 40, .2)))
