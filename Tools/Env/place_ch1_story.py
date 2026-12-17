# GDD §7.1 Chapter 1 · story lines, the Breacher reward and the world KillZ on L_Ch1_RustyRain (Emrecan 17.12.2026).
#  - AAegisStoryTrigger: opening briefing (on start), the empty cell ("Geç kaldık"), after Malik: his last words,
#    the suppressor failure and Emre's arrival on the jetty (GDD §7.1 tempo table, played as subtitles).
#  - AAegisWeaponPickup: M1014-X Breacher on the jetty once Malik is dead (GDD §7.1 Ganimet).
#  - KillZ -2500 (the dry dock floor is -600, the sea bed -320): walking off the sea bed now respawns (review 14.12 #2).
# Own actors are tagged "Ch1Story" (build_ch1_rusty_rain.py removes only "Ch1"): run this again after a rebuild.
import unreal

LEVEL = "/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain"
TAG = "Ch1Story"
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

les.load_level(LEVEL)
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        eas.destroy_actor(a)
malik = [a for a in eas.get_all_level_actors() if a.get_actor_label() == "F1_Pier_Boss_Malik"][0]


def tag(a, label):
    a.tags = [TAG]
    a.set_actor_label(label)
    a.set_folder_path("Story")
    return a


def story(x, y, z, extent, lines, label, wait_for=None, on_start=False):
    a = eas.spawn_actor_from_class(unreal.AegisStoryTrigger, unreal.Vector(x, y, z))
    a.trigger.set_box_extent(unreal.Vector(*extent))
    out = []
    for (sp, text, delay, dur) in lines:
        ln = unreal.AegisStoryLine()
        ln.set_editor_property("speaker", sp)
        ln.set_editor_property("text", text)
        ln.set_editor_property("delay", delay)
        ln.set_editor_property("duration", dur)
        out.append(ln)
    a.set_editor_property("lines", out)
    if wait_for:
        a.set_editor_property("wait_for_dead", wait_for)
    a.set_editor_property("play_on_start", on_start)
    return tag(a, "Ch1_Story_" + label)


story(-17600, 4000, 1300, (400, 400, 300), [
    ("Valkyrie", "Nöral bağ kuruldu. Tüm sistemler çevrimiçi.", 1.0, 3.0),
    ("Vural", "Dinle Kaelen, o şerefsiz kaçakçılar Kerem'i 4 numaralı kuru havuzun arkasındaki ofis bloğuna tıkmış.", 0.8, 5.0),
    ("Vural", "Ne bok yiyorlarsa acele et. Limanı başlarına yık, ama Kerem'in kılına zarar gelmesin. Hadi, göster kendini.", 0.2, 5.0),
    ("Kaelen", "Anlaşıldı.", 0.4, 2.0)], "Briefing", on_start=True)

story(14700, -1000, 150, (280, 580, 250), [
    ("Kaelen", "Geç kaldık.", 1.2, 2.5),
    ("Vural", "Siktir! Liman şefi kaçış teknesine gidiyor. Yakala o herifi Kaelen, Kerem'in nerede olduğunu bilen tek kişi o!", 0.8, 5.0)],
    "EmptyCell")

story(23300, -1100, 150, (500, 1400, 400), [
    ("Malik", "Siktir git! Hiçbir şey bilmiyorum!", 0.6, 2.5),
    ("Malik", "Ben sadece paketi taşıdım! Paket... paket kendi yürüdü be!", 0.4, 3.5),
    ("Malik", "Tamam! TAMAM! Helios! Bir saat önce aldılar! Sibirya... yeraltında bir kriyo tesisi... Yemin ederim bu kadar!", 0.4, 5.0),
    ("Valkyrie", "Susturucu modülü arızalı.", 1.5, 3.0),
    ("Emre", "Operasyon uzmanı Emre Soylu, emrinizdeyim kom- şey, abi! Ya da... nasıl hitap etmem gerekiyorsa.", 2.0, 5.0),
    ("Vural", "Yanına taze kan verdim Kaelen. Emre sistem kırmada iyidir. Sibirya'ya uçuyorsunuz, bu piçlerin izini kaybetmeyin.", 0.6, 5.5)],
    "AfterMalik", wait_for=malik)

w = eas.spawn_actor_from_class(unreal.AegisWeaponPickup, unreal.Vector(24300, -1100, 120))
w.set_editor_property("weapon", unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_Breacher"))
w.set_editor_property("mode", unreal.AegisWeaponPickupMode.AFTER_BOSS)
w.set_editor_property("reward_boss", malik)
tag(w, "Ch1_Weapon_Breacher_FromMalik")

ew = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
ws = ew.get_world_settings() if hasattr(ew, "get_world_settings") else [a for a in eas.get_all_level_actors() if isinstance(a, unreal.WorldSettings)][0]
ws.set_editor_property("kill_z", -2500.0)
les.save_current_level()
print("CH1 STORY PLACED: 3 story triggers, Breacher after Malik, KillZ -2500")
