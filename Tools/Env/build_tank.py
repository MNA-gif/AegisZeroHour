# Not in GDD (Nebil 12.12.2026) Tank: heavy enemy with armor plates that shed when shot; the spot of a broken plate glows yellow, one hit there kills.
# Run in the editor (PIE not running). Idempotent: builds BP_Enemy_Tank / DA_Enemy_Tank / DA_Vitals_Tank from the Rusher assets.
import unreal, json, vibeue

SRC = "/Game/Aegis/Characters/Enemies/Rusher/"
DST = "/Game/Aegis/Characters/Enemies/Tank/"
EAL = unreal.EditorAssetLibrary

if not EAL.does_directory_exist(DST):
    EAL.make_directory(DST)
for src, dst in [("DA_Vitals_Rusher", "DA_Vitals_Tank"), ("DA_Enemy_Rusher", "DA_Enemy_Tank"), ("BP_Enemy_Rusher", "BP_Enemy_Tank")]:
    if not EAL.does_asset_exist(DST + dst):
        print("CREATED:", EAL.duplicate_asset(SRC + src, DST + dst))

vit = unreal.load_asset(DST + "DA_Vitals_Tank")
vit.set_editor_property("max_health", 500.0)
vit.set_editor_property("max_armor", 0.0)
vit.set_editor_property("armor_plate_count", 0)
EAL.save_loaded_asset(vit)

# Plate positions: bone-space offsets measured from the model (see tank_plate_offsets.py), baked here.
PLATES = json.load(open(unreal.Paths.project_dir() + "Tools/Env/tank_plates.json")) if __import__("os").path.exists(unreal.Paths.project_dir() + "Tools/Env/tank_plates.json") else []

da = unreal.load_asset(DST + "DA_Enemy_Tank")
da.set_editor_property("vitals", vit)
da.set_editor_property("run_speed", 400.0)
da.set_editor_property("walk_speed", 160.0)
da.set_editor_property("can_be_staggered", False)
da.set_editor_property("can_be_glory_killed", False)
da.set_editor_property("hit_knockback", 0.0)
da.set_editor_property("ragdoll_impulse", 260.0)
da.set_editor_property("body_color", unreal.LinearColor(0.18, 0.2, 0.24, 1.0))
plates = []
for p in PLATES:
    d = unreal.AegisArmorPlateDef()
    d.set_editor_property("id", p["id"]); d.set_editor_property("bone", p["bone"])
    d.set_editor_property("offset", unreal.Vector(*p["offset"]))
    d.set_editor_property("rotation", unreal.Rotator(*p.get("rotation", [0, 0, 0])))
    d.set_editor_property("size", unreal.Vector(*p["size"]))
    d.set_editor_property("health", p.get("health", 70.0))
    plates.append(d)
da.set_editor_property("armor_plates", plates)
EAL.save_loaded_asset(da)

bp_path = DST + "BP_Enemy_Tank"
bp = unreal.load_asset(bp_path)
gen = bp.generated_class().get_path_name()
cdo = gen.replace("BP_Enemy_Tank_C", "Default__BP_Enemy_Tank_C")
print(vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties",
      {"instance": {"refPath": cdo}, "values": json.dumps({"EnemyData": DST + "DA_Enemy_Tank.DA_Enemy_Tank"})}))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp)
print("tank built, plates:", len(plates))
