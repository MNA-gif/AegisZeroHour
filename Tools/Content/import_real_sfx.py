"""GDD §10 Sound - reimports the WAVs of make_real_sfx.py over the existing SoundWaves (run in the editor, PIE stopped).

Sound class, volume, concurrency, attenuation and looping of every asset are kept; asset paths do not change.
"""
import os
import unreal

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Audio"
DEST = {"": "SFX", "UI": "UI", "Footsteps": "Footsteps", "Music": "Music", "Ambience": "Ambience"}


def read(path):
    """Settings as plain values (no object references)."""
    w = unreal.load_asset(path)
    c = w.get_editor_property("sound_class_object")
    return {"class": c.get_path_name(), "volume": w.get_editor_property("volume"), "looping": w.get_editor_property("looping")}


def run(only=()):
    done = 0
    for folder, dest in DEST.items():
        d = os.path.join(SRC, folder)
        for f in sorted(os.listdir(d)):
            path = "/Game/Aegis/Audio/%s/%s" % (dest, f[:-4])
            if not f.endswith(".wav") or (only and not any(o in f for o in only)) or not unreal.EditorAssetLibrary.does_asset_exist(path):
                continue
            kept = read(path)
            unreal.SystemLibrary.collect_garbage()   # no Python reference may stay on the wave while it is replaced
            t = unreal.AssetImportTask()
            t.filename, t.destination_path, t.destination_name = os.path.join(d, f), path.rsplit("/", 1)[0], f[:-4]
            t.replace_existing, t.automated, t.save = True, True, False
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
            del t
            w = unreal.load_asset(path)
            w.set_editor_property("sound_class_object", unreal.load_asset(kept["class"]))
            w.set_editor_property("volume", kept["volume"])
            w.set_editor_property("looping", kept["looping"])
            unreal.EditorAssetLibrary.save_loaded_asset(w)
            print("IMPORTED %s %.2f s loop=%s class=%s" % (path, w.get_editor_property("duration"), kept["looping"], kept["class"].split(".")[-1]))
            del w
            done += 1
    print("total", done)


if __name__ == "__main__":   # exec(..., {"__name__": "x"}) then run(("SFX_Glory_Rip",)) imports only those
    run()
