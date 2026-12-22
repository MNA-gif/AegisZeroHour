"""GDD §6.1 row 4 - the HL-07 Vektor model: imports SM_Vektor (Tools/Content/Models/Weapons/build_vektor.py), its material instances, and
puts it into DA_Weapon_Vektor with the rifle hold of the Wraith (same envelope). Safe to run again; run on the test map."""
import unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
DIR = "/Game/Aegis/Weapons/Vektor"
kit = unreal.load_asset("/Game/Aegis/Environment/Arctic/Glacier/M_CampKit")
SLOTS = {"Shell": ((0.030, 0.033, 0.041), 0.35, 0.42, 0.25, 0.0), "Panel": ((0.36, 0.37, 0.39), 0.0, 0.38, 0.35, 0.0), "Steel": ((0.17, 0.175, 0.19), 0.95, 0.36, 0.4, 0.0), "Rubber": ((0.014, 0.014, 0.016), 0.0, 0.82, 0.2, 0.0),
         "Gold": ((0.62, 0.36, 0.085), 1.0, 0.30, 0.3, 0.0), "Glow": ((0.20, 0.34, 1.0), 0.0, 0.4, 0.0, 7.0), "Lens": ((0.004, 0.004, 0.006), 0.0, 0.2, 0.0, 0.0)}
mats = {n: inst(DIR, "MI_Vektor_" + n, kit, dict(Metallic=m, Roughness=r, Wear=w, Cover=0.0, Glow=g), dict(Color=c)) for n, (c, m, r, w, g) in SLOTS.items()}
sm = mesh(DIR, "SM_Vektor", ROOT + "Tools/Content/Models/Weapons/SM_Vektor.fbx", mats)
da, wraith = (unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_" + n) for n in ("Vektor", "Wraith"))
da.set_editor_property("view_mesh", sm)
for k in ("pistol_grip", "right_hand_grip", "left_hand_grip", "left_hand_magazine", "view_offset", "view_rotation", "sight_offset", "aim_eye_distance", "aim_rotation", "muzzle_offset"):
    da.set_editor_property(k, wraith.get_editor_property(k))
da.set_editor_property("view_offset", unreal.Vector(55.0, 14.0, -15.5)); da.set_editor_property("muzzle_offset", unreal.Vector(0, 53, 2.4)); da.set_editor_property("muzzle_light_color", unreal.LinearColor(0.35, 0.5, 1.0, 1))
print("VEKTOR", EAL.save_loaded_asset(da))
