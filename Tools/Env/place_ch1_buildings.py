# GDD §18.9 / §18.11 · dresses the walk-through buildings of Chapter 1 (Not in GDD, Karahan 22.12.2026): the Blender shells of
# Tools/Content/Models/Buildings on the customs hall, the port office and the pier gatehouse, and furniture at real size.
# The grey-box walls stay under them (collision, cover, navmesh). Everything placed here is in the folder "WorldPass/Buildings"
# (labels "BLD_*") and is replaced on a new run. Hidden old props carry the tag "BuildingSwapped" (they stay in the level).
# Run with L_Ch1_RustyRain open in the editor, PIE stopped, after Tools/Content/setup_ch1_buildings.py.
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
B = "/Game/Aegis/Environment/Buildings/"
FOLDER = "WorldPass/Buildings"
V = unreal.Vector

SHELLS = [  # mesh, origin, solid
    ("SM_Bld_CustomsOut", (7950, -3800, 0), False), ("SM_Bld_CustomsIn", (7950, -3800, 0), False), ("SM_Bld_OfficeOut", (14000, -1000, 0), False),
    ("SM_Bld_OfficeTop", (14000, -1000, 0), True), ("SM_Bld_OfficeIn", (14000, -1000, 0), False), ("SM_Bld_Gatehouse", (19600, -200, 0), False),
    ("SM_Bld_GateRoof", (19600, -200, 0), True)]
PROPS = [  # mesh, (x, y, z), yaw (the front of every prop is local +x, the user side of the desk is -x), solid
    ("SM_Prop_PalletRack", (7600, -3150, -250), 0, False), ("SM_Prop_PalletRack", (7600, -3550, -250), 180, False),   # collision: the old slabs
    ("SM_Prop_Desk", (7330, -4600, -250), 180, True), ("SM_Prop_ChairOffice", (7425, -4610, -250), 165, True),
    ("SM_Prop_FilingCabinet", (6535, -4180, -250), 0, True), ("SM_Prop_FilingCabinet", (6535, -4232, -250), 0, True), ("SM_Prop_FilingCabinet", (6535, -4284, -250), 0, True),
    ("SM_Prop_ShelfUnit", (6950, -4775, -250), 90, True), ("SM_Prop_ShelfUnit", (7055, -4775, -250), 90, True), ("SM_Prop_Locker", (7620, -4250, -250), 180, True),
    ("SM_Prop_Locker", (7620, -4350, -250), 180, True), ("SM_Prop_ChairMetal", (6560, -4450, -250), 10, True),
    ("SM_Prop_ChairMetal", (14700, -1105, 0), 90, True), ("SM_Prop_ChairMetal", (14700, -895, 0), -90, True),          # the two chairs of the cell table
    ("SM_Prop_ShelfUnit", (13460, -24, 0), -90, True), ("SM_Prop_ShelfUnit", (13565, -24, 0), -90, True), ("SM_Prop_Desk", (13935, -420, 0), 0, True),
    ("SM_Prop_ChairOffice", (13850, -430, 0), 20, True), ("SM_Prop_FilingCabinet", (13435, -640, 0), 0, True), ("SM_Prop_FilingCabinet", (13435, -588, 0), 0, True),
    ("SM_Prop_Locker", (13880, -28, 0), -90, True), ("SM_Prop_ChairOffice", (19640, -70, 0), 250, False)]
# Lamps of the furnished rooms (warm desk lamps and a cold ceiling tube), else only the green reward light shows them.
LAMPS = [  # x, y, z, colour, candela, radius
    (7300, -4540, -125, (1.0, 0.66, 0.34), 9, 420), (7050, -4400, 110, (0.80, 0.90, 1.0), 16, 900),
    (13920, -355, 118, (1.0, 0.66, 0.34), 7, 380), (13700, -480, 330, (0.80, 0.90, 1.0), 13, 800), (19640, -60, 340, (1.0, 0.72, 0.42), 10, 700)]
