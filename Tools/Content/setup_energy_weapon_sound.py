# Vektor and ARC-9 sound like energy weapons (Nebil 24.12.2026): shot, cell out / in, charge-up, empty.
# Imports Tools/Content/Audio/EnergyWeapons (make_energy_weapon_sfx.py) and fills the two weapon assets. Run in the editor (PIE stopped). Re-runnable.
import os
import unreal

EAL = unreal.EditorAssetLibrary
SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/Audio/EnergyWeapons/"
DIR = "/Game/Aegis/Audio/SFX/EnergyWeapons"
VOLUME = {"Vektor": 0.85, "ARC9": 1.0}

tasks = []
for f in sorted(os.listdir(SRC)):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.destination_name = SRC + f, DIR, f[:-4]
    t.replace_existing, t.automated, t.save = True, True, False
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
S = lambda n: unreal.load_asset(DIR + "/SFX_" + n)
for t in tasks:
    w = unreal.load_asset(DIR + "/" + t.destination_name)
    w.set_editor_property("sound_class_object", unreal.load_asset("/Game/Audio/Classes/SFX"))
    EAL.save_loaded_asset(w)

for n, vol in VOLUME.items():
    d = unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_" + n)
    for k, v in (("fire_sounds", [S("%s_Fire_0%d" % (n, i)) for i in (1, 2, 3)]), ("fire_tail_sounds", []), ("fire_volume", vol), ("fire_pitch", 1.0),
                 ("reload_out_sound", S("Energy_CellOut")), ("reload_in_sound", S("Energy_CellIn")), ("dry_fire_sound", S("Energy_Dry"))):
        d.set_editor_property(k, v)
    # reload: cell out, cell in, charge-up (the times come from fp_weapon_moves.py); inspect: the second sound is the charge-up
    for prop, new in (("reload_move", [S("Energy_CellOut"), S("Energy_CellIn"), S(n + "_Charge")]), ("inspect_move", [None, S(n + "_Charge")])):
        m = d.get_editor_property(prop)
        ev = list(m.get_editor_property("events"))
        assert len(ev) == len(new), (n, prop, len(ev))
        for e, s in zip(ev, new):
            if s: e.set_editor_property("sound", s)
        m.set_editor_property("events", ev)
        d.set_editor_property(prop, m)
    print("MODIFIED:", d.get_name(), EAL.save_loaded_asset(d), [e.get_editor_property("sound").get_name() for p in ("reload_move", "inspect_move") for e in d.get_editor_property(p).get_editor_property("events")])
