# GDD §18.11 Chapter 1 buildings (Not in GDD, Karahan 22.12.2026: "minecraft'tan cikma gibi") · imports the Blender models
# of Tools/Content/Models/Buildings/*.fbx to /Game/Aegis/Environment/Buildings and builds their materials.
#   M_Bld_Facade   lit facade drawn from UV0 in metres: window grid, frames, floor slabs, stains, lamps behind some windows
#                  (a different pattern per building from its position). Instances MI_Bld_Facade (concrete flats) / _Glass (offices).
#   MI_Bld_*       flat weathered colours for the other slots, MI_Bld_Lit / MI_Bld_Beacon glow.
# Run in the editor (PIE stopped): exec(open(R + "Tools/Content/setup_ch1_buildings.py", encoding="utf-8").read())
# Set builtins.bld_only = ["SM_City_Crane", ...] first to import only some meshes. Safe to run again.
import unreal, os, glob, builtins

R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = R + "Tools/Content/Models/Buildings/"
DEST = "/Game/Aegis/Environment/Buildings"
MATS = DEST + "/Materials"
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
P = unreal.MaterialProperty
CT = unreal.CustomMaterialOutputType


def load(path):
    return unreal.load_asset(path) if EAL.does_asset_exist(path) else None


def fresh_material(name):
    m = load(MATS + "/" + name)
    if m:
        MEL.delete_all_material_expressions(m)
        return m
    print("CREATED:", MATS + "/" + name)
    return AT.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())


def node(m, cls, x, y, **props):
    n = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def sparam(m, name, val, y):
    return node(m, unreal.MaterialExpressionScalarParameter, -900, y, parameter_name=name, default_value=val)


def vparam(m, name, val, y):
    return node(m, unreal.MaterialExpressionVectorParameter, -900, y, parameter_name=name, default_value=unreal.LinearColor(*val, 1.0))


def custom(m, x, y, code, inputs, out):
    c = node(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=out)
    ins = []
    for n, _ in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    for n, src in inputs:
        MEL.connect_material_expressions(src, "", c, n)
    return c


def finish(m):
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    print("%s pixel instructions: %d" % (m.get_name(), MEL.get_statistics(m).num_pixel_shader_instructions))
    return m


COMMON = """
struct FB { float h(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031 + 0.37); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
  float vn(float2 p) { float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(h(i), h(i + float2(1,0)), f.x), lerp(h(i + float2(0,1)), h(i + float2(1,1)), f.x), f.y); } };
FB fb;
float seed = floor(fb.h(floor(Obj.xy / 100.0)) * 977.0);
"""
# out: rgb = lamp light, a = glass mask (1 = window glass)
WINDOWS = COMMON + """
float2 cs = float2(CellW, FloorH);
float2 g = UV / cs;
float2 id = floor(g);
float2 f = frac(g);
float2 aa = max(fwidth(g), 0.0005) * 0.75;
float2 half_ = float2(WinW, WinH) * 0.5;
float2 d = abs(f - float2(0.5, 0.52)) - half_;
float win = (1.0 - smoothstep(-aa.x, aa.x, d.x)) * (1.0 - smoothstep(-aa.y, aa.y, d.y));
float mull = 1.0 - (1.0 - smoothstep(0.02, 0.02 + aa.x * 1.5, abs(f.x - 0.5))) * (1.0 - saturate(aa.x * 4.0));   // the centre bar
win *= mull;
float r1 = fb.h(id + seed);
float r2 = fb.h(id * 1.7 + seed + 31.0);
float r3 = fb.h(id * 2.3 + seed + 77.0);
float floorOn = step(0.90, fb.h(float2(id.y, seed + 5.0)));                       // a floor where people still work
float zone = 0.45 + 1.1 * fb.vn(id * float2(0.16, 0.11) + seed);                  // lit windows come in clusters
float on = step(1.0 - saturate(Lit * zone + floorOn * Office), r1);
float3 warm = lerp(float3(1.0, 0.52, 0.20), float3(1.0, 0.74, 0.44), r2);
float3 cold = lerp(float3(0.62, 0.82, 1.0), float3(0.90, 0.96, 1.0), r2);
float3 col = lerp(warm, cold, step(1.0 - Cold, r3));
float curtain = lerp(1.0, 0.30, step(f.y, 0.52 + WinH * (r3 - 0.55)) * step(0.45, r2));
float inside = lerp(0.55, 1.15, saturate((f.y - (0.52 - half_.y)) / WinH));        // brighter near the ceiling lamp
float power = lerp(0.18, 1.0, r2 * r2);
return float4(col * on * power * curtain * inside * win, win);
"""
WALL = COMMON + """
float2 g = UV / float2(CellW, FloorH);
float aay = max(fwidth(g.y), 0.0005);
float slab_ = 1.0 - smoothstep(0.05, 0.05 + aay * 1.5, abs(frac(g.y + 0.5) - 0.5));
float grime = fb.vn(UV * float2(0.55, 0.05) + seed) * 0.6 + fb.vn(UV * 0.23 + seed) * 0.4;   // rain streaks run down
float tone = 0.75 + 0.5 * fb.h(float2(seed, 3.0));
float3 wall = Col * tone * lerp(0.55, 1.15, grime) * lerp(1.0, 1.35, slab_ * 0.6);
return lerp(wall, float3(0.012, 0.016, 0.022), Win);
"""


