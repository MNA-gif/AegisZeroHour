# GDD §19.5 · suite "edges" on Chapter 2 (suite "edges2"). Results: Saved/Tests/edges2_results.txt
import os
import unreal

_p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Tests", "test_edges.py")
exec(open(_p, encoding="utf-8").read().replace("edges_results", "edges2_results"))
