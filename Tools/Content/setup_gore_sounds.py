# GDD §18.6 Gore sounds - imports Tools/Content/Audio/Gore (built by make_gore_mixes.py) and wires them (run in the editor,
# PIE stopped, re-runnable). One SoundCue per moment: Random (no repeats) -> Modulator (pitch +-8 %).
# Gore sounds fade out within 25 m and at most 6 play at once; when full, the least important one stops (head > limb > bone > ...).
import os
import unreal

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Audio/Gore"
WAVES, CUES = "/Game/Aegis/Audio/SFX/Gore", "/Game/Aegis/Audio/SFX"
# set: (priority, cue volume)
SETS = {"HeadPop": (4.0, 1.0), "LimbTear": (3.5, 1.0), "BoneCrack": (3.0, 1.0), "Slice": (3.0, 1.0), "Grab": (2.0, 1.0),
        "BloodSpurt": (1.5, 1.0), "FleshHit": (1.2, 0.8), "BloodSplat": (0.5, 0.8)}
EAL, SCS = unreal.EditorAssetLibrary, unreal.SoundCueService
tools = unreal.AssetToolsHelpers.get_asset_tools()
SC = "/Game/Aegis/Audio/Mix/SC_Player"


def asset(name, cls, factory):
    path = WAVES + "/" + name
    return (unreal.load_asset(path) if EAL.does_asset_exist(path) else None) or tools.create_asset(name, WAVES, cls, factory)


def shared():
    att = asset("ATT_Gore", unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    s = att.get_editor_property("attenuation")
    s.set_editor_property("distance_algorithm", unreal.AttenuationDistanceModel.NATURAL_SOUND)
    s.set_editor_property("attenuation_shape_extents", unreal.Vector(300, 0, 0))
    s.set_editor_property("falloff_distance", 2200.0)      # 3 m full + 22 m = silent at 25 m
    s.set_editor_property("d_b_attenuation_at_max", -40.0)
    att.set_editor_property("attenuation", s)
    con = asset("SCON_Gore", unreal.SoundConcurrency, unreal.SoundConcurrencyFactory())
    c = con.get_editor_property("concurrency")
    c.set_editor_property("max_count", 6)
    c.set_editor_property("enable_max_count_platform_scaling", False)
    c.set_editor_property("resolution_rule", unreal.MaxConcurrentResolutionRule.STOP_LOWEST_PRIORITY)
    c.set_editor_property("voice_steal_release_time", 0.05)
    con.set_editor_property("concurrency", c)
    for a in (att, con):
        EAL.save_loaded_asset(a)


def import_waves():
    names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".wav"))
    tasks = []
    for n in names:
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = "%s/%s.wav" % (SRC, n), WAVES, n
        t.replace_existing, t.automated, t.save = True, True, False
        tasks.append(t)
    unreal.SystemLibrary.collect_garbage()
    tools.import_asset_tasks(tasks)
    for n in names:
        w = unreal.load_asset(WAVES + "/" + n)
        w.set_editor_property("sound_class_object", unreal.load_asset(SC))
        EAL.save_loaded_asset(w)
    print("IMPORTED:", len(names), "waves")
    return names


def cue(kind, names):
    path = "%s/SFX_Gore_%s" % (CUES, kind)
    waves = [n for n in names if n.startswith("SFX_Gore_%s_" % kind)]
    if not EAL.does_asset_exist(path):
        SCS.create_sound_cue(path, "")
        SCS.add_random_node(path, -400, 0)
        SCS.add_modulator_node(path, -200, 0)
        for i, n in enumerate(waves):
            SCS.add_wave_player_node(path, "%s/%s" % (WAVES, n), -700, i * 120)
        nodes = [str(x.get_editor_property("node_class")) for x in SCS.list_nodes(path)]
        r = next(i for i, c in enumerate(nodes) if "Random" in c)
        m = next(i for i, c in enumerate(nodes) if "Modulator" in c)
        players = [i for i, c in enumerate(nodes) if "WavePlayer" in c]
        ok = all([SCS.connect_nodes(path, r, p, i) for i, p in enumerate(players)]) and SCS.connect_nodes(path, m, r, 0)
        for k, v in (("PitchMin", "0.92"), ("PitchMax", "1.08"), ("VolumeMin", "0.9"), ("VolumeMax", "1.0")):
            ok = SCS.set_node_property(path, m, k, v) and ok
        print("CREATED:", path, len(players), "variations, wired", ok and SCS.set_root_node(path, m))
    SCS.set_attenuation(path, WAVES + "/ATT_Gore")
    SCS.set_concurrency(path, WAVES + "/SCON_Gore", True)
    SCS.set_sound_class(path, SC)
    c = unreal.load_asset(path)
    c.set_editor_property("priority", SETS[kind][0])
    c.set_editor_property("volume_multiplier", SETS[kind][1])
    EAL.save_loaded_asset(c)
    return c


def run():
    shared()
    names = import_waves()
    cues = {k: cue(k, names) for k in SETS}
    da = unreal.load_asset("/Game/Aegis/Data/DA_Gore")
    for prop, k in (("limb_off_sound", "LimbTear"), ("head_off_sound", "HeadPop"), ("flesh_hit_sound", "FleshHit"), ("spurt_sound", "BloodSpurt"), ("splat_sound", "BloodSplat")):
        da.set_editor_property(prop, cues[k])
    EAL.save_loaded_asset(da)
    ns = {}
    exec(open(os.path.join(SRC, "..", "..", "fp_glory_moves.py"), encoding="utf-8").read(), ns)
    rig = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
    rig.set_editor_property("glory_kills", ns["build_all"](ns["sounds"]()))
    rig.set_editor_property("takedowns", ns["build_takedowns"](ns["sounds"]()))
    EAL.save_loaded_asset(rig)
    print("MODIFIED:", da.get_name(), rig.get_name())


run()
