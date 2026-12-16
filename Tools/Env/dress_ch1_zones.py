# GDD §7.1 Chapter 1 look · Art pass of all zones except the yard: A bridge / descent, T1, C maze / plaza, T2, D customs, T3 / E1 dry dock, E2 office, T4 quay, F pier / helipad.
# Same rules as dress_ch1_yard.py (whose helpers it uses): only materials and lights of existing actors change, added actors have no collision and the
# tag ArtPass_Zones. Re-running rebuilds only those. Run after build_weathered_material.py and build_prop_materials.py with L_Ch1_RustyRain open.
import unreal

_root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
Y = {"__name__": "aegis_yard_lib"}
exec(open(_root + "Tools/Env/dress_ch1_yard.py", encoding="utf-8").read(), Y)
Y.update(TAG="ArtPass_Zones", PREFIX="Art_", FOLDER="ArtPass/Zones")
eas, MAT, lib, box, pipe, ph, decal, text, wall_lamp, lamp_light, own = (Y[k] for k in
    ("eas", "MAT", "lib", "box", "pipe", "ph", "decal", "text", "wall_lamp", "lamp_light", "own"))
SODIUM, RED, BLUE, COLD = Y["SODIUM"], Y["RED"], Y["BLUE"], Y["COLD"]
CONC, RUST, SHEET = "MI_PortW_DockConcrete", "MI_Port_Rust", "MI_PortW_Corrugated"
Yl, Hz, Wh = "MI_PortDecal_YellowLine", "MI_PortDecal_Hazard", "MI_PortDecal_White"

SURFACE = (  # label prefix (TripoDressing_ is never matched), material for slot 0
    ("A1_Bridge_Deck", "MI_PortW_BridgeDeck"), ("A1_Bridge_Pillar", "MI_PortW_BridgePillar"), ("A2_Descent_DoubleJumpBlock", CONC), ("A2_Descent_Wall", "MI_PortW_LaneWall"),
    ("C1_Maze_Wall", "MI_PortW_MazeWall"), ("D1_Customs_Wall", "MI_PortW_Customs"), ("D1_Customs_DoorLintel", "MI_PortW_Customs"), ("D2_Glass_GlassPartition", "MI_PortW_Customs"),
    ("D1_Customs_Floor", "MI_PortW_CustomsFloor"), ("D1_Customs_Roof", SHEET), ("T2_Ramp_RampRoof", SHEET), ("T2_Ramp_Ramp_Down", "MI_PortW_RampPlate"),
    ("D2_Glass_Stair", "MI_PortW_RampPlate"), ("T3_Overlook_Catwalk_RampDown", "MI_PortW_RampPlate"), ("T3_Overlook_Wall", "MI_PortW_LaneWall"), ("T3_Overlook_Curb", CONC),
    ("T3_Overlook_Floor", "MI_PortW_YardGround"), ("T4_Quay_Floor", "MI_PortW_YardGround"), ("T4_Quay_Curb", CONC), ("W0_World_Floor", "MI_PortW_YardGround"),
    ("E1_Drydock_PitFloor", "MI_PortW_PitFloor"), ("E1_Drydock_Wall", "MI_PortW_DockPit"), ("E2_Office_Wall", "MI_PortW_Office"), ("E2_Office_OfficeRoof", "MI_PortW_OfficeCeiling"),
    ("F1_Pier_PierDeck", "MI_PortW_Planks"), ("F2_Helipad_Jetty", "MI_PortW_Planks"), ("F2_Helipad_Helipad", "MI_PortW_Helipad"), ("F1_Pier_Wall", "MI_PortW_LaneWall"),
    ("F1_Pier_Gatehouse", "MI_PortW_LaneWall"), ("W0_World_SeaBed", "MI_PortW_Sea"))


def surfaces(A):
    n = 0
    for l, a in A.items():
        if isinstance(a, unreal.StaticMeshActor):
            for pre, mat in SURFACE:
                if l.startswith(pre):
                    a.static_mesh_component.set_material(0, lib(MAT + mat)); n += 1
                    break
    print("SURFACES:", n)


