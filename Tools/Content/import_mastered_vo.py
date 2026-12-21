import unreal, os, glob
# GDD §18.10 · imports the mastered voice lines (Tools/Content/master_vo.py) over /Game/Aegis/Audio/VO/<Speaker>/VO_*.
# Set VO_DIR to the folder with the WAVs first; PIE stopped. The voice table keeps its references.
eal = unreal.EditorAssetLibrary
tasks, keep = [], {}
for f in sorted(glob.glob(os.path.join(VO_DIR, "VO_*.wav"))):
    name = os.path.splitext(os.path.basename(f))[0]
    dest = "/Game/Aegis/Audio/VO/" + name.split("_")[1]
    path = dest + "/" + name
    if not eal.does_asset_exist(path):
        print("MISSING asset, skipped:", path)
        continue
    old = unreal.load_asset(path)
    sc = old.get_editor_property("sound_class_object")
    keep[path] = (sc.get_path_name() if sc else None, old.get_editor_property("volume"))
    old = sc = None
    t = unreal.AssetImportTask()
    for k, v in {"filename": f, "destination_path": dest, "destination_name": name, "automated": True, "replace_existing": True, "save": False}.items():
        t.set_editor_property(k, v)
    tasks.append(t)
unreal.SystemLibrary.collect_garbage()
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
n = 0
for path, (sc, vol) in keep.items():
    s = unreal.load_asset(path)
    if sc:
        s.set_editor_property("sound_class_object", unreal.load_asset(sc))
    s.set_editor_property("volume", vol)
    n += bool(eal.save_loaded_asset(s))
print("MODIFIED: voice lines", n, "classes", {v[0] for v in keep.values()}, "volumes", {round(v[1], 2) for v in keep.values()})
