"""Not in GDD (Emrecan 22.12.2026) · the pistol (key 2) and the knife (key 3) that are always carried.
Pistol: the Lyra pistol cut into frame, slide and magazine by its bones (make_parts), so the slide works and the magazine changes.
Knife slot: own plasma greatsword for two hands (Models/Weapons/build_knife.py, burning blade = M_BladeBeam / M_BladeHalo / M_BladeSpine, swing trail = M_BladeTrail,
thrown crescent = M_BladeWave, swings and executions = knife_moves.py). Sounds: make_sidearm_sfx.py. Makes DA_Weapon_Pistol / DA_Weapon_Knife with their moves (draw, reload, swings), puts them
into DA_WeaponRules.Sidearms and gives the number keys 6 and 7 to the last weapons. Safe to run again (PIE stopped, test map)."""
import unreal
ROOT_ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(ROOT_ + "Tools/Content/mat_lib.py", encoding="utf-8").read())
exec(open(ROOT_ + "Tools/Content/setup_fp_arms.py", encoding="utf-8").read().rsplit("\nrun()", 1)[0])
V, RT, TF = unreal.Vector, unreal.Rotator, unreal.Transform
KM = unreal.MathLibrary
WD = "/Game/Aegis/Data/Weapons"
OUT = "/Game/Aegis/Weapons"
SND = "/Game/Audio/Sounds/"


def snds(path, *nums):
    return [s for s in (unreal.load_asset(path % n) for n in nums) if s]


SFX = "/Game/Aegis/Audio/Sidearms"
SFX_REIMPORT = globals().get("SFX_REIMPORT", False)          # True after make_sidearm_sfx.py has run again


def sfx(name):
    return unreal.load_asset(SFX + "/SFX_" + name)


def import_sounds():
    import glob
    mine = unreal.load_asset("/Game/Aegis/Audio/Mix/SC_Player")
    for f in sorted(glob.glob(ROOT_ + "Tools/Content/Audio/Sidearms/SFX_*.wav")):
        n = os.path.splitext(os.path.basename(f))[0]
        if SFX_REIMPORT or not EAL.does_asset_exist(SFX + "/" + n):
            w = imp(SFX, n, f); w.set_editor_property("sound_class_object", mine); w.set_editor_property("looping", n.endswith("_Loop"))
            print("SOUND", n, EAL.save_loaded_asset(w))


