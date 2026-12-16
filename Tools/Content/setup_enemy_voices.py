"""GDD §10 Sound - fills empty enemy / combat sound slots from the Paragon and Lyra packs (re-runnable, PIE stopped).

Needs Content/ParagonKallari, ParagonLtBelica, ParagonMurdock and Lyra Content/Audio + Weapons (see README).
- Enemy voice (PainSound / DeathSound / AttackSound / AlertSound) by the enemy's Paragon mesh family,
  VoiceAttenuation = Lyra ATT_Foley, VoiceSoundClass = SC_Voice.
- Footsteps: Lyra Lyra_Plyr_Foot_L/R_01-06, ATT_Footstep_NPC, SCON_Footsteps (heavy enemies: pitch 0.78, louder, longer stride).
- Ranged enemies without a ShotSound get the Wraith rifle shot.
- DA_CombatTuning melee hit sounds, DA_FPRig equip sound.
Only EMPTY slots are filled (hand-picked sounds stay). Set OVERWRITE = True to redo the voice slots.
"""
import unreal

OVERWRITE = False

ar = unreal.AssetRegistryHelpers.get_asset_registry()


def load(path):
    a = unreal.load_asset(path)
    if not a:
        print("MISSING:", path)
    return a


CUES = {
    "Kallari": "/Game/ParagonKallari/Audio/Cues/Kallari_",
    "Belica": "/Game/ParagonLtBelica/Audio/Cues/LtBelica_",
    "Murdock": "/Game/ParagonMurdock/Characters/Heroes/Murdock/Sounds/SoundCues/Murdock_",
}
VOICE = {"pain_sound": "Effort_Pain", "death_sound": "Effort_Death", "attack_sound": "Effort_Attack",
         "alert_sound": "Effort_Frustration"}

wraith = load("/Game/Aegis/Data/Weapons/DA_Weapon_Wraith")
rifle_shot = None
if wraith:
    shots = [s for s in wraith.get_editor_property("fire_sounds") if s]
    rifle_shot = shots[0] if shots else None


voice_att = load("/Game/Audio/AttenuationPresets/ATT_Foley")
voice_class = load("/Game/Aegis/Audio/Mix/SC_Voice")


footsteps = [a for a in (unreal.load_asset("/Game/Audio/Sounds/Footsteps/Lyra_Plyr_Foot_%s_%02d" % (side, i))
                         for side in ("L", "R") for i in range(1, 7)) if a]
step_att = load("/Game/Audio/AttenuationPresets/ATT_Footstep_NPC")
step_conc = load("/Game/Audio/Concurrency/SCON_Footsteps")
# Big enemies get deeper, louder, longer steps.
HEAVY = ("Tank", "Juggernaut", "Kastor", "Polluks", "Legionnaire", "SeraphimKnight")


def family(mesh):
    if not mesh:
        return None
    p = mesh.get_path_name()
    for k in CUES:
        if k in p:
            return k
    return None


def set_if(obj, prop, value):
    if value is None:
        return False
    cur = obj.get_editor_property(prop)
    if cur is not None and not (OVERWRITE and prop in VOICE):
        return False
    obj.set_editor_property(prop, value)
    return True


changed = []
for a in ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisEnemyData"), True):
    d = unreal.load_asset(str(a.package_name))
    fam = family(d.get_editor_property("character_mesh"))
    did = []
    if fam:
        for prop, suffix in VOICE.items():
            snd = unreal.load_asset(CUES[fam] + suffix)
            if snd and set_if(d, prop, snd):
                did.append(prop)
    if set_if(d, "voice_attenuation", voice_att):
        did.append("voice_attenuation")
    if set_if(d, "voice_sound_class", voice_class):
        did.append("voice_sound_class")
    steps = d.get_editor_property("footstep_sounds")
    if footsteps and (len(steps) == 0 or all(x is None for x in steps)):
        d.set_editor_property("footstep_sounds", footsteps)
        did.append("footstep_sounds")
    if set_if(d, "footstep_attenuation", step_att):
        did.append("footstep_attenuation")
    if set_if(d, "footstep_concurrency", step_conc):
        did.append("footstep_concurrency")
    heavy = any(k in str(a.asset_name) for k in HEAVY)
    if heavy and did and "footstep_sounds" in did:
        d.set_editor_property("step_pitch", 0.78)
        d.set_editor_property("step_volume_run", 1.35)
        d.set_editor_property("step_stride_run", 150.0)
    if d.get_editor_property("ranged_attack") and set_if(d, "shot_sound", rifle_shot):
        did.append("shot_sound")
    if did:
        unreal.EditorAssetLibrary.save_loaded_asset(d)
        changed.append("%s (%s): %s" % (a.asset_name, fam, ", ".join(did)))

combat = unreal.load_asset("/Game/Aegis/Data/DA_CombatTuning") or None
if not combat:
    hits = ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisCombatTuning"), True)
    combat = unreal.load_asset(str(hits[0].package_name)) if hits else None
if combat:
    did = []
    if set_if(combat, "melee_hit_sound", load("/Game/Audio/MetaSounds/sfx_Weapon_MeleeImpact_nl_meta")):
        did.append("melee_hit_sound")
    if set_if(combat, "melee_world_hit_sound", load("/Game/Audio/MetaSounds/sfx_ImpactDefault_nl_meta_Preset")):
        did.append("melee_world_hit_sound")
    if did:
        unreal.EditorAssetLibrary.save_loaded_asset(combat)
        changed.append("%s: %s" % (combat.get_name(), ", ".join(did)))

rigs = ar.get_assets_by_class(unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisFPRigData"), True)
for a in rigs:
    rig = unreal.load_asset(str(a.package_name))
    if wraith and set_if(rig, "equip_sound", wraith.get_editor_property("reload_in_sound")):
        unreal.EditorAssetLibrary.save_loaded_asset(rig)
        changed.append("%s: equip_sound" % a.asset_name)

print("MODIFIED:\n" + "\n".join(changed) if changed else "nothing to fill")
