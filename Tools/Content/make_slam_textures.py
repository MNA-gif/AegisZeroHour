# GDD §4.2 Movement system · procedural textures for the landing shock wave (no downloads, no licence).
# Writes to Tools/Content/Textures/:
#   T_SlamCrack_M.png  RGB masks, 512 px: R = cracks (radial cracks with branches + broken rings), G = crater (shattered
#                      centre), B = dust / scorch halo.
#   T_SlamCrack_N.png  tangent-space normal map (DirectX, as UE expects): grooves along the cracks and slightly tilted
#                      slab pieces between them, so the floor reads as broken, not painted.
#   T_SlamNoise.png    tileable fbm value noise, 256 px (dust rings, prop surface detail).
# Run with any Python 3 (no packages): pure zlib PNG writer. Then Tools/Content/setup_slam.py imports them.
import math, os, random, struct, zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Textures")
random.seed(4202)


def write_png(path, w, h, rows, channels):
    raw = b"".join(b"\0" + bytes(r) for r in rows)
    def chunk(t, c): return struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c) & 0xffffffff)
    ctype = {1: 0, 3: 2}[channels]
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ctype, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    print("wrote", os.path.basename(path))


def value_noise(n, cells, seed):
    """Tileable value noise (cells per side), smooth (cosine-free quintic)."""
    rnd = random.Random(seed)
    g = [[rnd.random() for _ in range(cells)] for _ in range(cells)]
    out = [0.0] * (n * n)
    for y in range(n):
        fy = y / n * cells
        y0 = int(fy); ty = fy - y0; y1 = (y0 + 1) % cells
        sy = ty * ty * ty * (ty * (ty * 6 - 15) + 10)
        for x in range(n):
            fx = x / n * cells
            x0 = int(fx); tx = fx - x0; x1 = (x0 + 1) % cells
            sx = tx * tx * tx * (tx * (tx * 6 - 15) + 10)
            a = g[y0][x0] + (g[y0][x1] - g[y0][x0]) * sx
            b = g[y1][x0] + (g[y1][x1] - g[y1][x0]) * sx
            out[y * n + x] = a + (b - a) * sy
    return out


def fbm(n, seed, octaves=5, base=4):
    acc = [0.0] * (n * n)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        layer = value_noise(n, base * (2 ** o), seed + o * 17)
        for i in range(n * n):
            acc[i] += layer[i] * amp
        total += amp
        amp *= 0.5
    return [v / total for v in acc]


# ------------------------------------------------------------------ crack field
N = 512
C = N / 2.0
crack = [0.0] * (N * N)


def stamp_segment(ax, ay, bx, by, wa, wb):
    """Max-blend a tapered line (width wa -> wb px, soft edge) into the crack field."""
    pad = max(wa, wb) + 2
    x0, x1 = max(0, int(min(ax, bx) - pad)), min(N - 1, int(max(ax, bx) + pad) + 1)
    y0, y1 = max(0, int(min(ay, by) - pad)), min(N - 1, int(max(ay, by) + pad) + 1)
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy or 1e-6
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ll))
            px, py = ax + dx * t - x, ay + dy * t - y
            d = math.sqrt(px * px + py * py)
            w = wa + (wb - wa) * t
            v = max(0.0, min(1.0, (w - d) / max(w, 0.6) * 1.4))
            if v > 0.0:
                i = y * N + x
                if v > crack[i]:
                    crack[i] = v


def walk(x, y, ang, length, w0, w1, wobble, branch_p, depth):
    """Concrete cracks run in short straight runs with sharp kinks (not smooth curves)."""
    steps = max(2, int(length / 9.0))
    base = ang
    for s in range(steps):
        t0, t1 = s / steps, (s + 1) / steps
        if random.random() < 0.55:
            ang += random.uniform(-wobble, wobble) * 2.2 + (base - ang) * 0.35
        seg = length / steps * random.uniform(0.7, 1.3)
        nx, ny = x + math.cos(ang) * seg, y + math.sin(ang) * seg
        stamp_segment(x, y, nx, ny, w0 + (w1 - w0) * t0, w0 + (w1 - w0) * t1)
        if depth < 2 and random.random() < branch_p and s > 2:
            side = random.choice((-1, 1))
            walk(nx, ny, ang + side * random.uniform(0.35, 0.85), length * (1 - t1) * random.uniform(0.35, 0.8),
                 (w0 + (w1 - w0) * t1) * 0.6, 0.5, wobble * 1.2, branch_p * 0.5, depth + 1)
        x, y = nx, ny
    return x, y


crater_r = 40.0
primary = random.randint(9, 12)
angles = sorted((i + random.uniform(-0.3, 0.3)) * 2 * math.pi / primary for i in range(primary))
for a in angles:
    r0 = crater_r * random.uniform(0.6, 0.95)
    walk(C + math.cos(a) * r0, C + math.sin(a) * r0, a, random.uniform(170, 228), random.uniform(2.2, 2.9), 0.55, 0.22, 0.16, 0)

