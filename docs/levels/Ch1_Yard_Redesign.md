# B · Entrance Yard: combat-arena redesign (proposal, 20.12.2026)

Status: **built 20.12.2026** with `Tools/Content/build_ch1_yard_arena.py` (outliner folder `B_Yard/Arena`, labels `B4_Arena_*`, 39 actors). Sections 1-8 are the plan as approved; "As built" at the end lists where the build differs from it.

![Yard today, top-down (x up, y right)](ch1_yard_topdown_before.png)

## 1. What is wrong today (from the top-down above)
| # | Problem | Where |
|---|---|---|
| 1 | One flat 63 x 60 m floor at z 0; the only height is the crane walkway (z 600) on the east side, reachable only by ladder. In a Storm fight there is nothing to climb, so you fight in circles at one height. | whole yard |
| 2 | Cover is 6 loose containers in the middle, no pattern: no lane, no loop, no "safe corner". | centre |
| 3 | The exit (gate, x -3525) is lit, but so is everything else: 9 lamps of equal brightness. | lights |
| 4 | The west and south walls are blank 6 m walls; no reason to look there. | walls |

## 2. Goal (Doom-style arena rules)
- **3 height layers** joined in a **loop**: you can always keep moving, never get stuck in a dead end.
  - Ground z 0
  - Container terraces z 300 (west and south)
  - Crane walkway z 600 (east, already exists)
- **Every height has a reward:** armour/health on the high spots, ammo on the ground. Going up costs exposure and pays loot.
- **One landmark in the middle** that you can see from everywhere: the tanker (already in LDD v2) under a container hanging from the crane, lit red.
- **The exit is the warmest, brightest thing** (the amber beacon from the world pass is already above the gate); the other yard lamps drop 30 %.

## 3. Layout (top-down, 1 char ≈ 2.5 m; x up = north towards the gate)
```
                        GATE (exit, amber beacon)
   +--------------------[====]---------------------+
   |  W-ter. 300 ======\           /== walkway 600 |  E: existing crane
   |  (containers x2)   \  ramp   /   (fuse box)   |     walkway + ladder
   |                     \       /                 |     + NEW stair at S end
   |  ramp ^         [ TANKER + hanging box ]      |
   |  to 300          (red light, landmark)        |
   |                                               |
   |   low cover (100)    low cover     low cover  |
   |                                               |
   |  S-terrace 300 ==========  bridge 300 ======> |  bridge joins S terrace
   |  (containers x2, armour on top)               |  to the walkway stair
   +--[dock ramp: player enters here]--------------+
```
Loop: ground -> W ramp -> W terrace -> S terrace -> bridge -> walkway stair -> walkway 600 -> drop to ground near the gate -> ground.

## 4. Pieces (about 40 actors, existing kit only)
| Piece | Mesh | Count | Size |
|---|---|---|---|
| Terraces | SM_Port_Container40 stacks (2 high) + SM_Port_Platform_400 deck | 8 stacks, 6 decks | top z 300 (≤ MaxLedge - 25 via ramps, not jumps) |
| Ramps | SM_Port_Ramp_600 | 2 | 300 cm rise over 600: 26.5°, under MaxRamp - 5° (check against the metrics table) |
| Bridge | SM_Port_Walkway_400 | 4 | 4 m wide, railing on one side only (jump-down side open) |
| Walkway stair | SM_Port_Ramp_600 + Platform_400 | 1 + 1 | z 300 -> 600 |
| Low cover | concrete_road_barrier_02, Barrel | 6 | 100 cm high (vaultable) |
| Landmark | SM_Port_Container40 hung on cables, red PointLight | 1 | over the tanker, z 900 |
| Pickups | existing armour / health / ammo actors | 2 / 2 / 3 | armour on the S terrace, health on the walkway |

