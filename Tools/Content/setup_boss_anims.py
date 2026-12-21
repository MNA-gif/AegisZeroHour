# GDD §8 Boss summary table · Boss body language (Nebil 14.12.2026)
# Gives each boss its own animations on top of the shared Tripo enemy set (setup_tripo_enemies.py):
#   1. retargets Paragon hero clips (RTG_<Hero>_To_Tripo) into Bosses/<Boss>/Tripo/<Clip>_Tripo,
#   2. makes UpperBody montages from them,
#   3. writes them into DA_Boss_<Boss> (FAegisBossAttack.WindupMontage / StrikeMontage per attack type)
#      and DA_Enemy_<Boss> (anim class, chain telegraph, stagger, death, glory hits).
# Re-runnable: existing clips and montages are kept. setup_tripo_enemies.py runs this at its end, so a full
# re-setup does not put the generic archetype montages back on the bosses.
# Run in the editor: exec(open(r"<project>/Tools/Content/setup_boss_anims.py").read())
import unreal

EAL = unreal.EditorAssetLibrary
AR = unreal.AssetRegistryHelpers.get_asset_registry()
MS = unreal.AnimMontageService
T = unreal.AegisBossAttackType

TARGET_MESH = "/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai"
RETARGET = "/Game/Aegis/Characters/Retarget/RTG_%s_To_Tripo"
HERO_MESH = {"Murdock": "/Game/ParagonMurdock/Characters/Heroes/Murdock/Meshes/Murdock"}
HERO_ANIMS = {"Murdock": "/Game/ParagonMurdock/Characters/Heroes/Murdock/Animations/"}
ARCH = "/Game/Aegis/Characters/Enemies/%s/Tripo/"
BOSS = "/Game/Aegis/Characters/Bosses/%s/"

# Boss -> hero whose clips it uses, montages (name: clip), attack type -> (windup, strike), enemy data fields.
BOSSES = {
    "Malik": {
        "hero": "Murdock",
        "montages": {
            "AM_Malik_ShotgunWindup_Tripo": "ShotGun_Start",   # shotgun comes up to the shoulder
            "AM_Malik_ShotgunFire_Tripo": "SpreadShot",        # Breacher burst with kick
            "AM_Malik_FuelThrow_Tripo": "TazerTrap",           # under-arm throw of the fuel canister
            "AM_Malik_HookWindup_Tripo": "Cast",               # arm back for the hook throw
            "AM_Malik_LevelStart_Tripo": "LevelStart",         # intro scene (setup_boss_intro.py): lands, gets up, takes aim
            "AM_Malik_WatchingYou_Tripo": "Emote_Taunt_WatchingYou_T1",
            "AM_Malik_LeanOnGun_Tripo": "Emote_Taunt_LeanOnGun_T2",
        },
        # FuelThrow fires at once (its telegraph is the flight time), so it has a wind-up only.
        "attacks": {T.SHOTGUN_BURST: ("AM_Malik_ShotgunWindup_Tripo", "AM_Malik_ShotgunFire_Tripo"),
                    T.FUEL_THROW: ("AM_Malik_FuelThrow_Tripo", None)},
        "anim_arch": "GlassCannon",                             # Murdock locomotion: shotgun stance
        "enemy": {"telegraph_montage": "AM_Malik_HookWindup_Tripo",   # the chain (hook) wind-up
                  "stagger_montage": "@AM_GlassCannon_Stagger_Tripo",
                  "death_montage": "@AM_GlassCannon_Death_Tripo",
                  "glory_hit_front_montage": "@AM_GlassCannon_GloryHit_Front_Tripo",
                  "glory_hit_back_montage": "@AM_GlassCannon_GloryHit_Back_Tripo"},
        # strike_montage stays the Rusher strike: it is the elbow after the hook pull (melee).
    },
}


def retarget(boss, cfg):
    out = BOSS % boss + "Tripo"
    hero = cfg["hero"]
    clips = sorted(set(cfg["montages"].values()))
    todo = [c for c in clips if not EAL.does_asset_exist(out + "/" + c + "_Tripo")]
    if not todo:
        return
    src = HERO_ANIMS[hero]
    i = unreal.IKRetargetBatchOperationInputs()
    i.set_editor_property("assets_to_retarget", [AR.get_asset_by_object_path(src + c + "." + c) for c in todo])
    i.set_editor_property("source_mesh", unreal.load_asset(HERO_MESH[hero]))
    i.set_editor_property("target_mesh", unreal.load_asset(TARGET_MESH))
    i.set_editor_property("ik_retarget_asset", unreal.load_asset(RETARGET % hero))
    i.set_editor_property("suffix", "_Tripo")
    i.set_editor_property("target_path", out)
    i.set_editor_property("include_referenced_assets", False)
    unreal.IKRetargetBatchOperation.run_batch_retarget(i)
    for c in todo:
        EAL.save_asset(out + "/" + c + "_Tripo", False)
        print("RETARGETED:", out + "/" + c + "_Tripo")


def montages(boss, cfg):
    out = BOSS % boss + "Tripo"
    for name, clip in cfg["montages"].items():
        p = out + "/" + name
        if not EAL.does_asset_exist(p):
            p = MS.create_montage_from_animation(out + "/" + clip + "_Tripo", out, name)
            print("CREATED:", p)
        MS.set_slot_name(p, 0, "UpperBody")
        MS.set_blend_in(p, 0.15)
        MS.set_blend_out(p, 0.25)
        EAL.save_asset(p, False)


def load_montage(boss, cfg, name):
    if name is None:
        return None
    if name.startswith("@"):
        return unreal.load_asset(ARCH % cfg["anim_arch"] + name[1:])
    return unreal.load_asset(BOSS % boss + "Tripo/" + name)


def wire(boss, cfg):
    d = unreal.load_asset(BOSS % boss + "DA_Boss_" + boss)
    phases = []
    for ph in d.get_editor_property("phases"):
        attacks = []
        for a in ph.get_editor_property("attacks"):   # struct copies: rebuild the arrays
            pair = cfg["attacks"].get(a.get_editor_property("type"))
            if pair:
                a.set_editor_property("windup_montage", load_montage(boss, cfg, pair[0]))
                a.set_editor_property("strike_montage", load_montage(boss, cfg, pair[1]))
            attacks.append(a)
        ph.set_editor_property("attacks", attacks)
        phases.append(ph)
    d.set_editor_property("phases", phases)
    EAL.save_loaded_asset(d, False)
    print("MODIFIED:", d.get_path_name())

    e = unreal.load_asset(BOSS % boss + "DA_Enemy_" + boss)
    arch = cfg["anim_arch"]
    e.set_editor_property("anim_class", unreal.load_asset(ARCH % arch + "ABP_Enemy_%s_Tripo" % arch).generated_class())
    for field, name in cfg["enemy"].items():
        e.set_editor_property(field, load_montage(boss, cfg, name))
    EAL.save_loaded_asset(e, False)
    print("MODIFIED:", e.get_path_name())


def run_boss_anims():
    for boss, cfg in BOSSES.items():
        retarget(boss, cfg)
        montages(boss, cfg)
        wire(boss, cfg)


run_boss_anims()
