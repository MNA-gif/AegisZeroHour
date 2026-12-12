# Not in GDD (Nebil 12.12.2026) - feel pass: weapon sounds, upgrade feel (power level), slide sparks, visible armor plates
# on the armored soldiers (they break off as the armor drops) and a brighter Tank weak point. Run with PIE off. Idempotent.
import unreal, json, os

EAL = unreal.EditorAssetLibrary
W = "/Game/Audio/Sounds/Weapons/"


def snd(name):
    a = unreal.load_asset(W + name)
    if not a:
        print("MISSING", name)
    return a


def many(fmt, n):
    return [s for s in (snd(fmt % i) for i in range(1, n + 1)) if s]


SOUNDS = {
    # weapon: punch list, tail list, volume, pitch, reload out, reload in, dry fire
    "Wraith":   (many("Rifle2/Weapons_Rifle2_Punch_%02d", 13), many("Rifle2/Weapons_Rifle2_Noise-Interior-Close_%02d", 8), 0.8, 1.12, "Rifle/Weapons_Rifle_ClipOut_01", "Rifle/Weapons_Rifle_ClipIn_01", "Rifle/Weapons_Rifle_DryFire_01"),
    "Breacher": (many("Shotgun/Weapons_Shotgun_Punch_%02d", 3), many("Shotgun/Weapons_Shotgun_Noise-Exterior-Close_%02d", 3), 1.0, 1.0, "Shotgun/Weapons_Shotgun_ClipOut_01", "Shotgun/Weapons_Shotgun_ClipIn_01", "Shotgun/Weapons_Shotgun_DryFire_01"),
    "Kodiak":   (many("Rifle/Weapons_Rifle_Punch-Close_%02d", 22), many("Rifle/Weapons_Rifle_Noise-Exterior-Close_%02d", 6), 0.95, 0.92, "Rifle/Weapons_Rifle_ClipOut_01", "Rifle/Weapons_Rifle_ClipIn_01", "Rifle/Weapons_Rifle_DryFire_01"),
    "Vektor":   (many("Rifle2/Weapons_Rifle2_Punch_%02d", 13), many("Rifle2/Weapons_Rifle2_Sweetener_%02d", 4), 0.85, 1.3, "Pistol/Weapons_Pistol_ClipOut_01", "Pistol/Weapons_Pistol_ClipIn_01", "Pistol/Weapons_Pistol_DryFire_01"),
    "ARC9":     (many("Pistol/Weapons_Pistol_Punch-Close_%02d", 4), many("Rifle2/Weapons_Rifle2_Sweetener_%02d", 4), 1.0, 0.7, "Pistol/Weapons_Pistol_ClipOut_01", "Pistol/Weapons_Pistol_ClipIn_01", "Pistol/Weapons_Pistol_DryFire_01"),
}
for wid, (punch, tail, vol, pitch, rout, rin, dry) in SOUNDS.items():
    d = unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_" + wid)
    if not d:
        print("NO WEAPON", wid); continue
    d.set_editor_property("fire_sounds", punch)
    d.set_editor_property("fire_tail_sounds", tail)
    d.set_editor_property("fire_volume", vol)
    d.set_editor_property("fire_pitch", pitch)
    d.set_editor_property("reload_out_sound", snd(rout))
    d.set_editor_property("reload_in_sound", snd(rin))
    d.set_editor_property("dry_fire_sound", snd(dry))
    print("WEAPON", wid, len(punch), len(tail), EAL.save_loaded_asset(d))

feel = unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning")
feel.set_editor_property("slide_spark_fx", unreal.load_asset("/Game/Effects/Particles/Impacts/NS_ImactSparksCharacter"))
feel.set_editor_property("slide_fx", unreal.load_asset("/Game/Effects/Particles/Impacts/NS_ImactSparksCharacter"))
feel.set_editor_property("slide_sound", snd("Shotgun/Weapons_Shotgun_Mech_02") or feel.get_editor_property("slide_sound"))
feel.set_editor_property("upgrade_shot_layer", many("Rifle2/Weapons_Rifle2_Sweetener_%02d", 4))
feel.set_editor_property("mod_install_sound", snd("Rifle/Weapons_Rifle_Bolt_01"))
feel.set_editor_property("upgrade_strip_glow", 4.0)
print("FEEL", EAL.save_loaded_asset(feel))

# Armored soldiers: the Tank plate layout (same Rusher body) shows their armor; plates fall off as the armor drops.
plates_json = json.load(open(os.path.join(unreal.Paths.project_dir(), "Tools/Env/tank_plates.json")))
E = "/Game/Aegis/Characters/Enemies/"
ARMORED = {
    E + "Rusher/DA_Enemy_Rusher": (unreal.LinearColor(0.42, 0.44, 0.47, 1), 0.85),
    E + "Elite/DA_Enemy_Elite": (unreal.LinearColor(0.25, 0.26, 0.3, 1), 0.95),
    E + "Ch2_Arctic/IceBreaker/DA_Enemy_IceBreaker": (unreal.LinearColor(0.6, 0.75, 0.9, 1), 1.0),
    E + "Ch3_Hazmat/SandHunter/DA_Enemy_SandHunter": (unreal.LinearColor(0.55, 0.45, 0.3, 1), 0.8),
    E + "Ch5_Elite/GoldenLegionnaire/DA_Enemy_GoldenLegionnaire": (unreal.LinearColor(0.95, 0.75, 0.2, 1), 1.0),
}
for path, (color, scale) in ARMORED.items():
    d = unreal.load_asset(path)
    if not d:
        print("NO", path); continue
    out = []
    for p in plates_json:
        a = unreal.AegisArmorPlateDef()
        a.set_editor_property("id", p["id"]); a.set_editor_property("bone", p["bone"])
        a.set_editor_property("offset", unreal.Vector(*p["offset"]))
        a.set_editor_property("rotation", unreal.Rotator(*p.get("rotation", [0, 0, 0])))
        sz = p["size"]
        a.set_editor_property("size", unreal.Vector(sz[0], sz[1] * scale, sz[2] * scale))
        a.set_editor_property("health", 1.0)
        out.append(a)
    d.set_editor_property("armor_plates", out)
    d.set_editor_property("plates_follow_armor", True)
    d.set_editor_property("plate_color", color)
    d.set_editor_property("armor_chips_per_hit", 3)
    print("ARMORED", path.split("/")[-1], len(out), EAL.save_loaded_asset(d))

# Plated heavies (Tank and the like): a brighter, bigger weak point.
for path in [E + "Tank/DA_Enemy_Tank"]:
    d = unreal.load_asset(path)
    d.set_editor_property("weak_point_glow", 25.0)
    d.set_editor_property("weak_point_radius", 18.0)
    d.set_editor_property("armor_chips_per_hit", 4)
    print("TANK", EAL.save_loaded_asset(d))
