# GDD §7.2, §19.8 · the glacier Chapter 2 starts on (own models, no pack needed): cracked ice walls, spikes, seracs, drifts, the snowfield
# with crevasses, the mountains on the horizon.
# Vertex colour: R = how deep in the ice (blue), G = snow the shader must not melt (1 = always snow), B = random per block.
# blender --background --factory-startup --python build_glacier.py -- <out folder> [preview.png]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Glacier"]
OBJ = []
clamp = lambda v, a=0.0, b=1.0: max(a, min(b, v))
smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(clamp((v - a) / (b - a)))


def wall(name, seed, width=3000, H=2000):
    """Cliff of leaning ice blocks. Runs along x, the player side is -y, base at z 0. The ends sink back so that pieces overlap."""
    p = Part(name, M); nu, nv = 150, 104
    P, C = [], []
    for i in range(nu + 1):
        u = (i / nu - 0.5) * (width + 300); end = smooth(0.42, 0.5, abs(i / nu - 0.5)); rp, rc = [], []
        for j in range(nv + 1):
            v = j / nv
            if v < 0.12:                                                        # foot: snow and fallen ice
                t = v / 0.12; y, z, face = -620 * (1 - t) ** 1.4, 210 * t * t, 0.35 * t
            elif v < 0.80:
                t = (v - 0.12) / 0.68; y, z, face = 70 * t, 210 + (H - 210) * t, 1.0
            else:
                t = (v - 0.80) / 0.20; y, z, face = 70 + 1500 * t ** 1.2, H + 260 * math.sin(t * 2.2), 1.0 - smooth(0.0, 0.35, t)
            lean = u + z * 0.16
            e1, r1 = cells(lean / 640 + seed, z / 1900 + seed * 1.7, seed); e2, r2 = cells(lean / 250 + seed * 3, z / 620, seed + 5)
            crack = 1 - smooth(0.0, 0.11, e1); crack2 = 1 - smooth(0.0, 0.09, e2)
            strata = math.sin(z / 46.0 + 2.2 * fbm(u / 700, z / 300, seed, 3)) * 0.5
            out = (r1 - 0.35) * 330 + (r2 - 0.5) * 120 - crack * 300 - crack2 * 85 + fbm(u / 330, z / 330, seed, 4) * 75 + strata * 16
            hh = (r1 - 0.5) * 460 * smooth(0.35, 0.80, v) + (r2 - 0.5) * 190 * smooth(0.6, 0.80, v)
            snow = 28 * fbm(u / 260, y / 260, seed + 9, 3) * (1 - face)
            y2 = y - out * face + end * 520
            z2 = z + hh * (1 if v > 0.12 else 0) + snow - end * 160 * v - (60 if j == 0 else 0)
            rp.append((u, y2, z2)); deep = clamp(crack * 0.95 + crack2 * 0.5 + 0.25 * (1 - v) + 0.2 * r2) * face
            rc.append((deep, 1 - smooth(0.05, 0.4, face), r2, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Glacier")
    o = p.done(angle=38, uv=0)
    if sum(q.normal.y * q.area for q in o.data.polygons) < 0:                   # -y in Unreal = +y here
        o.data.flip_normals()
    OBJ.append(o)


def spikes(name, seed, n, r, h):
    rnd = random.Random(seed); p = Part(name, M)
    for k in range(n):
        d = r * math.sqrt(rnd.random()) if k else 0.0; a = rnd.random() * 6.28; x, y = d * math.cos(a), d * math.sin(a)
        hh = h * (1 - 0.65 * d / r) * rnd.uniform(0.6, 1.1); w = hh * rnd.uniform(0.10, 0.17); lx, ly = x * 0.5 + rnd.uniform(-60, 60), y * 0.5 + rnd.uniform(-60, 60)
        rings, sides, rows = 7, 6, []
        tw = rnd.random() * 6
        for i in range(rings):
            t = i / (rings - 1); rr = w * (1 - t) ** 0.8 * (1 + 0.16 * noise.noise((k * 3.1, t * 5, seed))) + 0.8
            rows.append([p.vert((x + lx * t * t + math.cos(tw + q * 6.283 / sides) * rr * (1 + 0.25 * ((q * 7 + k) % 3 - 1)), y + ly * t * t + math.sin(tw + q * 6.283 / sides) * rr, -50 + (hh + 50) * t),
                                (clamp(0.85 - t * 0.9), 1 - smooth(0.0, 0.16, t), rnd.random(), 1)) for q in range(sides)])
        for i in range(rings - 1):
            for q in range(sides):
                p.face((rows[i][q], rows[i][(q + 1) % sides], rows[i + 1][(q + 1) % sides], rows[i + 1][q]), "Glacier")
        p.face(rows[-1], "Glacier")
    OBJ.append(p.done(angle=22, uv=0))


def serac(name, seed, sx, sy, sz):
    """Ice block: a ball cut by random planes, broken surface, snow on top."""
    rnd = random.Random(seed); p = Part(name, M)
    bmesh.ops.create_icosphere(p.bm, subdivisions=5, radius=1.0)
    cuts = []
    for k in range(15):
        a, b = rnd.random() * 6.28, rnd.uniform(-0.25, 0.8); d = Vector((math.cos(a), math.sin(a), b)).normalized(); cuts.append((d, rnd.uniform(0.60, 0.86)))
    for v in p.bm.verts:
        q = v.co.copy(); deep = 0.0
        for d, k in cuts:
            e = q.dot(d) - k
            if e > 0:
                q -= d * e; deep += 0.12
        e1, r1 = cells(q.x * 2.1 + seed, q.y * 2.1, q.z * 2.1); cr = 1 - smooth(0, 0.08, e1)
        q *= 1 - 0.09 * cr + 0.05 * fbm(q.x * 2, q.y * 2, q.z * 2 + seed, 4)
        v[p.col] = (clamp(deep * 0.6 + cr * 0.7 + 0.35 * (0.3 - q.z)), smooth(0.45, 0.62, q.z), r1, 1)
        v.co = U(q.x * sx, q.y * sy, (q.z + 0.35) * sz)
    OBJ.append(p.done(angle=26, uv=0))


def drift(name, seed, sx, sy, h):
    p = Part(name, M); n = 44; P, C = [], []
    for i in range(n + 1):
        rp, rc = [], []
        for j in range(n + 1):
            x, y = i / n * 2 - 1, j / n * 2 - 1; r = math.sqrt(x * x + y * y)
            k = max(0.0, 1 - r) ; crest = math.exp(-((y - 0.25 * math.sin(x * 2.2 + seed)) * 2.4) ** 2)
            z = h * (0.75 * smooth(0, 0.75, k) * (0.45 + 0.55 * crest) + 0.12 * fbm(x * 2.5, y * 2.5, seed, 4) * smooth(0, 0.4, k)) - 14
            rp.append((x * sx, y * sy, z)); rc.append((0, 1, 0, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Glacier", lambda i, j: math.hypot((i + .5) / n * 2 - 1, (j + .5) / n * 2 - 1) < 1.0)
    o = p.done(angle=180, uv=0); facing_up(o); OBJ.append(o)


# ---- Snowfield (level coordinates of L_Ch2_WhiteSilence: put the actor at 0, 0, 0) ----
CRACKS = [[(-9300, -2300), (-8300, -2100), (-7500, -2700), (-6900, -3700), (-6000, -4100), (-5000, -5200)], [(-7600, -2650), (-7900, -3900), (-8600, -5200)],
          [(-9300, 1900), (-8100, 2500), (-7300, 2300), (-6200, 3100), (-5100, 3000), (-4100, 3900), (-3300, 5200)], [(-6200, 3100), (-6600, 4200), (-6400, 5200)],
          [(-4500, -1900), (-4000, -2700), (-4200, -3700), (-3500, -4600)]]


def crack_at(x, y):
    """(0..1 how deep, 0..1 rim) of the crevasses."""
    x += 95 * noise.noise((x / 260, y / 260, 3.0)) + 30 * noise.noise((x / 70, y / 70, 5.0)); y += 95 * noise.noise((x / 260, y / 260, 7.0)) + 30 * noise.noise((x / 70, y / 70, 9.0))
    best = 1e9; wid = 1.0
    for line in CRACKS:
        L = len(line) - 1
        for k, (a, b) in enumerate(zip(line, line[1:])):
            dx, dy = b[0] - a[0], b[1] - a[1]; t = clamp(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy))
            d = math.hypot(x - a[0] - dx * t, y - a[1] - dy * t); w = 26 + 34 * math.sin(math.pi * clamp((k + t) / L * 0.9 + 0.08))
            if d - w < best:
                best, wid = d - w, w
    return smooth(12, -22, best), smooth(130, 10, best)


def rect_dist(x, y, x0, x1, y0, y1):
    return math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))


def field_z(x, y):
    d = rect_dist(x, y, -9000, 2000, -5000, 5000)                                # outside the area the player walks in
    plane = rect_dist(x, y, -8200, -3150, -930, 930); rim = rect_dist(x, y, -3150, -1800, -1050, 1050); shaft = rect_dist(x, y, -1800, 2000, -2000, 2000)
    z = 16 + 34 * fbm(x / 900, y / 420, 1.0, 4) + 9 * fbm(x / 190, y / 90, 4.0, 3)   # sastrugi run with the wind
    z += 120 * math.exp(-(plane / 260) ** 2) * (0.55 + 0.45 * noise.noise((x / 500, y / 500, 2.0))) * smooth(-2600, -3500, x)
    flat = min(smooth(40, 520, rim), smooth(10, 420, shaft)); z = z * flat + (2.5 + 7 * fbm(x / 160, y / 160, 6.0, 3)) * (1 - flat)
    if plane <= 0:
        z = -60.0
    z = max(z, -8.0)
    if d > 0:
        k = d / 1000.0; z += 95 * k ** 1.5 + smooth(0, 1800, d) * 130 * fbm(x / 1500, y / 1500, 8.0, 4)
    return z


def ticks(a, b, c, d, fine, coarse):
    t = [a + (b - a) * i / round((b - a) / coarse) for i in range(round((b - a) / coarse))]
    t += [b + (c - b) * i / round((c - b) / fine) for i in range(round((c - b) / fine))]
    return t + [c + (d - c) * i / round((d - c) / coarse) for i in range(round((d - c) / coarse) + 1)]


def field():
    p = Part("SM_Glacier_Field", M)
    X, Y = ticks(-14000, -9400, -1800, 8000, 38, 190), ticks(-11000, -5400, 5400, 11000, 38, 190)
    P, C = [], []
    for x in X:
        rp, rc = [], []
        for y in Y:
            z = field_z(x, y); cr, rim = crack_at(x, y) if -9600 < x < -3000 and abs(y) > 1500 else (0.0, 0.0)
            rp.append((x, y, z - 330 * cr - 5 * rim)); rc.append((clamp(cr * 1.2), 1 - clamp(cr * 1.6 + rim * 0.35), 0, 1))
        P.append(rp); C.append(rc)

    def keep(i, j):
        x, y = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2
        return not (-1800 < x < 2000 and abs(y) < 2000) and not (-6000 < x < -3190 and abs(y) < 880)
    p.grid(P, C, "Glacier", keep)
    o = p.done(angle=180, uv=0); facing_up(o); OBJ.append(o)


def mountains():
    p = Part("SM_Glacier_Mountains", M); na, nr = 300, 46; P, C = [], []
    for i in range(na + 1):
        a = (i % na) / na * 2 * math.pi; ca, sa = math.cos(a), math.sin(a); rp, rc = [], []
        for j in range(nr + 1):
            t = j / nr; r = 21000 + 62000 * t ** 1.25; x, y = ca * r, sa * r
            m = ridged(x / 21000, y / 21000, 2.0, 6); s = 0.55 + 0.45 * noise.noise((ca * 1.6, sa * 1.6, 4.0))
            z = smooth(0.0, 0.55, t) * (5200 + 9500 * s) * (0.30 + 0.62 * m) * (1 - 0.55 * smooth(0.72, 1.0, t)) - 260 + 300 * smooth(0, 0.2, t)
            rp.append((x, y, z)); rc.append((0, clamp(1.25 - m), 0, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Glacier"); o = p.done(angle=180, uv=0); facing_up(o); OBJ.append(o)


wall("SM_Glacier_Wall_A", 1.3); wall("SM_Glacier_Wall_B", 7.9, H=2500); wall("SM_Glacier_Wall_C", 4.4, H=1600)
spikes("SM_Ice_Spikes_A", 3, 13, 230, 520); spikes("SM_Ice_Spikes_B", 8, 9, 330, 900); spikes("SM_Ice_Spikes_C", 5, 16, 150, 210)
serac("SM_Ice_Serac_A", 2, 260, 210, 330); serac("SM_Ice_Serac_B", 6, 180, 260, 180); serac("SM_Ice_Serac_C", 11, 330, 300, 760)
drift("SM_Snow_Drift_A", 1.0, 420, 260, 150); drift("SM_Snow_Drift_B", 4.0, 700, 330, 110)
field(); mountains()
for o in OBJ:
    export(o, args[0])
if len(args) > 1:
    sheet(OBJ, args[1])
