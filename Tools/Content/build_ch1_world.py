# Ch1 world pass (Nebil 20.12.2026, "ilk bölüm çok ham, nereye gidileceği belli değil, altta boşluk, tekne havada").
# Builds, in L_Ch1_RustyRain, everything under the outliner folder "WorldPass/<part>" (actor labels "WP_*").
# Each part first removes its own old actors (only that folder), so it can be run again after layout changes.
# Run in the editor with L_Ch1 open (PIE stopped), one part per call (MCP timeout):
#   exec(open(R + "Tools/Content/build_ch1_world.py", encoding="utf-8").read()); sea(); quay(); boat()
# Needs Tools/Content/ch1_world_assets.py (materials in /Game/Aegis/Environment/World).
import unreal, math, random

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
W = "/Game/Aegis/Environment/World/"
CUBE = "/Engine/BasicShapes/Cube"
PLANE = "/Engine/BasicShapes/Plane"
SEA_Z = -150.0                     # water surface; floors are 20 cm slabs at z -20..0
# Areas below the sea surface that must stay dry (x0, x1, y0, y1): customs lower floor (-250).
DRY = [(6400, 9500, -4850, -2750)]   # customs lower floor (the dry dock pit was filled in on 20.12.2026)


def clear(part):
    gone = 0
    for a in EAS.get_all_level_actors():
        if str(a.get_folder_path()) == "WorldPass/" + part:
            EAS.destroy_actor(a)
            gone += 1
    print("CLEARED: WorldPass/%s (%d actors)" % (part, gone))


def put(part, label, mesh, loc, scale=(1, 1, 1), rot=(0, 0, 0), mat=None, shadows=True, collide=False):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(mesh))
    a.set_actor_scale3d(unreal.Vector(*scale))
    if mat:
        m = unreal.load_asset(mat) if isinstance(mat, str) else mat
        for i in range(c.get_num_materials()):
            c.set_material(i, m)
    c.set_cast_shadow(shadows)
    if not collide:
        # set_collision_enabled() alone does not stick on a placed actor in the editor (20.12.2026: the sea was
        # solid at z -150 and capped the dry dock pit steps); the profile does.
        c.set_collision_profile_name("NoCollision")
        c.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_NO)
    a.set_actor_label("WP_" + label)
    a.set_folder_path("WorldPass/" + part)
    return a


def light(part, label, cls, loc, color, intensity, radius, rot=(0, 0, 0), shadows=False, volumetric=1.0):
    a = EAS.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    lc = a.get_component_by_class(unreal.LocalLightComponent)
    lc.set_intensity(intensity)
    lc.set_light_color(unreal.LinearColor(*color, 1))
    lc.set_attenuation_radius(radius)
    lc.set_cast_shadows(shadows)
    lc.set_editor_property("volumetric_scattering_intensity", volumetric)
    a.set_actor_label("WP_" + label)
    a.set_folder_path("WorldPass/" + part)
    return a


def mesh_actors():
    return [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.StaticMeshActor) and not str(a.get_folder_path()).startswith("WorldPass")]


# ---------------------------------------------------------------- 1. sea
def rects_minus(outer, holes):
    """Axis-aligned rectangle minus holes -> list of rectangles (x-sweep)."""
    xs = sorted({outer[0], outer[1]} | {v for h in holes for v in (h[0], h[1]) if outer[0] < v < outer[1]})
    out = []
    for x0, x1 in zip(xs, xs[1:]):
        cut = sorted((h[2], h[3]) for h in holes if h[0] < x1 and h[1] > x0)
        y = outer[2]
        for y0, y1 in cut:
            if y0 > y:
                out.append((x0, x1, y, y0))
            y = max(y, y1)
        if y < outer[3]:
            out.append((x0, x1, y, outer[3]))
    return out


