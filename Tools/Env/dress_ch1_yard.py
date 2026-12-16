# GDD §7.1 Chapter 1 look · Art pass of the entrance yard (B1-B3) on top of the grey box in L_Ch1_RustyRain.
# Only changes materials and lights of existing actors and adds actors WITHOUT collision (tag ArtPass_B1), so walls, navmesh and
# fights stay as measured. Re-running removes and rebuilds only the actors with that tag. Old point lights are kept but switched off.
# Run in the editor with L_Ch1_RustyRain open, after build_weathered_material.py and build_prop_materials.py.
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MAT = "/Game/Aegis/Environment/Port/Materials/"
PH = "/Game/Aegis/Environment/Port/PolyHaven/"
TAG, PREFIX, FOLDER = "ArtPass_B1", "Art_B1_", "ArtPass/B1_Yard"      # dress_ch1_zones.py reuses this file with its own values
SODIUM, RED, BLUE, COLD, FIRE = (1.0, 0.50, 0.17), (1.0, 0.06, 0.04), (0.18, 0.42, 1.0), (0.45, 0.62, 1.0), (1.0, 0.36, 0.08)
NC = unreal.CollisionEnabled.NO_COLLISION


def lib(p):
    return unreal.load_asset(p)


def actors():
    return {a.get_actor_label(): a for a in eas.get_all_level_actors()}


def own(a, label, sub=""):
    a.set_actor_label(PREFIX + label)
    a.set_folder_path(FOLDER + sub)
    a.set_editor_property("tags", [TAG])
    return a


def put(mesh, x, y, z, yaw=0, scale=1, mat=None, label=None, pitch=0, roll=0, shadow=True):
    sm = lib(mesh)
    assert sm, mesh
    a = eas.spawn_actor_from_object(sm, unreal.Vector(x, y, z), unreal.Rotator(roll, pitch, yaw))
    s = scale if isinstance(scale, tuple) else (scale,) * 3
    a.set_actor_scale3d(unreal.Vector(*s))
    c = a.static_mesh_component
    c.set_collision_enabled(NC)
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("can_ever_affect_navigation", False)
    c.set_cast_shadow(shadow)
    if mat:
        for i in range(c.get_num_materials()):
            c.set_material(i, lib(MAT + mat))
    return own(a, label or mesh.rsplit("/", 1)[1])


def ph(n, *a, **k):
    return put(PH + n + "/SM_" + n, *a, **k)


def box(x, y, z, dx, dy, dz, mat, label, yaw=0, shadow=True):
    """Centre at (x, y), base at z, size in cm."""
    return put("/Engine/BasicShapes/Cube", x, y, z + dz / 2.0, yaw, (dx / 100.0, dy / 100.0, dz / 100.0), mat, label, shadow=shadow)


def pipe(x, y, z, length, r, axis, mat, label):
    rot = {"x": dict(pitch=90), "y": dict(roll=90), "z": {}}[axis]
    return put("/Engine/BasicShapes/Cylinder", x, y, z, 0, (r / 50.0, r / 50.0, length / 100.0), mat, label, **rot)


def lamp_light(cls, x, y, z, color, cd, radius, label, yaw=0, pitch=0, cone=62, inner=20, shadow=True, vol=1.0, src=8):
    a = eas.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(0, pitch, yaw))
    c = a.get_component_by_class(unreal.LightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_intensity(cd)
    c.set_light_color(unreal.LinearColor(*color, 1.0))
    c.set_attenuation_radius(radius)
    c.set_cast_shadows(shadow)
    c.set_editor_property("source_radius", src)
    c.set_volumetric_scattering_intensity(vol)
    if cls == unreal.SpotLight:
        c.set_outer_cone_angle(cone)
        c.set_inner_cone_angle(inner)
    return own(a, label, "/Lights")


FACE = {"+y": (0, (0, 1)), "-y": (180, (0, -1)), "+x": (-90, (1, 0)), "-x": (90, (-1, 0))}


def wall_lamp(x, y, z, face, color, cd, radius, label, pitch=-52, scale=1.7, vol=1.8):
    """Security light on a wall that faces `face`: mesh + downward spot + a tiny light that makes the glass glow. Returns the light actors."""
    yaw, d = FACE[face]
    ph("security_light", x, y, z, yaw, scale, label=label + "_Mesh")
    lx, ly = x + d[0] * 62, y + d[1] * 62
    look = {"+y": 90, "-y": -90, "+x": 0, "-x": 180}[face]
    return [lamp_light(unreal.SpotLight, lx, ly, z - 25, color, cd, radius, label, look, pitch, vol=vol),
            lamp_light(unreal.PointLight, lx, ly, z - 45, color, 22, 170, label + "_Glow", shadow=False, vol=0.0, src=2)]


def decal(x, y, z, length, width, mat, label, yaw=0, wall=None):
    """Paint on the ground (wall=None) or on a wall facing `wall`; length along the yaw direction / wall."""
    if wall:
        rot = unreal.Rotator(0, 0, {"+y": -90, "-y": 90, "+x": 180, "-x": 0}[wall])
    else:
        rot = unreal.Rotator(0, -90, yaw)
    a = eas.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, z), rot)
    c = a.get_component_by_class(unreal.DecalComponent)
    c.set_editor_property("decal_size", unreal.Vector(12, length / 2.0, width / 2.0) if wall else unreal.Vector(12, width / 2.0, length / 2.0))
    c.set_decal_material(lib(MAT + mat))
    return own(a, label, "/Decals")


