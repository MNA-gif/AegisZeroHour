"""Mesh builder that runs inside the editor (Geometry Script), for our own kits on a PC without Blender. exec() after mat_lib.py.
Unreal coordinates (cm, x east, y north, z up). Every box has a small bevel whose normals run over from the two faces, so edges
catch light. Vertex colour: R = shade / soot, G = free, B = random per piece. Glass goes into its own mesh (<name>_Glass, no Nanite)."""
import math, random, unreal

GS_E, GS_A, GS_N = unreal.GeometryScript_MeshEdits, unreal.GeometryScript_AssetUtils, unreal.GeometryScript_NewAssetUtils
CLEAR = ("Glass", "GlassFloor", "GlassGreen", "Water", "Holo")


class Kit:
    def __init__(self, name, seed=1):
        self.name, self.b, self.rnd = name, {}, random.Random(seed)

    def buf(self, mat):
        return self.b.setdefault(mat, dict(v=[], n=[], uv=[], c=[], t=[]))

    def poly(self, pts, nrms, mat, col, flip=False, uv=None):
        """Convex polygon, counter-clockwise seen from outside in a right-handed frame."""
        b = self.buf(mat); k = len(b["v"])
        for i, (p, n) in enumerate(zip(pts, nrms)):
            b["v"].append(p); b["n"].append(n); b["c"].append(col)
            ax = max(range(3), key=lambda a: abs(n[a])); u = (p[1], p[2]) if ax == 0 else (p[0], p[2]) if ax == 1 else (p[0], p[1])
            b["uv"].append(uv[i] if uv else (u[0] / 200.0, -u[1] / 200.0))
        for i in range(1, len(pts) - 1):
            b["t"].append((k, k + i + 1, k + i) if not flip else (k, k + i, k + i + 1))

    def obox(self, c, s, mat, yaw=0.0, pitch=0.0, roll=0.0, bevel=2.0, shade=0.0, tint=None):
        """Box: centre, size, degrees."""
        h = [max(q, 0.2) / 2.0 for q in s]; e = min([bevel] + [q * 0.45 for q in h]); M = _rot(yaw, pitch, roll)
        T = lambda p: (c[0] + M[0][0] * p[0] + M[0][1] * p[1] + M[0][2] * p[2], c[1] + M[1][0] * p[0] + M[1][1] * p[1] + M[1][2] * p[2], c[2] + M[2][0] * p[0] + M[2][1] * p[1] + M[2][2] * p[2])
        D = lambda n: tuple(M[r][0] * n[0] + M[r][1] * n[1] + M[r][2] * n[2] for r in range(3))
        col = (shade, 0.0, self.rnd.random() if tint is None else tint, 1.0); ax = [((1, 0, 0), (0, 1, 0), (0, 0, 1))[i] for i in range(3)]

        def corner(sg, face):
            """Vertex of the cube corner sg that lies on the face (axis) 'face'."""
            return T(tuple(sg[i] * (h[i] if i == face else h[i] - e) for i in range(3)))

        N = lambda i, sgn: D(tuple(sgn * q for q in ax[i]))
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            for sgn in (1, -1):
                q = []
                for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sg = [0, 0, 0]; sg[i], sg[j], sg[k] = sgn, a, d; q.append(corner(sg, i))
                self.poly(q, [N(i, sgn)] * 4, mat, col, flip=sgn < 0)
        if e < 0.15:
            return
        for i in range(3):                                                                # the 12 bevels: along axis i, between faces j and k
            j, k = (i + 1) % 3, (i + 2) % 3
            for sj in (1, -1):
                for sk in (1, -1):
                    A = [0, 0, 0]; A[i], A[j], A[k] = -1, sj, sk; B = list(A); B[i] = 1
                    self.poly([corner(A, j), corner(B, j), corner(B, k), corner(A, k)], [N(j, sj), N(j, sj), N(k, sk), N(k, sk)], mat, col, flip=sj * sk > 0)
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    sg = (sx, sy, sz); self.poly([corner(sg, 0), corner(sg, 1), corner(sg, 2)], [N(0, sx), N(1, sy), N(2, sz)], mat, col, flip=sx * sy * sz < 0)

    def box(self, x0, x1, y0, y1, z0, z1, mat, **kw):
        self.obox(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), mat, **kw)

    def tube(self, a, b, r, mat, n=16, r2=None, caps=True, shade=0.0, inside=False):
        r2 = r if r2 is None else r2; d = _norm(_sub(b, a)); u = _norm(_cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))); w = _cross(d, u)
        col = (shade, 0.0, self.rnd.random(), 1.0); L = math.dist(a, b); ring = []
        for k in range(n + 1):
            t = 2 * math.pi * k / n; q = tuple(u[i] * math.cos(t) + w[i] * math.sin(t) for i in range(3)); ring.append(q)
        S = lambda o, q, r_: tuple(o[i] + q[i] * r_ for i in range(3)); m = -1 if inside else 1
        for k in range(n):
            p, q = ring[k], ring[k + 1]; c0, c1 = 2 * math.pi * r * k / n / 200.0, 2 * math.pi * r * (k + 1) / n / 200.0
            self.poly([S(a, p, r), S(a, q, r), S(b, q, r2), S(b, p, r2)], [tuple(m * v for v in p), tuple(m * v for v in q), tuple(m * v for v in q), tuple(m * v for v in p)], mat, col, flip=inside, uv=[(c0, 0), (c1, 0), (c1, L / 200.0), (c0, L / 200.0)])
        if caps and not inside:
            self.poly([S(b, q, r2) for q in ring[:-1]], [d] * n, mat, col); self.poly([S(a, q, r) for q in ring[:-1]], [tuple(-v for v in d)] * n, mat, col, flip=True)

    def path(self, pts, r, mat, n=8):
        for a, b in zip(pts, pts[1:]): self.tube(a, b, r, mat, n)
        for p in pts[1:-1]: self.ball(p, r * 1.06, mat, 6, 4)

    def ball(self, c, r, mat, n=16, m=10, squash=1.0, shade=0.0, z0=-1.0):
        col = (shade, 0.0, self.rnd.random(), 1.0)
        P = lambda i, k: (math.sin(math.pi * i / m) * math.cos(2 * math.pi * k / n), math.sin(math.pi * i / m) * math.sin(2 * math.pi * k / n), math.cos(math.pi * i / m))
        for i in range(m):
            if P(i + 1, 0)[2] < z0 - 1e-6: break
            for k in range(n):
                q = [P(i, k), P(i + 1, k), P(i + 1, k + 1), P(i, k + 1)]
                self.poly([(c[0] + v[0] * r, c[1] + v[1] * r, c[2] + v[2] * r * squash) for v in q], [_norm((v[0], v[1], v[2] / squash)) for v in q], mat, col)

    def grid(self, P, mat, col=None, uv=0.005):
        """P[i][j] = (x, y, z), one-sided, seen from +z when i runs along x and j along y."""
        ni, nj = len(P), len(P[0]); G = []
        for i in range(ni):
            for j in range(nj):
                a, b = P[max(i - 1, 0)][j], P[min(i + 1, ni - 1)][j]; c, d = P[i][max(j - 1, 0)], P[i][min(j + 1, nj - 1)]
                G.append(_norm(_cross(_sub(b, a), _sub(d, c))))
        for i in range(ni - 1):
            for j in range(nj - 1):
                q = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); self.poly([P[a][b] for a, b in q], [G[a * nj + b] for a, b in q], mat, col or (0, 0, 0.5, 1), uv=[(P[a][b][0] * uv, P[a][b][1] * uv) for a, b in q])

    # ---- building pieces -------------------------------------------------------------------------------------------------------
    def stairs(self, a, b, width, mat="Steel", edge="Hazard", solid=False, step=18.0):
        """Flight from a (foot) to b (head): treads with a coloured edge, two stringers, hand rails, and a hidden ramp to walk on."""
        dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; run = math.hypot(dx, dy); yaw = math.degrees(math.atan2(dy, dx)); n = max(2, round(dz / step)); t = run / n; f = (dx / run, dy / run); s = (-f[1], f[0])
        for i in range(n):
            o = (a[0] + f[0] * t * (i + 0.5), a[1] + f[1] * t * (i + 0.5)); z = a[2] + dz * (i + 1) / n; deep = (z - a[2]) if solid else 7.0
            self.obox((o[0], o[1], z - deep / 2), (t + 1.0, width, deep), mat, yaw, bevel=1.0); self.obox((o[0] - f[0] * (t / 2 - 2), o[1] - f[1] * (t / 2 - 2), z + 0.2), (4, width - 8, 1.2), edge, yaw, bevel=0.3)
        p = math.degrees(math.atan2(dz, run)); L = math.hypot(run, dz)
        for q in (-1, 1):
            m = (a[0] + dx / 2 + s[0] * q * width / 2, a[1] + dy / 2 + s[1] * q * width / 2, a[2] + dz / 2)
            self.obox((m[0], m[1], m[2] - 4), (L + 10, 7, 34), mat, yaw, p, bevel=1.5)
            if not solid: self.rail([(a[0] + s[0] * q * width / 2, a[1] + s[1] * q * width / 2, a[2]), (b[0] + s[0] * q * width / 2, b[1] + s[1] * q * width / 2, b[2])], mat)

    def rail(self, pts, mat="Steel", h=105.0, post=170.0, kick=True):
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b); n = max(1, round(L / post)); up = lambda p, z: (p[0], p[1], p[2] + z)
            for i in range(n + 1):
                p = tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3)); self.tube(p, up(p, h), 2.4, mat, 8)
            self.tube(up(a, h), up(b, h), 3.2, "Hazard" if mat == "Steel" else mat, 8); self.tube(up(a, h * 0.55), up(b, h * 0.55), 1.8, mat, 6)
            if kick:
                yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); p = math.degrees(math.atan2(b[2] - a[2], math.hypot(b[0] - a[0], b[1] - a[1])))
                self.obox(tuple((a[k] + b[k]) / 2 + (7 if k == 2 else 0) for k in range(3)), (L, 1.4, 12), mat, yaw, p, bevel=0.3)

    def tiles(self, x0, x1, y0, y1, z, mat, size=200.0, deep=24.0, gap=0.8, bevel=1.2, base="Dark", holes=()):
        """Floor of laid plates on a solid backing; top at z."""
        for r in _cut(x0, x1, y0, y1, holes): self.box(r[0], r[1], r[2], r[3], z - deep - 16, z - 5, base, bevel=0.0)
        nx, ny = max(1, round((x1 - x0) / size)), max(1, round((y1 - y0) / size)); a, b = (x1 - x0) / nx, (y1 - y0) / ny
        for i in range(nx):
            for j in range(ny):
                for r in _cut(x0 + a * i, x0 + a * (i + 1), y0 + b * j, y0 + b * (j + 1), holes): self.box(r[0] + gap, r[1] - gap, r[2] + gap, r[3] - gap, z - 14, z, mat, bevel=bevel)

    def wall(self, a, b, z0, z1, side, mat="Panel", holes=(), base="Dark", trim="Steel", glow=None, wide=200.0, deep=36.0, rows=(0.36, 0.64), kick=26.0, out=None):
        """Clad wall from a to b (x, y); side = +1: the seen face looks to the left of a->b. holes: (along0, along1, z0, z1)."""
        L = math.dist(a, b); f = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); n = (-f[1] * side, f[0] * side); yaw = math.degrees(math.atan2(f[1], f[0])); H = z1 - z0

        def slab(u0, u1, w0, w1, d0, d1, m, bev=1.6, shade=0.0):
            u, w, d = (u0 + u1) / 2, (w0 + w1) / 2, (d0 + d1) / 2; self.obox((a[0] + f[0] * u + n[0] * d, a[1] + f[1] * u + n[1] * d, z0 + w), (u1 - u0, abs(d1 - d0), w1 - w0), m, yaw, bevel=bev, shade=shade)

        hs = [(h[0], h[1], h[2] - z0, h[3] - z0) for h in holes]
        for r in _cut(0, L, 0, H, hs): slab(r[0], r[1], r[2], r[3], -deep, -7, out or base, 0.0)
        cnt = max(1, round(L / wide)); w = L / cnt; edges = [kick + 4] + [kick + 4 + (H - kick - 10) * sum(rows[:i + 1]) for i in range(len(rows) - 1)] + [H - 6]
        for i in range(cnt):
            for lo, hi in zip(edges, edges[1:]):
                for r in _cut(w * i, w * (i + 1), lo, hi, hs):
                    if r[1] - r[0] > 12 and r[3] - r[2] > 12: slab(r[0] + 1.4, r[1] - 1.4, r[2] + 1.4, r[3] - 1.4, -8, 0, mat, 2.2)
        for r in _cut(0, L, 0, kick, hs): slab(r[0], r[1], r[2], r[3], -8, 2.5, trim, 1.2)
        if glow:
            y = edges[1] if len(edges) > 2 else H * 0.6
            for r in _cut(0, L, y - 2.2, y + 2.2, hs): slab(r[0], r[1], r[2], r[3], -8, -2.5, glow, 0.0)
        for h in hs:                                                                      # frame round every opening
            for r in ((h[0] - 14, h[0], h[2], h[3] + 14), (h[1], h[1] + 14, h[2], h[3] + 14), (h[0] - 14, h[1] + 14, h[3], h[3] + 14)) + (((h[0] - 14, h[1] + 14, h[2] - 10, h[2]),) if h[2] > 5 else ()): slab(r[0], r[1], r[2], r[3], -deep - 4, 6, trim, 2.0)

    def ceiling(self, x0, x1, y0, y1, z, mat="Panel", beam="Steel", glow="White", every=400.0, holes=(), lamp=(150, 26), along="x"):
        for r in _cut(x0, x1, y0, y1, holes): self.box(r[0], r[1], r[2], r[3], z, z + 30, "Dark", bevel=0.0)
        nx, ny = max(1, round((x1 - x0) / every)), max(1, round((y1 - y0) / every)); a, b = (x1 - x0) / nx, (y1 - y0) / ny
        for i in range(nx):
            for j in range(ny):
                cx, cy = x0 + a * (i + 0.5), y0 + b * (j + 0.5)
                for r in _cut(x0 + a * i, x0 + a * (i + 1), y0 + b * j, y0 + b * (j + 1), holes): self.box(r[0] + 9, r[1] - 9, r[2] + 9, r[3] - 9, z - 6, z + 2, mat, bevel=2.5)
                if glow and not any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes):
                    p, q = lamp if along == "x" else lamp[::-1]; self.box(cx - p / 2 - 6, cx + p / 2 + 6, cy - q / 2 - 6, cy + q / 2 + 6, z - 13, z - 5, beam, bevel=1.5); self.box(cx - p / 2, cx + p / 2, cy - q / 2, cy + q / 2, z - 14, z - 8, glow, bevel=0.0)
        for i in range(nx + 1): self._beam(x0 + a * i, x0 + a * i, y0, y1, z, beam, holes)
        for j in range(ny + 1): self._beam(x0, x1, y0 + b * j, y0 + b * j, z, beam, holes)

    def _beam(self, x0, x1, y0, y1, z, mat, holes):
        for r in _cut(x0 - (6 if x0 == x1 else 0), x1 + (6 if x0 == x1 else 0), y0 - (6 if y0 == y1 else 0), y1 + (6 if y0 == y1 else 0), holes): self.box(r[0], r[1], r[2], r[3], z - 18, z + 2, mat, bevel=2.0)

    # ---- into the project ------------------------------------------------------------------------------------------------------
    def done(self, folder, mats, collision=True, nanite=True, shadow=True):
        out = []
        for suffix, keys in (("", [m for m in self.b if m not in CLEAR]), ("_Glass", [m for m in self.b if m in CLEAR])):
            if not keys: continue
            dm = unreal.DynamicMesh(); tris = 0
            for i, m in enumerate(keys):
                b = self.b[m]; q = unreal.GeometryScriptSimpleMeshBuffers(); V3, V2 = unreal.Vector, unreal.Vector2D
                q.set_editor_property("vertices", [V3(*p) for p in b["v"]]); q.set_editor_property("normals", [V3(*p) for p in b["n"]]); q.set_editor_property("uv0", [V2(*p) for p in b["uv"]])
                q.set_editor_property("vertex_colors", [unreal.LinearColor(*p) for p in b["c"]]); q.set_editor_property("triangles", [unreal.IntVector(*t) for t in b["t"]]); tris += len(b["t"])
                GS_E.append_buffers_to_mesh(dm, q, i)
            path = folder + "/" + self.name + suffix; sm = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
            if not sm:
                o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
                for k, v in dict(enable_recompute_normals=False, enable_recompute_tangents=True, enable_collision=False).items(): o.set_editor_property(k, v)
                sm, r = GS_N.create_new_static_mesh_asset_from_mesh(dm, path, o)
            o = unreal.GeometryScriptCopyMeshToAssetOptions()
            for k, v in dict(enable_recompute_normals=False, enable_recompute_tangents=True, replace_materials=True, new_materials=[mats[m] for m in keys], new_material_slot_names=list(keys)).items(): o.set_editor_property(k, v)
            GS_A.copy_mesh_to_static_mesh(dm, sm, o, unreal.GeometryScriptMeshWriteLOD(), True)
            s = sm.get_editor_property("nanite_settings"); s.enabled = nanite and not suffix; sm.set_editor_property("nanite_settings", s)
            if collision: sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            unreal.EditorAssetLibrary.save_loaded_asset(sm, False); b = sm.get_bounding_box(); out.append(sm)
            print("MESH %-26s tris %6d  x %.0f..%.0f  y %.0f..%.0f  z %.0f..%.0f" % (self.name + suffix, tris, b.min.x, b.max.x, b.min.y, b.max.y, b.min.z, b.max.z))
        return out