# Broken rings: arcs between neighbouring radial cracks at two or three radii.
ring_radii = [random.uniform(70, 95), random.uniform(130, 165), random.uniform(190, 215)]
for ri, rr in enumerate(ring_radii):
    for k in range(primary):
        if random.random() < (0.75 if ri == 0 else 0.5 if ri == 1 else 0.3):
            a0, a1 = angles[k], angles[(k + 1) % primary] + (2 * math.pi if k == primary - 1 else 0)
            segs = max(3, int((a1 - a0) * rr / 6))
            px, py = None, None
            r = rr * random.uniform(0.92, 1.08)
            for s in range(segs + 1):
                a = a0 + (a1 - a0) * s / segs
                r += random.uniform(-3.5, 3.5) if random.random() < 0.4 else 0.0
                x, y = C + math.cos(a) * r, C + math.sin(a) * r
                if px is not None:
                    stamp_segment(px, py, x, y, 1.3 - ri * 0.25, 1.3 - ri * 0.25)
                px, py = x, y

# Crater: irregular shattered disc with many short cracks.
crater = [0.0] * (N * N)
lobes = [random.uniform(0.85, 1.15) for _ in range(9)]
for y in range(N):
    for x in range(N):
        dx, dy = x - C, y - C
        r = math.sqrt(dx * dx + dy * dy)
        if r > crater_r * 1.5:
            continue
        a = (math.atan2(dy, dx) + math.pi) / (2 * math.pi) * 9
        i0 = int(a) % 9; f = a - int(a)
        edge = crater_r * (lobes[i0] * (1 - f) + lobes[(i0 + 1) % 9] * f)
        crater[y * N + x] = max(0.0, min(1.0, (edge - r) / 6.0 + 0.5))
for _ in range(46):
    a = random.uniform(0, 2 * math.pi)
    r = random.uniform(0, crater_r * 0.9)
    x, y = C + math.cos(a) * r, C + math.sin(a) * r
    walk(x, y, random.uniform(0, 2 * math.pi), random.uniform(10, 26), 1.2, 0.5, 0.4, 0.0, 2)
# Hairlines: many thin short cracks off the main ones.
for _ in range(70):
    a = random.uniform(0, 2 * math.pi)
    r = random.uniform(crater_r, 215)
    walk(C + math.cos(a) * r, C + math.sin(a) * r, a + random.uniform(-1.4, 1.4), random.uniform(12, 40), 0.75, 0.45, 0.3, 0.0, 2)

# Slab pieces: each sector between radial cracks (and between ring radii) tilts / sinks a little.
sector_off = {}
def sector_height(x, y):
    dx, dy = x - C, y - C
    r = math.sqrt(dx * dx + dy * dy)
    a = math.atan2(dy, dx) % (2 * math.pi)
    k = 0
    for i, ang in enumerate(angles):
        if a >= ang % (2 * math.pi):
            k = i
    band = sum(1 for rr in ring_radii if r > rr)
    key = (k, band)
    if key not in sector_off:
        sector_off[key] = (random.uniform(-0.16, 0.06), random.uniform(-0.0012, 0.0012), random.uniform(-0.0012, 0.0012))
    h, sx, sy = sector_off[key]
    fade = max(0.0, 1.0 - r / 235.0)
    return (h + sx * dx + sy * dy) * fade

noise = fbm(N, 77, 5, 8)
mask_rows, height = [], [0.0] * (N * N)
halo = [0.0] * (N * N)
for y in range(N):
    for x in range(N):
        i = y * N + x
        dx, dy = x - C, y - C
        r = math.sqrt(dx * dx + dy * dy)
        halo[i] = max(0.0, min(1.0, math.exp(-(r / 150.0) ** 2) * (0.35 + 0.7 * noise[i]) - 0.1))
        rim = max(0.0, 1.0 - r / 250.0)  # nothing reaches the decal edge
        crack[i] *= min(1.0, rim * 4.0)
        halo[i] *= min(1.0, rim * 3.0)
        height[i] = -crack[i] ** 0.7 - crater[i] * (0.3 + 0.25 * noise[i]) + sector_height(x, y) + (noise[i] - 0.5) * 0.06

for y in range(N):
    row = bytearray()
    for x in range(N):
        i = y * N + x
        row += bytes((int(255 * crack[i]), int(255 * crater[i]), int(255 * halo[i])))
    mask_rows.append(row)

K = 3.2
normal_rows = []
for y in range(N):
    row = bytearray()
    for x in range(N):
        hx = height[y * N + min(N - 1, x + 1)] - height[y * N + max(0, x - 1)]
        hy = height[min(N - 1, y + 1) * N + x] - height[max(0, y - 1) * N + x]
        nx, ny, nz = -hx * K, -hy * K, 1.0
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        row += bytes((int((nx / l * 0.5 + 0.5) * 255), int((ny / l * 0.5 + 0.5) * 255), int((nz / l * 0.5 + 0.5) * 255)))
    normal_rows.append(row)

os.makedirs(OUT, exist_ok=True)
write_png(os.path.join(OUT, "T_SlamCrack_M.png"), N, N, mask_rows, 3)
write_png(os.path.join(OUT, "T_SlamCrack_N.png"), N, N, normal_rows, 3)

M = 256
nz = fbm(M, 913, 5, 4)
lo, hi = min(nz), max(nz)
write_png(os.path.join(OUT, "T_SlamNoise.png"), M, M,
          [bytes(int(255 * (nz[y * M + x] - lo) / (hi - lo)) for x in range(M)) for y in range(M)], 1)
