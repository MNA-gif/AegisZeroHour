# GDD §19.5 Nobody leaves the map (Karahan 22.12.2026) · invisible walls round everything a player is meant to reach.
#  - The area is not drawn by hand: every navmesh cell + every gameplay actor (pickups, triggers, spawn points, ...) is
#    marked on a 1 m grid, jump gaps are closed, holes are filled, everything not connected to a gameplay actor is dropped,
#    and AAegisPawnBlocker boxes follow the border of what is left. Bullets and sight pass.
#  - Run it again after every layout change: it replaces its own actors (tag "MapEdge"). PIE stopped, chapter level open,
#    navigation built. Prints a map of the area; picture-free check: suite "edges".
import unreal

TAG, CELL = "MapEdge", 100.0
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
V = unreal.Vector
# Per level: how far the walls stand from the reachable ground (cells), widest jump that is closed (cells), wall z range,
# extra boxes (x0, y0, x1, y1) that belong to the map and boxes that never do.
SETUP = {
    "L_Ch1_RustyRain": dict(margin=0, gap=5, z=(-1500, 5200), floors=range(-900, 2700, 300), add=[], cut=[
        # Ground behind the zone walls: it has navmesh and hangs together with the map over the wall tops, but nothing is there.
        (-19500, -7400, -11450, 1600), (-11500, -7400, -9950, -4650), (-9400, -650, -1700, 1650), (-9050, 1350, 6600, 6600)]),
    "L_Ch2_WhiteSilence": dict(margin=2, gap=5, z=(-3800, 4200), floors=range(-3000, 1500, 300), cut=[],
                               # Turbine gallery: its jump gaps are wider than the gap that is closed (walls stood in the jumps once).
                               add=[(18200, -2100, 23800, 2100)]),
    # The boat of the last scene lies 2.5 km away and is no place to walk.
    "L_Ch3_CrimsonTemple": dict(margin=1, gap=5, z=(-2600, 5400), floors=range(-900, 2100, 300), add=[], far=-50000,
                                # Inside the cliff beside the temple front (the bot and a priest got in there once, 22.12.2026).
                                cut=[(15850, -7000, 18250, -1550), (15850, 1550, 18250, 7000)]),
    # Two floors of the same tower 120 m apart: the walls go through both, the two halves do not lie over each other.
    "L_Ch4_NeonAbattoir": dict(margin=1, gap=5, z=(-2200, 15500), floors=list(range(-1400, 700, 300)) + list(range(11900, 13300, 300)), cut=[], add=[]),
}
CLASSES = ("AegisPickup", "AegisWeaponPickup", "AegisStash", "AegisWorkbench", "AegisCheckpoint", "AegisHackTerminal", "AegisFuseBox", "AegisStoryTrigger",
           "AegisArenaSpawnPoint", "AegisEnemyBase", "AegisPerchPoint", "AegisObjectiveMarker", "AegisElevator", "AegisChapterExit", "PlayerStart")


def nav_cells(grid, x0, y0, nx, ny, pts, zs):
    """Marks the navmesh cells that hang together with a gameplay actor. The ground outside the port has navmesh too, but nothing
    stands on it: it is an island of its own and stays out. Several floors per cell (bridge over the yard)."""
    nav = unreal.NavigationSystemV1.get_navigation_system(world)
    ext = V(CELL / 2, CELL / 2, 160)
    floors = {}
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + 0.5) * CELL, y0 + (j + 0.5) * CELL
            for z in zs:
                p = nav.project_point_to_navigation(world, V(x, y, z), None, None, ext)
                if p is not None and (p.x or p.y or p.z) and abs(p.x - x) <= CELL and abs(p.y - y) <= CELL and abs(p.z - z) <= 200:
                    have = floors.setdefault((i, j), [])
                    if all(abs(p.z - h) > 80 for h in have):
                        have.append(p.z)
    seen, todo = set(), []
    for p in pts:
        a, b = int((p.x - x0) / CELL), int((p.y - y0) / CELL)
        for i in range(a - 2, a + 3):
            for j in range(b - 2, b + 3):
                for k, z in enumerate(floors.get((i, j), ())):
                    if -260 < z - p.z < 120 and (i, j, k) not in seen:
                        seen.add((i, j, k))
                        todo.append((i, j, k))
    while todo:
        i, j, k = todo.pop()
        z = floors[(i, j)][k]
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            for q, h in enumerate(floors.get((a, b), ())):
                if abs(h - z) < 75 and (a, b, q) not in seen:
                    seen.add((a, b, q))
                    todo.append((a, b, q))
    for i, j, k in seen:
        grid[i][j] = 1
    print("floors %d, reachable %d" % (sum(map(len, floors.values())), len(seen)))
    return len(seen)


def grow(g, r, value=1):
    """Dilates (value 1) or erodes (value 0) by r cells, square kernel, two passes."""
    nx, ny = len(g), len(g[0])
    for _ in range(2):
        out = [[0] * nx for _ in range(ny)]
        for i in range(nx):
            row = g[i]
            hits = [j for j in range(ny) if row[j] == value]
            line = [1 - value] * ny
            for j in hits:
                for k in range(max(0, j - r), min(ny, j + r + 1)):
                    line[k] = value
            for j in range(ny):
                out[j][i] = line[j]
        g, nx, ny = out, ny, nx
    return g


