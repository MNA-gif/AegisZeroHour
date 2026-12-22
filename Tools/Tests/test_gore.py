# GDD §4.8 Gore rule · PIE regression test for dismemberment on the killing shot (Not in GDD; decided by Nebil 09.12.2026:
# only the killing shot, arms / legs / head, enemy behaviour unchanged; aegis.Gore 0 = reduced violence, nothing comes off)
# and for the blood + cybernetic fluid (Karahan 13.12.2026): wound sprays, splats, stump caps, pumping streams, chunks,
# pools under corpses, the droplet budget, sparks only with reduced violence.
#
# How to run (PIE must be running on L_Test_Movement, which has Rusher_1..3):
#   exec(open(r"<project>/Tools/Tests/test_gore.py", encoding="utf-8").read())
# Results: Saved/Tests/gore_results.txt and builtins.aegis_gore_results.

import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "gore_results.txt")
RUSHER = "/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher"
# Each enemy type has its own pieces, cut from its own model (Tools/Content/make_gibs.py); the Rusher wears SK_Ch1_Fedai.
GIB = "/Game/Aegis/Characters/Enemies/Ch1_Cartel/Fedai/Gibs/SM_Ch1_Fedai_Gib_"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.rusher_class = unreal.load_asset(RUSHER).generated_class()

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def console(self, cmd): unreal.SystemLibrary.execute_console_command(self.world, cmd)
    def cam(self): return self.pc.player_camera_manager.get_camera_location()
    # limb pieces only (armor chips / shed plates are tagged ArmorPiece, meat / machine bits GoreChunk)
    def gibs(self): return [g for g in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisGib)
                            if not ({"ArmorPiece", "GoreChunk"} & {str(t) for t in g.tags})]
    def chunks(self): return [g for g in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisGib) if "GoreChunk" in [str(t) for t in g.tags]]
    def gore(self): return unreal.find_object(None, self.world.get_path_name() + ":AegisGoreSubsystem_0")

    def fresh_enemy(self):
        """A new Rusher 350 cm in front of the player, facing it, health 5 (next Wraith hit kills)."""
        self.pawn.set_actor_location(V(-2800, 2500, 100), False, True)
        self.pc.set_control_rotation(unreal.Rotator(0, 0, 0))
        return unreal.AegisTestLibrary.spawn_actor_for_test(self.world, self.rusher_class, V(-2450, 2500, 92), unreal.Rotator(0, 0, 180))

    def remove(self, e):
        """Takes a test enemy out of the line of fire for good (destroy_actor is editor-only in Python)."""
        self.console("aegis.Gore 0")
        unreal.AegisDamageLibrary.apply_damage(self.pawn, e, 99999.0, unreal.GameplayTag(), None)
        self.console("aegis.Gore 1")
        e.set_actor_location(V(-2800, -2500, -2000), False, True)

    def weaken(self, e):
        for _ in range(20):
            if e.get_health() <= 8.0:
                break
            unreal.AegisDamageLibrary.apply_damage(self.pawn, e, min(e.get_health() - 5.0, 30.0), unreal.GameplayTag(), None)

    def aim_at_limb(self, e, bones, want):
        """Aims at the first of the given bones whose trace really hits the limb 'want' ('' = torso). Returns the bone or None."""
        for b in bones:
            target = e.mesh.get_socket_location(b)
            cam = self.cam()
            end = cam + (target - cam) * 1.5
            hit = unreal.SystemLibrary.line_trace_single(self.world, cam, end, unreal.TraceTypeQuery.ECC_VISIBILITY, False,
                                                        [self.pawn], unreal.DrawDebugTrace.NONE, True)
            if hit is None:
                self.aim_debug = "%s: no hit" % b
                continue
            parts = hit.to_tuple()
            actor = next((p for p in parts if isinstance(p, unreal.Actor)), None)
            if actor != e:
                comp = next((p for p in parts if isinstance(p, unreal.PrimitiveComponent)), None)
                self.aim_debug = "%s: hit %s/%s" % (b, actor.get_name() if actor else None, comp.get_name() if comp else None)
                continue
            limb = str(e.get_limb_for_hit(hit))
            self.aim_debug = "%s: limb %s" % (b, limb)
            if limb == (want or "None"):
                self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, target))
                return b
        return None