## 5. What changes in gameplay data
- Storm arena spawn points (B1_Yard_Storm_Director): +2 on the W terrace so enemies come down ramps, not only through the gate; all spawns stay in the player's view before they can shoot (LDD audit #4).
- Glass Cannon raised spots move to the terrace ends (now they stand on the ground).
- NavMesh rebuild; check that the terraces and the bridge have nav (enemies must follow you up).
- Bot route (Tools/Tests/test_ch1play.py ROUTE) unchanged: the ground path from the dock to the gate stays open.

## 6. Risks
- Terraces must not block the stealth route (tunnel along the north wall) or the fuse boxes (-6600,-1280) and (-6000,-2080).
- More height = more places for enemies to get stuck: run the ch1play bot plus a NavMesh check after the build.
- Drop height from the walkway (600) must not hurt: check that the fall-damage threshold is above 6 m.

## 7. Test after building
ch1 + ch1play suites green; one manual Storm fight on each layer; top-down screenshot after building; a screenshot from the dock ramp showing the gate as the brightest spot.

## 8. If the Yard works
Same recipe, next: C2 Plaza (the arena is already a ring; it gets a crane drop + a 2nd layer), then E1 Drydock. Its pit was filled in on 20.12.2026 (PROGRESS 14): it is now a flat container yard with two 2-step towers, so it needs a 2nd layer.

## As built (20.12.2026)
![Yard after, top-down (x up, y right)](ch1_yard_topdown_after.png)
![From the dock (player entry)](ch1_yard_from_dock_after.png)

The real yard was not the drawing in section 3: the crane walkway is on the **north** side at **z 500** (not 600), the player enters on the **west** loading dock (z 250), and the stack `B1_Yard_Container_247/248` (top 500) stands in the middle. So the layers are ground 0 / **250** / **500**.

| Part | Where (x, y) | Height |
|---|---|---|
| West strip (from the loading dock down the west wall) | -9780..-9000, -5950..-4400 | 250 |
| South terrace (loading bay in front of the south shutter) | -9400..-5400, -6700..-5950 | 250 |
| Connector: old ramp 244 + cover 243 now lead onto the terrace | -7150..-6850, -5950..-5525 | 250 |
| Ramp ground -> terrace (east end) | -5400..-4800, -6700..-6300 | 0 -> 250 |
| Ramp terrace -> stack (on 2 pillars, open below) + landing | -5800..-5400, -5950..-5100 | 250 -> 500 |
| Bridge stack -> crane walkway, rail on the east side only, 2 pillars | -6100..-5700, -4900..-2100 | 500 |
| Gantry over the tanker, red container hanging at 950-1200, red light | x -4600, y -4400..-2450 | 1400 |
| Low cover: 6 pairs of concrete road barriers (111 cm) | off the dock -> gate line | 0 |

Loop: ground -> ramp 244 -> connector -> south terrace -> ramp -> stack -> bridge -> crane walkway -> drop or walkway step -> ground; or terrace -> east ramp -> ground.

Differences from the plan:
- **No new pickups or stash.** Pickups only drop at runtime (they cannot be placed), and the stash budget is fixed by the GDD and checked by `test_ch1` (Nano 4 / Bio 3). The reward for the high ground stays the Nano stash in the crane cabin.
- **No spawns on the west terrace.** LDD v2 says the arena never spawns from the west (the player's entry). Instead `B1_Yard_Storm_Spawn_02` moved up onto the south terrace (z 60 -> 310): those enemies come down the ramps.
- The yard patrol `B1_Yard_Yard_Patrol` crossed the terrace footprint at y -6300. Its south leg now runs on the terrace top (z 300). It was (-7800,-6300) / (-4600,-6300) and is now (-7500,-6300,300) / (-5800,-6300,300).
- The 4 yard lamps `B1_Yard_Main_YardLamp_*` went from intensity 120 to 85; the gate light stays at 120.
- The fall from 5 m does no damage (a fall only triggers the shockwave), so the bridge has no rail on the west side.
