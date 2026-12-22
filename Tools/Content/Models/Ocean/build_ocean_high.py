"""Chapter 4, upper half: the golden floors above the clouds - winter garden, marble gallery, rotunda, stairs, throne room, roof terrace.
x, y are level coordinates, z = 0 is the garden floor (the level puts everything at z = 12000)."""
PARTS = {}


def part(f): PARTS[f.__name__] = f; return f


def column(k, x, y, z0, z1, r=62, mat="Marble", trim="Gold", n=20):
    """Fluted column with gold base and capital."""
    k.box(x - r * 1.55, x + r * 1.55, y - r * 1.55, y + r * 1.55, z0, z0 + r * 0.35, mat, bevel=3); k.tube((x, y, z0 + r * 0.35), (x, y, z0 + r * 0.6), r * 1.4, trim, 28); k.tube((x, y, z0 + r * 0.6), (x, y, z0 + r * 0.95), r * 1.25, trim, 28, r * 1.02)
    H0, H1 = z0 + r * 0.95, z1 - r * 1.5; k.tube((x, y, H0), (x, y, H1), r * 0.92, mat, n * 2, r * 0.84, caps=False)
    for i in range(n): t = 2 * math.pi * i / n; k.tube((x + r * 0.9 * math.cos(t), y + r * 0.9 * math.sin(t), H0), (x + r * 0.82 * math.cos(t), y + r * 0.82 * math.sin(t), H1), r * 0.105, mat, 6, r * 0.095, caps=False)
    k.tube((x, y, H1), (x, y, H1 + r * 0.2), r * 1.0, trim, 28); k.tube((x, y, H1 + r * 0.2), (x, y, z1 - r * 0.45), r * 0.95, trim, 28, r * 1.45); k.box(x - r * 1.55, x + r * 1.55, y - r * 1.55, y + r * 1.55, z1 - r * 0.45, z1, mat, bevel=3)


def ring(k, c, R, z0, z1, d, mat, n=48, a0=0.0, a1=360.0, bevel=0.0):
    """Ring of boxes: inner radius R, depth d outwards."""
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n; t = math.radians(a); w = 2 * (R + d) * math.tan(math.radians((a1 - a0) / n / 2)); q = R + d / 2; k.obox((c[0] + q * math.cos(t), c[1] + q * math.sin(t), (z0 + z1) / 2), (d, w + 0.4, z1 - z0), mat, a, bevel=bevel)


def disc(k, c, R, z, mat, n=64, deep=12): k.tube((c[0], c[1], z - deep), (c[0], c[1], z), R, mat, n)


def tall_window(k, side, u0, u1, z0, z1, at, frame="Gold"):
    """Arched window in a wall y = at (side 'y') or x = at: pane, mullions, round top as a fan."""
    def B(u, v, a, b, m, d, **q): k.box(u, v, at - d, at + d, a, b, m, **q) if side == "y" else k.box(at - d, at + d, u, v, a, b, m, **q)
    B(u0, u1, z0, z1, "Glass", 1.5, bevel=0); n = max(2, round((u1 - u0) / 150))
    for i in range(n + 1): u = u0 + (u1 - u0) * i / n; B(u - 5, u + 5, z0, z1, frame, 8, bevel=1.5)
    for z in (z0 + 5, z0 + (z1 - z0) * 0.42, z0 + (z1 - z0) * 0.72, z1 - 5): B(u0, u1, z - 5, z + 5, frame, 8, bevel=1.5)


