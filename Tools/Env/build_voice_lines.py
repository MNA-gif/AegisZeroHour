# GDD §4.3 VALKYRIE lines + GDD §13 SFX captions: Turkish texts in DA_CombatTuning. Idempotent. Run in the editor, PIE off.
import unreal

EAL = unreal.EditorAssetLibrary
DA = "/Game/Aegis/Data/DA_CombatTuning"

VALKYRIE = {
    "ArmorPlateLost": "Zırh plakası kaybedildi.",
    "ArmorDepleted": "Zırh bütünlüğü sıfır.",
    "VitalsCritical": "Hayati değerler kritik.",
    "ChronoFull": "Chrono-Reflex hazır.",
    "BondDetected": "Enerji bağı tespit edildi. Kaynağı etkisiz hâle getir.",
    "SuppressorFailed": "Susturucu modülü arızalı.",
}
SFX = {
    "AttackTelegraph": "Düşman çığlığı",
    "ChainWindup": "Zincir şakırtısı",
    "OffScreenShot": "Görüş dışından nişan",
    "Explosion": "Patlama",
    "Alarm": "Alarm bağırışı",
}

da = unreal.load_asset(DA)
da.set_editor_property("valkyrie_lines", {unreal.Name(k): unreal.Text(v) for k, v in VALKYRIE.items()})
da.set_editor_property("sfx_captions", {unreal.Name(k): unreal.Text(v) for k, v in SFX.items()})
print("SAVED:", EAL.save_loaded_asset(da, False), len(da.get_editor_property("valkyrie_lines")), len(da.get_editor_property("sfx_captions")))
