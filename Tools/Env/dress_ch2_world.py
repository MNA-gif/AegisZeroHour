# GDD §7.2 Chapter 2 look · World pass of L_Ch2_WhiteSilence (Nebil 21.12.2026: "ilk bölüme yaptığımız gibi, çiğ görüntü olmasın,
# saçma sapan tekrar eden gri duvarlar olmasın"). Same recipe as Chapter 1 (dress_ch1_yard / dress_ch1_zones / build_ch1_world):
#   1. materials()   world-space weathered surfaces (instances of M_PortWeathered, prefix MI_ArcticW_): frost creeping up from the floor,
#                    one look per zone (lab white + steel blue band, high-security red band, control teal, yard concrete, plane hold).
#   2. surfaces()    puts them on the grey-box walls / floors / ceilings (slot 0 only; collision and size unchanged).
#   3. structure()   breaks the long flat walls: pilasters / buttresses, ceiling beams, tunnel support arches, shaft girders, pipe and
#                    cable runs, plane hold ribs; the Z6 yard gets a rock rim up to the snowfield and snow drifts along its walls.
#   4. fixtures()    every floating fill light gets a real lamp (caged light under the ceiling or a security light on the nearest wall);
#                    the old light stays as a weaker fill (cd= tag keeps re-runs from halving it again).
#   5. details()     floor lines, hazard edges, zone signs, Helios posters.
#   6. wayfinding()  amber floor arrows along the bot route (test_ch2play ROUTE) and an amber beacon over every area exit.
#   7. grading()     the cold post process gets contrast, grain and vignette like Chapter 1.
# Everything added has NO collision and the tag ArtPass_Ch2 (folder ArtPass_Ch2/...); a part removes only its own actors before it builds.
# Run in the editor with L_Ch2_WhiteSilence open (PIE stopped), one or two parts per call (MCP 30 s limit):
#   exec(open(R + "Tools/Env/dress_ch2_world.py", encoding="utf-8").read()); materials(); surfaces()
import unreal, math, ast

_root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
Y = {"__name__": "aegis_yard_lib"}
exec(open(_root + "Tools/Env/dress_ch1_yard.py", encoding="utf-8").read(), Y)
TAG = "ArtPass_Ch2"
eas, MAT, lib, ph, decal, text, wall_lamp, lamp_light = (Y[k] for k in ("eas", "MAT", "lib", "ph", "decal", "text", "wall_lamp", "lamp_light"))
SODIUM, RED, COLD = Y["SODIUM"], Y["RED"], Y["COLD"]
AMBER, ICE = (1.0, 0.42, 0.06), (0.62, 0.82, 1.0)
CLIFF = ["/Game/Frostscape/Materials/MI_Cliff_0%d" % i for i in (1, 2, 3, 4)]
SNOW = "/Game/Frostscape/Materials/MI_Snow_Master"
POSTER = "/Game/Aegis/Environment/Arctic/SM_Arctic_HeliosPoster"
STEEL, RUST, GRATE = "MI_ArcticW_Steel", "MI_Port_Rust", "MI_ArcticW_Grate"
FLOOR = -2400.0


def part(name):
    """Sets the folder for the next actors and removes what this part built before."""
    Y.update(TAG=TAG, PREFIX="Art2_%s_" % name, FOLDER="ArtPass_Ch2/" + name)
    old = [a for a in eas.get_all_level_actors() if a.actor_has_tag(TAG) and str(a.get_folder_path()).startswith("ArtPass_Ch2/" + name)]
    eas.destroy_actors(old)
    print("PART %s: removed %d old actors" % (name, len(old)))


def world():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    assert w and w.get_name() == "L_Ch2_WhiteSilence", w
    return w


def box(x, y, z, dx, dy, dz, mat, label, shadow=False):
    a = Y["box"](x, y, z, dx, dy, dz, None, label, shadow=shadow)
    m = lib(mat if mat.startswith("/") else MAT + mat)
    a.static_mesh_component.set_material(0, m)
    return a


