"""Builds the ocean lab kit in the editor (Geometry Script). builtins.ocean_parts = ("low" | "high", [part names]) or all of one half
(more than 30 s: ask for parts). Meshes: /Game/Aegis/Environment/Ocean/SM_Ocean_*."""
import builtins, time, unreal
_R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/"
_G = {}
_half, _names = builtins.ocean_parts
for _f in ("mat_lib.py", "Models/Ocean/geo_lib.py", "Models/Ocean/build_ocean_%s.py" % _half): exec(compile(open(_R + _f, encoding="utf-8").read(), _f, "exec"), _G)
_D = "/Game/Aegis/Environment/Ocean"
_M = {p.split("MI_Ocean_")[-1].split(".")[0]: unreal.load_asset(p) for p in unreal.EditorAssetLibrary.list_assets(_D) if "MI_Ocean_" in p}
_M.update(Sky=unreal.load_asset(_D + "/M_DawnSky"), Cloud=unreal.load_asset(_D + "/M_CloudSea"))
for _n in _names or list(_G["PARTS"]):
    _t = time.time(); _r = _G["PARTS"][_n]()
    for _k in _r if isinstance(_r, list) else [_r]: _k.done(_D, _M)
    print("PART %s %.1f s" % (_n, time.time() - _t))
