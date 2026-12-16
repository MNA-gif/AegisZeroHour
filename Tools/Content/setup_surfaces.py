"""GDD §10 Sound - physical surfaces for footsteps (re-runnable, PIE stopped).

Creates PM_Surface_<Name> in /Game/Aegis/Physics/Surfaces (surface types from DefaultEngine.ini: 1 Metal, 2 Concrete, 3 Wood,
4 Water, 5 Glass, 6 WetConcrete) and puts them on the level materials below (UMaterialInterface.PhysMaterial; simple
collision takes the physical material of material slot 0). Step sounds per surface: Project Settings > Game > Aegis Footsteps.
New materials: add them to MATERIALS and run again.
"""
import unreal

FOLDER = "/Game/Aegis/Physics/Surfaces"
SURFACES = {"Metal": unreal.PhysicalSurface.SURFACE_TYPE1, "Concrete": unreal.PhysicalSurface.SURFACE_TYPE2,
            "Wood": unreal.PhysicalSurface.SURFACE_TYPE3, "Water": unreal.PhysicalSurface.SURFACE_TYPE4,
            "Glass": unreal.PhysicalSurface.SURFACE_TYPE5, "WetConcrete": unreal.PhysicalSurface.SURFACE_TYPE6}
PORT = "/Game/Aegis/Environment/Port/"
MATERIALS = {
    # Chapter 1 port: always raining, so open concrete and asphalt are wet.
    "WetConcrete": [PORT + "Materials/MI_Port_Concrete", PORT + "Materials/MI_Port_Asphalt"],
    "Metal": [PORT + "Tripo/MI_Port_Container_40ft", PORT + "Materials/MI_Port_Rust", PORT + "Materials/MI_Port_DiamondPlate",
              PORT + "Materials/MI_Port_Walkway", PORT + "Materials/MI_Port_CorrugatedSteel", PORT + "Materials/MI_Port_Tanker",
              PORT + "Materials/MI_Port_Container_Orange", PORT + "Materials/MI_Port_Container_Green",
              PORT + "Materials/MI_Port_Container_Blue", PORT + "Materials/MI_Port_Container_Red",
              PORT + "Tripo/MI_Port_FuelTanker", PORT + "Tripo/MI_Port_FuelBarrel", PORT + "Tripo/MI_Port_CraneCabin",
              PORT + "Tripo/MI_Port_EscapeBoat"],
    "Wood": [PORT + "Materials/MI_Port_Planks", PORT + "Tripo/MI_Port_InterrogationTable"],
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