def wall(a0, a1, c, face, z0=0, h=600, step=800, coping=True, pipes=True, sheets=(), tag="W", thick=50):
    """Dresses the inner face of a wall: runs a0..a1 along X (face +-y) or Y (face +-x), inner face at c."""
    along_x = face[1] == "y"
    s = 1 if face[0] == "+" else -1
    mid, L = (a0 + a1) / 2.0, a1 - a0

    def b(a, off, z, la, d, lz, mat, label):
        p = (a, c + s * off) if along_x else (c + s * off, a)
        box(p[0], p[1], z, la if along_x else d, d if along_x else la, lz, mat, tag + "_" + label)
    n = max(1, int(round(L / float(step))))
    for i in range(n + 1):
        b(min(max(a0 + i * L / n, a0 + 28), a1 - 28), 9, z0, 55, 18, h - 10, CONC, "Buttress")
    if coping: b(mid, -thick / 2.0, z0 + h - 4, L, thick + 24, 16, RUST, "Coping")
    if pipes:
        for dz, r in ((80, 9), (112, 6), (134, 4)):
            p = (mid, c + s * 32) if along_x else (c + s * 32, mid)
            pipe(p[0], p[1], z0 + h - dz, L - 60, r, "x" if along_x else "y", RUST, tag + "_Pipe")
        for i in range(n + 1): b(min(max(a0 + i * L / n, a0 + 28), a1 - 28), 25, z0 + h - 148, 10, 34, 84, RUST, "PipeBracket")
    for i in sheets:
        a = a0 + (i + 0.5) * L / n
        b(a, 3, z0 + 120, L / n * 0.86, 5, h - 290, SHEET, "Sheet")


