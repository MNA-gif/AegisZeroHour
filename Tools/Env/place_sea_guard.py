# GDD §18.2 Nobody falls into the sea · edge walls and the sea guard of Chapter 1 (Karahan 21.12.2026).
#  - AAegisPawnBlocker along every open edge of the quay, the pier, the jetty, the helipad and the outer ground: stops the
#    player, enemies and bosses; bullets and sight go through. The edges were traced from the level (50-100 cm grid).
#  - AAegisSeaGuard over the water (x > 15000): puts the player / a boss back on safe ground if they still get in.
# Not in GDD: walls are 1200 cm high (GDD says 300): the player can jump from a container stack over a 300 wall.
# Re-runnable: replaces its own actors (tag "SeaGuard"). Run with PIE stopped and L_Ch1_RustyRain open.
import unreal

LEVEL = "L_Ch1_RustyRain"
TAG = "SeaGuard"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
V = unreal.Vector
TOP, BOTTOM, THICK = 1200.0, -320.0, 20.0      # thick: the inner face lies on the edge

# (name, x0, y0, x1, y1, outward normal)
EDGES = [
    ("Quay_S", 15000, -1530, 19000, -1530, (0, -1)), ("Quay_N", 15000, -670, 19000, -670, (0, 1)),
    ("Office_S", 15050, -2850, 15050, -1530, (1, 0)), ("Office_N", 15050, -670, 15050, 6000, (1, 0)),
    ("Pier_W_S", 19000, -2600, 19000, -1530, (-1, 0)), ("Pier_W_N", 19000, -670, 19000, 200, (-1, 0)),
    ("Pier_S", 19000, -2600, 23400, -2600, (0, -1)), ("Pier_N", 19000, 200, 23400, 200, (0, 1)),
    ("Pier_E_S", 23400, -2600, 23400, -1300, (1, 0)), ("Pier_E_N", 23400, -900, 23400, 200, (1, 0)),
    ("Jetty_S", 23400, -1300, 25000, -1300, (0, -1)), ("Jetty_N", 23400, -900, 25000, -900, (0, 1)),
    ("Helipad_W_S", 25000, -1700, 25000, -1300, (-1, 0)), ("Helipad_W_N", 25000, -900, 25000, -500, (-1, 0)),
    ("Helipad_S", 25000, -1700, 26200, -1700, (0, -1)), ("Helipad_N", 25000, -500, 26200, -500, (0, 1)),
    ("Helipad_E", 26200, -1700, 26200, -500, (1, 0)),
]
# The outer ground of the port ends in nothing. Lower walls: the bridge crosses this line high above.
OUTER = [
    ("Outer_W", -19000, -7000, -19000, 6000, (-1, 0)), ("Outer_S", -19000, -7000, 6450, -7000, (0, -1)),
    ("Outer_N", -19000, 6000, 5850, 6000, (0, 1)), ("Outer_E1", 5850, 1200, 5850, 6000, (1, 0)),
    ("Outer_E2", 6450, -7000, 6450, -4000, (1, 0)),
]


def wall(name, x0, y0, x1, y1, n, top):
    a = eas.spawn_actor_from_class(unreal.AegisPawnBlocker, V((x0 + x1) / 2 + n[0] * THICK, (y0 + y1) / 2 + n[1] * THICK, (top + BOTTOM) / 2))
    # Exactly as long as the edge: a longer one sticks 20 cm out of an inner corner and catches whoever slides along the wall.
    ex = THICK if n[0] else abs(x1 - x0) / 2
    ey = THICK if n[1] else abs(y1 - y0) / 2
    a.box.set_box_extent(V(ex, ey, (top - BOTTOM) / 2))
    finish(a, "SeaWall_" + name)


def finish(a, label):
    a.set_actor_label(label)
    a.set_folder_path("SeaGuard")
    a.set_editor_property("tags", [unreal.Name(TAG)])


def run():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if w is None or w.get_name() != LEVEL:
        print("STOP: open", LEVEL, "first")
        return
    old = [a for a in eas.get_all_level_actors() if a.actor_has_tag(TAG)]
    for a in old:
        eas.destroy_actor(a)
    for e in EDGES:
        wall(*e, top=TOP)
    for e in OUTER:
        wall(*e, top=900.0)
    g = eas.spawn_actor_from_class(unreal.AegisSeaGuard, V(21000, -500, -1065))
    g.water.set_box_extent(V(5950, 4500, 935))      # x 15050..26950, z -2000..-130 (a pawn on the sea floor has its centre at -230)
    finish(g, "SeaGuard_Water")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("PLACED: %d walls + 1 sea guard (replaced %d)" % (len(EDGES) + len(OUTER), len(old)))


run()
