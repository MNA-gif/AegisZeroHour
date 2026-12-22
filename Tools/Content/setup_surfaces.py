"""GDD §10 Sound - physical surfaces for footsteps (re-runnable, PIE stopped).

Creates PM_Surface_<Name> in /Game/Aegis/Physics/Surfaces (surface types from DefaultEngine.ini: 1 Metal, 2 Concrete, 3 Wood,
4 Water, 5 Glass, 6 WetConcrete, 7 Snow, 8 Sand) and puts them on the level materials below (UMaterialInterface.PhysMaterial; simple
collision takes the physical material of material slot 0). Step sounds per surface: Project Settings > Game > Aegis Footsteps.
New materials: add them to MATERIALS and run again.
"""
import unreal

FOLDER = "/Game/Aegis/Physics/Surfaces"
SURFACES = {"Metal": unreal.PhysicalSurface.SURFACE_TYPE1, "Concrete": unreal.PhysicalSurface.SURFACE_TYPE2,
            "Wood": unreal.PhysicalSurface.SURFACE_TYPE3, "Water": unreal.PhysicalSurface.SURFACE_TYPE4,
            "Glass": unreal.PhysicalSurface.SURFACE_TYPE5, "WetConcrete": unreal.PhysicalSurface.SURFACE_TYPE6,
            "Snow": unreal.PhysicalSurface.SURFACE_TYPE7, "Sand": unreal.PhysicalSurface.SURFACE_TYPE8}
ENV = "/Game/Aegis/Environment/"
PORT = ENV + "Port/"
GLACIER, DIG, BLD = ENV + "Arctic/Glacier/", ENV + "Desert/Dig/", ENV + "Buildings/Materials/"


def names(folder, prefix, text):
    return [folder + prefix + n for n in text.split()]


MATERIALS = {
    # Chapter 1 port: always raining, so open concrete and asphalt are wet.
    "WetConcrete": [PORT + "Materials/MI_Port_Concrete", PORT + "Materials/MI_Port_Asphalt"]
                   + names(PORT + "Materials/", "MI_PortW_", "YardGround DockConcrete PitFloor DockPit Helipad YardWall LaneWall MazeWall BridgePillar") + [BLD + "MI_Bld_Roof"],
    # Under a roof: dry.
    "Concrete": names(PORT + "Materials/", "MI_PortW_", "CustomsFloor Customs Tunnel Office OfficeCeiling") + names(BLD, "MI_Bld_", "Plaster White Trim")
                + names(DIG, "MI_", "Dig_Concrete Sandstone Sandstone_Tomb Sandstone_Outside"),
    "Snow": names(GLACIER, "MI_", "Glacier Glacier_Field Glacier_Shaft"),
    "Sand": names(DIG, "MI_", "Desert Desert_Flow Desert_Tunnel Desert_Mesas"),
    "Water": [PORT + "Materials/MI_PortW_Sea"],
    "Metal": [PORT + "Tripo/MI_Port_Container_40ft", PORT + "Materials/MI_Port_Rust", PORT + "Materials/MI_Port_DiamondPlate",
              PORT + "Materials/MI_Port_Walkway", PORT + "Materials/MI_Port_CorrugatedSteel", PORT + "Materials/MI_Port_Tanker",
              PORT + "Materials/MI_Port_Container_Orange", PORT + "Materials/MI_Port_Container_Green",
              PORT + "Materials/MI_Port_Container_Blue", PORT + "Materials/MI_Port_Container_Red",
              PORT + "Tripo/MI_Port_FuelTanker", PORT + "Tripo/MI_Port_FuelBarrel", PORT + "Tripo/MI_Port_CraneCabin",
              PORT + "Tripo/MI_Port_EscapeBoat"]
             + names(PORT + "Materials/", "MI_PortW_", "BridgeDeck RampPlate Corrugated") + names(BLD, "MI_Bld_", "Rail Steel Clad Hull HullRed Dark Blue")
             + names(GLACIER, "MI_Camp_", "Metal Paint Dark Trim") + names(DIG, "MI_Dig_", "Steel Hull Paint Gold Case"),
    "Wood": [PORT + "Materials/MI_Port_Planks", PORT + "Tripo/MI_Port_InterrogationTable", PORT + "Materials/MI_PortW_Planks", BLD + "MI_Bld_Wood", DIG + "MI_Dig_Wood"],
}

tools = unreal.AssetToolsHelpers.get_asset_tools()
pms = {}
for name, st in SURFACES.items():
    path = "%s/PM_Surface_%s" % (FOLDER, name)
    pm = unreal.load_asset(path)
    if not pm:
        pm = tools.create_asset("PM_Surface_" + name, FOLDER, unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
        print("CREATED:", path)
    if pm.get_editor_property("surface_type") != st:
        pm.set_editor_property("surface_type", st)
    unreal.EditorAssetLibrary.save_loaded_asset(pm)
    pms[name] = pm

for name, paths in MATERIALS.items():
    for p in paths:
        m = unreal.load_asset(p)
        if not m:
            print("MISSING:", p)
            continue
        # A material instance uses its own PhysMaterial only with bOverridePhysMaterial on.
        over = isinstance(m, unreal.MaterialInstance) and not m.get_editor_property("override_phys_material")
        if m.get_editor_property("phys_material") != pms[name] or over:
            m.set_editor_property("phys_material", pms[name])
            if isinstance(m, unreal.MaterialInstance):
                m.set_editor_property("override_phys_material", True)
            unreal.EditorAssetLibrary.save_loaded_asset(m)
            print("MODIFIED:", p, "->", name)
print("done")
