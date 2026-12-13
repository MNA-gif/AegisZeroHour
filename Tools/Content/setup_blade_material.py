# Not in GDD (Karahan 13.12.2026) · wrist blade look (GDD §4.5 glory kills use it). The plain chrome instance read as a
# flat white bar against the sky. M_WristBlade: dark polished steel with brushed streaks along the blade (local X), a
# brighter honed edge band at the top / bottom edge (local Z) and a faint cyan rim (Fresnel) that matches Kaelen's tech glow.
# Run in the editor (PIE stopped):  exec(open(r"<project>/Tools/Content/setup_blade_material.py", encoding="utf-8").read())

import unreal

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/Aegis/Materials/Props"
NAME = "M_WristBlade"


def node(m, cls, x, y):
    return MEL.create_material_expression(m, cls, x, y)


def sparam(m, name, val, x, y):
    n = node(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", val)
    return n


def vparam(m, name, val, x, y):
    n = node(m, unreal.MaterialExpressionVectorParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", unreal.LinearColor(val[0], val[1], val[2], 1.0))
    return n


def custom(m, x, y, code, inputs, out=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
    c = node(m, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", code)
    c.set_editor_property("output_type", out)
    ins = []
    for name, _ in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", name)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    for name, src in inputs:
        MEL.connect_material_expressions(src, "", c, name)
    return c


path = DIR + "/" + NAME
m = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
if m is None:
    m = AT.create_asset(NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    print("CREATED:", path)
MEL.delete_all_material_expressions(m)

lp = node(m, unreal.MaterialExpressionLocalPosition, -1300, 0)
steel = vparam(m, "Steel", (0.30, 0.30, 0.31), -1300, -250)
edge = vparam(m, "EdgeSteel", (0.85, 0.87, 0.9), -1300, -120)
rim = vparam(m, "RimColor", (0.15, 0.75, 1.0), -1300, 300)
rim_k = sparam(m, "RimGlow", 4.0, -1300, 420)
# Brushed streaks: thin lines along X (hash of the Z position, stretched along the blade).
streak = custom(m, -1000, 0,
                "float l = frac(sin(floor(P.z * 9.0 + floor(P.x * 0.08) * 0.37) * 91.7) * 43758.5);"
                "float l2 = frac(sin(floor(P.z * 23.0) * 12.9) * 4375.5);"
                "return 0.35 + 0.45 * l + 0.2 * l2;",
                [("P", lp)], unreal.CustomMaterialOutputType.CMOT_FLOAT1)
# Honed edge: the outer 0.4 cm at the top and bottom of the blade (blade is 4 cm tall, centred on Z 0).
band = custom(m, -1000, 150, "return smoothstep(1.25, 1.6, abs(P.z));", [("P", lp)], unreal.CustomMaterialOutputType.CMOT_FLOAT1)
base = custom(m, -650, -200, "return lerp(S * B, E, H);", [("S", steel), ("B", streak), ("E", edge), ("H", band)])
rough = custom(m, -650, 50, "return lerp(0.22 + 0.25 * (1.0 - B), 0.08, H);", [("B", streak), ("H", band)],
               unreal.CustomMaterialOutputType.CMOT_FLOAT1)
fres = node(m, unreal.MaterialExpressionFresnel, -1000, 300)
fres.set_editor_property("exponent", 4.0)
emis = custom(m, -650, 300, "return C * K * (F * 0.25 + H * 1.0);", [("C", rim), ("K", rim_k), ("F", fres), ("H", band)])
MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
met = sparam(m, "Metallic", 1.0, -650, 450)
MEL.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)
MEL.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
m.set_editor_property("used_with_skeletal_mesh", True)
MEL.recompile_material(m)
stats = MEL.get_statistics(m)
print("M_WristBlade pixel instructions:", stats.num_pixel_shader_instructions)
EAL.save_loaded_asset(m, False)

# The blade mesh (and the combined SM_WristBlade) use it in the M_Blade slot.
for mesh_path in ("/Game/Aegis/Meshes/Props/SM_WristBlade_Blade", "/Game/Aegis/Meshes/Props/SM_WristBlade"):
    sm = unreal.load_asset(mesh_path)
    mats = sm.static_materials
    for i, s in enumerate(mats):
        if str(s.material_slot_name) == "M_Blade":
            sm.set_material(i, m)
            print("MODIFIED:", mesh_path, "slot", i)
    EAL.save_loaded_asset(sm, False)
