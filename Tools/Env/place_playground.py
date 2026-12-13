# Not in GDD (Karahan 13.12.2026: "8 düşman koy mape") · L_Test_Movement gets 5 more enemies next to the 3 test Rushers
# (8 in all, every role) around the slam area, to play glory kills, dismemberment and ground slams against.
# They carry the tag "Playground": the PIE test suites set aegis.Test.NoPlayground 1 so they remove themselves there.
# Run in the editor on L_Test_Movement (PIE stopped):
#   exec(open(r"<project>/Tools/Env/place_playground.py", encoding="utf-8").read())

import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert world.get_name() == "L_Test_Movement", "open L_Test_Movement first (now %s)" % world.get_name()

E = "/Game/Aegis/Characters/Enemies/"
# label, blueprint, x, y, yaw (facing the player start near the map centre)
ENEMIES = [
    ("Playground_Rusher_4", E + "Rusher/BP_Enemy_Rusher", -1500, -700, 30),
    ("Playground_Elite", E + "Elite/BP_Enemy_Elite", -1900, -1800, 45),
    ("Playground_Tank", E + "Tank/BP_Enemy_Tank", -2300, -400, 10),
    ("Playground_Support", E + "Support/BP_Enemy_Support", -2500, -1300, 25),
    ("Playground_GlassCannon", E + "GlassCannon/BP_Enemy_GlassCannon", 300, -2600, 100),
]

for a in EAS.get_all_level_actors():
    if a.actor_has_tag("Playground"):
        EAS.destroy_actor(a)
        print("REPLACED:", a.get_actor_label())

for label, bp, x, y, yaw in ENEMIES:
    cls = unreal.load_asset(bp).generated_class()
    # stand on the floor under the spot
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 2000), unreal.Vector(x, y, -500),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
    z = hit.to_tuple()[5].z if hit and hit.to_tuple()[0] else 0.0
    a = EAS.spawn_actor_from_class(cls, unreal.Vector(x, y, z + 95), unreal.Rotator(0, 0, yaw))
    a.set_actor_label(label)
    a.tags = list(a.tags) + ["Playground"]
    a.set_folder_path("Enemies/Playground")
    print("PLACED:", label, "at", round(x), round(y), round(z + 95))

LES.save_current_level()
print("saved; enemies on the map:", len([a for a in EAS.get_all_level_actors() if isinstance(a, unreal.AegisEnemyBase)]))
