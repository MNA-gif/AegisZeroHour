# GDD §5.3 Chapter variants (Ch2-5) + elites · duplicates the base enemy assets and sets the special abilities. Idempotent.
import unreal, json, vibeue
EAL = unreal.EditorAssetLibrary
ENEMIES = "/Game/Aegis/Characters/Enemies/"
BASE = {"Rusher": "Rusher", "Support": "Support", "GlassCannon": "GlassCannon", "Tank": "Tank"}
LC = unreal.LinearColor

# name, folder, base, health, armor, data overrides, special overrides
V = [
 # ---- Chapter 2: Helios Arctic Guards ----
 ("IceBreaker", "Ch2_Arctic", "Rusher", 180, 80, {"run_speed": 700.0, "melee_damage": 45.0, "body_color": LC(0.35, 0.55, 0.85, 1)},
  {"front_shield_half_angle": 60.0, "front_shield_damage_multiplier": 0.25, "charge_speed_multiplier": 1.6}),
 ("ThermalMedic", "Ch2_Arctic", "Support", 120, 0, {"body_color": LC(1.0, 0.45, 0.1, 1)},
  {"revive_allies": True, "revive_radius": 1500.0, "revive_cast_time": 1.5, "revive_health_fraction": 0.5, "revive_charges": 1}),
 ("RailSniper", "Ch2_Arctic", "GlassCannon", 60, 0, {"ranged_damage": 45.0, "aim_lock_time": 0.9, "ranged_max_range": 5200.0, "preferred_range": 2600.0, "body_color": LC(0.6, 0.8, 1.0, 1)}, {}),
 ("CryoJuggernaut", "Ch2_Arctic", "Tank", 600, 0, {"elite": True, "body_color": LC(0.2, 0.5, 0.9, 1), "melee_damage": 55.0},
  {"aura_radius": 700.0, "aura_speed_multiplier": 0.7}),
 # ---- Chapter 3: Hazmat and Techno Guards ----
 ("SandHunter", "Ch3_Hazmat", "Rusher", 140, 20, {"run_speed": 780.0, "melee_damage": 38.0, "body_color": LC(0.75, 0.55, 0.25, 1)},
  {"buried_start": True, "emerge_radius": 650.0, "emerge_lunge_speed": 900.0, "emerge_slam_damage": 20.0, "emerge_slam_radius": 260.0}),
 ("TechnoPriest", "Ch3_Hazmat", "Support", 130, 0, {"bond_max_targets": 0, "body_color": LC(0.2, 0.9, 0.8, 1)},
  {"shield_dome": True, "dome_radius": 650.0, "dome_damage_multiplier": 0.4, "hover_height": 90.0}),
 ("PlasmaMortar", "Ch3_Hazmat", "GlassCannon", 70, 0, {"ranged_damage": 38.0, "ranged_max_range": 4800.0, "preferred_range": 2400.0, "aim_laser": False, "aim_lock_time": 0.0, "body_color": LC(0.4, 1.0, 0.4, 1)},
  {"ranged_mode": unreal.AegisRangedMode.MORTAR, "mortar_flight_time": 1.7, "mortar_radius": 340.0, "mortar_color": LC(0.3, 1.0, 0.3, 1)}),
 ("SandClaw", "Ch3_Hazmat", "Tank", 650, 0, {"elite": True, "body_color": LC(0.6, 0.4, 0.2, 1), "melee_damage": 50.0},
  {"burrows": True, "burrow_interval": 9.0, "burrow_travel_time": 1.4, "emerge_slam_radius": 380.0, "emerge_slam_damage": 30.0, "emerge_lunge_speed": 0.0}),
 # ---- Chapter 4: Bio-Ops ----
 ("AdrenalineMutant", "Ch4_BioOps", "Rusher", 160, 0, {"run_speed": 820.0, "melee_damage": 42.0, "body_color": LC(0.8, 0.1, 0.3, 1), "corpse_life_span": 3.0},
  {"death_blast_delay": 2.0, "death_blast_radius": 320.0, "death_blast_damage": 35.0}),
 ("NanoRepairDrone", "Ch4_BioOps", "Support", 90, 0, {"bond_max_targets": 0, "body_color": LC(0.3, 1.0, 0.6, 1)},
  {"heal_allies": True, "heal_radius": 800.0, "heal_per_second": 25.0, "hover_height": 160.0}),
 ("ArcBomber", "Ch4_BioOps", "GlassCannon", 65, 0, {"ranged_damage": 32.0, "ranged_max_range": 4200.0, "aim_laser": False, "aim_lock_time": 0.0, "body_color": LC(0.6, 0.3, 1.0, 1)},
  {"ranged_mode": unreal.AegisRangedMode.MORTAR, "mortar_flight_time": 1.1, "mortar_radius": 240.0, "mortar_color": LC(0.7, 0.4, 1.0, 1)}),
 ("FaultyPrototype", "Ch4_BioOps", "Tank", 700, 0, {"elite": True, "body_color": LC(0.9, 0.9, 1.0, 1), "melee_damage": 50.0},
  {"teleports": True, "teleport_interval": 6.0, "teleport_min_range": 500.0, "teleport_max_range": 1400.0, "front_shield_half_angle": 90.0, "front_shield_damage_multiplier": 0.4}),
 # ---- Chapter 5: Helios Elite Guards ----
 ("GoldenLegionnaire", "Ch5_Elite", "Rusher", 200, 100, {"run_speed": 700.0, "melee_damage": 55.0, "attack_range": 260.0, "attack_hit_range": 320.0, "body_color": LC(1.0, 0.8, 0.2, 1)}, {}),
 ("AngelRelay", "Ch5_Elite", "Support", 140, 0, {"bond_max_targets": 0, "body_color": LC(1.0, 0.95, 0.6, 1)},
  {"shield_dome": True, "dome_radius": 800.0, "dome_damage_multiplier": 0.35, "hover_height": 220.0}),
 ("SolarGunner", "Ch5_Elite", "GlassCannon", 80, 0, {"ranged_damage": 20.0, "ranged_max_range": 4500.0, "aim_laser": True, "aim_lock_time": 0.0, "body_color": LC(1.0, 0.9, 0.3, 1)},
  {"ranged_mode": unreal.AegisRangedMode.BEAM, "beam_duration": 1.6, "beam_damage_per_second": 45.0, "beam_turn_speed": 40.0}),
 ("SeraphimKnight", "Ch5_Elite", "Tank", 1300, 0, {"elite": True, "body_color": LC(1.0, 0.9, 0.5, 1), "melee_damage": 65.0, "run_speed": 520.0},
  {"teleports": True, "teleport_interval": 8.0, "front_shield_half_angle": 70.0, "front_shield_damage_multiplier": 0.3, "charge_speed_multiplier": 1.5}),
]