def pipe(x, y, z, length, r, axis, mat, label):
    a = Y["pipe"](x, y, z, length, r, axis, None, label)
    a.static_mesh_component.set_material(0, lib(mat if mat.startswith("/") else MAT + mat))
    a.static_mesh_component.set_cast_shadow(False)
    return a


# ------------------------------------------------------------------------------------------------ 1. materials
def materials():
    W = {"__name__": "aegis_weathered_lib"}
    exec(open(_root + "Tools/Env/build_weathered_material.py", encoding="utf-8").read(), W)
    inst, phm = W["instance"], W["ph"]
    conc = {"BaseColor": "T_Concrete034_BaseColor", "Normal": "T_Concrete034_Normal", "Roughness": "T_Concrete034_Roughness"}
    paint = dict(conc)     # galvanized steel look: concrete detail under a metallic tint (T_PaintedMetal004 is red paint, it showed as red stripes)
    dry = {"WetResponse": 0.0, "PuddleAmount": 0.0, "GroundZ": FLOOR}
    frost = (0.62, 0.74, 0.86, 1)                       # "band" at the foot of every wall = frost creeping up from the floor
    # Z3 cryo hall: white lab plaster, frost at the foot, few rust runs.
    inst("MI_ArcticW_Lab", phm("worn_plaster_wall"), dict(dry, TileCm=300, BandAmount=1.0, BandTop=FLOOR + 70, TopZ=-1000, RunLength=380,
         RustAmount=0.12, DirtAmount=0.45, DirtHeight=90), {"Tint": (1.0, 1.18, 1.5, 1), "BandColor": frost})
    # Z5 high security pod: dark concrete with a red security band.
    inst("MI_ArcticW_Secure", phm("concrete_wall_004"), dict(dry, TileCm=380, BandAmount=1.0, BandTop=FLOOR + 140, TopZ=-1800, RunLength=300,
         RustAmount=0.2, DirtAmount=0.6), {"Tint": (0.72, 0.74, 0.8, 1), "BandColor": (0.34, 0.03, 0.03, 1)})
    # Z7 control room: cold concrete with a teal band (peeling paint read orange-brown).
    inst("MI_ArcticW_Control", conc, dict(dry, TileCm=260, BandAmount=1.0, BandTop=FLOOR + 115, TopZ=-1800, RunLength=250,
         RustAmount=0.15, DirtAmount=0.55, DirtHeight=70), {"Tint": (0.85, 0.95, 1.0, 1), "BandColor": (0.05, 0.16, 0.17, 1)})
    # Z6 yard: outdoor concrete, frost band, heavy runs from the top (snow melt), some rust from the old fittings.
    inst("MI_ArcticW_Yard", conc, dict(dry, TileCm=420, BandAmount=1.0, BandTop=FLOOR + 90, TopZ=-800, RunLength=900,
         RustAmount=0.45, DirtAmount=0.85, DirtHeight=220), {"Tint": (0.78, 0.86, 1.0, 1), "BandColor": (0.75, 0.84, 0.92, 1)})
    inst("MI_ArcticW_YardFloor", conc, dict(dry, TileCm=320, DirtAmount=0.6), {"Tint": (0.66, 0.7, 0.76, 1)})
    inst("MI_ArcticW_Floor", conc, dict(dry, TileCm=260, DirtAmount=0.55), {"Tint": (0.62, 0.64, 0.68, 1)})
    inst("MI_ArcticW_Ceiling", phm("worn_plaster_wall"), dict(dry, TileCm=320, DirtAmount=0.3), {"Tint": (0.55, 0.58, 0.62, 1)})
    inst(GRATE, phm("DiamondPlate008A"), dict(dry, TileCm=110, Metallic=0.35, RustAmount=0.25), {"Tint": (0.55, 0.6, 0.66, 1)})
    inst(STEEL, paint, dict(dry, TileCm=180, Metallic=0.4, RustAmount=0.3, DirtAmount=0.5), {"Tint": (0.5, 0.56, 0.62, 1)})
    inst("MI_ArcticW_SteelBlue", paint, dict(dry, TileCm=180, Metallic=0.4, RustAmount=0.15, DirtAmount=0.4), {"Tint": (0.32, 0.46, 0.68, 1)})
    inst("MI_ArcticW_SteelYellow", paint, dict(dry, TileCm=180, Metallic=0.3, RustAmount=0.35, DirtAmount=0.6), {"Tint": (1.4, 1.05, 0.25, 1)})
    # T1 cargo plane hold: olive painted metal, frost at the foot (the ramp is open to the snow).
    inst("MI_ArcticW_Hold", paint, dict(dry, GroundZ=0.0, TileCm=220, Metallic=0.35, BandAmount=0.8, BandTop=45, TopZ=500, RunLength=200,
         RustAmount=0.2, DirtAmount=0.6), {"Tint": (0.55, 0.62, 0.48, 1), "BandColor": frost})


    # Surface type for footsteps / bullet impacts (the grey-box materials had these; M_PortWeathered has the default one).
    metal = ("MI_ArcticW_Grate", "MI_ArcticW_Steel", "MI_ArcticW_SteelBlue", "MI_ArcticW_SteelYellow", "MI_ArcticW_Hold")
    for name in ("MI_ArcticW_Lab", "MI_ArcticW_Secure", "MI_ArcticW_Control", "MI_ArcticW_Yard", "MI_ArcticW_YardFloor", "MI_ArcticW_Floor",
                 "MI_ArcticW_Ceiling") + metal:
        mi = lib(MAT + name)
        mi.set_editor_property("phys_material", lib("/Game/Aegis/Physics/Surfaces/PM_Surface_" + ("Metal" if name in metal else "Concrete")))
        mi.set_editor_property("override_phys_material", True)        # an instance uses its own PhysMaterial only with this on
        unreal.MaterialEditingLibrary.update_material_instance(mi)
        unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
    print("PHYSICAL MATERIALS: metal %d, concrete %d" % (len(metal), 7))


