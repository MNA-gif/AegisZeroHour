# Chapter 4, second half: suite "ch4end" = test_ch4play.py from the twins on. Results: Saved/Tests/ch4end_results.txt
import os
import unreal

_p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Tests", "test_ch4play.py")
exec(open(_p, encoding="utf-8").read().replace("ch4play_results", "ch4end_results").replace("FIRST = None", 'FIRST = "Z3 twins"'))
