"""GDD §5 armor - M_WeakPoint: the soft ember where an armor plate broke off (it was a bare glowing ball before). Additive, unlit. Run on the test map."""
import unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
g = Mat("/Game/Aegis/Materials", "M_WeakPoint", blend=unreal.BlendMode.BLEND_ADDITIVE, shading=unreal.MaterialShadingModel.MSM_UNLIT)
c = g.code("""float f = saturate(dot(normalize(Nrm), normalize(Cam)));
float beat = 0.72 + 0.28 * sin(T * 7.0) * sin(T * 2.3 + 1.0);
float veins = 0.6 + 0.4 * sin(L.x * 0.55 + 2.0 * sin(L.y * 0.37 + T * 1.7)) * sin(L.z * 0.61 - T * 2.1);
return Color.rgb * Glow * beat * (pow(f, 7.0) * 0.16 + pow(f, 2.5) * 0.03 * veins);""", F3,
           dict(Nrm=g.node(unreal.MaterialExpressionVertexNormalWS), Cam=g.node(unreal.MaterialExpressionCameraVectorWS), T=g.node(unreal.MaterialExpressionTime), L=g.node(unreal.MaterialExpressionLocalPosition),
                Color=g.vector("Color", (1.0, 0.42, 0.06, 1)), Glow=g.scalar("Glow", 8.0)))
g.out(c, P.MP_EMISSIVE_COLOR); g.done()
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for a in reg.get_assets_by_path("/Game/Aegis/Characters", recursive=True):
    if str(a.asset_class_path.asset_name) == "AegisEnemyData":
        d = a.get_asset()
        if d.get_editor_property("weak_point_glow") > 8.0:
            d.set_editor_property("weak_point_glow", 8.0); print("GLOW", d.get_name(), EAL.save_loaded_asset(d))