# ------------------------------------------------------------------------------------------------ 2. surfaces
SURFACE = (  # label prefix, material (slot 0)
    ("T1_Wall", "MI_ArcticW_Hold"), ("T1_Ceiling", "MI_ArcticW_Hold"), ("T1_Floor", GRATE),
    ("Z1_ElevatorFloor", GRATE),
    ("Z2_TunnelFloor", "MI_ArcticW_Floor"),
    ("Z3_Wall", "MI_ArcticW_Lab"), ("Z3_HallCeiling", "MI_ArcticW_Ceiling"), ("Z3_HallFloor", "MI_ArcticW_Floor"),   # big grate floors sparkled
    ("Z5_Wall", "MI_ArcticW_Secure"), ("Z5_Ceiling", "MI_ArcticW_Ceiling"), ("Z5_Floor", "MI_ArcticW_Floor"),
    ("Z6_Wall", "MI_ArcticW_Yard"), ("Z6_YardFloor", "MI_ArcticW_YardFloor"),
    ("Z7_Wall", "MI_ArcticW_Control"), ("Z7_Ceiling", "MI_ArcticW_Ceiling"), ("Z7_Floor", "MI_ArcticW_Floor"),
)


def surfaces():
    world()
    n = 0
    for a in eas.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        l = a.get_actor_label()
        for pre, mat in SURFACE:
            if l.startswith(pre):
                a.static_mesh_component.set_material(0, lib(MAT + mat))
                n += 1
                break
    # Platforms / ramps / catwalks of the facility zones: weathered steel grating instead of the shiny diamond plate.
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor) and a.get_actor_label()[:3] in ("Z2_", "Z3_", "Z4_", "Z6_") and not a.actor_has_tag(TAG) \
                and "Floor" not in a.get_actor_label():
            m = a.static_mesh_component.get_material(0)
            if m and m.get_name() == "MI_Port_DiamondPlate":
                a.static_mesh_component.set_material(0, lib(MAT + GRATE))
                n += 1
    print("SURFACES:", n)