for name, folder, base, hp, armor, data_over, spec_over in V:
    SRC = ENEMIES + base + "/"
    DST = ENEMIES + folder + "/" + name + "/"
    if not EAL.does_directory_exist(DST):
        EAL.make_directory(DST)
    for src, dst in [("DA_Vitals_" + base, "DA_Vitals_" + name), ("DA_Enemy_" + base, "DA_Enemy_" + name), ("BP_Enemy_" + base, "BP_Enemy_" + name)]:
        if not EAL.does_asset_exist(DST + dst):
            EAL.duplicate_asset(SRC + src, DST + dst)
    vit = unreal.load_asset(DST + "DA_Vitals_" + name)
    vit.set_editor_property("max_health", float(hp))
    vit.set_editor_property("max_armor", float(armor))
    EAL.save_loaded_asset(vit)
    da = unreal.load_asset(DST + "DA_Enemy_" + name)
    da.set_editor_property("vitals", vit)
    for k, v in data_over.items():
        da.set_editor_property(k, v)
    sp = da.get_editor_property("special")
    for k, v in spec_over.items():
        sp.set_editor_property(k, v)
    da.set_editor_property("special", sp)
    EAL.save_loaded_asset(da)
    bp = unreal.load_asset(DST + "BP_Enemy_" + name)
    gen = bp.generated_class().get_path_name()
    cdo = gen.replace("BP_Enemy_%s_C" % name, "Default__BP_Enemy_%s_C" % name)
    r = vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties",
                         {"instance": {"refPath": cdo}, "values": json.dumps({"EnemyData": DST + "DA_Enemy_%s.DA_Enemy_%s" % (name, name)})})
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp)
    print("BUILT:", name, r)