def tree(name, seed, h=520, spread=260, leaves=620):
    k = Kit(name, seed); R = k.rnd; tips = []

    def limb(p, d, L, r, depth):
        q = tuple(p[i] + d[i] * L for i in range(3)); k.tube(p, q, r, "Bark", 9, r * 0.68, caps=False)
        if depth == 0: tips.append(q); return
        if depth < 3: tips.append(q)
        for _ in range(3 if depth > 1 else 2):
            a, e = R.uniform(0, 6.283), R.uniform(0.45, 0.95); s = _norm(_cross(d, (math.cos(a), math.sin(a), 0.2))); limb(q, _norm(tuple(d[i] * math.cos(e) + s[i] * math.sin(e) + (0.12 if i == 2 else 0) for i in range(3))), L * R.uniform(0.62, 0.8), r * 0.62, depth - 1)
    limb((0, 0, -10), _norm((R.uniform(-0.12, 0.12), R.uniform(-0.12, 0.12), 1)), h * 0.42, h * 0.034, 4)
    for i in range(leaves):
        c = R.choice(tips); s = R.uniform(14, 26); o = tuple(c[j] + R.gauss(0, spread * 0.11) for j in range(3)); a, b = R.uniform(0, 6.283), R.uniform(-0.6, 0.6)
        u = (math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)); w = _norm(_cross(u, _norm((R.gauss(0, 0.5), R.gauss(0, 0.5), 1)))); n = _norm(_cross(u, w)); n = n if n[2] > 0 else tuple(-v for v in n); col = (R.uniform(0, 0.35), 0, R.random(), 1)
        P = [tuple(o[j] + u[j] * s * e + w[j] * s * f + n[j] * g for j in range(3)) for e, f, g in ((-1, 0, 0), (0, -0.42, 3), (1.1, 0, -5), (0, 0.42, 3))]
        for fl, m in ((False, 1), (True, -1)): k.poly(P, [_norm((n[0] * m, n[1] * m, n[2] * m + 0.4))] * 4, "Leaf", col, flip=fl)
    return k


@part
def garden():
    X0, X1, Y = 18940, 22400, 1600; out = []
    f = Kit("SM_Ocean_Garden_Floor", 51); f.tiles(X0, X1, -260, 260, 0, "Marble", 260, gap=1.6, base="Gold"); f.tiles(20350, 21150, 260, 1500, 0, "Marble", 260, gap=1.6, base="Gold")
    f.box(18200, X0, -350, -310, -40, 0, "Gold", bevel=2); f.box(18200, X0, 310, 350, -40, 0, "Gold", bevel=2)
    beds = ((X0, X1, -Y, -270), (X0, 20340, 270, Y), (21160, X1, 270, Y))
    for a, b, c, d in beds:
        n, m = round((b - a) / 90), round((d - c) / 90); P = [[(a + (b - a) * i / n, c + (d - c) * j / m, 12 + 26 * math.sin(i * 1.3 + a) * math.sin(j * 0.9) * (0 if i in (0, n) or j in (0, m) else 1) + (0 if i in (0, n) or j in (0, m) else f.rnd.uniform(0, 18))) for j in range(m + 1)] for i in range(n + 1)]; f.grid(P, "Soil")
        for q in ((a, b, c, c + 16), (a, b, d - 16, d), (a, a + 16, c, d), (b - 16, b, c, d)): f.box(*q, -20, 40, "MarbleWall", bevel=4)
        f.box(a, b, c, d, -40, -6, "Dark", bevel=0)
    out.append(f)
    w = Kit("SM_Ocean_Garden_Glasshouse", 52); nrib = 10; H, top = 620, 1450                          # gold ribs that bend into the roof, glass between
    prof = [(-Y, 0), (-Y, H), (-Y * 0.86, H + 330), (-Y * 0.55, top - 180), (0, top), (Y * 0.55, top - 180), (Y * 0.86, H + 330), (Y, H), (Y, 0)]
    for i in range(nrib + 1):
        x = X0 + 30 + (X1 - X0 - 60) * i / nrib; w.path([(x, y, z) for y, z in prof], 13, "Gold", 10)
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
        for i in range(nrib):
            a, b = X0 + 30 + (X1 - X0 - 60) * i / nrib, X0 + 30 + (X1 - X0 - 60) * (i + 1) / nrib; n = _norm((0, z1 - z0, -(y1 - y0))); n = n if n[1] * (0 - y0) + n[2] * (300 - z0) > 0 else tuple(-v for v in n); w.poly([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], [n] * 4, "Glass", (0, 0, 0.5, 1))
    for y, z in prof[1:-1]: w.tube((X0 + 30, y, z), (X1 - 30, y, z), 9, "Gold", 8)
    for y in (-Y, Y):
        w.box(X0, X1, y - 26, y + 26, -40, 70, "MarbleWall", bevel=4)
        for z in (230, 420): w.tube((X0 + 30, y, z), (X1 - 30, y, z), 6, "Gold", 8)
    for x, s, h in ((X0, 1, (Y - 262, Y + 262, 0, 420)), (X1, -1, (Y - 240, Y + 240, 0, 440))): w.wall((x, -Y), (x, Y), 0, 1450, -s, "MarbleWall", holes=[h], out="MarbleWall", trim="Gold", glow="Warm", wide=290, rows=(0.3, 0.4, 0.3), deep=30)
    out.append(w)
    p = Kit("SM_Ocean_Pond", 53); ring(p, (0, 0), 240, 0, 46, 34, "Marble", 36, bevel=4); ring(p, (0, 0), 236, 46, 50, 40, "Gold", 36); disc(p, (0, 0), 242, 4, "TileDark", 36); disc(p, (0, 0), 241, 32, "Water", 36, 2)
    p.tube((0, 0, 4), (0, 0, 120), 24, "Marble", 20, 16); p.tube((0, 0, 120), (0, 0, 138), 30, "Gold", 28, 96); p.tube((0, 0, 132), (0, 0, 138), 90, "Water", 28); p.ball((0, 0, 168), 26, "Gold"); out.append(p)
    out += [tree("SM_Ocean_Tree_A", 61), tree("SM_Ocean_Tree_B", 62, 430, 300), tree("SM_Ocean_Tree_C", 63, 640, 330, 760)]
    b = Kit("SM_Ocean_Bush", 64)
    for i in range(260):
        a, e, r = b.rnd.uniform(0, 6.283), b.rnd.uniform(0, 1.45), b.rnd.uniform(34, 62); d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e) * 0.85); o = tuple(d[j] * r for j in range(3)); u = _norm(_cross(d, (0, 0, 1) if e < 1.3 else (1, 0, 0))); v = _cross(d, u); s = b.rnd.uniform(9, 17); col = (b.rnd.uniform(0, 0.4), 0, b.rnd.random(), 1)
        P = [tuple(o[j] + v[j] * s * q + u[j] * s * g + d[j] * l for j in range(3)) for q, g, l in ((-1, 0, 0), (0, -0.5, 4), (1.2, 0, 9), (0, 0.5, 4))]
        for fl, m in ((False, 1), (True, -1)): b.poly(P, [_norm(tuple(d[j] * 0.8 * m + (0.3 if j == 2 else 0) for j in range(3)))] * 4, "Leaf", col, flip=fl)
    out.append(b); return out


