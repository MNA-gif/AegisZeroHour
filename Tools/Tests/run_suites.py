# GDD §14.6 testing · runs several PIE test suites one after another (StartPIE -> Tools/Tests/test_<name>.py -> results -> StopPIE)
# Usage (editor Python, PIE not running):
#   import builtins; builtins.aegis_suites = ["detection", "elite", "support", "glasscannon", "enemy", "weapons", "loot", "damage", "chrono", "cheats", "gore", "hud", "arena"]
#   exec(open(r"<project>/Tools/Tests/run_suites.py", encoding="utf-8").read())
# Progress and totals: Saved/Tests/suites_log.txt ("ALL DONE" at the end). "arena" runs on L_Test_Arena, the rest on L_Test_Movement.

import unreal, builtins, os, vibeue, time

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SUITES = list(builtins.aegis_suites)
LOG = os.path.join(PROJECT, "Saved", "Tests", "suites_log.txt")
st = {"i": 0, "phase": "start", "t": time.time(), "lines": []}
LEVELS = {"arena": "/Game/Aegis/Levels/Test/L_Test_Arena", "ch1": "/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain",
          "ch1play": "/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain",
          "bossintro": "/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain",
          "ch1story": "/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain",
          "ch2": "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence",
          "ch2play": "/Game/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence"}
# StartPIE without a start transform spawns the pawn at 0,0,0, which is inside the floor in the chapter levels.
STARTS = {"ch1": {"location": {"x": -17600, "y": 4000, "z": 1300}, "rotation": {"pitch": 0, "yaw": -12, "roll": 0}, "scale": {"x": 1, "y": 1, "z": 1}}}
STARTS["ch1play"] = STARTS["ch1"]
STARTS["bossintro"] = {"location": {"x": 17900, "y": -1100, "z": 120}, "rotation": {"pitch": 0, "yaw": 0, "roll": 0}, "scale": {"x": 1, "y": 1, "z": 1}}
STARTS["ch1story"] = STARTS["ch1"]
LEVELS["bossdeath"], STARTS["bossdeath"] = LEVELS["ch1"], STARTS["bossintro"]
LEVELS["edges"] = LEVELS["ch1"]
STARTS["edges"] = STARTS["ch1"]
LEVELS["air"] = LEVELS["ch1"]
STARTS["air"] = STARTS["ch1"]
LEVELS["checkpoint"] = LEVELS["ch1"]
STARTS["checkpoint"] = None
LEVELS["edges2"] = LEVELS["ch2"]
STARTS["ch2"] = {"location": {"x": -5700, "y": 0, "z": 200}, "rotation": {"pitch": 0, "yaw": 0, "roll": 0}, "scale": {"x": 1, "y": 1, "z": 1}}
STARTS["ch2play"] = STARTS["edges2"] = STARTS["ch2"]
LEVELS["kolos"] = LEVELS["ch3"] = LEVELS["ch3play"] = LEVELS["edges3"] = "/Game/Aegis/Levels/L_Ch3_CrimsonTemple/L_Ch3_CrimsonTemple"
STARTS["kolos"] = STARTS["ch3"] = STARTS["ch3play"] = STARTS["edges3"] = None   # None = the PlayerStart of the level, where a real player begins (a fixed start once hid a PlayerStart under the ground)

LEVELS["ch4play"] = LEVELS["ch4end"] = LEVELS["edges4"] = "/Game/Aegis/Levels/L_Ch4_NeonAbattoir/L_Ch4_NeonAbattoir"
STARTS["ch4play"] = STARTS["ch4end"] = STARTS["edges4"] = None
FILES = {"kolos": "ch3"}                                                     # suites that share one test file
for _k, _l in (("1", "ch1"), ("2", "ch2"), ("3", "ch3"), ("4", "ch4play")):
    LEVELS["spawns" + _k], STARTS["spawns" + _k], FILES["spawns" + _k] = LEVELS[_l], None, "spawns"


def player_start():
    a = next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.PlayerStart))
    l, r = a.get_actor_location(), a.get_actor_rotation()
    return {"location": {"x": l.x, "y": l.y, "z": l.z}, "rotation": {"pitch": 0, "yaw": r.yaw, "roll": 0}, "scale": {"x": 1, "y": 1, "z": 1}}


TIMEOUTS = {"ch4play": 1500, "ch4end": 700, "ch3": 800, "kolos": 420, "ch3play": 1500, "ch1play": 900, "ch2": 420, "ch1story": 300, "ch2play": 1200}   # s; the play-test bot fights every arena
DEFAULT = "/Game/Aegis/Levels/Test/L_Test_Movement"


def out(name):
    return os.path.join(PROJECT, "Saved", "Tests", name + "_results.txt")


def log(s):
    st["lines"].append(s)
    with open(LOG, "w", encoding="utf-8") as f:
        f.write("\n".join(st["lines"]) + "\n")