# ---------------------------------------------------------------- pistol parts
def make_parts():
    sk = unreal.load_asset("/Game/Weapons/Pistol/Mesh/SK_Pistol")
    ref = unreal.load_asset("/Game/Weapons/Pistol/Mesh/SM_Pistol").get_bounding_box()
    GA, Q, BW = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries, unreal.GeometryScript_BoneWeights

    def load():
        dm = unreal.DynamicMesh()
        GA.copy_mesh_from_skeletal_mesh(sk, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
        return dm

    dm = load()
    names = [str(b.name) for b in next(x for x in BW.get_all_bones_info(dm) if hasattr(x, "__len__") and not isinstance(x, unreal.DynamicMesh))]
    owner = {}
    for v in range(Q.get_num_vertex_i_ds(dm)):
        r = BW.get_largest_vertex_bone_weight(dm, v)
        w = next((x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, unreal.GeometryScriptBoneWeight)), None)
        owner[v] = names[w.bone_index] if w and 0 <= w.bone_index < len(names) else "Root"
    b = Q.get_mesh_bounding_box(dm)
    shift = V((ref.min.x + ref.max.x - b.min.x - b.max.x) / 2, (ref.min.y + ref.max.y - b.min.y - b.max.y) / 2, ref.max.z - b.max.z)
    print("SK box", b.min.to_tuple(), b.max.to_tuple(), "SM box", ref.min.to_tuple(), ref.max.to_tuple(), "bones", {n: list(owner.values()).count(n) for n in names})
    made = {}
    for part, bones in (("Frame", None), ("Slide", ("Slide", "Door")), ("Magazine", ("Magazine",))):
        dm = load(); drop = []
        for t in range(Q.get_num_triangle_i_ds(dm)):
            idx, ok = Q.get_triangle_indices(dm, t)
            if not ok:
                continue
            own = [owner.get(i) for i in (idx.x, idx.y, idx.z)]
            mine = sum(o in bones for o in own) >= 2 if bones else sum(o in ("Slide", "Door", "Magazine") for o in own) < 2
            if not mine:
                drop.append(t)
        lst = unreal.GeometryScript_List.convert_array_to_index_list(drop, unreal.GeometryScriptIndexType.TRIANGLE)
        dm, _ = unreal.GeometryScript_MeshEdits.delete_triangles_from_mesh(dm, lst)
        dm = unreal.GeometryScript_MeshRepair.compact_mesh(unreal.GeometryScript_MeshRepair.remove_unused_vertices(dm))
        dm = BW.discard_bones_from_mesh(dm)
        dm = unreal.GeometryScript_MeshTransforms.translate_mesh(dm, shift)
        path = OUT + "/Pistol/SM_Pistol_" + part
        if EAL.does_asset_exist(path):
            sm = unreal.load_asset(path); o = unreal.GeometryScriptCopyMeshToAssetOptions()
            o.enable_recompute_normals = False; o.enable_recompute_tangents = False
            GA.copy_mesh_to_static_mesh(dm, sm, o, unreal.GeometryScriptMeshWriteLOD())
        else:
            o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
            o.enable_recompute_normals = False; o.enable_recompute_tangents = False; o.enable_nanite = False; o.enable_collision = False
            sm, _ = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, o)
        sm.set_material(0, unreal.load_asset("/Game/Weapons/Pistol/Materials/MI_Weapon_Pistol"))
        EAL.save_loaded_asset(sm); made[part] = sm
        x = sm.get_bounding_box(); print("PART", part, sm.get_num_triangles(0), [round(v, 1) for v in x.min.to_tuple() + x.max.to_tuple()])
    return made


def slide_keys(*kv):
    out = []
    for t, v in kv:
        s = unreal.AegisFPScalarKey(); s.set_editor_property("time", t); s.set_editor_property("value", v); out.append(s)
    return out


def with_parts(m, slide=(), mag=None, blend=0.0):
    m.set_editor_property("slide", slide_keys(*slide)); m.set_editor_property("blend_in", blend)
    if mag:
        m.set_editor_property("magazine_times", V(*mag))
    return m


def weapon_asset(name, values):
    path = WD + "/DA_Weapon_" + name
    da = unreal.load_asset(path) if EAL.does_asset_exist(path) else EAL.duplicate_asset(WD + "/DA_Weapon_Wraith", path)
    for k, v in values.items():
        da.set_editor_property(k, v)
    print("WEAPON", name, EAL.save_loaded_asset(da))
    return da


