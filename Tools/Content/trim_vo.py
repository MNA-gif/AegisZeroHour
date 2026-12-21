"""Trims the silence around short voice takes (hurt grunts) and normalises their peak.

The ElevenLabs MP3s are decoded by importing them into Unreal and exporting WAV (as for make_heli_loop.py).
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/trim_vo.py <folder with the WAVs> <out folder>
Each WAV: start 30 ms before the first sample above THRESHOLD_DB (of the peak), end 80 ms after the last one,
20 ms fade in / 60 ms fade out, peak to PEAK_DB. Prints the old and new length.
A take that holds several sounds with a gap of at least SPLIT_GAP s between them (ElevenLabs often says a grunt
twice) is split: <name>_a.wav, <name>_b.wav ... Files with "Breath" in the name are never split.
"""
import array, math, os, struct, sys

THRESHOLD_DB = -34.0
PEAK_DB = -2.0
PRE, POST, FADE_IN, FADE_OUT = 0.03, 0.08, 0.02, 0.06
SPLIT_GAP = 0.15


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
    a = array.array("h", (max(-32767, min(32767, int(v * 32767))) for v in x))
    data = a.tobytes()
    open(path, "wb").write(b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " +
                           struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) + b"data" + struct.pack("<I", len(data)) + data)


def segments(x, rate, split):
    """(first, last) envelope windows of each sound; one segment when split is False."""
    peak = max(abs(v) for v in x) or 1.0
    thr = peak * 10 ** (THRESHOLD_DB / 20)
    win = int(rate * 0.01)
    env = [max(abs(v) for v in x[i:i + win]) for i in range(0, len(x), win)]
    on = [i for i, e in enumerate(env) if e >= thr]
    if not split:
        return [(on[0], on[-1])], win, peak
    gap = int(SPLIT_GAP / 0.01)
    segs = [[on[0], on[0]]]
    for i in on[1:]:
        if i - segs[-1][1] > gap: segs.append([i, i])
        else: segs[-1][1] = i
    return [tuple(s) for s in segs], win, peak


def trim(x, rate, seg, win, peak):
    a = max(0, seg[0] * win - int(PRE * rate))
    b = min(len(x), (seg[1] + 1) * win + int(POST * rate))
    y = x[a:b]
    g = 10 ** (PEAK_DB / 20) / peak
    n_in, n_out = int(FADE_IN * rate), int(FADE_OUT * rate)
    for i in range(len(y)):
        f = min(1.0, i / n_in if n_in else 1.0, (len(y) - 1 - i) / n_out if n_out else 1.0)
        y[i] *= g * f
    return y


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.lower().endswith(".wav"):
            continue
        x, rate = read(os.path.join(src, f))
        segs, win, peak = segments(x, rate, "Breath" not in f)
        for k, seg in enumerate(segs):
            y = trim(x, rate, seg, win, peak)
            name = f if len(segs) == 1 else "%s_%s.wav" % (f[:-4], "abcdefgh"[k])
            write(os.path.join(out, name), y, rate)
            print("%-30s %.2f s -> %.2f s" % (name, len(x) / rate, len(y) / rate))