def tick(dt):
    # load_level pumps Slate, which calls this again in the middle of the load: saving the level or starting PIE from in there
    # crashed the editor or left it in an endless error loop (22.12.2026).
    if st.get("busy"):
        return
    st["busy"] = True
    try:
        step()
    finally:
        st["busy"] = False


def step():
    try:
        if st["i"] >= len(SUITES):
            unreal.SystemLibrary.execute_console_command(None, "aegis.Test.NoPlayground 0")
            unreal.SystemLibrary.execute_console_command(None, "aegis.Save.ReloadOnDeath 1")
            unreal.SystemLibrary.execute_console_command(None, "aegis.Boss.Intro 1")
            unreal.SystemLibrary.execute_console_command(None, "aegis.Boss.DeathScene 1")
            log("ALL DONE")
            unreal.unregister_slate_post_tick_callback(builtins.suite_handle)
            return
        name = SUITES[st["i"]]
        now = time.time()
        pie = unreal.EditorLevelLibrary.get_pie_worlds(False)
        if st["phase"] == "start":
            if pie:
                return
            if now - st["t"] < 1.0:
                return
            want = LEVELS.get(name, DEFAULT)
            ew0 = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            if ew0 is None:   # a level is still loading
                return
            cur = ew0.get_path_name().split(".")[0]
            if cur != want:
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(want)
                st["loaded"] = time.time()
                return
            # Let a fresh level settle (its meshes compile in the background).
            if now - st.get("loaded", 0.0) < 8.0:
                return
            # Wait for an async navmesh build (RebuildNavigation): PIE copies the navmesh as it is, an unfinished one has no paths.
            ew = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            # RebuildNavigation starts a tick later, so the build must stay idle for 2 s before PIE starts.
            if unreal.NavigationSystemV1.is_navigation_being_built_or_locked(ew):
                st["nav_idle"] = None
                return
            if st.get("nav_idle") is None:
                st["nav_idle"] = now
            if now - st["nav_idle"] < 2.0:
                return
            st["nav_idle"] = None
            # Observed 10.12.2026: PIE got an empty static navmesh until the level was saved after the nav build.
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
            if os.path.exists(out(name)):
                os.remove(out(name))
            unreal.PerformanceService.set_background_throttling(False)   # each test turns it back on when it finishes
            for cmd in ("aegis.AI.Freeze 0", "aegis.God 0", "aegis.Save.ReloadOnDeath %d" % (1 if name == "checkpoint" else 0), "aegis.Boss.Intro %d" % (1 if name in ("bossintro", "ch1play", "ch2play", "ch3play", "ch4play", "ch4end") else 0),
                        "aegis.Boss.DeathScene %d" % (1 if name in ("bossdeath", "kolos", "ch3play", "ch1play", "ch4play", "ch4end") else 0)):   # cvars outlive PIE: never inherit one from a hand-run script
                unreal.SystemLibrary.execute_console_command(None, cmd)
            if name in STARTS:
                vibeue.exec_tool("EditorToolset.EditorAppToolset", "StartPIE", {"options": {
                    "bSimulate": False, "playMode": "PlayMode_InViewPort", "startTransform": STARTS[name] or player_start()}})
            else:
                vibeue.exec_tool("EditorToolset.EditorAppToolset", "StartPIE")
            st["phase"], st["t"] = "wait_pie", now
        elif st["phase"] == "wait_pie":
            if pie and now - st["t"] > 3.0:
                exec(open(os.path.join(PROJECT, "Tools", "Tests", "test_%s.py" % FILES.get(name, name)), encoding="utf-8").read(), {"__name__": "suite", "SUITE": name})
                st["phase"], st["t"] = "run", now
            elif now - st["t"] > 30:
                log("%s: PIE did not start" % name); st["phase"] = "stop"
        elif st["phase"] == "run":
            if os.path.exists(out(name)):
                total = [l for l in open(out(name), encoding="utf-8").read().splitlines() if l.startswith("TOTAL")]
                fails = [l for l in open(out(name), encoding="utf-8").read().splitlines() if l.startswith("FAIL")]
                log("%s: %s %s" % (name, total[0] if total else "?", " | ".join(fails)))
                st["phase"], st["t"] = "stop", now
            elif now - st["t"] > TIMEOUTS.get(name, 240):
                log("%s: timed out" % name); st["phase"], st["t"] = "stop", now
        elif st["phase"] == "stop":
            if now - st["t"] < 0.5:
                return
            vibeue.exec_tool("EditorToolset.EditorAppToolset", "StopPIE")
            st["i"] += 1
            st["phase"], st["t"] = "start", now
    except Exception:
        import traceback
        log("crash: " + traceback.format_exc().replace("\n", " | "))
        unreal.unregister_slate_post_tick_callback(builtins.suite_handle)


unreal.PerformanceService.set_background_throttling(False)
unreal.SystemLibrary.execute_console_command(None, "aegis.Test.NoPlayground 1")   # only the 3 test Rushers (see AegisEnemyBase.cpp)
if os.path.exists(LOG):
    os.remove(LOG)
builtins.suite_handle = unreal.register_slate_post_tick_callback(tick)
print("suites:", SUITES)
