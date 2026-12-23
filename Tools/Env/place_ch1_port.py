# GDD §21.11 (Karahan 23.12.2026) · Chapter 1 stands in a working freight harbour.
# 1 "yard": the empty square under the railway bridge becomes a freight station: two goods sheds with loading platforms along the north,
#   a train with a wagon one walks through along the south, a signal box in the east, the bridge as a real steel bridge that goes on over the water.
# 2 "around": the bare slab behind the walls: container field, yard gantries, tanks, silos, quays with cranes and ships.
# 3 "helipad": the container that stood where the helicopter lands is gone.
# Meshes: Tools/Content/build_port.py. builtins.port_zone = "yard|around|dock|helipad|night" (all by default). Safe to run again: only actors tagged
# PortWorld_<zone> are made again. After it: RebuildNavigation, bake_rain_height.py, place_map_edges.py.
import builtins, math, random, unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); L = unreal.load_asset; V = unreal.Vector
W_, P_, B_ = "/Game/Aegis/Environment/Port/World/", "/Game/Aegis/Environment/Port/", "/Game/Aegis/Environment/Buildings/SM_City_"
SODIUM, COLD, RED, WARM = (1.0, .52, .18), (.72, .86, 1.0), (1.0, .05, .03), (1.0, .66, .34)
PAINT = ["PaintRed", "PaintBlue", "PaintGreen", "PaintOrange", "PaintGrey", "PaintWhite"]
wld = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); assert wld.get_name() == "L_Ch1_RustyRain", wld.get_name()
S_ = dict(zone="", n=0, light=0); rn = random.Random(2111)
R = lambda yaw=0.0, pitch=0.0, roll=0.0: unreal.Rotator(roll, pitch, yaw)


def clear(zone):
    S_["zone"] = zone; t = "PortWorld_" + zone; [eas.destroy_actor(a) for a in eas.get_all_level_actors() if t in [str(q) for q in a.tags]]


def own(a, label, sub=""):
    a.tags = list(a.tags) + ["PortWorld", "PortWorld_" + S_["zone"]]; a.set_actor_label("PW_%s_%03d" % (label, S_["n"])); a.set_folder_path("PortWorld/" + S_["zone"] + ("/" + sub if sub else "")); S_["n"] += 1; return a


def put(name, x, y, z=0.0, yaw=0.0, s=1.0, solid=False, paint=None, pitch=0.0, roll=0.0, nav=None, shadow=True, path=None):
    """A piece of the kit (its glass comes along). solid = the player can touch it."""
    p = path or W_ + "SM_PW_" + name; out = None
    for q in (p, p + "_Glass"):
        if q != p and (path or not unreal.EditorAssetLibrary.does_asset_exist(q)): continue
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(x, y, z), R(yaw, pitch, roll)); c = a.static_mesh_component; c.set_static_mesh(L(q)); a.set_actor_scale3d(V(*s) if isinstance(s, tuple) else V(s, s, s))
        if not solid: c.set_collision_profile_name("NoCollision")
        c.set_editor_property("can_ever_affect_navigation", bool(solid if nav is None else nav))
        if not shadow or q != p: c.set_editor_property("cast_shadow", False)
        if paint:
            for i, m in enumerate(c.static_mesh.static_materials):
                if str(m.material_slot_name).startswith("PaintRed"): c.set_material(i, L(W_ + "MI_PW_" + paint))
        own(a, name.split("_")[-1] if path else name, "Geo"); out = out or a
    return out


def box(x, y, z=0.0, yaw=0.0, solid=True, short=False, paint=None): return put("Cont20" if short else "Cont40", x, y, z, yaw, solid=solid, paint=paint or rn.choice(PAINT))


def light(x, y, z, col, cd, r, label="Lamp", spot=None, pitch=-90.0, yaw=0.0, shadow=False, vol=.6, src=18.0):
    a = eas.spawn_actor_from_class(unreal.SpotLight if spot else unreal.PointLight, V(x, y, z), R(yaw, pitch)); c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); c.set_intensity(cd); c.set_light_color(unreal.LinearColor(*col, 1)); c.set_attenuation_radius(r); c.set_cast_shadows(shadow)
    c.set_volumetric_scattering_intensity(vol); c.set_editor_property("source_radius", src); c.set_editor_property("max_draw_distance", 16000.0); c.set_editor_property("max_distance_fade_range", 2500.0)
    if spot: c.set_outer_cone_angle(spot); c.set_inner_cone_angle(spot * .5)
    S_["light"] += 1; return own(a, "Light_" + label, "Lights")