def pistol(parts):
    P = SND + "Weapons/Pistol/Weapons_Pistol_"
    hold = belica_hold()
    right, left, mag, _ = grips_for("SM_Pistol", hold)
    # Draw: it comes up canted, the left hand racks the slide, then takes the grip.
    draw = with_parts(move("PistolDraw", 0.62,
        weapon=[pk(0.0, (-3, 2, -4), (14, 6, -14)), pk(0.17, (-3, -3.5, 2.2), (7, 7, -30)), pk(0.27, (-4.6, -3.5, 2.5), (11, 8, -32)), pk(0.31, (-1.2, -3.4, 2.0), (3, 7, -27)),
                pk(0.42, (-1, -1.5, 1.0), (2, 3, -12)), pk(0.62)],
        camera=[pk(0.0), pk(0.27, (0, 0, 0), (-0.35, 0.2, -0.5)), pk(0.32, (0, 0, 0), (0.4, 0, 0.3)), pk(0.62)],
        left=[hk(0.0, loc=(-4, -8, -12), curl=0.6), hk(0.16, loc=(2.0, -1.0, 12.5), rot=(0, 0, 0), curl=0.75), hk(0.19, loc=(2.0, -1.0, 12.0), curl=1.1),
              hk(0.27, loc=(-2.4, -1.0, 12.4), curl=1.1), hk(0.33, loc=(-6.0, -3.0, 9.0), curl=0.7), hk(0.46, curl=0.9), hk(0.62)],
        events=[ek(0.18, "Sound", sound=sfx("Pistol_SlideBack")), ek(0.295, "Sound", sound=sfx("Pistol_SlideHome"))]), slide=((0.0, 0), (0.19, 0), (0.27, 1), (0.295, 1), (0.315, 0)))
    # Reload: a flick throws the old magazine out, the left hand brings the new one up and slaps it home, racks the slide and is back on the grip.
    reload_ = with_parts(move("PistolReload", 1.0,
        weapon=[pk(0.0), pk(0.05, (-1, -1.0, 1.5), (6, 3, -12)), pk(0.11, (-2.5, -6.5, 7.0), (24, -14, 46)), pk(0.18, (-3, -6.2, 6.2), (20, -13, 36)), pk(0.40, (-3, -6.0, 6.4), (22, -14, 34)),
                pk(0.52, (-3, -6.0, 6.0), (21, -13, 33)), pk(0.555, (-3, -5.6, 8.8), (28, -11, 30)), pk(0.62, (-3.2, -4.4, 4.0), (12, 2, -12)),
                pk(0.69, (-3, -3.5, 2.8), (7, 7, -32)), pk(0.76, (-5.6, -3.5, 3.2), (12, 8, -34)), pk(0.80, (-0.4, -3.2, 2.2), (1, 6, -26)), pk(0.88, (-1, -1.2, 0.8), (3, 2, -9)), pk(1.0)],
        camera=[pk(0.0), pk(0.11, (0, 0, 0), (0.5, 0.3, -1.0)), pk(0.20, (0, 0, 0), (0.1, 0.2, -0.4)), pk(0.52, (0, 0, 0), (-0.2, 0.2, -0.4)), pk(0.555, (0, 0, 0), (1.1, 0.1, 0.5)), pk(0.63, (0, 0, 0), (-0.1, 0.1, -0.2)),
                pk(0.76, (0, 0, 0), (-0.4, 0.3, -0.6)), pk(0.80, (0, 0, 0), (0.7, 0, 0.5)), pk(1.0)],
        left=[hk(0.0), hk(0.08, loc=(-3, -2, -7), curl=0.6), hk(0.22, loc=(-8, -8, -44), curl=1.2), hk(0.34, loc=(-8, -8, -44), curl=1.1, bone="Magazine"),
              hk(0.46, loc=(-2.0, -1.0, -11), bone="Magazine"), hk(0.515, loc=(-0.3, 0, -5.0), bone="Magazine"), hk(0.55, bone="Magazine"), hk(0.585, loc=(0, 0, 0.4), curl=0.9, bone="Magazine"),
              hk(0.64, loc=(-3.0, -2.5, 6.0), curl=0.7), hk(0.68, loc=(2.0, -1.0, 12.3), curl=0.8), hk(0.70, loc=(2.0, -1.0, 12.0), curl=1.1), hk(0.77, loc=(-2.4, -1.0, 12.4), curl=1.1),
              hk(0.82, loc=(-6.0, -3.0, 9.0), curl=0.7), hk(0.92, loc=(-0.6, -0.5, -0.5), curl=0.9), hk(1.0)],
        events=[ek(0.075, "Sound", sound=sfx("Pistol_MagOut")), ek(0.40, "Sound", sound=sfx("Pistol_MagDrop")), ek(0.492, "Sound", sound=sfx("Pistol_MagIn")),
                ek(0.69, "Sound", sound=sfx("Pistol_SlideBack")), ek(0.785, "Sound", sound=sfx("Pistol_SlideHome"))]),
        slide=((0.0, 0), (0.70, 0), (0.77, 1), (0.785, 1), (0.80, 0)), mag=(0.09, 0.34, 0.56))
    return weapon_asset("Pistol", dict(
        weapon_id="Pistol", ammo_pool=unreal.AegisAmmoPool.KINETIC, infinite_reserve=True, reserve_max=0, starts_with_suppressor=False, suppressed=False,
        fire_mode=unreal.AegisFireMode.SEMI_AUTO, rpm=400.0, damage=34.0, headshot_multiplier=2.5, pellets_per_shot=1, magazine_size=12, reload_time=1.5,
        falloff_start_range=1800.0, falloff_end_range=4500.0, falloff_min_multiplier=0.5, max_range=9000.0,
        alt_fire=unreal.AegisAltFire.AIM_ZOOM, aim_zoom=1.25, spread_degrees=0.35, spread_per_shot=0.35, spread_max=1.6, spread_recovery=5.0, aim_spread_multiplier=0.2,
        recoil_pitch=0.75, recoil_yaw=0.22, recoil_yaw_bias=0.1, recoil_ramp=0.06, recoil_ramp_max=1.4, recoil_kick_time=0.035, recoil_recovery_share=0.75, recoil_recovery_speed=14.0,
        aim_recoil_multiplier=0.75, view_mesh=parts["Frame"], slide_mesh=parts["Slide"], magazine_mesh=parts["Magazine"], slide_travel=V(0, -3.4, 0), slide_return_time=0.085,
        view_offset=V(50, 11, -11.5), view_rotation=RT(0, 0, -92.5), view_scale=V(1, 1, 1), muzzle_offset=V(0, 12.6, 3.3),
        view_kick_back=3.2, view_kick_pitch=6.0, view_kick_recovery=13.0, view_kick_roll=2.2, view_kick_yaw=0.8, aim_view_kick=0.55,
        sight_offset=V(0, -9.0, 6.1), aim_rotation=RT(0, 0, -90), aim_eye_distance=36.0, aim_raise_time=0.13,
        right_hand_grip=right, left_hand_grip=left, left_hand_magazine=mag, pistol_grip=True, equip_move=draw, reload_move=reload_,
        fire_sounds=snds(P + "Punch-Close_%02d", 1, 2, 3, 4), fire_tail_sounds=snds(P + "Noise-Interior-Close_%02d", 1, 2, 3, 4, 5, 6, 7), fire_volume=0.9, fire_pitch=1.0,
        dry_fire_sound=sfx("Pistol_Dry"), reload_out_sound=None, reload_in_sound=None,
        muzzle_light_intensity=14000.0, muzzle_light_time=0.045))


