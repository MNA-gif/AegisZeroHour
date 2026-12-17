import unreal, os
# GDD §7.2 / §10 · Chapter 2 ambience content + placement (Emrecan 17.12.2026). Run after build_ch2_white_silence.py and
# the dress scripts; re-runnable (own actors are tagged "Ch2Amb"). Needs the wavs / pngs of make_ch2_music.py.
#   - imports MUS_Ch2_Explore / Combat (SC_Music, loop), AMB_Ch2_Facility (SC_World, loop), steam / turbine / machine
#     loops (Ch2 SFX), T_VisorFrost / T_VisorBreath (HUD)
#   - SM_SnowFlake (a small low-poly crystal) + M_SnowFlake for AAegisSnowfall
#   - L_Ch2_WhiteSilence: blizzard over the snowfield and down the shaft, ice dust inside the facility, a white-out
#     fog over the snowfield, and positional sounds (wind, wind in the shaft, steam leaks, turbines, pod refrigeration)

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(PROJECT, "Tools", "Content")
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
G = unreal.GeometryScript_Primitives
LEVEL = "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence"
TAG = "Ch2Amb"
Z = -2400.0


def load(p):
    try:
        return unreal.load_asset(p)
    except Exception:
        return None


def import_one(path_on_disk, dest, name):
    if load(dest + "/" + name):
        return load(dest + "/" + name)
    t = unreal.AssetImportTask()
    t.filename = path_on_disk
    t.destination_path = dest
    t.destination_name = name
    t.replace_existing = True
    t.automated = True
    t.save = False
    AT.import_asset_tasks([t])
    a = load(dest + "/" + name)
    print("IMPORTED:" if a else "FAILED:", dest + "/" + name)
    return a


def sounds():
    sc_music = load("/Game/Aegis/Audio/Mix/SC_Music")
    sc_world = load("/Game/Aegis/Audio/Mix/SC_World")
    out = {}
    for folder, dest, name, cls in [("Music", "/Game/Aegis/Audio/Music", "MUS_Ch2_Explore", sc_music),
                                    ("Music", "/Game/Aegis/Audio/Music", "MUS_Ch2_Combat", sc_music),
                                    ("Ambience", "/Game/Aegis/Audio/Ambience", "AMB_Ch2_Facility", sc_world),
                                    ("Ch2", "/Game/Aegis/Audio/SFX/Ch2", "SFX_Steam_Hiss", sc_world),
                                    ("Ch2", "/Game/Aegis/Audio/SFX/Ch2", "SFX_Turbine_Whoosh", sc_world),
                                    ("Ch2", "/Game/Aegis/Audio/SFX/Ch2", "SFX_Machine_Hum", sc_world)]:
        w = import_one(os.path.join(SRC, "Audio", folder, name + ".wav"), dest, name)
        if w:
            if cls:
                w.set_editor_property("sound_class_object", cls)
            w.set_editor_property("looping", True)
            EAL.save_loaded_asset(w)
        out[name] = w
    # Ch2 one-shots (make_ch2_sfx.py): before 17.12.2026 setup_ch2_mechanics.py imported them without saving.
    for name in ("SFX_Ice_Freeze", "SFX_Ice_Shatter", "SFX_Nitrogen_Burst", "SFX_Laser_Off", "SFX_Door_Open"):
        w = import_one(os.path.join(SRC, "Audio", "Ch2", name + ".wav"), "/Game/Aegis/Audio/SFX/Ch2", name)
        if w:
            if sc_world:
                w.set_editor_property("sound_class_object", sc_world)
            EAL.save_loaded_asset(w)
    # The ice wall DA kept a reference to the missing wave and loaded it as null this session: point it again.
    da = load("/Game/Aegis/Data/DA_Break_IceWall")
    shatter = load("/Game/Aegis/Audio/SFX/Ch2/SFX_Ice_Shatter")
    if da and shatter and da.get_editor_property("break_sound") != shatter:
        da.set_editor_property("break_sound", shatter)
        EAL.save_loaded_asset(da)
        print("MODIFIED: DA_Break_IceWall break_sound")
    wind = load("/Game/Aegis/Audio/SFX/Ch2/SFX_Wind_Blizzard")
    if wind and sc_world:
        wind.set_editor_property("sound_class_object", sc_world)
        EAL.save_loaded_asset(wind)
    out["SFX_Wind_Blizzard"] = wind
    out["SFX_Laser_Hum"] = load("/Game/Aegis/Audio/SFX/Ch2/SFX_Laser_Hum")
    return out