def ground(x0, x1, y0, y1):
    """20 m floor plates of the port kit, top at z 0."""
    m = L(P_ + "Meshes/SM_Port_Floor_2000"); b = m.get_bounding_box(); cx, cy = (b.min.x + b.max.x) / 2, (b.min.y + b.max.y) / 2; sx, sy = b.max.x - b.min.x, b.max.y - b.min.y; nx, ny = max(1, round((x1 - x0) / 2000)), max(1, round((y1 - y0) / 2000)); w, h = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            kx, ky = w / sx, h / sy; a = put("Floor", x0 + w * (i + .5) - cx * kx, y0 + h * (j + .5) - cy * ky, -b.max.z, s=(kx, ky, 1), solid=True, nav=False, path=P_ + "Meshes/SM_Port_Floor_2000"); a.static_mesh_component.set_material(0, L(P_ + "Materials/MI_PortW_YardGround"))


def quay(a0, a1, at, side):
    """Quay edge; side N / S / W / E = where the water is."""
    n = max(1, round((a1 - a0) / 2000)); w = (a1 - a0) / n; yaw = dict(N=0, S=180, W=90, E=-90)[side]
    for i in range(n): c = a0 + w * (i + .5); put("Quay", *((c, at) if side in "NS" else (at, c)), 0, yaw, s=(w / 2000, 1, 1))


def track(x0, x1, y, yaw=0.0, z=0.0):
    n = max(1, round((x1 - x0) / 2000)); w = (x1 - x0) / n
    for i in range(n): put("Track", x0 + w * (i + .5), y, z, yaw, s=(w / 2000, 1, 1), nav=False)


def mast(x, y, cd=2600.0, r=6000.0, shadow=False): put("Mast", x, y); light(x, y, 2440, SODIUM, cd, r, "Mast", spot=72, shadow=shadow, vol=.35, src=80)


def retire(test):
    """Takes grey-box actors of the older passes out of the level (they are made by build_ch1_rusty_rain.py / dress_ch1_*.py)."""
    n = 0
    for a in eas.get_all_level_actors():
        if not any(str(t).startswith("PortWorld") for t in a.tags) and test(a.get_actor_label(), a.get_actor_location()): eas.destroy_actor(a); n += 1
    print("RETIRED", n)