def trace(p, d, dist):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    s, e = unreal.Vector(*p), unreal.Vector(p[0] + d[0] * dist, p[1] + d[1] * dist, p[2] + d[2] * dist)
    h = unreal.SystemLibrary.line_trace_single(w, s, e, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    if not h: return None
    t = h.to_tuple()
    return None if t[1] else (t[3], t[5])          # start penetrating -> ignore; (distance, impact point)


SKIP = ("B1_", "B2_", "B3_", "Art_")
NO_FIXTURE = ("Reward", "Fire", "Beacon", "Red", "Boat", "Deck", "DeskLamp", "Helipad", "PlayerStart", "Cell_Lamp", "Moon", "T3_Overlook")


def fixtures(A):
    """Every floating lamp of the grey box gets a real fixture on the nearest wall or ceiling; the old light stays as soft fill without fog glow."""
    for l, a in sorted(A.items()):
        if not isinstance(a, unreal.PointLight) or l.startswith(SKIP): continue
        c = a.get_component_by_class(unreal.PointLightComponent)
        base = a.get_editor_property("tags")
        old = [str(t) for t in base if str(t).startswith("cd=")]
        cd = float(old[0][3:]) if old else c.intensity
        if not old: a.set_editor_property("tags", list(base) + ["cd=%.3f" % cd])          # keeps re-runs from halving it again
        fire = "Fire" in l
        c.set_volumetric_scattering_intensity(0.5 if fire or "Beacon" in l or "Red" in l else 0.0)
        c.set_intensity(cd * (1.0 if fire or "Reward" in l else 0.55))
        if any(k in l for k in NO_FIXTURE): continue
        p = a.get_actor_location().to_tuple()
        col = c.get_editor_property("light_color"); col = (pow(col.r / 255.0, 2.2), pow(col.g / 255.0, 2.2), pow(col.b / 255.0, 2.2))
        up = trace(p, (0, 0, 1), 350)
        name = "Fix_" + l
        if up:
            z = up[1].z
            ph("caged_hanging_light", p[0], p[1], z - 2, 90 if "Corridor" not in l else 0, 1.0, label=name)
            lamp_light(unreal.PointLight, p[0], p[1], z - 95, col, max(45, cd * 0.45), 1100, name + "_L", vol=0.8)
            print("CEILING", l, round(z)); continue
        best = None
        for z in (p[2] - 250, p[2] - 150, p[2] - 50):
            for f, d in (("-x", (1, 0, 0)), ("+x", (-1, 0, 0)), ("-y", (0, 1, 0)), ("+y", (0, -1, 0))):
                h = trace((p[0], p[1], z), d, 1600)
                if h and h[0] > 60 and (best is None or h[0] < best[0] - 60): best = (h[0], h[1], f)
        if best:
            q = best[1]
            wall_lamp(q.x, q.y, q.z, best[2], col, 1300 if cd >= 100 else 650, 3000, name, vol=1.4)
            print("WALL", l, round(best[0]), best[2], [round(v) for v in (q.x, q.y, q.z)])
        else:
            print("NO SURFACE", l, [round(v) for v in p])


def street(x, y, z, yaw, label, color=SODIUM, cd=900, height=520, into=1):
    """Industrial lamp mast: steel post, short arm towards +-y (into) and the same security light as on the walls."""
    pipe(x, y, z + height / 2.0, height, 8, "z", RUST, label + "_Post")
    box(x, y, z, 34, 34, 22, CONC, label + "_Foot")
    box(x, y, z + height * 0.45, 24, 20, 46, "MI_Port_Container_Green", label + "_Switch")
    wall_lamp(x, y + into * 6, z + height - 20, "+y" if into > 0 else "-y", color, cd * 1.6, 2800, label, -58, 1.8, vol=1.4)


def junk(items):
    for i, (n, x, y, z, yaw, s) in enumerate(items):
        ph(n, x, y, z + (9 if n == "old_tyre" else 0), yaw, s, label="Junk_%s" % n, roll=90 if n == "old_tyre" else 0)


def corner(x, y, z, sx, sy, kind=0):
    """Pile in a wall corner; sx / sy = direction into the room."""
    sets = ((("barrel_03", 45, 45), ("barrel_03", 115, 42), ("barrel_03", 44, 112), ("trashbag", 45, 180), ("old_tyre", 200, 45)),
            (("wooden_military_crate", 70, 35), ("trashbag", 40, 110), ("trashbag", 45, 170), ("barrel_03", 175, 42)),
            (("wooden_crate_02", 70, 35), ("wooden_crate_02", 35, 140), ("barrel_03", 190, 45), ("old_tyre", 265, 42)))[kind % 3]
    junk([(n, x + sx * a, y + sy * b, z, (37 * i + 20 * kind) % 360 if n in ("barrel_03", "trashbag", "old_tyre") else (90 if b > a else 2), 1.05) for i, (n, a, b) in enumerate(sets)])


def bounce(pts, cd=150, r=2600, z=1000, color=(0.55, 0.68, 1.0)):
    for p in pts: lamp_light(unreal.PointLight, p[0], p[1], p[2] if len(p) > 2 else z, color, cd, r, "SkyBounce", shadow=False, vol=0.0, src=300)


def zone_a():
    wall(-19000, -9200, 6000, "-y", sheets=(1, 4, 8), tag="A2_N"); wall(1800, 6000, -19000, "+x", sheets=(2,), tag="A2_W")
    wall(1800, 6000, -9200, "-x", sheets=(1,), tag="A2_E"); wall(-19000, -11250, 1800, "+y", sheets=(2, 6), tag="A2_S")
    street(-17000, 4395, 1200, 0, "A1_Lamp1", into=-1); street(-15400, 3605, 1200, 0, "A1_Lamp2")
    street(-14080, 4395, 1200, 0, "A1_Lamp3", RED, 260, 380, -1)
    street(-12600, 4900, 0, 0, "A2_LandingLamp", SODIUM, 1800, 620, -1)      # the warm spot the player sees from the broken bridge end
    decal(-14040, 4000, 1200, 800, 60, Hz, "A1_Edge", yaw=90)
    for y in (3700, 4300): decal(-16000, y, 1200, 3800, 14, Yl, "A1_Line")
    junk((("wooden_military_crate", -14230, 4380, 1200, 4, 1.0), ("trashbag", -14420, 4385, 1200, 30, 0.9), ("barrel_03", -17900, 3640, 1200, 0, 1.0), ("barrel_03", -17900, 4360, 1200, 50, 1.0)))
    corner(-9200, 6000, 0, -1, -1, 0); corner(-19000, 1800, 0, 1, 1, 1); corner(-11250, 1800, 0, -1, 1, 2)
    for x in (-10780, -10020): decal(x, -300, 0, 300, 35, Hz, "A2_Block", yaw=90)
    text("SECTOR 01", -9203, 4740, 330, "-x", 118, (200, 195, 180), "A2_Sign")
    bounce(((-16000, 4000, 2000), (-12000, 4000), (-10400, 1500, 1100), (-10400, -2200, 1100), (-12500, -2500), (-17000, 3000, 700)), 260)


def zone_c():
    wall(-6800, -3200, -1550, "+x", sheets=(1,), tag="C1_W1"); wall(-2400, 1200, -1550, "+x", sheets=(3,), tag="C1_W2")
    wall(-1550, 6450, -6800, "+y", sheets=(2, 6), tag="C1_S"); wall(-1550, 6450, 1200, "-y", sheets=(1, 7), tag="C1_N")
    wall(-6800, -4800, 6450, "-x", tag="C1_E1"); wall(-2800, 1200, 6450, "-x", sheets=(2,), tag="C1_E2")
    for i, (x, y, sx, sy) in enumerate(((-1550, -6800, 1, 1), (-1550, 1200, 1, -1), (6450, -6800, -1, 1), (6450, 1200, -1, -1))): corner(x, y, 0, sx, sy, i)
    # Crane plaza: hazard square under the crane, red work lights on the legs.
    for y in (-3750, -1850): decal(2450, y, 0, 1900, 30, Hz, "C2_Square")
    for x in (1500, 3400): decal(x, -2800, 0, 1900, 30, Hz, "C2_Square", yaw=90)
    for x, y, f in ((2100, -3100, "-x"), (2800, -2500, "+x")): wall_lamp(x, y, 620, f, RED, 500, 1800, "C2_CraneLeg", -50, 1.8)
    for x, y, f in ((2150, -2450, "+y"), (2750, -3150, "-y")): wall_lamp(x, y, 760, f, SODIUM, 2200, 3400, "C2_CraneWork", -48, 2.0)
    text("FIELD C", 2850, 1197, 340, "-y", 165, (205, 190, 160), "C1_Sign"); text("CUSTOMS >", 6447, -2400, 340, "-x", 100, (215, 150, 20), "C1_SignCustoms")
    bounce(((-900, -5200), (-900, -1000), (1200, -5600), (1200, 0), (3800, -5600), (3800, 0), (5800, -5200), (5800, -800), (2450, -2800, 1400)))


def zone_d():
    wall(6500, 9450, -4800, "+y", -250, 800, 740, False, True, tag="D1_S"); wall(6500, 9050, -2800, "-y", -250, 800, 850, False, True, tag="D1_N")
    wall(-4800, -2800, 9450, "-x", -250, 800, 1000, False, False, tag="D1_E")
    for x in range(6900, 9400, 600): box(x, -3800, 505, 22, 1990, 42, RUST, "D1_RoofBeam")
    for x, y in ((8100, -3350), (8600, -3350), (7000, -3350), (8300, -4450)):
        ph("caged_hanging_light", x, y, 505, 90, 1.2, label="D1_Fixture")
        lamp_light(unreal.PointLight, x, y, 400, (0.8, 0.95, 1.0) if y > -4000 else SODIUM, 70, 1300, "D1_Hall", vol=0.8)
    for y in (-3000, -3700): decal(7600, y, -250, 1200, 12, Yl, "D1_Aisle")
    for x, y, z, yaw in ((7100, -3150, 150, 3), (7330, -3150, 150, -2), (7900, -3550, 150, 1), (7300, -3550, 150, 2)):
        ph("wooden_military_crate", x, y, z, yaw, 1.0, label="D1_ShelfCrate")
    corner(9450, -4800, -250, -1, 1, 1)
    ph("utility_box_02", 6560, -2826, -250, 0, 1.2, label="D1_Utility"); ph("security_camera_01", 6530, -2830, 330, 200, 1.5, label="D1_Camera")
    text("GUMRUK", 7775, -2803, 330, "-y", 150, (50, 62, 50), "D1_Sign"); text("CUSTOMS CONTROL", 7775, -2803, 230, "-y", 58, (50, 62, 50), "D1_Sign2")


def zone_e():
    wall(-2750, 3500, 8450, "+x", sheets=(2, 5), tag="T3_W"); wall(8450, 15000, 3500, "-y", sheets=(1, 4), tag="T3_N"); wall(9450, 15000, -2800, "+y", sheets=(3,), tag="T3_S")
    wall(10000, 12500, -2500, "+y", -600, 600, 830, False, True, tag="E1_S"); wall(10000, 12500, 1500, "-y", -600, 600, 830, False, True, tag="E1_N")
    wall(-2500, 1500, 10000, "+x", -600, 600, 800, False, False, tag="E1_W"); wall(-2500, 1500, 12500, "-x", -600, 600, 800, False, False, tag="E1_E")
    street(12900, 1750, 0, 0, "T3_Mast", SODIUM, 1200, 560, 1)
    for y in (-2560, 1560): decal(11250, y, 0, 2600, 40, Hz, "E1_Edge")
    for x in (9940, 12560): decal(x, -500, 0, 4100, 40, Hz, "E1_Edge", yaw=90)
    text("DOCK 04", 12497, -500, -230, "-x", 165, (200, 200, 185), "E1_Sign")
    for x, y, f in ((10000, -1700, "+x"), (10000, 700, "+x"), (12500, -1700, "-x"), (12500, 700, "-x")): wall_lamp(x, y, -190, f, SODIUM if f == "+x" else BLUE, 700 if f == "+x" else 450, 2000, "E1_Pit", -50, 1.6)
    corner(8450, 3500, 0, 1, -1, 2); corner(15000, 3500, 0, -1, -1, 0); corner(15000, -2800, 0, -1, 1, 1)
    wall_lamp(9600, -2800, 460, "+y", SODIUM, 1300, 3000, "T3_Overlook"); wall_lamp(8450, 2400, 440, "+x", SODIUM, 1300, 3000, "T3_CatwalkDown"); wall_lamp(13600, 3500, 440, "-y", SODIUM, 1200, 3000, "T3_North")
    # Office block: ceiling lamps, cables along the corridor, door frame.
    for x, y, cd in ((13300, -1000, 26), (14700, -1000, 34), (13400, -1600, 30), (14300, -400, 24)):
        ph("caged_hanging_light", x, y, 398, 0, 0.9, label="E2_Fixture"); lamp_light(unreal.PointLight, x, y, 300, (0.85, 0.95, 1.0), cd, 800, "E2_Ceiling", vol=0.6)
    for z, r in ((360, 5), (345, 3)): pipe(13700, -1094, z, 1380, r, "x", RUST, "E2_Cable")
    for y in (-1106, -894): box(12968, y, 0, 64, 12, 260, RUST, "E2_DoorFrame")
    box(12968, -1000, 256, 64, 224, 14, RUST, "E2_DoorFrame")
    box(12975, -1000, 270, 50, 200, 130, "MI_PortW_Office", "E2_Lintel")
    wall_lamp(12950, -1000, 340, "-x", SODIUM, 900, 2200, "E2_Entrance", -55, 1.5)
    bounce(((9200, -1500), (9200, 2200), (11250, -1300, 900), (11250, 600, 900), (11500, 2600), (13800, 1600), (14000, -2400, 900)))


def zone_f():
    for x in range(15200, 18900, 900): street(x, -1500 if (x // 900) % 2 else -700, 100, 0, "T4_Lamp", SODIUM, 750, 430, 1 if (x // 900) % 2 else -1)
    for y in (-1480, -720): decal(17000, y, 0, 3700, 22, Hz, "T4_Edge")
    for i, x in enumerate(range(15400, 18900, 600)): decal(x, -1100, 0, 320, 14, Wh, "T4_Lane")
    # Pier: posts with rope rail look, lamps along both edges, life-size signs at the gatehouse.
    for x in range(19200, 23300, 800):
        for y in (-2585, 185): box(x, y, 0, 24, 24, 105, RUST, "F1_Post")
    for y in (-2585, 185):
        for z in (55, 95): pipe(21200, y, z, 4000, 3, "x", RUST, "F1_Rail")
    for x, y in ((19600, -2570), (21200, -2570), (22800, -2570), (20600, 170), (22000, 170)): street(x, y, 0, 0, "F1_Lamp", SODIUM, 1500, 560, 1 if y < 0 else -1)
    text("PIER 2", 19900, -228, 320, "-y", 90, (215, 205, 180), "F1_Sign")
    corner(20000, 180, 0, -1, -1, 0)
    for y in (-1270, -930): decal(24200, y, 0, 1600, 14, Yl, "F2_Jetty")
    street(25040, -1665, 20, 0, "F2_Mast", SODIUM, 700, 520, 1)
    # Helipad: frame, H and green-free edge lights.
    for y in (-1850, -350): decal(25600, y, 20, 1150, 24, Yl, "F2_Frame")
    for x in (25050, 26150): decal(x, -1100, 20, 1480, 24, Yl, "F2_Frame", yaw=90)
    for x in (25450, 25750): decal(x, -1100, 20, 480, 60, Wh, "F2_H", yaw=90)
    decal(25600, -1100, 20, 300, 60, Wh, "F2_H")
    for x in (25030, 25600, 26170):
        for y in (-1670, -530):
            box(x, y, 20, 14, 14, 10, RUST, "F2_EdgeLamp"); lamp_light(unreal.PointLight, x, y, 48, (1.0, 0.55, 0.25), 14, 420, "F2_Edge", shadow=False, vol=1.0, src=3)
    bounce(((16200, -1100), (18000, -1100), (25400, -1100)))
    bounce(((19800, -1200), (21200, -1200), (22600, -1200)), 420)            # boss arena: enemies must read against the sea


def atmosphere(A):
    # Interactive boxes that still had the grid material.
    for l, m in (("A1_Bridge_Workbench_ChapterStart", "MI_PortW_RampPlate"), ("B1_Yard_FuseBox_Tunnel", "MI_Port_Container_Orange"), ("B1_Yard_FuseBox_Walkway", "MI_Port_Container_Orange")):
        A[l].get_component_by_class(unreal.StaticMeshComponent).set_material(0, lib(MAT + m))
    c = A["W0_Moon"].get_component_by_class(unreal.DirectionalLightComponent); c.set_intensity(0.8)
    c = A["W0_SkyLight_HDRI"].get_component_by_class(unreal.SkyLightComponent); c.set_intensity(0.65)
    pp = A["W0_PostProcess_Night"]; st = pp.get_editor_property("settings")
    for k, v in (("color_contrast", unreal.Vector4(1.08, 1.08, 1.08, 1)), ("color_saturation", unreal.Vector4(1.1, 1.08, 1.05, 1)), ("bloom_intensity", 0.9),
                 ("vignette_intensity", 0.5), ("film_grain_intensity", 0.12)):
        st.set_editor_property("override_" + k, True); st.set_editor_property(k, v)
    pp.set_editor_property("settings", st)


def run(save=True):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    assert w and w.get_name() == "L_Ch1_RustyRain", w
    Y["clear"]()
    A = Y["actors"]()
    surfaces(A); fixtures(A)
    zone_a(); zone_c(); zone_d(); zone_e(); zone_f(); atmosphere(A)
    print("ART ACTORS:", len([a for a in eas.get_all_level_actors() if a.actor_has_tag("ArtPass_Zones")]))
    if save: print("SAVED:", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())


if __name__ != "aegis_zones_lib":
    run()
