# GDD §21.11 · the golden half of Chapter 4 filled: blossom trees, lawn, flower beds, rose arches, fountain, hanging vines, petals on the marble,
# butterflies, drifting leaves, doves, shafts of light; marble isles with waterfalls and lit cloud banks outside. Meshes SM_Hv_* (setup_heaven.py).
# Level L_Ch4_NeonAbattoir, tag "Ch4_heaven" + "OceanHigh". builtins.hv_zone = "garden" | "halls" | "throne" | "outside" | "palace" | "tower" (default: all). Safe to run again;
# run it again after build_ch4_neon_abattoir.py "high". Afterwards: save and rebuild the navigation.
import builtins, math, unreal
_D = {}; exec(compile(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Env/ch4_lib.py", encoding="utf-8").read(), "ch4_lib.py", "exec"), _D); globals().update(_D)
HV = O + "Heaven/SM_Hv_"; Z, T = SKY, SKY + 900
ZONES = [builtins.hv_zone] if getattr(builtins, "hv_zone", "") else ["garden", "halls", "throne", "outside", "palace", "tower"]
sin, cos, rad = math.sin, math.cos, math.radians; count = {}


def hv(n, x, y, z, yaw=0.0, s=1.0, solid=False, shadow=True, pitch=0.0, roll=0.0, cull=0, mat=None):
    a = put(HV + n, x, y, z, yaw, s, S["part"].split("_")[1].title(), solid, pitch, roll, mat=mat, nav=solid, label=n, shadow=shadow); count[n] = count.get(n, 0) + 1
    if cull: a.static_mesh_component.set_editor_property("ld_max_draw_distance", float(cull))
    return a


def shaft(x, y, z, L, w, pitch, yaw, power=0.10, color=(1.0, .78, .48)):
    """one ray from (x, y, z) along pitch / yaw"""
    a = hv("Shaft", x, y, z, yaw, (w / 100, w / 100, L / 100), shadow=False, pitch=pitch + 90); c = a.static_mesh_component
    c.set_material(0, L_(O + "Heaven/M_HvShaft") if power == .10 else L_(O + "Heaven/MI_Hv_ShaftStrong")); return a


L_ = unreal.load_asset
BEDS = ("Bed_Rose", "Bed_Lily", "Bed_Lilac")


def garden():
    # the old trees and bushes of the builder make room
    for a in eas.get_all_level_actors():
        n = a.get_actor_label()
        if n.startswith(("Z4_Tree_", "Z4_Bush_")): eas.destroy_actor(a)
        elif n.startswith("Z4_Garden_Floor") and "Glass" not in n: a.static_mesh_component.set_material(2, L_(O + "Heaven/M_HvLawn"))
    for x0, x1, y0, y1, nx, ny in ((18956, 22384, -1584, -286, 9, 3), (18956, 20324, 286, 1584, 4, 3), (21176, 22384, 286, 1584, 3, 3)):
        sx, sy = (x1 - x0) / nx, (y1 - y0) / ny
        for i in range(nx):
            for j in range(ny): hv("Grass", x0 + sx * (i + .5), y0 + sy * (j + .5), Z, 0, (sx / 400 * (-1 if i % 2 else 1), sy / 400 * (-1 if j % 2 else 1), 1), shadow=False, cull=5200)
    for i, (x, y, s) in enumerate(((19420, 930, 1.05), (19900, -980, 1.12), (21420, -900, 1.0), (21960, 1000, 1.1), (19230, -1130, .92), (22080, -1240, .95), (19900, 1300, .9), (20150, -1420, .8), (21500, 1330, .85), (21150, -1400, .85))):
        hv("Tree_" + ("Pink", "White", "Lilac")[i % 3], x, y, Z + 24, rnd.uniform(0, 360), s, cull=0)
        a = put("/Engine/BasicShapes/Cylinder", x, y, Z + 120, 0, (.42 * s, .42 * s, 2.4), "Garden", True, nav=True, label="Trunk", shadow=False); a.set_actor_hidden_in_game(True); a.static_mesh_component.set_editor_property("visible", False)
        hv("Petals", x, y, Z + 46, rnd.uniform(0, 360), 1.2, shadow=False, cull=4500)
    # beds along the lane, open where something is to be picked up
    keep = ((21700, -430, 230), (21300, 430, 230)); k = 0
    for side in (-1, 1):
        for x in range(19130, 22300, 330):
            if side > 0 and 20250 < x < 21260 or any(abs(x - a) < c and side * b > 0 for a, b, c in keep): continue
            hv(BEDS[k % 3], x, side * 352, Z + 30, rnd.choice((0, 180)), (1.0, .85, 1.0), cull=6500); k += 1
    for x, y in ((19350, 620), (19750, 1000), (21900, 640), (22100, 1330), (19500, -700), (20200, -820), (21450, -640), (22000, -820), (19700, -1350), (21700, -1300), (21400, 1050)): hv(BEDS[k % 3], x, y, Z + 30, rnd.uniform(0, 360), rnd.uniform(.8, 1.15), cull=6500); k += 1
    for x in (19480, 20060, 21400, 21980): hv("RoseArch", x, 0, Z)
    put("/Engine/BasicShapes/Cylinder", 20760, -870, Z + 22, 0, (6.6, 6.6, .5), "Garden", True, mat="MI_Ocean_Marble", label="FountainPlate"); hv("Fountain", 20760, -870, Z + 46, 0, 1.0, True)
    for a in range(0, 360, 60): hv("Urn", 20760 + 400 * cos(rad(a + 30)), -870 + 400 * sin(rad(a + 30)), Z + 32, a, .8, True)
    for x, y in ((19020, 330), (19020, -330), (22330, 330), (22330, -330)): hv("Topiary", x, y, Z + 20, 0, 1.0, True)
    for x, y in ((20400, 1440), (21100, 1440), (20400, 300), (21100, 300)): hv("Urn", x, y, Z, 0, 1.0, True)
    # vines from the gold beams: (y, z) of the long beams, 620 / 950 / 1270 / 1450
    for i, x in enumerate(range(19200, 22300, 430)):
        for y, z in ((-1376, 945), (1376, 945), (-880, 1265), (880, 1265), (0, 1445)):
            if rnd.random() < .72: hv("Vines_" + "AB"[(i + (y > 0)) % 2], x + rnd.uniform(-120, 120), y, Z + z, 0, (1.15, 1, rnd.uniform(.8, 1.25) if y else .8), cull=0)
    for x in (19700, 20700, 21700): hv("Leaves", x, 0, Z + 360, 0, 1.0, shadow=False)
    for x, y in ((19450, 520), (20750, -600), (20750, 800), (21900, -500), (21500, 700)): hv("Butterflies", x, y, Z + 170, 0, 1.0, shadow=False)
    for x in range(19150, 22300, 520): hv("Petals", x, rnd.uniform(-90, 90), Z + 1, rnd.uniform(0, 360), 1.0, shadow=False, cull=4500)
    sound("Ch4/SFX_Garden_Birds_Loop", 19800, 0, Z + 500, "Birds_A", .50, 1200, 2200); sound("Ch4/SFX_Garden_Birds_Loop", 21700, 700, Z + 500, "Birds_B", .40, 700, 2000); sound("Ch4/SFX_Fountain_Loop", 20760, -870, Z + 180, "Fountain", .75, 260, 1700)
    for i, (x, y) in enumerate(((19400, 900), (19950, 1150), (20600, 1000), (21300, 1100), (21900, 900), (19700, 500), (21000, 520), (22100, 480))): shaft(x, y, Z + 1180, 1650, rnd.uniform(210, 330), -46, 212 + rnd.uniform(-5, 5))


def halls():
    for x in (23900, 25300, 26100): hv("Petals", x, rnd.uniform(-200, 200), Z + 1, rnd.uniform(0, 360), 1.0, shadow=False, cull=4500)
    for x in (22900, 24500, 25300, 26900):
        for y in (-1040, 1040): hv("Urn", x, y, Z, 0, 1.15, True)
    for x in (23700, 26100):
        for y in (-1050, 1050): hv("Topiary", x, y, Z, 0, 1.0, True)
    for x in (23600, 25400): hv("Leaves", x, 0, Z + 340, 0, 1.0, shadow=False)
    hv("Butterflies", 24300, 500, Z + 200, 0, 1.0, shadow=False)
    # rotunda: the oculus drops one tall shaft, vines round its ring, urns on the wall
    shaft(29800, 0, Z + 2050, 2050, 620, -90, 0, .2); shaft(29800, 0, Z + 2050, 2050, 560, -90, 72, .2); hv("Leaves", 29800, 0, Z + 420, 0, (1.1, 1.1, 1.5), shadow=False); hv("Petals", 29800, 0, Z + 1, 0, 1.6, shadow=False, cull=5000); hv("Petals", 29800, 0, Z + 1, 95, 1.4, shadow=False, cull=5000)
    for a in range(0, 360, 45):
        if a in (0, 180): continue
        for d in (-11, 11): hv("Urn", 29800 + 1830 * cos(rad(a + d)), 1830 * sin(rad(a + d)), Z, a, 1.2, True)


def throne():
    for x in range(34600, 37000, 800): hv("Petals", x, rnd.uniform(-300, 300), T + 1, rnd.uniform(0, 360), 1.2, shadow=False, cull=5000)
    for x in (35200, 37000): hv("Leaves", x, 0, T + 420, 0, (1.3, 1.6, 1.4), shadow=False)
    for x in (40000, 41200, 42600):
        for y in (-1840, 1840): hv("Topiary" if x == 41200 else "Urn", x, y, T, 0, 1.3, True)
    hv("Leaves", 41500, 0, T + 330, 0, 1.4, shadow=False); hv("Petals", 41000, 300, T + 1, 40, 1.5, shadow=False, cull=5000)


def outside():
    # isles: near the garden windows, ahead of the terrace, and small ones to the horizon
    for n, x, y, z, s in (("A", 20500, 11500, -1900, 1.15), ("B", 24800, 8200, -1500, .9), ("B", 19200, -9000, -1700, 1.1), ("A", 25500, -14500, -2100, 1.4), ("A", 54500, 5200, -1300, 1.5), ("B", 50500, -5200, -1200, 1.1), ("B", 60500, -1500, -900, 1.6), ("A", 13000, 21000, -2600, 1.8), ("B", 36500, 12500, -1200, 1.2), ("A", 38000, -15500, -1700, 1.3), ("B", 9500, -14500, -2200, 1.4), ("A", 7000, 9500, -2300, 1.0)):
        z = -1300 + (z + 1300) * .5 + (900 if n == "A" else 650) * s; hv("Isle_" + n, x, y, Z + z, rnd.uniform(0, 360), s, shadow=False)
        for k in range(3): a = k * 2.1 + x; q = (2300 if n == "A" else 1500) * s; hv("Puffs", x + q * cos(a), y + q * sin(a), Z - 1250, 0, (1, 1, 1), shadow=False)
    for x, y, z in ((20500, 4200, -900), (20500, -4300, -900), (25500, 4300, -900), (25500, -4500, -900), (16500, 4000, -900), (16500, -4000, -900), (45800, 0, -700), (44500, 3800, -600), (44500, -3800, -600), (33000, 6000, -800), (33000, -6000, -800)): hv("Puffs", x, y, Z + z, 0, 1.0, shadow=False)
    for x, y, z in ((21500, 5200, 1000), (22500, -6200, 1300), (47500, 1500, 1700)): hv("Doves", x, y, Z + z, 0, 1.0, shadow=False)


def palace():
    for n in ("Front", "LiftCage", "Base"): hv(n, 0, 0, Z, shadow=n != "Base")
    for s in (-1, 1):
        for y in (650, 1010, 1370): light(18700, s * y, Z + 420, WARM, 14, 900, "Front", .6, spec=.3)
        light(18930, s * 2080, Z + 1860, WARM, 90, 1500, "FrontTower", .8)
        for y in (640, 1010, 1370): hv("Urn", 18620, s * y, Z, 0, 1.2)
        for x, y in ((18700, 1750), (18700, 430)): hv("Topiary", x, s * y, Z, 0, 1.1)
        for y in (560, 1100, 1640): hv("Vines_" + ("A" if y != 1100 else "B"), 18552, s * y, Z - 4, 90, (1.1, 1, 1.5))
    for x, y in ((17300, -900), (17300, 900), (16300, 0)): hv("Puffs", x, y, Z - 1150, 0, 1.0, shadow=False)
    hv("Leaves", 18000, 0, Z + 300, 0, 1.2, shadow=False)


def tower():
    # the storm side: the tower in its new dress; the plain one stays hidden for its collision
    old = find("Tower") or next(a for a in eas.get_all_level_actors() if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name() == "SM_Ocean_Tower")
    old.static_mesh_component.set_editor_property("visible", False); hv("Tower", 0, 0, 0)
    for z, r in ((3620, 900), (7420, 820)):
        for s in (-1, 1): light(18940, s * r, z + 60, PURPLE, 60, 1400, "Ledge", .8)


W = None
for z_ in ZONES:
    begin("heaven_" + z_, "Low" if z_ == "tower" else "High"); zone("Heaven", "Hv"); {"garden": garden, "halls": halls, "throne": throne, "outside": outside, "palace": palace, "tower": tower}[z_]()
# what stands on a spawn, checkpoint, pickup or terminal?
CL = tuple(getattr(unreal, n) for n in ("AegisArenaSpawnPoint", "AegisCheckpoint", "AegisEnemyBase", "AegisHackTerminal", "AegisStash", "AegisSupplySpot", "AegisWeaponPickup", "AegisWorkbench") if hasattr(unreal, n)); A = eas.get_all_level_actors(); G = [a for a in A if isinstance(a, CL)]
for a in A:
    t = [str(q) for q in a.tags]
    if any(q.startswith("Ch4_heaven") for q in t) and isinstance(a, unreal.StaticMeshActor) and "NoCollision" not in str(a.static_mesh_component.get_collision_profile_name()):
        o, e = a.get_actor_bounds(False)
        for g in G:
            p = g.get_actor_location()
            if abs(p.x - o.x) < e.x + 60 and abs(p.y - o.y) < e.y + 60 and abs(p.z - o.z) < e.z + 150: print("NEAR", a.get_actor_label(), g.get_actor_label())
print("HEAVEN", ZONES, count)
