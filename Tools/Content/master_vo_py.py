"""master_vo.py without ffmpeg (23.12.2026): the same chain in plain Python, plus trimming of the silence at both ends.

Trim, high-pass 80 Hz, compressor (-26 dB, 3.5:1), radio band 260-4800 Hz for Vural's radio lines, gain to -13 LUFS, limiter 0.89.
Run:  decode_mp3.ps1 <mp3 folder> <wav folder>;  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/master_vo_py.py <wav folder> <out folder>
      then import_new_vo.py in the editor. A Vural line is radio unless its row in vo_lines.json says "radio": false.
"""
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from trim_vo import read, write
TARGET, RATE = -13.0, 44100


def biquad(x, b, a):
    b0, b1, b2 = (v / a[0] for v in b); a1, a2 = a[1] / a[0], a[2] / a[0]; x1 = x2 = y1 = y2 = 0.0; out = []
    for v in x:
        y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2, x1, y2, y1 = x1, v, y1, y; out.append(y)
    return out


def cut(x, hz, high):
    w = 2 * math.pi * hz / RATE; c, al = math.cos(w), math.sin(w) / math.sqrt(2); k = (1 + c) / 2 if high else (1 - c) / 2
    return biquad(x, (k, -2 * k if high else 2 * k, k), (1 + al, -2 * c, 1 - al))


def lufs(x):
    """BS.1770 at 44.1 kHz: K-weighting, 400 ms blocks, both gates. A take shorter than a block is padded by repeating its mean."""
    y = biquad(biquad(x, (1.5308412300503478, -2.6509799951547297, 1.1690790799215869), (1, -1.6636551132560204, 0.7125954280732254)), (1, -2, 1), (1, -1.9891696736297957, 0.9891990357870394))
    n, h = int(RATE * .4), int(RATE * .1); e = [v * v for v in y]
    bl = [sum(e[i:i + n]) / min(n, len(e) - i) for i in range(0, max(1, len(e) - n + 1), h)]
    f = lambda m: -0.691 + 10 * math.log10(m + 1e-12)
    g = [m for m in bl if f(m) > -70] or bl; t = f(sum(g) / len(g)) - 10; g = [m for m in g if f(m) > t] or g
    return f(sum(g) / len(g))


def trim(x):
    h = RATE // 100; env = [max(map(abs, x[i:i + h])) for i in range(0, len(x) - h, h)]; th = max(env) * 0.018
    on = [i for i, v in enumerate(env) if v > th]; a, b = max(0, on[0] * h - int(.03 * RATE)), min(len(x), (on[-1] + 1) * h + int(.14 * RATE)); y = x[a:b]
    for i in range(200): y[i] *= i / 200
    k = int(.09 * RATE)
    for i in range(k): y[-1 - i] *= i / k
    return y


def compress(x):
    at, rl, env, out = math.exp(-1 / (.006 * RATE)), math.exp(-1 / (.12 * RATE)), 0.0, []; th = 10 ** (-26 / 20)
    for v in x:
        a = abs(v); env = (at if a > env else rl) * env + (1 - (at if a > env else rl)) * a
        out.append(v * (env / th) ** (1 / 3.5 - 1) if env > th else v)
    return out


def limit(x, top=.89):
    look, rl, g, out, n = int(.002 * RATE), math.exp(-1 / (.06 * RATE)), 1.0, [], len(x)
    need = [min(1.0, top / abs(v)) if abs(v) > top else 1.0 for v in x]; hot = [i for i, v in enumerate(need) if v < 1]; tgt = [1.0] * n
    for i in hot:
        for j in range(max(0, i - look), i + 1):
            if need[i] < tgt[j]: tgt[j] = need[i]
    for i, v in enumerate(x):
        g = min(tgt[i], 1 - (1 - g) * rl) if tgt[i] >= g else g + (tgt[i] - g) * .12
        out.append(max(-top, min(top, v * g)))
    return out


def master(job):
    src, dst, radio = job; x, rate = read(src); assert rate == RATE, src
    raw = len(x) / RATE; y = compress(cut(trim(x), 80, True))
    if radio: y = cut(cut(cut(cut(y, 260, True), 260, True), 4800, False), 4800, False)
    was = lufs(y); g = max(-12.0, min(26.0, TARGET - was))
    for _ in range(3):                      # the limiter takes level away again
        z = limit([v * 10 ** (g / 20) for v in y]); now = lufs(z)
        if abs(now - TARGET) < .5: break
        g += max(-3, min(3, TARGET - now))
    write(dst, z, RATE)
    return os.path.basename(src)[:-4], raw, len(z) / RATE, was, now, radio


if __name__ == "__main__":
    os.makedirs(sys.argv[2], exist_ok=True)
    rows = {l["asset"]: l for l in json.load(open(os.path.join(HERE, "vo_lines.json"), encoding="utf-8"))}
    jobs = [(os.path.join(sys.argv[1], f), os.path.join(sys.argv[2], f), "_Vural_" in f and rows.get(f[:-4], {}).get("radio", True)) for f in sorted(os.listdir(sys.argv[1])) if f.endswith(".wav")]
    with ProcessPoolExecutor(5) as ex: res = list(ex.map(master, jobs))
    now = sorted(r[4] for r in res); print("lines", len(res), "| LUFS min %.1f median %.1f max %.1f | %.0f s of speech" % (now[0], now[len(now) // 2], now[-1], sum(r[2] for r in res)))
    print("off target:", [(r[0], round(r[4], 1)) for r in res if abs(r[4] - TARGET) > 2]); print("radio:", [r[0] for r in res if r[5]])
    print("cut more than 0.8 s:", [(r[0], round(r[1], 1), round(r[2], 1)) for r in res if r[1] - r[2] > .8])
