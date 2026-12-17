# GDD §4.13 Emre — companion AI · Emre gets his own Tripo body (Emrecan 17.12.2026)
# BP_Emre (Tools/Env/build_emre.py) borrowed the Support enemy's Paragon mesh. This swaps in SK_Emre, the Tripo model
# made for him, animated by the Support archetype's ABP retargeted to the Tripo skeleton (setup_tripo_enemies.py
# already fixed SK_Emre's root scale and made its skeleton compatible with the shared Tripo one).
# Re-runnable. Run in the editor: exec(open(r"<project>/Tools/Content/setup_emre_tripo.py", encoding="utf-8").read())
import unreal

EAL = unreal.EditorAssetLibrary
BP = "/Game/Aegis/Characters/Companions/Emre/BP_Emre"
MESH = "/Game/Aegis/Characters/Companions/Emre/SK_Emre"
ABP = "/Game/Aegis/Characters/Enemies/Support/Tripo/ABP_Enemy_Support_Tripo"
SCALE = 1.72        # Tripo exports are 100 cm tall; Emre is a bit shorter than the soldiers (1.8)

bp = unreal.load_asset(BP)
mesh = unreal.load_asset(MESH)
abp = unreal.load_asset(ABP)
if not (bp and mesh and abp):
    raise RuntimeError("missing: %s" % [p for p, a in ((BP, bp), (MESH, mesh), (ABP, abp)) if not a])

# The Tripo mesh must share the Tripo skeleton the ABP was retargeted to.
master = unreal.load_asset("/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/SK_Ch1_Fedai_Skeleton")
skel = mesh.skeleton
if skel != master and master not in list(skel.get_editor_property("compatible_skeletons")):
    skel.set_editor_property("compatible_skeletons", list(skel.get_editor_property("compatible_skeletons")) + [master])
    EAL.save_loaded_asset(skel, False)
    print("MODIFIED: compatible skeleton on", skel.get_path_name())

comp = unreal.get_default_object(bp.generated_class()).get_editor_property("mesh")
comp.set_skeletal_mesh_asset(mesh)
comp.set_anim_instance_class(abp.generated_class())
comp.set_editor_property("relative_location", unreal.Vector(0, 0, -90))
comp.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))     # Tripo characters face +X
comp.set_editor_property("relative_scale3d", unreal.Vector(SCALE, SCALE, SCALE))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp, False)
print("MODIFIED:", BP, "-> SK_Emre + ABP_Enemy_Support_Tripo, scale", SCALE)
