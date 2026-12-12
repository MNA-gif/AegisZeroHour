# GDD §4.14 / §4.15 · creates DA_StyleTuning and the four DA_Difficulty_* assets. Idempotent.
import unreal
EAL = unreal.EditorAssetLibrary
def make(name, folder, cls):
    p = folder + "/" + name
    if not EAL.does_asset_exist(p):
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, unreal.DataAssetFactory())
        print("CREATED:", p)
    return unreal.load_asset(p)
s = make("DA_StyleTuning", "/Game/Aegis/Data", unreal.AegisStyleTuning)
EAL.save_loaded_asset(s)
# id, name, damage, enemies, telegraph, glory, loot need, checkpoint only chapter start, speed allowed, locked
rows = [("Novice", "Acemi", 0.5, 0.8, 1.6, 0.30, 0.0, False, True, False),
        ("Operator", "Operator", 1.0, 1.0, 1.2, 0.0, 0.0, False, True, False),
        ("Valkyrie", "Valkyrie", 1.5, 1.2, 1.0, 0.0, 0.25, False, False, False),
        ("ZeroHour", "Sifir Saat", 2.0, 1.3, 0.8, 0.0, 0.25, True, False, True)]
for n, disp, dmg, cnt, tel, gk, loot, cp, spd, lock in rows:
    d = make("DA_Difficulty_" + n, "/Game/Aegis/Data/Difficulty", unreal.AegisDifficultyData)
    for k, v in {"difficulty_id": n, "display_name": disp, "damage_taken_multiplier": dmg, "enemy_count_multiplier": cnt,
                 "telegraph_seconds": tel, "glory_kill_threshold_override": gk, "loot_need_threshold_override": loot,
                 "checkpoints_only_at_chapter_start": cp, "game_speed_allowed": spd, "locked_until_game_finished": lock}.items():
        d.set_editor_property(k, v)
    EAL.save_loaded_asset(d)
print("phase B assets done")