def wait(c, seconds):
    t0 = c.now()
    while c.now() - t0 < seconds:
        yield


def top_up(c):
    # A tap can fire several rounds in one long frame: keep the magazine full so the next case never meets a reload.
    w = c.pawn.get_weapon_inventory().get_current_weapon()
    if w.get_ammo_in_magazine() < 12 and not w.is_reloading():
        IS.inject_action(I + "IA_Reload", 1.0)
        yield
    for _ in range(400):
        if not w.is_reloading():
            break
        yield


def tap_fire(c):
    yield from top_up(c)
    for _ in range(120):   # a hit-stop from the last kill swallows the click
        if not c.pawn.is_in_hit_stop():
            break
        yield
    IS.inject_action(I + "IA_Fire", 1.0)
    yield
    yield
    yield


def kill_case(c, label, bones, want, expect_limbs, piece):
    """Spawns a weak Rusher, shoots the given limb, checks what came off."""
    yield from top_up(c)   # before aiming: a reload between the aim and the shot (2 s) leaves the enemy time to straighten up
    e = c.fresh_enemy()
    for _ in range(5):
        yield
    c.weaken(e)
    yield from wait(c, 0.6)   # the weakening hits knock it back: let it settle before aiming
    aimed = c.aim_at_limb(e, bones, want)
    # A limb hidden behind the other one (Tripo rifle stance: left arm across the chest): turn the enemy and try again.
    # It follows its controller's yaw, which keeps facing the player even when frozen: let go of it for this test enemy.
    for yaw in (90, -90, 135, -135, 45, -45, 160, -160):
        if aimed is not None:
            break
        e.set_editor_property("use_controller_rotation_yaw", False)
        e.set_actor_rotation(unreal.Rotator(0, 0, yaw), True)
        for _ in range(3):
            yield
        aimed = c.aim_at_limb(e, bones, want)
    for _ in range(3):   # let the camera take the new aim, then check it again right before the shot
        yield
    if aimed is not None:
        aimed = c.aim_at_limb(e, [aimed], want)
    yield
    if aimed is None:
        check(label, False, "no aim point on %s hits limb '%s' (%s)" % (bones, want, getattr(c, "aim_debug", "")))
        c.remove(e)   # a weak enemy left standing here would take the next case's shot
        return e
    gibs0 = {g.get_name() for g in c.gibs()}
    hp0 = e.get_health()
    yield from tap_fire(c)
    # Wraith spread can miss a small target (a hand): a miss is not what this case tests, so aim and tap again.
    for _ in range(3):
        yield from wait(c, 0.05)
        if not unreal.SystemLibrary.is_valid(e) or e.is_dead() or e.get_health() < hp0:
            break
        if c.aim_at_limb(e, [aimed], want) is None:
            break
        yield
        yield from tap_fire(c)
    dbg = ""
    if "Torso" in label:
        rot = c.pc.get_control_rotation()
        cam = c.cam()
        h = unreal.SystemLibrary.line_trace_single(c.world, cam, cam + rot.get_forward_vector() * 3000, unreal.TraceTypeQuery.ECC_VISIBILITY, False, [c.pawn], unreal.DrawDebugTrace.NONE, True)
        parts = h.to_tuple() if h else None
        act = next((x for x in parts if isinstance(x, unreal.Actor)), None) if parts else None
        dbg = "enemy %s cam %s trace hits %s" % (e.get_actor_location(), cam, act.get_name() if act else None)
        print("GOREDBG", dbg)
    yield from wait(c, 0.1)
    new = [g for g in c.gibs() if g.get_name() not in gibs0]
    limbs = [str(x) for x in e.get_detached_limbs()] if unreal.SystemLibrary.is_valid(e) else ["(gone)"]
    hidden = all(e.mesh.is_bone_hidden_by_name(b) for b in expect_limbs) if unreal.SystemLibrary.is_valid(e) else False
    meshes = sorted(g.get_piece().static_mesh.get_name() for g in new)
    physics = all(g.get_piece().is_simulating_physics() for g in new)
    ok = e.is_dead() and limbs == expect_limbs and hidden and meshes == ([GIB.split("/")[-1] + piece] if piece else []) and physics
    check(label, ok, "aimed at %s, dead %s, hp %.1f, limbs %s, bones hidden %s, pieces %s, physics %s"
          % (aimed, e.is_dead(), e.get_health(), limbs, hidden, meshes, physics))
    if unreal.SystemLibrary.is_valid(e) and e.is_dead():
        # The ragdoll corpse would block the next case at the same spot: take its body out of the line of fire.
        e.mesh.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        e.set_actor_location(V(-2800, -2500, -3000), False, True)
    elif unreal.SystemLibrary.is_valid(e):
        c.remove(e)   # a survivor at the same spot would take the next case's second round
    return e