# ------------------------------------------------------------------------------------------------ 3. structure
def run_along(a0, a1, step):
    n = max(1, int(round((a1 - a0) / float(step))))
    return [a0 + i * (a1 - a0) / n for i in range(n + 1)]


def wall_bays(a0, a1, c, s, along_x, z0, h, step, mat, label, depth=40, width=50, top=True):
    """Pilasters on a wall face at c (s = +1 / -1 into the room) along X or Y, plus a coping strip on top."""
    for a in run_along(a0 + 40, a1 - 40, step):
        x, y = (a, c + s * depth / 2.0) if along_x else (c + s * depth / 2.0, a)
        box(x, y, z0, width if along_x else depth, depth if along_x else width, h, mat, label + "_Pilaster")
    if top:
        L = a1 - a0
        x, y = ((a0 + a1) / 2.0, c + s * 20) if along_x else (c + s * 20, (a0 + a1) / 2.0)
        box(x, y, z0 + h - 40, L if along_x else 40, 40 if along_x else L, 40, mat, label + "_Coping")


def pipes(a0, a1, c, s, along_x, z, label, rs=((9, "MI_ArcticW_SteelBlue"), (6, STEEL), (4, RUST)), gap=22):
    mid, L = (a0 + a1) / 2.0, a1 - a0 - 60
    for i, (r, mat) in enumerate(rs):
        x, y = (mid, c + s * 34) if along_x else (c + s * 34, mid)
        pipe(x, y, z - i * gap, L, r, "x" if along_x else "y", mat, label + "_Pipe")
    for a in run_along(a0 + 40, a1 - 40, 600):
        x, y = (a, c + s * 26) if along_x else (c + s * 26, a)
        box(x, y, z - 70, 10 if along_x else 34, 34 if along_x else 10, 90, STEEL, label + "_Bracket")


def ceiling_beams(x0, x1, y0, y1, z, step, along_x_beams, label, mat=STEEL, depth=60):
    if along_x_beams:          # beams run along X, repeated across Y
        for y in run_along(y0 + 200, y1 - 200, step):
            box((x0 + x1) / 2.0, y, z - depth, x1 - x0, 40, depth, mat, label + "_Beam")
    else:
        for x in run_along(x0 + 200, x1 - 200, step):
            box(x, (y0 + y1) / 2.0, z - depth, 40, y1 - y0, depth, mat, label + "_Beam")


