# GDD §4.8 Glory Kill · enemy flinch montages for the animated executions (hit from the front / from behind).
# Copies the Paragon HitReact animations of each enemy skeleton, adds the FullBody curve (= 1, so the Paragon ABP
# plays them full-body through its UpperBody slot), makes UpperBody montages and sets GloryHitFront/BackMontage on
# every enemy data asset that uses that skeleton (found through its StaggerMontage).
# Run in the editor (PIE stopped):  exec(open(r"<project>/Tools/Content/setup_glory_reacts.py", encoding="utf-8").read())

import unreal

EAL = unreal.EditorAssetLibrary
AML = unreal.AnimationLibrary
MS = unreal.AnimMontageService

# skeleton name -> (role folder that owns the new assets, front anim, back anim)
SOURCES = {
    "Kallari_Skeleton": ("Rusher", "/Game/ParagonKallari/Characters/Heroes/Kallari/Animations/HitReact_Front",
                         "/Game/ParagonKallari/Characters/Heroes/Kallari/Animations/HitReact_Back"),
    "Murdock_Skeleton": ("GlassCannon", "/Game/ParagonMurdock/Characters/Heroes/Murdock/Animations/HitReact_Fwd",
                         "/Game/ParagonMurdock/Characters/Heroes/Murdock/Animations/HitReact_Bwd"),
    "Belica_Skeleton": ("Support", "/Game/ParagonLtBelica/Characters/Heroes/Belica/Animations/HitReact_Front",
                        "/Game/ParagonLtBelica/Characters/Heroes/Belica/Animations/HitReact_Back"),
}


def make(role, src, side):
    folder = "/Game/Aegis/Characters/Enemies/%s/Animations" % role
    seq_path = "%s/A_%s_GloryHit_%s" % (folder, role, side)
    if not EAL.does_asset_exist(seq_path):
        EAL.duplicate_asset(src, seq_path)
        print("CREATED:", seq_path)
    seq = unreal.load_asset(seq_path)
    curves = AML.get_animation_curve_names(seq, unreal.RawCurveTrackTypes.RCT_FLOAT)
    if "FullBody" not in [str(c) for c in curves]:
        AML.add_curve(seq, "FullBody", unreal.RawCurveTrackTypes.RCT_FLOAT, False)
        AML.add_float_curve_keys(seq, "FullBody", [0.0, seq.get_play_length()], [1.0, 1.0])
        print("MODIFIED: FullBody curve on", seq_path)
    EAL.save_loaded_asset(seq)

    mon_name = "AM_%s_GloryHit_%s" % (role, side)
    mon_path = "%s/%s" % (folder, mon_name)
    if not EAL.does_asset_exist(mon_path):
        print("CREATED:", MS.create_montage_from_animation(seq_path, folder, mon_name))
    MS.set_slot_name(mon_path, 0, "UpperBody")
    MS.set_blend_in(mon_path, 0.05)
    MS.set_blend_out(mon_path, 0.15)
    mon = unreal.load_asset(mon_path)
    EAL.save_loaded_asset(mon)
    return mon


made = {}
for skel, (role, front, back) in SOURCES.items():
    made[skel] = (make(role, front, "Front"), make(role, back, "Back"))

ar = unreal.AssetRegistryHelpers.get_asset_registry()
flt = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/AegisGameplay", "AegisEnemyData")], package_paths=["/Game/Aegis"], recursive_paths=True)
n = 0
for a in ar.get_assets(flt):
    d = a.get_asset()
    st = d.get_editor_property("stagger_montage")
    if not st:
        continue
    skel = st.get_skeleton().get_name()
    if skel not in made:
        continue
    d.set_editor_property("glory_hit_front_montage", made[skel][0])
    d.set_editor_property("glory_hit_back_montage", made[skel][1])
    EAL.save_loaded_asset(d)
    n += 1
    print("MODIFIED:", a.package_name, skel)
print("enemy data updated:", n)
