# GDD §4.12 stash (Nebil 22.12.2026): imports SFX_Stash_Open.wav (make_stash_sfx.py), gives it a short range and puts it in
# DA_EconomyTuning. Run in the editor (PIE stopped). Re-runnable.
import unreal

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
WAVE, ATT = "/Game/Aegis/Audio/SFX/SFX_Stash_Open", "/Game/Aegis/Audio/Mix/ATT_Stash"

t = unreal.AssetImportTask()
t.filename, t.destination_path, t.destination_name = ROOT + "Tools/Content/Audio/SFX_Stash_Open.wav", WAVE.rsplit("/", 1)[0], "SFX_Stash_Open"
t.replace_existing, t.automated, t.save = True, True, False
AT.import_asset_tasks([t])

att = EAL.load_asset(ATT) if EAL.does_asset_exist(ATT) else AT.create_asset("ATT_Stash", ATT.rsplit("/", 1)[0], unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
s = att.get_editor_property("attenuation")
s.set_editor_property("attenuation_shape_extents", unreal.Vector(300, 0, 0))     # full volume within 3 m
s.set_editor_property("falloff_distance", 1500.0)                                  # gone at 18 m
att.set_editor_property("attenuation", s)
EAL.save_loaded_asset(att)

w = EAL.load_asset(WAVE)
w.set_editor_property("sound_class_object", EAL.load_asset("/Game/Aegis/Audio/SFX/SFX_Helicopter_Rotor_Loop").get_editor_property("sound_class_object"))
w.set_editor_property("attenuation_settings", att)
EAL.save_loaded_asset(w)
da = EAL.load_asset("/Game/Aegis/Data/DA_EconomyTuning")
da.set_editor_property("stash_open_sound", w)
EAL.save_loaded_asset(da)
print("MODIFIED:", WAVE, "%.2f s" % w.get_editor_property("duration"), w.get_editor_property("sound_class_object").get_name(), "->", da.get_name(), "volume", da.get_editor_property("stash_open_volume"))
