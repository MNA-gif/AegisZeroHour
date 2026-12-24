# GDD §7.1 message at the end of Chapter 1 (Nebil 24.12.2026): key sounds while it is typed, confirmation when it is sent.
# Imports Tools/Content/Audio/Message (make_message_sfx.py) and fills DA_HelipadScene_Ch1. Run in the editor (PIE stopped). Re-runnable.
import os
import unreal

EAL, SCS = unreal.EditorAssetLibrary, unreal.SoundCueService
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Audio/Message/"
DIR, CUE, SC = "/Game/Aegis/Audio/SFX/Message", "/Game/Aegis/Audio/SFX/Message/SFX_Msg_Key", "/Game/Aegis/Audio/Mix/SC_UI"
TYPE_VOLUME, SENT_VOLUME = 0.9, 0.6                       # just above the menu sounds; the INTERFACE slider scales both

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
    keys = [n for n in names if "_Key_" in n]
    SCS.create_sound_cue(CUE, "")
    SCS.add_random_node(CUE, -400, 0)
    for i, n in enumerate(keys):
        SCS.add_wave_player_node(CUE, DIR + "/" + n, -700, i * 120)
    cls = [str(x.get_editor_property("node_class")) for x in SCS.list_nodes(CUE)]
    r = next(i for i, c in enumerate(cls) if "Random" in c)
    ok = all([SCS.connect_nodes(CUE, r, p, i) for i, p in enumerate([i for i, c in enumerate(cls) if "WavePlayer" in c])])
    print("CREATED:", CUE, len(keys), "keys, wired", ok and SCS.set_root_node(CUE, r))
SCS.set_sound_class(CUE, SC)
unreal.load_asset(CUE).set_editor_property("volume_multiplier", 1.0)
EAL.save_loaded_asset(unreal.load_asset(CUE))

da = unreal.load_asset("/Game/Aegis/Data/Story/DA_HelipadScene_Ch1")
for k, v in (("type_sound", unreal.load_asset(CUE)), ("type_volume", TYPE_VOLUME), ("sent_sound", unreal.load_asset(DIR + "/SFX_Msg_Sent")), ("sent_volume", SENT_VOLUME)):
    da.set_editor_property(k, v)
EAL.save_loaded_asset(da)
print("MODIFIED:", da.get_path_name(), len(names), "sounds")