def yard():
    clear("yard")
    old = ("A1_Bridge_Pillar", "A2_Descent_Crushed", "Tidy_A2_Descent_Crushed", "Art_A2_N_", "Art_A2_LandingLamp", "A2_Descent_Main_Landing", "A1_Bridge_Main_Landing", "A1_Bridge_FreightCar", "TripoDressing_A1_Bridge_FreightCar", "Art_Fix_A2_LandingLamp")
    inside = lambda p: -19100 < p.x < -9100 and 1700 < p.y < 6200
    retire(lambda l, p: inside(p) and (l.startswith(old) or (l in ("StaticMeshActor", "StaticMeshActor2")) or (l.startswith("A2_Descent_Wall") and p.y > 5700 and p.x > -18900) or (l.startswith("Art_Junk") and p.y > 5100) or (l.startswith("Art_A2_W"))))
    # ---- ground to the north and west, water edge
    ground(-21000, -9000, 6000, 8000); ground(-21000, -19000, -7000, 6000); quay(-21000, -9000, 8000, "N"); quay(-7000, 8000, -21000, "W")
    # ---- goods sheds with platforms: a street of its own along the north side
    put("ShedA", -16400, 5400, 0, 0, solid=True); put("ShedB", -11600, 5400, 0, 0, solid=True); put("Wall", -18915, 5410, 0, 0, s=(.6, 1, 3.5), solid=True, path=P_ + "Meshes/SM_Port_Wall_400")
    for x in range(-18500, -9200, 600): light(x, 5210, 640, SODIUM, 70, 1100, "Canopy", spot=62, vol=.8) if (x // 600) % 2 else None
    for x in (-17900, -15500, -14900, -12500): light(x, 6000, 590, COLD, 90, 1500, "Bay", spot=70, vol=.5); light(x, 5330, 520, COLD, 220, 2200, "BayOut", spot=58, pitch=-28, yaw=-90, shadow=True, vol=1.0)
    put("Forklift", -15500, 5270, 120, 200, solid=True); put("Goods", -17000, 5190, 120, 2, s=.8, solid=True); put("Forklift", -12500, 6100, 120, 80, solid=True)
    put("Truck", -18500, 4440, 0, -90, solid=True); box(-18500, 4440 + 20, 128, 90, paint="PaintBlue"); put("Truck", -10700, 4440, 0, -90, solid=True)
    # ---- the freight train on the south track; the brown wagon is the way into the lane behind it
    y = 2330; track(-21000, -11400, y); put("BufferStop", -11400, y, 0, 180, solid=True); track(-21000, -13000, 2900)
    x = -12620; put("Loco", x, y, 0, 0, solid=True); light(x + 830, y, 268, COLD, 700, 3600, "LocoLamp", spot=20, pitch=-5, yaw=0, shadow=True, vol=1.6); light(x - 340, y, 340, WARM, 9, 500, "LocoCab")
    x -= 1510; put("FlatCar", x, y, 0, 0, solid=True); box(x, y, 118, paint="PaintGreen"); x -= 1370; put("BoxCar", x, y, 0, 0, solid=True); light(x, y, 340, WARM, 16, 700, "BoxCar"); box_x = x
    x -= 1370; put("FlatCar", x, y, 0, 0, solid=True); box(x - 306, y, 118, short=True, paint="PaintOrange"); box(x + 306, y, 118, short=True, paint="PaintGrey"); x -= 1370; put("TankCar", x, y, 0, 0, solid=True); x -= 1370; put("TankCar", x, y)
    put("Signal", -13150, 2620, 0, 180, solid=True); light(-13180, 2620, 490, RED, 14, 700, "Signal")
    # steps to the wagon floor from both sides
    for s, d in ((230, 0), (-235, 0)): put("Goods", box_x, y + s, -14, 0, s=(.001, .001, .001)) if False else put("Crate", box_x, y + s, 0, 0, s=(1.6, .75, .55), solid=True, path="/Engine/BasicShapes/Cube").static_mesh_component.set_material(0, L(W_ + "MI_PW_Timber"))
    # ---- second track: a wagon that left the rails when the bridge broke, cover on the way
    put("FlatCar", -14900, 2960, 6, -7, solid=True, roll=3); box(-14650, 3190, 0, 24, paint="PaintRed"); put("Beams", -16900, 3080, 0, 4, solid=True); put("Goods", -13350, 3050, 0, 20, solid=True)
    # ---- signal box in the east: stairs, view over the station
    put("SignalBox", -9650, 4250, 0, -90, solid=True); light(-9650, 4250, 660, WARM, 34, 1000, "SignalBox"); light(-9950, 4250, 560, WARM, 40, 1500, "SignalBoxOut", spot=60, pitch=-35, yaw=180, vol=.8)
    # ---- landing: what fell off the bridge, containers as cover, lamps
    put("Rubble", -13350, 4000, 0, 10, solid=True); box(-11900, 3180, 0, 8, paint="PaintBlue"); box(-11850, 3190, 259, 14, paint="PaintWhite", short=True); box(-10350, 2950, 0, 78, paint="PaintGreen"); put("Stacker", -12300, 4750, 0, 205, solid=True); light(-12600, 4640, 170, COLD, 120, 1500, "StackerLamp", spot=34, pitch=-6, yaw=205, vol=1.2)
    put("Car", -11500, 3850, 0, 130, solid=True); put("Car", -16100, 4750, 0, 12, solid=True); put("Beams", -10900, 3500, 0, 92, solid=True, s=(.7, 1, .8))
    for x, y_, cd in ((-13650, 4780, 2600), (-10000, 2560, 2200), (-17900, 3180, 2400)): put("Mast", x, y_, 0, 0, s=(.8, .8, .55), solid=True); light(x, y_, 1330, SODIUM, cd, 3600, "YardMast", spot=68, shadow=True, vol=.7, src=60)
    # ---- the bridge: piers, trusses, torn end, and on over the water to the city
    for x in (-18000, -16000, -14250): put("BridgePier", x, 4000, 0, 0, s=(1, 1, .955), solid=True)
    for x in (-17000, -15000): put("BridgeSpan", x, 4000, 1200); track(x - 1000, x + 1000, 4000, 0, 1201)
    put("BridgeEnd", -14000, 4000, 1200)
    for i in range(11): x = -19000 - 2000 * i; put("BridgeSpan", x, 4000, 1200, shadow=i < 3); put("BridgePier", x - 1000, 4000, -900 if i > 0 else 0, 0, s=(1, 1, 1.815 if i > 0 else .955)); track(x - 1000, x + 1000, 4000, 0, 1201)
    put("BoxCar", -18950, 3960, 1204, 24, roll=-5); put("FlatCar", -20600, 3990, 1208, -4); box(-20600, 3990, 1326, -4, False, paint="PaintRed"); put("TankCar", -22050, 4000, 1206)
    put("BoxCar", -16600, 4235, 1206, 4, roll=2, solid=True); put("Cont20", -14900, 4250, 1200, 12, solid=True, paint="PaintBlue")
    for x in (-19400, -23000, -28000, -34000): light(x, 4000, 1900, SODIUM, 700, 3000, "BridgeLamp", vol=.4)
    # ---- west side: fence, apron, tugs at the quay
    for i in range(33): yy = -6800 + 400 * i; put("Fence", -19080, yy, 0, 90) if not 3500 < yy < 4500 else None
    put("Tug", -21700, 1400, -150, 88); put("Tug", -21720, -900, -150, 93, paint=None); mast(-20200, 2700); mast(-20200, -2600); put("Truck", -20000, 5200, 0, 80); box(-19700, 900, 0, 88, False); box(-19700, 640, 0, 90, False, paint="PaintGrey"); light(-21600, 1500, 560, WARM, 60, 1200, "Tug")
    # ---- guards: the station is not empty any more
    RUSH, GLASS = (unreal.EditorAssetLibrary.load_blueprint_class("/Game/Aegis/Characters/Enemies/%s" % n) for n in ("Rusher/BP_Enemy_Rusher", "GlassCannon/BP_Enemy_GlassCannon"))
    def guard(c, x, y, z, yaw, route=None):
        a = own(eas.spawn_actor_from_class(c, V(x, y, z + 100), R(yaw)), "Guard", "Enemies"); a.set_actor_label("A2_Station_Guard_%02d" % S_["n"])
        if route:
            r = own(eas.spawn_actor_from_class(unreal.AegisPatrolRoute, V(*route[0])), "Patrol", "Enemies"); sp = r.get_component_by_class(unreal.SplineComponent); sp.clear_spline_points(False); [sp.add_spline_point(V(p[0], p[1], p[2] + 50), unreal.SplineCoordinateSpace.WORLD, False) for p in route]
            sp.set_closed_loop(True, False); sp.update_spline(); r.set_editor_property("loop", True); a.set_editor_property("patrol_route", r)
    guard(RUSH, -11200, 5230, 120, 180, [(-11200, 5230, 120), (-13300, 5230, 120), (-13300, 5200, 120)]); guard(RUSH, -10700, 3300, 0, 200, [(-10900, 3150, 0), (-12200, 3600, 0), (-11400, 4300, 0)]); guard(GLASS, -10280, 4250, 420, 180); guard(RUSH, -15450, 5900, 120, -90)
    print("YARD", S_)


def around():
    clear("around")
    # ---- south-west: container field with yard gantries, seen from the bridge and over every wall
    rows = [(-18150, -16850, -15550, -14250, -12950), (900, -500, -1900, -3300, -4700)]
    for j, y in enumerate(rows[1]):
        for i, x in enumerate(rows[0]):
            if rn.random() < .08: continue
            put(rn.choice(("Stack_A", "Stack_B", "Stack_A", "Stack_B", "Stack_C")), x, y, 0, rn.choice((0, 180)))
    put("Rtg", -15000, 200, 0, 0); put("Rtg", -17600, -2600, 0, 0); put("Rtg", -13200, -4000, 0, 0)
    for x, y in ((-17500, -1200), (-13600, -1200), (-15500, -5600), (-12000, 1100)): mast(x, y)
    quay(-19000, 6400, -7000, "S"); put("Crane", -14500, -5200, 0, 0, path=B_ + "Crane"); put("Crane", -8800, -5300 - 1500, 0, 0, path=B_ + "Crane") if False else None
    put("ShipCargo", -12500, -9150, -150, 180, path=B_ + "ShipCargo"); light(-12500, -7400, 1500, SODIUM, 500, 4200, "ShipDeck", vol=.3); light(-19000, -7300, 1700, COLD, 400, 3600, "ShipBridge", vol=.3)
    for x in (-17800, -15900): put("Truck", x, -6000, 0, rn.choice((0, 180))); box(x + 30, -6000, 128, 0, False)
    # ---- north: tank farm, rail sidings, silos, ship at the quay
    for x, y in ((-8000, 900), (-5900, 900), (-3800, 900), (-8000, 3000), (-5900, 3000)): put("StoreTank", x, y, 0, rn.uniform(0, 360))
    for x in (-8000, -6000, -4000): put("PipeBridge", x, 2000)
    track(-9000, 5000, 4500); track(-9000, 5000, 5050); [put(rn.choice(("TankCar", "TankCar", "FlatCar")), -7900 + 1370 * i, 4500) for i in range(5)]; [put("FlatCar", -4800 + 1370 * i, 5050) for i in range(6)]; [box(-4800 + 1370 * i, 5050, 118, 0, False) for i in range(6) if i != 3]; put("Loco", 3600, 5050)
    put("Silos", 1200, 3000, 0, 0, s=.92); [put(rn.choice(("Stack_B", "Stack_C")), x, y, 0, rn.choice((0, 180))) for x, y in ((3300, 2100), (4700, 2100), (4700, 3400), (-2400, 2100), (-2400, 3400))]
    quay(-9000, 5900, 6000, "N"); put("ShipCargo", -2500, 8250, -150, 0, path=B_ + "ShipCargo"); put("Crane", -6200, 4300 - 1400, 0, 180, path=B_ + "Crane") if False else None; light(-2500, 6500, 1500, SODIUM, 500, 4200, "ShipDeck", vol=.3)
    for x, y in ((-7000, 1900), (-2600, 4200), (2800, 4200), (-4600, 3600)): mast(x, y)
    print("AROUND", S_)


def dock():
    """Dry dock, office quay and pier: ships over the walls, working machines along the empty north lane."""
    clear("dock")
    put("ShipCargo", 11500, 5250, -150, 0, s=.62, path=B_ + "ShipCargo"); put("ShipTanker", 15800, -4700, -150, 180, s=.5, path=B_ + "ShipTanker")
    light(9500, 4300, 1300, SODIUM, 420, 3600, "ShipDeck", vol=.3); light(13500, 4300, 1300, COLD, 380, 3600, "ShipDeck", vol=.3); light(13500, -3700, 1100, SODIUM, 420, 3600, "ShipDeck", vol=.3); light(18000, -3700, 1100, COLD, 320, 3600, "ShipDeck", vol=.3)
    put("Truck", 13450, 3230, 0, 0, solid=True); box(13480, 3230, 128, 0, paint="PaintGrey"); put("Stacker", 14250, 1500, 0, 215, solid=True); light(13900, 1240, 170, COLD, 120, 1500, "StackerLamp", spot=34, pitch=-6, yaw=215, vol=1.2)
    put("Beams", 12950, 750, 0, 90, solid=True, s=(.8, 1, 1)); put("Goods", 9050, 1500, 0, 85, solid=True); put("Forklift", 9150, 500, 0, 60, solid=True); put("Goods", 13900, -2480, 0, 0, s=.9, solid=True); put("Car", 9050, -900, 0, 96, solid=True)
    for x, y in ((14650, 2700), (9000, 2700)): put("Mast", x, y, 0, 0, s=(.8, .8, .55), solid=True); light(x, y, 1330, SODIUM, 2000, 3400, "DockMast", spot=66, shadow=True, vol=.6, src=60)
    put("Tug", 17600, 700, -150, 6); light(17600, 700, 560, WARM, 60, 1200, "Tug"); put("Tug", 21500, 1350, -150, 176); light(21500, 1350, 560, WARM, 60, 1200, "Tug")
    print("DOCK", S_)


def helipad():
    """The two containers stood under the rotor: gone, with their beacon. Low things only: nothing on the pad is higher than the skids' step."""
    clear("helipad"); retire(lambda l, p: "F2_Helipad_Container" in l or (l.startswith("WP_Beacon") and l.endswith("F2helipad")))
    for x in (25060, 25600, 26140): light(x, -1640, 60, COLD, 14, 420, "PadEdge", vol=1.2); light(x, -560, 60, COLD, 14, 420, "PadEdge", vol=1.2)
    put("Tug", 25500, -2650, -150, 4); light(25500, -2650, 560, WARM, 60, 1200, "Tug")
    print("HELIPAD", S_)


def night():
    """The chapter was near black away from its lamps: more light from the sky, the same mood."""
    for a in eas.get_all_level_actors():
        l = a.get_actor_label()
        if l == "W0_Moon": a.get_component_by_class(unreal.DirectionalLightComponent).set_intensity(1.7)
        elif l == "W0_SkyLight_HDRI": a.get_component_by_class(unreal.SkyLightComponent).set_intensity(1.5)
    print("NIGHT")


for z_ in (getattr(builtins, "port_zone", None) or "yard|around|dock|helipad|night").split("|"): globals()[z_]()
