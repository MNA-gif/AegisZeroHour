# Chapter 4 "Neon Abattoir" · builds /Game/Aegis/Levels/L_Ch4_NeonAbattoir/L_Ch4_NeonAbattoir. Chapter 5 of the GDD (§7.5) is folded into it:
# Helios' headquarters stands on top of the ocean platform (Nebil 22.12.2026, docs/levels/Ch4_NeonAbattoir.md).
#   Z1 platform  x -8700..2000 | Z2 laboratory 2000..12400 | Z3 theatre, lift hall 12400..18900 | lift 120 m up
#   Z4 garden 18940..22400 | Z5 gallery, rotunda 22400..32200 | Z6 stairs, throne room, terrace 32200..43600
# Parts (each under 30 s, run one per call): builtins.ch4_part = "low" | "high" | "world" | "play" | "scenes". Safe to run again.
# Afterwards: RebuildNavigation, place_map_edges.py, bake_rain_height.py.
import builtins, unreal
_T = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Env/"
_G = {}
for _f in ("ch4_lib.py", "build_ch4_%s.py" % builtins.ch4_part): exec(compile(open(_T + _f, encoding="utf-8").read(), _f, "exec"), _G)
