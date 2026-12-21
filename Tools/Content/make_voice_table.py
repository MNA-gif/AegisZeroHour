# Builds /Game/Aegis/Audio/VO/DA_VoiceTable from Tools/Content/vo_lines.json (line text -> VO_<Speaker>_<n>).
# Run in the editor: exec(open(R + "Tools/Content/make_voice_table.py", encoding="utf-8").read())
import unreal, json, os

R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
lines = json.load(open(os.path.join(R, "Tools/Content/vo_lines.json"), encoding="utf-8"))
path = "/Game/Aegis/Audio/VO/DA_VoiceTable"
if unreal.EditorAssetLibrary.does_asset_exist(path):
    da = unreal.load_asset(path)
else:
    f = unreal.DataAssetFactory()
    f.set_editor_property("data_asset_class", unreal.AegisVoiceTable)
    da = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_VoiceTable", "/Game/Aegis/Audio/VO", unreal.AegisVoiceTable, f)
    print("CREATED:", path)
table, missing = {}, []
for l in lines:
    spk = l["asset"].split("_")[1]
    w = unreal.load_asset("/Game/Aegis/Audio/VO/%s/%s" % (spk, l["asset"]))
    if w: table[l["text"].strip()] = w
    else: missing.append(l["asset"])
da.set_editor_property("lines", table)
unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
print("MODIFIED:", path, "lines", len(table), "missing", missing)