def sea():
    clear("Sea")
    outer = (-120000, 140000, -110000, 110000)
    for i, (x0, x1, y0, y1) in enumerate(rects_minus(outer, DRY)):
        put("Sea", "Sea_%02d" % i, PLANE, ((x0 + x1) / 2, (y0 + y1) / 2, SEA_Z), ((x1 - x0) / 100, (y1 - y0) / 100, 1),
            mat=W + "M_HarbourWater", shadows=False)
    # the old dark "sea bed" under the quay is now under water; it stays (nothing to see).
    print("CREATED: sea at z %.0f, %d planes" % (SEA_Z, len(rects_minus(outer, DRY))))


# ---------------------------------------------------------------- 2. quay walls
def quay():
    """Concrete faces from each outer slab edge down into the water, so the ground reads as a quay, not a floating tile."""
    clear("Quay")
    G = 100
    occ = set()
    for a in mesh_actors():
        o, e = a.get_actor_bounds(False)
        top = o.z + e.z
        if -25 <= top <= 5 and e.x >= 100 and e.y >= 100 and (e.z <= 40 or o.z - e.z < SEA_Z):   # floor slabs and pier blocks
            for gx in range(int(math.floor((o.x - e.x) / G)), int(math.ceil((o.x + e.x) / G))):
                for gy in range(int(math.floor((o.y - e.y) / G)), int(math.ceil((o.y + e.y) / G))):
                    occ.add((gx, gy))
    def dry(gx, gy):
        x, y = gx * G + G / 2, gy * G + G / 2
        return any(h[0] - 60 <= x <= h[1] + 60 and h[2] - 60 <= y <= h[3] + 60 for h in DRY)
    # edges: (direction, line coordinate, start, end); merge runs along each line
    runs = {}
    for gx, gy in occ:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (gx + dx, gy + dy)
            if n in occ or dry(*n):
                continue
            if dx:
                key = ("x", gx + (1 if dx > 0 else 0), dx)
                runs.setdefault(key, []).append(gy)
            else:
                key = ("y", gy + (1 if dy > 0 else 0), dy)
                runs.setdefault(key, []).append(gx)
    n = 0
    T, TOP, BOT = 40.0, -20.0, SEA_Z - 350.0
    for (axis, line, side), cells in runs.items():
        cells.sort()
        start = prev = cells[0]
        for c in cells[1:] + [None]:
            if c is not None and c == prev + 1:
                prev = c
                continue
            a, b = start * G, (prev + 1) * G
            mid, length = (a + b) / 2, b - a
            if axis == "x":
                x = line * G - side * T / 2
                put("Quay", "Quay_%03d" % n, CUBE, (x, mid, (TOP + BOT) / 2), (T / 100, length / 100, (TOP - BOT) / 100), mat="/Game/Aegis/Environment/Port/Materials/MI_PortW_DockConcrete")
            else:
                y = line * G - side * T / 2
                put("Quay", "Quay_%03d" % n, CUBE, (mid, y, (TOP + BOT) / 2), (length / 100, T / 100, (TOP - BOT) / 100), mat="/Game/Aegis/Environment/Port/Materials/MI_PortW_DockConcrete")
            n += 1
            if c is not None:
                start = prev = c
    print("CREATED: %d quay wall runs" % n)


# ---------------------------------------------------------------- 3. boat in the water
def boat():
    """The escape boat sits in the water: waterline at about a third of the hull height."""
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() in ("F1_Pier_EscapeBoat_StandIn_913", "TripoDressing_F1_Pier_EscapeBoat_StandIn_913"):
            o, e = a.get_actor_bounds(False)
            if not a.static_mesh_component.is_visible():
                continue
            bottom = o.z - e.z
            want = SEA_Z - e.z * 2 * 0.35
            loc = a.get_actor_location()
            a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (want - bottom)), False, False)
            print("MODIFIED:", a.get_actor_label(), "bottom %.0f -> %.0f" % (bottom, want))


