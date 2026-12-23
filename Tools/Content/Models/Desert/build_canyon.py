# GDD §7.3 · the ground Chapter 3 stands on (own models): red canyon walls, boulders, a rock arch, dunes, the dig field with the way down
# from the camp, tunnels in the canyon wall, the drill crater, mesas on the horizon.
# Vertex colour: R = crack / hollow (dark), G = drifted sand (1 = always sand), B = random per block.
# blender --background --factory-startup --python build_canyon.py -- <out folder> [preview.png]
import bpy, sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
M = ["Rock"]
OBJ = []
clamp = lambda v, a=0.0, b=1.0: max(a, min(b, v))
smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(clamp((v - a) / (b - a)))
lerp = lambda a, b, t: a + (b - a) * t


def ledges(z, seed, wob):
    """Sandstone breaks in layers: how far each layer of the cliff sticks out (cm). wob bends the layers a little."""
    q = (z + wob) / 210.0 + seed; k = math.floor(q); f = q - k
    a = noise.cell((k * 1.0, seed, 0.5)); b = noise.cell((k + 1.0, seed, 0.5))
    return lerp(a, b, smooth(0.78, 1.0, f)) - 0.5, smooth(0.70, 0.86, f) * (1 - smooth(0.90, 1.0, f))   # out, shadow gap under the next layer