# Props the new meshes replace. True = keep its collision (only the look goes away).
SWAP = {"D1_Customs_Shelf_": True, "Art_D1_ShelfCrate": False, "Tidy_E2_Office_Chair_": False, "Art_E2_DoorFrame": False, "Art_F1_Sign": False, "Art_D1_Sign": False}
# Things the first world pass dropped on the roofs instead of the floor (its trace started above the building): group -> move.
MOVE = {"D1customs": ("WP_Fire", (8920, -3700), -820.0, (0, 0)), "T4quay": ("WP_Fire", (15008, -670), -400.0, (112, -100))}
ARROWS = {"WP_Arrow_11": (5300, -3700, 0), "WP_Arrow_12": (8100, -3820, -250), "WP_Arrow_13": (9250, -4090, -250)}


def put(label, mesh, at, yaw, solid):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(*at), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    c = a.static_mesh_component
    c.set_static_mesh(unreal.load_asset(B + mesh))
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    c.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_YES if mesh.startswith("SM_Bld") else unreal.CanBeCharacterBase.ECB_NO)
    if mesh.startswith("SM_Bld"):
        c.set_editor_property("can_ever_affect_navigation", False)
    a.set_actor_label("BLD_" + label)
    a.set_folder_path(FOLDER)
    return a


def tagged(a, t):
    return t in [str(x) for x in a.tags]


def add_tag(a, t):
    a.tags = list(a.tags) + [t]


def run():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not w or w.get_name() != "L_Ch1_RustyRain":
        print("open L_Ch1_RustyRain first")
        return
    old = [a for a in EAS.get_all_level_actors() if str(a.get_folder_path()) == FOLDER]
    for a in old:
        EAS.destroy_actor(a)
    print("CLEARED:", FOLDER, len(old))
    for m, at, solid in SHELLS:
        put(m[7:], m, at, 0, solid)
    for i, (m, at, yaw, solid) in enumerate(PROPS):
        put("%s_%02d" % (m[8:], i), m, at, yaw, solid)
    for i, (x, y, z, col, cd, r) in enumerate(LAMPS):
        a = EAS.spawn_actor_from_class(unreal.PointLight, V(x, y, z), unreal.Rotator(0, 0, 0))
        c = a.point_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        c.set_intensity(cd)
        c.set_light_color(unreal.LinearColor(*col, 1.0))
        c.set_attenuation_radius(r)
        c.set_source_radius(8.0)
        c.set_cast_shadows(z > 100)
        a.set_actor_label("BLD_Lamp_%02d" % i)
        a.set_folder_path(FOLDER)
    print("CREATED:", len(SHELLS), "shells,", len(PROPS), "props")
    n = 0
    for a in EAS.get_all_level_actors():
        l = a.get_actor_label()
        for pre, keep in SWAP.items():
            if l.startswith(pre) and not tagged(a, "BuildingSwapped"):
                if isinstance(a, unreal.StaticMeshActor):
                    a.static_mesh_component.set_visibility(False)
                    if not keep:
                        a.static_mesh_component.set_collision_profile_name("NoCollision")
                else:
                    a.set_actor_hidden_in_game(True)
                    a.set_is_temporarily_hidden_in_editor(True)
                add_tag(a, "BuildingSwapped")
                n += 1
        for key, (pre, (x, y), dz, (dx, dy)) in MOVE.items():
            if key in l and "Fire" in l and not tagged(a, "FloorFixed") and "Beacon" not in l:
                p = a.get_actor_location()
                a.set_actor_location(V(p.x + dx, p.y + dy, p.z + dz), False, False)
                add_tag(a, "FloorFixed")
                print("MOVED:", l, "to", [round(v) for v in a.get_actor_location().to_tuple()])
        if l in ARROWS:
            a.set_actor_location(V(*ARROWS[l]), False, False)
        # Green reward lights: a small pool on the prize, not a green room.
        if "_Reward_" in l and isinstance(a, unreal.PointLight) and not tagged(a, "RewardSoft"):
            c = a.point_light_component
            print("MODIFIED:", l, "%.0f cd r %.0f ->" % (c.intensity, c.attenuation_radius), "x0.3, r x0.7")
            c.set_intensity(c.intensity * 0.3)
            c.set_attenuation_radius(c.attenuation_radius * 0.7)
            add_tag(a, "RewardSoft")
    print("HIDDEN:", n, "old props")
    print("SAVED", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())


run()