# ---------------------------------------------------------------- knife
def axes(blade, edge):
    """View rotation that points the blade (+Y of the model) and the edge (-Z) along these camera directions (X forward, Y right, Z up)."""
    return KM.make_rot_from_yz(V(*blade), V(-edge[0], -edge[1], -edge[2]))


def beam_materials():
    """The burning edge, the glow round it and the trail of a swing. The brightness is divided by the exposure of the eye, so the blade looks the same at night and on snow."""
    D = OUT + "/Knife"; UN = unreal.MaterialShadingModel.MSM_UNLIT; VC = unreal.MaterialExpressionVertexColor
    flow = """float n = 0.5 + 0.5 * sin(U * 41.0 - T * 31.0 + 2.6 * sin(V * 6.0 + T * 13.0 + U * 9.0)) * sin(U * 19.0 + T * 17.0 + V * 5.0);
"""
    a = Mat(D, "M_BladeBeam", blend=unreal.BlendMode.BLEND_MASKED, shading=UN, two_sided=True)
    vc = a.ex(VC); T = a.node(unreal.MaterialExpressionTime)
    c = a.code(flow + """float heat = saturate(0.10 + 0.62 * pow(V, 1.5) + 0.34 * (n - 0.45) + 0.30 * Swing);
float3 col = lerp(float3(0.55, 0.004, 0.002), float3(1.0, 0.10, 0.018), smoothstep(0.0, 0.55, heat));
col = lerp(col, float3(1.0, 0.62, 0.36), smoothstep(0.62, 1.0, heat));
float front = exp(-abs(Ignite * 1.1 - U) * 26.0) * step(Ignite, 0.999);
return (col * (0.55 + 2.4 * heat * heat) + front * float3(1.0, 0.7, 0.4) * 3.0) * Glow / max(Eye, 1e-4);""", F3,
        dict(U=(vc, "R"), V=(vc, "G"), T=T, Ignite=a.scalar("Ignite", 1.0), Swing=a.scalar("Swing", 0.0), Glow=a.scalar("Glow", 2.2), Eye=a.node(unreal.MaterialExpressionEyeAdaptation)))
    a.out(c, P.MP_EMISSIVE_COLOR); a.out(a.code("return Ignite * 1.1 - U > 0.001 ? 1.0 : 0.0;", F1, dict(U=(vc, "R"), Ignite=a.scalar("Ignite", 1.0))), P.MP_OPACITY_MASK)
    beam = a.done()
    a = Mat(D, "M_BladeHalo", blend=unreal.BlendMode.BLEND_TRANSLUCENT, shading=UN, two_sided=True)
    vc = a.ex(VC); T = a.node(unreal.MaterialExpressionTime)
    c = a.code("return lerp(float3(1.0, 0.035, 0.012), float3(1.0, 0.16, 0.04), saturate(Swing)) * Glow * (1.0 + Swing) / max(Eye, 1e-4);", F3,
               dict(Swing=a.scalar("Swing", 0.0), Glow=a.scalar("Glow", 1.3), Eye=a.node(unreal.MaterialExpressionEyeAdaptation)))
    o = a.code(flow + """float s = sin(3.14159 * saturate(V)); float lit = smoothstep(0.0, 0.08, Ignite * 1.1 - U);
return saturate(Amount * (1.0 + 0.7 * Swing) * s * s * s * smoothstep(0.0, 0.06, U) * smoothstep(1.0, 0.86, U) * (0.72 + 0.4 * n) * lit);""", F1,
               dict(U=(vc, "R"), V=(vc, "G"), T=T, Ignite=a.scalar("Ignite", 1.0), Swing=a.scalar("Swing", 0.0), Amount=a.scalar("Amount", 0.20)))
    a.out(c, P.MP_EMISSIVE_COLOR); a.out(o, P.MP_OPACITY); halo = a.done()
    a = Mat(D, "M_BladeTrail", blend=unreal.BlendMode.BLEND_TRANSLUCENT, shading=UN, two_sided=True)
    uv = a.node(unreal.MaterialExpressionTextureCoordinate); vc = a.ex(VC)
    c = a.code("""float y = 1.0 - UV.x; float h = saturate(y * y * (0.25 + 0.75 * UV.y));
return lerp(float3(1.0, 0.012, 0.004), float3(1.0, 0.26, 0.07), h * h) * Glow * (0.6 + 1.6 * h) / max(Eye, 1e-4);""", F3, dict(UV=uv, Glow=a.scalar("Glow", 1.7), Eye=a.node(unreal.MaterialExpressionEyeAdaptation)))
    o = a.code("""float y = 1.0 - UV.x; float r = smoothstep(0.0, 0.35, UV.y) * smoothstep(1.0, 0.93, UV.y);
return saturate(Amount * S * y * y * (0.22 + 0.78 * pow(UV.y, 2.5)) * r);""", F1, dict(UV=uv, S=(vc, "R"), Amount=a.scalar("Amount", 1.3)))
    a.out(c, P.MP_EMISSIVE_COLOR); a.out(o, P.MP_OPACITY); trail = a.done()
    # Black shards in the fire: glowing rims where the plasma licks them, gone with the blade.
    a = Mat(D, "M_BladeSpine", blend=unreal.BlendMode.BLEND_MASKED); vc = a.ex(VC); T = a.node(unreal.MaterialExpressionTime)
    f = a.node(unreal.MaterialExpressionFresnel); eye = a.node(unreal.MaterialExpressionEyeAdaptation)
    a.out(a.code("return float3(0.012, 0.011, 0.013);", F3, dict(A=f)), P.MP_BASE_COLOR); a.out(a.code("return 0.9 + 0 * A;", F1, dict(A=f)), P.MP_METALLIC); a.out(a.code("return 0.28 + 0 * A;", F1, dict(A=f)), P.MP_ROUGHNESS)
    a.out(a.code("return float3(1.0, 0.09, 0.02) * pow(saturate(F), 2.0) * (0.7 + 0.3 * sin(T * 9.0 + U * 20.0)) * Glow / max(Eye, 1e-4);", F3, dict(F=f, T=T, U=(vc, "R"), Glow=a.scalar("Glow", 0.55), Eye=eye)), P.MP_EMISSIVE_COLOR)
    a.out(a.code("return Ignite * 1.1 - U > 0.001 ? 1.0 : 0.0;", F1, dict(U=(vc, "R"), Ignite=a.scalar("Ignite", 1.0))), P.MP_OPACITY_MASK); spine = a.done()
    # The crescent of the cleave: a white-hot front, torn flames behind it.
    a = Mat(D, "M_BladeWave", blend=unreal.BlendMode.BLEND_TRANSLUCENT, shading=UN, two_sided=True); vc = a.ex(VC); T = a.node(unreal.MaterialExpressionTime); eye = a.node(unreal.MaterialExpressionEyeAdaptation)
    tear = """float n = 0.5 + 0.5 * sin(U * 57.0 + T * 23.0 + 3.0 * sin(V * 7.0 - T * 31.0 + U * 17.0)); float e = sin(3.14159 * saturate(U));
float front = smoothstep(0.55, 0.95, V) * smoothstep(1.0, 0.985, V); float tail = pow(saturate(V), 2.2) * (0.35 + 0.65 * n);
"""
    a.out(a.code(tear + """float h = saturate(front * 1.1 + tail * 0.35); float3 col = lerp(float3(1.0, 0.02, 0.006), float3(1.0, 0.22, 0.05), h); col = lerp(col, float3(1.0, 0.72, 0.45), smoothstep(0.7, 1.0, h));
return col * (0.6 + 2.6 * h * h) * Glow / max(Eye, 1e-4);""", F3, dict(U=(vc, "R"), V=(vc, "G"), T=T, Glow=a.scalar("Glow", 2.0), Eye=eye)), P.MP_EMISSIVE_COLOR)
    a.out(a.code(tear + "return saturate((front + 0.75 * tail) * pow(e, 0.6) * Fade);", F1, dict(U=(vc, "R"), V=(vc, "G"), T=T, Fade=a.scalar("Fade", 1.0))), P.MP_OPACITY)
    return beam, halo, trail, spine, a.done()


