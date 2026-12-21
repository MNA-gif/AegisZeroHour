import unreal
# GDD §4.3 Game feel / §5.2 AI Director · feel pass (Karahan 21.12.2026, after play-testing: "killing enemies feels
# like shooting a wall", "dozens of enemies come at once"). Not in GDD (values).
#  - DA_FeelTuning: stronger hit / kill confirmation (FOV punch, hit-stop, kill shake, markers).
#  - Every DA_Arena_*: a breather between waves (WaveStartDelay >= 4 s) and between groups of one wave
#    (GroupInterval, AAegisArenaDirector); LeashDistance keeps an arena the player left from sending more.
# Run with PIE stopped.

EAL = unreal.EditorAssetLibrary

FEEL = {"hit_fov_punch": 0.7, "headshot_fov_punch": 1.5, "kill_fov_punch": 3.0, "kill_hit_stop": 0.06,
        "headshot_kill_hit_stop": 0.09, "kill_shake": 0.6, "marker_time": 0.22, "kill_marker_time": 0.5,
        "shot_shake_per_recoil": 0.35}

ARENA = {"group_interval": 3.5, "leash_distance": 4500.0}
MIN_WAVE_DELAY = 4.0


def run():
    f = unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning")
    for k, v in FEEL.items():
        f.set_editor_property(k, v)
    EAL.save_loaded_asset(f)
    print("MODIFIED: DA_FeelTuning")
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    n = 0
    for a in reg.get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisArenaData"), True):
        d = a.get_asset()
        for k, v in ARENA.items():
            d.set_editor_property(k, v)
        d.set_editor_property("wave_start_delay", max(MIN_WAVE_DELAY, d.wave_start_delay))
        d.set_editor_property("spawn_interval", max(0.7, d.spawn_interval))   # a group walks in one by one
        EAL.save_loaded_asset(d)
        n += 1
        print("  %s: max alive %d, waves %d, interval %.1f" % (d.get_name(), d.max_alive_enemies, len(d.waves), d.spawn_interval))
    print("arena data tuned:", n)


run()
