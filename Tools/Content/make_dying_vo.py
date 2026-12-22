"""Turns Malik's shouted lines into a dying man's (death scene, 22.12.2026). Pure Python: no ffmpeg or numpy needed.

Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_dying_vo.py <folder with VO_Malik_*.wav> <breath.wav> <out folder>
(both exported from Unreal), then import with import_mastered_vo.py.
Slower and a little lower (WSOLA + resample), half of the voice replaced by whisper (LPC envelope, noise excitation),
trembling, the pauses between the phrases opened and filled with laboured breaths, strength fading to the last word.
"""
import glob, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trim_vo import read, write

SLOW, PITCH = 1.10, 0.94            # length of the speech; pitch
WHISPER = (0.35, 0.75)              # share of whisper at the start and the end of a line
FADE = {"VO_Malik_01": (1.0, 0.8), "VO_Malik_02": (0.95, 0.7), "VO_Malik_03": (1.0, 0.45)}
GAP_MIN, GAP_OPEN = 0.09, 0.55      # a pause this long (s) in the source becomes this long
MAX_GAPS = {"VO_Malik_01": 1, "VO_Malik_02": 2, "VO_Malik_03": 4}
TARGET_RMS, PEAK, BREATH = 0.17, 0.89, 0.30


def resample(x, f):
    n = int((len(x) - 1) / f)
    return [x[int(i * f)] * (1 - (i * f) % 1) + x[int(i * f) + 1] * ((i * f) % 1) for i in range(n)]


def stretch(x, f, rate):
    """WSOLA: changes the length by f, keeps the pitch."""
    w = int(rate * 0.04); h = w // 2; s = int(rate * 0.010)
    win = [0.5 - 0.5 * math.cos(2 * math.pi * i / w) for i in range(w)]
    out = [0.0] * (int(len(x) * f) + 2 * w); prev = 0; k = 0
    while True:
        a = int(k * h / f)
        if a + w + s >= len(x): break
        if k:
            ref = x[prev + h:prev + h + w:8]
            a = max(range(max(0, a - s), a + s, 4), key=lambda q: sum(p * v for p, v in zip(ref, x[q:q + w:8])))
        for i in range(w): out[k * h + i] += x[a + i] * win[i]
        prev = a; k += 1
    return out[:k * h + h]


def whisper(x, rate, rnd):
    """Same mouth shape (LPC), noise instead of the vocal cords."""
    w = int(rate * 0.03); h = w // 2; order = 26
    win = [0.5 - 0.5 * math.cos(2 * math.pi * i / w) for i in range(w)]
    out = [0.0] * (len(x) + w)
    for p in range(0, len(x) - w, h):
        fr = [x[p + i] * win[i] for i in range(w)]
        pre = [fr[i] - 0.9 * (fr[i - 1] if i else 0) for i in range(w)]
        r = [sum(pre[i] * pre[i - l] for i in range(l, w)) for l in range(order + 1)]
        if r[0] < 1e-5: continue
        a, e = [1.0] + [0.0] * order, r[0] * 1.0001
        for m in range(1, order + 1):
            k = -sum(a[j] * r[m - j] for j in range(m)) / e
            b = a[:]
            for j in range(1, m + 1): a[j] = b[j] + k * b[m - j]
            e *= 1 - k * k
        y = []
        for i in range(w):
            v = rnd.gauss(0, 1) * win[i]
            for j in range(1, min(i, order) + 1): v -= a[j] * y[i - j]
            y.append(v)
        g = math.sqrt(sum(v * v for v in fr) / (sum(v * v for v in y) or 1))
        for i in range(w): out[p + i] += y[i] * g
    return out[:len(x)]


def gaps(x, rate):
    h = int(rate * 0.01)
    env = [math.sqrt(sum(v * v for v in x[i:i + h]) / h) for i in range(0, len(x) - h, h)]
    th = max(env) * 0.07; out = []; i = 0
    while i < len(env):
        j = i
        while j < len(env) and env[j] < th: j += 1
        if j - i >= GAP_MIN * 100 and i > 5 and j < len(env) - 5: out.append((i * h, j * h))
        i = max(j, i + 1)
    return out


def main(src, breath, dst):
    os.makedirs(dst, exist_ok=True)
    b, br = read(breath)
    b = resample(b, 0.86 * br / 44100)
    pk = max(map(abs, b)); b = [v / pk for v in b]
    for f in sorted(glob.glob(os.path.join(src, "VO_Malik_*.wav"))):
        name = os.path.splitext(os.path.basename(f))[0]; rnd = random.Random(name)
        x, rate = read(f)
        x = stretch(resample(x, PITCH), SLOW * PITCH, rate)
        ws = whisper(x, rate, rnd); n = len(x); y = []; lp = 0.0
        for i in range(n):
            t = i / n; s = WHISPER[0] + (WHISPER[1] - WHISPER[0]) * t
            trem = 1 - 0.22 * (0.5 + 0.5 * math.sin(2 * math.pi * 6.3 * i / rate + 2 * math.sin(2 * math.pi * 0.9 * i / rate)))
            lp += 0.45 * (x[i] - lp)                       # the voiced part loses its edge
            f0, f1 = FADE[name]
            y.append((lp * math.sqrt(1 - s) + ws[i] * math.sqrt(s)) * trem * (f0 + (f1 - f0) * t))
        g = sorted(sorted(gaps(x, rate), key=lambda q: q[0] - q[1])[:MAX_GAPS[name]])
        rms = math.sqrt(sum(v * v for v in y) / n); k = TARGET_RMS / rms
        y = [math.tanh(v * k / PEAK) * PEAK for v in y]    # soft limiter

        def gasp(sec):
            m = min(int(sec * rate), len(b)); st = rnd.randrange(0, max(1, len(b) - m)); c = int(rate * 0.06)
            return [b[st + i] * BREATH * min(1, i / c, (m - i) / c) for i in range(m)]
        out = gasp(0.6); last = 0
        for a, e in g:
            mid = (a + e) // 2
            out += y[last:mid] + gasp(GAP_OPEN); last = mid
        out += y[last:] + gasp(1.0 if name.endswith("3") else 0.35)
        write(os.path.join(dst, name + ".wav"), out, rate)
        print(name, "%.2f s -> %.2f s" % (n / rate / SLOW, len(out) / rate), "breaths", len(g) + 2, "peak %.2f" % max(map(abs, out)))


if __name__ == "__main__":
    main(*sys.argv[1:4])
