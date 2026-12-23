# Builds ONE zone of Chapter 3 again, everything else in the level stays as it is (Karahan 23.12.2026). ZONE = folder name, e.g. "Z6_DrillPit".
# Takes the helpers and that zone's section out of build_ch3_crimson_temple.py, so there is only one description of the level.
# The level must be open. Afterwards the same as for the whole build: RebuildNavigation, bake_rain_height.py, place_map_edges.py.
import ast
import unreal

ZONE = globals().get("ZONE", "Z6_DrillPit")
src = open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Env/build_ch3_crimson_temple.py", encoding="utf-8").read()
lines = src.split("\n"); marks = [i + 1 for i, l in enumerate(lines) if l.startswith("# =====")] + [len(lines) + 1]
start = next(i for i, l in enumerate(lines, 1) if l.startswith('set_zone("%s"' % ZONE)); a = max(m for m in marks if m <= start); b = min(m for m in marks if m > start); first = marks[0]
tree = ast.parse(src); keep = []
for n in tree.body:
    inside, head = a <= n.lineno < b, n.lineno < first
    text = ast.get_source_segment(src, n) or ""
    if head and (isinstance(n, ast.For) or "load_level" in text or "arena_data(" in text and not isinstance(n, ast.FunctionDef)): continue     # nothing is wiped or loaded
    if inside or head or isinstance(n, ast.FunctionDef) or (isinstance(n, ast.Assign) and text.startswith(("FIRE =",))): keep.append(n)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); gone = 0
for act in EAS.get_all_level_actors():
    if "Ch3" in [str(t) for t in act.tags] and str(act.get_folder_path()).split("/")[0] == ZONE: EAS.destroy_actor(act); gone += 1
exec(compile(ast.Module(keep, []), "ch3_zone", "exec"))
print("ZONE", ZONE, "removed", gone, "built", count)
