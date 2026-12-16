# Imports CC0 Poly Haven props and textures (see ThirdPartyLicenses/ambientCG_PolyHaven.md) for the Chapter 1 set dressing.
# Use: exec this file, then run(r"<folder with one sub folder per asset>", ["asset", ...]) in small batches (30 s MCP limit).
import os
import unreal

PORT = "/Game/Aegis/Environment/Port/"
MAPS = {"Diffuse": "BaseColor", "nor_dx": "Normal", "Rough": "Roughness", "AO": "AO", "Metal": "Metallic"}


def _import(src, dest, name, options=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=src, destination_path=dest, destination_name=name, automated=True, replace_existing=True, save=False, options=options).items():
        t.set_editor_property(k, v)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    return [str(p) for p in t.get_editor_property("imported_object_paths")]


def texture(src, dest, name):
    _import(src, dest, name)
    t = unreal.load_asset(dest + "/" + name)
    if name.endswith("_Normal"):
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        t.set_editor_property("srgb", False)
    elif not name.endswith(("_BaseColor", "_Emissive")):
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        t.set_editor_property("srgb", False)
    unreal.EditorAssetLibrary.save_loaded_asset(t, False)
    return t


def run(root, names):
    for n in names:
        d = os.path.join(root, n)
        files = os.listdir(d)
        fbx = [f for f in files if f.endswith(".fbx")]
        dest = PORT + ("PolyHaven/" + n if fbx else "Textures")
        for f in files:
            base = os.path.splitext(f)[0]
            if f.endswith((".jpg", ".png")):
                key = MAPS.get(base) or base
                for a, b in (("_diff", "_BaseColor"), ("_nor_dx", "_Normal"), ("_rough", "_Roughness"), ("_ao", "_AO"), ("_metal", "_Metallic"), ("emissive", "Emissive")):
                    key = key.replace(a, b)
                texture(os.path.join(d, f), dest, "T_%s_%s" % (n, key))
        if fbx:
            o = unreal.FbxImportUI()
            o.set_editor_property("import_materials", False)
            o.set_editor_property("import_textures", False)
            o.set_editor_property("import_mesh", True)
            o.set_editor_property("import_as_skeletal", False)
            o.static_mesh_import_data.set_editor_property("combine_meshes", not n.startswith("modular"))
            for p in _import(os.path.join(d, fbx[0]), dest, "SM_" + n, o):
                sm = unreal.load_asset(p)
                if isinstance(sm, unreal.StaticMesh):
                    b = sm.get_bounds()
                    print(p.split(".")[-1], "size", [round(x * 2) for x in b.box_extent.to_tuple()], "origin", [round(x) for x in b.origin.to_tuple()],
                          [str(s.material_slot_name) for s in sm.static_materials])
        print("IMPORTED:", n)
