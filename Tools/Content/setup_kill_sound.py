# Kill confirmation and enemy armor break (Nebil 24.12.2026: "a crackling explosion when the shot kills"). Run in the editor (PIE stopped). Re-runnable.
# Imports Tools/Content/Audio/Kill (make_kill_sfx.py) and sets DA_FeelTuning.
import os
import unreal

EAL, SCS = unreal.EditorAssetLibrary, unreal.SoundCueService
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Audio/Kill/"
DIR = "/Game/Aegis/Audio/SFX/Kill"
CUE, SC = DIR + "/SFX_Kill", "/Game/Aegis/Audio/Mix/SC_Player"

names, tasks = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".wav")), []
for n in names:
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = SRC + n + ".wav", DIR, n
    t.replace_existing, t.automated, t.save = True, True, False
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for n in names:
    w = unreal.load_asset(DIR + "/" + n)
    w.set_editor_property("sound_class_object", unreal.load_asset(SC))
    EAL.save_loaded_asset(w)

if not EAL.does_asset_exist(CUE):
    SCS.create_sound_cue(CUE, "")
    SCS.add_random_node(CUE, -400, 0)
    for i, n in enumerate(names):
        SCS.add_wave_player_node(CUE, DIR + "/" + n, -700, i * 120)
    cls = [str(x.get_editor_property("node_class")) for x in SCS.list_nodes(CUE)]
    r = next(i for i, c in enumerate(cls) if "Random" in c)
    ok = all([SCS.connect_nodes(CUE, r, p, i) for i, p in enumerate([i for i, c in enumerate(cls) if "WavePlayer" in c])])
    print("CREATED:", CUE, len(names), "sounds, wired", ok and SCS.set_root_node(CUE, r))
SCS.set_sound_class(CUE, SC)
unreal.load_asset(CUE).set_editor_property("volume_multiplier", 1.0)     # the default of a new cue is 0.75
EAL.save_loaded_asset(unreal.load_asset(CUE))

# One shotgun hit breaks up to four plates in the same frame: one sound at a time, not four on top of each other.
PLATE = DIR + "/SFX_PlateBreak"
if not EAL.does_asset_exist(PLATE):
    SCS.create_sound_cue(PLATE, "/Game/Aegis/Audio/SFX/SFX_Break_Metal")
SCS.set_sound_class(PLATE, SC)
plate, con = unreal.load_asset(PLATE), unreal.SoundConcurrencySettings()
con.set_editor_property("max_count", 1)
con.set_editor_property("limit_to_owner", False)
con.set_editor_property("resolution_rule", unreal.MaxConcurrentResolutionRule.STOP_OLDEST)
plate.set_editor_property("override_concurrency", True)
plate.set_editor_property("concurrency_overrides", con)
plate.set_editor_property("volume_multiplier", 0.7)
print("PLATE", EAL.save_loaded_asset(plate), [str(x.get_editor_property("node_class")) for x in SCS.list_nodes(PLATE)])

da = unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning")
da.set_editor_property("kill_sound", unreal.load_asset(CUE))
da.set_editor_property("plate_break_sound", plate)
print("MODIFIED:", da.get_name(), EAL.save_loaded_asset(da))
