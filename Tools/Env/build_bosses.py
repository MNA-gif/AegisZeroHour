# GDD §8 / §6 / §7.5 Bosses: DA_Boss_* + BP_Boss_* (built from the enemy base assets). Idempotent. Run in the editor, PIE off.
import unreal, json, vibeue
EAL = unreal.EditorAssetLibrary
ENEMIES = "/Game/Aegis/Characters/Enemies/"
BOSSES = "/Game/Aegis/Characters/Bosses/"
LC = unreal.LinearColor
T = unreal.AegisBossAttackType

def cls(path):
    return unreal.load_asset(path).generated_class()

RUSHER = cls(ENEMIES + "Rusher/BP_Enemy_Rusher")
LEGION = cls(ENEMIES + "Ch5_Elite/GoldenLegionnaire/BP_Enemy_GoldenLegionnaire")
SERAPH = cls(ENEMIES + "Ch5_Elite/SeraphimKnight/BP_Enemy_SeraphimKnight")

def atk(t, tele=0.8, dmg=20.0, rad=300.0, cnt=3, rng=1200.0, cd=4.0, weak=0.0, spd=1800.0, col=None, add=None):
    a = unreal.AegisBossAttack()
    a.set_editor_property("type", t); a.set_editor_property("telegraph", tele); a.set_editor_property("damage", dmg)
    a.set_editor_property("radius", rad); a.set_editor_property("count", cnt); a.set_editor_property("range", rng)
    a.set_editor_property("cooldown", cd); a.set_editor_property("weak_window", weak); a.set_editor_property("speed", spd)
    if col: a.set_editor_property("color", col)
    if add: a.set_editor_property("add_class", add)
    return a

def phase(start, label, attacks, speed=1.0, dmg=1.0, interval=2.5, trans=1.5, adds=0, add_cls=None):
    p = unreal.AegisBossPhase()
    p.set_editor_property("start_fraction", start); p.set_editor_property("label", label)
    p.set_editor_property("speed_multiplier", speed); p.set_editor_property("damage_multiplier", dmg)
    p.set_editor_property("attack_interval", interval); p.set_editor_property("transition_seconds", trans)
    p.set_editor_property("attacks", attacks); p.set_editor_property("adds_on_start", adds)
    if add_cls: p.set_editor_property("add_class", add_cls)
    return p

ACID = LC(0.3, 1.0, 0.2, 1); ICE = LC(0.4, 0.8, 1.0, 1); RED = LC(1, 0.1, 0.05, 1); FIRE = LC(1, 0.5, 0.05, 1); GOLD = LC(1, 0.85, 0.3, 1)

