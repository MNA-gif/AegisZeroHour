# The last picture of the game: LANTERN with the corners of the mouth pulled up (SK_Lantern_B). Moves vertices of a copy, keeps skin and materials. Re-runnable.
import unreal, math
EAL, L = unreal.EditorAssetLibrary, unreal.load_asset
A = "/Game/Aegis/Characters/Story/Lantern/SK_Lantern"; B = A + "_B"
if not EAL.does_asset_exist(B): EAL.duplicate_asset(A, B)
GA, GV = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries
dm = unreal.DynamicMesh(); GA.copy_mesh_from_skeletal_mesh(L(A), dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
r = GV.get_all_vertex_positions(dm, False); vl = [x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, unreal.GeometryScriptVectorList)][0]
c = unreal.GeometryScript_List.convert_vector_list_to_array(vl); c = list(c if not isinstance(c, tuple) else c[-1]); n = 0
for i, p in enumerate(c):
    if p.z < 84 or p.z > 94 or p.x < 2.5: continue
    dx = dy = dz = 0.0
    for side, k in ((-1, 1.0), (1, 0.62)):                                  # one side more than the other
        g = math.exp(-((p.y - side * 1.95) ** 2 / 0.75 + (p.z - 87.95) ** 2 / 0.9)) * k; dz += 0.95 * g; dy += side * 0.42 * g; dx -= 0.12 * g
        h = math.exp(-((p.y - side * 2.7) ** 2 / 1.3 + (p.z - 89.5) ** 2 / 0.9)) * k; dx += 0.32 * h; dz += 0.18 * h
    m = math.exp(-(p.y ** 2 / 1.1 + (p.z - 87.9) ** 2 / 0.5)); dz -= 0.16 * m
    if abs(dx) + abs(dy) + abs(dz) > 0.005: c[i] = unreal.Vector(p.x + dx, p.y + dy, p.z + dz); n += 1
nl = unreal.GeometryScript_List.convert_array_to_vector_list(c); nl = [x for x in (nl if isinstance(nl, tuple) else (nl,)) if isinstance(x, unreal.GeometryScriptVectorList)][0]
unreal.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(dm, nl)
o = unreal.GeometryScriptCopyMeshToAssetOptions(); o.set_editor_property("enable_recompute_normals", False); o.set_editor_property("enable_recompute_tangents", False); o.set_editor_property("replace_materials", False)
r = GA.copy_mesh_to_skeletal_mesh(dm, L(B), o, unreal.GeometryScriptMeshWriteLOD()); EAL.save_asset(B); print("MODIFIED", B, "vertices moved", n, r if not isinstance(r, tuple) else r[-1])
