# Not in GDD (Emrecan 22.12.2026) · PIE test of the pistol (key 2) and the plasma greatsword (key 3, weapon id Knife) that are always carried.
# Run with run_suites.py ("sidearms") on L_Test_Movement. Results: Saved/Tests/sidearms_results.txt
import unreal, builtins, os

IS = unreal.InputService
I = "/Game/Aegis/Core/Input/"
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Saved", "Tests", "sidearms_results.txt")
RESULTS = []
KIN = unreal.AegisAmmoPool.KINETIC


def check(name, ok, detail=""):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


class Ctx:
    def __init__(self):
        self.world = unreal.EditorLevelLibrary.get_pie_worlds(False)[0]
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = self.pc.get_controlled_pawn()
        self.inv = self.pawn.get_weapon_inventory()
        self.rig = self.pawn.get_component_by_class(unreal.AegisFPRigComponent)
        d = sorted(unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.AegisTrainingDummy), key=lambda x: x.get_actor_location().x)
        self.dummy, self.rest = d[0], d[1:]

    def now(self): return unreal.GameplayStatics.get_time_seconds(self.world)
    def wid(self): return str(self.inv.get_current_weapon().get_weapon_data().get_editor_property("weapon_id"))
    def console(self, s): unreal.SystemLibrary.execute_console_command(self.world, s)

    def place(self, dist, dummy_yaw=180.0):
        self.pawn.set_actor_location(unreal.Vector(-2800, 2500, 100), False, True)
        self.dummy.set_actor_location(unreal.Vector(-2800 + dist, 2500, 0), False, True); self.dummy.set_actor_rotation(unreal.Rotator(0, 0, dummy_yaw), True)
        for i, d in enumerate(self.rest): d.set_actor_location(unreal.Vector(-2800, -2500 - 300 * i, 0), False, True)
        self.dummy.reset_vitals(); self.dummy.clear_stats()

    def aim(self, z=100.0):
        cam = self.pc.player_camera_manager.get_camera_location()
        self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, self.dummy.get_actor_location() + unreal.Vector(0, 0, z)))


def wait(c, s):
    t = c.now()
    while c.now() - t < s: yield


def press(c, action, value=1.0):
    IS.inject_action(I + action, value); yield; yield; yield


def key(c, n):
    yield from press(c, "IA_WeaponSlot", float(n))
    t = c.now()
    while c.inv.is_switching() and c.now() - t < 1.5: yield
    yield from wait(c, 1.05)          # the draw move


