import unreal
# GDD §18.4 Night sky · opens the Z6 boss yard of L_Ch2_WhiteSilence to the sky. The yard is designed "open to the sky" (dress_ch2_world.py),
# but the snow ground of dress_ch2_exterior.py ran across it as a lid at z -25. The tiles over the opening are hidden without collision
# (kept, tag YardOpening), so UNDO = True brings them back. Safe to run again. PIE stopped, L_Ch2_WhiteSilence open.

UNDO = globals().get("UNDO", False)
X0, X1, Y0, Y1 = 26000.0, 34000.0, -4000.0, 4000.0
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert world.get_name() == "L_Ch2_WhiteSilence", world.get_name()
n = 0
for a in eas.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor) or not a.actor_has_tag("Ch2Art") or str(a.get_folder_path()) != "Ch2Art/Surface":
        continue
    o, e = a.get_actor_bounds(False)
    if not (X0 < o.x < X1 and Y0 < o.y < Y1 and o.z > -200):
        continue
    c = a.static_mesh_component
    c.set_visibility(UNDO)
    c.set_hidden_in_game(not UNDO)
    c.set_cast_shadow(UNDO)
    c.set_collision_profile_name("BlockAll" if UNDO else "NoCollision")
    tags = [t for t in a.tags if str(t) != "YardOpening"]
    a.tags = tags if UNDO else tags + ["YardOpening"]
    n += 1
print("MODIFIED: %d snow tiles over the yard %s" % (n, "shown" if UNDO else "hidden"))
print("SAVED:", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