def structure():
    world()
    part("Structure")
    # T1 plane hold: ribs at every 400 cm seam of the hull and across the ceiling.
    for x in range(-5600, -3200, 400):
        for y, s in ((-900, 1), (900, -1)):
            box(x, y + s * 14, 0, 30, 28, 500, "MI_ArcticW_Hold", "T1_Rib")
        box(x, 0, 470, 30, 1800, 30, "MI_ArcticW_Hold", "T1_CeilRib")
    for y in (-860, 860):
        pipe(-4600, y, 380, 2700, 5, "x", RUST, "T1_Cable")
    # Z1 shaft (-1800..2000, -2000..2000, rock): steel ring girders and corner columns.
    for z in (-600, -1200, -1800):
        box(100, -1975, z, 3800, 50, 60, "MI_ArcticW_SteelYellow", "Z1_Girder")
        box(100, 1975, z, 3800, 50, 60, "MI_ArcticW_SteelYellow", "Z1_Girder")
        box(-1775, 0, z, 50, 3900, 60, "MI_ArcticW_SteelYellow", "Z1_Girder")
        box(1975, 0, z, 50, 3900, 60, "MI_ArcticW_SteelYellow", "Z1_Girder")
    for x, y in ((-1760, -1960), (-1760, 1960), (1960, -1960), (1960, 1960)):
        box(x, y, FLOOR, 60, 60, 2400, STEEL, "Z1_Column")
    # Z2 tunnels (2000..10000, -1500..1500, -2400..-1400, rock): support arches every 1000 cm, pipes north, cable tray south.
    for x in range(2500, 10000, 1000):
        for y in (-1470, 1470):
            box(x, y, FLOOR, 50, 50, 1000, STEEL, "Z2_ArchLeg")
        box(x, 0, -1460, 50, 3000, 50, STEEL, "Z2_ArchBeam")
    pipes(2000, 10000, 1500, -1, True, -1520, "Z2_N")
    box(6000, -1465, -1600, 7900, 50, 14, STEEL, "Z2_CableTray")
    for z in (-1593, -1588):
        pipe(6000, -1465, z, 7900, 3, "x", "MI_ArcticW_SteelYellow" if z == -1588 else RUST, "Z2_Cable")
    # Z3 cryo hall (10000..18000, -4000..4000, -2400..-1000): pilasters every 1000 cm, ceiling beams, pipes along both long walls.
    for c, s in ((-4000, 1), (4000, -1)):
        wall_bays(10000, 18000, c, s, True, FLOOR, 1400, 1000, STEEL, "Z3_Long")
        pipes(10000, 18000, c, s, True, -1120, "Z3_Long%d" % s)
    for c, s in ((10050, 1), (17950, -1)):
        for a0, a1 in ((-4000, -400), (400, 4000)):
            wall_bays(a0, a1, c, s, False, FLOOR, 1400, 900, STEEL, "Z3_End")
    ceiling_beams(10000, 18000, -4000, 4000, -1000, 1000, False, "Z3")
    # Z4 turbine gallery (18000..24000, -2000..2000, pit -3200, ceiling -1000, rock): ceiling girders, wall girders over the pit.
    ceiling_beams(18000, 24000, -2000, 2000, -1000, 1500, False, "Z4", "MI_ArcticW_SteelYellow", 80)
    for y in (-1975, 1975):
        box(21000, y, -2460, 6000, 50, 60, "MI_ArcticW_SteelYellow", "Z4_Girder")
        pipes(18000, 24000, y + (25 if y < 0 else -25), 1 if y < 0 else -1, True, -1250, "Z4_%d" % y)
    # Z5 high-security pod (24000..26000, -1000..1000, 600 tall).
    for c, s in ((-1000, 1), (1000, -1)):
        wall_bays(24000, 26000, c, s, True, FLOOR, 600, 500, "MI_ArcticW_SteelBlue", "Z5")
    ceiling_beams(24000, 26000, -1000, 1000, -1780, 500, False, "Z5", STEEL, 40)
    # Z7 control room (34000..36500, -1200..1200, 600 tall).
    for c, s in ((-1200, 1), (1200, -1)):
        wall_bays(34000, 36500, c, s, True, FLOOR, 600, 625, STEEL, "Z7")
        pipes(34000, 36500, c, s, True, -1870, "Z7_%d" % s, rs=((6, STEEL), (4, RUST)))
    ceiling_beams(34000, 36500, -1200, 1200, -1780, 625, False, "Z7", STEEL, 40)
    print("STRUCTURE:", sum(1 for a in eas.get_all_level_actors() if str(a.get_folder_path()) == "ArtPass_Ch2/Structure"))


