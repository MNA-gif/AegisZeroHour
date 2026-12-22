# Shared helpers for materials, textures and meshes built from Python (chapter kits). exec() this file, then use the names.
import os
import unreal

AT, EAL, MEL, P = unreal.AssetToolsHelpers.get_asset_tools(), unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
F1, F3, F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT4
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())


def asset(folder, name, cls, factory):
    p = folder + "/" + name
    return (unreal.load_asset(p) if EAL.does_asset_exist(p) else None) or AT.create_asset(name, folder, cls, factory)


def imp(folder, name, file, **opts):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=file, destination_path=folder, destination_name=name, automated=True, replace_existing=True, save=False, **opts).items():
        t.set_editor_property(k, v)
    AT.import_asset_tasks([t])
    return unreal.load_asset(folder + "/" + name)


def texture(folder, name, file, kind, size=2048):
    """kind: color / normal / mask"""
    p = folder + "/" + name
    if EAL.does_asset_exist(p):
        return unreal.load_asset(p)
    t = imp(folder, name, file)
    t.set_editor_property("srgb", kind == "color")
    if kind == "normal":
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    elif kind == "mask":
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    t.set_editor_property("max_texture_size", size)
    EAL.save_loaded_asset(t)
    print("TEXTURE", name)
    return t


class Mat:
    def __init__(self, folder, name, blend=None, shading=None, domain=None, two_sided=False, **props):
        self.m = asset(folder, name, unreal.Material, unreal.MaterialFactoryNew()); self.i, self.params = 0, {}
        MEL.delete_all_material_expressions(self.m)
        if domain:
            self.m.set_editor_property("material_domain", domain)
        self.m.set_editor_property("blend_mode", blend or unreal.BlendMode.BLEND_OPAQUE)
        self.m.set_editor_property("shading_model", shading or unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        self.m.set_editor_property("two_sided", two_sided)
        for k, v in props.items():
            self.m.set_editor_property(k, v)

    def ex(self, cls, **kw):
        self.i += 1
        e = MEL.create_material_expression(self.m, cls, -900 - 260 * (self.i % 3), 80 * self.i)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    def scalar(self, name, v):
        if name not in self.params:
            self.params[name] = self.ex(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=v)
        return (self.params[name], "")

    def vector(self, name, v, pin=""):
        if name not in self.params:
            self.params[name] = self.ex(unreal.MaterialExpressionVectorParameter, parameter_name=name, default_value=unreal.LinearColor(*v))
        return (self.params[name], pin)

    def tex(self, name, t, kind="color"):
        T = unreal.MaterialSamplerType
        return (self.ex(unreal.MaterialExpressionTextureObjectParameter, parameter_name=name, texture=t,
                        sampler_type={"color": T.SAMPLERTYPE_COLOR, "normal": T.SAMPLERTYPE_NORMAL, "mask": T.SAMPLERTYPE_MASKS}[kind]), "")

    def node(self, cls, pin="", **kw):
        return (self.ex(cls, **kw), pin)

    def code(self, text, out, ins, **extra):
        c = self.ex(unreal.MaterialExpressionCustom, code=text, output_type=out); pins, outs = [], []
        for n in ins:
            q = unreal.CustomInput(); q.set_editor_property("input_name", n); pins.append(q)
        for n, t in extra.items():
            o = unreal.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", t); outs.append(o)
        c.set_editor_property("inputs", pins); c.set_editor_property("additional_outputs", outs)
        for n, (e, pin) in ins.items():
            assert MEL.connect_material_expressions(e, pin, c, n), n
        return c

    def out(self, e, prop, pin=""):
        assert MEL.connect_material_property(e, pin, prop), (prop, pin)

    def done(self):
        MEL.recompile_material(self.m); EAL.save_loaded_asset(self.m)
        s = MEL.get_statistics(self.m); print("MATERIAL", self.m.get_name(), "vs", s.num_vertex_shader_instructions, "ps", s.num_pixel_shader_instructions)
        return self.m


def inst(folder, name, parent, scalars=None, vectors=None, textures=None):
    mi = asset(folder, name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    for k, v in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*(tuple(v) + (1,))[:4]))
    for k, v in (textures or {}).items():
        MEL.set_material_instance_texture_parameter_value(mi, k, v)
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi)
    return mi


def mesh(folder, name, file, slots, nanite=False, collision="none"):
    """slots: slot name -> material. collision: none / complex (walk on it, shoot it) / box."""
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_materials=False, import_textures=False).items():
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in dict(auto_generate_collision=False, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE, normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, generate_lightmap_u_vs=False).items():
        d.set_editor_property(k, v)
    sm = imp(folder, name, file, options=ui)
    for i, s in enumerate(sm.static_materials):
        k = str(s.material_slot_name).split(".")[0]
        if k in slots:
            sm.set_material(i, slots[k])
    n = sm.get_editor_property("nanite_settings"); n.enabled = nanite; sm.set_editor_property("nanite_settings", n)
    if collision == "complex":
        sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    elif collision == "box":
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).add_simple_collisions(sm, unreal.ScriptCollisionShapeType.BOX)
    EAL.save_loaded_asset(sm)
    b = sm.get_bounds(); print("MESH", name, "tris", sm.get_num_triangles(0), "half size %.0f %.0f %.0f" % b.box_extent.to_tuple(), "at %.0f %.0f %.0f" % b.origin.to_tuple())
    return sm
