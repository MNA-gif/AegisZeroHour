# Art fix (Emrecan 15.12.2026) · docs/PROGRESS.md 15.12
# Rebuilds M_TripoPBR_v2 (texture defaults match their sampler types, so it compiles) and gives every
# imported Tripo mesh its own MI_<Name> with its BaseColor / Normal / Metallic / Roughness textures.
# Does not re-import anything. Run in the editor (PIE stopped):
#   exec(open(r"<project>/Tools/Content/fix_tripo_materials.py", encoding="utf-8").read())
import os, unreal
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
TRIPO_FIX_ONLY = True
exec(open(os.path.join(PROJECT, "Tools", "Content", "import_tripo_assets.py"), encoding="utf-8").read())
