"""Not in GDD (Emrecan 22.12.2026) · the pistol (key 2) and the knife (key 3) that are always carried.
Pistol: the Lyra pistol cut into frame, slide and magazine by its bones (make_parts), so the slide works and the magazine changes.
Knife: own model (Models/Weapons/build_knife.py). Makes DA_Weapon_Pistol / DA_Weapon_Knife with their moves (draw, reload, swings), puts them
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
        weapon=[pk(0.0, (-3, 2, -4), (14, 6, -14)), pk(0.17, (-3, -3.5, 2.2), (7, 7, -30)), pk(0.27, (-4.2, -3.5, 2.4), (10, 8, -31)), pk(0.31, (-1.6, -3.4, 2.0), (4, 7, -28)),
                pk(0.42, (-1, -1.5, 1.0), (2, 3, -12)), pk(0.62)],
        camera=[pk(0.0), pk(0.27, (0, 0, 0), (-0.35, 0.2, -0.5)), pk(0.32, (0, 0, 0), (0.3, 0, 0.2)), pk(0.62)],
        left=[hk(0.0, loc=(-4, -8, -12), curl=0.6), hk(0.16, loc=(2.0, -1.0, 12.5), rot=(0, 0, 0), curl=0.75), hk(0.19, loc=(2.0, -1.0, 12.0), curl=1.1),
              hk(0.27, loc=(-2.4, -1.0, 12.4), curl=1.1), hk(0.33, loc=(-6.0, -3.0, 9.0), curl=0.7), hk(0.46, curl=0.9), hk(0.62)],
        events=[ek(0.18, "Sound", sound=unreal.load_asset(P + "Slide_01"))]), slide=((0.0, 0), (0.19, 0), (0.27, 1), (0.295, 1), (0.315, 0)))
    tilt, lift = (9, 9, -30), (-3, -3, 3)
    reload_ = with_parts(move("PistolReload", 1.0,
        weapon=[pk(0.0), pk(0.10, (-1.5, -2, 2.5), (14, 8, -20)), pk(0.16, (-2.5, -3, 3.5), (11, 10, -34)), pk(0.34, lift, tilt), pk(0.66, lift, tilt),
                pk(0.72, (-3, -3, 4.6), (14, 9, -30)), pk(0.79, (-2.4, -2.6, 2.6), (6, 7, -24)), pk(1.0)],
        camera=[pk(0.0), pk(0.12, (0, 0, 0), (0.4, 0, -0.5)), pk(0.68), pk(0.72, (0, 0, 0), (-0.8, 0, 0.5)), pk(0.85), pk(1.0)],
        left=[hk(0.0), hk(0.10, loc=(-3, -2, -7), curl=0.6), hk(0.28, loc=(-8, -8, -44), curl=1.2), hk(0.44, loc=(-8, -8, -44), curl=1.1, bone="Magazine"),
              hk(0.58, loc=(-2.5, -1, -11), bone="Magazine"), hk(0.66, loc=(-0.4, 0, -4.0), bone="Magazine"), hk(0.72, bone="Magazine"),
              hk(0.76, loc=(0, 0, 1.0), curl=0.6, bone="Magazine"), hk(0.88, loc=(-1, -1, -2), curl=0.8), hk(1.0)]), mag=(0.11, 0.42, 0.72))
    return weapon_asset("Pistol", dict(
        weapon_id="Pistol", ammo_pool=unreal.AegisAmmoPool.KINETIC, infinite_reserve=True, reserve_max=0, starts_with_suppressor=False, suppressed=False,
        fire_mode=unreal.AegisFireMode.SEMI_AUTO, rpm=400.0, damage=34.0, headshot_multiplier=2.5, pellets_per_shot=1, magazine_size=12, reload_time=1.35,
        falloff_start_range=1800.0, falloff_end_range=4500.0, falloff_min_multiplier=0.5, max_range=9000.0,
        alt_fire=unreal.AegisAltFire.AIM_ZOOM, aim_zoom=1.25, spread_degrees=0.35, spread_per_shot=0.35, spread_max=1.6, spread_recovery=5.0, aim_spread_multiplier=0.2,
        recoil_pitch=0.75, recoil_yaw=0.22, recoil_yaw_bias=0.1, recoil_ramp=0.06, recoil_ramp_max=1.4, recoil_kick_time=0.035, recoil_recovery_share=0.75, recoil_recovery_speed=14.0,
        aim_recoil_multiplier=0.75, view_mesh=parts["Frame"], slide_mesh=parts["Slide"], magazine_mesh=parts["Magazine"], slide_travel=V(0, -3.4, 0), slide_return_time=0.085,
        view_offset=V(50, 11, -11.5), view_rotation=RT(0, 0, -92.5), view_scale=V(1, 1, 1), muzzle_offset=V(0, 12.6, 3.3),
        view_kick_back=3.2, view_kick_pitch=6.0, view_kick_recovery=13.0, view_kick_roll=2.2, view_kick_yaw=0.8, aim_view_kick=0.55,
        sight_offset=V(0, -9.0, 6.1), aim_rotation=RT(0, 0, -90), aim_eye_distance=36.0, aim_raise_time=0.13,
        right_hand_grip=right, left_hand_grip=left, left_hand_magazine=mag, pistol_grip=True, equip_move=draw, reload_move=reload_,
        fire_sounds=snds(P + "Punch-Close_%02d", 1, 2, 3, 4), fire_tail_sounds=snds(P + "Noise-Interior-Close_%02d", 1, 2, 3, 4, 5, 6, 7), fire_volume=0.9, fire_pitch=1.0,
        dry_fire_sound=unreal.load_asset(P + "DryFire_01"), reload_out_sound=unreal.load_asset(P + "ClipOut_01"), reload_in_sound=unreal.load_asset(P + "ClipIn_01"),
        muzzle_light_intensity=14000.0, muzzle_light_time=0.045))


# ---------------------------------------------------------------- knife
def axes(blade, edge):
    """View rotation that points the blade (+Y of the model) and the edge (-Z) along these camera directions (X forward, Y right, Z up)."""
    return KM.make_rot_from_yz(V(*blade), V(-edge[0], -edge[1], -edge[2]))


def knife():
    kit = unreal.load_asset("/Game/Aegis/Environment/Arctic/Glacier/M_CampKit")
    slots = {"Blade": ((0.21, 0.215, 0.23), 1.0, 0.33, 0.22, 0.0), "Edge": ((0.62, 0.64, 0.67), 1.0, 0.18, 0.05, 0.0), "Steel": ((0.12, 0.125, 0.135), 0.95, 0.38, 0.35, 0.0),
             "Rubber": ((0.013, 0.013, 0.015), 0.0, 0.80, 0.15, 0.0), "Shell": ((0.028, 0.030, 0.036), 0.3, 0.45, 0.2, 0.0), "Glow": ((1.0, 0.36, 0.05), 0.0, 0.4, 0.0, 5.0)}
    mats = {n: inst(OUT + "/Knife", "MI_Knife_" + n, kit, dict(Metallic=m, Roughness=r, Wear=w, Cover=0.0, Glow=g), dict(Color=c)) for n, (c, m, r, w, g) in slots.items()}
    sm = mesh(OUT + "/Knife", "SM_Knife", ROOT + "Tools/Content/Models/Weapons/SM_Knife.fbx", mats)
    # The fist of the pistol grip, turned so that the handle runs through it: the blade leaves at the thumb, the edge looks where the knuckles look.
    hold = belica_hold()
    grip = hand_at(V(0.0, 0.6, 0.0) + hold["knuckles_r"], hold["rot_r"], hand_knuckles("r"))
    lean = TF(V(0, 0, 0), RT(GRIP_LEAN, 0, 0), V(1, 1, 1))                       # a pistol grip leans back, a handle does not
    turn = TF(V(0, 0, 0), KM.make_rot_from_yz(V(0, 0, -1), V(0, 1, 0)), V(1, 1, 1))   # rifle +Y (knuckles) -> knife -Z (edge), rifle +Z (thumb) -> knife +Y (blade)
    right = grip.multiply(lean).multiply(turn)
    W = lambda n: unreal.load_asset(SND + "SFX/Lyra_MeleeWhoosh_%02d" % n)
    ns = dict(globals()); ns["W"] = W
    exec(open(ROOT_ + "Tools/Content/knife_moves.py", encoding="utf-8").read(), ns)
    M = ns["MOVES"]
    # The knife rolled in the fist: the model turns, the hand stays.
    roll = TF(V(0, 0, 0), RT(0, M["roll"], 0), V(1, 1, 1))
    right = right.multiply(roll.inverse())
    view = roll.multiply(TF(V(0, 0, 0), axes(*M["rest"]), V(1, 1, 1))).rotation.rotator()
    lh = M["left"]; lrot = KM.make_rot_from_xy(V(*lh[1]), V(*lh[2]) * -1.0)       # left hand bone: fingers +X, palm -Y
    gore = "/Game/Aegis/Audio/SFX/Gore/SFX_Gore_"

    def strike(**kw):
        s = unreal.AegisMeleeStrike()
        for k, v in kw.items():
            s.set_editor_property(k, v)
        s.set_editor_property("world_hit_sounds", snds(SND + "SFX/Lyra_MeleeImpact_%02d", 1, 2, 3))
        return s
    return weapon_asset("Knife", dict(
        weapon_id="Knife", kind=unreal.AegisWeaponKind.MELEE, ammo_pool=unreal.AegisAmmoPool.KINETIC, magazine_size=1, reserve_max=0, starts_with_suppressor=False, suppressed=True,
        fire_mode=unreal.AegisFireMode.AUTOMATIC, rpm=155.0, damage=55.0, alt_fire=unreal.AegisAltFire.HEAVY_MELEE, aim_zoom=1.0, spread_degrees=0.0, recoil_pitch=0.0, recoil_yaw=0.0,
        muzzle_flash_fx=None, tracer_fx=None, muzzle_light_intensity=0.0, fire_sounds=[], fire_tail_sounds=[], dry_fire_sound=None, reload_out_sound=None, reload_in_sound=None,
        view_mesh=sm, view_offset=V(*M["offset"]), view_rotation=view, view_scale=V(1, 1, 1), muzzle_offset=V(0, 25, 0), sight_offset=V(0, 0, 0),
        right_hand_grip=right, one_handed=True, left_hand_rest=TF(V(*lh[0]), lrot, V(1, 1, 1)), left_hand_curl=lh[3], elbow_from_grip=0.1, pistol_grip=False,
        equip_move=M["draw"], light_moves=M["light"], heavy_move=M["heavy"],
        light_strike=strike(damage=55.0, back_multiplier=2.0, range=195.0, cone_angle=34.0, max_targets=2, stagger_time=0.0, hit_stop=0.045, shake=0.45, blood=0.8, prop_damage=45.0,
                            hit_sounds=snds(gore + "Slice_%02d", 1, 2, 3, 4)),
        heavy_strike=strike(damage=130.0, back_multiplier=2.5, range=215.0, cone_angle=24.0, max_targets=1, stagger_time=0.7, knockback=180.0, hit_stop=0.085, shake=0.9, fov_punch=2.0,
                            blood=1.6, prop_damage=90.0, hit_sounds=snds(gore + "FleshHit_%02d", 1, 2, 3, 4, 5, 6))))


GRIP_LEAN = 12.0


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
    P = make_parts() if parts else {n: unreal.load_asset(OUT + "/Pistol/SM_Pistol_" + n) for n in ("Frame", "Slide", "Magazine")}
    a, b = pistol(P), knife()
    rules = unreal.load_asset("/Game/Aegis/Data/DA_WeaponRules")
    rules.set_editor_property("sidearms", [a, b]); print("RULES", EAL.save_loaded_asset(rules))
    keys()


if globals().get("SIDEARM_RUN", True):
    setup(not EAL.does_asset_exist(OUT + "/Pistol/SM_Pistol_Frame"))
