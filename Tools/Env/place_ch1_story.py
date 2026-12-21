# GDD §7.1 Chapter 1 · story lines, the Breacher reward and the world KillZ on L_Ch1_RustyRain (Emrecan 17.12.2026).
#  - AAegisStoryTrigger: opening briefing (on start), the empty cell ("Geç kaldık"), after Malik: his last words,
#    the suppressor failure (GDD §7.1 tempo table, played as subtitles).
#  - AAegisHelipadScene (Nebil 20.12.2026): the evac helicopter lands, Emre jumps out and reports, Vural on the radio,
#    cut to Vural's message, chapter report (DA_HelipadScene_Ch1; the chapter exit waits for it).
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

# Emre's arrival and Vural's radio line moved to the helipad scene below (Nebil 20.12.2026).
after_malik = story(23300, -1100, 150, (500, 1400, 400), [
    ("Malik", "Siktir git! Hiçbir şey bilmiyorum!", 0.6, 2.5),
    ("Malik", "Ben sadece paketi taşıdım! Paket... paket kendi yürüdü be!", 0.4, 3.5),
    ("Malik", "Tamam! TAMAM! Helios! Bir saat önce aldılar! Sibirya... yeraltında bir kriyo tesisi... Yemin ederim bu kadar!", 0.4, 5.0),
    ("Valkyrie", "Susturucu modülü arızalı.", 1.5, 3.0)],
    "AfterMalik", wait_for=malik)

w = eas.spawn_actor_from_class(unreal.AegisWeaponPickup, unreal.Vector(24300, -1100, 120))
w.set_editor_property("weapon", unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_Breacher"))
w.set_editor_property("mode", unreal.AegisWeaponPickupMode.AFTER_BOSS)
w.set_editor_property("reward_boss", malik)
tag(w, "Ch1_Weapon_Breacher_FromMalik")

# GDD §7.1 "Bölüm geçiş ara sahnesi": the evac helicopter (MH-6, Fab, Hephaestus Studio) lands on the helipad, Emre jumps
# out and reports, Vural on the radio, cut to Vural's message, then the chapter report (AAegisHelipadScene, Nebil 20.12.2026).
DA_PATH = "/Game/Aegis/Data/Story/DA_HelipadScene_Ch1"
if unreal.EditorAssetLibrary.does_asset_exist(DA_PATH):
    da = unreal.load_asset(DA_PATH)
else:
    fac = unreal.DataAssetFactory()
    fac.set_editor_property("data_asset_class", unreal.AegisHelipadSceneData)
    da = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_HelipadScene_Ch1", "/Game/Aegis/Data/Story", unreal.AegisHelipadSceneData, fac)
    print("CREATED:", DA_PATH)
MH6 = "/Game/Aegis/Vehicles/MH6/"
da.set_editor_property("body_mesh", unreal.load_asset(MH6 + "SM_MH6_Body"))
da.set_editor_property("main_rotor_mesh", unreal.load_asset(MH6 + "SM_MH6_MainRotor"))
da.set_editor_property("rotor_hub_mesh", unreal.load_asset(MH6 + "SM_MH6_RotorHub"))
da.set_editor_property("tail_rotor_mesh", unreal.load_asset(MH6 + "SM_MH6_TailRotor"))
da.set_editor_property("emre_class", unreal.load_asset("/Game/Aegis/Characters/Companions/Emre/BP_Emre").generated_class())
da.set_editor_property("slip_montage", unreal.load_asset("/Game/Aegis/Characters/Enemies/Support/Tripo/AM_Support_GloryHit_Back_Tripo"))
# The scene actor faces +Y (nose north): the open right-hand cabin faces the jetty the player comes from (-X).
da.set_editor_property("door_offset", unreal.Vector(30, 110, 120))
da.set_editor_property("jump_velocity", unreal.Vector(0, 420, 250))
da.set_editor_property("approach_offset", unreal.Vector(2500, -5000, 2600))   # over the sea, ahead-left of the jetty
lines = []
for (sp, text, delay, dur) in [
        ("Emre", "Operasyon uzmanı Emre Soylu, emrinizdeyim kom- şey, abi! Ya da... nasıl hitap etmem gerekiyorsa.", 1.0, 5.0),
        ("Vural", "Yanına taze kan verdim Kaelen. Emre sistem kırmada iyidir. Sibirya'ya uçuyorsunuz, bu piçlerin izini kaybetmeyin.", 0.6, 5.5)]:
    ln = unreal.AegisStoryLine()
    ln.set_editor_property("speaker", sp)
    ln.set_editor_property("text", text)
    ln.set_editor_property("delay", delay)
    ln.set_editor_property("duration", dur)
    lines.append(ln)
da.set_editor_property("lines", lines)
da.set_editor_property("cut_message", "Yemi yuttular. Sibirya'yı hazırlayın.")
da.set_editor_property("cut_sent", "[ GÖNDERİLDİ ]")
unreal.EditorAssetLibrary.save_loaded_asset(da)

exit_actor = [a for a in eas.get_all_level_actors() if a.get_actor_label() == "F2_Helipad_ChapterExit"][0]
scene = eas.spawn_actor_from_class(unreal.AegisHelipadScene, unreal.Vector(25750, -950, 20), unreal.Rotator(0, 0, 90))
scene.set_editor_property("data", da)
scene.set_editor_property("chapter_exit", exit_actor)
scene.set_editor_property("wait_for_dead", malik)
scene.set_editor_property("wait_for_story", after_malik)
# Start on the jetty past the Breacher, so the helicopter is in sight while the player walks out.
scene.trigger.set_world_location(unreal.Vector(24100, -1100, 150), False, False)
scene.trigger.set_box_extent(unreal.Vector(300, 500, 300))
tag(scene, "Ch1_Story_HelipadScene")

ew = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
ws = ew.get_world_settings() if hasattr(ew, "get_world_settings") else [a for a in eas.get_all_level_actors() if isinstance(a, unreal.WorldSettings)][0]
ws.set_editor_property("kill_z", -2500.0)
les.save_current_level()
print("CH1 STORY PLACED: 3 story triggers, helipad scene, Breacher after Malik, KillZ -2500")
