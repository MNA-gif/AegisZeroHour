# GDD §18.1 Emre companion 2.0 · fills DA_CompanionTuning for the armed Emre: gun, shot / reload sounds, tracer, fire
# montage, supply packs, EMP grenade + blast look (DA_EmpBlastFX, blue copies of the slam ring / wall), sparks and the
# Turkish combat / supply / revive barks. Run in the editor (PIE stopped). Idempotent.
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def load(p):
    a = unreal.load_asset(p)
    if not a:
        print("MISSING:", p)
    return a


def mi(name, parent, vec=None, scal=None, folder="/Game/Aegis/Materials/FX"):
    path = folder + "/" + name
    m = unreal.load_asset(path)
    if not m:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        print("CREATED:", path)
    src = unreal.load_asset(parent)
    if isinstance(src, unreal.MaterialInstanceConstant):
        m.set_editor_property("parent", src.get_editor_property("parent"))
        for v in src.get_editor_property("scalar_parameter_values"):
            MEL.set_material_instance_scalar_parameter_value(m, v.parameter_info.name, v.parameter_value)
    else:
        m.set_editor_property("parent", src)
    for k, v in (vec or {}).items():
        MEL.set_material_instance_vector_parameter_value(m, k, v)
    for k, v in (scal or {}).items():
        MEL.set_material_instance_scalar_parameter_value(m, k, v)
    MEL.update_material_instance(m)
    EAL.save_loaded_asset(m)
    return m


def emp_blast_fx():
    path = "/Game/Aegis/Data/DA_EmpBlastFX"
    da = unreal.load_asset(path)
    if not da:
        da = EAL.duplicate_asset("/Game/Aegis/Data/DA_SlamFX", path)
        print("CREATED:", path)
    blue = unreal.LinearColor(0.55, 1.3, 3.2, 1.0)
    ring = mi("MI_EmpBlast_Ring", "/Game/Aegis/Materials/Slam/MI_ShockDust_Ring", {"Color": blue}, {"Opacity": 0.9})
    wall = mi("MI_EmpBlast_Wall", "/Game/Aegis/Materials/Slam/MI_ShockDust_Wall", {"Color": blue}, {"Opacity": 0.55})
    da.set_editor_property("dust_ring_material", ring)
    da.set_editor_property("dust_wall_material", wall)
    da.set_editor_property("flash_color", unreal.LinearColor(0.35, 0.7, 1.0, 1.0))
    for k, v in {"debris_count": 0, "debris_min": 0, "debris_max": 0, "wall_height_min": 160.0, "wall_height_max": 320.0}.items():
        try:
            da.set_editor_property(k, v)
        except Exception:
            pass
    EAL.save_loaded_asset(da)
    return da