def textures():
    for name in ("T_VisorFrost", "T_VisorBreath"):
        tex = import_one(os.path.join(SRC, "Textures", name + ".png"), "/Game/Aegis/Textures/Ch2", name)
        if tex:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property("srgb", True)
            EAL.save_loaded_asset(tex)


def flake():
    mat_path = "/Game/Aegis/Materials/Ch2/M_SnowFlake"
    m = load(mat_path)
    if not m:
        m = AT.create_asset("M_SnowFlake", "/Game/Aegis/Materials/Ch2", unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(0.92, 0.95, 1.0, 1))
    glow = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 150)
    glow.set_editor_property("parameter_name", "Glow")
    glow.set_editor_property("default_value", 0.12)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 120)
    MEL.connect_material_expressions(col, "", mul, "A")
    MEL.connect_material_expressions(glow, "", mul, "B")
    rough = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -250, 260)
    rough.set_editor_property("r", 0.6)
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    mesh_path = "/Game/Aegis/Meshes/Ch2/SM_SnowFlake"
    sm = load(mesh_path)
    dm = G.append_sphere_lat_long(unreal.DynamicMesh(), unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), 50.0, 4, 6,
                                  unreal.GeometryScriptPrimitiveOriginMode.CENTER)   # 100 cm across: scaled per instance
    if not sm:
        opts = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.set_editor_property("enable_nanite", False)
        opts.set_editor_property("enable_collision", False)
        r = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, mesh_path, opts)
        sm = r[0] if isinstance(r, tuple) else r
    co = unreal.GeometryScriptCopyMeshToAssetOptions()
    co.set_editor_property("replace_materials", True)
    co.set_editor_property("new_materials", [m])
    unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, co, unreal.GeometryScriptMeshWriteLOD())
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).remove_collisions(sm)
    EAL.save_loaded_asset(sm)
    return sm, m


def attenuate(comp, radius, falloff, volume=1.0):
    comp.set_editor_property("override_attenuation", True)
    a = comp.get_editor_property("attenuation_overrides")
    a.set_editor_property("attenuation_shape", unreal.AttenuationShape.SPHERE)
    a.set_editor_property("attenuation_shape_extents", unreal.Vector(radius, 0, 0))
    a.set_editor_property("falloff_distance", falloff)
    a.set_editor_property("spatialize", True)
    comp.set_editor_property("attenuation_overrides", a)
    comp.set_editor_property("volume_multiplier", volume)