def yard():
    """Z6 (26000..34000, -4000..4000, walls -2400..-800, open to the sky): buttresses, coping, a rock rim up to the snowfield
    (z -5) so the trees and rocks on the surface no longer float over a gap, snow drifts along the foot of the walls."""
    world()
    part("Yard")
    for c, s in ((-4000, 1), (4000, -1)):
        wall_bays(26000, 34000, c, s, True, FLOOR, 1600, 1000, "MI_ArcticW_Yard", "Z6_Long", depth=90, width=70)
        pipes(26000, 34000, c, s, True, -1000, "Z6_Long%d" % s, rs=((10, RUST), (6, STEEL)))
    for c, s in ((26000, 1), (34000, -1)):
        for a0, a1 in ((-4000, -1000 if c == 26000 else -400), (1000 if c == 26000 else 400, 4000)):
            wall_bays(a0, a1, c, s, False, FLOOR, 1600, 1000, "MI_ArcticW_Yard", "Z6_End", depth=90, width=70)
    # Rock rim: from the wall tops (-800) up to the snowfield, just behind the wall line.
    i = 0
    for x in range(26500, 34000, 1000):
        for y in (-4400, 4400):
            box(x, y, -810, 1040, 220, 830, CLIFF[i % 4], "Z6_Rim"); i += 1
    for y in range(-3500, 4000, 1000):
        for x in (25600, 34400):
            box(x, y, -810, 220, 1040, 830, CLIFF[i % 4], "Z6_Rim"); i += 1
    for x, y in ((25600, -4400), (25600, 4400), (34400, -4400), (34400, 4400)):
        box(x, y, -810, 220, 220, 830, CLIFF[i % 4], "Z6_RimCorner"); i += 1
    # Real Frostscape cliff meshes over the backing boxes (a cube with a cliff texture looked stretched).
    k = 0
    for x in range(26400, 34000, 900):
        for y, yaw in ((-4300, 0), (4300, 180)):        # body 50..390 cm in front of the pivot: from the wall line to 90 cm over the pit
            Y["put"]("/Game/Frostscape/Meshes/SM_Cliff_0%d" % (1 + k % 3), x, y, -830, yaw + (k * 23) % 30 - 15, (1.0, 1.0, 1.5 + (k % 3) * 0.12),
                     None, "Z6_RimCliff", shadow=False)
            k += 1
    for y in range(-3600, 4000, 900):
        for x, yaw in ((25650, -90), (34350, 90)):
            Y["put"]("/Game/Frostscape/Meshes/SM_Cliff_0%d" % (1 + k % 3), x, y, -830, yaw + (k * 23) % 30 - 15, (1.0, 1.0, 1.5 + (k % 3) * 0.12),
                     None, "Z6_RimCliff", shadow=False)
            k += 1
    # Snow drifts at the foot of the long walls (low, kept off the heat vents and the hack terminals).
    vents = (27500, 31000, 33000, 27200)
    i = 0
    for x in range(26400, 34000, 650):
        for y, s in ((-4000, 1), (4000, -1)):
            if any(abs(x - v) < 450 for v in vents):
                continue
            Y["put"]("/Engine/BasicShapes/Sphere", x + (i % 3) * 60, y + s * 120, FLOOR - 25, (i * 37) % 360,
                     (2.4 + (i % 4) * 0.5, 1.6, 0.55 + (i % 3) * 0.12), None, "Z6_SnowDrift", shadow=False).static_mesh_component.set_material(0, lib(SNOW))
            i += 1
    print("YARD:", sum(1 for a in eas.get_all_level_actors() if str(a.get_folder_path()) == "ArtPass_Ch2/Yard"))