# key, folder, base BP (folder/name under Enemies), name, title, health, base overrides, boss fields, phases
B = [
 ("Malik", "Elite/BP_Enemy_Elite", "Elite", 2500, "KAPTAN 'KANCA' MALIK", "LIMANIN SAHIBI", {}, {"max_adds": 4}, [
   phase(1.0, "FAZ 1", [atk(T.SHOTGUN_BURST, 0.4, 34, rng=800, cnt=3, cd=3.5), atk(T.HOOK, 0.8, cd=6.0, weak=1.5)], interval=2.0, adds=4, add_cls=RUSHER),
   phase(0.6, "FAZ 2 - KACIS TEKNESI PATLADI", [atk(T.HOOK, 0.8, cd=4.0, weak=1.5), atk(T.FUEL_THROW, 1.1, 14, rad=430, cd=6.0), atk(T.SHOTGUN_BURST, 0.35, 34, rng=800, cnt=4, cd=3.0)], speed=1.1, dmg=1.2, interval=1.6)]),
 ("Frost", "Tank/BP_Enemy_Tank", "Tank", 4000, "WARDEN FROST", "KRIYO TESIS SEFI", {}, {"max_adds": 4}, [
   phase(1.0, "FAZ 1 - LAZER IZGARASI", [atk(T.MORTAR_RAIN, 1.3, 22, rad=300, cnt=3, rng=700, cd=5.0, col=ICE), atk(T.SUMMON_ADDS, 1.0, cnt=2, cd=14.0, add=RUSHER)], interval=2.2),
   phase(0.7, "FAZ 2 - BUZ KALKANI", [atk(T.CHARGE, 0.9, 40, rng=1900, spd=2200, cd=5.5, weak=2.5), atk(T.GROUND_SLAM, 0.9, 30, rad=480, cd=5.0, col=ICE)], speed=1.1, interval=1.8),
   phase(0.35, "FAZ 3 - KRIYO FIRTINASI", [atk(T.CHARGE, 0.7, 45, rng=2200, spd=2600, cd=4.0, weak=2.5), atk(T.MORTAR_RAIN, 1.0, 24, rad=300, cnt=5, rng=900, cd=4.5, col=ICE)], speed=1.25, dmg=1.2, interval=1.4)]),
 ("Haddad", "Tank/BP_Enemy_Tank", "Tank", 5500, "RORKE HADDAD", "MATKAP-KOLOS", {}, {}, [
   phase(1.0, "FAZ 1 - MATKAP HUCUMU", [atk(T.CHARGE, 1.0, 45, rng=2300, spd=2400, cd=6.0, weak=2.0), atk(T.MORTAR_RAIN, 1.2, 26, rad=320, cnt=4, rng=900, cd=5.0, col=FIRE)], interval=2.0),
   phase(0.65, "FAZ 2 - KUMUN ALTINDA", [atk(T.GROUND_SLAM, 1.1, 50, rad=560, cd=5.5, weak=3.0, col=FIRE), atk(T.TELEPORT, 0.5, rad=1100, cd=6.0), atk(T.MORTAR_RAIN, 1.1, 26, rad=320, cnt=5, rng=1100, cd=5.0, col=FIRE)], speed=1.1, interval=1.7),
   phase(0.30, "FAZ 3 - KOKPIT ACIK", [atk(T.GROUND_SLAM, 0.9, 55, rad=600, cd=4.0, weak=4.0, col=FIRE), atk(T.MORTAR_RAIN, 0.9, 28, rad=340, cnt=6, rng=1200, cd=4.0, col=FIRE)], speed=1.25, dmg=1.25, interval=1.3)]),
 ("Kastor", "Tank/BP_Enemy_Tank", "Tank", 3000, "KASTOR VE POLLUKS", "IKIZ MUHAFIZLAR", {}, {"twin": True}, [
   phase(1.0, "FAZ 1", [atk(T.CHARGE, 0.7, 30, rng=1600, spd=2000, cd=5.0, weak=1.2), atk(T.GROUND_SLAM, 0.8, 28, rad=360, cd=4.5, col=ACID)], interval=1.6, trans=0.0),
   phase(0.5, "FAZ 2 - YER DEGISTIRME", [atk(T.TELEPORT, 0.5, rad=900, cd=5.0), atk(T.CHARGE, 0.6, 32, rng=1700, spd=2100, cd=4.0, weak=1.2)], speed=1.1, interval=1.4, trans=1.2),
   phase(0.2, "FAZ 3", [atk(T.CHARGE, 0.5, 34, rng=1800, spd=2300, cd=3.0, weak=1.0), atk(T.GROUND_SLAM, 0.7, 30, rad=400, cd=3.5, col=ACID)], speed=1.2, interval=1.0, trans=0.8)]),
 ("Polluks", "GlassCannon/BP_Enemy_GlassCannon", "GlassCannon", 3000, "KASTOR VE POLLUKS", "IKIZ MUHAFIZLAR", {}, {"twin": True}, [
   phase(1.0, "FAZ 1", [atk(T.MORTAR_RAIN, 1.2, 26, rad=300, cnt=3, rng=700, cd=4.5, col=ACID)], interval=2.0, trans=0.0),
   phase(0.5, "FAZ 2 - YER DEGISTIRME", [atk(T.TELEPORT, 0.5, rad=1000, cd=5.0), atk(T.MORTAR_RAIN, 1.0, 26, rad=300, cnt=4, rng=800, cd=4.0, col=ACID), atk(T.SHOTGUN_BURST, 0.4, 24, rng=700, cnt=3, cd=4.0)], speed=1.1, interval=1.6, trans=1.2),
   phase(0.2, "FAZ 3", [atk(T.MORTAR_RAIN, 0.8, 28, rad=320, cnt=5, rng=900, cd=3.0, col=ACID)], speed=1.2, interval=1.2, trans=0.8)]),
 ("Vural", "Tank/BP_Enemy_Tank", "Tank", 6000, "KOMUTAN VURAL", "KARA KURT", {}, {"ends_overdrive": True, "max_adds": 4}, [
   phase(1.0, "FAZ 1 - JET-DASH", [atk(T.CHARGE, 0.6, 38, rng=2200, spd=3000, cd=4.5, weak=1.0), atk(T.SHOTGUN_BURST, 0.5, 14, rng=1800, cnt=18, cd=6.0, weak=0.0)], speed=1.2, interval=1.4),
   phase(0.6, "FAZ 2 - ELIT MUHAFIZLAR", [atk(T.GROUND_SLAM, 0.9, 40, rad=620, cd=6.0, col=RED), atk(T.SUMMON_ADDS, 1.0, cnt=4, cd=20.0, add=SERAPH if False else LEGION), atk(T.MORTAR_RAIN, 1.0, 30, rad=280, cnt=6, rng=700, cd=5.0)], speed=1.2, dmg=1.1, interval=1.5, adds=4, add_cls=LEGION),
   phase(0.25, "FAZ 3 - VAHSI", [atk(T.CHARGE, 0.45, 45, rng=2400, spd=3400, cd=2.5, weak=0.8), atk(T.SHOTGUN_BURST, 0.4, 16, rng=1600, cnt=14, cd=3.5)], speed=1.5, dmg=1.3, interval=0.9)]),
 ("Sterling", "Tank/BP_Enemy_Tank", "Tank", 12000, "VICTOR STERLING", "SERAPHIM-01", {}, {"max_adds": 6}, [
   phase(1.0, "FAZ 1 - MELEK", [atk(T.GROUND_SLAM, 1.0, 45, rad=700, cd=5.0, col=GOLD), atk(T.MORTAR_RAIN, 1.1, 28, rad=300, cnt=6, rng=1000, cd=5.0, col=GOLD), atk(T.SUMMON_ADDS, 1.0, cnt=4, cd=18.0, add=LEGION)], interval=1.8, adds=4, add_cls=LEGION),
   phase(0.66, "FAZ 2 - YUKSELIS", [atk(T.CHARGE, 0.8, 50, rng=2600, spd=2800, cd=5.0, weak=1.5), atk(T.TELEPORT, 0.6, rad=1400, cd=5.0), atk(T.MORTAR_RAIN, 0.9, 30, rad=320, cnt=8, rng=1400, cd=4.0, col=GOLD)], speed=1.15, dmg=1.1, interval=1.5, adds=4, add_cls=LEGION),
   phase(0.33, "FAZ 3 - DUSUS", [atk(T.GROUND_SLAM, 0.8, 60, rad=800, cd=4.0, weak=2.0, col=GOLD), atk(T.CHARGE, 0.6, 55, rng=2800, spd=3000, cd=4.0, weak=1.5), atk(T.MORTAR_RAIN, 0.8, 32, rad=340, cnt=9, rng=1500, cd=3.5, col=GOLD)], speed=1.3, dmg=1.25, interval=1.1)]),
]