def flood(g, seeds, want):
    nx, ny = len(g), len(g[0])
    seen, todo = set(), [s for s in seeds if 0 <= s[0] < nx and 0 <= s[1] < ny and g[s[0]][s[1]] == want]
    seen.update(todo)
    while todo:
        i, j = todo.pop()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < nx and 0 <= b < ny and (a, b) not in seen and g[a][b] == want:
                seen.add((a, b))
                todo.append((a, b))
    return seen


def run(preview=False):
    name = world.get_name()
    if name not in SETUP:
        print("STOP: no setup for", name)
        return
    S = SETUP[name]
    pts = []
    for a in eas.get_all_level_actors():
        c, hit = a.get_class(), False
        for k in CLASSES:
            t = getattr(unreal, k, None)
            hit = hit or (t is not None and isinstance(a, t))
        if hit and a.get_actor_location().x > S.get("far", -1.0e9):
            pts.append(a.get_actor_location())
    x0, x1 = min(p.x for p in pts) - 4000, max(p.x for p in pts) + 4000
    y0, y1 = min(p.y for p in pts) - 4000, max(p.y for p in pts) + 4000
    x0, y0 = (x0 // CELL) * CELL, (y0 // CELL) * CELL
    nx, ny = int((x1 - x0) / CELL) + 1, int((y1 - y0) / CELL) + 1
    g = [[0] * ny for _ in range(nx)]
    n = nav_cells(g, x0, y0, nx, ny, pts, S["floors"])

    def cut():
        for a in S["cut"]:
            for i in range(nx):
                for j in range(ny):
                    if a[0] <= x0 + (i + 0.5) * CELL <= a[2] and a[1] <= y0 + (j + 0.5) * CELL <= a[3]:
                        g[i][j] = 0

    cut()
    seeds = []
    for p in pts:
        i, j = int((p.x - x0) / CELL), int((p.y - y0) / CELL)
        seeds.append((i, j))
        for a in range(-1, 2):
            for b in range(-1, 2):
                g[i + a][j + b] = 1
    for a in S["add"]:
        for i in range(nx):
            for j in range(ny):
                if a[0] <= x0 + (i + 0.5) * CELL <= a[2] and a[1] <= y0 + (j + 0.5) * CELL <= a[3]:
                    g[i][j] = 1
    g = grow(grow(g, S["gap"]), S["gap"], 0)                 # close jump gaps
    g = grow(g, S["margin"])
    cut()                                                    # closing the gaps may have reached into them
    keep = flood(g, seeds, 1)
    g = [[1 if (i, j) in keep else 0 for j in range(ny)] for i in range(nx)]
    outside = flood(g, [(0, 0)], 0)
    g = [[0 if (i, j) in outside else 1 for j in range(ny)] for i in range(nx)]   # fill the holes
    # Border edges -> long straight boxes.
    walls = []
    for i in range(nx + 1):                                   # faces with normal X
        j = 0
        while j < ny:
            f = lambda jj: (g[i][jj] if i < nx else 0) - (g[i - 1][jj] if i > 0 else 0)
            d = f(j)
            if d == 0:
                j += 1
                continue
            k = j
            while k < ny and f(k) == d:
                k += 1
            walls.append(("X", x0 + i * CELL - d * 20.0, y0 + j * CELL, y0 + k * CELL))
            j = k
    for j in range(ny + 1):
        i = 0
        while i < nx:
            f = lambda ii: (g[ii][j] if j < ny else 0) - (g[ii][j - 1] if j > 0 else 0)
            d = f(i)
            if d == 0:
                i += 1
                continue
            k = i
            while k < nx and f(k) == d:
                k += 1
            walls.append(("Y", y0 + j * CELL - d * 20.0, x0 + i * CELL, x0 + k * CELL))
            i = k
    area = sum(map(sum, g))
    comps = flood(g, [seeds[0]], 1)
    print("AREA %s: nav cells %d, %d m2 inside, %d pieces of wall, connected %s" % (name, n, area, len(walls), len(comps) == area))
    step = 4
    for j in range(0, ny, step * 2):
        print("%7d %s" % (y0 + j * CELL, "".join("#" if any(g[a][b] for a in range(i, min(nx, i + step)) for b in range(j, min(ny, j + step * 2))) else "." for i in range(0, nx, step))))
    if preview:
        return
    old = [a for a in eas.get_all_level_actors() if a.actor_has_tag(TAG)]
    for a in old:
        eas.destroy_actor(a)
    zc, zh = (S["z"][0] + S["z"][1]) / 2, (S["z"][1] - S["z"][0]) / 2
    for n, (ax, at, a, b) in enumerate(walls):
        loc = V(at, (a + b) / 2, zc) if ax == "X" else V((a + b) / 2, at, zc)
        w = eas.spawn_actor_from_class(unreal.AegisPawnBlocker, loc)
        half = (b - a) / 2                               # no overlap: at inner corners it would stick out as a pocket that holds the player
        w.box.set_box_extent(V(20, half, zh) if ax == "X" else V(half, 20, zh))
        w.set_actor_label("MapEdge_%03d" % n)
        w.set_folder_path("MapEdge")
        w.set_editor_property("tags", [unreal.Name(TAG)])
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    print("PLACED: %d walls (replaced %d), saved" % (len(walls), len(old)))


run(bool(getattr(__import__("builtins"), "aegis_edges_preview", False)))
