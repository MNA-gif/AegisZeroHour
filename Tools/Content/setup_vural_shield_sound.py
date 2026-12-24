# Vural throws Emre (DA_Scene_Ch4_Vural): the shield, grab, throw and landing sounds (make_vural_shield_sfx.py) replace the old mixes. Run in the editor (PIE stopped). Re-runnable.
import glob, os
import unreal

EAL = unreal.EditorAssetLibrary
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Audio/Ch4/"
DIR = "/Game/Aegis/Audio/SFX/Ch4"
# time: (new sound, volume); every other sound at that time goes. The same list is in Tools/Env/build_ch4_scenes.py.
BEATS = {20.55: ("SFX_Vural_Shield_Up", 1.0), 21.35: ("SFX_Vural_Shield_Burst", 1.1), 22.3: ("SFX_Vural_Grab", 1.0), 26.85: ("SFX_Vural_Throw", 1.0), 27.45: ("SFX_Vural_Land", 1.1),
         22.4: ("VO_Emre_Choke_01", 1.0), 25.95: ("VO_Emre_Choke_02", 1.0)}         # Emre, choked (make_emre_choke.py)

tasks = []
for f in sorted(glob.glob(SRC + "SFX_Vural_*.wav") + glob.glob(SRC + "VO_Emre_Choke_*.wav")):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = f, DIR, os.path.basename(f)[:-4]
    t.replace_existing, t.automated, t.save = True, True, False
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks:
    w = unreal.load_asset(DIR + "/" + t.destination_name)
    w.set_editor_property("sound_class_object", unreal.load_asset("/Game/Aegis/Audio/VO/Emre/VO_Emre_94").get_editor_property("sound_class_object") if "VO_" in t.destination_name else unreal.load_asset("/Game/Audio/Classes/SFX"))
    EAL.save_loaded_asset(w)

d = unreal.load_asset("/Game/Aegis/Data/Story/DA_Scene_Ch4_Vural")
old = list(d.get_editor_property("beats"))
gone = lambda b: b.get_editor_property("type") == unreal.AegisSceneEvent.SOUND and any(abs(b.get_editor_property("at") - t) < 0.08 for t in (20.6, *BEATS))
beats = [b for b in old if not gone(b)]
for at, (n, vol) in BEATS.items():
    b = unreal.AegisSceneBeat()
    for k, v in (("at", at), ("type", unreal.AegisSceneEvent.SOUND), ("sound", unreal.load_asset(DIR + "/" + n)), ("value", vol), ("seconds", 1.0)):
        b.set_editor_property(k, v)
    beats.append(b)
beats.sort(key=lambda b: b.get_editor_property("at"))
d.set_editor_property("beats", beats)
print("MODIFIED:", d.get_name(), EAL.save_loaded_asset(d), len(old), "->", len(beats), [b.get_editor_property("sound").get_name() for b in old if gone(b)])
