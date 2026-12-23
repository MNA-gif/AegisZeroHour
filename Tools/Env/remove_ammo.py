"""GDD §21.2 (Karahan 23.12.2026): no ammo crates, no pistol, no plasma sword. Removes the crates from every chapter (the loose pickups in the boss arenas stay); the retired assets go to /Game/Aegis/_to_delete."""
import unreal

LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); EAL = unreal.EditorAssetLibrary
for name in ("L_Ch1_RustyRain", "L_Ch2_WhiteSilence", "L_Ch3_CrimsonTemple", "L_Ch4_NeonAbattoir"):
    assert LS.load_level("/Game/Aegis/Levels/%s/%s" % (name, name))
    gone = [a for a in EA.get_all_level_actors() if isinstance(a, unreal.AegisSupplySpot) and "AmmoCrate" in [str(t) for t in a.tags]]
    for a in gone: EA.destroy_actor(a)
    if gone: LS.save_current_level()
    print("REMOVED", name, len(gone))
for src, dst in (("/Game/Aegis/Data/Weapons/DA_Weapon_Pistol", "Sidearms/DA_Weapon_Pistol"), ("/Game/Aegis/Data/Weapons/DA_Weapon_Knife", "Sidearms/DA_Weapon_Knife")):
    if EAL.does_asset_exist(src): print("MOVED", src, EAL.rename_asset(src, "/Game/Aegis/_to_delete/" + dst))
for d in ("/Game/Aegis/Weapons/Knife", "/Game/Aegis/Environment/Props/AmmoCrate", "/Game/Aegis/Audio/Sidearms"):
    if EAL.does_directory_exist(d): print("MOVED", d, EAL.rename_directory(d, "/Game/Aegis/_to_delete/Sidearms/" + d.rsplit("/", 1)[1]))
