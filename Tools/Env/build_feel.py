# GDD §4.3 / §4.2 Game feel · creates DA_FeelTuning (sounds + effects from the Lyra packs) and sets it on BP_AegisPlayer. Idempotent.
import unreal, json, vibeue
EAL = unreal.EditorAssetLibrary
PATH = "/Game/Aegis/Data/DA_FeelTuning"
if not EAL.does_asset_exist(PATH):
    f = unreal.DataAssetFactory() if hasattr(unreal, "DataAssetFactory") else None
    da = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_FeelTuning", "/Game/Aegis/Data", unreal.AegisFeelTuning, f)
    print("CREATED:", da)
da = unreal.load_asset(PATH)
S = "/Game/Audio/Sounds/"
snd = {
    "hit_sound": S + "Impacts/Lyra_Plyr_BulletImpact_01", "headshot_sound": S + "Impacts/Lyra_ImpactHeadshot_01",
    "kill_sound": "/Game/Aegis/Audio/SFX/Kill/SFX_Kill", "armor_hit_sound": S + "SFX/Lyra_MeleeImpact_01",
    "weak_point_sound": S + "SFX/Lyra_MeleeImpact_03", "dash_sound": S + "SFX/Lyra_Dash_01",
    "slide_sound": S + "SFX/Lyra_MeleeWhoosh_02", "double_jump_sound": S + "SFX/Lyra_JumpPad_Whoosh_01",
    "land_sound": S + "SFX/Lyra_MeleeImpact_02", "slam_sound": S + "Impacts/Lyra_EnemyDestroyed_01",
    "plate_break_sound": "/Game/Aegis/Audio/SFX/Kill/SFX_PlateBreak",   # both: Tools/Content/setup_kill_sound.py
}
for k, p in snd.items():
    a = unreal.load_asset(p)
    print(k, "OK" if a else "MISSING " + p)
    if a: da.set_editor_property(k, a)
E = "/Game/Effects/Particles/"
fx = {"dash_fx": E + "Environmental/NS_CharacterDash", "double_jump_fx": E + "Environmental/NS_JumpPad",
      "slam_fx": E + "Impacts/NS_ImpactConcrete"}
for k, p in fx.items():
    a = unreal.load_asset(p)
    print(k, "OK" if a else "MISSING " + p)
    if a: da.set_editor_property(k, a)
EAL.save_loaded_asset(da)

bp = unreal.load_asset("/Game/Aegis/Characters/Player/BP_AegisPlayer")
gen = bp.generated_class().get_path_name()
cdo = gen.replace("BP_AegisPlayer_C", "Default__BP_AegisPlayer_C")
print(vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties",
      {"instance": {"refPath": cdo}, "values": json.dumps({"FeelTuning": PATH + ".DA_FeelTuning"})}))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp)
print("feel set on player")
