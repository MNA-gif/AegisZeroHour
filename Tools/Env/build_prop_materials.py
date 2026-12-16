# GDD §7.1 Chapter 1 look · M_PortProp (PBR prop + wetness), M_PortDecal (chipped paint: lines, hazard stripes) and one instance per Poly Haven prop.
# Run in the editor after Tools/Content/import_polyhaven.py. Re-running rebuilds in place.
import unreal

L = unreal.MaterialEditingLibrary
MAT = "/Game/Aegis/Environment/Port/Materials/"
PH = "/Game/Aegis/Environment/Port/PolyHaven/"
MPC = "/Game/Aegis/Environment/Weather/MPC_Weather"
M = unreal.MaterialProperty
WORLD = unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS


def make(name, cls, factory, folder=MAT):
    p = folder + name
    return unreal.load_asset(p) if unreal.EditorAssetLibrary.does_asset_exist(p) else \
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder.rstrip("/"), cls, factory)


def ex(m, cls, x, y, **kw):
    e = L.create_material_expression(m, cls, x, y)
    for k, v in kw.items():
        e.set_editor_property(k, v)
    return e


def custom(m, code, inputs, outs, otype, x, y):
    e = ex(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=otype)
    ins, ol = [], []
    for n in inputs:
        i = unreal.CustomInput(); i.set_editor_property("input_name", n); ins.append(i)
    e.set_editor_property("inputs", ins)
    for n, t in outs:
        o = unreal.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", t); ol.append(o)
    e.set_editor_property("additional_outputs", ol)
    for n, (src, pin) in inputs.items():
        assert L.connect_material_expressions(src, pin, e, n), n
    return e


def prop_master():
    m = make("M_PortProp", unreal.Material, unreal.MaterialFactoryNew())
    L.delete_all_material_expressions(m)
    S, T = unreal.MaterialSamplerType, unreal.CustomMaterialOutputType
    d = PH + "barrel_03/T_barrel_03_"

    def samp(p, t, st, y):
        return ex(m, unreal.MaterialExpressionTextureSampleParameter2D, -900, y, parameter_name=p, texture=unreal.load_asset(d + t), sampler_type=st, sampler_source=WORLD)
    sc = lambda n, v, y: (ex(m, unreal.MaterialExpressionScalarParameter, -900, y, parameter_name=n, default_value=v), "")
    wet = ex(m, unreal.MaterialExpressionCollectionParameter, -900, 900, collection=unreal.load_asset(MPC))
    wet.set_editor_property("parameter_name", "Wetness")
    e = custom(m, "float w = Wet * WetResponse; Rough = clamp(R * lerp(1.0, 0.5, w), 0.05, 1.0);\nreturn BC * Tint * lerp(1.0, 0.62, w);",
               {"BC": (samp("BaseColor", "BaseColor", S.SAMPLERTYPE_COLOR, -600), "RGB"), "R": (samp("Roughness", "Roughness", S.SAMPLERTYPE_MASKS, -350), "R"),
                "Tint": (ex(m, unreal.MaterialExpressionVectorParameter, -900, 700, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1)), ""),
                "Wet": (wet, ""), "WetResponse": sc("WetResponse", 1.0, 1000)},
               [("Rough", T.CMOT_FLOAT1)], T.CMOT_FLOAT3, -300, 0)
    L.connect_material_property(e, "return", M.MP_BASE_COLOR)
    L.connect_material_property(e, "Rough", M.MP_ROUGHNESS)
    L.connect_material_property(samp("Normal", "Normal", S.SAMPLERTYPE_NORMAL, -100), "RGB", M.MP_NORMAL)
    met = samp("Metallic", "Metallic", S.SAMPLERTYPE_MASKS, 150)
    mul = ex(m, unreal.MaterialExpressionMultiply, -500, 250)
    L.connect_material_expressions(met, "R", mul, "A")
    L.connect_material_expressions(sc("MetallicMul", 1.0, 400)[0], "", mul, "B")
    L.connect_material_property(mul, "", M.MP_METALLIC)
    L.connect_material_property(samp("AO", "AO", S.SAMPLERTYPE_MASKS, 500), "R", M.MP_AMBIENT_OCCLUSION)
    m.set_editor_property("used_with_nanite", True)
    L.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, False)
    print("BUILT M_PortProp", L.get_statistics(m).num_pixel_shader_instructions)


