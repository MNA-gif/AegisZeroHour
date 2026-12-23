# GDD §21.12 · Font faces of the interface (Rajdhani, SIL OFL 1.1, ThirdPartyLicenses/Rajdhani_Font.md). AegisUI::HudFont() (AegisUIStyle.cpp) joins them
# into one runtime font. Safe to run again (PIE stopped).
import unreal
_d = "/Game/Aegis/UI/Fonts"; _s = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Fonts/"
for _n in ("Bold", "SemiBold", "Medium"):
    _p = "%s/FF_Rajdhani_%s" % (_d, _n)
    if not unreal.EditorAssetLibrary.does_asset_exist(_p):
        _t = unreal.AssetImportTask()
        for _k, _v in dict(filename=_s + "Rajdhani-%s.ttf" % _n, destination_path=_d, destination_name="FF_Rajdhani_" + _n, automated=True, replace_existing=True, save=False, factory=unreal.FontFileImportFactory()).items(): _t.set_editor_property(_k, _v)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([_t])
    _a = unreal.load_asset(_p); print("FONT", _p, type(_a).__name__); unreal.EditorAssetLibrary.save_loaded_asset(_a, False)