def run():
    snd = sounds()
    textures()
    sm, mat = flake()
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(LEVEL)
    for a in eas.get_all_level_actors():
        if TAG in [str(t) for t in a.tags]:
            eas.destroy_actor(a)

    def tag(a, label, folder="Ambience"):
        a.tags = [TAG]
        a.set_actor_label(label)
        a.set_folder_path("Ch2Art/" + folder)
        return a

    def snow(label, center, extent, **kw):
        a = eas.spawn_actor_from_class(unreal.AegisSnowfall, unreal.Vector(*center))
        a.set_editor_property("area_center", unreal.Vector(*center))
        a.set_editor_property("area_extent", unreal.Vector(*extent))
        a.set_editor_property("flake_mesh", sm)
        a.set_editor_property("flake_material", mat)
        for k, v in kw.items():
            a.set_editor_property(k, unreal.Vector(*v) if isinstance(v, tuple) else v)
        return tag(a, label, "Snow")

    # Blizzard: snowfield, rim and down the shaft (GDD: 20 m visibility outside). Streaks in the wind, hidden in the plane.
    snow("Snow_Blizzard", (-3500, 0, 0), (5800, 5300, 2700), flake_count=6500, box_size=(2600, 2600, 1800), fall_speed=330.0,
         wind=(560, 160, 0), gust_strength=0.8, gust_period=6.5, turbulence=130.0, flake_size=1.5, streak_per_speed=0.011,
         hide_under_roof=True, visor_frost=0.55, breath_period=4.0)
    # Ice dust floating in the facility's cold air (cobalt light catches it).
    snow("Snow_IceDust", (19250, 0, -2000), (17300, 4200, 1500), flake_count=1100, box_size=(2200, 2200, 1200), fall_speed=22.0,
         wind=(25, 10, 0), gust_strength=0.3, gust_period=9.0, turbulence=28.0, flake_size=0.9, streak_per_speed=0.002,
         hide_under_roof=False, visor_frost=0.2, breath_period=4.6)

    # White-out over the snowfield (a local fog volume: thick outside, nothing inside the facility).
    if hasattr(unreal, "LocalFogVolume"):
        # Extinction is per metre: 0.9 was a total white-out; ~0.06 leaves 20-30 m of sight (GDD: 20 m outside).
        fv = eas.spawn_actor_from_class(unreal.LocalFogVolume, unreal.Vector(-3500, 0, 0))
        fv.set_actor_scale3d(unreal.Vector(70, 62, 22))
        c = fv.get_component_by_class(unreal.LocalFogVolumeComponent)
        for k, v in (("radial_fog_extinction", 0.07), ("height_fog_extinction", 0.05), ("height_fog_falloff", 600.0),
                     ("fog_albedo", unreal.LinearColor(0.85, 0.9, 1.0, 1)), ("fog_emissive", unreal.LinearColor(0.004, 0.006, 0.01, 1))):
            try:
                c.set_editor_property(k, v)
            except Exception as e:
                print("fog property", k, e)
        tag(fv, "Fog_WhiteOut", "Fog")

    def sound(label, at, wave, radius, falloff, volume=1.0):
        if not wave:
            return None
        a = eas.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(*at))
        ac = a.get_component_by_class(unreal.AudioComponent)
        ac.set_sound(wave)
        attenuate(ac, radius, falloff, volume)
        return tag(a, label, "Sound")

    # The builder's wind is 2D (heard everywhere); give it a range like the rest.
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "W0_Wind_Snowfield":
            attenuate(a.get_component_by_class(unreal.AudioComponent), 4500, 4000, 1.0)
    sound("Amb_Wind_Shaft", (0, 0, -1200), snd["SFX_Wind_Blizzard"], 1800, 1600, 0.55)
    sound("Amb_Wind_ShaftBottom", (0, 0, Z + 400), snd["SFX_Wind_Blizzard"], 900, 1800, 0.3)
    for x in range(3000, 9600, 1300):
        y = -500 if (x // 1300) % 2 else 500
        sound("Amb_Steam_%d" % x, (x, y, Z + 250), snd["SFX_Steam_Hiss"], 250, 900, 0.5)
    for i, bx in enumerate((19250, 20250, 21350, 22450)):
        sound("Amb_Turbine_%d" % i, (bx, 0, Z - 350), snd["SFX_Turbine_Whoosh"], 700, 2000, 0.9)
    sound("Amb_PodHall_Refrigeration", (14000, 0, Z + 300), snd["SFX_Machine_Hum"], 3000, 2500, 0.6)
    sound("Amb_KeremPod_Refrigeration", (25000, 600, Z + 150), snd["SFX_Machine_Hum"], 400, 1200, 0.5)
    sound("Amb_Yard_Pods", (31000, 0, Z + 300), snd["SFX_Machine_Hum"], 3000, 2500, 0.4)
    # Frozen steam: an unlit cloud must sit near the scene's dark exposure, or it burns out to white discs.
    cloud = load("/Game/Aegis/Materials/Ch2/M_NitrogenCloud")
    if cloud:
        for e in MEL.get_material_expressions(cloud):
            if isinstance(e, unreal.MaterialExpressionFresnel):
                e.set_editor_property("exponent", 1.3)   # soft rim (setup_ch2_mechanics.py sets it too now)
                MEL.recompile_material(cloud)
                print("MODIFIED: M_NitrogenCloud fresnel exponent 1.3, saved", EAL.save_loaded_asset(cloud))
    steam = load("/Game/Aegis/Materials/Ch2/MI_FrozenSteam")
    if steam:
        MEL.set_material_instance_vector_parameter_value(steam, "Color", unreal.LinearColor(0.045, 0.06, 0.09, 1))
        MEL.set_material_instance_scalar_parameter_value(steam, "Opacity", 0.35)
        MEL.update_material_instance(steam)
        EAL.save_loaded_asset(steam)
    les.save_current_level()
    print("CH2 AMBIENCE DONE")


run()
