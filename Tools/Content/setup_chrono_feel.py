import unreal, os
# GDD §4.5 Chrono-Reflex look/sound package + GDD §4.2 movement feel values (Karahan 13.12.2026).
# 1) imports the Chrono SFX (make_chrono_sfx.py) into /Game/Aegis/Audio/SFX (SC_Player, heartbeat loops)
# 2) builds M_PP_ChronoPulse (post-process shock ring with split colour, scalars Pulse / Strength)
# 3) fills DA_CombatTuning Chrono fields, DA_MovementTuning (native-feel values), DA_FeelTuning (speed lines off)
# Safe to run again.

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) if "__file__" in globals() else r"C:/Users/Karahan/Desktop/aegis/AegisZeroHour"
AUDIO = os.path.join(ROOT, "Tools", "Content", "Audio")
MEL = unreal.MaterialEditingLibrary


def import_sounds():
    tasks = []
    for name in ("SFX_Chrono_Enter", "SFX_Chrono_Exit", "SFX_Chrono_Heartbeat"):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(AUDIO, name + ".wav")
        t.destination_path = "/Game/Aegis/Audio/SFX"
        t.replace_existing = True
        t.automated = True
        t.save = False
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    sc = unreal.load_asset("/Game/Aegis/Audio/Mix/SC_Player")
    out = {}
    for name in ("SFX_Chrono_Enter", "SFX_Chrono_Exit", "SFX_Chrono_Heartbeat"):
        s = unreal.load_asset("/Game/Aegis/Audio/SFX/" + name)
        if sc:
            s.set_editor_property("sound_class_object", sc)
        s.set_editor_property("looping", name.endswith("Heartbeat"))
        s.set_editor_property("volume", {"SFX_Chrono_Enter": 0.9, "SFX_Chrono_Exit": 0.7, "SFX_Chrono_Heartbeat": 0.8}[name])
        unreal.EditorAssetLibrary.save_loaded_asset(s)
        out[name] = s
        print("IMPORTED:", name)
    return out


PULSE_HLSL = r"""
float2 uv = GetDefaultSceneTextureUV(Parameters, 14);
float2 c = uv - 0.5;
float aspect = View.ViewSizeAndInvSize.x / max(1.0, View.ViewSizeAndInvSize.y);
float d = length(float2(c.x * aspect, c.y));
float r = Pulse * 1.15;
float ring = saturate(1.0 - abs(d - r) / 0.07);
ring = ring * ring * (3.0 - 2.0 * ring);
float fade = (1.0 - Pulse) * (1.0 - Pulse);
float2 dir = c / max(length(c), 1e-4);
float amt = ring * fade * Strength * 0.07;
float pinch = (1.0 - Pulse) * Strength * 0.015;
float2 o = dir * amt + c * pinch;
float3 col;
col.r = SceneTextureLookup(uv - o * 1.35, 14, false).r;
col.g = SceneTextureLookup(uv - o, 14, false).g;
col.b = SceneTextureLookup(uv - o * 0.65, 14, false).b;
col += ring * fade * Strength * float3(0.015, 0.035, 0.07);
return col;
"""


def pulse_material():
    path = "/Game/Aegis/Materials/PostProcess/M_PP_ChronoPulse"
    m = unreal.load_asset(path)
    if not m:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_PP_ChronoPulse", "/Game/Aegis/Materials/PostProcess", unreal.Material, unreal.MaterialFactoryNew())
        print("CREATED:", path)
    MEL.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    st = MEL.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -700, 200)
    st.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    pulse = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, -100)
    pulse.set_editor_property("parameter_name", "Pulse")
    pulse.set_editor_property("default_value", 1.0)
    strength = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 50)
    strength.set_editor_property("parameter_name", "Strength")
    strength.set_editor_property("default_value", 1.0)
    cu = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, -350, 0)
    cu.set_editor_property("code", PULSE_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("description", "ChronoPulse")
    ins = []
    for n in ("Pulse", "Strength", "Scene"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    MEL.connect_material_expressions(pulse, "", cu, "Pulse")
    MEL.connect_material_expressions(strength, "", cu, "Strength")
    MEL.connect_material_expressions(st, "Color", cu, "Scene")
    MEL.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m)
    return m


def tuning(sounds, pulse):
    ct = unreal.load_asset("/Game/Aegis/Data/DA_CombatTuning")
    for k, v in {"chrono_start_percent": 100.0, "chrono_regen_per_second": 3.0, "chrono_regen_delay": 2.5,
                 "chrono_vignette": 0.9, "chrono_motion_blur": 0.8, "chrono_grain": 0.12, "chrono_bloom": 0.8,
                 "chrono_contrast": 1.3, "chrono_saturation": 0.65, "chrono_fringe_intensity": 1.6, "chrono_pulse_time": 0.5, "chrono_pulse_strength": 1.0, "chrono_pulse_fringe": 2.0,
                 "chrono_pulse_fov": -9.0, "chrono_exit_flash_time": 0.25, "chrono_exit_flash": 2.2}.items():
        ct.set_editor_property(k, v)
    ct.set_editor_property("chrono_tint", unreal.LinearColor(0.74, 0.86, 1.0, 1.0))
    ct.set_editor_property("chrono_pulse_material", pulse)
    ct.set_editor_property("chrono_enter_sound", sounds["SFX_Chrono_Enter"])
    ct.set_editor_property("chrono_exit_sound", sounds["SFX_Chrono_Exit"])
    ct.set_editor_property("chrono_heartbeat_sound", sounds["SFX_Chrono_Heartbeat"])
    unreal.EditorAssetLibrary.save_loaded_asset(ct)
    print("MODIFIED: DA_CombatTuning")

    # Native feel: grip on the ground (friction 14, braking 9000), heavier fall (gravity x1.75) with jump speeds scaled by
    # sqrt(1.75) so jump heights stay what Ch1 is built for, quick acceleration, strong air control.
    mt = unreal.load_asset("/Game/Aegis/Data/DA_MovementTuning")
    for k, v in {"ground_friction": 14.0, "braking_deceleration": 9000.0, "braking_friction_factor": 1.0, "gravity_scale": 1.75,
                 "ground_acceleration": 9000.0, "air_control": 0.85, "first_jump_z_velocity": 635.0, "second_jump_z_velocity": 741.0}.items():
        mt.set_editor_property(k, v)
    unreal.EditorAssetLibrary.save_loaded_asset(mt)
    print("MODIFIED: DA_MovementTuning")

    ft = unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning")
    ft.set_editor_property("speed_lines", False)
    unreal.EditorAssetLibrary.save_loaded_asset(ft)
    print("MODIFIED: DA_FeelTuning")


tuning(import_sounds(), pulse_material())