def text(s, x, y, z, wall, size, color, label):
    yaw = {"+y": 90, "-y": -90, "+x": 0, "-x": 180}[wall]
    a = eas.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x, y, z), unreal.Rotator(0, 0, yaw))
    c = a.text_render
    c.set_text(s)
    c.set_world_size(size)
    c.set_text_render_color(unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    c.set_vertical_alignment(unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
    return own(a, label, "/Signs")


def clear():
    old = [a for a in eas.get_all_level_actors() if a.actor_has_tag(TAG)]
    eas.destroy_actors(old)
    print("REMOVED own art actors:", len(old))


def surfaces(A):
    n = 0
    for l, a in A.items():
        if not isinstance(a, unreal.StaticMeshActor) or not a.static_mesh_component.is_visible():
            continue
        p = a.get_actor_location()
        mat = None
        if l.startswith("W0_World_Floor") and -11000 < p.x < -3000 and -7000 < p.y < 500: mat = "MI_PortW_YardGround"
        elif l.startswith(("B1_Yard_Wall", "T1_Gate_Wall", "T1_Gate_PassageRoof")): mat = "MI_PortW_YardWall"
        elif l.startswith(("B1_Yard_LoadingDock", "B1_Yard_Dock_LowCover", "A2_Descent_DashBlock")): mat = "MI_PortW_DockConcrete"
        elif l.startswith(("B2_Tunnel_Wall", "B2_Tunnel_TunnelRoof")): mat = "MI_PortW_Tunnel"
        elif l.startswith("B1_Yard_Ramp"): mat = "MI_PortW_RampPlate"
        elif l.startswith("B1_Yard_Camp_Tarp_"): mat = "MI_PortW_Corrugated"
        if mat:
            a.static_mesh_component.set_material(0, lib(MAT + mat)); n += 1
    print("SURFACES:", n)


def walls():
    S, N, W, E = -6800, -800, -9800, -3550                                   # inner faces of the yard walls
    conc, steel = "MI_PortW_DockConcrete", "MI_PortW_Corrugated"
    for x in range(-9500, -3600, 800):                                       # buttresses split the long walls into bays
        box(x, S + 9, 0, 55, 18, 590, conc, "Buttress_S")
        box(x, N - 9, 0, 55, 18, 590, conc, "Buttress_N")
    for y in (-6500, -5700, -4900): box(W + 9, y, 0, 18, 55, 590, conc, "Buttress_W")
    for y in (-6500, -5700, -4900, -4100, -1500): box(E - 9, y, 0, 18, 55, 590, conc, "Buttress_E")
    box(-6675, -6825, 596, 6350, 74, 16, "MI_Port_Rust", "Coping_S")
    box(-6550, -775, 596, 6050, 74, 16, "MI_Port_Rust", "Coping_N")
    box(-9825, -5600, 596, 74, 2400, 16, "MI_Port_Rust", "Coping_W")
    box(-3525, -5000, 596, 74, 3600, 16, "MI_Port_Rust", "Coping_E1")
    box(-3525, -1800, 596, 74, 1200, 16, "MI_Port_Rust", "Coping_E2")
    for i, x in enumerate((-8700, -6300, -3900)):                            # corrugated repair sheets in some bays
        box(x, S + 3, 130 + 15 * i, 690, 5, 400 - 40 * i, steel, "Sheet_S")
    box(E - 3, -5300, 150, 5, 690, 380, steel, "Sheet_E")
    box(W + 3, -6100, 120, 5, 690, 420, steel, "Sheet_W")
    for z, r in ((520, 9), (488, 6), (466, 4)):                              # service pipes along the south and east wall
        pipe(-6675, S + 32, z, 6250, r, "x", "MI_Port_Rust", "Pipe_S")
        pipe(E - 32, -5000, z, 3550, r, "y", "MI_Port_Rust", "Pipe_E")
    for x in range(-9500, -3600, 800): box(x, S + 25, 452, 10, 34, 84, "MI_Port_Rust", "PipeBracket_S")
    for x, y in ((-8180, S + 22), (-5780, S + 22)): pipe(x, y, 230, 460, 8, "z", "MI_Port_Rust", "DownPipe_S")
    for y in (-5780, -4180): pipe(E - 22, y, 230, 460, 8, "z", "MI_Port_Rust", "DownPipe_E")


def props():
    S, W, E = -6800, -9800, -3550
    # Roller shutters (mesh x -54..254, depth 0..30).
    ph("rollershutter_door", -7650 - 135, S + 14, 0, 0, 1.35, label="Shutter_S")
    ph("rollershutter_door", E - 14, -4480 - 135, 0, 90, 1.35, label="Shutter_E")
    ph("utility_box_02", -8350, S + 24, 0, 180, 1.2, label="Utility_S")
    ph("utility_box_01", -8460, S + 24, 0, 180, 1.2, label="Utility_S2")
    ph("utility_box_02", E - 26, -3900, 0, -90, 1.2, label="Utility_E")
    ph("security_camera_01", -3590, -3330, 560, 120, 1.6, label="Camera_Gate")
    # Corner junk, tight to the walls.
    for i, (n, x, y, z, yaw, s) in enumerate((
            ("barrel_03", -9745, -6735, 0, 20, 1.0), ("barrel_03", -9675, -6750, 0, 75, 1.0), ("barrel_03", -9750, -6660, 0, 130, 1.0),
            ("old_tyre", -9560, -6755, 9, 10, 1.15), ("old_tyre", -9555, -6750, 28, 60, 1.15), ("old_tyre", -9562, -6757, 47, 110, 1.15),
            ("trashbag", -9745, -6570, 0, 40, 1.1), ("trashbag", -9740, -6505, 0, 160, 1.0), ("trashbag", -5930, S + 35, 0, 70, 1.1), ("trashbag", -5990, S + 32, 0, 190, 0.9),
            ("wooden_crate_02", -6060, S + 40, 0, 2, 1.1), ("wooden_crate_02", -6065, S + 40, 50, -4, 1.0),
            ("barrel_03", E - 45, -6750, 0, 0, 1.0), ("barrel_03", E - 115, -6755, 0, 55, 1.0), ("barrel_03", E - 48, -6680, 0, 200, 1.0),
            ("wooden_military_crate", E - 40, -5000, 0, 90, 1.1), ("wooden_military_crate", E - 40, -5002, 51, 86, 1.1),
            ("barrel_03", E - 42, -4260, 0, 15, 1.0), ("trashbag", E - 38, -4200, 0, 15, 1.1),
            ("portable_generator", E - 45, -5560, 0, 90, 1.2),
            ("wooden_crate_02", -9650, -4340, 250, 88, 1.0), ("barrel_03", -9745, -2870, 250, 10, 1.0), ("barrel_03", -9680, -2860, 250, 80, 1.0),
            ("wooden_military_crate", -4300, -6350, 212, 8, 1.2), ("old_tyre", -4120, -6330, 221, 10, 1.1))):
        tyre = n == "old_tyre"
        ph(n, x, y, z, yaw, s, label="Junk_%02d_%s" % (i, n), roll=90 if tyre else 0)


def ground():
    Y, H, Wt = "MI_PortDecal_YellowLine", "MI_PortDecal_Hazard", "MI_PortDecal_White"
    for y in (-3180, -2420):                                                 # drive lane from the dock ramp to the gate
        for i, x in enumerate(range(-7700, -3700, 420)): decal(x + 150, y, 0, 300, 16, Y, "Lane")
    for x in range(-9200, -5000, 520): decal(x, -6150, 0, 560, 12, Wt, "Bay", yaw=90)        # parking bays at the south wall
    for yv in (-3140, -2460): decal(-3640, yv, 0, 130, 28, H, "GateStop")
    decal(-3700, -2800, 0, 620, 45, H, "GateLine", yaw=90)
    decal(-8620, -3600, 250, 1500, 35, H, "DockEdge", yaw=90)
    for d, n in (((-4600, -3150), "TankN"), ((-4600, -3660), "TankS")): decal(d[0], d[1], 0, 1150, 30, H, n)


def signs():
    Wt, R_, Y = (205, 195, 170), (190, 30, 18), (215, 150, 20)
    text("YARD 04", -6700, -6794, 330, "+y", 190, Wt, "Sign_Yard04")
    text("KARTEL GUMRUK SAHASI", -6700, -6794, 215, "+y", 42, Wt, "Sign_Customs")
    text("DANGER  FLAMMABLE", -3553, -3640, 300, "-x", 46, R_, "Sign_Flammable")
    text("NO ENTRY", -9794, -5300, 300, "+x", 90, Y, "Sign_NoEntry")


def lights(A):
    for n in ("B1_Yard_Main_YardLamp_S1", "B1_Yard_Main_YardLamp_S2", "B1_Yard_Main_YardLamp_N1", "B1_Yard_Main_YardLamp_N2", "B1_Yard_Main_Gate",
              "B1_Yard_Tanker_Warning", "B1_Yard_Camp_Fire"):
        c = A[n].get_component_by_class(unreal.LightComponent)
        c.set_visibility(False)
        c.set_editor_property("affects_world", False)
    s = wall_lamp(-7300, -6800, 440, "+y", SODIUM, 1500, 3000, "Lamp_S1") + wall_lamp(-4900, -6800, 440, "+y", SODIUM, 1500, 3000, "Lamp_S2") \
        + wall_lamp(-9100, -6800, 440, "+y", SODIUM, 900, 2600, "Lamp_S0")
    n = wall_lamp(-7000, -2127, 440, "-y", SODIUM, 1400, 3000, "Lamp_N1") + wall_lamp(-5300, -2127, 440, "-y", SODIUM, 1400, 3000, "Lamp_N2")
    wall_lamp(-3602, -3250, 700, "-x", SODIUM, 2400, 3600, "Lamp_GateS", -42, 2.0, vol=0.8)
    wall_lamp(-3602, -2350, 700, "-x", SODIUM, 2400, 3600, "Lamp_GateN", -42, 2.0, vol=0.8)
    s += wall_lamp(-3550, -4600, 450, "-x", (0.85, 0.92, 1.0), 500, 1800, "Lamp_E2")
    s += wall_lamp(-9800, -6250, 440, "+x", SODIUM, 450, 1800, "Lamp_W")
    s += wall_lamp(-3550, -6150, 440, "-x", SODIUM, 700, 2200, "Lamp_E1")
    lamp_light(unreal.PointLight, -4600, -3640, 330, RED, 260, 1500, "Tanker_Red", vol=1.5)
    lamp_light(unreal.PointLight, -4800, -4900, 130, FIRE, 170, 1300, "Camp_Fire", vol=1.5)
    # Moon fill for this zone only: one big soft cold spot high over the yard.
    lamp_light(unreal.SpotLight, -9800, -8600, 4200, COLD, 26000, 9000, "MoonFill", 38, -44, cone=40, inner=15, vol=0.15, src=200)
    # Soft sky bounce without shadows, so nothing goes fully black between the lamps (no fog glow).
    for i, (x, y) in enumerate(((-8600, -5400), (-6300, -5600), (-4500, -5600), (-8700, -3300), (-6400, -3300), (-4500, -2900), (-5900, -4500))):
        lamp_light(unreal.PointLight, x, y, 1000, (0.55, 0.68, 1.0), 170, 2600, "SkyBounce_%d" % i, shadow=False, vol=0.0, src=300)
    # Tunnel: blue maintenance lamps (Shadow route colour) with a caged fixture each.
    for i, x in enumerate((-6500, -5700, -4100)):
        ph("caged_hanging_light", x, -1000, 398, 90, 1.0, label="Tunnel_Fixture")
        lamp_light(unreal.PointLight, x, -1000, 300, BLUE if i != 1 else (0.6, 0.8, 1.0), 55, 900, "Tunnel_%d" % i, vol=1.2)
    # The two fuse boxes keep working: they switch the new lamps of their half.
    for box_name, lamps in (("B1_Yard_FuseBox_Tunnel", s), ("B1_Yard_FuseBox_Walkway", n)):
        A[box_name].set_editor_property("lights", lamps)
    # Grading for this zone (the chapter-wide volume is untouched).
    pp = own(eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(-6700, -3800, 600)), "Grade", "/Lights")
    pp.set_actor_scale3d(unreal.Vector(34, 33, 14))
    pp.set_editor_property("priority", 1.0)
    pp.set_editor_property("blend_radius", 500.0)
    st = pp.get_editor_property("settings")
    for k, v in (("color_contrast", unreal.Vector4(1.08, 1.08, 1.08, 1)), ("color_saturation", unreal.Vector4(1.1, 1.08, 1.05, 1)), ("bloom_intensity", 0.9),
                 ("vignette_intensity", 0.5), ("film_grain_intensity", 0.12)):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    pp.set_editor_property("settings", st)


def run(save=True):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    assert w.get_name() == "L_Ch1_RustyRain", w.get_name()
    clear()
    A = actors()
    surfaces(A); walls(); props(); ground(); signs(); lights(A)
    print("ART ACTORS:", len([a for a in eas.get_all_level_actors() if a.actor_has_tag(TAG)]))
    if save:
        print("SAVED:", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())


if __name__ != "aegis_yard_lib":
    run()
