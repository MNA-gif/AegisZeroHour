# GDD §6.1 / §6.2 - Kodiak, Vektor, ARC-9 weapon data assets (duplicated from the Wraith asset, then set from the GDD table);
# also adds the three to AllWeapons of BP_AegisPlayer's inventory (aegis.GiveAllWeapons).
import unreal, json, vibeue

DIR = "/Game/Aegis/Data/Weapons"
tags = unreal.GameplayTagsManager if hasattr(unreal, "GameplayTagsManager") else None
EAF = unreal.AegisAltFire
EPOOL = unreal.AegisAmmoPool

SPECS = {
    "Kodiak": dict(WeaponId="Kodiak", AmmoPool=EPOOL.KINETIC, damage=38.0, headshot_multiplier=2.5, rpm=600.0, fire_mode=unreal.AegisFireMode.AUTOMATIC,
                   magazine_size=30, reserve_max=180, alt_fire=EAF.AIM_GRENADE, aim_zoom=1.8, max_range=6000.0,
                   alt_charges=3, alt_recharge_time=8.0, alt_radius=400.0, alt_damage=60.0, spread_degrees=0.25, recoil_pitch=1.1,
                   mesh="/Game/Weapons/Rifle/Mesh/SM_Rifle"),
    "Vektor": dict(WeaponId="Vektor", AmmoPool=EPOOL.ENERGY, damage=22.0, headshot_multiplier=2.0, rpm=750.0, fire_mode=unreal.AegisFireMode.AUTOMATIC,
                   magazine_size=45, reserve_max=225, alt_fire=EAF.GRAVITY_WAVE, aim_zoom=1.0, max_range=4000.0,
                   alt_cooldown=4.0, wave_range=1200.0, hold_max_mass=150.0, spread_degrees=0.2, recoil_pitch=0.5,
                   mesh="/Game/Weapons/Pistol/Mesh/SM_Pistol"),
    "ARC9": dict(WeaponId="ARC9", AmmoPool=EPOOL.ENERGY, damage=30.0, headshot_multiplier=1.0, rpm=300.0, fire_mode=unreal.AegisFireMode.AUTOMATIC,
                 magazine_size=100, reserve_max=300, alt_fire=EAF.SINGULARITY, aim_zoom=1.0, max_range=1500.0,
                 kind=unreal.AegisWeaponKind.ARC, ammo_per_shot=1, alt_cooldown=12.0, alt_energy_cost=25, alt_radius=600.0, alt_damage=250.0,
                 singularity_pull_radius=1000.0, singularity_duration=3.0, chain_range=800.0, chain_targets=3, chain_falloff_per_jump=0.2,
                 spread_degrees=0.0, recoil_pitch=0.2, mesh="/Game/Weapons/Shotgun/Mesh/SM_Shotgun"),
}
src = unreal.EditorAssetLibrary.load_asset(DIR + "/DA_Weapon_Wraith")
made = []
for name, spec in SPECS.items():
    path = f"{DIR}/DA_Weapon_{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        asset = unreal.EditorAssetLibrary.load_asset(path)
    else:
        asset = unreal.EditorAssetLibrary.duplicate_asset(DIR + "/DA_Weapon_Wraith", path)
    for k, v in spec.items():
        if k == "WeaponId":
            asset.set_editor_property("weapon_id", v)
        elif k == "AmmoPool":
            asset.set_editor_property("ammo_pool", v)
        elif k == "mesh":
            asset.set_editor_property("view_mesh", unreal.load_asset(v))
        else:
            asset.set_editor_property(k, v)
    asset.set_editor_property("starts_with_suppressor", False)
    asset.set_editor_property("suppressed", False)
    unreal.EditorAssetLibrary.save_loaded_asset(asset)
    made.append(path)
    print("WEAPON", path)
print(made)