# ---------------------------------------------------------------- 4. atmosphere
FOG = {"fog_density": 0.016, "fog_height_falloff": 0.12, "start_distance": 1200.0, "fog_max_opacity": 0.97,
       "enable_volumetric_fog": True, "volumetric_fog_scattering_distribution": 0.55, "volumetric_fog_extinction_scale": 0.7,
       "volumetric_fog_distance": 7000.0}


def atmosphere():
    """Fog takes its colour from the night HDRI (the far harbour shows a sky gradient, not one flat blue), volumetric fog
    gives light shafts in the rain, the moon light scatters. Old values are printed for rollback."""
    acts = EAS.get_all_level_actors()
    fog = [a for a in acts if isinstance(a, unreal.ExponentialHeightFog)][0].component
    for k, v in FOG.items():
        print("MODIFIED: fog.%s %s -> %s" % (k, fog.get_editor_property(k), v))
        fog.set_editor_property(k, v)
    fog.set_editor_property("inscattering_color_cubemap", unreal.load_asset("/Game/Aegis/Environment/Port/Textures/T_HDRI_MoonlessGolf"))
    fog.set_editor_property("inscattering_texture_tint", unreal.LinearColor(0.12, 0.16, 0.24, 1))
    fog.set_editor_property("volumetric_fog_albedo", unreal.Color(150, 160, 175, 255))
    sun = [a for a in acts if isinstance(a, unreal.DirectionalLight)][0].light_component
    sun.set_editor_property("volumetric_scattering_intensity", 2.0)
    print("MODIFIED: fog cubemap T_HDRI_MoonlessGolf, moon volumetric scattering 2")


def water_look(strength=0.35):
    m = unreal.load_asset(W + "M_HarbourWater")
    mi_path = W + "MI_HarbourWater_Ch1"
    if not unreal.EditorAssetLibrary.does_asset_exist(mi_path):
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MI_HarbourWater_Ch1", W[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", m)
    mi = unreal.load_asset(mi_path)
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "WaveStrength", strength)
    unreal.EditorAssetLibrary.save_asset(mi_path, False)
    for a in EAS.get_all_level_actors():
        if str(a.get_folder_path()) == "WorldPass/Sea":
            a.static_mesh_component.set_material(0, mi)
    print("MODIFIED: sea uses MI_HarbourWater_Ch1, WaveStrength", strength)


# ---------------------------------------------------------------- 5. wayfinding (route = Tools/Tests/test_ch1play.py ROUTE)
def route():
    import ast
    R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    src = open(R + "Tools/Tests/test_ch1play.py", encoding="utf-8").read()
    i = src.index("ROUTE = ["); j = src.index("]\n", src.index("F2 helipad", i)) + 1
    return ast.literal_eval(src[i + 8:j])


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def floor_at(x, y, top=2500.0):
    """Highest walkable surface under (x, y) below `top` (ignores WorldPass actors and the sea)."""
    ignore = [a for a in EAS.get_all_level_actors() if str(a.get_folder_path()).startswith("WorldPass")]
    h = unreal.SystemLibrary.line_trace_single(world(), unreal.Vector(x, y, top), unreal.Vector(x, y, -1500),
                                               unreal.TraceTypeQuery.ECC_VISIBILITY, False, ignore, unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    return t[4].z if t and t[0] else None


def ceiling_at(x, y, z, up=800.0):
    h = unreal.SystemLibrary.line_trace_single(world(), unreal.Vector(x, y, z + 30), unreal.Vector(x, y, z + up),
                                               unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    return t[4].z if t and t[0] else None


def arrow(part, label, x, y, z, yaw, size=110.0):
    d = EAS.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=-90, yaw=yaw))
    d.decal.set_decal_material(unreal.load_asset(W + "M_FloorArrow"))
    d.decal.set_editor_property("decal_size", unreal.Vector(40, size, size))
    d.set_actor_label("WP_" + label)
    d.set_folder_path("WorldPass/" + part)
    return d


