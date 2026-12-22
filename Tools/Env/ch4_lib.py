# Helpers of the Chapter 4 builder (build_ch4_neon_abattoir.py). Every actor carries the tags "Ch4" and "Ch4_<part>", so one part can be
# built again without the others. Actors of other parts are found by label (find).
import unreal, random, math

TAG, LEVEL = "Ch4", "/Game/Aegis/Levels/L_Ch4_NeonAbattoir/L_Ch4_NeonAbattoir"
O, DIG, SHARED, ENV, DATA, SFX = "/Game/Aegis/Environment/Ocean/", "/Game/Aegis/Environment/Desert/Dig/", "/Game/Aegis/Environment/Shared/", "/Game/Aegis/Environment/", "/Game/Aegis/Data/", "/Game/Aegis/Audio/SFX/"
EAL, L = unreal.EditorAssetLibrary, unreal.load_asset
eas, les = unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
V, LC = unreal.Vector, unreal.LinearColor
R = lambda pitch=0.0, yaw=0.0, roll=0.0: unreal.Rotator(roll, pitch, yaw)
rnd = random.Random(704)
cls = lambda p: L(p).generated_class()
SKY = 12000.0                                                                           # floor of the golden half; throne room and terrace 900 higher
WHITE, PURPLE, TOXIC, WARM, REDL, GREEN, SUNC = (0.80, 0.90, 1.0), (0.45, 0.16, 1.0), (0.25, 1.0, 0.25), (1.0, 0.70, 0.40), (1.0, 0.10, 0.05), (0.2, 1.0, 0.3), (1.0, 0.72, 0.42)
S = {"part": "", "half": None, "f": "", "p": "", "n": 0, "light": 0, "enemy": 0}


def begin(part, half=None):
    """Removes what this part built before. half: "Low" | "High" = shown only on that side of the clouds (AAegisSkyShift)."""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if w.get_path_name().split(".")[0] != LEVEL:
        if EAL.does_asset_exist(LEVEL): les.load_level(LEVEL)
        else: les.new_level(LEVEL); print("CREATED:", LEVEL)
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    assert w.get_name() == "L_Ch4_NeonAbattoir", w.get_name()
    for a in eas.get_all_level_actors():
        if TAG + "_" + part in [str(t) for t in a.tags]: eas.destroy_actor(a)
    S.update(part=part, half=half, n=0, light=0, enemy=0); rnd.seed(704 + len(part)); return w


def zone(f, p): S["f"], S["p"] = f, p


def find(label): return next((a for a in eas.get_all_level_actors() if a.get_actor_label() == label or a.get_actor_label().endswith("_" + label)), None)


def tag(a, label, sub="", half=True):
    a.tags = list(a.tags) + [TAG, TAG + "_" + S["part"]] + (["Ocean" + S["half"]] if half and S["half"] else []); a.set_actor_label("%s_%s" % (S["p"], label)); a.set_folder_path(S["f"] + ("/" + sub if sub else "")); return a


def spawn(c, x, y, z=0.0, yaw=0.0, label="", sub="Gameplay", pitch=0.0, roll=0.0, half=False):
    return tag(eas.spawn_actor_from_class(c, V(x, y, z), R(pitch, yaw, roll)), label or c.__name__, sub, half)


def props(a, **k):
    for n, v in k.items(): a.set_editor_property(n, v)
    return a


def put(name, x=0.0, y=0.0, z=0.0, yaw=0.0, s=1.0, sub="Geo", solid=True, pitch=0.0, roll=0.0, mat=None, nav=True, label=None, shadow=True, half=True):
    """A mesh of the ocean kit (or a full path); its glass part (<name>_Glass) comes with it."""
    p = name if name.startswith("/") else O + "SM_Ocean_" + name; out = None
    for q in (p, p + "_Glass"):
        if q != p and (name.startswith("/") or not EAL.does_asset_exist(q)): continue
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, z), R(pitch, yaw, roll)); c = a.static_mesh_component; m = L(q); assert m, q
        c.set_static_mesh(m); a.set_actor_scale3d(V(*s) if isinstance(s, tuple) else V(s, s, s))
        if not solid: c.set_collision_profile_name("NoCollision")
        c.set_editor_property("can_ever_affect_navigation", bool(solid and nav))
        if not shadow or q != p: c.set_editor_property("cast_shadow", False)
        if mat:
            for i in range(c.get_num_materials()): c.set_material(i, L(mat if mat.startswith("/") else O + mat))
        S["n"] += 1; tag(a, "%s_%03d" % ((label or name.split("/")[-1]) + ("_Glass" if q != p else ""), S["n"]), sub, half); out = out or a
    return out


def light(x, y, z, color, cd, radius, label, vol=0.6, shadow=False, spot=None, pitch=-90.0, yaw=0.0, source=20.0, spec=1.0):
    a = eas.spawn_actor_from_class(unreal.SpotLight if spot else unreal.PointLight, V(x, y, z), R(pitch, yaw)); c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); c.set_intensity(cd)
    c.set_light_color(LC(*color, 1)); c.set_attenuation_radius(radius); c.set_cast_shadows(shadow); c.set_volumetric_scattering_intensity(vol); c.set_editor_property("source_radius", source); c.set_specular_scale(spec)
    if spot: c.set_outer_cone_angle(spot); c.set_inner_cone_angle(spot * 0.55)
    S["light"] += 1
    return tag(a, "Light_" + label, "Lights")