def wall(name, seed, width=3000, H=2200):
    """Layered cliff. Runs along x, the player side is -y, base at z 0. The ends sink back so that pieces overlap."""
    p = Part(name, M); nu, nv = 140, 120; P, C = [], []
    for i in range(nu + 1):
        u = (i / nu - 0.5) * (width + 300); end = smooth(0.42, 0.5, abs(i / nu - 0.5)); rp, rc = [], []
        for j in range(nv + 1):
            v = j / nv
            if v < 0.14:                                                        # foot: scree and drifted sand
                t = v / 0.14; y, z, face = -760 * (1 - t) ** 1.3, 230 * t * t, 0.3 * t
            elif v < 0.84:
                t = (v - 0.14) / 0.70; y, z, face = 230 * t ** 1.3, 230 + (H - 230) * t, 1.0
            else:
                t = (v - 0.84) / 0.16; y, z, face = 230 + 1500 * t ** 1.2, H + 90 * math.sin(t * 2.4), 1.0 - smooth(0.0, 0.3, t)
            wob = 60 * fbm(u / 900, 0.0, seed, 3)
            lay, gap = ledges(z, seed, wob)
            e1, r1 = cells(u / 620 + seed, z / 5200 + seed * 1.7 + 0.3 * noise.noise((u / 900, z / 700, seed)), seed); e2, r2 = cells(u / 260 + seed * 3, z / 900, seed + 5)
            crack = 1 - smooth(0.0, 0.10, e1); crack2 = 1 - smooth(0.0, 0.08, e2)
            out = (r1 - 0.4) * 260 + (r2 - 0.5) * 80 + lay * 210 - gap * 70 - crack * 230 - crack2 * 60 + fbm(u / 300, z / 300, seed, 5) * 60
            hh = (r1 - 0.5) * 150 * smooth(0.45, 0.84, v)
            sand = 26 * fbm(u / 260, y / 260, seed + 9, 3) * (1 - face)
            rp.append((u, y - out * face + end * 560, z + (hh if v > 0.14 else 0) + sand - end * 140 * v - (70 if j == 0 else 0)))
            rc.append((clamp(crack * 0.9 + crack2 * 0.45 + gap * 0.55) * face, 1 - smooth(0.05, 0.4, face), r2, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock"); o = p.done(angle=34, uv=0)
    if sum(q.normal.y * q.area for q in o.data.polygons) < 0:
        o.data.flip_normals()
    OBJ.append(o)


def boulder(name, seed, sx, sy, sz, rows=1):
    rnd = random.Random(seed); p = Part(name, M); bmesh.ops.create_icosphere(p.bm, subdivisions=5, radius=1.0); cuts = []
    for k in range(13):
        a, b = rnd.random() * 6.28, rnd.uniform(-0.2, 0.9); cuts.append((Vector((math.cos(a), math.sin(a), b)).normalized(), rnd.uniform(0.58, 0.86)))
    for v in p.bm.verts:
        q = v.co.copy()
        for d, k in cuts:
            e = q.dot(d) - k
            if e > 0:
                q -= d * e
        lay, gap = ledges(q.z * sz * 1.3, seed, 20 * fbm(q.x * 2, q.y * 2, seed, 2)); e1, r1 = cells(q.x * 1.8 + seed, q.y * 1.8, q.z * 1.8); cr = 1 - smooth(0, 0.08, e1)
        flat = Vector((q.x, q.y, 0)); q += flat * (lay * 0.16 - gap * 0.06); q *= 1 - 0.08 * cr + 0.05 * fbm(q.x * 2, q.y * 2, q.z * 2 + seed, 4)
        v[p.col] = (clamp(cr * 0.7 + gap * 0.5), smooth(0.62, 0.85, q.z) * 0.6, r1, 1); v.co = U(q.x * sx, q.y * sy, (q.z + 0.4) * sz)
    OBJ.append(p.done(angle=28, uv=0))


def arch():
    """Rock arch over the way down, 2600 wide, legs on both sides."""
    p = Part("SM_Canyon_Arch", M); n, m = 90, 40; P, C = [], []
    for i in range(n + 1):
        t = i / n; a = math.pi * t; cx, cz = -1500 * math.cos(a), 1250 * math.sin(a) ** 0.8; w = 330 + 300 * abs(math.cos(a)) ** 3; rp, rc = [], []
        tx, tz = 1500 * math.sin(a), 1250 * math.cos(a); L = math.hypot(tx, tz) or 1; nx, nz = -tz / L, tx / L
        for j in range(m + 1):
            b = 2 * math.pi * (j % m) / m; r = w * (1 + 0.22 * fbm(cx / 400 + math.cos(b), cz / 400 + math.sin(b), 3.0, 4))
            x, y, z = cx + nx * r * math.cos(b), r * 0.85 * math.sin(b), cz + nz * r * math.cos(b); lay, gap = ledges(z, 2.0, 30 * fbm(x / 500, y / 500, 1.0, 2))
            k = 1 + lay * 0.20 - gap * 0.10; rp.append((cx + (x - cx) * k, y * k, z)); rc.append((gap * 0.6, 0, noise.cell((i // 6, j // 6, 1)), 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock"); OBJ.append(p.done(angle=34, uv=0))


def dune(name, seed, sx, sy, h):
    p = Part(name, M); n = 60; P, C = [], []
    for i in range(n + 1):
        rp, rc = [], []
        for j in range(n + 1):
            x, y = i / n * 2 - 1, j / n * 2 - 1; r = math.sqrt(x * x + y * y); k = max(0.0, 1 - r)
            c = 0.18 * math.sin(y * 2.4 + seed) + 0.05; prof = smooth(-0.95, c, x) * (1 - smooth(c, c + 0.42, x))   # gentle to the wind, steep behind the crest
            z = h * prof * smooth(0, 0.45, k) + h * 0.05 * fbm(x * 2.5, y * 2.5, seed, 3) * smooth(0, 0.4, k) - 16
            rp.append((x * sx, y * sy, z)); rc.append((0, 1, 0, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock", lambda i, j: math.hypot((i + .5) / n * 2 - 1, (j + .5) / n * 2 - 1) < 1.0)
    o = p.done(angle=180, uv=0); facing_up(o); OBJ.append(o)


# ---- Dig field, level coordinates of L_Ch3_CrimsonTemple (actor at 0, 0, 0) ----
def bump(x, y, cx, cy, rx, ry):
    return math.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))


def flat_rect(x, y, x0, x1, y0, y1, soft):
    return 1 - smooth(0, soft, math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)))


def field_z(x, y):
    dunes = 60 * fbm(x / 2100, y / 1300, 1.0, 4) + 130 * max(0.0, noise.noise((x / 1700, y / 2600, 4.0))) + 7 * fbm(x / 260, y / 120, 4.0, 3)
    # Dunes that work as jumps on the Storm route, trenches of the dig (cover), the pit of the big drill.
    for cx, cy, rx, ry, h in ((6200, -3300, 900, 520, 210), (8300, -3700, 800, 560, 260), (10600, -3500, 900, 600, 240), (12700, 3300, 800, 700, 230), (5600, 3600, 1100, 700, 200)):
        dunes += h * bump(x, y, cx, cy, rx, ry)
    for x0, x1, y0, y1, d in ((5200, 8600, 200, 620, 150), (8100, 8600, -1500, 620, 150), (10200, 13200, -620, -200, 150), (10200, 10700, -620, 1700, 150)):
        dunes -= d * flat_rect(x, y, x0, x1, y0, y1, 130)
    for cx, cy, r in ((6700, 1900, 620), (9600, -2300, 620), (12000, 2100, 620), (3900, -1800, 700)):   # level ground under the scaffolds
        dunes *= 1 - 0.9 * bump(x, y, cx, cy, r, r)
    dunes *= 1 - flat_rect(x, y, 3600, 12400, 4300, 6200, 700)                  # under the ridge with the tunnel
    gate = flat_rect(x, y, 13700, 17200, -1900, 1900, 900); z = dunes * (1 - gate)
    # The camp plateau, a ramp down to the south, a long dune to slide down in the middle, cliffs between them.
    ramp = flat_rect(x, y, 0, 6000, -2700, -1300, 260); slide = flat_rect(x, y, 0, 6000, 300, 1900, 420)
    end = lerp(lerp(1750.0, 5400.0, ramp), 4000.0, slide * (1 - ramp)); edge = 1200 + 160 * noise.noise((y / 420, 3.0, 1.0)) * (1 - max(ramp, slide))
    t = clamp((x - edge) / (end - edge)); drop = 1 - (t if max(ramp, slide) > 0.5 else smooth(0, 1, t))
    top = 1200 + 8 * fbm(x / 300, y / 300, 7.0, 3)
    z = lerp(z, top, drop)
    d = math.hypot(max(-3600 - x, 0, x - 60000), max(abs(y) - 6000, 0))
    return z + (90 * (d / 1000.0) ** 1.4 + 140 * smooth(0, 1800, d) * fbm(x / 1700, y / 1700, 8.0, 4) if d > 0 else 0)


def ticks(a, b, c, d, fine, coarse):
    t = [a + (b - a) * i / round((b - a) / coarse) for i in range(round((b - a) / coarse))]
    t += [b + (c - b) * i / round((c - b) / fine) for i in range(round((c - b) / fine))]
    return t + [c + (d - c) * i / round((d - c) / coarse) for i in range(round((d - c) / coarse) + 1)]


def field():
    p = Part("SM_Dig_Field", M); X, Y = ticks(-12000, -3800, 16400, 17000, 62, 300), ticks(-13000, -5900, 7300, 13000, 62, 300); P, C = [], []
    for x in X:
        rp, rc = [], []
        for y in Y:
            z = field_z(x, y); s = math.hypot(field_z(x + 30, y) - field_z(x - 30, y), field_z(x, y + 30) - field_z(x, y - 30)) / 60.0
            rock = smooth(0.95, 1.6, s); k = 60 * fbm(x / 160, y / 160, z / 160, 4) * rock; rp.append((x + k, y + k * 0.6, z)); rc.append((0, 1 - rock, 0, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock", lambda i, j: not (X[i] > 15960 and abs(Y[j]) < 1750)); o = p.done(angle=180, uv=0); facing_up(o); OBJ.append(o)


def tunnel(name, seed, window=False, L=2000):
    """Old dig tunnel in the canyon wall, 560 wide, 430 high, along +x from 0 to L, floor at z 0. window: open to the south (-y)."""
    p = Part(name, M); n, m = 44, 40; P, C = [], []
    for i in range(n + 1):
        x = L * i / n; rp, rc = [], []
        for j in range(m + 1):
            t = j / m
            if t < 0.3:
                k = t / 0.3; y, z = lerp(-300, 300, k), 0.0
            else:
                a = math.pi * (t - 0.3) / 0.7; y, z = 300 * math.cos(a) * (1 + 0.12 * math.sin(a)), 430 * math.sin(a) ** 0.62
            lay, gap = ledges(z, seed, 0); k = 0 if t < 0.3 else 1; e = min(1.0, i / 3, (n - i) / 3)
            q = (fbm(x / 170, y / 170, z / 170 + seed, 4) * 46 + lay * 40 - gap * 25) * k * e; r = math.hypot(y, z - 160) or 1
            rp.append((x, y + y / r * q, z + (z - 160) / r * q * (1 if k else 0) + (0 if k else 9 * fbm(x / 130, y / 130, seed, 3) * e * (1 - (2 * t / 0.3 - 1) ** 2)))); rc.append((gap * 0.5 * k, 1 - k, 0, 1))
        P.append(rp); C.append(rc)
    hole = lambda i, j: not (window and 0.22 < i / n < 0.78 and (j / m) > 0.80 and (j / m) < 0.985)
    p.grid(P, C, "Rock", hole); o = p.done(angle=36, uv=0, flip=False)
    up = sum(q.normal.z * q.area for q in o.data.polygons if q.center.z < 0.2)
    if up < 0:
        o.data.flip_normals()
    OBJ.append(o)


def crater():
    """The pit in front of the cliff (centre 0, 0, floor z 0): broken rock wall 2700 high in terraces, rim plain round it. Doors west (from the
    records) and north (to the vault), 1000 wide. East of x = EDGE there is nothing: the chasm of KOLOS (GDD 21.9), see chasm()."""
    p = Part("SM_Pit_Crater", M); na, nr = 288, 78; P, C = [], []
    for i in range(na + 1):
        a = (i % na) / na * 2 * math.pi; ca, sa = math.cos(a), math.sin(a); rp, rc = [], []
        for j in range(nr + 1):
            t = j / nr
            if t < 0.10:
                k = t / 0.10; r, z, face = lerp(3650, 4560, k), 190 * k ** 3, 0.0
            elif t < 0.74:
                k = (t - 0.10) / 0.64; r, z, face = 4560 + 380 * k ** 1.4, 190 + 2510 * k, 1.0
            else:
                k = (t - 0.74) / 0.26; r, z, face = 4940 + 9500 * k ** 1.5, 2700 + 120 * math.sin(k * 3) + 260 * k * fbm(ca * 3, sa * 3, k * 3, 4), 1 - smooth(0, 0.12, k)
            lay, gap = ledges(z, 6.0, 80 * fbm(ca * 2.2, sa * 2.2, 1.0, 3)); e1, r1 = cells(a * 9.0, z / 2600, 3.0); e2, r2 = cells(a * 30.0, z / 800, 6.0); cr = 1 - smooth(0, 0.10, e1); c2 = 1 - smooth(0, 0.08, e2)
            west, north = smooth(0.150, 0.118, abs(math.atan2(sa, -ca))), smooth(0.150, 0.118, abs(math.atan2(ca, sa))); door = max(west, north)
            out = ((r1 - 0.35) * 300 + (r2 - 0.5) * 90 + lay * 170 - gap * 50 - cr * 180 - c2 * 50 + 60 * fbm(ca * 14, sa * 14, z / 300, 4)) * face * (1 - 0.92 * door)
            r -= out
            if t < 0.11: z *= 1 - door                                              # level way in and out
            if z < 720:                                                             # never into the rooms behind the doors
                if ca < 0 and abs(ca * r) > 4800 and abs(sa * r) < 1010: r = 4800 / abs(ca)
                if sa > 0 and abs(sa * r) > 4800 and abs(ca * r) < 1010: r = 4800 / abs(sa)
            rp.append((ca * r, sa * r, z - (30 if j == 0 else 0))); rc.append((clamp(cr * 0.8 + c2 * 0.4 + gap * 0.5) * face, 1 - face, r2, 1))
        P.append(rp); C.append(rc)
    def keep(i, j):
        a = (i + .5) / na * 2 * math.pi; x, y, z = (P[i][j][0] + P[i + 1][j + 1][0]) / 2, (P[i][j][1] + P[i + 1][j + 1][1]) / 2, P[i][j][2]
        return not (z < 640 and j / nr >= 0.10 and ((abs(y) < 505 and x < -4250) or (abs(x) < 505 and y > 4250)))
    p.grid(P, C, "Rock", keep); cut_edge(p); o = p.done(angle=34, uv=0, flip=False); facing_up(o); OBJ.append(o)


EDGE, DEEP = 2300.0, -13000.0


def cut_edge(p):
    bmesh.ops.bisect_plane(p.bm, geom=p.bm.verts[:] + p.bm.edges[:] + p.bm.faces[:], plane_co=U(EDGE, 0, 0), plane_no=(1, 0, 0), clear_outer=True)


def towards(o, fn):
    """The surface looks at the point fn gives for each face (level space, cm). Decided for the whole grid: a ledge alone cannot tell."""
    s = 0.0
    for f in o.data.polygons:
        q = Vector((f.center.x * 100, -f.center.y * 100, f.center.z * 100)); w = (fn(q) - q).normalized(); s += f.normal.dot(Vector((w.x, -w.y, w.z))) * f.area
    if s < 0: o.data.flip_normals()


def chasm():
    """Where the pit ends: the broken edge, the cliff under it and the deep canyon in which KOLOS stands. Walls 4400 to 8000 from the middle,
    the far side 14500 away, the bottom at DEEP."""
    p = Part("SM_Pit_Edge", M); nu, nv = 280, 200; P, C = [], []
    for i in range(nu + 1):
        y = lerp(-5500, 5500, i / nu); rp, rc = [], []; bite = 70 * fbm(y / 420, 3.0, 1.0, 4) + 45 * noise.noise((y / 110, 0, 7)); e1, r1 = cells(y / 330, 0.0, 4.0)
        for j in range(nv + 1):
            t = j / nv
            if t < 0.07:
                k = t / 0.07; x, z, f = lerp(EDGE - 240, EDGE + 40 + bite + 60 * r1, k), 1.5 + 9 * math.sin(k * math.pi) + 7 * fbm(y / 90, k * 3, 2, 3) * k, 0.0
            else:
                k = (t - 0.07) / 0.93; z = 2 - 13200 * k ** 1.9; f = smooth(0, 0.03, k); lay, gap = ledges(z / 2.2, 2.0, 40 * fbm(y / 900, 0, 3, 3)); c1, q1 = cells(y / 560, z / 3600 + 0.2 * noise.noise((y / 700, z / 600, 2)), 2.0); c2, q2 = cells(y / 210, z / 700, 8.0)
                cr, cs = 1 - smooth(0, 0.1, c1), 1 - smooth(0, 0.08, c2)
                x = EDGE + 40 + bite * (1 - f) + 60 * r1 * (1 - f) + ((q1 - 0.55) * 380 + lay * 210 - gap * 80 - cr * 220 + (q2 - .5) * 90 - cs * 50 + 70 * fbm(y / 260, z / 260, 5, 4) - 120) * f + 900 * k ** 2
                rp.append((x, y, z)); rc.append((clamp(cr * .8 + cs * .4 + gap * .55 + smooth(.25, .9, k) * .5) * f, (1 - f) * .8, q2, 1)); continue
            rp.append((x, y, z)); rc.append((0, 1 - .5 * smooth(.6, 1, t / .07), r1, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock"); o = p.done(angle=34, uv=0); towards(o, lambda q: Vector((20000, q.y, q.z + 9000))); OBJ.append(o)
    # the canyon: a horseshoe from the south end of the edge round to the north end
    p = Part("SM_Pit_Chasm", M); nu, nv = 420, 190; P, C = [], []
    CP = [(1980, -4170), (3300, -4500), (6000, -6100), (9500, -8100), (13000, -7600), (15000, -3600), (15200, 0), (14700, 3900), (12800, 7700), (9300, 8200), (6200, 6000), (3300, 4500), (1980, 4170)]
    def path(u):
        u *= len(CP) - 1; i = min(int(u), len(CP) - 2); f = u - i; q = [Vector(CP[clamp(k, 0, len(CP) - 1)] + (0,)) for k in (i - 1, i, i + 1, i + 2)]
        return 0.5 * ((2 * q[1]) + (q[2] - q[0]) * f + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * f * f + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * f ** 3)
    S = 0.0; last = path(0)
    for i in range(nu + 1):
        u = i / nu; c = path(u); d = (path(min(1, u + .002)) - path(max(0, u - .002))).normalized(); out = Vector((d.y, -d.x, 0)); S += (c - last).length; last = c; end = min(1.0, min(u, 1 - u) * 22)
        H = 2700 + end * (900 * fbm(S / 5200, 1.0, 4.0, 3) + 500 * smooth(.25, .5, u) * smooth(.75, .5, u)); rp, rc = [], []
        for j in range(nv + 1):
            t = j / nv
            if t < 0.10:
                k = t / 0.10; b, z, f = lerp(-6600, -2900, k), DEEP + 500 * k ** 2 + 160 * fbm(S / 900, k * 3, 3, 4), 0.0
            elif t < 0.80:
                k = (t - 0.10) / 0.70; z = DEEP + 500 + (H - DEEP - 500) * (1 - (1 - k) ** 1.5); f = 1.0; b = -2900 * (1 - k) ** 1.3 + 430 * (z > 190) * smooth(190, 2700, z)
            else:
                k = (t - 0.80) / 0.20; b, z, f = 430 + 9000 * k ** 1.6, H + 200 * math.sin(k * 3) + 300 * k * fbm(S / 2600, k * 4, 7, 4), 1 - smooth(0, .1, k)
            wx, wz = 520 * fbm(S / 1500, z / 1500, 11, 4), 380 * fbm(S / 1700, z / 1300, 17, 4)         # nothing in it runs dead straight
            lay, gap = ledges((z + wz) / 3.4, 6.0, 0); l2, g2 = ledges(z + wz * .6, 3.0, 0); sx, sz = S + wx, z + wz
            c1, q1 = cells(sx / 1350, sz / 5200, 3.0); c2, q2 = cells(sx / 480, sz / 1500, 6.0); c3, q3 = cells(sx / 170, sz / 520, 9.0); cr, cs = 1 - smooth(0, .1, c1), 1 - smooth(0, .08, c2)
            q = lerp(1, .35, smooth(1500, 2700, z)) * ((q1 - .4) * 620 + (q2 - .5) * 130 + lay * 300 - gap * 60 + l2 * 26 - g2 * 14 - cr * 130 - cs * 30 + (q3 - .5) * 16 + 260 * fbm(S / 1300, z / 1100, 23, 5) + 60 * fbm(S / 420, z / 420, 5, 4)) * f * lerp(.12, 1, end)
            w = c + out * (b * lerp(.45, 1, end) - q); rp.append((w.x, w.y, z)); rc.append((clamp(cr * .8 + cs * .4 + gap * .5 + smooth(-3500, -11000, z) * .6) * max(f, .6 if z < -9000 else 0), 1 - f, q2, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock"); o = p.done(angle=34, uv=0); towards(o, lambda q: Vector((8500, 0, max(q.z, 0) + 6000 if q.z > 2300 or q.z < DEEP + 700 else q.z))); OBJ.append(o)


def pit_floor():
    """The ground of the arena: packed sand over rock, flat to walk on, ends at the edge."""
    p = Part("SM_Pit_Floor", M); na, nr = 180, 56; P, C = [], []
    for i in range(na + 1):
        a = (i % na) / na * 2 * math.pi; rp, rc = [], []
        for j in range(nr + 1):
            r = 3720 * j / nr; x, y = math.cos(a) * r, math.sin(a) * r; n_ = fbm(x / 520, y / 520, 3.0, 4); e1, r1 = cells(x / 640, y / 640, 5.0); cr = 1 - smooth(0, .05, e1); bare = smooth(EDGE - 1500, EDGE - 200, x + 420 * n_)
            rp.append((x, y, 5 * n_ * smooth(0, .15, 1 - j / nr) - 3 * cr * bare)); rc.append((cr * bare * .9, clamp(1 - bare * .9 + n_ * .5), r1, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock"); cut_edge(p); o = p.done(angle=180, uv=0, flip=False); facing_up(o); OBJ.append(o)


def pool(name, r0, depth, seed):
    """Sand that runs into a drill: a funnel with spiral waves (centre 0, 0, rim z 0)."""
    p = Part(name, M); na, nr = 120, 46; P, C = [], []
    for i in range(na + 1):
        a = (i % na) / na * 2 * math.pi; rp, rc = [], []
        for j in range(nr + 1):
            t = j / nr; r = 2 + (r0 - 2) * t; k = 1 - t
            z = -depth * k ** 1.7 + 14 * math.sin(a * 5 + math.log(r) * 9.0) * smooth(0, 0.2, k) * (0.35 + 0.65 * k); rp.append((math.cos(a) * r, math.sin(a) * r, z)); rc.append((0, 1, 0, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock"); o = p.done(angle=180, uv=0); facing_up(o); OBJ.append(o)


def ring(name, r0, r1, seed):
    """Floor of the pit round the sand (centre 0, 0)."""
    p = Part(name, M); na, nr = 144, 26; P, C = [], []
    for i in range(na + 1):
        a = (i % na) / na * 2 * math.pi; rp, rc = [], []
        for j in range(nr + 1):
            r = lerp(r0, r1, j / nr); x, y = math.cos(a) * r, math.sin(a) * r; e = smooth(0, 0.12, j / nr) * (1 - smooth(0.9, 1, j / nr)); n_ = fbm(x / 380, y / 380, seed, 4)
            rp.append((x, y, 16 * n_ * e + 3 * math.sin(x / 34 + 3 * n_) * e)); rc.append((0, 1 if n_ > -0.12 else 0.45, 0, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock"); o = p.done(angle=180, uv=0); facing_up(o); OBJ.append(o)


def ridge():
    """The Shadow route: a rock ridge along the north wall, x 4000..12000, with the old dig tunnel inside (level coordinates).
    Tunnel: middle y 5300, floor z 12, 560 wide, 430 high. Four windows to the field (south), sills 95 high."""
    WIN = [(5000, 5360), (6900, 7260), (8800, 9160), (10700, 11060)]; Z0, Z1 = 95, 330; seed = 5.0
    p = Part("SM_Canyon_Ridge", M); n, m = 210, 44; P, C, PO, CO = [], [], [], []
    X = sorted(set([4000 + 8000 * i / n for i in range(n + 1)] + [v for w in WIN for v in w]))
    for x in X:
        end = 1 - smooth(0, 420, min(x - 4000, 12000 - x)); inwin = any(a - 60 < x < b + 60 for a, b in WIN); rp, rc, ro, co = [], [], [], []
        for j in range(m + 1):
            t = j / m; k = 0 if t < 0.25 else 1
            if t < 0.25:
                y, z = lerp(-290, 290, t / 0.25), 12.0
            else:                                                               # north wall up, over the roof, down the south wall
                q = (t - 0.25) / 0.75
                y, z = (290, lerp(12, 300, q / 0.3)) if q < 0.3 else ((290 * math.cos(math.pi * (q - 0.3) / 0.4), 300 + 130 * math.sin(math.pi * (q - 0.3) / 0.4)) if q < 0.7 else (-290, lerp(300, 12, (q - 0.7) / 0.3)))
            lay, gap = ledges(z, seed, 0); south = t > 0.7 and inwin; r = math.hypot(y, z - 180) or 1
            d = (fbm(x / 190, y / 190, z / 190 + seed, 4) * 62 + lay * 46 - gap * 26) * k * (0.15 if south else 1.0) * smooth(12, 80, z)
            rp.append((x, 5300 + y + y / r * d, z + (z - 180) / r * d * k + (0 if k else 8 * fbm(x / 130, y / 130, seed, 3)))); rc.append((gap * 0.5 * k, 1 - k, 0, 1))
        for j in range(61):                                                     # outside: foot, face, crest, back to the canyon wall
            t = j / 60
            if t < 0.12:
                y, z, f = lerp(-1000, -640, t / 0.12), lerp(-40, 60, (t / 0.12) ** 1.6), 0.0
            elif t < 0.66:
                q = (t - 0.12) / 0.54; y, z, f = lerp(-640, -520, q ** 1.5), lerp(60, 900, q), 1.0
            else:
                q = (t - 0.66) / 0.34; y, z, f = lerp(-520, 900, q), 900 + 140 * math.sin(q * 2.6), 1 - smooth(0, 0.3, q)
            lay, gap = ledges(z, 1.0, 50 * fbm(x / 900, 0, 1, 3)); e1, r1 = cells(x / 520, z / 4000 + 0.2 * noise.noise((x / 700, z / 600, 1)), 1); cr = 1 - smooth(0, 0.1, e1)
            south = inwin and Z0 - 60 < z < Z1 + 60; o_ = ((r1 - 0.4) * 190 + lay * 120 - gap * 50 - cr * 130 + fbm(x / 260, z / 260, 3, 4) * 46) * f * (0.0 if south else 1.0)
            y2, z2 = 5300 + y - o_, z + (r1 - 0.5) * 120 * smooth(0.4, 0.66, t)
            # At both ends the outside closes round the mouth of the tunnel.
            a = math.pi * clamp((t - 0.12) / 0.74); my, mz = 5300 - 360 * math.cos(a), 20 + 520 * math.sin(a) ** 0.7
            if t < 0.12: my, mz = 5300 - 360 - 300 * (1 - t / 0.12), 0
            if t > 0.86: my, mz = 5300 + 360 + 500 * (t - 0.86) / 0.14, 0
            ro.append((x, lerp(y2, my, end), lerp(z2, mz, end))); co.append((clamp(cr * .8 + gap * .5) * f * (1 - end * .5), 1 - smooth(0.05, 0.5, f), r1, 1))
        P.append(rp); C.append(rc); PO.append(ro); CO.append(co)
    inside = lambda x0, x1: any(a - 1 <= x0 and x1 <= b + 1 for a, b in WIN)
    keep = lambda i, j: not (inside(X[i], X[i + 1]) and j / m > 0.8 and Z0 - 8 < (P[i][j][2] + P[i][j + 1][2]) / 2 < Z1 + 12)
    p.grid(P, C, "Rock", keep); nin = sum(keep(i, j) for i in range(len(P) - 1) for j in range(len(P[0]) - 1))     # faces of the inside: the first ones
    p.grid(PO, CO, "Rock", lambda i, j: not (inside(X[i], X[i + 1]) and PO[i][j][1] < 4900 and Z0 - 8 < (PO[i][j][2] + PO[i][j + 1][2]) / 2 < Z1 + 12))
    o = p.done(angle=36, uv=0, flip=False); bm = bmesh.new(); bm.from_mesh(o.data)      # the inside looks in, the outside out
    for f in bm.faces:
        c = f.calc_center_median(); y, z = -c.y * 100, c.z * 100; v = Vector((0, 5300 - y, 180 - z)); inner = f.index < nin
        nrm = Vector((f.normal.x, -f.normal.y, f.normal.z)); want = v if inner else (Vector((0, -1, 0.6)))
        if nrm.dot(want) < 0:
            f.normal_flip()
    bm.to_mesh(o.data); bm.free(); OBJ.append(o)
    p = Part("SM_Canyon_RidgeFrames", M); rnd = random.Random(4)                 # window sleeves of cut stone, timber props
    for a, b in WIN:
        cy = 4830; L = 400
        p.box(((a + b) / 2, cy, Z0 - 26), (b - a + 120, L, 70), "Rock"); p.box(((a + b) / 2, cy, Z1 + 40), (b - a + 120, L, 80), "Rock")
        for x in (a - 34, b + 34):
            p.box((x, cy, (Z0 + Z1) / 2), (80, L, Z1 - Z0 + 60), "Rock")
    keep_ = p.done(bevel=4, angle=30, uv=0); OBJ.append(keep_)
    p = Part("SM_Dig_TunnelProps", ["Wood"])                                      # one timber frame, stands across x
    for s in (-1, 1):
        p.box((0, s * 262, 190), (26, 24, 380), "Wood", 0, 0, s * 0.03); p.tube((0, s * 250, 290), (0, s * 160, 372), 8, "Wood", 6)
    p.box((0, 0, 388), (28, 600, 28), "Wood"); p.box((0, 0, 408), (120, 520, 6), "Wood"); OBJ.append(p.done(bevel=1.2, angle=30, uv=1.0))


def mesas():
    p = Part("SM_Desert_Mesas", M); na, nr = 320, 60; P, C = [], []
    for i in range(na + 1):
        a = (i % na) / na * 2 * math.pi; ca, sa = math.cos(a), math.sin(a); rp, rc = [], []
        for j in range(nr + 1):
            t = j / nr; r = 26000 + 90000 * t ** 1.3; x, y = ca * r, sa * r
            h = 0.5 + 0.9 * fbm(x / 26000, y / 26000, 2.0, 5); step = smooth(0.52, 0.62, h) * 5200 + smooth(0.78, 0.88, h) * 4200 + smooth(1.02, 1.12, h) * 3600
            lay, gap = ledges(step * 0.35, 3.0, 0); z = smooth(0.02, 0.25, t) * step + 420 * fbm(x / 5200, y / 3000, 5.0, 4) + 700 * t - 300
            rp.append((x, y, z)); rc.append((0, 1 if step < 60 else 0.0, 0, 1))
        P.append(rp); C.append(rc)
    p.grid(P, C, "Rock"); o = p.done(angle=180, uv=0); facing_up(o); OBJ.append(o)


wall("SM_Canyon_Wall_A", 1.3); wall("SM_Canyon_Wall_B", 7.9, H=2800); wall("SM_Canyon_Wall_C", 4.4, H=1700)
boulder("SM_Canyon_Rock_A", 2, 260, 210, 230); boulder("SM_Canyon_Rock_B", 6, 180, 260, 150); boulder("SM_Canyon_Rock_C", 11, 300, 280, 620); arch()
dune("SM_Dune_A", 1.0, 1100, 900, 260); dune("SM_Dune_B", 4.0, 700, 420, 120)
tunnel("SM_Dig_Tunnel_A", 2.0); tunnel("SM_Dig_Tunnel_Window", 5.0, True)
pool("SM_Sand_Funnel", 1500, 420, 1.0); pool("SM_Sand_Pool", 1050, 330, 1.0); pool("SM_Sand_Funnel_Big", 2750, 560, 2.0); ridge()
field(); crater(); chasm(); pit_floor(); mesas()
ONLY = args[2].split(",") if len(args) > 2 else None                             # names without SM_: only these files
for o in OBJ:
    if not ONLY or o.name.replace("SM_", "") in ONLY: export(o, args[0])
if len(args) > 1:
    O = {o.name.replace("SM_", ""): o for o in OBJ}; T = {"Rock": ((0.42, 0.15, 0.07), (0.62, 0.36, 0.19))}; s = args[1].replace(".png", "_%d.png")
    line = [(O["Canyon_Wall_" + "ABC"[i % 3]], -2800 + 2750 * i, 6100, 0, 0) for i in range(3)]
    field_ = [(O["Dig_Field"], 0, 0, 0, 0), (O["Desert_Mesas"], 20000, 0, -300, 0)]
    view(line + field_[1:], s % 1, (-3500, 1800, 400), (800, 6000, 900), tint=T)
    view(field_, s % 2, (300, -600, 1380), (9000, 300, 0)); view(field_, s % 3, (9500, -1900, 190), (3000, -1500, 500))
    PIT = [(O[n], 0, 0, 0, 0) for n in ("Pit_Crater", "Pit_Edge", "Pit_Chasm", "Pit_Floor")]
    view(PIT, s % 7, (-3000, -500, 400), (3500, 200, 500), tint=T); view(PIT, s % 8, (7000, -3500, 1800), (2000, 300, -400), tint=T); view(PIT, s % 4, (-3300, -900, 190), (0, 4500, 400), tint=T)
    R_ = [(O["Canyon_Ridge"], 0, 0, 0, 0), (O["Canyon_RidgeFrames"], 0, 0, 0, 0), (O["Dig_TunnelProps"], 6000, 5300, 12, 0)]
    view(R_ + field_[:1], s % 5, (4500, 5300, 185), (8000, 5230, 170), tint=T); view(R_ + field_[:1], s % 1, (3300, 2500, 420), (6800, 5300, 330))
    view([(O["Canyon_Arch"], 0, 0, 0, 0), (O["Canyon_Rock_A"], -900, -500, 0, 0), (O["Canyon_Rock_C"], 900, -600, 0, 40), (O["Dune_A"], 0, 1800, 0, 0)], s % 6, (-300, -3200, 200), (0, 0, 600))
