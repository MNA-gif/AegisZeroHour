"""GDD §10 Sound and music - imports the WAVs of make_music_ui.py (re-runnable).

Creates the sound classes SC_Music, SC_UI and SC_Voice in /Game/Aegis/Audio/Mix (the volume sliders use them), then imports
  Tools/Content/Audio/Music/*.wav    -> /Game/Aegis/Audio/Music     (SC_Music, looping except the stinger)
  Tools/Content/Audio/Ambience/*.wav -> /Game/Aegis/Audio/Ambience  (SC_World, looping)
  Tools/Content/Audio/UI/*.wav       -> /Game/Aegis/Audio/UI        (SC_UI)
  Tools/Content/Audio/Footsteps/*.wav -> /Game/Aegis/Audio/Footsteps (SC_World, surface layers)
Run in the editor (execute_python_code / Tools > Execute Python Script), with PIE stopped.
"""
import os
import unreal

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(PROJECT, "Tools", "Content", "Audio")
MIX = "/Game/Aegis/Audio/Mix"
tools = unreal.AssetToolsHelpers.get_asset_tools()


def sound_class(name):
    path = "%s/%s" % (MIX, name)
    sc = unreal.load_asset(path)
    if sc:
        return sc
    sc = tools.create_asset(name, MIX, unreal.SoundClass, unreal.SoundClassFactory())
    print("CREATED:", path)
    unreal.EditorAssetLibrary.save_loaded_asset(sc)
    return sc


classes = {"Music": sound_class("SC_Music"), "UI": sound_class("SC_UI"), "Voice": sound_class("SC_Voice"),
           "Ambience": unreal.load_asset(MIX + "/SC_World"), "Footsteps": unreal.load_asset(MIX + "/SC_World")}
dest = {"Music": "/Game/Aegis/Audio/Music", "Ambience": "/Game/Aegis/Audio/Ambience", "UI": "/Game/Aegis/Audio/UI", "Footsteps": "/Game/Aegis/Audio/Footsteps"}

tasks = []
for folder in ("Music", "Ambience", "UI", "Footsteps"):
    d = os.path.join(SRC, folder)
    if not os.path.isdir(d):
        continue
    for f in sorted(os.listdir(d)):
        if not f.endswith(".wav"):
            continue
        t = unreal.AssetImportTask()
        t.filename = os.path.join(d, f)
        t.destination_path = dest[folder]
        t.destination_name = f[:-4]
        t.replace_existing = True
        t.automated = True
        t.save = False
        tasks.append((folder, t))

tools.import_asset_tasks([t for _, t in tasks])

for folder, t in tasks:
    path = "%s/%s" % (dest[folder], t.destination_name)
    w = unreal.load_asset(path)
    if not w:
        print("FAILED:", path)
        continue
    w.set_editor_property("sound_class_object", classes[folder])
    w.set_editor_property("looping", folder in ("Music", "Ambience") and "Stinger" not in t.destination_name)
    unreal.EditorAssetLibrary.save_loaded_asset(w)
    print("IMPORTED:", path, round(w.get_editor_property("duration"), 2), "s loop" if w.get_editor_property("looping") else "s")
