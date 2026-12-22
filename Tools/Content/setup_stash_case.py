# GDD §4.12 stash (Nebil 22.12.2026): SM_StashCase, a sci-fi supply case with LED strips, own model made here with Geometry
# Script (no download). Slots: Shell, Armor, Edge (worn bevels), LED, Rubber. AAegisStash colours the LED slot in the resource
# colour and lets it flicker out when the stash is taken (DA_EconomyTuning, "Stash | Look").
# Run in the editor (PIE stopped). Re-runnable: the mesh is rebuilt in place, materials are only made once.
import unreal

EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty
PRIM, EDIT = unreal.GeometryScript_Primitives, unreal.GeometryScript_MeshEdits
DIR = "/Game/Aegis/Meshes/Props/Stash"
MESH = DIR + "/SM_StashCase"
SHELL, ARMOR, EDGE, LED, RUBBER = range(5)
V, V2 = unreal.Vector, unreal.Vector2D
UP = V(0, 0, 1)

# ---------------------------------------------------------------- materials
NOISE = """
struct F {
  float h(float3 p) { p = frac(p * 0.1031); p += dot(p, p.zyx + 31.32); return frac((p.x + p.y) * p.z); }
  float n(float3 p) { float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
} f;
float big = f.n(P * 0.09 + 50) * 0.6 + f.n(P * 0.31 + 90) * 0.4;
float scratch = smoothstep(0.72, 0.8, f.n(P * float3(0.35, 2.6, 2.6) + 200)) * smoothstep(0.45, 0.7, big);
float low = saturate(1 - P.z / 16.0) * (0.4 + 0.6 * big);
return float3(big, scratch, low);
"""


def new_material(name):
    path = DIR + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path), False
    print("CREATED:", path)
    return AT.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew()), True


def node(m, cls, x, y, **props):
    e = MEL.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def custom(m, code, out, inputs, x, y):
    e = node(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=out)
    pins = []
    for n, _ in inputs:
        p = unreal.CustomInput()
        p.set_editor_property("input_name", n)
        pins.append(p)
    e.set_editor_property("inputs", pins)
    for n, src in inputs:
        MEL.connect_material_expressions(src, "", e, n)
    return e


def materials():
    F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    sp = unreal.MaterialExpressionScalarParameter
    vp = unreal.MaterialExpressionVectorParameter
    case, new = new_material("M_StashCase")
    if new:
        pos = node(case, unreal.MaterialExpressionLocalPosition, -900, 0)
        n = custom(case, NOISE, F3, [("P", pos)], -700, 0)
        col = node(case, vp, -700, -250, parameter_name="Color", default_value=unreal.LinearColor(0.1, 0.1, 0.1, 1))
        met = node(case, sp, -700, 250, parameter_name="Metallic", default_value=0.6)
        rou = node(case, sp, -700, 350, parameter_name="Roughness", default_value=0.45)
        wear = node(case, sp, -700, 450, parameter_name="Wear", default_value=1.0)
        b = custom(case, "float3 c = C.rgb * lerp(1, 0.7 + 0.6 * N.x, W); c = lerp(c, float3(0.32, 0.33, 0.35), N.y * 0.5 * W); "
                         "return lerp(c, float3(0.05, 0.042, 0.035), N.z * 0.6 * W);", F3, [("C", col), ("N", n), ("W", wear)], -350, -100)
        r = custom(case, "return saturate(R + ((N.x - 0.5) * 0.35 + N.z * 0.3 - N.y * 0.1) * W);", F1, [("R", rou), ("N", n), ("W", wear)], -350, 200)
        MEL.connect_material_property(b, "", MP.MP_BASE_COLOR)
        MEL.connect_material_property(met, "", MP.MP_METALLIC)
        MEL.connect_material_property(r, "", MP.MP_ROUGHNESS)
        MEL.recompile_material(case)
        EAL.save_loaded_asset(case)
    led, new = new_material("M_StashLed")
    if new:
        pos = node(led, unreal.MaterialExpressionLocalPosition, -900, 0)
        t = node(led, unreal.MaterialExpressionTime, -900, 150)
        col = node(led, vp, -900, -250, parameter_name="Color", default_value=unreal.LinearColor(0.02, 0.25, 1, 1))
        glow = node(led, sp, -900, 300, parameter_name="Glow", default_value=12.0)
        # A slow band of light runs along the strips.
        e = custom(led, "float run = pow(0.5 + 0.5 * sin(P.x * 0.055 - T * 2.4), 6); return (C.rgb + 0.04) * G * (0.7 + 0.8 * run);",
                   F3, [("P", pos), ("T", t), ("C", col), ("G", glow)], -450, 0)
        base = node(led, unreal.MaterialExpressionConstant, -450, -200, r=0.015)
        ro = node(led, unreal.MaterialExpressionConstant, -450, 250, r=0.2)
        MEL.connect_material_property(base, "", MP.MP_BASE_COLOR)
        MEL.connect_material_property(ro, "", MP.MP_ROUGHNESS)
        MEL.connect_material_property(e, "", MP.MP_EMISSIVE_COLOR)
        MEL.recompile_material(led)
        EAL.save_loaded_asset(led)
    out = {LED: led}
    for slot, name, c, m, r, w in ((SHELL, "MI_StashCase_Shell", (0.12, 0.135, 0.15), 0.35, 0.45, 1.0),
                                   (ARMOR, "MI_StashCase_Armor", (0.022, 0.024, 0.028), 0.5, 0.42, 0.8),
                                   (EDGE, "MI_StashCase_Edge", (0.3, 0.31, 0.33), 0.9, 0.38, 1.0),
                                   (RUBBER, "MI_StashCase_Rubber", (0.012, 0.012, 0.012), 0.0, 0.8, 0.5)):
        p = DIR + "/" + name
        mi = EAL.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, case)
        MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*c, 1))
        for k, val in (("Metallic", m), ("Roughness", r), ("Wear", w)):
            MEL.set_material_instance_scalar_parameter_value(mi, k, val)
        EAL.save_loaded_asset(mi)
        out[slot] = mi
    return out


