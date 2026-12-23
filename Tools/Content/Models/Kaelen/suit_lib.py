# GDD §21.5 (Karahan 23.12.2026) · armour plates that follow a body: a surface is measured once on the old model (rays from outside), smoothed, and
# every plate is a real solid on that surface. Coordinates: Unreal cm of a standing figure 190 cm tall (x forward, y right, z up).
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hs_lib import *

H = 190.0
D2R = math.pi / 180


def ue(p): return Vector((p[0] * H, -p[1] * H, p[2] * H))


class Reference:
    """the old model: skeleton (kept) and the skin that gives the proportions"""

    def __init__(self, fbx):
        bpy.ops.import_scene.fbx(filepath=fbx); self.arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); self.obj = next(o for o in bpy.data.objects if o.type == "MESH")
        self.bone = {b.name: ue(self.arm.matrix_world @ b.head_local) for b in self.arm.data.bones}; m = self.obj.data; W = self.obj.matrix_world
        self.co = [ue(W @ v.co) for v in m.vertices]; names = [g.name for g in self.obj.vertex_groups]
        self.main = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in m.vertices]; self.faces = [tuple(p.vertices) for p in m.polygons]

    def bvh(self, test):
        return BVHTree.FromPolygons(self.co, [f for f in self.faces if sum(1 for v in f if test(self.main[v])) * 2 > len(f)])


class Surf:
    """radius map around a line A -> B. a = degrees (0 = front, 90 = right), t = 0..1 along the line"""

    def __init__(self, A, B, bvh, na=72, nt=40, sa=2.0, st=1.3, front=(1, 0, 0), rmax=60, t0=0.0, t1=1.0, lim=None):
        self.A, self.B = Vector(A), Vector(B); d = (self.B - self.A); self.L = d.length; d.normalize(); self.d = d
        f = Vector(front); f = (f - d * f.dot(d)).normalized(); s = Vector((0, 1, 0)); s = (s - d * s.dot(d) - f * s.dot(f)).normalized(); self.f, self.s, self.t0, self.t1 = f, s, t0, t1
        R = []
        for j in range(nt + 1):
            row = []; c = self.at(t0 + (t1 - t0) * j / nt)
            for i in range(na):
                u = self.dir(360 * i / na); h = bvh.ray_cast(c + u * rmax, -u, rmax); row.append(rmax - h[3] if h[0] is not None else None)
                if lim and row[-1] and row[-1] > lim: row[-1] = None
            R.append(row)
        self.R, self.na, self.nt = self._smooth(R, sa, st), na, nt

    def _smooth(self, R, sa, st):
        n, m = len(R), len(R[0])
        def g(s): r = max(1, int(3 * s)); return [(k, math.exp(-k * k / (2 * s * s))) for k in range(-r, r + 1)]
        for s1, s2 in ((max(sa, 1), max(st, 1)), (sa, st)):          # the first pass also closes the holes
            Q = []
            for j in range(n):
                row = []
                for i in range(m):
                    a = b = 0.0
                    for dj, wj in g(s2):
                        if 0 <= j + dj < n:
                            for di, wi in g(s1):
                                v = R[j + dj][(i + di) % m]
                                if v is not None: a += v * wi * wj; b += wi * wj
                    row.append(a / b if b > 1e-3 else None)
                Q.append(row)
            R = Q
        ok = [v for r in R for v in r if v is not None]; mean = sum(ok) / len(ok); return [[mean if v is None else v for v in r] for r in R]

    def shape(self, fn):
        """changes the measured radii: fn(angle, t, r) -> r"""
        self.R = [[fn(360 * i / self.na, self.t0 + (self.t1 - self.t0) * j / self.nt, v) for i, v in enumerate(row)] for j, row in enumerate(self.R)]; return self

    def at(self, t): return self.A + (self.B - self.A) * t
    def dir(self, a): return self.f * math.cos(a * D2R) + self.s * math.sin(a * D2R)

    def r(self, a, t):
        x = (a % 360) / 360 * self.na; y = min(max((t - self.t0) / (self.t1 - self.t0), 0), 1) * self.nt; i, j = int(x), min(int(y), self.nt - 1); u, v = x - i, y - j; R = self.R; n = self.na
        return (R[j][i % n] * (1 - u) + R[j][(i + 1) % n] * u) * (1 - v) + (R[j + 1][i % n] * (1 - u) + R[j + 1][(i + 1) % n] * u) * v

    def p(self, a, t, off=0.0): return self.at(t) + self.dir(a) * (self.r(a, t) + off)
    def size(self, a, t): return self.L, self.r(a, t) * D2R

    def normal(self, a, t):
        x = self.p(a + 3, t) - self.p(a - 3, t); y = self.p(a, t + .02) - self.p(a, t - .02); n = x.cross(y).normalized(); return n if n.dot(self.dir(a)) > 0 else -n