def scenario(c):
    yield from wait(c, 0.6)
    imc = unreal.load_asset(I + "IMC_Default")
    keys = [m.get_editor_property("key").export_text().strip('"') for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings") if m.get_editor_property("action").get_name() == "IA_WeaponSlot"]
    check("Number keys 1 to 7 are bound", all(k in keys for k in ("One", "Two", "Three", "Four", "Five", "Six", "Seven")), str(keys))
    check("Pistol and knife are carried next to the Wraith; the weapon list itself is unchanged", c.inv.get_sidearm_count() == 2 and c.inv.get_weapon_count() == 1 and [str(x) for x in c.inv.get_weapon_ids()] == ["Wraith"],
          "%d side arms, %d weapons" % (c.inv.get_sidearm_count(), c.inv.get_weapon_count()))

    # ---- pistol ----
    kin = c.inv.get_reserve(KIN)
    yield from key(c, 2)
    w = c.inv.get_current_weapon(); d = w.get_weapon_data()
    size, dmg = d.get_editor_property("magazine_size"), d.get_editor_property("damage")
    parts = [x.static_mesh.get_name() for x in w.get_components_by_class(unreal.StaticMeshComponent) if x.static_mesh]
    check("Key 2 = pistol, magazine full, with frame, slide and magazine", c.wid() == "Pistol" and w.get_ammo_in_magazine() == size and {"SM_Pistol_Frame", "SM_Pistol_Slide", "SM_Pistol_Magazine"} <= set(parts), "%s %d %s" % (c.wid(), w.get_ammo_in_magazine(), parts))
    txt = c.pc.get_hud().get_ammo_text()
    check("HUD shows the endless reserve", txt.startswith("PISTOL") and "\u221e" in txt, ascii(txt))
    c.place(700); yield; yield; c.aim(); yield; yield
    IS.inject_action(I + "IA_Fire", 1.0); back = 0.0
    for _ in range(12):
        yield; back = max(back, w.get_slide_back())
    yield from wait(c, 0.4)
    check("One press = one shot, full damage, the slide runs back and closes", w.get_ammo_in_magazine() == size - 1 and abs(c.dummy.get_total_damage() - dmg) < 0.1 and back > 0.6 and w.get_slide_back() < 0.05,
          "mag %d, damage %.1f, slide %.2f -> %.2f" % (w.get_ammo_in_magazine(), c.dummy.get_total_damage(), back, w.get_slide_back()))
    t0 = c.now(); yield from press(c, "IA_Reload"); started = w.is_reloading(); ev = c.rig.get_events_fired()
    while w.is_reloading() and c.now() - t0 < 4: yield
    took = c.now() - t0
    check("Reload fills the magazine, takes nothing from the ammo of the rifles", started and w.get_ammo_in_magazine() == size and c.inv.get_reserve(KIN) == kin and abs(took - d.get_editor_property("reload_time")) < 0.15, "%.2f s, kinetic %d -> %d" % (took, kin, c.inv.get_reserve(KIN)))
    n = sum(1 for e in d.get_editor_property("reload_move").get_editor_property("events") if e.get_editor_property("sound"))
    check("Every step of the reload has its own sound", n >= 4 and c.rig.get_events_fired() - ev >= n, "%d sounds in the move, %d events" % (n, c.rig.get_events_fired() - ev))
    c.console("aegis.GiveAllWeapons"); yield

    # ---- knife ----
    yield from key(c, 3)
    k = c.inv.get_current_weapon(); kd = k.get_weapon_data(); light, heavy = kd.get_editor_property("light_strike"), kd.get_editor_property("heavy_strike")
    txt = c.pc.get_hud().get_ammo_text()
    check("Key 3 = the greatsword, no ammo count in the HUD", c.wid() == "Knife" and k.is_melee() and "/" not in txt, "%s '%s'" % (c.wid(), ascii(txt)))
    check("The blade burns", k.get_beam_lit() > 0.95, "%.2f" % k.get_beam_lit())
    err = max(abs(x) for x in (c.rig.get_hand_error(True), c.rig.get_hand_error(False)))
    check("Both hands hold the hilt", kd.get_editor_property("two_handed_hilt") and err < 2.5, "%.1f cm" % err)
    ld, lb = light.get_editor_property("damage"), light.get_editor_property("back_multiplier"); hd, hb = heavy.get_editor_property("damage"), heavy.get_editor_property("back_multiplier")

    # The blade cuts living enemies: a frozen Rusher stands in front, facing the player (180) or away (0).
    c.console("aegis.AI.Freeze 1")
    foes = sorted([e for e in unreal.GameplayStatics.get_all_actors_of_class(c.world, unreal.AegisEnemyBase) if e.get_actor_label().startswith("Rusher_")], key=lambda e: e.get_actor_label()); state = {"foe": 0, "hurt": 0.0}

    def stand(dist, yaw):
        c.place(3000); f = foes[state["foe"]]
        f.set_editor_property("use_controller_rotation_yaw", False)
        f.set_actor_location_and_rotation(unreal.Vector(-2800 + dist, 2500, 95), unreal.Rotator(0, 0, yaw), False, True)
        cam = c.pc.player_camera_manager.get_camera_location()
        c.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, f.get_actor_location() + unreal.Vector(0, 0, 25)))
        return f

    def strike(action, yaw, dist=140.0):
        f = stand(dist, yaw); yield; yield
        stand(dist, yaw); yield
        pool = lambda: f.get_health() + f.get_armor()     # the armour takes its share
        h0 = pool(); IS.inject_action(I + action, 1.0); yield; yield
        t = c.now()
        while c.now() - t < 0.95 and pool() == h0: yield
        state["hurt"] = h0 - pool(); yield from wait(c, 0.8)
        if f.is_dead(): state["foe"] += 1
    yield from strike("IA_Fire", 180.0); a = state["hurt"]
    check("Slash from the front", abs(a - ld) < 0.6, "%.1f (data %.0f)" % (a, ld))
    state["foe"] += 1; yield from strike("IA_AltFire", 180.0); b = state["hurt"]; full = foes[1].get_max_health() + foes[1].get_max_armor()
    check("Heavy blow (right click) from the front", abs(b - min(hd, full)) < 0.6, "%.1f (data %.0f, enemy has %.0f)" % (b, hd, full))
    state["foe"] = 2; yield from strike("IA_Fire", 0.0); e = state["hurt"]; full = foes[2].get_max_health() + foes[2].get_max_armor()
    check("Slash in the back does more", abs(e - min(ld * lb, full)) < 1.0, "%.1f (data %.0f x %.1f)" % (e, ld, lb))
    # a fresh enemy for the two strikes from far away: a dead one would pass "no damage" for the wrong reason
    cls = foes[0].get_class(); foes.append(unreal.AegisTestLibrary.spawn_actor_for_test(c.world, cls, unreal.Vector(-2380, 2500, 95), unreal.Rotator(0, 0, 180))); yield from wait(c, 0.3)
    state["foe"] = 3; yield from strike("IA_Fire", 180.0, 420.0); alive = foes[3].get_health()
    check("Out of reach = no damage", state["hurt"] == 0.0 and alive > 0, "%.1f, enemy has %.0f" % (state["hurt"], alive))
    c.place(3000)
    # the heavy blow sends a wave of plasma to an enemy far out of reach; it takes at most what the enemy has left
    wave = kd.get_editor_property("heavy_wave").get_editor_property("damage"); left = foes[3].get_health() + foes[3].get_armor()
    yield from strike("IA_AltFire", 180.0, 700.0)
    check("The wave of the heavy blow hits an enemy 7 m away", left > 0 and abs(state["hurt"] - min(wave, left)) < 0.6, "%.1f (data %.0f, enemy had %.0f)" % (state["hurt"], wave, left))
    # executions of the sword itself: one from the front, one stealth takedown from behind
    for f in foes: f.set_actor_location(unreal.Vector(-2800, -2800, 95), False, True)
    gk, td = kd.get_editor_property("glory_kills"), kd.get_editor_property("takedowns")
    check("The sword has its own executions", len(gk) >= 8 and len(td) >= 2, "%d executions, %d takedowns" % (len(gk), len(td)))
    for kind, yaw, names, n in (("GloryKill", 180.0, gk, 0), ("Takedown", 0.0, td, 1)):
        c.pawn.set_actor_location(unreal.Vector(-2800, 2500, 100), False, True); c.pc.set_control_rotation(unreal.Rotator(0, -6, 0))
        f = unreal.AegisTestLibrary.spawn_actor_for_test(c.world, cls, unreal.Vector(-2650, 2500, 95), unreal.Rotator(0, 0, yaw))
        c.console("aegis.%s.Force %d" % (kind, n)); yield from wait(c, 0.35)
        for _ in range(30):
            if kind == "Takedown" or f.is_glory_staggered(): break
            unreal.AegisDamageLibrary.apply_damage(c.pawn, f, max(1.0, f.get_health() - f.get_max_health() * 0.15), unreal.GameplayTag(), None); yield
        f.set_editor_property("use_controller_rotation_yaw", False); f.set_actor_rotation(unreal.Rotator(0, 0, yaw), True)
        c.console("aegis.AI.Freeze 0")
        ok = c.pawn.try_glory_kill() if kind == "GloryKill" else c.pawn.try_stealth_takedown()
        yield; move = str(c.rig.get_move_name()); t = c.now()
        while c.rig.is_playing_move() and c.now() - t < 4: yield
        yield from wait(c, 0.3); dead = not unreal.SystemLibrary.is_valid(f) or f.is_dead(); limbs = [str(x) for x in f.get_detached_limbs()] if unreal.SystemLibrary.is_valid(f) else []
        check("%s with the sword plays a move of the sword, kills and cuts" % kind, ok and move == str(names[n].get_editor_property("name")) and dead and len(limbs) > 0 and k.get_beam_lit() > 0.95, "%s, dead %s, cut off %s" % (move, dead, limbs))
        c.console("aegis.%s.Force -1" % kind); c.console("aegis.AI.Freeze 1"); yield from wait(c, 0.3)
    hits = []; swings = c.pawn.get_swing_count()
    t0 = c.now(); trail = 0.0
    while c.now() - t0 < 1.6:
        IS.inject_action(I + "IA_Fire", 1.0); yield; trail = max(trail, k.get_beam_trail())
        if c.pawn.get_swing_count() > swings: swings = c.pawn.get_swing_count(); hits.append(c.now())
    gaps = [y - x for x, y in zip(hits, hits[1:])]
    check("Holding the button chains the slashes at the speed of the data", len(hits) >= 3 and all(abs(g - 60.0 / kd.get_editor_property("rpm")) < 0.12 for g in gaps), "%d swings, gaps %s" % (len(hits), ["%.2f" % g for g in gaps]))

    yield from wait(c, 0.8)
    check("A slash leaves a trail of light that fades", trail > 0.5 and k.get_beam_trail() < 0.05, "%.2f, afterwards %.2f" % (trail, k.get_beam_trail()))

    # ---- the other weapons keep their places ----
    got = []
    for n in (1, 4, 5, 6, 7):
        yield from key(c, n); got.append(c.wid())
    check("Keys 1 and 4 to 7 = the collected weapons", got == [str(x) for x in c.inv.get_weapon_ids()], str(got))
    # save and load: the list of weapons in a save has no side arms in it, and they are there again afterwards
    yield from key(c, 3)
    check("The save list holds only the collected weapons", not ({"Pistol", "Knife"} & {str(x) for x in c.inv.get_weapon_ids()}) and c.inv.get_sidearm_count() == 2, str([str(x) for x in c.inv.get_weapon_ids()]))
    c.console("aegis.AI.Freeze 0")
    yield from key(c, 2)
    err = max(abs(x) for x in (c.rig.get_hand_error(True), c.rig.get_hand_error(False)))
    check("Hands reach the pistol", err < 2.5, "%.1f cm" % err)


def finish():
    unreal.PerformanceService.set_background_throttling(True)
    p = sum(r[0] == "PASS" for r in RESULTS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join("%s | %s | %s" % r for r in RESULTS) + "\nTOTAL %d/%d passed\n" % (p, len(RESULTS)))


_ctx = Ctx(); _gen = scenario(_ctx)


def _tick(dt):
    try:
        next(_gen)
    except StopIteration:
        unreal.unregister_slate_post_tick_callback(builtins.sidearm_handle); finish()
    except Exception:
        import traceback
        unreal.unregister_slate_post_tick_callback(builtins.sidearm_handle)
        check("test crashed", False, traceback.format_exc().replace("\n", " | ")); finish()


builtins.sidearm_handle = unreal.register_slate_post_tick_callback(_tick)
