# GDD §4.8 Glory Kill, heavy finish (Nebil 22.12.2026). Run in the editor (PIE stopped), re-runnable:
#   1. imports Tools/Content/Audio/GloryHeavy/*.wav (make_glory_heavy.py, ElevenLabs) and makes one SoundCue per moment
#   2. writes the slowed-down moves of fp_glory_moves.py (HEAVY) to DA_FPRig
#   3. a harder blow in DA_FeelTuning
import os
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = ROOT + "Tools/Content/Audio/GloryHeavy"
WAVES, CUES = "/Game/Aegis/Audio/SFX/GloryHeavy", "/Game/Aegis/Audio/SFX"
KINDS = {"Strain": 0.9, "Tear": 1.0, "Crush": 1.0, "BladeRip": 1.0, "BoneSnap": 0.9}      # cue volume
FEEL = {"glory_kill_hit_stop": 0.17, "glory_kill_shake": 1.9, "glory_kill_fov_punch": 9.0}  # were 0.12, 1.4, 7
EAL, SCS = unreal.EditorAssetLibrary, unreal.SoundCueService
tools = unreal.AssetToolsHelpers.get_asset_tools()
SC = unreal.load_asset("/Game/Aegis/Audio/Mix/SC_Player")


def import_waves():
    names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".wav")) if os.path.isdir(SRC) else []
    tasks = []
    for n in names:
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = "%s/%s.wav" % (SRC, n), WAVES, n
        t.replace_existing, t.automated, t.save = True, True, False
        tasks.append(t)
    tools.import_asset_tasks(tasks)
    for n in names:
        w = unreal.load_asset(WAVES + "/" + n)
        w.set_editor_property("sound_class_object", SC)
        EAL.save_loaded_asset(w)
    print("IMPORTED:", len(names), "waves")
    return names


def cue(kind, names):
    path = "%s/SFX_GloryHeavy_%s" % (CUES, kind)
    waves = [n for n in names if n.startswith("SFX_GloryHeavy_%s_" % kind)]
    if not waves:
        return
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
        for k, v in (("PitchMin", "0.94"), ("PitchMax", "1.04"), ("VolumeMin", "0.95"), ("VolumeMax", "1.0")):
            ok = SCS.set_node_property(path, m, k, v) and ok
        print("CREATED:", path, len(players), "variations, wired", ok and SCS.set_root_node(path, m))
    SCS.set_sound_class(path, "/Game/Aegis/Audio/Mix/SC_Player")
    c = unreal.load_asset(path)
    c.set_editor_property("priority", 5.0)
    c.set_editor_property("volume_multiplier", KINDS[kind])
    EAL.save_loaded_asset(c)


def run():
    names = import_waves()
    for k in KINDS:
        cue(k, names)
    ns = {}
    exec(open(ROOT + "Tools/Content/fp_glory_moves.py", encoding="utf-8").read(), ns)
    s = ns["sounds"]()
    rig = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
    rig.set_editor_property("glory_kills", ns["build_all"](s))
    feel = unreal.load_asset("/Game/Aegis/Data/DA_FeelTuning")
    for k, v in FEEL.items():
        feel.set_editor_property(k, v)
    for a in (rig, feel):
        EAL.save_loaded_asset(a)
    print("MODIFIED: DA_FPRig", len(rig.get_editor_property("glory_kills")), "moves, DA_FeelTuning; heavy sounds:", [k for k in ("strain", "tear", "crush", "bladerip", "bone") if s[k]])


run()
