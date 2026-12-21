"""GDD §4.8 Gore · cuts every enemy type's limb pieces from ITS OWN model and points its data asset at them.
Run in the editor (PIE stopped), in batches of ~20 s (MCP timeout 30 s):
    exec(open(R + "Tools/Content/regib_all_enemies.py").read()); regib("/Game/Aegis/.../DA_Enemy_X")
Pieces go to <model folder>/Gibs/SM_<model>_Gib_<ArmL|ArmR|LegL|LegR|Head> (Paragon models: <data asset folder>/Gibs).
After a model swap set REMAKE = True so existing pieces are cut again.
"""
import unreal, builtins, time
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
g = {}
exec(open(R + "Tools/Content/make_gibs.py", encoding="utf-8").read().replace("args = getattr(builtins", "args = None and getattr(builtins"), g)
REMAKE = False
PIECES = {"upperarm_l": "ArmL", "upperarm_r": "ArmR", "thigh_l": "LegL", "thigh_r": "LegR", "head": "Head"}

def regib(da_path):
    t0 = time.time()
    d = unreal.load_asset(da_path)
    m = d.get_editor_property("character_mesh").get_path_name().split(".")[0]
    if m.startswith("/Game/Aegis/"):
        folder, prefix = m.rsplit("/", 1)[0] + "/Gibs", m.rsplit("/", 1)[1].replace("SK_", "")
    else:   # Paragon meshes are not in git: keep the pieces next to the data asset
        folder, prefix = da_path.rsplit("/", 1)[0] + "/Gibs", da_path.rsplit("/", 1)[1].replace("DA_Enemy_", "")
    if not unreal.EditorAssetLibrary.does_asset_exist("%s/SM_%s_Gib_Head" % (folder, prefix)) or REMAKE:
        g["make_gibs"](m, folder, prefix)
    pieces = []
    for p in d.get_editor_property("gib_pieces"):
        p = p.copy()
        b = str(p.get_editor_property("bone"))
        if b in PIECES:
            p.set_editor_property("mesh", unreal.load_asset("%s/SM_%s_Gib_%s" % (folder, prefix, PIECES[b])))
        pieces.append(p)
    d.set_editor_property("gib_pieces", pieces)
    unreal.EditorAssetLibrary.save_asset(da_path, False)
    print("MODIFIED:", da_path, "->", folder, prefix, "%.0f s" % (time.time() - t0))
