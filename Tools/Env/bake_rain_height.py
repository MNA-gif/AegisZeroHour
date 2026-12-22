# GDD §19.7 · height of the first surface under the sky, 50 cm per pixel, as a 16 bit texture: the rain material stops its drops
# there, so it never rains (snows, blows sand) through a roof. Chapter open, PIE stopped. Run again after the roofs change.
import os, struct, zlib
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
# level: (x0, y0, pixels x, pixels y, cm per pixel, lowest z, height range); setup_air*.py needs the same numbers (MapMin, MapSize)
AREAS = {"L_Ch1_RustyRain": ("Ch1", (-19500, -10000, 940, 350, 50, -1600, 6800)), "L_Ch2_WhiteSilence": ("Ch2", (-11000, -9000, 930, 360, 50, -3200, 7000)),
         "L_Ch3_CrimsonTemple": ("Ch3", (-12000, -12000, 1180, 480, 50, -3200, 7000)),
         "L_Ch4_NeonAbattoir": ("Ch4", (-12000, -6000, 1120, 240, 50, -3200, 20000))}
KEY, (X0, Y0, NX, NY, C, Z0, ZS) = AREAS[w.get_name()]
DIR, NAME = "/Game/Aegis/Materials/Air", "T_RainHeight_" + KEY
V, trace, CH, NO = unreal.Vector, unreal.SystemLibrary.line_trace_single, unreal.TraceTypeQuery.ECC_VISIBILITY, unreal.DrawDebugTrace.NONE
# wings, masts and towers do not hold back a storm that blows sideways
OPEN = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if any(k in a.get_actor_label() for k in ("Camp_CargoPlane", "Camp_WinchTower", "Camp_Guide", "Camp_Radio"))]
rows = []
for j in range(NY):
    row = bytearray(b"\0")
    y = Y0 + (j + 0.5) * C
    for i in range(NX):
        x = X0 + (i + 0.5) * C
        if KEY == "Ch4" and x > 18900: row += b"\xff\xff"; continue          # the palace stands above the clouds: no rain at all
        h = trace(w, V(x, y, 5000), V(x, y, Z0), CH, False, OPEN, NO, True)
        z = h.to_tuple()[5].z if h else Z0
        row += struct.pack(">H", int(max(0, min(65535, (z - Z0) / ZS * 65535))))
    rows.append(bytes(row))
chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", NX, NY, 16, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"".join(rows), 6)) + chunk(b"IEND", b"")
path = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "Content", "Textures", NAME + ".png")
open(path, "wb").write(png)
t = unreal.AssetImportTask()
for k, v in dict(filename=path, destination_path=DIR, destination_name=NAME, automated=True, replace_existing=True, save=False).items():
    t.set_editor_property(k, v)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
tex = unreal.load_asset(DIR + "/" + NAME)
tex.set_editor_property("srgb", False)
tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
tex.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)
tex.set_editor_property("never_stream", True)
tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP); tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
unreal.EditorAssetLibrary.save_loaded_asset(tex)
print("HEIGHT", tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), "bytes", len(png))
