"""GDD §7.1 / §19.7 - imports our own helicopter (Tools/Content/Models/Vehicles/build_kestrel.py), its materials, and fills
DA_RotorWash. Run after setup_air.py, PIE stopped. Never saves DA_HelipadScene_Ch1: its MH-6 is missing on most machines and a save
there would wipe the references."""
import os
import unreal

AT, EAL, MEL, P = unreal.AssetToolsHelpers.get_asset_tools(), unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Content", "Models", "Vehicles")
DIR, AIR, MPC = "/Game/Aegis/Vehicles/Kestrel", "/Game/Aegis/Materials/Air", "/Game/Aegis/Environment/Weather/MPC_Weather"
# colour, metallic, roughness, emissive strength, wear (how much bare metal and dirt show)
MATS = {"Paint": ((0.030, 0.035, 0.042), 0.35, 0.44, 0, 0.55), "Dark": ((0.012, 0.012, 0.013), 0.0, 0.72, 0, 0.25), "Metal": ((0.26, 0.27, 0.29), 1.0, 0.36, 0, 0.4),
        "Glass": ((0.004, 0.007, 0.009), 0.0, 0.07, 0, 0.0), "Trim": ((0.50, 0.19, 0.025), 0.1, 0.5, 0, 0.5), "Cabin": ((0.060, 0.066, 0.072), 0.1, 0.75, 0, 0.35), "Glow": ((0.55, 0.05, 0.03), 0.0, 0.4, 0.8, 0.0)}
CODE = r"""
struct FN { float h(float3 p) { p = frac(p * 0.1031 + 0.37); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y), lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); } } N;
float big = N.n(L * 0.017) * 0.6 + N.n(L * 0.06) * 0.4, fine = N.n(L * float3(0.5, 0.5, 0.12)), chip = N.n(L * 0.34) * N.n(L * 0.045);
float wear = smoothstep(0.52, 0.62, chip) * Wear;
float streak = smoothstep(0.55, 0.9, fine) * Wear * 0.5;
Rough = saturate(lerp(R + (big - 0.5) * 0.28 * Wear, 0.42, wear)) * lerp(1.0, 0.42, Wet * (0.4 + 0.6 * big));
Metal = lerp(M, 0.85, wear);
return lerp(C * (0.72 + 0.56 * big) * (1 - streak), float3(0.15, 0.15, 0.155), wear * 0.7);
"""


def master():
    path = DIR + "/M_Kestrel"
    m = unreal.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset("M_Kestrel", DIR, unreal.Material, unreal.MaterialFactoryNew())
    MEL.delete_all_material_expressions(m)
    ex = lambda c, y, **k: [e := MEL.create_material_expression(m, c, -800, y), [e.set_editor_property(a, b) for a, b in k.items()]][0]
    S = lambda n, v, y: ex(unreal.MaterialExpressionScalarParameter, y, parameter_name=n, default_value=v)
    col = ex(unreal.MaterialExpressionVectorParameter, 0, parameter_name="Color", default_value=unreal.LinearColor(0.03, 0.035, 0.04, 1))
    wet = ex(unreal.MaterialExpressionCollectionParameter, 200, collection=unreal.load_asset(MPC), parameter_name="Wetness")
    glow = S("Glow", 0, 500)
    src = dict(L=ex(unreal.MaterialExpressionLocalPosition, 100), C=col, M=S("Metallic", 0.3, 300), R=S("Roughness", 0.4, 400), Wear=S("Wear", 0.5, 450), Wet=wet)
    c = ex(unreal.MaterialExpressionCustom, 0, code=CODE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ins, outs = [], []
    for n in src:
        i = unreal.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
    for n in ("Rough", "Metal"):
        o = unreal.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1); outs.append(o)
    c.set_editor_property("inputs", ins); c.set_editor_property("additional_outputs", outs)
    for n, e in src.items():
        assert MEL.connect_material_expressions(e, "", c, n), n
    MEL.connect_material_property(c, "return", P.MP_BASE_COLOR); MEL.connect_material_property(c, "Rough", P.MP_ROUGHNESS); MEL.connect_material_property(c, "Metal", P.MP_METALLIC)
    mul = ex(unreal.MaterialExpressionMultiply, 600)
    MEL.connect_material_expressions(col, "", mul, "A"); MEL.connect_material_expressions(glow, "", mul, "B"); MEL.connect_material_property(mul, "", P.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); EAL.save_loaded_asset(m)
    print("M_Kestrel ps", MEL.get_statistics(m).num_pixel_shader_instructions)
    return m


def run():
    m, mis = master(), {}
    for n, (c, met, r, g, w) in MATS.items():
        p = DIR + "/MI_Kestrel_" + n
        mi = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset("MI_Kestrel_" + n, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, m)
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*c, 1))
        for k, v in (("Metallic", met), ("Roughness", r), ("Glow", g), ("Wear", w)):
            MEL.set_material_instance_scalar_parameter_value(mi, k, v)
        MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); mis[n] = mi
    meshes = {}
    for n in ("SM_Kestrel_Body", "SM_Kestrel_MainRotor", "SM_Kestrel_TailFan"):
        ui = unreal.FbxImportUI()
        for k, v in dict(import_mesh=True, import_materials=False, import_textures=False).items():
            ui.set_editor_property(k, v)
        ui.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
        ui.static_mesh_import_data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        t = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.join(SRC, n + ".fbx"), destination_path=DIR, destination_name=n, automated=True, replace_existing=True, save=False, options=ui).items():
            t.set_editor_property(k, v)
        AT.import_asset_tasks([t])
        sm = meshes[n] = unreal.load_asset(DIR + "/" + n)
        for i, s in enumerate(sm.static_materials):
            key = str(s.material_slot_name).split("_")[0]
            if key in mis:
                sm.set_material(i, mis[key])
        EAL.save_loaded_asset(sm)
        b = sm.get_bounds(); print(n, "slots", [str(s.material_slot_name) for s in sm.static_materials], "size", b.box_extent, "at", b.origin)
    p = "/Game/Aegis/Data/Story/DA_RotorWash"
    if EAL.does_asset_exist(p):
        da = unreal.load_asset(p)
    else:
        f = unreal.DataAssetFactory(); f.set_editor_property("data_asset_class", unreal.AegisRotorWashData)
        da = AT.create_asset("DA_RotorWash", "/Game/Aegis/Data/Story", unreal.AegisRotorWashData, f)
    da.set_editor_property("body_mesh", meshes["SM_Kestrel_Body"]); da.set_editor_property("main_rotor_mesh", meshes["SM_Kestrel_MainRotor"]); da.set_editor_property("tail_fan_mesh", meshes["SM_Kestrel_TailFan"])
    da.set_editor_property("wash_mesh", unreal.load_asset("/Game/Aegis/Environment/Shared/Particles/SM_Downwash"))
    da.set_editor_property("wash_materials", [unreal.load_asset(AIR + "/MI_Rotor_Spray"), unreal.load_asset(AIR + "/MI_Rotor_Scraps")])
    EAL.save_loaded_asset(da)
    print("KESTREL done")


run()