# ---------------------------------------------------------------- model (cm, x = length, pivot at the bottom centre)
body = unreal.DynamicMesh()


def opts(mat):
    o = unreal.GeometryScriptPrimitiveOptions()
    o.set_editor_property("polygroup_mode", unreal.GeometryScriptPrimitivePolygroupMode.PER_FACE)
    o.set_editor_property("material_id", mat)
    return o


def add(part, bevel, edge):
    if bevel > 0:
        b = unreal.GeometryScriptMeshBevelOptions()
        b.set_editor_property("bevel_distance", bevel)
        b.set_editor_property("infer_material_id", False)
        b.set_editor_property("set_material_id", edge)
        unreal.GeometryScript_MeshModeling.apply_mesh_polygroup_bevel(part, b)
    EDIT.append_mesh(body, part, unreal.Transform())


def box(at, size, mat, bevel=0.0, edge=EDGE, roll=0.0):
    part = unreal.DynamicMesh()
    PRIM.append_box(part, opts(mat), unreal.Transform(location=V(*at), rotation=unreal.Rotator(roll=roll, pitch=0, yaw=0)), *size,
                    origin=unreal.GeometryScriptPrimitiveOriginMode.CENTER)
    add(part, bevel, edge)


def extrude(profile, x, width, mat, bevel=0.0, edge=EDGE):
    """A (y, z) outline, counter-clockwise, pulled along x."""
    rot = unreal.MathLibrary.make_rotation_from_axes(V(0, 1, 0), V(0, 0, 1), V(1, 0, 0))
    part = unreal.DynamicMesh()
    PRIM.append_simple_extrude_polygon(part, opts(mat), unreal.Transform(location=V(x, 0, 0), rotation=rot),
                                       [V2(*p) for p in profile], width, origin=unreal.GeometryScriptPrimitiveOriginMode.CENTER)
    add(part, bevel, edge)


def disc(at, radius, depth, mat, side):
    part = unreal.DynamicMesh()
    PRIM.append_cylinder(part, opts(mat), unreal.Transform(location=V(*at), rotation=unreal.Rotator(roll=90 * side, pitch=0, yaw=0)),
                         radius, depth, 6 if radius > 6 else 24, origin=unreal.GeometryScriptPrimitiveOriginMode.CENTER)
    add(part, 0.0, EDGE)


