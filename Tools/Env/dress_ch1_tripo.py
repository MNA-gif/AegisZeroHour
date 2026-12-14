# Art pass (Emrecan 14.12.2026) · docs/art/ART_PIPELINE.md §3
# Dresses the Chapter 1 grey box with the Tripo props WITHOUT changing gameplay:
# every matched grey box piece keeps its collision / navmesh but is hidden in game and editor,
# and a collision-free Tripo mesh is fitted to its bounds (folder "TripoDressing", tag "TripoDressing").
# Re-runnable: old dressing is removed first. Undo: run with UNDO = True (grey box visible again).
# Run in the editor with L_Ch1_RustyRain open:
#   exec(open(r"<project>/Tools/Env/dress_ch1_tripo.py", encoding="utf-8").read())

import unreal

UNDO = globals().get("UNDO", False)
LEVEL = "/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain"
T = "/Game/Aegis/Environment/Port/Tripo/"

# label part -> Tripo mesh (first match wins)
SWAP = [
    ("Crushed_LandingPad", None),                 # flattened containers stay grey box
    ("EscapeBoat_StandIn", T + "SM_Port_EscapeBoat"),
    ("_FuelTanker_", T + "SM_Port_FuelTanker"),
    ("_Container_", T + "SM_Port_Container_40ft"),
    ("FreightCar_", T + "SM_Port_Container_40ft"),
    ("Barrel_Explosive", T + "SM_Port_FuelBarrel"),
    ("Camp_FireBarrel", T + "SM_Port_FuelBarrel"),
    ("_Table_", T + "SM_Port_InterrogationTable"),  # GDD §3.3 L1: table, 2 chairs, coffee + half tea
]
HIDE_ONLY = ["Cup_Coffee", "Cup_Tea"]               # part of the Tripo table set
EXTRA = [  # (mesh, location, yaw, target size cm) dressing with no grey box piece
    (T + "SM_Port_CraneCabin", (-4500, -2000, 520), 0, 320),
]

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if unreal.EditorLevelLibrary.get_editor_world().get_path_name().split(".")[0] != LEVEL:
    les.load_level(LEVEL)


def _size(mesh):
    b = mesh.get_bounding_box()
    return b.max - b.min


def _fit(src, mesh):
    """Spawn mesh where src is, rotated to the same long axis and scaled to src's bounds."""
    sm = src.static_mesh_component.static_mesh
    so = _size(sm) * src.get_actor_scale3d()
    st = _size(mesh)
    rot = src.get_actor_rotation()
    if (so.x >= so.y) != (st.x >= st.y):
        rot = unreal.Rotator(rot.roll, rot.pitch, rot.yaw + 90)
        st = unreal.Vector(st.y, st.x, st.z)
    scale = unreal.Vector(so.x / max(st.x, 1), so.y / max(st.y, 1), so.z / max(st.z, 1))
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, src.get_actor_location(), rot)
    a.static_mesh_component.set_static_mesh(mesh)
    a.set_actor_scale3d(scale)
    o1, _ = src.get_actor_bounds(False)
    o2, _ = a.get_actor_bounds(False)
    a.set_actor_location(a.get_actor_location() + (o1 - o2), False, False)
    return a


def _decor(a, label):
    c = a.static_mesh_component
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("can_ever_affect_navigation", False)
    c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    a.set_actor_label("TripoDressing_" + label)
    a.set_folder_path("TripoDressing")
    a.tags = [unreal.Name("TripoDressing")]


def _show(src, visible):
    c = src.static_mesh_component
    c.set_visibility(visible)
    c.set_hidden_in_game(not visible)
    c.set_cast_shadow(visible)


# remove old dressing, show grey box again
for a in eas.get_all_level_actors():
    if unreal.Name("TripoDressing") in a.tags:
        eas.destroy_actor(a)
for a in eas.get_all_level_actors():
    if unreal.Name("TripoHiddenGreyBox") in a.tags:
        _show(a, True)
        a.tags = [t for t in a.tags if t != unreal.Name("TripoHiddenGreyBox")]

made = 0
if not UNDO:
    for src in eas.get_all_level_actors():
        if not isinstance(src, unreal.StaticMeshActor):
            continue
        label = src.get_actor_label()
        target = next((m for key, m in SWAP if key in label), "none")
        hide = any(k in label for k in HIDE_ONLY)
        if target == "none" and not hide:
            continue
        if target:
            mesh = unreal.load_asset(target)
            if mesh:
                _decor(_fit(src, mesh), label)
                made += 1
        if target or hide:
            _show(src, False)
            src.tags = list(src.tags) + [unreal.Name("TripoHiddenGreyBox")]
    for path, loc, yaw, size in EXTRA:
        mesh = unreal.load_asset(path)
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(0, 0, yaw))
        a.static_mesh_component.set_static_mesh(mesh)
        s = _size(mesh)
        a.set_actor_scale3d(unreal.Vector(1, 1, 1) * (size / max(s.x, s.y, 1)))
        _decor(a, path.split("/")[-1])
        made += 1

les.save_current_level()
print("TRIPO dressing: %d actors%s" % (made, " (undo)" if UNDO else ""))
