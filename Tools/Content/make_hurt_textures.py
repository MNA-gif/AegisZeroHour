# Player hurt HUD textures (Nebil 20.12.2026): T_HurtEdge (white, opaque at the screen edges) and T_VisorCrack
# (white crack lines from an impact point). Pure Python PNG writer, so it runs in the editor without numpy.
# Run in the editor: exec(open(R + "Tools/Content/make_hurt_textures.py", encoding="utf-8").read())
# Writes Tools/Content/Textures/HUD/*.png, imports them to /Game/Aegis/Textures/HUD and links them in DA_HUD.
import unreal, os, math, random, struct, zlib

R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(R, "Tools", "Content", "Textures", "HUD")
os.makedirs(SRC, exist_ok=True)


def write_png(path, w, h, alpha):
    """alpha: bytearray w*h (0..255); colour is white."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        row = alpha[y * w:(y + 1) * w]
        for a in row:
            raw += b"\xff\xff\xff" + bytes((a,))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# --- Edge mask: superellipse distance, clear inside ~72 %, full at the border (thin, like a frame) ---
W = H = 256
edge = bytearray(W * H)
for y in range(H):
    v = (y + 0.5) / H * 2 - 1
    for x in range(W):
        u = (x + 0.5) / W * 2 - 1
        d = (abs(u) ** 4 + abs(v) ** 4) ** 0.25
        edge[y * W + x] = int(255 * smooth(0.72, 1.0, d) ** 1.8)
write_png(os.path.join(SRC, "T_HurtEdge.png"), W, H, edge)

# --- Visor crack: radial cracks with jitter and branches from an impact point near the upper left ---
N = 512
crack = [0.0] * (N * N)
rnd = random.Random(7)


def stamp(px, py, radius, strength):
    r = int(radius) + 2
    for yy in range(max(0, int(py) - r), min(N, int(py) + r + 1)):
        for xx in range(max(0, int(px) - r), min(N, int(px) + r + 1)):
            d = math.hypot(xx - px, yy - py)
            a = strength * max(0.0, 1.0 - d / (radius + 0.75))
            i = yy * N + xx
            if a > crack[i]:
                crack[i] = a


def line(x0, y0, x1, y1, width, strength):
    steps = int(math.hypot(x1 - x0, y1 - y0) / 0.7) + 1
    for s in range(steps + 1):
        t = s / steps
        stamp(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width, strength)


def crack_line(x, y, ang, length, width, strength, depth):
    seg = 22.0                       # long straight pieces with small kinks: glass, not branches
    walked = 0.0
    while walked < length and 0 <= x < N and 0 <= y < N:
        ang += rnd.uniform(-0.18, 0.18)
        nx, ny = x + math.cos(ang) * seg, y + math.sin(ang) * seg
        fade = 1.0 - walked / length
        line(x, y, nx, ny, width * (0.4 + 0.6 * fade), strength * (0.35 + 0.65 * fade))
        if depth > 0 and rnd.random() < 0.12:
            crack_line(nx, ny, ang + rnd.choice((-1, 1)) * rnd.uniform(0.5, 1.0), length * 0.3, width * 0.6, strength * 0.8, depth - 1)
        x, y = nx, ny
        walked += seg


cx, cy = N * 0.2, N * 0.24
for k in range(9):
    a = k / 9 * 2 * math.pi + rnd.uniform(-0.25, 0.25)
    crack_line(cx, cy, a, rnd.uniform(160, 360), 1.8, 1.0, 1)
for ring in (22, 44):   # straight chords between the spokes (spider-web glass)
    pts = sorted(rnd.uniform(0, 2 * math.pi) for _ in range(7))
    for a0, a1 in zip(pts, pts[1:] + pts[:1]):
        if (a1 - a0) % (2 * math.pi) < 1.4:
            line(cx + math.cos(a0) * ring, cy + math.sin(a0) * ring, cx + math.cos(a1) * ring, cy + math.sin(a1) * ring, 1.1, 0.75)
stamp(cx, cy, 5, 1.0)
write_png(os.path.join(SRC, "T_VisorCrack.png"), N, N, bytearray(int(255 * min(1.0, c)) for c in crack))
print("WROTE:", SRC)

# --- Import and link ---
tasks = []
for name in ("T_HurtEdge", "T_VisorCrack"):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".png")
    t.destination_path = "/Game/Aegis/Textures/HUD"
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = False
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
tex = {}
for name in ("T_HurtEdge", "T_VisorCrack"):
    p = "/Game/Aegis/Textures/HUD/" + name
    tx = unreal.load_asset(p)
    tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tx.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tx.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tx.set_editor_property("never_stream", True)
    unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
    tex[name] = tx
    print("IMPORTED:", p)

ar = unreal.AssetRegistryHelpers.get_asset_registry()
for a in ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisUI", "AegisHUDData")):
    d = a.get_asset()
    d.set_editor_property("hurt_edge_texture", tex["T_HurtEdge"])
    d.set_editor_property("visor_crack_texture", tex["T_VisorCrack"])
    unreal.EditorAssetLibrary.save_asset(str(a.package_name), only_if_is_dirty=False)
    print("MODIFIED:", a.package_name)
