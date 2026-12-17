# GDD §5.3 / §7.2 / §7.3 · Heavy enemies and Ch2-3 bosses move like what they are (Emrecan 16.12.2026)
# The shared Tripo set (setup_tripo_enemies.py) gives every enemy the Kallari / Murdock / Belica clips, so a 2.5 m
# Cryo Juggernaut attacked like a light assassin. This script gives the heavies their own clips from bigger
# Paragon heroes, retargeted to the Tripo skeleton with the same IK rigs:
#   Steel (shield, ground smash)  -> Ice Breaker, Cryo Juggernaut, Warden Frost
#   Grux  (brute, slams)          -> Sand Claw
#   Howitzer (pilot in a mech)    -> Plasma Mortar, Haddad / Drill-Colossus
# A hero whose pack is not in Content/ is skipped with a message (packs are git-ignored, add them from Fab).
# Locomotion stays on the archetype ABP; only the montages change (telegraph, strike, stagger, death, boss attacks).
# Re-runnable: existing clips and montages are kept.
# Run in the editor: exec(open(r"<project>/Tools/Content/setup_heavy_anims.py", encoding="utf-8").read())
import unreal

EAL = unreal.EditorAssetLibrary
AR = unreal.AssetRegistryHelpers.get_asset_registry()
MS = unreal.AnimMontageService
T = unreal.AegisBossAttackType
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())

# Reuse the IK rig / retargeter helpers of the Tripo setup without running it.
LIB = {"__name__": "aegis_tripo_lib"}
exec(open(PROJECT + "Tools/Content/setup_tripo_enemies.py", encoding="utf-8").read(), LIB)

HEROES = {
    "Steel": "/Game/ParagonSteel/Characters/Heroes/Steel/Meshes/Steel",
    "Grux": "/Game/ParagonGrux/Characters/Heroes/Grux/Meshes/Grux",
    "Howitzer": "/Game/ParagonHowitzer/Characters/Heroes/Howitzer/Meshes/Howitzer_GDC",
}
ANIMS = {h: "/Game/Paragon%s/Characters/Heroes/%s/Animations/" % (h, h) for h in HEROES}
E = "/Game/Aegis/Characters/Enemies/"
B = "/Game/Aegis/Characters/Bosses/"

# EnemyData folder -> hero, montage name -> clip, EnemyData field -> montage.
ENEMIES = {
    E + "Ch2_Arctic/IceBreaker/DA_Enemy_IceBreaker": ("Steel", {
        "telegraph_montage": "Steel_Ability_CowCatcher_Start",   # shield up before the rush
        "strike_montage": "Steel_Ability_Bash",                  # shield bash
        "stagger_montage": "Steel_HitReact_Front",
        "death_montage": "Steel_Death_A"}),
    E + "Ch2_Arctic/CryoJuggernaut/DA_Enemy_CryoJuggernaut": ("Steel", {
        "telegraph_montage": "Steel_Ability_GroundSmah_Start",   # heavy wind-up (the clip name has Epic's typo)
        "strike_montage": "Steel_Ability_GroundSmash_End",
        "stagger_montage": "Steel_HitReact_Cringe",
        "death_montage": "Steel_Death_B"}),
    B + "Frost/DA_Enemy_Frost": ("Steel", {
        "telegraph_montage": "Steel_Ability_Shield_Deploy",
        "strike_montage": "Steel_Attack_Melee_C",
        "stagger_montage": "Steel_KnockBack",
        "death_montage": "Steel_Death_B"}),
    E + "Ch3_Hazmat/SandClaw/DA_Enemy_SandClaw": ("Grux", {
        "telegraph_montage": "PrimaryAttack_Start",              # claws back
        "strike_montage": "PrimaryAttack_LA",                    # heavy two-hand swipe
        "stagger_montage": "HitReact_Front",
        "death_montage": "Death_A"}),
    E + "Ch3_Hazmat/PlasmaMortar/DA_Enemy_PlasmaMortar": ("Howitzer", {
        "telegraph_montage": "LRM_Ready_V2",                     # launcher up (red circles appear)
        "strike_montage": "LRM_Fire_V2",
        "stagger_montage": "Hit_React_Fwd",
        "death_montage": "Death"}),
    B + "Haddad/DA_Enemy_Haddad": ("Howitzer", {
        "telegraph_montage": "Det_Charge_Target",
        "strike_montage": "Det_Charge_Fire",
        "stagger_montage": "Knock_Back",
        "death_montage": "Death"}),
}
# Boss attacks: attack type -> (wind-up clip, strike clip or None).
BOSS_ATTACKS = {
    "Frost": ("Steel", {
        T.CHARGE: ("Steel_Ability_CowCatcher_Start", "Steel_Ability_CowCatcher_Charge"),  # ice shield charge (GDD §7.2 phase 2)
        T.GROUND_SLAM: ("Steel_Ability_GroundSmah_Start", "Steel_Ability_GroundSmash_End"),
        T.MORTAR_RAIN: ("Cast", None),                                                     # cryo mortar fires at once
        T.SUMMON_ADDS: ("Emote_Master_ShieldBang_T3", None),                               # calls the guards
    }),
    "Haddad": ("Howitzer", {
        T.CHARGE: ("Det_Charge_Target", "Det_Charge_Fire"),                                # Drill Charge (GDD §7.3 phase 1)
        T.MORTAR_RAIN: ("Missile_Swarm_Start", None),                                      # plasma mortar rain
        T.GROUND_SLAM: ("Launch_Ready", "Jump_Land"),
        T.SUMMON_ADDS: ("Emote_ShakeFist_MC_T3", None),
    }),
}


