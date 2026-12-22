# Stops the crash when a chapter loads in "UnrealEditor.exe <project> -game" (access violation at 0x0 in UnrealEd, called from
# UAnimSequence::PostLoad). An animation whose material / morph curves are not on its skeleton adds them while it loads, and the
# engine opens an editor transaction for that without checking GEditor, which is null in -game (AnimCurveMetadata.cpp,
# AddCurveMetaData). Retargeted Paragon clips (*_Tripo) bring such curves to our skeletons.
# This loads every animation in the editor, where that is safe, and saves only the skeletons that got new curves.
# Run it after retargeting or importing animations (editor closed); it prints "FIXCURVES DONE saved: 0" when nothing is missing:
#   UnrealEditor-Cmd.exe <project>.uproject -run=pythonscript -script="<path>/fix_skeleton_curves.py" -unattended -nullrhi
import unreal

EAL = unreal.EditorAssetLibrary
AR = unreal.AssetRegistryHelpers.get_asset_registry()
AR.search_all_assets(True)


def assets(*classes):
    return AR.get_assets(unreal.ARFilter(package_paths=["/Game"], recursive_paths=True,
                                         class_paths=[unreal.TopLevelAssetPath("/Script/Engine", c) for c in classes]))


def curves(skeleton):
    return set(str(n) for n in skeleton.get_curve_meta_data_names())


# The skeletons first: what they hold before any animation adds to them.
before = {}
for a in assets("Skeleton"):
    s = a.get_asset()
    if s:
        before[s.get_path_name()] = (s, curves(s))

for a in assets("AnimSequence", "PoseAsset"):
    if not a.get_asset():
        print("FIXCURVES NOT LOADED:", a.package_name)

saved = 0
for path, (skeleton, had) in sorted(before.items()):
    new = curves(skeleton) - had
    if new:
        ok = EAL.save_loaded_asset(skeleton, only_if_is_dirty=False)
        saved += 1 if ok else 0
        print("FIXCURVES %s %s: %d new curves" % ("SAVED" if ok else "SAVE FAILED", path, len(new)))
print("FIXCURVES DONE saved:", saved)
