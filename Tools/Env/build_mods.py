# GDD §4.12 / §6.2 - creates DA_Mod_* assets under /Game/Aegis/Data/Mods
import unreal

DIR = "/Game/Aegis/Data/Mods"
W, A = "Weapon", "Armor"
# id, name, desc, category, weapon, cost, required, removable, stats
MODS = [
 ("Wraith_Suppressor", "Suppressor", "Removable suppressor: shots are heard only 500 cm away.", W, "Wraith", 2, "", True, {}),
 ("Wraith_ArmorPiercing", "Armor-Piercing Core", "+60% damage against armored enemies, goes through 1 enemy.", W, "Wraith", 3, "", False, {"armored_damage_multiplier": 1.6, "pierce_enemies": 1}),
 ("Wraith_DoubleMag", "Double Magazine", "Every second reload takes 0.9 s (normal 2.0 s).", W, "Wraith", 4, "", False, {"fast_reload_every": 2, "fast_reload_time": 0.9}),
 ("Breacher_DragonsBreath", "Dragon's Breath", "20 burn damage per second for 3 s; ignites flammable surfaces.", W, "Breacher", 2, "", False, {"burn_dps": 20.0, "burn_duration": 3.0}),
 ("Breacher_ShockChoke", "Shock Choke", "Spread -35%; 6+ pellets in one shot stagger for 0.8 s.", W, "Breacher", 3, "", False, {"spread_multiplier": 0.65, "stagger_pellet_threshold": 6, "stagger_time": 0.8}),
 ("Breacher_AutoDrum", "Automatic Feed Drum", "Magazine 16; the reload is a 1.6 s drum swap.", W, "Breacher", 4, "", False, {"magazine_size_override": 16, "reload_time_override": 1.6}),
 ("Kodiak_CarbonBarrel", "Carbon Barrel", "Recoil -35%, aim time -20%.", W, "Kodiak", 2, "", False, {"recoil_multiplier": 0.65, "aim_time_multiplier": 0.8}),
 ("Kodiak_ThermalScope", "Thermal Scope", "Thermal vision while aiming, sees through smoke and sandstorms, 2.5x zoom.", W, "Kodiak", 3, "", False, {"aim_zoom_override": 2.5, "thermal_vision": True}),
 ("Kodiak_Tungsten", "Tungsten Round", "Bullet goes through 2 enemies and thin cover.", W, "Kodiak", 4, "", False, {"pierce_enemies": 2, "pierce_thin_cover": True}),
 ("Vektor_Resonance", "Resonance Core", "Enemies caught by the gravity wave are stunned for 1 s.", W, "Vektor", 2, "", False, {"gravity_wave_stun": 1.0}),
 ("Vektor_GravityHook", "Gravity Hook", "Hold on an enemy to pull it in for a glory kill.", W, "Vektor", 3, "", False, {"gravity_hook": True}),
 ("Vektor_DenseCurrent", "Dense Current", "Primary damage +25%, bullets ricochet once.", W, "Vektor", 4, "", False, {"ricochets": 1, "damage_multiplier": 1.25}),
 ("ARC9_Overcharge", "Overcharge", "Chain jumps to 2 more targets.", W, "ARC9", 2, "", False, {"chain_extra_targets": 2}),
 ("ARC9_EventHorizon", "Event Horizon", "Singularity pull radius +40%, lasts 4 s.", W, "ARC9", 3, "", False, {"singularity_radius_multiplier": 1.4, "singularity_duration_override": 4.0}),
 ("ARC9_Capacitor", "Capacitor Discharge", "Enemies killed by the arc burst in a 300 cm electric explosion.", W, "ARC9", 4, "", False, {"capacitor_blast_damage": 80.0, "capacitor_blast_radius": 300.0}),
 ("Armor_ChronoI", "Chrono Core I", "Chrono bar lasts 4 -> 5 s.", A, "", 3, "", False, {"chrono_duration_bonus": 1.0}),
 ("Armor_ChronoII", "Chrono Core II", "Chrono bar 5 -> 6 s, bar fills 15% faster.", A, "", 5, "Armor_ChronoI", False, {"chrono_duration_bonus": 1.0, "chrono_gain_bonus": 0.15}),
 ("Armor_PlateI", "Extra Plate I", "+25 armor.", A, "", 3, "", False, {"extra_armor": 25.0}),
 ("Armor_PlateII", "Extra Plate II", "+25 more armor.", A, "", 5, "Armor_PlateI", False, {"extra_armor": 25.0}),
 ("Armor_Shockwave", "Hydraulic Shockwave", "Landing shockwave radius +50%, damage x2.", A, "", 4, "", False, {"shockwave_radius_multiplier": 1.5, "shockwave_damage_multiplier": 2.0}),
 ("Armor_SilentServos", "Silent Servos", "Dash and landing noise radius -60%, sliding is silent.", A, "", 3, "", False, {"movement_noise_multiplier": 0.4}),
 ("Armor_BioGel", "Bio-Gel Efficiency", "Bio-Gel heals 40% more.", A, "", 4, "", False, {"bio_gel_multiplier": 1.4}),
 ("Armor_DashCell", "Dash Cell", "3rd dash charge.", A, "", 5, "", False, {"extra_dash_charges": 1}),
]
unreal.EditorAssetLibrary.make_directory(DIR)
tools = unreal.AssetToolsHelpers.get_asset_tools()
for mid, name, desc, cat, wid, cost, req, rem, stats in MODS:
    path = f"{DIR}/DA_Mod_{mid}"
    asset = unreal.EditorAssetLibrary.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if asset is None:
        asset = tools.create_asset(f"DA_Mod_{mid}", DIR, unreal.AegisModData, unreal.DataAssetFactory())
    asset.set_editor_property("mod_id", mid)
    asset.set_editor_property("display_name", name)
    asset.set_editor_property("description", desc)
    asset.set_editor_property("category", unreal.AegisModCategory.WEAPON if cat == W else unreal.AegisModCategory.ARMOR)
    asset.set_editor_property("weapon_id", wid)
    asset.set_editor_property("cost", cost)
    asset.set_editor_property("required_mod", req)
    asset.set_editor_property("removable", rem)
    st = asset.get_editor_property("stats")
    for k, v in stats.items():
        st.set_editor_property(k, v)
    asset.set_editor_property("stats", st)
    unreal.EditorAssetLibrary.save_loaded_asset(asset)
    print("MOD", mid)
