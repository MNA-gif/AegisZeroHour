# GDD §4.11 workbench screen · imports the weapon illustrations (Tools/Content/UI/Workbench/*.png, rendered from the weapon models by Tools/Content/Models/Weapons/render_cards.py)
# and fills DA_HUD.WorkbenchCards. Safe to run again (PIE stopped).
import unreal, os

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC, DST = PROJ + "Tools/Content/UI/Workbench/", "/Game/Aegis/UI/Workbench"
EAL = unreal.EditorAssetLibrary
CARDS = {   # tab id: (short name, type)
    "Wraith": ("WRAITH", "SUBMACHINE GUN"),
    "Breacher": ("BREACHER", "SHOTGUN"),
    "Kodiak": ("KODIAK", "ASSAULT RIFLE"),
    "Vektor": ("VEKTOR", "GRAVITY RIFLE"),
    "ARC9": ("ARC-9", "ARC CANNON"),
    "Armor": ("ARMOR", "SUIT UPGRADES"),
}

tasks = []
for f in sorted(os.listdir(SRC)):
    t = unreal.AssetImportTask()
    for k, v in (("filename", SRC + f), ("destination_path", DST), ("automated", True), ("replace_existing", True), ("save", False)):
        t.set_editor_property(k, v)
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for f in sorted(os.listdir(SRC)):
    tex = unreal.load_asset(DST + "/" + f[:-4])
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SHARPEN2)   # the cards show it at 1/5 size
    tex.set_editor_property("never_stream", True)
    EAL.save_loaded_asset(tex)
    print("MODIFIED:", tex.get_path_name())

hud = unreal.load_asset("/Game/Aegis/UI/DA_HUD")
cards = {}
for tab, (short, kind) in CARDS.items():
    c = unreal.AegisWorkbenchCard()
    c.set_editor_property("art", unreal.load_asset(DST + "/T_WB_" + tab))
    shape = DST + "/T_WB_" + tab + "_Shape"
    if EAL.does_asset_exist(shape):
        c.set_editor_property("shape", unreal.load_asset(shape))
    c.set_editor_property("short_name", unreal.Text(short))
    c.set_editor_property("type_name", unreal.Text(kind))
    cards[tab] = c
hud.set_editor_property("workbench_cards", cards)
EAL.save_loaded_asset(hud)
print("MODIFIED:", hud.get_path_name(), len(cards), "cards")