class Ball(Surf):
    """radius map round a point with the poles at the ears: a = degrees from ear to ear (0 = middle, + = right), t = degrees over the head (0 = face, 90 = crown, 180 = nape, -90 = chin)"""

    def __init__(self, C, bvh, na=36, nt=72, sa=1.2, st=1.2, rmax=40, axis="y", scale=None):
        self.C = Vector(C); self.ax = axis; self.nb, self.nl = na, nt
        if scale: self.fix = scale; return
        self.fix = None; R = []
        for i in range(nt):
            row = []
            for j in range(na + 1):
                u = self.dir2(-88 + 176 * j / na, 360 * i / nt); h = bvh.ray_cast(self.C + u * rmax, -u, rmax); row.append(rmax - h[3] if h[0] is not None else None)
            R.append(row)
        T = [[R[i][j] for i in range(nt)] for j in range(na + 1)]; self.R = self._smooth(T, st, sa)

    def dir2(self, a, t):
        c = math.cos(a * D2R); f, u, e = c * math.cos(t * D2R), c * math.sin(t * D2R), math.sin(a * D2R)
        return Vector((f, e, u)) if self.ax == "y" else Vector((e, f, u))          # axis x: poles front and back, t = 0 outwards, 90 = up

    def r(self, a, t):
        if self.fix: u = self.dir2(a, t); return 1 / math.sqrt(sum((u[i] / self.fix[i]) ** 2 for i in range(3)))
        x = (t % 360) / 360 * self.nl; y = min(max((a + 88) / 176, 0), .9999) * self.nb; i, j = int(x), int(y); u, v = x - i, y - j; R = self.R; n = self.nl
        return (R[j][i % n] * (1 - u) + R[j][(i + 1) % n] * u) * (1 - v) + (R[j + 1][i % n] * (1 - u) + R[j + 1][(i + 1) % n] * u) * v

    def p(self, a, t, off=0.0): return self.C + self.dir2(a, t) * (self.r(a, t) + off)
    def dir(self, a): return self.dir2(a, 0)
    def size(self, a, t): return self.r(a, t) * D2R, self.r(a, t) * D2R

    def normal(self, a, t):
        x = self.p(a + 3, t) - self.p(a - 3, t); y = self.p(a, t + 3) - self.p(a, t - 3); n = x.cross(y).normalized(); return n if n.dot(self.dir2(a, t)) > 0 else -n


def lerp(P, x):
    if x <= P[0][0]: return P[0][1]
    for (a, u), (b, v) in zip(P, P[1:]):
        if x <= b: return u + (v - u) * (x - a) / (b - a)
    return P[-1][1]


def plate(k, S, lo, hi, off, th, mat, ch=0.25, step=9.0, nt=5, bevel=None, lift=None):
    """solid plate on a surface: lo / hi = lower and upper border as [(angle, t), ...]; off = outer face over the surface, th = thickness,
    ch = chamfer of the outer rim (cm), lift(a, t 0..1) = extra height (ridges)"""
    a0, a1 = lo[0][0], lo[-1][0]; A = sorted({a for a, _ in lo + hi if a0 <= a <= a1}); G = []
    for a, b in zip(A, A[1:]):
        n = max(1, int(round((b - a) / step))); G += [a + (b - a) * i / n for i in range(n)]
    G.append(a1); R = []; wide = a1 - a0
    da = min(ch / max(S.size((a0 + a1) / 2, lerp(lo, a0))[1], 1e-3), wide * .2) if not isinstance(S, Ball) else min(ch / S.size(0, 0)[1], wide * .2)
    def col(a, drop):
        t0, t1 = lerp(lo, a), lerp(hi, a); u = ch / max(S.size(a, t0)[0], 1e-3) if ch > 0 else 0; u = min(u, abs(t1 - t0) * .3); s = 1 if t1 > t0 else -1
        T = [t0 + s * u + (t1 - t0 - 2 * s * u) * i / nt for i in range(nt + 1)]
        out = [(a, t0, off - ch)] + [(a, t, off - drop + (lift(a, (t - t0) / (t1 - t0)) if lift else 0)) for t in T] + [(a, t1, off - ch)]
        inn = [(a, t, off - th) for t in [t1] + T[::-1] + [t0]]
        return [tuple(S.p(*q)) for q in out + inn]
    if ch > 0: R = [col(a0, ch)] + [col(a, 0) for a in [a0 + da] + [g for g in G if a0 + da * 1.3 < g < a1 - da * 1.3] + [a1 - da]] + [col(a1, ch)]
    else: R = [col(a, 0) for a in G]
    return k.rings(R, mat, bevel)


def skin(k, S, t0, t1, off, mat, nt=24, na=40, rib=0.0, ribs=0, bevel=0.0, end=0.6):
    """closed undersuit tube on a surface, ribs = number of rubber ribs"""
    R = []; n = nt if not ribs else ribs * 4
    for j in range(n + 1):
        t = t0 + (t1 - t0) * j / n; o = (off(t) if callable(off) else off) + (rib * math.sin(math.pi * ribs * j / n) ** 2 if ribs else 0); R.append([tuple(S.p(360 * i / na, t, o)) for i in range(na)])
    R = [[tuple(S.at(t0).lerp(Vector(p), end)) for p in R[0]]] + R + [[tuple(S.at(t1).lerp(Vector(p), end)) for p in R[-1]]]
    return k.rings(R, mat, bevel)


def frame_at(k, S, a, t, off=0.0, up=(0, 0, 1)):
    """local frame on a surface: x = out, y = right along the surface, z = up"""
    n = S.normal(a, t); y = Vector(up).cross(n).normalized(); z = n.cross(y); return k.at(S.p(a, t, off), axes=(n, y, z))


def mirror_to(o, src, dst):
    """copy of a right-hand solid for the left side: mirrored, then moved from the mirrored right bone (head, tail) onto the left bone"""
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); a, b = [U((p[0], -p[1], p[2])) for p in src]; p, q = U(dst[0]), U(dst[1])
    rot = (b - a).rotation_difference(q - p).to_matrix().to_4x4(); M = Matrix.Translation(p) @ rot @ Matrix.Translation(-a)
    bm = bmesh.new(); bm.from_mesh(c.data)
    for v in bm.verts: v.co = M @ Vector((v.co.x, -v.co.y, v.co.z))
    bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(c.data); bm.free(); return c