DECAL = """
struct F { float h(float2 p) { p = frac(p * float2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return frac((p.x + p.y) * p.x); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + float2(1, 1)), f.x), f.y); } } f;
float2 q = P.xy + P.z * float2(0.31, 0.77);
float wear = f.n(q / 60.0) * 0.5 + f.n(q / 17.0) * 0.3 + f.n(q / 4.0) * 0.2;
float2 cm = UV * float2(SizeU, SizeV);
float st = step(0.5, frac((cm.x + cm.y) / max(StripeCm, 1.0)));
Op = smoothstep(Wear - 0.08, Wear + 0.08, wear) * Opacity;
return lerp(Color, lerp(Color, float3(0.012, 0.012, 0.012), st), Hazard);
"""


def decal_master():
    m = make("M_PortDecal", unreal.Material, unreal.MaterialFactoryNew())
    L.delete_all_material_expressions(m)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    T = unreal.CustomMaterialOutputType
    sc = lambda n, v, y: (ex(m, unreal.MaterialExpressionScalarParameter, -900, y, parameter_name=n, default_value=v), "")
    e = custom(m, DECAL, {"P": (ex(m, unreal.MaterialExpressionWorldPosition, -900, -300), ""), "UV": (ex(m, unreal.MaterialExpressionTextureCoordinate, -900, -200), ""),
                          "Color": (ex(m, unreal.MaterialExpressionVectorParameter, -900, -100, parameter_name="Color", default_value=unreal.LinearColor(0.55, 0.33, 0.03, 1)), ""),
                          "SizeU": sc("SizeU", 100.0, 100), "SizeV": sc("SizeV", 100.0, 170), "StripeCm": sc("StripeCm", 60.0, 240), "Hazard": sc("Hazard", 0.0, 310),
                          "Wear": sc("Wear", 0.45, 380), "Opacity": sc("Opacity", 0.85, 450)}, [("Op", T.CMOT_FLOAT1)], T.CMOT_FLOAT3, -300, 0)
    L.connect_material_property(e, "return", M.MP_BASE_COLOR)
    L.connect_material_property(e, "Op", M.MP_OPACITY)
    L.connect_material_property(sc("Roughness", 0.35, 520)[0], "", M.MP_ROUGHNESS)
    L.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m, False)
    print("BUILT M_PortDecal")


def instance(name, parent, tex=None, scalars=None, vectors=None, folder=MAT):
    mi = make(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew(), folder)
    L.set_material_instance_parent(mi, unreal.load_asset(MAT + parent))
    for k, v in (tex or {}).items():
        t = unreal.load_asset(v)
        if t: L.set_material_instance_texture_parameter_value(mi, k, t)
    for k, v in (scalars or {}).items(): L.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vectors or {}).items(): L.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    L.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
    return mi


def instances():
    E = unreal.EditorAssetLibrary
    for n in ("YellowLine", "White", "Hazard"):
        instance("MI_PortDecal_" + n, "M_PortDecal", None, {"Hazard": 1.0 if n == "Hazard" else 0.0, "SizeU": 100, "SizeV": 400 if n == "Hazard" else 100},
                 {"Color": (0.5, 0.5, 0.46, 1) if n == "White" else (0.55, 0.3, 0.02, 1)})
    lamp = instance("MI_PortLampGlass", "M_PortProp", None, {"MetallicMul": 0.0, "WetResponse": 0.0}, {"Tint": (6, 6, 6, 1)})
    for path in E.list_assets(PH, True, False):
        sm = unreal.load_asset(path)
        if not isinstance(sm, unreal.StaticMesh): continue
        folder = path.rsplit("/", 1)[0] + "/"
        n = folder.rstrip("/").rsplit("/", 1)[1]
        mats = []
        for i, s in enumerate(sm.static_materials):
            slot = str(s.material_slot_name)
            g = slot.split("_")[-1] + "_" if "group" in slot else ""
            pre = folder + "T_%s_%s" % (n, g)
            noMetal = not E.does_asset_exist(pre + "Metallic")
            glass = slot.endswith(("_glass", "_bulb"))
            mi = lamp if glass else instance("MI_%s%s" % (n, "_" + g.strip("_") if g else ""), "M_PortProp",
                {"BaseColor": pre + "BaseColor", "Normal": pre + "Normal", "Roughness": pre + "Roughness", "AO": pre + "AO", "Metallic": pre + "Metallic"},
                {"MetallicMul": 0.0 if noMetal else 1.0}, None, folder)
            mats.append(unreal.StaticMaterial(material_interface=mi, material_slot_name=slot))
        sm.set_editor_property("static_materials", mats)
        E.save_loaded_asset(sm, False)
    print("PROP INSTANCES OK")


if __name__ != "aegis_prop_lib":
    prop_master()
    decal_master()
    instances()