@part
def gallery():
    X0, X1, Y, H = 22400, 27400, 1200, 1300; bays = [(x, x + 520, 90, 960) for x in range(22640, 27200, 800)]
    f = Kit("SM_Ocean_Gallery_Floor", 71); f.tiles(X0, X1, -Y, Y, 0, "Marble", 250, gap=1.6, base="Gold"); f.box(X0, X1, -170, 170, -4, 0.8, "MarbleDark", bevel=0)
    for y in (-176, 176): f.box(X0, X1, y - 6, y + 6, -4, 1.4, "Gold", bevel=0)
    w = Kit("SM_Ocean_Gallery_Walls", 72); kw = dict(out="MarbleWall", trim="Gold", glow="Warm", wide=268, rows=(0.24, 0.52, 0.24))
    for y, s in ((-Y, 1), (Y, -1)):
        w.wall((X0, y), (X1, y), 0, H, s, "MarbleWall", holes=[(b[0] - X0, b[1] - X0, b[2], b[3]) for b in bays], **kw)
        for b in bays: tall_window(w, "y", b[0], b[1], b[2], b[3], y - s * 12)
        w.box(X0, X1, y, y + s * 34, H - 120, H - 86, "Gold", bevel=6); w.box(X0, X1, y, y + s * 60, H - 60, H, "MarbleWall", bevel=8)
    w.wall((X0 + 32, -Y), (X0 + 32, Y), 0, H, -1, "MarbleWall", holes=[(Y - 240, Y + 240, 0, 440)], deep=30, **{q: v for q, v in kw.items()})
    w.wall((X1, -Y), (X1, Y), 0, H, 1, "MarbleWall", holes=[(Y - 300, Y + 300, 0, 560)], deep=30, **kw)
    for x in range(22500, 27400, 800):
        for y in (-930, 930): column(w, x if x > X0 + 120 else X0 + 150, y, 0, H - 60, 58)
    c = Kit("SM_Ocean_Gallery_Ceiling", 73); c.ceiling(X0, X1, -Y, Y, H, "Plaster", beam="Gold", every=600, glow=None)
    h = Kit("SM_Ocean_Chandelier", 74)
    for R, z in ((130, 0), (86, 46), (40, 84)):
        for i in range(24): a, b = 2 * math.pi * i / 24, 2 * math.pi * (i + 1.05) / 24; h.tube((R * math.cos(a), R * math.sin(a), z), (R * math.cos(b), R * math.sin(b), z), 5, "Gold", 8, caps=False)
        for i in range(round(R / 9)): t = 2 * math.pi * i / round(R / 9); h.tube((R * math.cos(t), R * math.sin(t), z), (R * math.cos(t), R * math.sin(t), z + 14), 5, "Gold", 8); h.ball((R * math.cos(t), R * math.sin(t), z + 24), 8, "Warm", 10, 8, 1.5)
        for i in range(3): t = 2.094 * i; h.tube((R * math.cos(t), R * math.sin(t), z), (0, 0, z + 60), 2, "Gold", 6)
    h.tube((0, 0, -30), (0, 0, 420), 5, "Gold", 10); h.ball((0, 0, -36), 16, "Gold")
    s = Kit("SM_Ocean_Statue", 75); s.box(-70, 70, -70, 70, 0, 130, "MarbleDark", bevel=6); s.box(-76, 76, -76, 76, 118, 132, "Gold", bevel=3)                 # a hand that holds the sun
    s.tube((0, 0, 130), (0, 0, 236), 26, "Marble", 18, 34); s.ball((0, 0, 262), 44, "Marble", 16, 10, 0.8)
    for i, (a, L) in enumerate(((0.2, 78), (0.95, 92), (1.65, 96), (2.35, 90), (4.4, 66))): p0 = (30 * math.cos(a * 1.35), 30 * math.sin(a * 1.35), 276); p1 = (62 * math.cos(a * 1.35), 62 * math.sin(a * 1.35), 276 + L * 0.55); p2 = (46 * math.cos(a * 1.35), 46 * math.sin(a * 1.35), 276 + L); s.tube(p0, p1, 13, "Marble", 10, 11); s.ball(p1, 11.5, "Marble", 10, 8); s.tube(p1, p2, 11, "Marble", 10, 8); s.ball(p2, 8.4, "Marble", 10, 8)
    s.ball((0, 0, 372), 42, "Gold", 24, 16)
    b = Kit("SM_Ocean_Marble_Bench", 76); b.box(-110, 110, -30, 30, 40, 54, "Marble", bevel=4); b.box(-90, -60, -24, 24, 0, 40, "MarbleDark", bevel=3); b.box(60, 90, -24, 24, 0, 40, "MarbleDark", bevel=3); b.box(-112, 112, -31, 31, 36, 40, "Gold", bevel=1)
    cv = Kit("SM_Ocean_Marble_Cover", 77); cv.box(-150, 150, -36, 36, 0, 22, "MarbleDark", bevel=4); cv.box(-140, 140, -28, 28, 22, 104, "Marble", bevel=5); cv.box(-150, 150, -36, 36, 104, 118, "MarbleDark", bevel=4); cv.box(-120, 120, -30, 30, 58, 64, "Gold", bevel=1)
    return [f, w, c, h, s, b, cv]


