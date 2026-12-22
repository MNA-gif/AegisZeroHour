# The main menu after the end of the game: the platform of Chapter 4 in the storm, the sign now says "AEGIS" instead of "HELIOS".
# Builds /Game/Aegis/Levels/L_MainMenu_End (opened by UAegisFrontEndSubsystem::FinishGame). Uses the Chapter 4 builder, so the platform
# stays the same as in the level. Needs the ocean kit (Tools/Content/build_ocean.py). Safe to run again, PIE stopped.
import unreal

_T = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Env/"
_read = lambda f: open(_T + f, encoding="utf-8").read()
G = {}
_lib = _read("ch4_lib.py").replace("/Game/Aegis/Levels/L_Ch4_NeonAbattoir/L_Ch4_NeonAbattoir", "/Game/Aegis/Levels/L_MainMenu_End").replace('== "L_Ch4_NeonAbattoir"', '== "L_MainMenu_End"')
exec(compile(_lib, "ch4_lib.py", "exec"), G)
_deck = _read("build_ch4_low.py").split("# =============================================================================== laboratory")[0]
_helios = next(x for x in _deck.split("\n") if "Sign_Helios" in x)
_logo = next(x for x in _deck.split("\n") if "SM_Shared_HeliosSign" in x)
_deck = _deck.replace(_helios, 'put("Sign_Aegis", 1862, 0, 1090, 0, 1.0, "Facade", False, shadow=False); light(1500, 0, 1090, WARM, 200, 2200, "SignAegis", 1.4)').replace(_logo, "")
exec(compile(_deck, "deck", "exec"), G)
_world = _read("build_ch4_world.py").split('for n, x, y, z, e in (("Dock"')[0]
exec(compile(_world + "\nshift.preview_low()\n", "world", "exec"), G)

V, R, eas = G["V"], G["R"], G["eas"]
for tag, loc, rot, fov, focus in (("MenuCam_Title", (-2700, 160, 150), R(13, -2), 46.0, 4500.0), ("MenuCam_Main", (-1750, 500, 170), R(13, -24), 58.0, 3800.0), ("MenuCam_Deploy", (-3500, 700, 190), R(9, -26), 50.0, 5000.0)):
    c = eas.spawn_actor_from_class(unreal.CineCameraActor, V(*loc), rot); G["tag"](c, tag, "Cameras"); c.tags = list(c.tags) + [tag]
    cc = c.get_cine_camera_component(); fs = cc.focus_settings; fs.focus_method = unreal.CameraFocusMethod.MANUAL; fs.manual_focus_distance = focus; cc.focus_settings = fs; cc.current_aperture = 5.6; cc.set_field_of_view(fov)
    print("CREATED:", tag)
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings().set_editor_property("default_game_mode", unreal.AegisMenuGameMode)
G["les"].save_current_level(); print("SAVED:", G["LEVEL"])
