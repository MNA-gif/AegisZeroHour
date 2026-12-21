# GDD §10 Sound - master output: /Game/Aegis/Audio/Mix/SUB_Master with a limiter (run in the editor, re-runnable).
# Not in GDD (Karahan 22.12.2026): without it a hit + head rip reached +2 dBFS and clipped. DefaultEngine.ini
# [/Script/Engine.AudioSettings] MasterSubmix points here (read at editor / game start).
import unreal

DIR = "/Game/Aegis/Audio/Mix"
EAL = unreal.EditorAssetLibrary


def make(name, cls, factory):
    path = DIR + "/" + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    print("CREATED:", path)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, DIR, cls, factory)


f = unreal.SoundSubmixEffectFactory()
f.set_editor_property("sound_effect_submix_preset_class", unreal.SubmixEffectDynamicsProcessorPreset)
fx = make("SEP_Master_Limiter", unreal.SubmixEffectDynamicsProcessorPreset, f)
s = fx.get_editor_property("settings")
for k, v in {"dynamics_processor_type": unreal.SubmixEffectDynamicsProcessorType.LIMITER, "peak_mode": unreal.SubmixEffectDynamicsPeakMode.PEAK,
             "link_mode": unreal.SubmixEffectDynamicsChannelLinkMode.PEAK, "look_ahead_msec": 6.0, "attack_time_msec": 1.0,
             # analog mode reacts too late: peaks still reached 0 dBFS. Digital at -6 dB: loudest moment -2.3 dBFS (22.12.2026).
             "analog_mode": False, "release_time_msec": 120.0, "threshold_db": -6.0, "knee_bandwidth_db": 3.0}.items():
    s.set_editor_property(k, v)
fx.set_editor_property("settings", s)
EAL.save_loaded_asset(fx)
sub = make("SUB_Master", unreal.SoundSubmix, unreal.SoundSubmixFactory())
sub.set_editor_property("submix_effect_chain", [fx])
EAL.save_loaded_asset(sub)
print("OK", [x.get_name() for x in sub.get_editor_property("submix_effect_chain")], fx.get_editor_property("settings").get_editor_property("threshold_db"))
