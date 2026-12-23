# GDD §21.12 loading screen: pictures of the chapters -> /Game/Aegis/UI/Loading/T_Loading_*.
# The pictures are taken in the game itself (scene capture 2560x1440 in play, Kaelen's body placed in front of the lens);
# Tools/Content/UI/Loading/*.jpg are the graded results. Never run while PIE runs.
import unreal, os
SRC = os.path.join(unreal.SystemLibrary.get_project_directory(), "Tools/Content/UI/Loading/"); DST = "/Game/Aegis/UI/Loading"
tasks = []
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".jpg"): continue
    t = unreal.AssetImportTask(); t.filename = SRC + f; t.destination_path = DST; t.destination_name = "T_Loading_" + f[:-4]
    t.automated = True; t.replace_existing = True; t.save = False; tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks:
    a = unreal.load_asset(DST + "/" + t.destination_name)
    a.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    a.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
    a.set_editor_property("never_stream", True)
    print("CREATED:", a.get_path_name(), unreal.EditorAssetLibrary.save_loaded_asset(a, False), a.blueprint_get_size_x())