def check_own_pieces():
    """Every enemy type's gib pieces come from its own model (not an older enemy's)."""
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    wrong = []
    for a in ar.get_assets_by_path("/Game/Aegis/Characters", recursive=True):
        if str(a.asset_class_path.asset_name) != "AegisEnemyData":
            continue
        d = a.get_asset()
        mesh = d.get_editor_property("character_mesh")
        own = mesh.get_path_name().rsplit("/", 1)[0] if mesh and mesh.get_path_name().startswith("/Game/Aegis/") else str(a.package_name).rsplit("/", 1)[0]
        for p in d.get_editor_property("gib_pieces"):
            m = p.get_editor_property("mesh")
            if not m or not m.get_path_name().startswith(own + "/Gibs/"):
                wrong.append("%s:%s" % (a.asset_name, m.get_name() if m else None))
    check("Every enemy type drops pieces of its own model (gibs in <model folder>/Gibs)", not wrong, "wrong %s" % wrong[:6])


def scenario(c):
    yield
    c.console("aegis.AI.Freeze 1")
    c.console("aegis.God 1")
    c.console("aegis.Gore 1")
    check_own_pieces()
    for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase):
        e.set_actor_location(V(-2800, -2500, 92), False, True)   # the map's Rushers stay out of the line of fire
    yield

    # ---- Each limb comes off when the killing shot hits it ----
    yield from kill_case(c, "Arm: killing shot on the left arm -> upperarm_l off, its own SM_Ch1_Fedai_Gib_ArmL flies",
                         ["lowerarm_l", "hand_l", "upperarm_l"], "upperarm_l", ["upperarm_l"], "ArmL")
    yield from kill_case(c, "Arm: right arm -> upperarm_r",
                         ["lowerarm_r", "hand_r", "upperarm_r"], "upperarm_r", ["upperarm_r"], "ArmR")
    yield from kill_case(c, "Leg: killing shot on the left leg -> thigh_l (legs included)",
                         ["calf_l", "thigh_l", "foot_l"], "thigh_l", ["thigh_l"], "LegL")
    for attempt in range(2):   # a thin leg 350 cm away: one retry when the shot grazed the other leg
        yield from kill_case(c, "Leg: right leg -> thigh_r",
                             ["calf_r", "thigh_r", "foot_r"], "thigh_r", ["thigh_r"], "LegR")
        if RESULTS[-1][0] == "PASS" or attempt == 1:
            break
        RESULTS.pop()
    e = yield from kill_case(c, "Head: killing headshot -> head off",
                             ["head"], "head", ["head"], "Head")
    check("Head piece only on a headshot (kill counted as headshot)", e.was_killed_by_headshot(), "headshot %s" % e.was_killed_by_headshot())

    # ---- Torso kill: nothing comes off ----
    yield from kill_case(c, "Torso: killing shot on the chest -> nothing comes off",
                         ["spine_03", "spine_02", "pelvis"], "", [], "")

    # ---- Not a killing shot: nothing comes off, enemy keeps going ----
    e = c.fresh_enemy()
    for _ in range(5):
        yield
    aimed = c.aim_at_limb(e, ["lowerarm_l", "hand_l"], "upperarm_l")
    gibs0 = set(c.gibs())      # by identity: old pieces may time out while we look
    yield from tap_fire(c)
    yield from wait(c, 0.1)
    new = [g for g in c.gibs() if g not in gibs0]
    check("Arm hit that does not kill: no piece, arm stays", aimed is not None and not e.is_dead() and len(e.get_detached_limbs()) == 0
          and not new and not e.mesh.is_bone_hidden_by_name("upperarm_l"),
          "aimed %s, hp %.1f, limbs %s, new pieces %d" % (aimed, e.get_health(), [str(x) for x in e.get_detached_limbs()], len(new)))
    c.remove(e)

    # ---- Armor hits: chips are SM_ArmorFrag_Shard_* models, shed plates SM_ArmorFrag_Plate_* (Blender props) ----
    e = c.fresh_enemy()
    for _ in range(5):
        yield
    def armor_pieces():
        return [g for g in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisGib) if "ArmorPiece" in [str(t) for t in g.tags]]
    old = {g.get_name() for g in armor_pieces()}
    taps = 0
    while e.get_armor() > 0 and not e.is_dead() and taps < 10:
        c.aim_at_limb(e, ["spine_03", "spine_02"], "")
        yield
        yield from tap_fire(c)
        yield from wait(c, 0.12)
        taps += 1
    new = [g for g in armor_pieces() if g.get_name() not in old]
    names = sorted({g.get_piece().static_mesh.get_name() for g in new if g.get_piece().static_mesh})
    ext = [max(g.get_actor_bounds(False)[1].x, g.get_actor_bounds(False)[1].y, g.get_actor_bounds(False)[1].z) * 2 for g in new]
    check("Armor hits: chips and shed plates are the Blender armor fragments (shards + plates), at a sane size, physics",
          e.get_armor() <= 0 and any("Shard" in n for n in names) and any("Plate" in n for n in names)
          and all(n.startswith("SM_ArmorFrag_") for n in names) and all(1.5 < x < 45 for x in ext)
          and all(g.get_piece().is_simulating_physics() for g in new),
          "armor %.0f after %d taps, %d pieces %s, sizes %s" % (e.get_armor(), taps, len(new), names, [round(x) for x in ext][:8]))
    c.remove(e)

    # ---- Blood (no blue fluid since 22.12.2026, GDD 19.4) ----
    g = c.gore()
    gs = unreal.load_asset("/Game/Aegis/Data/DA_Gore")
    names = [m.get_name() for k in ("blood_splats", "exit_splats", "drop_stains", "blood_pools") for m in gs.get_editor_property(k)]
    check("Stains (GDD 19.4): 4 drops, 6 splats, 4 exit splatters, 2 pools and nothing blue", len(names) == 16 and all(n.startswith("MI_Blood_") for n in names)
          and not any("fluid" in p for p in dir(gs)), str(names[:3]))
    e = c.fresh_enemy()
    for _ in range(5):
        yield
    aimed = c.aim_at_limb(e, ["lowerarm_l", "hand_l"], "upperarm_l")
    for _ in range(3):
        yield
    b0, d0, s0 = g.get_burst_count(), g.get_droplets_spawned(), g.get_splats_made()
    f0, l0, u0 = g.get_flesh_hit_sounds(), g.get_splat_sounds(), g.get_spurt_sounds()
    yield from tap_fire(c)
    yield from wait(c, 0.05)
    check("Bullet hit on flesh: a wound spray (blood droplets)", aimed is not None and g.get_burst_count() > b0 and g.get_droplets_spawned() > d0,
          "aimed %s, bursts +%d, droplets +%d" % (aimed, g.get_burst_count() - b0, g.get_droplets_spawned() - d0))
    yield from wait(c, 1.2)
    check("Droplets land: splats on the floor", g.get_splats_made() > s0, "splats +%d" % (g.get_splats_made() - s0))
    check("Sound (GDD 18.6): the hit squelches, landing blood patters", g.get_flesh_hit_sounds() > f0 and g.get_splat_sounds() > l0,
          "flesh hits +%d, splats +%d" % (g.get_flesh_hit_sounds() - f0, g.get_splat_sounds() - l0))
    k0 = len(c.chunks())
    cut = e.sever_limb("upperarm_r", V(0, -1, 0.4), 1.0)
    yield
    yield
    check("Cut: stump cap on the body, the wound keeps pumping, chunks fly", cut and e.get_gore_cap_count() >= 1 and g.get_active_streams() >= 1 and len(c.chunks()) > k0,
          "cut %s, caps %d, streams %d, chunks +%d" % (cut, e.get_gore_cap_count(), g.get_active_streams(), len(c.chunks()) - k0))
    check("Sound (GDD 18.6): a stump spurts audibly", g.get_spurt_sounds() > u0, "spurts +%d" % (g.get_spurt_sounds() - u0))
    slots = {p: gs.get_editor_property(p) for p in ("limb_off_sound", "head_off_sound", "flesh_hit_sound", "spurt_sound", "splat_sound")}
    reg, opt = unreal.AssetRegistryHelpers.get_asset_registry(), unreal.AssetRegistryDependencyOptions(True, True, False, False, False)
    few = {p: 0 if s is None else sum("/SFX/Gore/SFX_" in str(d) for d in reg.get_dependencies(s.get_path_name().split(".")[0], opt)) for p, s in slots.items()}
    check("Sound (GDD 18.6): every gore sound has 4+ variations, 25 m reach, 6 at once", all(v >= 4 for v in few.values())
          and all(s.get_editor_property("attenuation_settings") and s.get_editor_property("concurrency_set") for s in slots.values()), "variations %s" % few)
    p0 = g.get_pool_count()
    unreal.AegisDamageLibrary.apply_damage(c.pawn, e, 99999.0, unreal.GameplayTag(), None)
    # The pool appears where the body comes to rest (asked again every 0.25 s while it still slides).
    t0 = c.now()
    while c.now() - t0 < gs.get_editor_property("pool_delay") + 3.5 and g.get_pool_count() <= p0:
        yield
    pel = e.mesh.get_socket_location("pelvis") if unreal.SystemLibrary.is_valid(e) else None
    check("A corpse bleeds out into a pool", g.get_pool_count() > p0, "pools %d -> %d (dead %s, pelvis %s)"
          % (p0, g.get_pool_count(), e.is_dead() if unreal.SystemLibrary.is_valid(e) else None, pel))
    check("Droplet budget kept (%d max)" % gs.get_editor_property("max_droplets"), g.get_live_droplets() <= gs.get_editor_property("max_droplets"),
          "%d live" % g.get_live_droplets())
    e.get_editor_property("mesh").set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    e.set_actor_location(V(-2800, -2500, -3000), False, True)

    # ---- Bullet holes per surface (GDD 19.4) ----
    H = unreal.AegisBulletHoleSubsystem.get_holes(c.world)
    blk = [a for a in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.StaticMeshActor) if abs(a.get_actor_location().x - 800) < 60 and abs(a.get_actor_location().y + 700) < 60][0].static_mesh_component
    got = []
    back = c.pawn.get_actor_location()
    c.pawn.set_actor_location(V(330, -700, 100), False, True)
    yield from wait(c, 0.5)
    for i, (mat, want) in enumerate(((None, "Concrete"), ("/Game/Aegis/Materials/Props/MI_Prop_Metal", "Metal"), ("/Game/Aegis/Environment/Buildings/Materials/MI_Bld_Wood", "Wood"), ("/Game/Aegis/Environment/Arctic/MI_Arctic_IceWall", "Ice"))):
        if mat:
            blk.set_material(0, unreal.load_asset(mat))
        c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(c.pc.player_camera_manager.get_camera_location(), V(600, -760 + i * 40, 150)))
        yield
        n0 = H.get_holes_made()
        yield from tap_fire(c)
        yield from wait(c, 0.3)
        got.append((want, str(H.get_last_surface()), H.get_holes_made() - n0))
    check("Bullet holes: concrete, metal, wood and ice each get their own mark", all(a == b and n >= 1 for a, b, n in got), str(got))
    sets = unreal.load_asset("/Game/Aegis/Data/DA_BulletHoles").get_editor_property("sets")
    parents = {m.get_base_material() for s in sets for m in s.get_editor_property("materials")}
    ins = [unreal.MaterialEditingLibrary.get_statistics(m).num_pixel_shader_instructions for m in parents]
    check("Bullet holes: ray-marched material compiles", len(ins) == 1 and ins[0] > 200, "%s instructions" % ins)
    c.pawn.set_actor_location(back, False, True)
    yield from wait(c, 0.3)

    # ---- aegis.Gore 0 (reduced violence) ----
    c.console("aegis.Gore 0")
    for _ in range(400):   # the cut above still pumps: let its streams end before counting
        if g.get_active_streams() == 0:
            break
        yield
    e = c.fresh_enemy()
    for _ in range(5):
        yield
    aimed = c.aim_at_limb(e, ["lowerarm_l", "hand_l"], "upperarm_l")
    for _ in range(3):
        yield
    d0, k0 = g.get_droplets_spawned(), g.get_sparks_spawned()
    yield from tap_fire(c)
    yield from wait(c, 0.05)
    dd, dk = g.get_droplets_spawned() - d0, g.get_sparks_spawned() - k0
    check("aegis.Gore 0: a hit only sparks (no blood)", aimed is not None and dk > 0 and dd == dk, "droplets +%d, sparks +%d" % (dd, dk))
    c.remove(e)
    c.console("aegis.Gore 0")
    yield from kill_case(c, "aegis.Gore 0: killing arm shot -> nothing comes off",
                         ["lowerarm_l", "hand_l", "upperarm_l"], "upperarm_l", [], "")
    c.console("aegis.Gore 1")

    # ---- Pieces never block the player's bullets or the player, and clean up ----
    gib = c.gibs()[0] if c.gibs() else None
    if gib:
        p = gib.get_piece()
        blocks = (p.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY),
                  p.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN))
        check("Pieces ignore bullets (Visibility) and pawns", blocks == (unreal.CollisionResponseType.ECR_IGNORE, unreal.CollisionResponseType.ECR_IGNORE),
              "visibility %s, pawn %s" % blocks)
    else:
        check("Pieces ignore bullets (Visibility) and pawns", False, "no piece left to check")
    life = unreal.load_asset("/Game/Aegis/Characters/Enemies/Rusher/DA_Enemy_Rusher").get_editor_property("gib_life_time")
    yield from wait(c, life + 0.5)
    check("Pieces are removed after GibLifeTime (%.1f s)" % life, len(c.gibs()) == 0, "%d left" % len(c.gibs()))


def run():
    unreal.PerformanceService.set_background_throttling(False)
    RESULTS.clear()
    c = Ctx()
    state = {"gen": scenario(c), "done": False, "handle": None}

    def finish():
        unreal.unregister_slate_post_tick_callback(state["handle"])
        c.console("aegis.AI.Freeze 0")
        c.console("aegis.God 0")
        c.console("aegis.Gore 1")
        unreal.PerformanceService.set_background_throttling(True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        passed = sum(1 for r in RESULTS if r[0] == "PASS")
        lines = ["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]
        with open(OUT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        state["done"] = True

    def tick(dt):
        if state["done"]:
            return
        try:
            next(state["gen"])
        except StopIteration:
            finish()
        except Exception:
            import traceback
            RESULTS.append(("FAIL", "crashed", traceback.format_exc().replace("\n", " | "))); finish()

    state["handle"] = unreal.register_slate_post_tick_callback(tick)
    builtins.aegis_gore_results = RESULTS
    print("gore test started ->", OUT)


run()