def run():
    da = load("/Game/Aegis/Data/DA_CompanionTuning")
    # gun in the right hand (SK_Emre has no weapon socket: the hand bone)
    da.set_editor_property("weapon_mesh", load("/Game/Weapons/Pistol/Mesh/SK_Pistol"))
    da.set_editor_property("weapon_socket", "hand_r")
    da.set_editor_property("muzzle_socket", "Muzzle")
    # Grip solved from Primary_Fire_Med_Tripo: the hand-space axis that points forward while firing is the barrel (+Y of the
    # Lyra pistol), the hand-space up is the pistol's up. Location = palm centre. Scale undoes BP_Emre's mesh scale 1.72.
    da.set_editor_property("weapon_rotation", unreal.MathLibrary.make_rot_from_yz(unreal.Vector(0.333, -0.937, 0.110), unreal.Vector(-0.943, -0.331, 0.038)))
    da.set_editor_property("weapon_location", unreal.Vector(-1.5, -0.6, -1.6))
    da.set_editor_property("weapon_scale", 0.6)
    da.set_editor_property("shot_sound", load("/Game/Audio/Sounds/Weapons/Pistol/MSS_Weapons_Pistol_Fire"))
    da.set_editor_property("reload_sound", load("/Game/Audio/Sounds/Weapons/Pistol/Weapons_Pistol_ClipIn_01"))
    da.set_editor_property("tracer_fx", load("/Game/Effects/Particles/Weapons/NS_WeaponFire_Tracer"))
    da.set_editor_property("fire_montage", load("/Game/Aegis/Characters/Enemies/Support/Tripo/AM_Support_Fire_Tripo"))
    # supply
    da.set_editor_property("health_pack_mesh", load("/Game/Aegis/Meshes/Props/SM_Loot_BioGel_Small"))
    da.set_editor_property("ammo_pack_mesh", load("/Game/Aegis/Meshes/Props/SM_Loot_Ammo_Small"))
    da.set_editor_property("catch_health_sound", load("/Game/Audio/MetaSounds/sfx_Heal_nl_metaPreset"))
    da.set_editor_property("pack_scale", 1.7)   # readable in the air at 5-8 m
    da.set_editor_property("catch_ammo_sound", load("/Game/Audio/Sounds/SFX/Lyra_BasePickup_01"))
    # older DA values (10 % / 90 s from GDD §4.13) are replaced by §18.1
    da.set_editor_property("ammo_threshold", 0.2)
    da.set_editor_property("ammo_cooldown", 30.0)
    # revive
    da.set_editor_property("emp_mesh", load("/Engine/BasicShapes/Sphere"))
    da.set_editor_property("emp_material", load("/Engine/BasicShapes/BasicShapeMaterial"))
    da.set_editor_property("emp_blast_fx", emp_blast_fx())
    da.set_editor_property("emp_spark_fx", load("/Game/Effects/Particles/Impacts/NS_ImactSparksCharacter"))
    da.set_editor_property("emp_blast_sound", load("/Game/Audio/MetaSounds/sfx_Weapon_GrenadeExplosion_nl_meta"))
    da.set_editor_property("revive_sound", load("/Game/Audio/MetaSounds/sfx_Heal_nl_metaPreset"))
    lines = {
        "health_lines": ["Abi, tut! Can paketi!", "Al şunu abi, sarıl yaralarına!", "Kanıyorsun abi, yakala!", "Medkit geliyor, tut!"],
        "kill_lines": ["İndirdim!", "Bir tane daha gitti abi!", "Vurdum! Vurdum!", "Hah! Gördün mü abi?", "Bu da benden!"],
        "reload_lines": ["Şarjör!", "Dolduruyorum, beni kolla!", "Mermi bitti, değiştiriyorum!", "Bir saniye abi, şarjör!"],
        "glory_leave_lines": ["Abi, senin!", "O sersemledi, bitir onu abi!", "Sana bıraktım abi!", "Hadi abi, bitir işini!"],
        "praise_lines": ["Helal abi!", "Bu neydi öyle abi!", "Sen insan değilsin abi!", "Annem bunu görse inanmaz!"],
        "player_hurt_lines": ["Abi, iyi misin?!", "Abi, kendine dikkat et!", "Kan kaybediyorsun abi, siper al!", "Abi, biraz geri çekil!"],
        "downed_lines": ["Abi! Dayan, geliyorum!", "Hayır hayır hayır! Abi, geliyorum!", "Abi! Sakın gözünü kapatma!", "Dayan abi, iki saniye!"],
        "emp_lines": ["Eğil abi! EMP!", "Uzak durun ondan! EMP geliyor!", "Al size elektrik faturası!", "EMP atıyorum, kapat gözünü!"],
        "revive_lines": ["Kalk abi, kalk! Daha işimiz var.", "Tamam, tamam, buradasın. Kalk!", "Bir daha böyle korkutma beni abi!", "Hadi abi, annem seni sorar sonra!"],
    }
    for k, v in lines.items():
        da.set_editor_property(k, v)
    EAL.save_loaded_asset(da)
    print("DA_CompanionTuning ok")


run()