# Area exits of the critical path (ROUTE names): an amber beacon over each, the brightest thing in view.
EXITS = ["B1 dock ramp", "B1 gate", "T1 tunnel in", "C2 exit", "T2 ramp", "D1 stairs", "T3 catwalk", "T3 ramp down",
         "E2 office", "T4 quay end", "F1 pier", "F2 helipad"]
AMBER = (1.0, 0.42, 0.06)


def wayfinding():
    clear("Wayfinding")
    pts = route()
    n_arrow = n_beacon = 0
    for i in range(len(pts) - 1):
        name, x0, y0 = pts[i]
        _, x1, y1 = pts[i + 1]
        seg = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        prev_yaw = math.degrees(math.atan2(y0 - pts[i - 1][2], x0 - pts[i - 1][1])) if i else yaw
        turn = abs((yaw - prev_yaw + 180) % 360 - 180)
        marks = []
        if i and turn >= 25:
            marks.append(0.0)
        k = 1500.0
        while k < seg - 700:
            marks.append(k)
            k += 1500.0
        for d in marks:
            x, y = x0 + (x1 - x0) * d / seg, y0 + (y1 - y0) * d / seg
            z = floor_at(x, y)
            if z is None or z < -700:
                continue
            arrow("Wayfinding", "Arrow_%02d" % n_arrow, x + math.cos(math.radians(yaw)) * 150, y + math.sin(math.radians(yaw)) * 150, z, yaw)
            n_arrow += 1
    for name, x, y in pts:
        if name not in EXITS:
            continue
        z = floor_at(x, y)
        if z is None:
            continue
        top = ceiling_at(x, y, z)
        bz = min(z + 430, top - 60) if top else z + 430
        put("Wayfinding", "Beacon_%s" % name.replace(" ", ""), "/Engine/BasicShapes/Sphere", (x, y, bz), (0.22, 0.22, 0.22),
            mat=_glow(AMBER, 60.0, "MI_Beacon_Amber"), shadows=False)
        light("Wayfinding", "BeaconLight_%s" % name.replace(" ", ""), unreal.PointLight, (x, y, bz - 30), AMBER, 9000, 1100, volumetric=3.0)
        n_beacon += 1
    print("CREATED: %d floor arrows, %d exit beacons" % (n_arrow, n_beacon))


def _glow(color, strength, name):
    path = W + name
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, W[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", unreal.load_asset(W + "M_BeaconGlow"))
    mi = unreal.load_asset(path)
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*color, 1))
    unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "Strength", strength)
    unreal.EditorAssetLibrary.save_asset(path, False)
    return mi


# ---------------------------------------------------------------- 6. landmarks: burning barrels (warm light pools on the route)
FIRE_SPOTS = ["B1 yard", "C1 maze 4", "C2 plaza", "D1 customs", "E1 quay N", "T4 quay", "F1 pier"]
FIRE = "/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Floor_01"
BARREL = "/Game/Aegis/Environment/Port/Tripo/SM_Port_FuelBarrel"


