# GDD §4.8 Gore rule · procedural blood splat masks for the gore decals (no downloads).
# Writes Tools/Content/Textures/T_Splat_0..5.png: grayscale 256x256 masks (white = liquid), each a main blob with an
# uneven rim, satellite droplets and a few streaks running out from it (impact direction = +Y of the image), and
# T_Pool.png (a soft round pool with a lobed edge). Run with any Python 3 (no packages): pure zlib PNG writer.
import math, os, random, struct, zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Textures")
N = 256


def write_png(path, px):
    raw = b"".join(b"\0" + bytes(px[y * N:(y + 1) * N]) for y in range(N))
    def chunk(t, c): return struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 0, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def smooth(d, w):
    """Signed distance -> coverage, soft over w pixels."""
    return max(0.0, min(1.0, 0.5 - d / w))


def metaballs(balls, threshold=1.0, soft=0.18):
    """balls: (x, y, r). Field = sum r^2 / d^2; coverage = smoothstep around the threshold (organic merging)."""
    field = [0.0] * (N * N)
    for bx, by, r in balls:
        reach = r * 4.0
        x0, x1 = max(0, int(bx - reach)), min(N - 1, int(bx + reach) + 1)
        y0, y1 = max(0, int(by - reach)), min(N - 1, int(by + reach) + 1)
        r2 = r * r
        for y in range(y0, y1 + 1):
            dy2 = (y - by) ** 2
            row = y * N
            for x in range(x0, x1 + 1):
                d2 = (x - bx) ** 2 + dy2 + 0.25
                field[row + x] += r2 / d2 * max(0.0, 1.0 - d2 / (reach * reach))
    out = []
    for f in field:
        t = max(0.0, min(1.0, (f - threshold * (1 - soft)) / (2 * threshold * soft)))
        out.append(int(255 * t * t * (3 - 2 * t)))
    return out


def splat(seed):
    """Impact splat: dense core of merging blobs, a few tapering runs (direction of travel = +Y) and fine spatter."""
    rnd = random.Random(seed)
    cx, cy = 128 + rnd.uniform(-6, 6), 104 + rnd.uniform(-6, 6)
    balls = []
    for _ in range(rnd.randint(26, 36)):
        balls.append((cx + rnd.gauss(0, 15), cy + rnd.gauss(0, 13), rnd.uniform(5, 13)))
    # Runs: wobbly lines of shrinking blobs, fanning out around +Y.
    for _ in range(rnd.randint(2, 5)):
        a = rnd.gauss(math.pi / 2, 0.45)
        L = rnd.uniform(45, 105)
        x, y = cx + math.cos(a) * 14, cy + math.sin(a) * 14
        r0 = rnd.uniform(4.5, 7.5)
        steps = int(L / 3)
        for k in range(steps):
            t = k / steps
            a += rnd.gauss(0, 0.04)
            x += math.cos(a) * 3; y += math.sin(a) * 3
            balls.append((x, y, max(0.9, r0 * (1 - t) ** 0.8)))
        if rnd.random() < 0.7:   # a drop at the end of the run
            balls.append((x + math.cos(a) * 4, y + math.sin(a) * 4, r0 * rnd.uniform(0.5, 0.8)))
    # Spatter: many fine drops, denser along +Y, smaller further out.
    for _ in range(rnd.randint(50, 80)):
        a = rnd.gauss(math.pi / 2, 1.1)
        d = 30 + abs(rnd.gauss(0, 38))
        if d > 120:
            continue
        balls.append((cx + math.cos(a) * d, cy + math.sin(a) * d, rnd.uniform(0.7, 3.2) * (1.25 - d / 150)))
    return metaballs(balls)


def pool(seed):
    """Pool under a body: one wide puddle with a soft, gently wavy rim and a few side lobes."""
    rnd = random.Random(seed)
    balls = [(128 + rnd.gauss(0, 22), 128 + rnd.gauss(0, 22), rnd.uniform(16, 26)) for _ in range(30)]
    balls += [(128 + math.cos(a) * 70, 128 + math.sin(a) * 70, rnd.uniform(8, 14))
              for a in [rnd.uniform(0, 6.28) for _ in range(6)]]
    return metaballs(balls, threshold=1.0, soft=0.3)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i in range(6):
        write_png(os.path.join(OUT, "T_Splat_%d.png" % i), splat(1000 + i * 17))
        print("T_Splat_%d" % i)
    write_png(os.path.join(OUT, "T_Pool.png"), pool(77))
    print("T_Pool")