def model():
    extrude([(-22, 4), (22, 4), (28, 11), (28, 31), (-28, 31), (-28, 11)], 0, 120, SHELL, 0.6)          # tub
    extrude([(-28, 37), (28, 37), (28, 44), (20, 54), (-20, 54), (-28, 44)], 0, 120, SHELL, 0.6)        # lid
    box((0, 0, 34), (116, 52, 8), ARMOR)                                                                # the seam between them
    box((0, 0, 34), (117.6, 53.6, 2.2), LED)                                                            # light all the way round it
    outline = [(-23, 2.4), (23, 2.4), (29.8, 10.4), (29.8, 44.8), (20.9, 55.8), (-20.9, 55.8), (-29.8, 44.8), (-29.8, 10.4)]
    for s in (-1, 1):
        extrude(outline, 34 * s, 9, ARMOR, 0.7)                                                         # clamp bands
        extrude(outline, 58.5 * s, 8, ARMOR, 0.9)                                                       # end frames
        # Strips on the slanted lid edge, between the bands and out to the end frames.
        for x, w in ((0, 54), (46.5, 12), (-46.5, 12)):
            box((x, 24.0 * s, 49.0), (w, 4.6, 1.6), ARMOR, 0.3, roll=-51.3 * s)
            box((x, 24.2 * s, 49.2), (w - 3, 1.9, 1.9), LED, roll=-51.3 * s)
        # Lock on both long sides.
        box((0, 28.6 * s, 32.5), (25, 4, 20), ARMOR, 0.9)
        disc((0, 31.0 * s, 32.5), 7.6, 1.6, EDGE, s)
        disc((0, 31.6 * s, 32.5), 5.6, 1.4, LED, s)
        disc((0, 32.0 * s, 32.5), 3.9, 1.6, ARMOR, s)
        # Armour plates and vents on the tub.
        for x in (-46.5, 46.5):
            box((x, 28.4 * s, 20.5), (11, 1.8, 14), ARMOR, 0.5)
        for x in (-22, 22):
            for i in range(4):
                box((x, 28.3 * s, 14.5 + 4 * i), (12, 1.2, 1.7), RUBBER)
        # Ends: light bar, grip.
        box((62.8 * s, 0, 45.5), (1.4, 26, 1.9), LED)
        for y in (-13, 13):
            box((65 * s, y, 27), (6, 3.4, 4.4), ARMOR, 0.5)
        box((67.4 * s, 0, 27), (3, 29, 4), RUBBER, 0.6, RUBBER)
        for y in (-17, 17):
            box((44 * s, y, 2.2), (17, 11, 4.4), RUBBER, 0.6, RUBBER)
    # Raised lid plate with ribs.
    box((0, 0, 54.4), (50, 29, 2.4), ARMOR, 0.7)
    for i in range(5):
        box((-16 + 8 * i, 0, 55.9), (3, 21, 1.2), SHELL, 0.3)


def save(mats):
    n = unreal.GeometryScriptSplitNormalsOptions()
    n.set_editor_property("split_by_opening_angle", True)
    n.set_editor_property("opening_angle_deg", 25.0)
    n.set_editor_property("split_by_face_group", False)
    unreal.GeometryScript_Normals.compute_split_normals(body, n, unreal.GeometryScriptCalculateNormalsOptions())
    unreal.GeometryScript_UVs.set_mesh_u_vs_from_box_projection(body, 0, unreal.Transform(scale=V(100, 100, 100)), unreal.GeometryScriptMeshSelection())
    if EAL.does_asset_exist(MESH):
        mesh = EAL.load_asset(MESH)
        w = unreal.GeometryScriptCopyMeshToAssetOptions()
        w.set_editor_property("enable_recompute_tangents", True)
        unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(body, mesh, w, unreal.GeometryScriptMeshWriteLOD())
        print("MODIFIED:", MESH)
    else:
        o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        o.set_editor_property("enable_collision", True)
        mesh = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(body, MESH, o)
        mesh = mesh[0] if isinstance(mesh, tuple) else EAL.load_asset(MESH)
        print("CREATED:", MESH)
    slots = []
    for i, name in enumerate(("Shell", "Armor", "Edge", "LED", "Rubber")):
        s = unreal.StaticMaterial()
        s.set_editor_property("material_interface", mats[i])
        s.set_editor_property("material_slot_name", name)
        slots.append(s)
    mesh.set_editor_property("static_materials", slots)
    sm = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    sm.remove_collisions(mesh)
    sm.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
    EAL.save_loaded_asset(mesh)
    print("triangles", mesh.get_num_triangles(0), "bounds", mesh.get_bounding_box())
    return mesh


mats = materials()
model()
mesh = save(mats)
da = EAL.load_asset("/Game/Aegis/Data/DA_EconomyTuning")
da.set_editor_property("stash_mesh", mesh)
da.set_editor_property("stash_mesh_scale", 1.0)
da.set_editor_property("stash_led_glow", 5.0)
da.set_editor_property("stash_glow_material", None)      # the LEDs replace the glow over the old wooden crate
EAL.save_loaded_asset(da)
print("MODIFIED: DA_EconomyTuning")