if not EAL.does_directory_exist(BOSSES):
    EAL.make_directory(BOSSES)
for key, base_path, base, hp, name, title, data_over, boss_over, phases in B:
    D = BOSSES + key + "/"
    if not EAL.does_directory_exist(D):
        EAL.make_directory(D)
    bf, bn = base_path.split("/")
    SRC = ENEMIES + bf + "/"
    for src, dst in [("DA_Vitals_" + base, "DA_Vitals_" + key), ("DA_Enemy_" + base, "DA_Enemy_" + key), ("BP_Enemy_" + base, "BP_Boss_" + key)]:
        if not EAL.does_asset_exist(D + dst) and not unreal.load_asset(D + dst):
            EAL.duplicate_asset(SRC + src, D + dst)
    boss = unreal.load_asset(D + "DA_Boss_" + key)
    if not boss:
        boss = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_Boss_" + key, D.rstrip("/"), unreal.AegisBossData, unreal.DataAssetFactory())
    boss.set_editor_property("boss_name", unreal.Text(name)); boss.set_editor_property("title", unreal.Text(title))
    boss.set_editor_property("phases", phases)
    for k, v in boss_over.items():
        boss.set_editor_property({"twin": "twin"}.get(k, k), v)
    EAL.save_loaded_asset(boss)
    vit = unreal.load_asset(D + "DA_Vitals_" + key)
    vit.set_editor_property("max_health", float(hp)); vit.set_editor_property("max_armor", 0.0)
    vit.set_editor_property("armor_plate_count", 0)
    EAL.save_loaded_asset(vit)
    da = unreal.load_asset(D + "DA_Enemy_" + key)
    da.set_editor_property("vitals", vit)
    da.set_editor_property("boss", boss)
    da.set_editor_property("elite", False)
    da.set_editor_property("can_be_staggered", False)
    da.set_editor_property("can_be_glory_killed", False)
    da.set_editor_property("hit_knockback", 0.0)
    da.set_editor_property("corpse_life_span", 12.0)
    for k, v in data_over.items():
        da.set_editor_property(k, v)
    EAL.save_loaded_asset(da)
    bp = unreal.load_asset(D + "BP_Boss_" + key)
    gen = bp.generated_class().get_path_name()
    cdo = gen.replace("BP_Boss_%s_C" % key, "Default__BP_Boss_%s_C" % key)
    vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties",
                     {"instance": {"refPath": cdo}, "values": json.dumps({"EnemyData": D + "DA_Enemy_%s.DA_Enemy_%s" % (key, key)})})
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp)
    print("BOSS:", key, hp, len(phases))
