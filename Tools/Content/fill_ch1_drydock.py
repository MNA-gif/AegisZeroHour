# Ch1 E1: the dry dock pit is filled in (Nebil 20.12.2026: "o kuru havuzu kaldır, çok gereksiz ve bug yapıyor").
# The pit (x 10000..12500, y -2500..1500, floor -600) trapped players and the play bot. Nothing is deleted: the pit floor
# and everything that stood in the pit move up 600 cm, so the floor is level with the quay (z 0) and the hull containers /
# exit steps become cover and climbable stacks on it. The pit walls, buttresses, pipes and the wall sign end up below the
# new floor (hidden). A few containers move to open the floor up; wall lamps get poles.
# Run once in the editor with L_Ch1 open (PIE stopped); it checks the pit floor height first, so a second run does nothing:
#   exec(open(R + "Tools/Content/fill_ch1_drydock.py", encoding="utf-8").read()); fill()
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LIFT = 600.0
# labels (exact, or prefix with *) that move up with the pit floor
MOVE = ["E1_Drydock_PitFloor_*", "E1_Drydock_Container_*", "E1_Drydock_PitStep_*", "E1_Drydock_ScaffoldStep_*",
        "TripoDressing_E1_Drydock_Container_*", "Tidy_E1_Drydock_PitStep_*", "Tidy_E1_Drydock_ScaffoldStep_*",
        "E1_Drydock_Hull_Lookout_11", "E1_Drydock_Pit_Guard_10", "E1_Drydock_Perch_10500_-100", "E1_Drydock_Pit_Patrol",
        "E1_Drydock_Stash_Nano_Hull", "E1_Drydock_Storm_Spawn_03", "E1_Drydock_Reward_HullOpening",
        "E1_Drydock_Shadow_ScaffoldLadder", "E1_Drydock_Placeholder_HullCorridor_Fall",
        "Art_E1_Pit", "Art_E1_Pit_Glow", "Art_E1_Pit_Mesh", "Art_Fix_E1_Drydock_Shadow_ScaffoldLadder*"]
# after the lift: containers moved off the two long hull rows so the floor opens up (x, y) - same z
RELOCATE = {"E1_Drydock_Container_697": (11900, -1300), "E1_Drydock_Container_698": (11900, -1300),   # SE 2-high block
            "TripoDressing_E1_Drydock_Container_697": (11900, -1300), "TripoDressing_E1_Drydock_Container_698": (11900, -1300),
            "E1_Drydock_Container_702": (12200, 0), "TripoDressing_E1_Drydock_Container_702": (12200, 0)}          # E low cover


KEEP = ("E1_Drydock_Container_712", "E1_Drydock_Container_713", "E1_Drydock_Container_714")   # 3-high stack outside the pit (y 3100)


def match(label):
    if label.replace("TripoDressing_", "") in KEEP:
        return False
    for m in MOVE:
        if (m.endswith("*") and label.startswith(m[:-1])) or label == m:
            return True
    return False


def fill():
    acts = EAS.get_all_level_actors()
    floor = [a for a in acts if a.get_actor_label() == "E1_Drydock_PitFloor_685"][0]
    o, e = floor.get_actor_bounds(False)
    if o.z + e.z > -50:
        print("SKIPPED: the pit is already filled (floor top %.0f)" % (o.z + e.z))
        return
    moved = 0
    for a in acts:
        lab = a.get_actor_label()
        if not match(lab):
            continue
        l = a.get_actor_location()
        x, y = RELOCATE.get(lab, (l.x, l.y))
        a.set_actor_location(unreal.Vector(x, y, l.z + LIFT), False, False)
        moved += 1
        print("MODIFIED: %s (%.0f, %.0f, %.0f) -> (%.0f, %.0f, %.0f)" % (lab, l.x, l.y, l.z, x, y, l.z + LIFT))
    # the 4 pit wall lamps now stand on poles (their wall is under the floor)
    for a in [a for a in EAS.get_all_level_actors() if a.get_actor_label() == "Art_E1_Pit_Mesh"]:
        o, e = a.get_actor_bounds(False)
        p = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(o.x, o.y, 0), unreal.Rotator())
        p.static_mesh_component.set_static_mesh(unreal.load_asset("/Game/Aegis/Environment/Port/Meshes/SM_Port_Pillar_600"))
        p.set_actor_scale3d(unreal.Vector(0.12, 0.12, (o.z - e.z) / 600))
        p.static_mesh_component.set_material(0, unreal.load_asset("/Game/Aegis/Environment/Port/Materials/MI_Port_Rust"))
        p.set_actor_label("E1_Drydock_LampPole"); p.set_folder_path("E_Drydock/Geo")
        print("CREATED: lamp pole at (%.0f, %.0f), %.0f cm" % (o.x, o.y, o.z - e.z))
    # the SE block now stands where the pit-floor spawn was
    sp = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == "E1_Drydock_Storm_Spawn_03"][0]
    sp.set_actor_location(unreal.Vector(12300, -1500, 10), False, False)
    print("MODIFIED: E1_Drydock_Storm_Spawn_03 -> (12300, -1500, 10)")
    # the pit patrol's last point (12200, 500) is inside container 702 now
    pp = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == "E1_Drydock_Pit_Patrol"][0]
    pp.get_component_by_class(unreal.SplineComponent).set_location_at_spline_point(
        3, unreal.Vector(12200, 700, 50), unreal.SplineCoordinateSpace.WORLD, True)
    print("MOVED: %d actors up %.0f cm" % (moved, LIFT))
