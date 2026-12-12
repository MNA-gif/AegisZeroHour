# GDD §4.13 / §4.6 · DA_CompanionTuning (Turkish lines), BP_Emre, Overdrive texts in DA_CombatTuning, and a parked Emre + hack terminal in L_Test_Movement. Idempotent.
import unreal, json, vibeue
EAL = unreal.EditorAssetLibrary


def make(name, folder, cls, factory):
    p = folder + "/" + name
    if not EAL.does_asset_exist(p):
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, factory)
        print("CREATED:", p)
    return unreal.load_asset(p)


da = make("DA_CompanionTuning", "/Game/Aegis/Data", unreal.AegisCompanionTuning, unreal.DataAssetFactory())
lines = {
    "fragile_lines": ["Abi, sağ üstte keskin nişancı!", "Abi dikkat, uzakta bir nişancı var!", "Nişancı! Kafanı eğ abi!", "Abi, kırılgan bir hedef, tam karşıda!", "Şuradaki tüfekçiyi görüyor musun abi?"],
    "support_lines": ["Abi, şu teknisyen herkesi bağlıyor, önce onu vur!", "Destek birimi var, öncelik o abi!", "Şuna bak, müttefiklerini onarıyor!", "Abi, o destek askerini indir, yoksa bitmez!", "Kalkan açan biri var, ona odaklan!"],
    "rusher_lines": ["Abi, ağır bir hedef geliyor!", "Elit geliyor, hazırlan abi!", "Bu pek sıradan değil abi, dikkat!", "Büyük olan sana doğru yürüyor!"],
    "alarm_quips": ["Pardon, ben bir şey yapmadım!", "Ben değildim abi, yemin ederim!", "Alarm mı çaldı? Ben sadece duruyordum!", "Abi, bu sefer gerçekten ben değildim!"],
    "crouch_quips": ["Sessiz mod, tamam abi.", "Eğildim, eğildim, ses yok.", "Tamam, hayalet gibiyim."],
    "ammo_lines": ["Abi, tut!", "Mermin bitmiş abi, al şunu!", "Yakala abi, şarjör!", "Bu sana, boş durma!"],
    "hack_start_lines": ["Terminali bana bırak abi, sen etrafı kolla.", "Tamam, sistemi kırıyorum, beni koru!", "Bu eski model, beş dakikalık iş. Tamam, altı saniye."],
    "hack_done_lines": ["Hallettim abi! Kapı açık.", "Sistem bizim! Yürü abi.", "Girdim, çıktım, kimse anlamadı."],
    "chatter_lines": ["Bu soğuk beni öldürecek abi, parmaklarımı hissetmiyorum.", "Şu yeni silaha bak, annem görse bayılır... yok, bayılmaz.", "Anneme söz verdim abi, dönünce yemeğe gideceğim.", "Sen hiç konuşmuyorsun abi, tamam, anladım, ben konuşurum.", "Abi, sence kahve makinesi burada çalışır mı?"],
}
for k, v in lines.items():
    da.set_editor_property(k, v)
EAL.save_loaded_asset(da)
print("companion tuning ok")

# Overdrive texts (Turkish) on DA_CombatTuning
ct = unreal.load_asset("/Game/Aegis/Data/DA_CombatTuning")
if ct:
    ct.set_editor_property("overdrive_start_text", "UYARI: SINIRLAYICILAR DEVRE DIŞI — OVERDRIVE AKTİF")
    ct.set_editor_property("overdrive_end_text", "Sınırlayıcılar yeniden çevrimiçi.")
    EAL.save_loaded_asset(ct)
    print("overdrive texts ok")
else:
    print("MISSING DA_CombatTuning")

# BP_Emre
bp_path = "/Game/Aegis/Characters/Companions/Emre/BP_Emre"
if not EAL.does_asset_exist(bp_path):
    f = unreal.BlueprintFactory()
    f.set_editor_property("ParentClass", unreal.AegisCompanion)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_Emre", "/Game/Aegis/Characters/Companions/Emre", unreal.Blueprint, f)
    print("CREATED:", bp_path)
bp = unreal.load_asset(bp_path)
gen = bp.generated_class().get_path_name()
cdo = gen.replace("BP_Emre_C", "Default__BP_Emre_C")
print(vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties",
      {"instance": {"refPath": cdo}, "values": json.dumps({"Tuning": "/Game/Aegis/Data/DA_CompanionTuning.DA_CompanionTuning"})}))
# borrow the Support enemy's mesh + anim for now
sup = unreal.load_asset("/Game/Aegis/Characters/Enemies/Support/BP_Enemy_Support")
if sup:
    sc = unreal.get_default_object(sup.generated_class())
    mesh = sc.get_editor_property("mesh")
    cd = unreal.get_default_object(bp.generated_class())
    em = cd.get_editor_property("mesh")
    em.set_skeletal_mesh_asset(mesh.get_editor_property("skeletal_mesh_asset"))
    em.set_anim_instance_class(mesh.get_editor_property("anim_class"))
    em.set_editor_property("relative_location", unreal.Vector(0, 0, -90))
    em.set_editor_property("relative_rotation", unreal.Rotator(0, 0, -90))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
EAL.save_loaded_asset(bp)
print("BP_Emre ok")
