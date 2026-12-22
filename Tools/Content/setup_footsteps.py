"""GDD §10 Sound - footsteps (re-runnable, PIE stopped; Emrecan 22.12.2026).

Imports the step sets of make_footsteps.py, makes the step attenuation / concurrency, and gives every enemy and boss its
weight, cadence and loudness. The surface of each level material: Tools/Content/setup_surfaces.py.
"""
import glob
import os
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
WAVS = ROOT + "Tools/Content/Audio/Footsteps/"
DEST = "/Game/Aegis/Audio/Footsteps"
MIX = "/Game/Aegis/Audio/Mix"
EAL = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
REIMPORT = False   # True after make_footsteps.py has run again


def import_steps():
    tasks = []
    for f in sorted(glob.glob(WAVS + "SFX_Foot_*.wav")):
        name = os.path.splitext(os.path.basename(f))[0]
        if not REIMPORT and unreal.load_asset(DEST + "/" + name):
            continue
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = f, DEST, name
        t.replace_existing, t.automated, t.save = True, True, False
        tasks.append(t)
    if tasks:
        tools.import_asset_tasks(tasks)
    n = len(tasks)
    del tasks
    player, world = unreal.load_asset(MIX + "/SC_Player"), unreal.load_asset(MIX + "/SC_World")
    for f in sorted(glob.glob(WAVS + "SFX_Foot_*.wav")):
        w = unreal.load_asset(DEST + "/" + os.path.splitext(os.path.basename(f))[0])
        want = player if ("_Gear_" in f or "_Jump_" in f) else world
        if w.get_editor_property("sound_class_object") != want:
            w.set_editor_property("sound_class_object", want)
            EAL.save_loaded_asset(w)
    print("IMPORTED:", n)


def make(name, cls, factory):
    path = MIX + "/" + name
    a = unreal.load_asset(path)
    if not a:
        a = tools.create_asset(name, MIX, cls, factory)
        print("CREATED:", path)
    return a


def mix_assets():
    att = make("ATT_Footstep", unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    s = att.get_editor_property("attenuation")
    s.set_editor_property("attenuate", True)
    s.set_editor_property("spatialize", True)
    s.set_editor_property("distance_algorithm", unreal.AttenuationDistanceModel.NATURAL_SOUND)
    s.set_editor_property("d_b_attenuation_at_max", -32.0)
    s.set_editor_property("attenuation_shape_extents", unreal.Vector(350, 0, 0))
    s.set_editor_property("falloff_distance", 3200.0)
    s.set_editor_property("attenuate_with_lpf", True)   # far steps lose their click first
    s.set_editor_property("lpf_radius_min", 1200.0)
    s.set_editor_property("lpf_radius_max", 3400.0)
    s.set_editor_property("enable_occlusion", True)      # behind a wall: duller and softer, still there
    s.set_editor_property("occlusion_low_pass_filter_frequency", 1800.0)
    s.set_editor_property("occlusion_volume_attenuation", 0.6)
    s.set_editor_property("occlusion_interpolation_time", 0.1)
    att.set_editor_property("attenuation", s)
    EAL.save_loaded_asset(att)
    con = make("SCON_Footstep", unreal.SoundConcurrency, unreal.SoundConcurrencyFactory())
    c = con.get_editor_property("concurrency")
    c.set_editor_property("max_count", 14)
    c.set_editor_property("resolution_rule", unreal.MaxConcurrentResolutionRule.STOP_FARTHEST_THEN_OLDEST)
    con.set_editor_property("concurrency", c)
    EAL.save_loaded_asset(con)
    return att, con


# name: (weight 0..1, pitch, volume walking, volume running). Everybody else is a person in boots.
PERSON = (0.0, 1.0, 0.6, 1.0)
FEET = {
    "Rusher": (0.0, 1.04, 0.6, 1.0), "GlassCannon": (0.0, 1.05, 0.5, 0.9), "Elite": (0.15, 0.95, 0.7, 1.05),
    "Tank": (0.8, 0.85, 1.0, 1.25), "CryoJuggernaut": (0.9, 0.82, 1.0, 1.3), "IceBreaker": (0.3, 0.92, 0.75, 1.1),
    "SandClaw": (0.1, 1.06, 0.6, 1.0), "AdrenalineMutant": (0.4, 0.88, 0.8, 1.15), "FaultyPrototype": (0.35, 0.9, 0.8, 1.1),
    "PlasmaMortar": (0.35, 0.9, 0.8, 1.1), "SeraphimKnight": (0.75, 0.86, 1.0, 1.25), "GoldenLegionnaire": (0.5, 0.9, 0.9, 1.15),
    # Bosses: people walk like people, only with more presence; the machines and giants shake the ground.
    "Vural": (0.3, 0.92, 0.85, 1.15), "Frost": (0.25, 0.94, 0.8, 1.1), "Malik": (0.2, 0.96, 0.8, 1.1), "Sterling": (0.2, 0.96, 0.8, 1.1),
    "HaddadPilot": (0.1, 0.98, 0.7, 1.0), "Haddad": (1.0, 0.7, 1.2, 1.5), "Kastor": (0.7, 0.85, 1.0, 1.25), "Polluks": (0.7, 0.88, 1.0, 1.25),
}
HOVER = {"AngelRelay", "NanoRepairDrone"}   # they fly: no feet on the ground


def enemies(att, con):
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    flt = unreal.ARFilter(package_paths=["/Game/Aegis"], recursive_paths=True, class_paths=[unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisEnemyData")])
    for a in ar.get_assets(flt):
        d = a.get_asset()
        key = str(a.asset_name).replace("DA_Enemy_", "")
        w, pitch, walk, run = FEET.get(key, PERSON)
        want = {"footsteps": key not in HOVER, "step_weight": w, "step_pitch": pitch, "step_volume_walk": walk, "step_volume_run": run,
                "footstep_attenuation": att, "footstep_concurrency": con}
        for k, v in want.items():
            d.set_editor_property(k, v)
        print("MODIFIED:" if EAL.save_loaded_asset(d) else "NOT SAVED:", key, w, pitch)


import_steps()
enemies(*mix_assets())
# The metal clang of the suit joins in only for real drops; small hops are the boots alone (UAegisPlayerFootstepComponent).
feel = unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning")
feel.set_editor_property("land_sound_min_height", 260.0)
EAL.save_loaded_asset(feel)
print("done")
