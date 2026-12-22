"""GDD §4.12 stash (Nebil 22.12.2026): SFX_Stash_Open, the lock clicks and the LED strips short out with an electric crackle.

Built from CC0 recordings of rubberduck (OpenGameArt, see ThirdPartyLicenses/CC0_Sounds.md):
  sfx2_sfx100v2_lock_open_01 = the lock, bang_fw_02 = firework crackle (the snaps), sfx1_noise_02 = hiss (the arc buzz)
FLICKER is the same list as UAegisEconomyTuning.StashLedFlicker, so the crackle cuts out when the light does.
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_stash_sfx.py <folder with the source WAVs>
then: Tools/Content/setup_stash_sound.py in the editor.
"""
import array, math, os, random, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
lib = open(os.path.join(HERE, "make_real_sfx.py"), encoding="utf-8").read()
SRC, RATE = sys.argv[1], 48000
exec(lib[lib.index("def read"):lib.index("def fade")])       # read, resample, mono, onepole

FLICKER = [1.0, 0.1, 0.85, 0.8, 0.08, 0.7, 0.1, 0.55, 0.6, 0.05, 0.4, 0.1, 0.25, 0.05]
OFF_TIME = 0.7               # s, StashLedOffTime
TAIL = 0.15
random.seed(2212)
STEP = OFF_TIME / len(FLICKER)
N = int((OFF_TIME + TAIL) * RATE)


def norm(x):
    p = max(map(abs, x)) or 1.0
    return [v / p for v in x]


def gate(t):
    """Level of the light at t, with 2 ms edges."""
    i = int(t / STEP)
    if i >= len(FLICKER): return 0.0
    a = FLICKER[i - 1] if i else 1.0
    return a + (FLICKER[i] - a) * min(1.0, (t - i * STEP) / 0.002)


crackle = norm(onepole(onepole(mono("bang_fw_02"), 900, True), 900, True))
hiss = norm(onepole(mono("sfx1_noise_02"), 1500, True))
lock = norm(onepole(mono("sfx2_sfx100v2_lock_open_01"), 6500))

# Arc buzz: a spark at every half wave of the mains (100 Hz), sagging as the power dies; no two sparks are the same.
arc = [0.0] * N
t = 0.0
while t < OFF_TIME:
    at, src, amp = int(t * RATE), random.randrange(len(hiss) - 500), random.uniform(0.25, 1.0) ** 1.5
    for k in range(min(430, N - at)):
        arc[at + k] += hiss[src + k] * amp * math.exp(-k / 75.0)
    t += random.uniform(0.92, 1.08) / (100 - 38 * t / OFF_TIME)
arc = [math.tanh(4 * v) for v in norm(arc)]
crackle = [math.tanh(3 * v) for v in crackle]

# Snaps: the loudest moments of the firework crackle, one at every jump of the light.
W = 240
env = [max(map(abs, crackle[k:k + W])) for k in range(0, len(crackle) - 3000, W)]
loud = []
for k in sorted(range(len(env)), key=lambda k: -env[k]):
    if all(abs(k - o) > 8 for o in loud): loud.append(k)
    if len(loud) == 8: break
snaps = [0.0] * N
for i, level in enumerate(FLICKER):
    before = FLICKER[i - 1] if i else 0.0
    if abs(level - before) < 0.2: continue
    at, src = int(i * STEP * RATE), max(0, loud[i % len(loud)] * W - 40)
    grain = resample(crackle[src:src + 2600], random.uniform(0.9, 1.35))
    g = 0.95 * max(level, before)
    for k, v in enumerate(grain[:N - at]):
        snaps[at + k] += v * g * math.exp(-k / (420.0 if level > before else 130.0))

out = []
for i in range(N):
    s = i / RATE
    v = arc[i] * 0.8 * gate(s) + crackle[i % len(crackle)] * 0.4 * gate(s) + snaps[i] * 0.7
    out.append(v + (lock[i] * 0.55 if i < len(lock) else 0.0))
# The case rings a little: two short echoes from inside the metal.
for d, g in ((0.0031, 0.28), (0.0073, 0.18)):
    n = int(d * RATE)
    out = [v + (out[i - n] * g if i >= n else 0.0) for i, v in enumerate(out)]
out = [math.tanh(3.0 * v) for v in norm(out)]
f = int(0.08 * RATE)
out = [v * 0.85 * min(1.0, i / 48, (N - i) / f) for i, v in enumerate(norm(out))]      # 1 ms fade in: no pop

path = os.path.join(HERE, "Audio", "SFX_Stash_Open.wav")
pk = array.array("h", [int(max(-1, min(1, v)) * 32767) for v in out])
with open(path, "wb") as fh:
    fh.write(b"RIFF" + struct.pack("<I", 36 + len(pk) * 2) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16))
    fh.write(b"data" + struct.pack("<I", len(pk) * 2) + pk.tobytes())
print("WROTE", path, "%.2f s" % (N / RATE))
S = int(STEP * RATE)
for i, level in enumerate(FLICKER + [0] * int(TAIL / STEP)):
    x = out[i * S:(i + 1) * S]
    print("%.2f s  light %.2f  sound %5.1f dB" % (i * STEP, level, 20 * math.log10(math.sqrt(sum(v * v for v in x) / len(x)) + 1e-6)))
