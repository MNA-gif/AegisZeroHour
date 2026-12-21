import unreal
# GDD §4.10 / §6.1 Weapons · feel pass (Karahan 21.12.2026, after play-testing: "near zero recoil, the first SMG fires
# too fast and does not kick, aiming is only a zoom, the weapon is held at a wrong angle").
# Not in GDD (values): recoil you control (kick up + random side, growing over a burst, settling back part way),
# spread that blooms while firing, aiming down the sights (the model's sight on the eye line), weapon held level.
#  - ViewRotation: Lyra meshes have the barrel on +Y; the old roll -10..-12 (about the mesh X = side axis) tilted the
#    barrel ~10 degrees up, which read as a canted, wrongly held gun. Now level (pitch / roll 0), slightly toed in.
#  - Wraith (GDD: 1100 RPM, "near zero recoil") -> 820 RPM with real recoil; damage 14 -> 18 keeps its damage per
#    second close (15400 -> 14760 per minute). User request (Karahan 21.12.2026), overrides GDD §6.1.
#  - SightOffset: the sight window / notch in model space (measured from the meshes' top profile, Tools/Env notes).
# Run with PIE stopped (data assets cannot be saved during PIE).

EAL = unreal.EditorAssetLibrary
DIR = "/Game/Aegis/Data/Weapons/DA_Weapon_"

# view: (offset, (pitch, yaw, roll)) ; aim: (sight offset, eye distance cm, raise time s)
WEAPONS = {
    "Wraith": dict(
        rpm=820.0, damage=18.0, spread_degrees=0.9,
        recoil_pitch=0.34, recoil_yaw=0.2, recoil_yaw_bias=0.12, recoil_ramp=0.05, recoil_ramp_max=1.6,
        recoil_kick_time=0.045, recoil_recovery_share=0.55, recoil_recovery_speed=9.0,
        spread_per_shot=0.16, spread_max=2.6, spread_recovery=7.0, aim_spread_multiplier=0.25, aim_recoil_multiplier=0.65,
        view_kick_back=2.2, view_kick_pitch=2.4, view_kick_recovery=14.0, view_kick_roll=1.4, view_kick_yaw=0.7,
        view=((54.0, 14.0, -15.5), (0.0, -92.0, 0.0)),
        aim=((0.0, 17.0, 9.0), 22.0, 0.15), aim_rotation=(0.0, -90.0, 0.0)),
    "Kodiak": dict(
        spread_degrees=0.6,
        recoil_pitch=1.25, recoil_yaw=0.35, recoil_yaw_bias=-0.1, recoil_ramp=0.08, recoil_ramp_max=1.5,
        recoil_kick_time=0.05, recoil_recovery_share=0.6, recoil_recovery_speed=12.0,
        spread_per_shot=0.25, spread_max=2.4, spread_recovery=6.0, aim_spread_multiplier=0.2, aim_recoil_multiplier=0.6,
        view_kick_back=3.2, view_kick_pitch=3.6, view_kick_recovery=12.0, view_kick_roll=1.8, view_kick_yaw=0.9,
        view=((56.0, 14.5, -16.0), (0.0, -92.0, 0.0)),
        aim=((0.0, 17.0, 9.0), 24.0, 0.2), aim_rotation=(0.0, -90.0, 0.0)),
    "Vektor": dict(
        recoil_pitch=0.6, recoil_yaw=0.25, recoil_yaw_bias=0.0, recoil_ramp=0.04, recoil_ramp_max=1.4,
        recoil_kick_time=0.04, recoil_recovery_share=0.6, recoil_recovery_speed=10.0,
        spread_per_shot=0.12, spread_max=1.8, spread_recovery=6.0,
        view_kick_back=2.0, view_kick_pitch=3.0, view_kick_recovery=14.0, view_kick_roll=1.2, view_kick_yaw=0.6,
        view=((46.0, 11.0, -11.5), (0.0, -93.0, 0.0)),
        aim=((0.0, -8.0, 5.8), 26.0, 0.14), aim_rotation=(0.0, -90.0, 0.0)),
    "Breacher": dict(
        recoil_pitch=2.6, recoil_yaw=0.7, recoil_yaw_bias=0.15, recoil_ramp=0.0, recoil_ramp_max=1.0,
        recoil_kick_time=0.06, recoil_recovery_share=0.75, recoil_recovery_speed=16.0,
        view_kick_back=5.5, view_kick_pitch=7.0, view_kick_recovery=10.0, view_kick_roll=3.0, view_kick_yaw=1.2,
        view=((52.0, 14.0, -15.0), (0.0, -92.0, 0.0)),
        aim=((0.0, 20.0, 8.9), 30.0, 0.18), aim_rotation=(0.0, -90.0, 0.0)),
    "ARC9": dict(
        recoil_pitch=0.9, recoil_yaw=0.3, recoil_kick_time=0.05, recoil_recovery_share=0.6, recoil_recovery_speed=10.0,
        view_kick_back=2.6, view_kick_pitch=3.2, view_kick_recovery=12.0, view_kick_roll=1.4, view_kick_yaw=0.8,
        view=((52.0, 14.0, -15.0), (0.0, -92.0, 0.0)),
        aim=((0.0, 20.0, 8.9), 30.0, 0.18), aim_rotation=(0.0, -90.0, 0.0)),
}


def rot(p, y, r):
    return unreal.Rotator(roll=r, pitch=p, yaw=y)


def run():
    for name, v in WEAPONS.items():
        d = unreal.load_asset(DIR + name)
        v = dict(v)
        (off, r) = v.pop("view")
        d.set_editor_property("view_offset", unreal.Vector(*off))
        d.set_editor_property("view_rotation", rot(*r))
        sight, eye, raise_time = v.pop("aim")
        d.set_editor_property("sight_offset", unreal.Vector(*sight))
        d.set_editor_property("aim_eye_distance", eye)
        d.set_editor_property("aim_raise_time", raise_time)
        d.set_editor_property("aim_rotation", rot(*v.pop("aim_rotation")))
        for k, val in v.items():
            d.set_editor_property(k, val)
        EAL.save_loaded_asset(d)
        print("MODIFIED:", DIR + name, "rpm", d.rpm, "recoil", d.recoil_pitch)


run()
