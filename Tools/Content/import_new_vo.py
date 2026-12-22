# Imports NEW voice lines (VO_DIR = folder with the WAVs of master_vo_py.py) as /Game/Aegis/Audio/VO/<Folder>/VO_*, sound class SC_Voice.
# PIE stopped. Then make_radio_fx.py and make_voice_table.py. Lines that exist already: import_mastered_vo.py.
import unreal, os, glob
eal = unreal.EditorAssetLibrary; new, tasks = [], []
for f in sorted(glob.glob(os.path.join(VO_DIR, "VO_*.wav"))):
    n = os.path.splitext(os.path.basename(f))[0]; d = "/Game/Aegis/Audio/VO/" + n.split("_")[1]
    if eal.does_asset_exist(d + "/" + n): continue
    t = unreal.AssetImportTask()
    for k, v in {"filename": f, "destination_path": d, "destination_name": n, "automated": True, "replace_existing": False, "save": False}.items(): t.set_editor_property(k, v)
    tasks.append(t); new.append(d + "/" + n)
    if len(new) >= 40: break                 # one call must stay under the 30 s limit of the editor connection: run again until 0
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
sc = unreal.load_asset("/Game/Aegis/Audio/Mix/SC_Voice"); ok = 0
for p in new:
    s = unreal.load_asset(p); s.set_editor_property("sound_class_object", sc); ok += bool(eal.save_loaded_asset(s))
print("CREATED: voice lines", ok, "of", len(new), new[:1], new[-1:])
