# Chapter 4 "Neon Abattoir" (with the folded Chapter 5): boss numbers and names, arena waves. Run after build_bosses.py / setup_boss_intro.py.
# Re-runnable, PIE stopped. Nebil 22.12.2026: twins without the revival bond.
import unreal

EAL, L = unreal.EditorAssetLibrary, unreal.load_asset
B, SFX = "/Game/Aegis/Characters/Bosses/%s/", "/Game/Aegis/Audio/SFX/"
PLAY = globals().get("CH4_STEPS", ("bosses",))


def props(a, **k):
    for n, v in k.items(): a.set_editor_property(n, v)
    return a


def line(text, delay, seconds, angle, orbit=8.0, dist=190.0, height=70.0):
    return props(unreal.AegisBossDeathLine(), text=unreal.Text(text), delay=delay, duration=seconds, cam_angle=angle, cam_orbit=orbit, cam_distance=dist, cam_height=height)


def beat(time, montage=None, sound=None, impact=False, volume=1.0, pitch=1.0):
    return props(unreal.AegisBossIntroBeat(), time=time, montage=montage, sound=L(SFX + sound) if sound else None, impact=impact, volume=volume, pitch=pitch)


def bosses():
    hp = {"Kastor": 2400.0, "Polluks": 2200.0, "Vural": 11000.0}
    for n, v in hp.items(): a = L(B % n + "DA_Vitals_" + n); a.set_editor_property("max_health", v); EAL.save_loaded_asset(a)
    for n in ("Kastor", "Polluks"):
        d = L(B % n + "DA_Boss_" + n); e = L(B % n + "DA_Enemy_" + n)
        props(d, boss_name=unreal.Text("KASTOR VE POLLUKS"), title=unreal.Text("VENN'İN İKİZ MUHAFIZLARI"), twin_revive_window=0.0, engage_radius=0.0, intro_drop_height=620.0, intro_seconds=3.6, intro_card_time=1.4,
              intro_beats=[beat(0.2, None, "Ch2/SFX_Steam_Hiss", volume=1.2), beat(1.25, e.get_editor_property("telegraph_montage") or e.get_editor_property("strike_montage"), "Explosion/SFX_Explosion_Big", True, 0.8, 0.6)])
        EAL.save_loaded_asset(d)
    # Vural: Emre already took his shield (scene before the fight), so he stands there in the open.
    d = L(B % "Vural" + "DA_Boss_Vural"); e = L(B % "Vural" + "DA_Enemy_Vural")
    names = ["FAZ 1 - KARA KURT", "FAZ 2 - ELİT MUHAFIZLAR", "FAZ 3 - KÖŞEYE SIKIŞTI"]; ph = list(d.get_editor_property("phases"))
    for p, n in zip(ph, names): p.set_editor_property("label", unreal.Text(n)); p.set_editor_property("kills_emre", False)
    ph[1].set_editor_property("adds_on_start", 3)
    props(d, boss_name=unreal.Text("KOMUTAN VURAL"), title=unreal.Text("KARA KURT"), phases=ph, engage_radius=0.0, max_adds=3, intro_seconds=2.6, intro_card_time=0.7, death_speaker="Vural",
          death_loop_montage=L(B % "Malik" + "Tripo/AM_Malik_Dying"), death_lines=[line("Hâlâ… anlamadın, değil mi…", 0.9, 3.4, 62.0, 10.0, 170.0, 60.0)], death_aim_wait=4.0,
          intro_beats=[beat(0.6, e.get_editor_property("telegraph_montage"), "SFX_Slam_Hydraulic", True, 1.2, 0.8)])
    EAL.save_loaded_asset(d); props(e, run_speed=520.0); EAL.save_loaded_asset(e)
    # Sterling (the final boss) comes from setup_seraphim.py.
    print("MODIFIED: bosses", hp)


def dome():
    """The Angel Relay's shield had no material and stood in the gallery as a black ball. Same see-through shield as Chapter 3, in gold."""
    a = L("/Game/Aegis/Characters/Enemies/Ch5_Elite/AngelRelay/DA_Enemy_AngelRelay"); sp = a.get_editor_property("special")
    props(sp, dome_material=L("/Game/Aegis/Environment/Desert/Dig/M_ShieldDome"), dome_color=unreal.LinearColor(1.0, 0.72, 0.3, 1.0), dome_radius=620.0); a.set_editor_property("special", sp); EAL.save_loaded_asset(a); print("MODIFIED: Angel Relay dome")


if "bosses" in PLAY: bosses(); dome()