@part
def rotunda():
    """Round hall, 48 m across: where Vural waits. Doors west and east."""
    C, R, H, N = (29800, 0), 2400, 1150, 24
    f = Kit("SM_Ocean_Rotunda_Floor", 81); disc(f, C, R + 60, -3, "Gold", 72, 30)
    for i, (r0, r1, m) in enumerate(((0, 430, "MarbleDark"), (445, 900, "Marble"), (915, 1010, "MarbleDark"), (1022, 1600, "Marble"), (1615, 1700, "MarbleDark"), (1712, R + 40, "Marble"))):
        n = (24, 24, 48, 36, 48, 48)[i]
        for j in range(n):
            g = 0.9 / max(r1, 1); a, b = 2 * math.pi * j / n + g, 2 * math.pi * (j + 1) / n - g; col = (0, 0, f.rnd.random(), 1); P = lambda r, t: (C[0] + r * math.cos(t), r * math.sin(t), 0.0); q = [P(r1, a), P(r1, (a + b) / 2), P(r1, b)] + ([P(r0, b), P(r0, (a + b) / 2), P(r0, a)] if r0 else [P(0, 0)])
            f.poly(q, [(0, 0, 1)] * len(q), m, col, uv=[(p[0] / 200, p[1] / 200) for p in q])
    w = Kit("SM_Ocean_Rotunda_Walls", 82); seg = 360.0 / N
    for i in range(N):
        a0, a1 = math.radians(seg * (i - 0.5)), math.radians(seg * (i + 0.5)); a, b = (C[0] + R * math.cos(a0), R * math.sin(a0)), (C[0] + R * math.cos(a1), R * math.sin(a1)); L = math.dist(a, b); door = i in (0, N // 2); win = not door and i % 2 == 1
        w.wall(a, b, 0, H, 1, "MarbleWall", holes=[(L / 2 - 300, L / 2 + 300, 0, 560)] if door else [(L / 2 - 200, L / 2 + 200, 120, 900)] if win else [], out="MarbleWall", trim="Gold", glow=None if win else "Warm", wide=210, rows=(0.24, 0.52, 0.24), deep=30)
        t = math.radians(seg * i)
        if win:
            q = R * math.cos(math.radians(seg / 2)) + 14; s = (-math.sin(t), math.cos(t)); o = (C[0] + q * math.cos(t), q * math.sin(t)); w.obox((o[0], o[1], 510), (3, 400, 780), "Glass", seg * i, bevel=0)
            for u in (-200, -67, 67, 200): w.obox((o[0] + s[0] * u, o[1] + s[1] * u, 510), (16, 10, 780), "Gold", seg * i, bevel=1.5)
            for z in (124, 450, 680, 896): w.obox((o[0], o[1], z), (16, 400, 10), "Gold", seg * i, bevel=1.5)
    ring(w, C, R * 0.965, H - 60, H, 160, "Gold", 48, bevel=6); ring(w, C, R * 0.95, H - 110, H - 60, 160, "MarbleWall", 48, bevel=6)
    for i in range(12): t = math.radians(15 + 30 * i); column(w, C[0] + 2020 * math.cos(t), 2020 * math.sin(t), 0, H - 60, 74, "Marble" if i % 2 else "MarbleDark")
    d = Kit("SM_Ocean_Rotunda_Dome", 83); n, m = 48, 9                                     # coffered dome with an eye of light
    P = lambda i, j: (lambda e, t: (C[0] + (R + 30) * math.cos(e) * math.cos(t), (R + 30) * math.cos(e) * math.sin(t), H + 1050 * math.sin(e)))(math.radians(9.0 * i), 2 * math.pi * j / n)
    for i in range(m - 1):
        for j in range(n):
            q = [P(i, j), P(i, j + 1), P(i + 1, j + 1), P(i + 1, j)]; c = tuple(sum(p[a] for p in q) / 4 for a in range(3)); nr = _norm((C[0] - c[0], -c[1], H - 200 - c[2])); d.poly(q, [nr] * 4, "Plaster", (0, 0, 0.5, 1), flip=True)
    for j in range(0, n, 4): d.path([P(i, j) for i in range(m)], 16, "Gold", 8)
    for i in range(0, m, 2):
        for j in range(n): d.tube(P(i, j), P(i, j + 1), 12, "Gold", 8, caps=False)
    d.tube((C[0], 0, H + 1010), (C[0], 0, H + 1030), 780, "Warm", 48); ring(d, C, 760, H + 960, H + 1030, 60, "Gold", 48)
    return [f, w, d]


@part
def stairs():
    X0, X1, X2, Y = 32200, 34000, 34000, 900
    k = Kit("SM_Ocean_Stairs_Flight", 91); k.stairs((X0 + 150, 0, 0), (X1 - 100, 0, 900), 1100, "Marble", "Gold", solid=True); k.tiles(X0 - 60, X0 + 150, -Y, Y, 0, "Marble", 210, gap=1.6, base="Gold"); k.tiles(X1 - 100, X1 + 10, -Y, Y, 900, "Marble", 220, gap=1.6, base="Gold")
    for y, s in ((-560, 1), (560, 1)):
        L = X1 - 100 - X0 - 150; p = math.degrees(math.atan2(900, L)); k.obox(((X0 + X1 + 50) / 2, y, 498), (math.hypot(L, 900) + 40, 46, 130), "MarbleDark", 0, p, bevel=5); k.obox(((X0 + X1 + 50) / 2, y, 566), (math.hypot(L, 900) + 50, 58, 14), "Gold", 0, p, bevel=3)
    for y0, y1 in ((-Y, -583), (583, Y)): k.box(X0, X1, y0, y1, -20, 0.0, "MarbleDark", bevel=0)
    w = Kit("SM_Ocean_Stairs_Walls", 92); H = 1900
    for y, s in ((-Y, 1), (Y, -1)):
        w.wall((X0 - 40, y), (X1, y), 0, H, s, "MarbleWall", holes=[(400, 760, 380, 1500), (1080, 1440, 620, 1600)], out="MarbleWall", trim="Gold", glow=None, wide=230, rows=(0.2, 0.3, 0.3, 0.2), deep=30)
        for u, z0, z1 in ((400, 380, 1500), (1080, 620, 1600)): tall_window(w, "y", X0 - 40 + u, X0 + 320 + u, z0, z1, y - s * 12)
    w.wall((X0 - 10, -Y), (X0 - 10, Y), 0, H, -1, "MarbleWall", holes=[(Y - 300, Y + 300, 0, 560)], out="MarbleWall", trim="Gold", deep=30); w.wall((X1, -Y), (X1, Y), 0, H, 1, "MarbleWall", holes=[(Y - 330, Y + 330, 0, 900 + 640)], out="MarbleWall", trim="Gold", deep=20)
    c = Kit("SM_Ocean_Stairs_Ceiling", 93); c.ceiling(X0 - 40, X1, -Y, Y, H, "Plaster", beam="Gold", every=600, glow="Warm", lamp=(200, 16)); return [k, w, c]


@part
def throne():
    """z = 0 of these meshes is the throne room floor (900 above the garden)."""
    X0, X1, Y, H = 34000, 39400, 2400, 1900; bays = [(x, x + 620, 60, 1450) for x in range(34340, 39000, 960)]
    f = Kit("SM_Ocean_Throne_Floor", 101); f.tiles(X0, X1, -Y, Y, 0, "MarbleDark", 300, gap=1.8, base="Gold"); f.box(X0 + 40, 37900, -230, 230, -4, 0.8, "Marble", bevel=0)
    for y in (-238, 238): f.box(X0 + 40, 37900, y - 8, y + 8, -4, 1.6, "Gold", bevel=0)
    for i, r in enumerate((980, 860, 740)): disc(f, (38600, 0), r, 18 * (i + 1), "Marble", 56, 20); ring(f, (38600, 0), r - 6, 18 * i + 12, 18 * (i + 1) + 0.6, 8, "Gold", 56)
    w = Kit("SM_Ocean_Throne_Walls", 102); kw = dict(out="MarbleWall", trim="Gold", wide=320, rows=(0.2, 0.3, 0.3, 0.2), deep=30)
    for y, s in ((-Y, 1), (Y, -1)):
        w.wall((X0, y), (X1, y), 0, H, s, "MarbleWall", holes=[(b[0] - X0, b[1] - X0, b[2], b[3]) for b in bays], **kw)
        for b in bays: tall_window(w, "y", b[0], b[1], b[2], b[3], y - s * 12)
        w.box(X0, X1, y, y + s * 46, H - 180, H - 140, "Gold", bevel=8)
        for x in range(34180, 39400, 960): column(w, x, y + s * 420, 0, H - 40, 84, "MarbleDark")
    w.wall((X0 + 10, -Y), (X0 + 10, Y), 0, H, -1, "MarbleWall", holes=[(Y - 330, Y + 330, 0, 640)], **dict(kw, deep=8)); w.wall((X1, -Y), (X1, Y), 0, H, 1, "MarbleWall", holes=[(Y - 320, Y + 320, 0, 620)] + [(u, u + 900, 120, 1500) for u in (420, 3480)], **kw)
    for u in (-1980, 1080): tall_window(w, "x", u, u + 900, 120, 1500, X1 + 12)
    for i in range(28):                                                                    # sun of gold behind the throne, over the way out
        t = math.pi * (i + 0.5) / 28; r1 = 1180 if i % 2 else 900; w.obox((X1 - 16, (430 + r1) / 2 * math.cos(t), 760 + (430 + r1) / 2 * math.sin(t) * 0.8), (10, r1 - 430, 26 if i % 2 else 40), "Gold", 0, 0, math.degrees(math.atan2(math.sin(t) * 0.8, math.cos(t))), bevel=2)
    c = Kit("SM_Ocean_Throne_Ceiling", 103); c.ceiling(X0, X1, -Y, Y, H, "Plaster", beam="Gold", every=770, glow="Warm", lamp=(360, 20), along="y")
    m = Kit("SM_Ocean_Throne_Machine", 104)                                                # what the throne hangs in: cables and glass
    for a in (-60, -20, 20, 60, 100, 140, 180, 220, 260):
        t = math.radians(a + 90); p = [(190 * math.cos(t), 190 * math.sin(t), 0), (230 * math.cos(t), 230 * math.sin(t), 240), (170 * math.cos(t), 170 * math.sin(t), 520), (60 * math.cos(t), 60 * math.sin(t), 700), (30 * math.cos(t), 30 * math.sin(t), 1000), (30 * math.cos(t), 30 * math.sin(t), 1830)]; m.path(p, 9 if a % 40 else 14, "Rubber" if a % 60 else "Gold", 10)
    ring(m, (0, 0), 150, 640, 700, 40, "Gold", 24, bevel=4); ring(m, (0, 0), 140, 632, 640, 40, "Warm", 24); m.tube((0, 0, 700), (0, 0, 1830), 24, "Steel", 14)
    return [f, w, c, m]


@part
def terrace():
    """Roof terrace, z = 0 is its floor (900 above the garden): balustrade, landing ring, nothing but clouds."""
    X0, X1, Y = 39430, 43600, 2000
    f = Kit("SM_Ocean_Terrace", 111); f.tiles(X0, X1, -Y, Y, 0, "Marble", 300, 60, 1.8, base="Gold"); f.box(X0, X1, -Y, Y, -240, -70, "MarbleWall", bevel=10); ring(f, (41900, 0), 760, -6, 1.6, 40, "Gold", 64); ring(f, (41900, 0), 700, -6, 1.8, 10, "Warm", 64)
    for a, b in (((X0, -Y), (X1, -Y)), ((X1, -Y), (X1, Y)), ((X0, Y), (X1, Y))):
        L = math.dist(a, b); yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); f.obox((m[0], m[1], 10), (L + 40, 40, 20), "Marble", yaw, bevel=3); f.obox((m[0], m[1], 104), (L + 40, 44, 14), "Marble", yaw, bevel=4)
        for i in range(int(L / 46)):
            t = (i + 0.5) / int(L / 46); x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if i % 10 == 0: f.obox((x, y, 62), (44, 48, 124), "Marble", yaw, bevel=4); f.ball((x, y, 142), 20, "Gold", 14, 10)
            else: f.tube((x, y, 18), (x, y, 50), 6, "Marble", 8, 12); f.tube((x, y, 50), (x, y, 98), 12, "Marble", 8, 6)
    h = Kit("SM_Ocean_Palace", 112)                                                        # outer skin of the golden floors, seen from the lift and the terrace
    h.wall((39440, -2700), (39440, 2700), -900, 2300, -1, "MarbleWall", holes=[(2380, 3020, 0, 620), (720, 1620, 120, 1500), (3780, 4680, 120, 1500)], out="MarbleWall", trim="Gold", wide=300, rows=(0.2, 0.2, 0.2, 0.2, 0.2), deep=8)
    h.box(33900, 39500, -2760, 2760, 1935, 2060, "MarbleWall", bevel=12); h.box(33880, 39520, -2780, 2780, 2060, 2100, "Gold", bevel=8)
    for y in (-2740, 2740): h.box(33900, 39480, y - 8, y + 8, -900, -30, "MarbleWall", bevel=0)
    return [f, h]


