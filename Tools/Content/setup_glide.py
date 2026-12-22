"""GDD §4.2 Movement (addition, Emrecan 22.12.2026) - jet glide sound and effects on DA_FeelTuning (re-runnable, PIE stopped)."""
import os
import unreal

WAV = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Audio/Footsteps/SFX_Jet_Glide_Loop.wav"
DEST = "/Game/Aegis/Audio/SFX"

t = unreal.AssetImportTask()
t.filename, t.destination_path, t.destination_name = WAV, DEST, "SFX_Jet_Glide_Loop"
t.replace_existing, t.automated, t.save = True, True, False
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
del t
loop = unreal.load_asset(DEST + "/SFX_Jet_Glide_Loop")
loop.set_editor_property("looping", True)
loop.set_editor_property("sound_class_object", unreal.load_asset("/Game/Aegis/Audio/Mix/SC_Player"))
unreal.EditorAssetLibrary.save_loaded_asset(loop)

feel = unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning")
feel.set_editor_property("glide_loop_sound", loop)
feel.set_editor_property("glide_start_sound", unreal.load_asset("/Game/Audio/Sounds/SFX/Lyra_JumpPad_Whoosh_02"))
feel.set_editor_property("glide_fx", unreal.load_asset("/Game/Effects/Particles/Environmental/NS_CharacterDash"))
unreal.EditorAssetLibrary.save_loaded_asset(feel)
print("MODIFIED: DA_FeelTuning glide", feel.get_editor_property("glide_loop_sound"), feel.get_editor_property("glide_start_sound"), feel.get_editor_property("glide_fx"))