# ------------------------------------------------------------------------------------------------ 4. fixtures
def trace(p, d, dist):
    s = unreal.Vector(*p)
    e = unreal.Vector(p[0] + d[0] * dist, p[1] + d[1] * dist, p[2] + d[2] * dist)
    h = unreal.SystemLibrary.line_trace_single(world(), s, e, unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    return None if t[1] else (t[3], t[5])


def fixtures():
    world()
    part("Fixtures")
    for a in sorted(eas.get_all_level_actors(), key=lambda a: a.get_actor_label()):
        l = a.get_actor_label()
        if not isinstance(a, unreal.PointLight) or "_Fill_" not in l or a.actor_has_tag(TAG):
            continue
        c = a.get_component_by_class(unreal.PointLightComponent)
        tags = list(a.get_editor_property("tags"))
        old = [str(t) for t in tags if str(t).startswith("cd=")]
        cd = float(old[0][3:]) if old else c.intensity
        if not old:
            a.set_editor_property("tags", tags + ["cd=%.3f" % cd])
        c.set_intensity(cd * 0.8)
        c.set_volumetric_scattering_intensity(0.0)
        p = a.get_actor_location().to_tuple()
        up = trace(p, (0, 0, 1), 500)
        if up:
            z = up[1].z
            ph("caged_hanging_light", p[0], p[1], z - 2, 0, 1.3, label="Fix_" + l)
            lamp_light(unreal.PointLight, p[0], p[1], z - 110, ICE, max(200, cd * 1.6), 2800, "Fix_" + l + "_L", shadow=False, vol=0.6)
            continue
        best = None
        for f, d in (("-x", (1, 0, 0)), ("+x", (-1, 0, 0)), ("-y", (0, 1, 0)), ("+y", (0, -1, 0))):
            h = trace(p, d, 2500)
            if h and h[0] > 60 and (best is None or h[0] < best[0]):
                best = (h[0], h[1], f)
        if best:
            q = best[1]
            wall_lamp(q.x, q.y, q.z, best[2], ICE, 1400, 3200, "Fix_" + l, vol=1.0)
        else:
            print("NO SURFACE", l)
    # The small rooms had only one dim light: ceiling lamps for the pod room (kept dim, it is a mood beat) and the control room.
    for x, y, cd, col in ((24550, 0, 70, ICE), (25450, 0, 70, ICE), (34700, -600, 130, (0.75, 1.0, 0.95)), (35800, -600, 130, (0.75, 1.0, 0.95)),
                          (34700, 600, 130, (0.75, 1.0, 0.95)), (35800, 600, 130, (0.75, 1.0, 0.95))):
        ph("caged_hanging_light", x, y, -1782, 0, 1.0, label="Fix_Room")
        lamp_light(unreal.PointLight, x, y, -1880, col, cd, 1300, "Fix_Room_L", shadow=False, vol=0.4)
    print("FIXTURES:", sum(1 for a in eas.get_all_level_actors() if str(a.get_folder_path()).startswith("ArtPass_Ch2/Fixtures")))


# ------------------------------------------------------------------------------------------------ 5. details
def details():
    world()
    part("Details")
    Yl, Hz, Wh = "MI_PortDecal_YellowLine", "MI_PortDecal_Hazard", "MI_PortDecal_White"
    for y in (-700, 700):
        decal(6000, y, FLOOR, 7800, 14, Yl, "Z2_Lane")
        decal(14000, y, FLOOR, 7800, 16, Yl, "Z3_Aisle")
    for x in (10200, 17800):
        decal(x, 0, FLOOR, 800, 40, Hz, "Z3_Door", yaw=90)
    for x in (18000, 24000):
        decal(x + (60 if x == 18000 else -60), 0, -2400, 1200, 40, Hz, "Z4_Edge", yaw=90)
    for y in (-3900, 3900):
        decal(30000, y, FLOOR, 7800, 30, Hz, "Z6_Edge")
    decal(30000, 0, FLOOR, 1400, 1400, Wh, "Z6_Pad")
    for x in (24200, 25800):
        decal(x, 0, FLOOR, 700, 40, Hz, "Z5_Door", yaw=90)
    signs = (("CRYO HALL 3", 10053, 0, -1300, "+x", 140, (180, 205, 230)), ("SECTOR C", 10053, -2600, -1700, "+x", 90, (180, 205, 230)),
             ("TURBINE GALLERY", 18030, 0, -1250, "+x", 120, (225, 190, 60)), ("HIGH SECURITY  L4", 23997, 0, -1880, "-x", 70, (230, 60, 50)),
             ("COURTYARD 6", 26050, 2400, -1100, "+x", 170, (210, 215, 220)), ("CONTROL", 33997, 0, -1880, "-x", 90, (120, 220, 210)),
             ("CRYO HALL 3 >", 9950, 0, -1600, "-x", 70, (225, 190, 60)), ("WARNING  -196 C", 17947, 2400, -1500, "-x", 90, (230, 60, 50)))
    for s, x, y, z, f, size, col in signs:
        text(s, x, y, z, f, size, col, "Sign")
    for x, y, yaw in ((12000, -3985, 0), (16000, -3985, 0), (14000, 3985, 180), (25000, -985, 0), (35200, 1185, 180)):
        Y["put"](POSTER, x, y, FLOOR + 150, yaw, 1.0, None, "Poster", shadow=False)
    print("DETAILS:", sum(1 for a in eas.get_all_level_actors() if str(a.get_folder_path()).startswith("ArtPass_Ch2/Details")))


# ------------------------------------------------------------------------------------------------ 6. wayfinding
EXITS = ["T1 ramp door", "Z1 shaft exit", "Z2 door", "Z3 exit", "Z4 door", "Z5 yard door", "Z6 yard exit", "Z7 control room"]


def route():
    src = open(_root + "Tools/Tests/test_ch2play.py", encoding="utf-8").read()
    i = src.index("ROUTE = [")
    j = src.index("]\n", src.index('("exit",)', i)) + 1
    r = ast.literal_eval(src[i + 8:j])
    return [(e[1], e[2], e[3]) for e in r if len(e) == 4 and e[0] in ("walk", "jump")]


def floor_at(x, y):
    top = 300.0 if x < -1800 else -1450.0               # under the ceiling of the underground zones, never the snowfield above
    h = unreal.SystemLibrary.line_trace_single(world(), unreal.Vector(x, y, top), unreal.Vector(x, y, top - 2200),
                                               unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    return t[4].z if t and t[0] else None


def wayfinding():
    world()
    part("Wayfinding")
    W = "/Game/Aegis/Environment/World/"
    pts = route()
    n = 0
    for i in range(len(pts) - 1):
        _, x0, y0 = pts[i]
        _, x1, y1 = pts[i + 1]
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 300:
            continue
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        k = 900.0 if seg < 2400 else 1500.0
        while k < seg - 500:
            x, y = x0 + (x1 - x0) * k / seg, y0 + (y1 - y0) * k / seg
            z = floor_at(x, y)
            if z is not None:
                d = eas.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=-90, yaw=yaw))
                d.decal.set_decal_material(lib(W + "M_FloorArrow"))
                d.decal.set_editor_property("decal_size", unreal.Vector(40, 110, 110))
                Y["own"](d, "Arrow_%02d" % n)
                n += 1
            k += 1500.0
    b = 0
    for name, x, y in pts:
        if name not in EXITS:
            continue
        z = floor_at(x, y)
        if z is None:
            continue
        up = trace((x, y, z + 50), (0, 0, 1), 900)
        bz = min(z + 430, up[1].z - 60) if up else z + 430
        s = Y["put"]("/Engine/BasicShapes/Sphere", x, y, bz, 0, 0.22, None, "Beacon_" + name.replace(" ", ""), shadow=False)
        s.static_mesh_component.set_material(0, lib(W + "MI_Beacon_Amber"))
        lamp_light(unreal.PointLight, x, y, bz - 30, AMBER, 900, 1100, "BeaconLight_" + name.replace(" ", ""), shadow=False, vol=3.0)
        b += 1
    print("WAYFINDING: %d arrows, %d beacons" % (n, b))


# ------------------------------------------------------------------------------------------------ 7. grading
def grading():
    world()
    pp = [a for a in eas.get_all_level_actors() if a.get_actor_label() == "W0_PostProcess_Cold"][0]
    st = pp.get_editor_property("settings")
    for k, v in (("color_contrast", unreal.Vector4(1.08, 1.08, 1.08, 1)), ("color_saturation", unreal.Vector4(1.0, 1.04, 1.1, 1)),
                 ("bloom_intensity", 0.9), ("vignette_intensity", 0.5), ("film_grain_intensity", 0.1)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    pp.set_editor_property("settings", st)
    print("GRADING: W0_PostProcess_Cold contrast 1.08, grain 0.1, vignette 0.5")


def save():
    print("SAVED:", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
