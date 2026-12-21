# GDD §18.2 Boss intro · fills DA_Boss_*: intro beats (montages, sounds, the ground impact) and the impact FX (Karahan 21.12.2026).
# The camera move, timing and framing defaults live in UAegisBossData. Re-runnable. Run with PIE stopped.
import unreal

EAL = unreal.EditorAssetLibrary
BOSS = "/Game/Aegis/Characters/Bosses/%s/"
FROST = BOSS % "Frost" + "Tripo/"
SFX = "/Game/Aegis/Audio/SFX/"


def load(p):
    a = unreal.load_asset(p)
    if a is None:
        print("MISSING:", p)
    return a


def beat(time, montage=None, sound=None, impact=False, rate=1.0, volume=1.0, pitch=1.0, start=0.0):
    b = unreal.AegisBossIntroBeat()
    b.set_editor_property("time", time)
    b.set_editor_property("montage", load(montage) if isinstance(montage, str) else montage)
    b.set_editor_property("sound", load(sound) if sound else None)
    b.set_editor_property("impact", impact)
    b.set_editor_property("play_rate", rate)
    b.set_editor_property("start_at", start)
    b.set_editor_property("volume", volume)
    b.set_editor_property("pitch", pitch)
    return b


# The last beat is the impact: the short cut (second try) plays only that one.
# Malik drops onto the pier, gets up with the shotgun on his shoulder and takes aim (Murdock's LevelStart, landing at 0.3 s).
MALIK = BOSS % "Malik" + "Tripo/"
BEATS = {
    "Malik": lambda: [beat(0.15, None, SFX + "SFX_Chain_Windup", volume=1.3, pitch=0.8),
                      beat(1.25, None, SFX + "SFX_Chain_Hit", volume=1.5, pitch=0.7),
                      beat(1.25, MALIK + "AM_Malik_LevelStart_Tripo", SFX + "Explosion/SFX_Explosion_Big", True, volume=0.8, pitch=0.6, start=0.28)],
    "Frost": lambda: [beat(0.35, FROST + "AM_Emote_Master_ShieldBang_T3_Tripo", SFX + "SFX_Slam_Hydraulic", volume=1.2, pitch=0.8),
                      beat(1.95, None, SFX + "Ch2/SFX_Ice_Shatter", volume=1.4, pitch=0.8),
                      beat(1.95, None, SFX + "Ch2/SFX_Steam_Hiss", volume=1.0),
                      beat(2.0, FROST + "AM_Steel_Ability_Shield_Deploy_Tripo", SFX + "Explosion/SFX_Explosion_Big", True, volume=0.8, pitch=0.6, rate=0.06)],   # slow: he holds the stance in the close-up
}

CARD_TIME = {"Malik": 1.6}          # default 2.0 s: the card comes in with the impact / as he gets up
DROP = {"Malik": 1100.0}
LOOK = {"Frost": {"intro_end_distance": 2.8, "intro_key_light": 240.0}}    # white armour, wide shoulders
NAMES = {"Malik": ("KAPTAN 'KANCA' MALİK", "LİMANIN SAHİBİ"), "Frost": ("WARDEN FROST", "BEYAZ SESSİZLİĞİN BEKÇİSİ")}


def generic(boss):
    d = load(BOSS % boss + "DA_Enemy_" + boss)
    return [beat(1.0, d.get_editor_property("telegraph_montage")),
            beat(2.0, d.get_editor_property("strike_montage"), SFX + "Explosion/SFX_Explosion_Big", True, volume=0.8, pitch=0.6)]


for boss in ("Malik", "Frost", "Haddad", "Kastor", "Polluks", "Vural", "Sterling"):
    da = load(BOSS % boss + "DA_Boss_" + boss)
    beats = BEATS[boss]() if boss in BEATS else generic(boss)
    da.set_editor_property("intro_beats", beats)
    da.set_editor_property("intro_drop_height", DROP.get(boss, 0.0))
    da.set_editor_property("intro_card_time", CARD_TIME.get(boss, 2.0))
    for k, v in LOOK.get(boss, {}).items():
        da.set_editor_property(k, v)
    if boss in NAMES:
        da.set_editor_property("boss_name", unreal.Text(NAMES[boss][0]))
        da.set_editor_property("title", unreal.Text(NAMES[boss][1]))
    da.set_editor_property("intro_impact_fx", load("/Game/Aegis/Data/DA_SlamFX"))
    print("MODIFIED:", da.get_name(), len(beats), "beats", [round(b.montage.get_play_length(), 2) if b.montage else None for b in beats],
          "|", da.get_editor_property("boss_name"), "-", da.get_editor_property("title"), EAL.save_loaded_asset(da))

hud = load("/Game/Aegis/UI/DA_HUD")
hud.set_editor_property("card_font", load("/Engine/EngineFonts/Roboto"))
print("MODIFIED: DA_HUD", EAL.save_loaded_asset(hud))
