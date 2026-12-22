# Rain of Chapter 4: the instances and data of Chapter 1 (setup_air.py) with the height map of the ocean platform (bake_rain_height.py). Re-runnable.
import unreal
EAL, L, MEL = unreal.EditorAssetLibrary, unreal.load_asset, unreal.MaterialEditingLibrary
A, D = "/Game/Aegis/Materials/Air/", "/Game/Aegis/Data/"; new = {}
def dup(a, b):
    return L(b) if EAL.does_asset_exist(b) else EAL.duplicate_asset(a, b)
for n, m in (("MI_Air_Rain", "MI_Air_RainCh4"), ("MI_Air_MistCh1", "MI_Air_MistCh4"), ("MI_Air_RainSpray", "MI_Air_RainSprayCh4"), ("MI_Air_RainSplash", "MI_Air_RainSplashCh4")):
    i = dup(A + n, A + m); MEL.set_material_instance_texture_parameter_value(i, "Map", L(A + "T_RainHeight_Ch4"))
    MEL.set_material_instance_vector_parameter_value(i, "MapMin", unreal.LinearColor(-12000, -6000, -3200, 0)); MEL.set_material_instance_vector_parameter_value(i, "MapSize", unreal.LinearColor(56000, 12000, 20000, 0))
    MEL.update_material_instance(i); EAL.save_loaded_asset(i); new[n] = i
d = dup(D + "DA_Air_Ch1", D + "DA_Air_Ch4"); src = L(D + "DA_Air_Ch1"); la = []
for l in src.get_editor_property("layers"): c = l.copy(); c.set_editor_property("material", new[l.get_editor_property("material").get_name()]); la.append(c)
d.set_editor_property("layers", la); d.set_editor_property("splash_material", new["MI_Air_RainSplash"]); EAL.save_loaded_asset(d)
w = dup(D + "DA_WeatherTuning", D + "DA_WeatherTuning_Ch4"); w.set_editor_property("air", d); EAL.save_loaded_asset(w); print("CREATED rain of chapter 4")
