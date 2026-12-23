"""Not in GDD (Emrecan 22.12.2026) · the opening sequence: imports its sound and puts the cameras of the three shots into L_MainMenu
(two per shot, the menu controller moves from A to B; focus distance and aperture sit in the camera). Safe to run again, PIE stopped."""
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
EAL = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
V = unreal.Vector
# The suit stands at the origin, 190 cm tall, and looks along +X.  tag: (place, looks at, field of view, focus distance)
SHOTS = {
    "Intro_1A": ((1150, -520, 640), (-250, 40, 120), 58.0, 1300.0),     # from the crane down into the container canyon
    "Intro_1B": ((900, -330, 330), (-150, 20, 110), 50.0, 1000.0),
    "Intro_2A": ((215, -150, 14), (0, -6, 26), 42.0, 235.0),            # low over the wet asphalt past the boots
    "Intro_2B": ((205, 70, 34), (0, 0, 92), 50.0, 225.0),
    "Intro_3A": ((62, -86, 158), (4, 0, 172), 34.0, 100.0),             # the visor
    "Intro_3B": ((92, -26, 168), (6, 0, 175), 28.0, 88.0),
}


def sound():
    """Mixed by Tools/Content/make_intro_mix.py: the opening, and the lamps / thunder between two executions in the menu."""
    for name, cls in (("SFX_Intro_Opening", "SC_UI"), ("SFX_Menu_LampFail", "SC_UI"), ("SFX_Menu_Thunder", "SC_UI")):
        t = unreal.AssetImportTask()
        t.filename = ROOT + "Tools/Content/Audio/UI/%s.wav" % name; t.destination_path = "/Game/Aegis/Audio/UI"; t.destination_name = name
        t.replace_existing = True; t.automated = True; t.save = False
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        w = unreal.load_asset("/Game/Aegis/Audio/UI/" + name)
        w.set_editor_property("sound_class_object", unreal.load_asset("/Game/Aegis/Audio/Mix/" + cls))
        print("SOUND", name, round(w.get_editor_property("duration"), 1), EAL.save_loaded_asset(w, False))


def cameras():
    for a in eas.get_all_level_actors():
        if any(str(t).startswith("Intro_") for t in a.tags):
            eas.destroy_actor(a)
    for tag, (loc, at, fov, focus) in SHOTS.items():
        c = eas.spawn_actor_from_class(unreal.CameraActor, V(*loc), unreal.MathLibrary.find_look_at_rotation(V(*loc), V(*at)))
        c.tags = ["Menu", tag]; c.set_actor_label(tag); c.set_folder_path("Menu")
        cc = c.camera_component; cc.set_field_of_view(fov); cc.set_editor_property("constrain_aspect_ratio", False)
        s = cc.get_editor_property("post_process_settings")
        for k, v in (("depth_of_field_focal_distance", focus), ("depth_of_field_fstop", 2.4), ("motion_blur_amount", 0.25)):
            s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
        cc.set_editor_property("post_process_settings", s)
    for a in eas.get_all_level_actors():                                     # no black bars at the sides on wide screens
        if isinstance(a, unreal.CineCameraActor) and any(str(t).startswith("MenuCam_") for t in a.tags):
            a.get_cine_camera_component().set_editor_property("constrain_aspect_ratio", False)
    tile, mat = unreal.load_asset("/Game/Aegis/Environment/Port/Meshes/SM_Port_Floor_2000"), unreal.load_asset("/Game/Aegis/Environment/Port/Materials/MI_Port_Asphalt")
    assert tile and mat
    for x in (-3000, -1000, 1000):                                           # the wide shot sees past the two tiles of the title
        for y in (-3000, -1000, 1000):
            if y == -1000 and x < 1000: continue
            a = eas.spawn_actor_from_object(tile, V(x, y, -10)); a.tags = ["Menu", "Intro_Floor"]; a.set_actor_label("Intro_Floor"); a.set_folder_path("Menu")
            a.static_mesh_component.set_material(0, mat)
    print("CAMERAS", len(SHOTS))


if "L_MainMenu" in unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name():
    if globals().get("INTRO_SOUND", True):
        sound()
    cameras()
    print("SAVED", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
else:
    print("OPEN /Game/Aegis/Levels/L_MainMenu FIRST")