@part
def sky():
    """Dome seen from inside (sky and clouds are in its material), and the sea of clouds below the palace."""
    d = Kit("SM_Ocean_SkyDome", 121); n, m, R = 48, 24, 100000.0; P = lambda i, j: (lambda e, t: (R * math.cos(e) * math.cos(t), R * math.cos(e) * math.sin(t), R * math.sin(e)))(math.radians(-90 + 180 * i / m), 2 * math.pi * j / n)
    for i in range(m):
        for j in range(n):
            q = [P(i, j), P(i, j + 1), P(i + 1, j + 1), P(i + 1, j)]; d.poly(q, [_norm(tuple(-v for v in p)) for p in q], "Sky", (0, 0, 0, 1))
    c = Kit("SM_Ocean_CloudSea", 122); g = 100; S = 95000.0; rr = c.rnd; W = [(rr.uniform(0.00012, 0.0007), rr.uniform(0, 6.283), rr.uniform(0, 6.283)) for _ in range(9)]
    def hgt(x, y): return sum(150 * (0.0004 / f) ** 0.6 * math.sin((x * math.cos(a) + y * math.sin(a)) * f + p) for f, a, p in W)
    c.grid([[(math.copysign(abs(u) ** 1.6, u) * S, math.copysign(abs(v) ** 1.6, v) * S, hgt(math.copysign(abs(u) ** 1.6, u) * S, math.copysign(abs(v) ** 1.6, v) * S)) for v in [2 * j / g - 1 for j in range(g + 1)]] for u in [2 * i / g - 1 for i in range(g + 1)]], "Cloud", (0, 0, 0, 1)); return [d, c]


