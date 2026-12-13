# Not in GDD (Karahan 13.12.2026) · hooks the Blender props (import_props.py) to the game:
#   - DA_LootTuning: every pickup type shows its SM_Loot_* model (GDD §4.7 colour code on the glow slots) instead of
#     the gray box sphere;
#   - every enemy data asset: armor chips use SM_ArmorFrag_Shard_*, shed plates SM_ArmorFrag_Plate_*.
# Run in the editor (PIE stopped):  exec(open(r"<project>/Tools/Content/setup_loot_models.py", encoding="utf-8").read())

import unreal

P = "/Game/Aegis/Meshes/Props/"
L = unreal.AegisLootType
EAL = unreal.EditorAssetLibrary

# type -> (mesh, model scale, glow strength)
MODELS = {
    L.BIO_GEL_SMALL:        ("SM_Loot_BioGel_Small", 2.2, 30.0),
    L.BIO_GEL_LARGE:        ("SM_Loot_BioGel_Large", 2.0, 30.0),
    L.AMMO_SMALL:           ("SM_Loot_Ammo_Small", 1.9, 22.0),
    L.AMMO_UNIVERSAL:       ("SM_Loot_Ammo_Universal", 1.8, 22.0),
    L.ARMOR_SHARD:          ("SM_Loot_ArmorShard", 2.4, 30.0),
    L.NANO_FRAGMENT:        ("SM_Loot_NanoFragment", 2.3, 30.0),
    L.BIO_POLYMER_FRAGMENT: ("SM_Loot_BioPolymer", 2.4, 30.0),
}

lt = unreal.load_asset("/Game/Aegis/Data/DA_LootTuning")
looks = lt.get_editor_property("looks")
for t, (mesh, scale, glow) in MODELS.items():
    look = looks[t]
    look.set_editor_property("mesh", unreal.load_asset(P + mesh))
    look.set_editor_property("mesh_scale", scale)
    look.set_editor_property("mesh_glow", glow)
    look.set_editor_property("glow_slot_match", "Glow")
    looks[t] = look
lt.set_editor_property("looks", looks)
assert EAL.save_loaded_asset(lt, False), "DA_LootTuning not saved"   # map edits do not mark the package dirty
print("MODIFIED: DA_LootTuning (7 pickup models)")

chips = [unreal.load_asset(P + n) for n in ("SM_ArmorFrag_Shard_A", "SM_ArmorFrag_Shard_B", "SM_ArmorFrag_Shard_C")]
plates = [unreal.load_asset(P + n) for n in ("SM_ArmorFrag_Plate_A", "SM_ArmorFrag_Plate_B")]
ar = unreal.AssetRegistryHelpers.get_asset_registry()
n = 0
for a in ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisEnemyData")):
    d = a.get_asset()
    d.set_editor_property("armor_chip_meshes", chips)
    d.set_editor_property("shed_plate_meshes", plates)
    if d.get_editor_property("armor_chip_size") < 7.0:
        d.set_editor_property("armor_chip_size", 7.0)       # longest side of a model chip
    EAL.save_loaded_asset(d, False)
    n += 1
print("MODIFIED: %d enemy data assets (armor chip + shed plate models)" % n)
