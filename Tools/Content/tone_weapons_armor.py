import unreal
# Dark gunmetal weapons and dark armor plates instead of near-white ones (Nebil 16.12.2026). Absolute values, safe to run again.
# Old values: rifle tint (0.93, 0.91, 0.89), pistol (1, 1, 1), shotgun (0.51, 0.47, 0.42); plates (0.35, 0.38, 0.42),
# Rusher (0.42, 0.44, 0.47), Elite (0.25, 0.26, 0.30).
TINT = {"/Game/Weapons/Rifle/Materials/MI_Weapon_Rifle": (0.10, 0.11, 0.12), "/Game/Weapons/Pistol/Materials/MI_Weapon_Pistol": (0.10, 0.11, 0.12),
        "/Game/Weapons/Shotgun/Materials/MI_Weapon_Shotgun": (0.12, 0.115, 0.11)}
PLATE, OLD = (0.09, 0.10, 0.11), ((0.35, 0.38, 0.42), (0.42, 0.44, 0.47), (0.25, 0.26, 0.30), (0.045, 0.05, 0.055))   # last one: the first try, too black
E, L = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
for p, c in TINT.items():
    m = E.load_asset(p)
    L.set_material_instance_vector_parameter_value(m, "Team.WeaponTint", unreal.LinearColor(*c, 1.0))
    L.update_material_instance(m)
    print("MODIFIED:", p, L.get_material_instance_vector_parameter_value(m, "Team.WeaponTint").to_tuple(), E.save_asset(p, False))
for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path("/Game/Aegis/Characters", True):
    if str(a.asset_class_path.asset_name) != "AegisEnemyData": continue
    d = a.get_asset(); c = d.get_editor_property("plate_color")
    if any(abs(c.r - o[0]) + abs(c.g - o[1]) + abs(c.b - o[2]) < 0.01 for o in OLD):   # gold, ice and sand plates keep their own colour
        d.set_editor_property("plate_color", unreal.LinearColor(*PLATE, 1.0))
        print("MODIFIED:", a.package_name, E.save_asset(str(a.package_name), False))