def fill(x, y, z, cd, r, color=WHITE, vol=0.25):
    """Bounce light of a room: soft, no shadow, no highlight."""
    return light(x, y, z, color, cd, r, "Fill_%d_%d" % (x, y), vol, source=120.0, spec=0.0)


def enemy(c, x, y, z=0.0, yaw=180.0, label="Guard"):
    S["enemy"] += 1; return spawn(c, x, y, z + 100, yaw, "%s_%02d" % (label, S["enemy"]), "Enemies")


def patrol(pts, who=None, loop=True, label="Patrol"):
    r = spawn(unreal.AegisPatrolRoute, pts[0][0], pts[0][1], pts[0][2] + 50, 0, label); sp = r.get_component_by_class(unreal.SplineComponent); sp.clear_spline_points(False)
    for x, y, z in pts: sp.add_spline_point(V(x, y, z + 50), unreal.SplineCoordinateSpace.WORLD, False)
    sp.set_closed_loop(loop, False); sp.update_spline(); r.set_editor_property("loop", loop)
    if who: who.set_editor_property("patrol_route", r)
    return r


def box(c, x, y, z, ext, label, sub="Gameplay"):
    a = spawn(c, x, y, z, 0, label, sub); a.get_component_by_class(unreal.BoxComponent).set_box_extent(V(*ext)); return a


def arena_data(name, waves, points, max_alive=8, refill=4):
    p = DATA + name; da = L(p) if EAL.does_asset_exist(p) else EAL.duplicate_asset(DATA + "DA_Arena_Test", p)
    da.set_editor_property("waves", [unreal.AegisArenaWave(budget=sum(points.get(e, 2) for e in en), group_points=g, refill_below_points=refill, enemies=en) for en, g in waves])
    da.set_editor_property("max_alive_enemies", max_alive); EAL.save_loaded_asset(da, False); return da


def arena(da, at, ext, spawns, label, doors=()):
    d = box(unreal.AegisArenaDirector, *at, ext, label + "_Director"); d.set_editor_property("arena_data", da)
    d.set_editor_property("spawn_points", [spawn(unreal.AegisArenaSpawnPoint, x, y, z + 10, 0, "%s_Spawn_%02d" % (label, i)) for i, (x, y, z) in enumerate(spawns)])
    if doors: d.set_editor_property("doors", list(doors))
    return d


def checkpoint(x, y, z, n, boss=False, yaw=0.0):
    return props(spawn(unreal.AegisCheckpoint, x, y, z + 100, yaw, "Checkpoint_%02d" % n), checkpoint_id="Ch4_CP%02d" % n, chapter_start=n == 1, boss_start=boss)


RES, ROUTE, LOOT, MODE = unreal.AegisResourceType, unreal.AegisStashRoute, unreal.AegisLootType, unreal.AegisWeaponPickupMode


def stash(x, y, z, res, units, route, label, yaw=0.0):
    a = props(spawn(unreal.AegisStash, x, y, z, yaw, "Stash_" + label), resource=res, units=units, route=route); light(x, y, z + 110, GREEN, 5, 380, "Stash_" + label, 0.4); return a


def supply(x, y, z, loot, respawn, label, reach=6000.0):
    return props(spawn(unreal.AegisSupplySpot, x, y, z, 0, "Supply_" + label, "Supply"), type=loot, respawn_seconds=respawn, active_range=reach)


def story(x, y, z, ext, lines, label, on_start=False, wait_for=None):
    a = eas.spawn_actor_from_class(unreal.AegisStoryTrigger, V(x, y, z)); a.trigger.set_box_extent(V(*ext)); out = []
    for sp, text, delay, dur in lines: out.append(props(unreal.AegisStoryLine(), speaker=sp, text=text, delay=delay, duration=dur))
    props(a, lines=out, play_on_start=on_start)
    if wait_for: a.set_editor_property("wait_for_dead", wait_for)
    return tag(a, "Story_" + label, "Story", False)


def pickup(x, y, z, weapon, mode, label, speaker="", line=""):
    a = props(spawn(unreal.AegisWeaponPickup, x, y, z, 0, "Weapon_" + label), weapon=L(DATA + "Weapons/DA_Weapon_" + weapon), mode=mode)
    return props(a, line_speaker=speaker, line=line) if line else a


def door(x, y, z, w, h, label, is_open, yaw=0.0, gold=False):
    a = spawn(unreal.AegisArenaDoor, x, y, z, yaw, label); a.set_editor_property("open_at_start", is_open); a.set_actor_scale3d(V(1.0, w / 400, h / 300)); c = a.get_component_by_class(unreal.StaticMeshComponent)
    c.set_static_mesh(L(O + "SM_Ocean_Door_" + ("Gold" if gold else "Lab"))); a.set_editor_property("own_move_time", 1.1); return a


def sound(name, x, y, z, label, vol=1.0, inner=400.0, fall=3000.0):
    a = spawn(unreal.AmbientSound, x, y, z, 0, "Sound_" + label, "Audio"); c = a.get_component_by_class(unreal.AudioComponent); c.set_sound(L(SFX + name)); c.set_editor_property("volume_multiplier", vol)
    c.set_editor_property("override_attenuation", True); t = c.get_editor_property("attenuation_overrides"); t.set_editor_property("attenuation_shape_extents", V(inner, 0, 0)); t.set_editor_property("falloff_distance", fall); c.set_editor_property("attenuation_overrides", t)
    return a


def done(): les.save_current_level(); print("BUILT part", S["part"], "meshes", S["n"], "lights", S["light"], "enemies", S["enemy"])
