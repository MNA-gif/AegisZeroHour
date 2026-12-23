# Imports the Chapter 4 music and ambience of make_ch4_audio.ps1 (re-runnable; an existing asset is re-imported in place).
import unreal
EAL, L = unreal.EditorAssetLibrary, unreal.load_asset
_r = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Audio/"
import builtins
for folder, name, cls, loop in (q for q in (("Music", "MUS_Ch4_Explore", "SC_Music", True), ("Music", "MUS_Ch4_Combat", "SC_Music", True), ("Music", "MUS_Ch4_Tension", "SC_Music", False), ("Music", "MUS_Ch4_Finale", "SC_Music", False), ("Music", "MUS_Ch4_Ascension", "SC_Music", False), ("SFX/Ch4", "SFX_Garden_Birds_Loop", "SC_World", True), ("SFX/Ch4", "SFX_Fountain_Loop", "SC_World", True), ("Ambience", "AMB_Ch4_Platform", "SC_World", True)) if q[1] in getattr(builtins, "ch4_audio", q[1])):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=_r + folder.replace("SFX/", "") + "/" + name + ".wav", destination_path="/Game/Aegis/Audio/" + folder, destination_name=name, automated=True, replace_existing=True, save=True).items(): t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); w = L("/Game/Aegis/Audio/%s/%s" % (folder, name))
    w.set_editor_property("sound_class_object", L("/Game/Aegis/Audio/Mix/" + cls)); w.set_editor_property("looping", loop); EAL.save_loaded_asset(w); print("IMPORTED", name, round(w.get_editor_property("duration"), 1))