def knife():
    kit = unreal.load_asset("/Game/Aegis/Environment/Arctic/Glacier/M_CampKit")
    beam, halo, trail, spine, crescent = beam_materials()
    slots = {"Frame": ((0.018, 0.018, 0.022), 0.9, 0.34, 0.35, 0.0), "Steel": ((0.13, 0.135, 0.15), 1.0, 0.26, 0.30, 0.0),
             "Rubber": ((0.013, 0.013, 0.015), 0.0, 0.80, 0.15, 0.0), "Shell": ((0.045, 0.047, 0.055), 0.7, 0.42, 0.25, 0.0)}
    mats = {n: inst(OUT + "/Knife", "MI_Knife_" + n, kit, dict(Metallic=m, Roughness=r, Wear=w, Cover=0.0, Glow=g), dict(Color=c)) for n, (c, m, r, w, g) in slots.items()}
    mats["Glow"] = beam
    FBX = ROOT + "Tools/Content/Models/Weapons/"
    sm = mesh(OUT + "/Knife", "SM_Knife", FBX + "SM_Knife.fbx", mats); edge = mesh(OUT + "/Knife", "SM_Knife_Beam", FBX + "SM_Knife_Beam.fbx", {"Beam": beam, "Halo": halo, "Spine": spine})
    wave_mesh = mesh(OUT + "/Knife", "SM_Knife_Wave", FBX + "SM_Knife_Wave.fbx", {"Wave": crescent})
    # The fist of the pistol grip, turned so that the handle runs through it: the blade leaves at the thumb, the edge looks where the knuckles look.
    hold = belica_hold()
    grip = hand_at(V(0.0, 0.6, 0.0) + hold["knuckles_r"], hold["rot_r"], hand_knuckles("r"))
    lean = TF(V(0, 0, 0), RT(GRIP_LEAN, 0, 0), V(1, 1, 1))                       # a pistol grip leans back, a handle does not
    turn = TF(V(0, 0, 0), KM.make_rot_from_yz(V(0, 0, -1), V(0, 1, 0)), V(1, 1, 1))   # rifle +Y (knuckles) -> knife -Z (edge), rifle +Z (thumb) -> knife +Y (blade)
    right = grip.multiply(lean).multiply(turn)
    ns = dict(globals())
    exec(open(ROOT_ + "Tools/Content/knife_moves.py", encoding="utf-8").read(), ns)
    M = ns["MOVES"]
    # The knife rolled in the fist: the model turns, the hand stays.
    roll = TF(V(0, 0, 0), RT(0, M["roll"], 0), V(1, 1, 1))
    right = right.multiply(roll.inverse())
    # The left fist is the right one in a mirror (the plane through the blade), one hand further down the hilt. Its bone axes point the other way.
    ax = [KM.get_forward_vector(right.rotation.rotator()), KM.get_right_vector(right.rotation.rotator())]
    lrot = KM.make_rot_from_xy(V(ax[0].x, -ax[0].y, -ax[0].z), V(ax[1].x, -ax[1].y, -ax[1].z))
    left = TF(V(-right.translation.x, right.translation.y - HILT_STEP, right.translation.z), lrot, V(1, 1, 1))
    view = ns["VIEW"].rotation.rotator()
    wave = unreal.AegisBladeWaveData()
    for k, v in dict(mesh=wave_mesh, damage=70.0, speed=2600.0, range=1100.0, half_width=22.0, half_height=95.0, stagger_time=0.5, light_intensity=6000.0, light_radius=700.0, launch_sound=sfx("Blade_Wave")).items():
        wave.set_editor_property(k, v)

    def strike(**kw):
        s = unreal.AegisMeleeStrike()
        for k, v in kw.items():
            s.set_editor_property(k, v)
        s.set_editor_property("world_hit_sounds", snds(SFX + "/SFX_Blade_Wall_%02d", 1, 2, 3))
        return s
    return weapon_asset("Knife", dict(
        weapon_id="Knife", display_name="Plasma Greatsword", kind=unreal.AegisWeaponKind.MELEE, ammo_pool=unreal.AegisAmmoPool.KINETIC, magazine_size=1, reserve_max=0, starts_with_suppressor=False, suppressed=True,
        fire_mode=unreal.AegisFireMode.AUTOMATIC, rpm=108.0, damage=90.0, alt_fire=unreal.AegisAltFire.HEAVY_MELEE, aim_zoom=1.0, spread_degrees=0.0, recoil_pitch=0.0, recoil_yaw=0.0,
        muzzle_flash_fx=None, tracer_fx=None, muzzle_light_intensity=0.0, fire_sounds=[], fire_tail_sounds=[], dry_fire_sound=None, reload_out_sound=None, reload_in_sound=None,
        view_mesh=sm, view_offset=V(*M["offset"]), view_rotation=view, view_scale=V(1, 1, 1), muzzle_offset=V(0, 90, 0), sight_offset=V(0, 0, 0),
        right_hand_grip=right, character_impact_fx=None, one_handed=False, two_handed_hilt=True, right_hand_curl=1.3, left_hand_grip=left, elbow_from_grip=0.0, elbow_drop=0.85, glory_kills=M["kills"], takedowns=M["takedowns"], heavy_wave=wave, pistol_grip=False,
        equip_move=M["draw"], light_moves=M["light"], heavy_move=M["heavy"],
        beam_mesh=edge, beam_trail_material=trail, beam_hum=sfx("Blade_Hum_Loop"), beam_hum_volume=0.28, beam_light_intensity=2600.0, beam_light_radius=520.0, beam_trail_time=0.20, beam_root=V(0, 18, 0), beam_tip=V(0, 114, 0), beam_ignite_delay=0.16, beam_ignite_time=0.34,
        beam_trail_min_speed=500.0, beam_trail_full_speed=1500.0, combo_reset_time=1.1,
        light_strike=strike(damage=90.0, back_multiplier=2.0, range=280.0, cone_angle=42.0, max_targets=4, stagger_time=0.0, knockback=120.0, hit_stop=0.07, shake=0.8, fov_punch=1.0, blood=1.3, prop_damage=80.0, cut_limbs=3, cut_spread=26.0,
                            hit_sounds=snds(SFX + "/SFX_Blade_Hit_%02d", 1, 2, 3)),
        heavy_strike=strike(damage=200.0, back_multiplier=2.0, range=300.0, cone_angle=26.0, max_targets=2, stagger_time=0.8, knockback=260.0, hit_stop=0.12, shake=1.5, fov_punch=3.5, cut_limbs=3, cut_spread=30.0,
                            blood=2.2, prop_damage=200.0, hit_sounds=[sfx("Blade_HitHeavy")])))


