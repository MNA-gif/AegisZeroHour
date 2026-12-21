# GDD §4.8 Gore rule · procedural exit-wound spatter masks (Not in GDD, Karahan 21.12.2026; no downloads).
# Writes Tools/Content/Textures/T_Spatter_0..3.png: grayscale 512x512 height masks (white = thick liquid). Blood that went
# through a body hits the wall behind it as a dense core, a fan of elongated drops whose tails point the way they flew
# (+Y of the image, = the decal's Z axis, down a wall), and fine mist dots. The grey level is the liquid's thickness:
# the decal material (setup_gore.py) turns it into a wet bump, a dark core and a thinner, redder rim.
# Run with any Python 3 (no packages).
import math, os, random, struct, zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Textures")
N = 512


def write_png(path, px):
    raw = b"".join(b"\0" + bytes(px[y * N:(y + 1) * N]) for y in range(N))
    def chunk(t, c): return struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 0, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def field_of(balls):
    """Metaball field; balls are (x, y, r, sx, sy, a): an ellipse stretched by sx / sy along angle a."""
    field = [0.0] * (N * N)
    for bx, by, r, sx, sy, a in balls:
        ca, sa = math.cos(a), math.sin(a)
        reach = r * 3.2 * max(sx, sy)
        x0, x1 = max(0, int(bx - reach)), min(N - 1, int(bx + reach) + 1)
        y0, y1 = max(0, int(by - reach)), min(N - 1, int(by + reach) + 1)
        r2 = r * r
        rr = reach * reach
        for y in range(y0, y1 + 1):
            dy = y - by
            row = y * N
            for x in range(x0, x1 + 1):
                dx = x - bx
                u = (dx * ca + dy * sa) / sx
                v = (-dx * sa + dy * ca) / sy
                d2 = u * u + v * v + 0.3
                if d2 < rr:
                    field[row + x] += r2 / d2 * (1.0 - d2 / rr)
    return field


def to_height(field, threshold=1.0):
    """Liquid thickness: 0 outside, rising smoothly from the rim to 1 deep inside (thick blobs saturate)."""
    out = []
    for f in field:
        t = (f - threshold * 0.82) / (threshold * 2.4)
        t = max(0.0, min(1.0, t))
        out.append(int(255 * math.sqrt(t) * (t > 0)))
    return out


def spatter(seed):
    rnd = random.Random(seed)
    cx, cy = N * 0.5 + rnd.uniform(-15, 15), N * 0.3 + rnd.uniform(-10, 10)
    balls = []
    # Dense core: merging blobs.
    for _ in range(rnd.randint(30, 42)):
        balls.append((cx + rnd.gauss(0, 26), cy + rnd.gauss(0, 20), rnd.uniform(8, 20), 1.0, 1.0, 0.0))
    # Fan of flying drops: elongated along their flight (+Y spread), bigger near the core, with a thin tail behind.
    for _ in range(rnd.randint(70, 110)):
        a = rnd.gauss(math.pi / 2, 0.55)
        d = 40 + abs(rnd.gauss(0, 95))
        if d > 300:
            continue
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        if not (8 < x < N - 8 and 8 < y < N - 8):
            continue
        r = rnd.uniform(1.8, 7.5) * (1.3 - d / 400)
        stretch = 1.0 + min(2.8, d / 70) * rnd.uniform(0.6, 1.0)
        balls.append((x, y, r, 1.0, stretch, a - math.pi / 2))
        if r > 3 and rnd.random() < 0.55:   # the tail: a few shrinking dots back toward the origin
            for k in range(1, rnd.randint(3, 6)):
                bx = x - math.cos(a) * r * stretch * 0.9 * k
                by = y - math.sin(a) * r * stretch * 0.9 * k
                balls.append((bx, by, r * 0.45 / k ** 0.5, 1.0, 1.4, a - math.pi / 2))
    # Runs: thick drops that slid down (+Y) from the core.
    for _ in range(rnd.randint(2, 4)):
        x, y = cx + rnd.gauss(0, 25), cy + rnd.uniform(10, 30)
        r0 = rnd.uniform(5, 9)
        L = rnd.uniform(90, 220)
        steps = int(L / 4)
        for k in range(steps):
            t = k / steps
            x += rnd.gauss(0, 0.6); y += 4
            balls.append((x, y, max(1.4, r0 * (1 - 0.65 * t)), 1.0, 1.0, 0.0))
        balls.append((x, y + 4, r0 * 0.9, 1.0, 1.2, 0.0))   # bead at the end of the run
    # Mist: tiny dots all around, densest near the core.
    for _ in range(rnd.randint(220, 320)):
        a = rnd.gauss(math.pi / 2, 1.0)
        d = abs(rnd.gauss(0, 120)) + 20
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        if 4 < x < N - 4 and 4 < y < N - 4:
            balls.append((x, y, rnd.uniform(0.9, 2.0), 1.0, 1.0, 0.0))
    return to_height(field_of(balls))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i in range(4):
        write_png(os.path.join(OUT, "T_Spatter_%d.png" % i), spatter(4100 + i * 31))
        print("T_Spatter_%d" % i)
