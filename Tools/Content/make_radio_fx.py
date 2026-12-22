# Radio voice: SEC_Radio (high-pass 450 Hz -> low-pass 3000 Hz -> soft wave-shaper drive) on the VO_Vural_* waves; rows with "radio": false in vo_lines.json are spoken face to face and get none.
# Re-runnable. Run in the editor: exec(open(R + "Tools/Content/make_radio_fx.py", encoding="utf-8").read())
import json, unreal

DIR = "/Game/Aegis/Audio/Mix"
tools = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary


def preset(name, cls, settings):
    path = DIR + "/" + name
    a = unreal.load_asset(path) if eal.does_asset_exist(path) else None
    if not a:
        f = unreal.SoundSourceEffectFactory()
        f.set_editor_property("sound_effect_sourcepreset_class", cls)
        a = tools.create_asset(name, DIR, cls, f)
        print("CREATED:", path)
    a.set_editor_property("settings", settings)   # set_settings alone does not write the stored settings
    a.set_settings(settings)
    eal.save_asset(path, only_if_is_dirty=False)
    return a


def filt(kind, hz, q):
    s = unreal.SourceEffectFilterSettings()
    s.set_editor_property("filter_type", kind)
    s.set_editor_property("cutoff_frequency", hz)
    s.set_editor_property("filter_q", q)
    s.set_editor_property("filter_circuit", unreal.SourceEffectFilterCircuit.STATE_VARIABLE)
    return s


hp = preset("SEP_Radio_HighPass", unreal.SourceEffectFilterPreset, filt(unreal.SourceEffectFilterType.HIGH_PASS, 450.0, 1.2))
lp = preset("SEP_Radio_LowPass", unreal.SourceEffectFilterPreset, filt(unreal.SourceEffectFilterType.LOW_PASS, 3000.0, 1.4))
ws = unreal.SourceEffectWaveShaperSettings()
ws.set_editor_property("amount", 2.5)
ws.set_editor_property("output_gain_db", 2.0)
drive = preset("SEP_Radio_Drive", unreal.SourceEffectWaveShaperPreset, ws)

path = DIR + "/SEC_Radio"
chain = unreal.load_asset(path) if eal.does_asset_exist(path) else None
if not chain:
    chain = tools.create_asset("SEC_Radio", DIR, unreal.SoundEffectSourcePresetChain, unreal.SoundSourceEffectChainFactory())
    print("CREATED:", path)
entries = []
for p in (hp, lp, drive):
    e = unreal.SourceEffectChainEntry()
    e.set_editor_property("preset", p)
    entries.append(e)
chain.set_editor_property("chain", entries)
eal.save_asset(path, only_if_is_dirty=False)

face = {l["asset"] for l in json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/vo_lines.json", encoding="utf-8")) if l.get("radio") is False}
n = 0
for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path("/Game/Aegis/Audio/VO/Vural"):
    w = a.get_asset()
    if isinstance(w, unreal.SoundWave):
        w.set_editor_property("source_effect_chain", None if str(a.asset_name) in face else chain)
        eal.save_asset(str(a.package_name), only_if_is_dirty=False)
        n += str(a.asset_name) not in face
print("MODIFIED: SEC_Radio on", n, "Vural waves")