GRIP_LEAN = 12.0
HILT_STEP = 17.0                                                      # from fist to fist


def keys():
    imc = unreal.load_asset("/Game/Aegis/Core/Input/IMC_Default"); slot = unreal.load_asset("/Game/Aegis/Core/Input/IA_WeaponSlot")
    maps = imc.get_editor_property("default_key_mappings").get_editor_property("mappings")
    have = {m.get_editor_property("key").export_text().strip('"') for m in maps if m.get_editor_property("action") == slot}
    for name, val in (("Six", 6.0), ("Seven", 7.0)):
        if name in have:
            continue
        k = unreal.Key(); k.import_text(name)
        imc.map_key(slot, k)
        dm = imc.get_editor_property("default_key_mappings"); ms = list(dm.get_editor_property("mappings"))
        for m in ms:
            if m.get_editor_property("action") == slot and m.get_editor_property("key").export_text().strip('"') == name:
                s = unreal.new_object(unreal.InputModifierScalar, imc); s.set_editor_property("scalar", V(val, val, val)); m.set_editor_property("modifiers", [s])
        dm.set_editor_property("mappings", ms); imc.set_editor_property("default_key_mappings", dm)
        print("KEY", name, val)
    EAL.save_loaded_asset(imc)


def setup(parts=True):
    import_sounds()
    P = make_parts() if parts else {n: unreal.load_asset(OUT + "/Pistol/SM_Pistol_" + n) for n in ("Frame", "Slide", "Magazine")}
    a, b = pistol(P), knife()
    rules = unreal.load_asset("/Game/Aegis/Data/DA_WeaponRules")
    rules.set_editor_property("sidearms", [a, b]); print("RULES", EAL.save_loaded_asset(rules))
    keys()


if globals().get("SIDEARM_RUN", True):
    setup(not EAL.does_asset_exist(OUT + "/Pistol/SM_Pistol_Frame"))