def hero_present(hero):
    if EAL.does_asset_exist(HEROES[hero]):
        return True
    print("SKIPPED (add Paragon %s from Fab first):" % hero, HEROES[hero])
    return False


def retargeter(hero):
    tgt = LIB["ik_rig"]("IK_Tripo", LIB["MASTER_MESH"])
    LIB["HEROES"][hero] = HEROES[hero]
    return LIB["retargeter"](hero, LIB["ik_rig"]("IK_" + hero, HEROES[hero]), tgt)


def clips(hero, names, out):
    todo = [c for c in sorted(set(n for n in names if n)) if not EAL.does_asset_exist(out + "/" + c + "_Tripo")]
    if todo:
        i = unreal.IKRetargetBatchOperationInputs()
        i.set_editor_property("assets_to_retarget", [AR.get_asset_by_object_path(ANIMS[hero] + c + "." + c) for c in todo])
        i.set_editor_property("source_mesh", unreal.load_asset(HEROES[hero]))
        i.set_editor_property("target_mesh", unreal.load_asset(LIB["MASTER_MESH"]))
        i.set_editor_property("ik_retarget_asset", unreal.load_asset(LIB["RET"] + "/RTG_%s_To_Tripo" % hero))
        i.set_editor_property("suffix", "_Tripo")
        i.set_editor_property("target_path", out)
        i.set_editor_property("include_referenced_assets", False)
        unreal.IKRetargetBatchOperation.run_batch_retarget(i)
        for c in todo:
            EAL.save_asset(out + "/" + c + "_Tripo", False)
            print("RETARGETED:", out + "/" + c + "_Tripo")


def montage(out, clip):
    name = "AM_" + clip + "_Tripo"
    p = out + "/" + name
    if not EAL.does_asset_exist(p):
        p = MS.create_montage_from_animation(out + "/" + clip + "_Tripo", out, name)
        print("CREATED:", p)
    MS.set_slot_name(p, 0, "UpperBody")
    MS.set_blend_in(p, 0.15)
    MS.set_blend_out(p, 0.25)
    EAL.save_asset(p, False)
    return unreal.load_asset(p)


def wire_enemy(da_path, hero, fields):
    out = da_path.rsplit("/", 1)[0] + "/Tripo"
    clips(hero, fields.values(), out)
    lost = LIB["missing_refs"](da_path)
    if lost:
        print("SKIPPED, missing packs referenced by", da_path, lost[:3])
        return
    d = unreal.load_asset(da_path)
    for field, clip in fields.items():
        d.set_editor_property(field, montage(out, clip))
    EAL.save_loaded_asset(d, False)
    print("MODIFIED:", da_path)


def wire_boss(boss, hero, attacks):
    out = B + boss + "/Tripo"
    clips(hero, [c for pair in attacks.values() for c in pair], out)
    da = B + boss + "/DA_Boss_" + boss
    lost = LIB["missing_refs"](da)
    if lost:
        print("SKIPPED, missing packs referenced by", da, lost[:3])
        return
    d = unreal.load_asset(da)
    phases = []
    for ph in d.get_editor_property("phases"):
        rebuilt = []
        for a in ph.get_editor_property("attacks"):   # struct copies: rebuild the arrays
            pair = attacks.get(a.get_editor_property("type"))
            if pair:
                a.set_editor_property("windup_montage", montage(out, pair[0]))
                a.set_editor_property("strike_montage", montage(out, pair[1]) if pair[1] else None)
            rebuilt.append(a)
        ph.set_editor_property("attacks", rebuilt)
        phases.append(ph)
    d.set_editor_property("phases", phases)
    EAL.save_loaded_asset(d, False)
    print("MODIFIED:", da)


def run():
    ready = {h for h in HEROES if hero_present(h)}
    for h in ready:
        retargeter(h)
    for da, (hero, fields) in ENEMIES.items():
        if hero in ready:
            wire_enemy(da, hero, fields)
    for boss, (hero, attacks) in BOSS_ATTACKS.items():
        if hero in ready:
            wire_boss(boss, hero, attacks)
    print("HEAVY ANIMS DONE for", sorted(ready))


run()