def facade():
    m = fresh_material("M_Bld_Facade")
    uv = node(m, unreal.MaterialExpressionTextureCoordinate, -900, -300)
    ob = node(m, unreal.MaterialExpressionObjectPositionWS, -900, -200)
    base = [("UV", uv), ("Obj", ob), ("CellW", sparam(m, "CellW", 3.0, -100)), ("FloorH", sparam(m, "FloorH", 3.0, 0))]
    w = custom(m, -500, -100, WINDOWS, base + [("WinW", sparam(m, "WinW", 0.5, 100)), ("WinH", sparam(m, "WinH", 0.46, 200)), ("Lit", sparam(m, "Lit", 0.22, 300)),
                                               ("Office", sparam(m, "Office", 0.0, 400)), ("Cold", sparam(m, "Cold", 0.2, 500))], CT.CMOT_FLOAT4)
    rgb = node(m, unreal.MaterialExpressionComponentMask, -250, -100, r=True, g=True, b=True, a=False)
    al = node(m, unreal.MaterialExpressionComponentMask, -250, 0, r=False, g=False, b=False, a=True)
    MEL.connect_material_expressions(w, "", rgb, "")
    MEL.connect_material_expressions(w, "", al, "")
    em = node(m, unreal.MaterialExpressionMultiply, -50, -100)
    MEL.connect_material_expressions(rgb, "", em, "A")
    MEL.connect_material_expressions(sparam(m, "Brightness", 2.0, 600), "", em, "B")
    c = custom(m, -50, 100, WALL, base + [("Col", vparam(m, "Color", (0.09, 0.088, 0.085), 700)), ("Win", al)], CT.CMOT_FLOAT3)
    ro = node(m, unreal.MaterialExpressionLinearInterpolate, -50, 250, const_a=0.82, const_b=0.12)
    MEL.connect_material_expressions(al, "", ro, "Alpha")
    MEL.connect_material_property(em, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(c, "", P.MP_BASE_COLOR)
    MEL.connect_material_property(ro, "", P.MP_ROUGHNESS)
    return finish(m)


def flat():
    """Weathered paint / concrete / steel: a colour, streaks of dirt from UV0 (metres), optional ribs (corrugated sheet), glow."""
    m = fresh_material("M_Bld_Flat")
    uv = node(m, unreal.MaterialExpressionTextureCoordinate, -900, -300)
    ob = node(m, unreal.MaterialExpressionObjectPositionWS, -900, -200)
    c = custom(m, -450, 0, COMMON + """
float dirt = fb.vn(UV * float2(1.3, 0.16) + seed) * 0.55 + fb.vn(UV * 2.1 + seed) * 0.30 + fb.vn(UV * 9.0) * 0.15;
float rust = smoothstep(1.0 - Rust, 1.25 - Rust, fb.vn(UV * float2(0.9, 0.35) + 9.0) * 0.6 + dirt * 0.5);
float3 b = Col * lerp(0.45, 1.2, dirt);
b = lerp(b, float3(0.16, 0.055, 0.020) * lerp(0.4, 1.2, dirt), rust);
return b;
""", [("UV", uv), ("Obj", ob), ("Col", vparam(m, "Color", (0.2, 0.2, 0.2), 0)), ("Rust", sparam(m, "Rust", 0.0, 150))], CT.CMOT_FLOAT3)
    n = custom(m, -450, 300, """
float x = frac(UV.x / RibW) * 6.2831853;
float fade = saturate(1.0 - fwidth(UV.x / RibW) * 2.0);
return normalize(float3(-cos(x) * Ribs * fade, 0.0, 1.0));
""", [("UV", uv), ("RibW", sparam(m, "RibWidth", 0.2, 300)), ("Ribs", sparam(m, "Ribs", 0.0, 400))], CT.CMOT_FLOAT3)
    em = node(m, unreal.MaterialExpressionMultiply, -100, 200)
    MEL.connect_material_expressions(vparam(m, "Glow", (0, 0, 0), 500), "", em, "A")
    MEL.connect_material_expressions(sparam(m, "GlowStrength", 1.0, 650), "", em, "B")
    MEL.connect_material_property(c, "", P.MP_BASE_COLOR)
    MEL.connect_material_property(n, "", P.MP_NORMAL)
    MEL.connect_material_property(sparam(m, "Metallic", 0.0, 750), "", P.MP_METALLIC)
    MEL.connect_material_property(sparam(m, "Roughness", 0.8, 850), "", P.MP_ROUGHNESS)
    MEL.connect_material_property(em, "", P.MP_EMISSIVE_COLOR)
    return finish(m)


def pane():
    """Window pane: a lamp behind half-closed blinds (or a dark one), smeared glass. UV0 in metres."""
    m = fresh_material("M_Bld_Pane")
    uv = node(m, unreal.MaterialExpressionTextureCoordinate, -900, -300)
    ob = node(m, unreal.MaterialExpressionObjectPositionWS, -900, -200)
    e = custom(m, -450, 0, COMMON + """
float s = UV.y / 0.055;
float aa = max(fwidth(s), 0.001);
float slat = lerp(smoothstep(0.30 - aa, 0.30 + aa, abs(frac(s) - 0.5) * 2.0), 0.62, saturate(aa));
float open_ = 0.35 + 0.65 * fb.h(floor(float2(UV.x / 1.6, 3.0)) + seed);        // each blind hangs differently
float blind = lerp(1.0, 0.22 + 0.78 * slat, open_);
float pool = 0.45 + 0.75 * fb.vn(UV * 0.9 + 4.0);                               // lamps and furniture behind it
float smear = 0.72 + 0.28 * fb.vn(UV * float2(7.0, 2.5));
return Col * blind * pool * smear * Strength;
""", [("UV", uv), ("Obj", ob), ("Col", vparam(m, "Color", (1.0, 0.6, 0.28), 0)), ("Strength", sparam(m, "Strength", 0.35, 150))], CT.CMOT_FLOAT3)
    MEL.connect_material_property(e, "", P.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(vparam(m, "Glass", (0.012, 0.016, 0.02), 300), "", P.MP_BASE_COLOR)
    MEL.connect_material_property(sparam(m, "Roughness", 0.14, 450), "", P.MP_ROUGHNESS)
    return finish(m)


def instance(parent, name, vec=None, sca=None):
    path = MATS + "/MI_Bld_" + name
    mi = load(path)
    if not mi:
        mi = AT.create_asset("MI_Bld_" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        print("CREATED:", path)
    MEL.set_material_instance_parent(mi, parent)
    for k, v in (vec or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v, 1.0))
    for k, v in (sca or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def materials():
    fa, fl = facade(), flat()
    out = {
        "Facade": instance(fa, "Facade", {"Color": (0.085, 0.082, 0.078)}, {"CellW": 3.0, "FloorH": 3.0, "WinW": 0.50, "WinH": 0.46, "Lit": 0.20, "Office": 0.0, "Cold": 0.14, "Brightness": 1.6}),
        "Glass": instance(fa, "Glass", {"Color": (0.030, 0.036, 0.045)}, {"CellW": 1.5, "FloorH": 3.6, "WinW": 0.88, "WinH": 0.72, "Lit": 0.09, "Office": 0.75, "Cold": 0.7, "Brightness": 1.1}),
    }
    for n, col, ro, me, ru in (
            ("Trim", (0.13, 0.127, 0.12), 0.85, 0, 0), ("Dark", (0.030, 0.031, 0.034), 0.8, 0, 0), ("Steel", (0.26, 0.075, 0.022), 0.6, 0.2, 0.45),
            ("Clad", (0.10, 0.125, 0.14), 0.55, 0.4, 0.25), ("Hull", (0.018, 0.024, 0.040), 0.5, 0.1, 0.42), ("HullRed", (0.16, 0.018, 0.014), 0.6, 0.1, 0.45),
            ("White", (0.36, 0.36, 0.34), 0.6, 0, 0.25), ("BoxA", (0.22, 0.030, 0.022), 0.6, 0.1, 0.3), ("BoxB", (0.025, 0.070, 0.17), 0.6, 0.1, 0.3),
            ("BoxC", (0.030, 0.105, 0.050), 0.6, 0.1, 0.3), ("BoxD", (0.27, 0.11, 0.018), 0.6, 0.1, 0.3), ("Paint", (0.24, 0.225, 0.18), 0.8, 0, 0.1),
            ("Wood", (0.085, 0.050, 0.028), 0.75, 0, 0), ("Card", (0.21, 0.13, 0.065), 0.9, 0, 0), ("Roof", (0.045, 0.048, 0.052), 0.75, 0.2, 0.3), ("Sign", (0.42, 0.41, 0.37), 0.6, 0, 0.2),
            ("Plaster", (0.21, 0.195, 0.16), 0.88, 0, 0.12), ("Blue", (0.022, 0.060, 0.145), 0.5, 0.1, 0.16), ("Red", (0.22, 0.022, 0.016), 0.5, 0.1, 0.1), ("Green", (0.026, 0.085, 0.045), 0.5, 0.1, 0.2),
            ("Orange", (0.30, 0.115, 0.016), 0.55, 0.1, 0.22), ("Teal", (0.030, 0.085, 0.082), 0.55, 0, 0.12), ("Rail", (0.045, 0.047, 0.050), 0.5, 0.5, 0.25)):
        ribs = {"Clad": (0.55, 0.25), "Roof": (0.5, 0.3), "BoxA": (0.6, 0.3), "BoxB": (0.6, 0.3), "BoxC": (0.6, 0.3), "BoxD": (0.6, 0.3)}.get(n, (0.0, 0.2))
        out[n] = instance(fl, n, {"Color": col}, {"Roughness": ro, "Metallic": me, "Rust": ru, "Ribs": ribs[0], "RibWidth": ribs[1]})
    pa = pane()
    out["PaneWarm"] = instance(pa, "PaneWarm", {"Color": (1.0, 0.56, 0.24)}, {"Strength": 0.42})
    out["PaneCold"] = instance(pa, "PaneCold", {"Color": (0.34, 0.52, 0.80)}, {"Strength": 0.055})
    out["PaneDark"] = instance(pa, "PaneDark", {"Color": (0.30, 0.42, 0.60)}, {"Strength": 0.006})
    out["Lit"] = instance(fl, "Lit", {"Color": (0.1, 0.08, 0.05), "Glow": (1.0, 0.62, 0.28)}, {"GlowStrength": 1.4})
    out["Beacon"] = instance(fl, "Beacon", {"Color": (0.1, 0.0, 0.0), "Glow": (1.0, 0.03, 0.015)}, {"GlowStrength": 30.0})
    out["RedLamp"] = instance(fl, "RedLamp", {"Color": (0.1, 0.0, 0.0), "Glow": (1.0, 0.04, 0.02)}, {"GlowStrength": 1.6})
    return out


def import_mesh(fbx):
    name = os.path.splitext(os.path.basename(fbx))[0]
    t = unreal.AssetImportTask()
    for k, v in {"filename": fbx, "destination_path": DEST, "destination_name": name, "replace_existing": True, "automated": True, "save": False}.items():
        t.set_editor_property(k, v)
    o = unreal.FbxImportUI()
    for k, v in {"import_mesh": True, "import_as_skeletal": False, "import_materials": False, "import_textures": False,
                 "mesh_type_to_import": unreal.FBXImportType.FBXIT_STATIC_MESH}.items():
        o.set_editor_property(k, v)
    d = o.get_editor_property("static_mesh_import_data")
    for k, v in {"combine_meshes": True, "auto_generate_collision": False, "generate_lightmap_u_vs": False, "normal_import_method": unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS}.items():
        d.set_editor_property(k, v)
    t.set_editor_property("options", o)
    AT.import_asset_tasks([t])
    return load(DEST + "/" + name)


def run_buildings():
    mats = materials()
    only = getattr(builtins, "bld_only", None)
    for fbx in sorted(glob.glob(SRC + "*.fbx")):
        name = os.path.splitext(os.path.basename(fbx))[0]
        if only and name not in only:
            continue
        mesh = import_mesh(fbx)
        slots = [str(s.material_slot_name) for s in mesh.static_materials]
        for i, slot in enumerate(slots):
            if slot in mats:
                mesh.set_material(i, mats[slot])
            else:
                print("  no material for slot", slot, "in", name)
        # Collision: the two roofs one can stand on use their own triangles, furniture gets a box, the rest has none (the walls behind it have it).
        SMS = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        SMS.remove_collisions(mesh)
        if name in ("SM_Bld_OfficeTop", "SM_Bld_GateRoof"):
            mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        elif name.startswith("SM_Prop_"):
            SMS.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
        EAL.save_loaded_asset(mesh)
        b = mesh.get_bounding_box()
        print("IMPORTED: %s size %.0f x %.0f x %.0f cm, slots %s" % (name, b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z, slots))
    print("BUILDINGS DONE")


run_buildings()