def clear_spot(x0, y0, z0, x, y):
    """Same floor height, nothing between the route point and the spot, and 70 cm free all around."""
    z = floor_at(x, y, z0 + 300)
    if z is None or abs(z - z0) > 30:
        return None
    h = unreal.SystemLibrary.line_trace_single(world(), unreal.Vector(x0, y0, z0 + 60), unreal.Vector(x, y, z0 + 60),
                                               unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
    if h and h.to_tuple()[0]:
        return None
    for a in range(0, 360, 45):
        dx, dy = math.cos(math.radians(a)) * 70, math.sin(math.radians(a)) * 70
        h = unreal.SystemLibrary.line_trace_single(world(), unreal.Vector(x, y, z + 60), unreal.Vector(x + dx, y + dy, z + 60),
                                                   unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
        if h and h.to_tuple()[0]:
            return None
    return z


def landmarks():
    clear("Landmarks")
    pts = {n: (x, y) for n, x, y in route()}
    names = [n for n, _, _ in route()]
    made = 0
    for name in FIRE_SPOTS:
        x0, y0 = pts[name]
        i = names.index(name)
        nx, ny = pts[names[i + 1]]
        yaw = math.atan2(ny - y0, nx - x0)
        z0 = floor_at(x0, y0)
        spot = None
        for side in (1, -1):
            for off in (330, 450, 250, 600):
                x, y = x0 - math.sin(yaw) * off * side, y0 + math.cos(yaw) * off * side
                z = clear_spot(x0, y0, z0, x, y)
                if z is not None:
                    spot = (x, y, z)
                    break
            if spot:
                break
        if not spot:
            print("SKIPPED: no free spot near", name)
            continue
        x, y, z = spot
        tag = name.replace(" ", "")
        put("Landmarks", "FireBarrel_%s" % tag, BARREL, (x, y, z), (1, 1, 1), rot=(0, 0, made * 47), collide=True)
        put("Landmarks", "FireBarrel2_%s" % tag, BARREL, (x + 75, y + 40, z), (0.95, 0.95, 0.95), rot=(0, 0, made * 91), collide=True)
        top = z + 100
        f = EAS.spawn_actor_from_class(unreal.NiagaraActor, unreal.Vector(x, y, top), unreal.Rotator())
        f.niagara_component.set_asset(unreal.load_asset(FIRE))
        f.set_actor_scale3d(unreal.Vector(0.35, 0.35, 0.45))
        f.set_actor_label("WP_Fire_%s" % tag); f.set_folder_path("WorldPass/Landmarks")
        light("Landmarks", "FireLight_%s" % tag, unreal.PointLight, (x, y, top + 60), (1.0, 0.5, 0.15), 7000, 900, shadows=True, volumetric=2.5)
        made += 1
    print("CREATED: %d burning barrel spots" % made)


# ---------------------------------------------------------------- 7. backdrop: city shores, a container terminal with cranes, ships at anchor
PM = "/Game/Aegis/Environment/Port/Materials/"
CONT = [PM + "MI_Port_Container_Red", PM + "MI_Port_Container_Orange", PM + "MI_Port_Container_Green", PM + "MI_Port_Container_Blue"]


def city_row(rnd, x0, x1, y_near, depth_sign, n):
    """Towers along a far shore: a concrete shore strip at sea level, then towers of lit windows behind it."""
    put("Backdrop", "Shore_%d" % y_near, CUBE, ((x0 + x1) / 2, y_near + depth_sign * 2500, -200), ((x1 - x0) / 100, 50, 4),
        mat=PM + "MI_PortW_DockConcrete", shadows=False)
    x = x0
    i = 0
    while x < x1:
        w = rnd.uniform(1800, 4200)
        d = rnd.uniform(1800, 3500)
        h = rnd.choice((rnd.uniform(2500, 5000), rnd.uniform(5000, 9000), rnd.uniform(9000, 16000)))
        y = y_near + depth_sign * (1500 + rnd.uniform(0, 6000) + d / 2)
        put("Backdrop", "Tower_%d_%02d" % (y_near, i), CUBE, (x + w / 2, y, h / 2), (w / 100, d / 100, h / 100), mat=W + "M_CityWindows", shadows=False)
        if h > 9000 and rnd.random() < 0.7:   # aviation light on tall towers
            put("Backdrop", "AirLight_%d_%02d" % (y_near, i), "/Engine/BasicShapes/Sphere", (x + w / 2, y, h + 120), (1.2, 1.2, 1.2),
                mat=_glow((1.0, 0.05, 0.03), 80.0, "MI_Beacon_Red"), shadows=False)
        x += w + rnd.uniform(200, 1500)
        i += 1


def crane(x, y, yaw, n):
    """Ship-to-shore gantry crane from boxes: 4 legs, cross beams, a boom over the water, a red light on top."""
    rust = PM + "MI_Port_Container_Orange"
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    def P(u, v, z):   # u along the quay, v towards the water
        return (x + u * c - v * s, y + u * s + v * c, z)
    for u in (-900, 900):
        for v in (-1100, 1100):
            put("Backdrop", "Crane%d_Leg" % n, CUBE, P(u, v, 2600), (1.6, 1.6, 52), rot=(0, 0, yaw), mat=rust, shadows=False)
        put("Backdrop", "Crane%d_Beam" % n, CUBE, P(u, 0, 5200), (1.8, 24, 2.4), rot=(0, 0, yaw), mat=rust, shadows=False)
    put("Backdrop", "Crane%d_Boom" % n, CUBE, P(0, 2600, 5600), (20, 80, 3), rot=(0, 0, yaw), mat=rust, shadows=False)
    put("Backdrop", "Crane%d_Cabin" % n, CUBE, P(0, 600, 5000), (6, 6, 5), rot=(0, 0, yaw), mat=PM + "MI_Port_CorrugatedSteel", shadows=False)
    put("Backdrop", "Crane%d_Top" % n, CUBE, P(0, -400, 6600), (4, 4, 22), rot=(0, 0, yaw), mat=rust, shadows=False)
    put("Backdrop", "Crane%d_Light" % n, "/Engine/BasicShapes/Sphere", P(0, -400, 7750), (1.0, 1.0, 1.0),
        mat=_glow((1.0, 0.05, 0.03), 80.0, "MI_Beacon_Red"), shadows=False)


def ship(rnd, x, y, yaw, n, length=18000.0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    def P(u, v, z):
        return (x + u * c - v * s, y + u * s + v * c, z)
    put("Backdrop", "Ship%d_Hull" % n, CUBE, P(0, 0, 150), (length / 100, 28, 9), rot=(0, 0, yaw), mat=PM + "MI_Port_Rust", shadows=False)
    put("Backdrop", "Ship%d_Bridge" % n, CUBE, P(-length / 2 + 1500, 0, 1400), (18, 26, 16), rot=(0, 0, yaw), mat=W + "M_CityWindows", shadows=False)
    u = -length / 2 + 3200
    while u < length / 2 - 1500:
        h = rnd.randint(1, 4)
        put("Backdrop", "Ship%d_Stack" % n, CUBE, P(u + 600, 0, 600 + h * 130), (12, 24, h * 2.6), rot=(0, 0, yaw), mat=rnd.choice(CONT), shadows=False)
        u += 1350
    put("Backdrop", "Ship%d_Mast" % n, "/Engine/BasicShapes/Sphere", P(-length / 2 + 1500, 0, 2500), (0.8, 0.8, 0.8),
        mat=_glow((1.0, 1.0, 0.95), 40.0, "MI_Beacon_White"), shadows=False)


def backdrop():
    clear("Backdrop")
    rnd = random.Random(1912)
    city_row(rnd, -60000, 90000, 26000, 1, 0)     # north shore
    city_row(rnd, -60000, 90000, -26000, -1, 1)   # south shore
    # container terminal on the south shore: cranes over the water, stacks behind them
    for i, x in enumerate(range(-12000, 30000, 7000)):
        crane(x, -24000, 0, i)
    for i in range(60):
        put("Backdrop", "TermStack_%02d" % i, CUBE, (rnd.uniform(-14000, 32000), rnd.uniform(-27500, -25200), 130 * rnd.randint(1, 4)),
            (12, 2.4 * rnd.randint(1, 3), 2.6 * rnd.randint(1, 4)), mat=rnd.choice(CONT), shadows=False)
    ship(rnd, 5000, -15500, 0, 0)
    ship(rnd, 30000, 15000, 180, 1, 22000)
    ship(rnd, -30000, 14000, 8, 2, 15000)
    print("CREATED: backdrop", sum(1 for a in EAS.get_all_level_actors() if str(a.get_folder_path()) == "WorldPass/Backdrop"), "actors")