@part
def relics():
    """What Emre leaves: his dog tag (blood on it) and the key card. In centimetres, lying in x / y, held up by scale 1."""
    t = Kit("SM_Ocean_DogTag"); t.box(-2.4, 2.4, -1.4, 1.4, -0.14, 0.14, "Steel", bevel=0.1); t.tube((-1.9, 0, -0.16), (-1.9, 0, 0.16), 0.3, "Dark", 12)
    for i, w in enumerate((1.7, 1.2, 1.5)): t.box(-1.1, -1.1 + w * 1.7, 0.75 - i * 0.6, 0.98 - i * 0.6, 0.12, 0.17, "Dark", bevel=0)
    t.path([(-1.9, 0, 0.1), (-3.6, 0.9, 0.0), (-5.6, 0.5, -0.4), (-7.8, 1.4, -1.6), (-9.4, 0.6, -4.2)], 0.12, "Steel", 6)
    c = Kit("SM_Ocean_KeyCard"); c.box(-4.3, 4.3, -2.7, 2.7, -0.1, 0.1, "White", bevel=0.08); c.box(-4.3, 4.3, 1.3, 1.9, 0.08, 0.13, "Gold", bevel=0); c.box(-3.6, -2.2, -1.2, 0.2, 0.08, 0.14, "Gold", bevel=0)
    g = Kit("SM_Ocean_Cigarette"); g.tube((0, 0, 0), (5.2, 0, 0), 0.42, "White", 12); g.tube((-2.2, 0, 0), (0, 0, 0), 0.43, "Warm", 12); g.tube((5.2, 0, 0), (5.8, 0, 0), 0.4, "RedGlow", 12)
    n = Kit("SM_Ocean_NeckCable")                                                   # plug at 0/0/0, runs up behind the throne
    for i, (y, up) in enumerate(((-7, 150), (0, 175), (7, 160))): n.path([(0, y * 0.35, 0), (14, y * 0.8, 3), (34, y * 1.6, 22), (52, y * 2.4, 70), (60, y * 2.8, up)], 1.7 - 0.3 * (i % 2), "Rubber", 10)
    n.tube((-4, 0, -1), (6, 0, 1), 4.2, "Gold", 18); s = Kit("SM_Ocean_Shield"); s.ball((0, 0, 0), 100, "Glass", 40, 24)
    return [t, c, g, n, s]