def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _norm(a):
    l = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def _rot(yaw, pitch, roll):
    """Columns = the turned axes; pitch > 0 lifts +x, roll > 0 lifts +y."""
    y, p, r = (math.radians(q) for q in (yaw, pitch, roll)); cy, sy, cp, sp, cr, sr = math.cos(y), math.sin(y), math.cos(p), math.sin(p), math.cos(r), math.sin(r)
    X = (cy * cp, sy * cp, sp); Y0 = (-sy, cy, 0.0); Z0 = _cross(X, Y0)
    Y = tuple(Y0[i] * cr + Z0[i] * sr for i in range(3)); Z = tuple(Z0[i] * cr - Y0[i] * sr for i in range(3))
    return tuple((X[i], Y[i], Z[i]) for i in range(3))


def _cut(a0, a1, b0, b1, holes):
    """The rectangle without the holes, as rectangles."""
    R = [(a0, a1, b0, b1)]
    for h in holes:
        out = []
        for r in R:
            x0, x1, y0, y1 = max(r[0], h[0]), min(r[1], h[1]), max(r[2], h[2]), min(r[3], h[3])
            if x0 >= x1 or y0 >= y1: out.append(r); continue
            out += [q for q in ((r[0], x0, r[2], r[3]), (x1, r[1], r[2], r[3]), (x0, x1, r[2], y0), (x0, x1, y1, r[3])) if q[1] - q[0] > 1 and q[3] - q[2] > 1]
        R = out
    return R
