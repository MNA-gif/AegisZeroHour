# GDD §21.11 · imports the facility kit of Chapter 2 (SM_FW_*, Tools/Content/Models/Arctic/build_facility.py) with its material instances MI_FW_* of
# M_CampKit (made by setup_arctic_kit.py). Run on the test map, PIE stopped; safe to run again. builtins.fw_range = (first, last) splits the import (30 s limit).
import builtins, glob, os, unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
FWD = "/Game/Aegis/Environment/Arctic/Facility"; FWSRC = ROOT + "Tools/Content/Models/Arctic/"
# colour, metallic, roughness, wear, frost on what looks up, glow
FWK = {"Paint": ((0.115, 0.145, 0.170), 0.2, 0.5, 0.55, 0.40, 0), "White": ((0.50, 0.545, 0.575), 0.05, 0.42, 0.35, 0.30, 0), "Dark": ((0.016, 0.018, 0.021), 0.1, 0.6, 0.3, 0.30, 0), "Metal": ((0.26, 0.275, 0.295), 0.85, 0.40, 0.6, 0.40, 0),
       "Glass": ((0.008, 0.018, 0.024), 0.0, 0.08, 0.0, 0.10, 0), "Trim": ((0.56, 0.15, 0.018), 0.1, 0.5, 0.6, 0.35, 0), "Cloth": ((0.21, 0.065, 0.022), 0.0, 0.9, 0.3, 0.25, 0), "Glow": ((1.0, 0.34, 0.07), 0.0, 0.4, 0.0, 0.0, 7.0),
       "Cold": ((0.16, 0.72, 1.0), 0.0, 0.4, 0.0, 0.0, 4.0), "Ice": ((0.42, 0.62, 0.74), 0.0, 0.12, 0.0, 0.55, 0)}
_kit = unreal.load_asset("/Game/Aegis/Environment/Arctic/Glacier/M_CampKit"); assert _kit
_m = {n: inst(FWD, "MI_FW_" + n, _kit, dict(Metallic=a, Roughness=b, Wear=c_, Cover=d, Glow=e_), dict(Color=c0)) for n, (c0, a, b, c_, d, e_) in FWK.items()}
_f = sorted(os.path.basename(p)[:-4] for p in glob.glob(FWSRC + "SM_FW_*.fbx")); _r = getattr(builtins, "fw_range", (0, 99))
for _n in _f[_r[0]:_r[1]]: mesh(FWD, _n, FWSRC + _n + ".fbx", _m, nanite=False, collision="complex")
print("FACILITY KIT", _r, len(_f))
