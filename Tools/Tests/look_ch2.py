# Chapter 2 look-around helper for screenshots (not a test). In PIE on L_Ch2_WhiteSilence:
#   py exec(open(r"<project>/Tools/Tests/look_ch2.py", encoding="utf-8").read())   then   py look(n)
# Moves the player to spot n (trace to the floor), sets the view, freezes enemies, god mode on, and prints what the
# snowfall / visor cold report there.
import unreal, builtins

SPOTS = [("snowfield", (-3200, 1800, 3000), 10, -4),
         ("snowfield_to_shaft", (-2400, -1800, 3000), 20, -6),
         ("plane_hold", (-5700, 0, 400), 0, 0),
         ("shaft_top", (-700, 0, 3000), 0, -35),
         ("tunnel", (4200, 0, -2000), 0, 0),
         ("turbines", (18200, 0, -2000), 0, -5),
         ("pod_hall", (12500, 0, -2000), 0, 0),
         ("yard", (29500, 0, -2000), 0, 0)]


def look(n):
    w = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    pawn = pc.get_controlled_pawn()
    unreal.SystemLibrary.execute_console_command(w, "aegis.God 1")
    unreal.SystemLibrary.execute_console_command(w, "aegis.AI.Freeze 1")
    name, (x, y, z), yaw, pitch = SPOTS[n % len(SPOTS)]
    hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, z), unreal.Vector(x, y, z - 6000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [pawn],
                                                 unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else None
    p = unreal.Vector(x, y, z)
    if t and t[0]:
        p = t[5] + unreal.Vector(0, 0, 100)
    pawn.set_actor_location(p, False, True)
    pawn.get_movement_component().set_editor_property("velocity", unreal.Vector(0, 0, 0))
    pc.set_control_rotation(unreal.Rotator(0, pitch, yaw))
    frost, breath = unreal.AegisSnowfall.get_visor_cold(w)
    snows = [(s.get_actor_label(), s.is_active_for_camera(), s.get_visible_flakes())
             for s in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.AegisSnowfall)]
    print("LOOK", name, "at", p, "frost %.2f breath %.2f" % (frost, breath), snows)


builtins.look = look


def start():
    import vibeue
    unreal.PerformanceService.set_background_throttling(False)
    vibeue.exec_tool("EditorToolset.EditorAppToolset", "StartPIE", {"options": {
        "bSimulate": False, "playMode": "PlayMode_InViewPort",
        "startTransform": {"location": {"x": -5700, "y": 0, "z": 200}, "rotation": {"pitch": 0, "yaw": 0, "roll": 0},
                           "scale": {"x": 1, "y": 1, "z": 1}}}})


builtins.look_start = start
