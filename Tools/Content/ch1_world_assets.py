# Ch1 world pass (Nebil 20.12.2026): textures + materials for the harbour sea, the distant city and the floor arrows.
# Pure Python PNG writer (no numpy). Run in the editor:
#   exec(open(R + "Tools/Content/ch1_world_assets.py", encoding="utf-8").read())
# Writes Tools/Content/Textures/World/*.png, imports them to /Game/Aegis/Environment/World and (re)builds
#   M_HarbourWater   dark, glossy water: two panning wave normal maps in world space (no UVs needed, any plane size)
#   M_CityWindows    unlit lit-window grid for far buildings (world-space UVs, a random lit pattern)
#   M_FloorArrow     deferred decal: painted arrow on the ground (colour parameter)
#   M_BeaconGlow     unlit emissive (colour * strength) for beacons, aviation lights, signs
import unreal, os, math, random, struct, zlib

R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(R, "Tools", "Content", "Textures", "World")
DEST = "/Game/Aegis/Environment/World"
os.makedirs(SRC, exist_ok=True)
MEL = unreal.MaterialEditingLibrary


def write_png(path, w, h, px):
    """px: list of (r, g, b, a) 0..255, row-major."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for r, g, b, a in px[y * w:(y + 1) * w]:
            raw += bytes((r, g, b, a))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


def waves():
    """Tileable wave height (integer frequencies only) -> tangent-space normal map."""
    N = 256
    rnd = random.Random(2012)
    comps = [(rnd.randint(1, 6) * rnd.choice((-1, 1)), rnd.randint(1, 6), rnd.uniform(0, 6.28), 1.0 / (1 + i * 0.6)) for i in range(9)]
    def h(x, y):
        return sum(a * math.sin(2 * math.pi * (fx * x + fy * y) / N + p) for fx, fy, p, a in comps)
    px = []
    for y in range(N):
        for x in range(N):
            dx = (h(x + 1, y) - h(x - 1, y)) * 0.5
            dy = (h(x, y + 1) - h(x, y - 1)) * 0.5
            nx, ny, nz = -dx * 2.2, -dy * 2.2, 1.0
            l = math.sqrt(nx * nx + ny * ny + nz * nz)
            px.append((int((nx / l * 0.5 + 0.5) * 255), int((ny / l * 0.5 + 0.5) * 255), int((nz / l * 0.5 + 0.5) * 255), 255))
    write_png(os.path.join(SRC, "T_HarbourWaves_N.png"), N, N, px)


def windows():
    """16 x 16 window cells; ~35 % lit with warm / cold / dim variants, the rest dark glass. Frame = black."""
    N, C = 256, 16
    rnd = random.Random(77)
    px = [(0, 0, 0, 255)] * (N * N)
    cell = N // C
    for cy in range(C):
        for cx in range(C):
            r = rnd.random()
            col = (255, 196, 120) if r < 0.2 else (190, 220, 255) if r < 0.3 else (120, 90, 60) if r < 0.36 else (14, 16, 20)
            for y in range(cy * cell + 3, cy * cell + cell - 4):
                for x in range(cx * cell + 3, cx * cell + cell - 3):
                    px[y * N + x] = col + (255,)
    write_png(os.path.join(SRC, "T_CityWindows.png"), N, N, px)


def arrow():
    """White chevron arrow pointing +X (texture right) in the alpha channel."""
    N = 128
    px = []
    for y in range(N):
        v = (y + 0.5) / N * 2 - 1
        for x in range(N):
            u = (x + 0.5) / N * 2 - 1
            # chevron: a band at |v| = (0.55 - u) * 1.1, width 0.28
            d = abs(abs(v) - (0.62 - u) * 1.05)
            a = 1.0 if (d < 0.17 and -0.7 < u < 0.62 and abs(v) < 0.92) else 0.0
            px.append((255, 255, 255, int(255 * a)))
    write_png(os.path.join(SRC, "T_FloorArrow.png"), N, N, px)


def import_textures():
    tasks = []
    for f in ("T_HarbourWaves_N", "T_CityWindows", "T_FloorArrow"):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = os.path.join(SRC, f + ".png"), DEST, f
        t.replace_existing, t.automated, t.save = True, True, False
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    n = unreal.load_asset(DEST + "/T_HarbourWaves_N")
    n.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    n.set_editor_property("srgb", False)
    n.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    a = unreal.load_asset(DEST + "/T_FloorArrow")
    a.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    a.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    for f in ("T_HarbourWaves_N", "T_CityWindows", "T_FloorArrow"):
        unreal.EditorAssetLibrary.save_asset(DEST + "/" + f, False)
        print("IMPORTED:", DEST + "/" + f)


def new_material(name):
    path = DEST + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        m = unreal.load_asset(path)
        MEL.delete_all_material_expressions(m)
        return m
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())


def E(m, cls, x, y):
    return MEL.create_material_expression(m, cls, x, y)


def world_uv(m, scale, speed, x, y):
    """WorldPosition.xy / scale + Time * speed."""
    wp = E(m, unreal.MaterialExpressionWorldPosition, x - 900, y)
    mask = E(m, unreal.MaterialExpressionComponentMask, x - 700, y)
    mask.set_editor_property("r", True); mask.set_editor_property("g", True)
    MEL.connect_material_expressions(wp, "", mask, "")
    div = E(m, unreal.MaterialExpressionDivide, x - 500, y)
    div.set_editor_property("const_b", scale)
    MEL.connect_material_expressions(mask, "", div, "A")
    if not speed:
        return div
    t = E(m, unreal.MaterialExpressionTime, x - 700, y + 120)
    sp = E(m, unreal.MaterialExpressionMultiply, x - 500, y + 120)
    MEL.connect_material_expressions(t, "", sp, "A")
    c = E(m, unreal.MaterialExpressionConstant2Vector, x - 700, y + 200)
    c.set_editor_property("r", speed[0]); c.set_editor_property("g", speed[1])
    MEL.connect_material_expressions(c, "", sp, "B")
    add = E(m, unreal.MaterialExpressionAdd, x - 300, y)
    MEL.connect_material_expressions(div, "", add, "A")
    MEL.connect_material_expressions(sp, "", add, "B")
    return add


def water():
    m = new_material("M_HarbourWater")
    tex = unreal.load_asset(DEST + "/T_HarbourWaves_N")
    samples = []
    for i, (scale, speed) in enumerate(((900.0, (0.018, 0.007)), (2300.0, (-0.006, 0.011)))):
        uv = world_uv(m, scale, speed, -400, i * 400)
        s = E(m, unreal.MaterialExpressionTextureSample, -200, i * 400)
        s.set_editor_property("texture", tex)
        s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        MEL.connect_material_expressions(uv, "", s, "UVs")
        samples.append(s)
    add = E(m, unreal.MaterialExpressionAdd, 50, 200)
    MEL.connect_material_expressions(samples[0], "RGB", add, "A")
    MEL.connect_material_expressions(samples[1], "RGB", add, "B")
    flat = E(m, unreal.MaterialExpressionScalarParameter, 50, 350)
    flat.set_editor_property("parameter_name", "WaveStrength"); flat.set_editor_property("default_value", 0.55)
    up = E(m, unreal.MaterialExpressionConstant3Vector, 50, 450)
    up.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 1))
    lerp = E(m, unreal.MaterialExpressionLinearInterpolate, 250, 300)
    MEL.connect_material_expressions(up, "", lerp, "A")
    MEL.connect_material_expressions(add, "", lerp, "B")
    MEL.connect_material_expressions(flat, "", lerp, "Alpha")
    norm = E(m, unreal.MaterialExpressionNormalize, 420, 300)
    MEL.connect_material_expressions(lerp, "", norm, "")
    MEL.connect_material_property(norm, "", unreal.MaterialProperty.MP_NORMAL)
    col = E(m, unreal.MaterialExpressionVectorParameter, 250, -150)
    col.set_editor_property("parameter_name", "WaterColor")
    col.set_editor_property("default_value", unreal.LinearColor(0.006, 0.011, 0.014, 1))
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = E(m, unreal.MaterialExpressionScalarParameter, 250, 0)
    rough.set_editor_property("parameter_name", "Roughness"); rough.set_editor_property("default_value", 0.06)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    spec = E(m, unreal.MaterialExpressionConstant, 250, 80)
    spec.set_editor_property("r", 1.0)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_asset(DEST + "/M_HarbourWater", False)
    print("MODIFIED:", DEST + "/M_HarbourWater")


def city():
    """Unlit: window texture on world-space XZ / YZ (picked by the face normal), times Brightness."""
    m = new_material("M_CityWindows")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    tex = unreal.load_asset(DEST + "/T_CityWindows")
    wp = E(m, unreal.MaterialExpressionWorldPosition, -1100, 0)
    # u = (x + y) / 5600 (works on both wall directions of an axis-aligned box), v = z / 5600
    xy = E(m, unreal.MaterialExpressionComponentMask, -900, -60)
    xy.set_editor_property("r", True)
    yy = E(m, unreal.MaterialExpressionComponentMask, -900, 20)
    yy.set_editor_property("g", True)
    zz = E(m, unreal.MaterialExpressionComponentMask, -900, 100)
    zz.set_editor_property("b", True)
    for k, ch in ((xy, "r"), (yy, "g"), (zz, "b")):
        for c in "rgba":
            k.set_editor_property(c, c == ch)   # one channel each (an unset default made a 2/3 vector: LWC append error)
        MEL.connect_material_expressions(wp, "", k, "")
    s = E(m, unreal.MaterialExpressionAdd, -700, -20)
    MEL.connect_material_expressions(xy, "", s, "A")
    MEL.connect_material_expressions(yy, "", s, "B")
    ap = E(m, unreal.MaterialExpressionAppendVector, -500, 40)
    MEL.connect_material_expressions(s, "", ap, "A")
    MEL.connect_material_expressions(zz, "", ap, "B")
    div = E(m, unreal.MaterialExpressionDivide, -330, 40)
    div.set_editor_property("const_b", 5600.0)   # 16 cells -> 3.5 m per window cell (one floor)
    MEL.connect_material_expressions(ap, "", div, "A")
    smp = E(m, unreal.MaterialExpressionTextureSample, -150, 40)
    smp.set_editor_property("texture", tex)
    MEL.connect_material_expressions(div, "", smp, "UVs")
    br = E(m, unreal.MaterialExpressionScalarParameter, -150, 260)
    br.set_editor_property("parameter_name", "Brightness"); br.set_editor_property("default_value", 3.0)
    mul = E(m, unreal.MaterialExpressionMultiply, 80, 100)
    MEL.connect_material_expressions(smp, "RGB", mul, "A")
    MEL.connect_material_expressions(br, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_asset(DEST + "/M_CityWindows", False)
    print("MODIFIED:", DEST + "/M_CityWindows")


def glow():
    m = new_material("M_BeaconGlow")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = E(m, unreal.MaterialExpressionVectorParameter, -400, 0)
    c.set_editor_property("parameter_name", "Color"); c.set_editor_property("default_value", unreal.LinearColor(1, 0.45, 0.08, 1))
    s = E(m, unreal.MaterialExpressionScalarParameter, -400, 200)
    s.set_editor_property("parameter_name", "Strength"); s.set_editor_property("default_value", 20.0)
    mul = E(m, unreal.MaterialExpressionMultiply, -150, 80)
    MEL.connect_material_expressions(c, "", mul, "A")
    MEL.connect_material_expressions(s, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_asset(DEST + "/M_BeaconGlow", False)
    print("MODIFIED:", DEST + "/M_BeaconGlow")


def floor_arrow():
    m = new_material("M_FloorArrow")
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    tex = unreal.load_asset(DEST + "/T_FloorArrow")
    s = E(m, unreal.MaterialExpressionTextureSample, -500, 0)
    s.set_editor_property("texture", tex)
    c = E(m, unreal.MaterialExpressionVectorParameter, -500, -250)
    c.set_editor_property("parameter_name", "Color"); c.set_editor_property("default_value", unreal.LinearColor(0.9, 0.42, 0.05, 1))
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    g = E(m, unreal.MaterialExpressionScalarParameter, -500, 250)
    g.set_editor_property("parameter_name", "Glow"); g.set_editor_property("default_value", 1.5)
    mul = E(m, unreal.MaterialExpressionMultiply, -250, -120)
    MEL.connect_material_expressions(c, "", mul, "A")
    MEL.connect_material_expressions(g, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = E(m, unreal.MaterialExpressionMultiply, -250, 80)
    MEL.connect_material_expressions(s, "A", op, "A")
    op.set_editor_property("const_b", 0.85)
    MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    r = E(m, unreal.MaterialExpressionConstant, -250, 200)
    r.set_editor_property("r", 0.7)
    MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_asset(DEST + "/M_FloorArrow", False)
    print("MODIFIED:", DEST + "/M_FloorArrow")


waves(); windows(); arrow()
import_textures()
water(); city(); glow(); floor_arrow()
