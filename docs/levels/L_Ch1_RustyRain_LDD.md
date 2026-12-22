# Level: L_Ch1_RustyRain · "Paslı Yağmur" (GDD §7.1) · Level Design Document v2

Written 10.12.2026 with the `level-designer` skill. Status: **grey box v2 built 10.12.2026** (`Tools/Env/build_ch1_rusty_rain.py`). Art pass by Nebil, story lines and the Breacher pickup after Malik added 17.12 (`place_ch1_story.py`). On 17.12.2026 the suites pass: `ch1` 34/34, `ch1story` 7/7, and the play-test bot `ch1play` (5/5) plays the whole chapter from the bridge to the helipad with real input. After: `ch1_after_topdown.png`, `ch1_after_bridge_view.png`.
Sizes follow the measured metrics (CLAUDE.md: jump ~87 cm, double jump ~216 cm, mantle 260 cm above the feet, dash 750 cm, run 950 cm/s; walls the player must climb ≤ 400, must not climb ≥ 520).

---

## 1. Audit of the current grey box (v1)

Top-down "before": `docs/levels/ch1_before_topdown.png`.

| # | Finding | Rule broken | Evidence |
|---|---|---|---|
| 1 | The chapter is one straight 256 m x 84 m rectangle on one flat plane (z 0); every zone is the next slice along +X. No turns, no height change between zones except the pit. | Shape language, pacing | Builder: floor tiles x -13000..11000, y -4000..4000 |
| 2 | Run start -> pier without fights is ~40 s. GDD target 18 min; the space gives no exploration or tension between fights. | Pacing chart vs playtime | 256 m / 950 cm/s ≈ 27 s + jumps |
| 3 | No thresholds between zones: the maze arena starts 11 m after the yard gate, the customs arena 7 m after its door, the boss arena at the first pier tile. No release spaces. | Tension -> release rhythm | StartVolumes at x 100, 5700, 11300 |
| 4 | Yard arena spawns at (-4600,-3300) and (-2000,-3500): behind and beside a player who comes from the west, unseen before they shoot. | "Never place an enemy where the player cannot see it before it can damage them" | `yard_arena` spawn points |
| 5 | No designed fallback position in any arena. | Encounter standard | Encounter list missing |
| 6 | Maze is a regular 3 x 6 grid with heights `(ci+ri)%3+1`; one straight 20 m aisle runs from the gate to the exit door, so it is neither a labyrinth nor readable by landmarks. The crane is a pillar stand-in. | Shape language, landmarks | `rows`, `stack(cx, ry, (ci+ri)%3+1)` |
| 7 | The customs east door opens directly onto the 6 m dry dock pit edge (x 7000): the player falls in by accident. | Critical path legibility / no surprise drops | Warehouse wall x 7000, pit x 7000..9000 |
| 8 | The office (the chapter's key story beat, "Geç kaldık") is a box off to the side at y 3000 with no lead-in; the helipad (level end) lies *behind* the pier, so the player walks back. | One moment to remember; flow | Office x 9600..10400; helipad x 10400, pier x 11200+ |
| 9 | Optional stashes use the same warm light as the critical path; nothing says "reward here" from the choice point. | Optional areas marked by distinct light | `stash()` places no light |
| 10 | Little environmental story: no cartel presence (camps, cargo, vehicles), nothing says why the port is abandoned or that a prisoner was moved. | No empty filler spaces | Props: containers, 7 barrels, office props only |

Kept from v1 (worked in tests): the tutorial beats and their measured sizes, Shadow/Storm split in the yard, fuse boxes, light volumes, stash budget, alarm zones, arena data assets, patrols, ledge drop.

---

## 2. Intent

**Player fantasy:** a lone operator dropping into a rain-soaked cartel port at night and taking it apart, quietly or loudly, then arriving one minute too late.
**Pacing arc:** curiosity on the bridge -> learning in the descent -> first real choice (yard) -> escalation in the maze -> a breath in customs -> the dock: control from above -> **the empty cell (emotional drop)** -> urgent sprint -> boss climax -> quiet resolution on the helipad.
**New mechanics taught spatially:** full movement set (descent), stealth + fuse boxes (yard), Support enemy (maze), Chrono-Reflex (customs), loot loop (stashes + Breacher).
**Narrative beat:** the rescue fails; the player must infer from the room that Kerem was not held like a prisoner (L1/L2), without any UI emphasis.
**The one moment to remember:** kicking open the cell door and the camera finding two cups on the table, one still steaming.

---

## 3. Layout specification

**Shape language:** linear chapter with a **reverse-S path** (west -> south-east -> north-east) so the goal is always visible across the port but the path to it is not straight. Each zone has its own district identity (Lynch): yard = open lot, maze = streets + plaza, customs = interior, dock = pit, pier = waterfront.
**Estimated playtime:** 16-20 min (GDD 18).
**Critical path length:** ~520 m (v1: 256 m).
**Global landmarks (visible from the bridge and most of the level):**
- L1 the giant **crane** in the maze plaza (red beacon lights, 30 m tall) - "the middle".
- L2 the **escape boat** at the pier end (orange deck lights) - "the goal".
- L3 the **fuel tanker** at the yard gate (warning stripes + red light) - "the first choice".

**Footprint:** ~360 m x 160 m. Sea on the east and north-east.

### Flow diagram
```
[A1 Bridge 12 m, start] -> [A2 Descent: drop / slide / double jump / dash / first takedown]
        |
[B Entrance Yard] --(Storm: tanker gate)--------------------\
        \--(Shadow: flooded tunnel -> crane walkways -> fuses)--> [T1 Gate passage: release, checkpoint]
                                                                         |
                                              [C1 Maze streets] -> [C2 Crane plaza ARENA] -(optional: crane cabin, Nano)
                                                                         |
                                                           [T2 Loading ramp down: release, checkpoint]
                                                                         |
                                     [D1 Customs hall: quiet, intel #1, stashes] -> [D2 Glass office: Chrono arena]
                                                                         |
                                                [T3 Mezzanine catwalk: OVERLOOK of the dry dock, checkpoint]
                                                                         |
                          [E1 Dry dock: Shadow (scaffold) / Storm (drop in)] -> [E2 Office corridor] -> [E3 CELL: "Geç kaldık"]
                                                                         |
                                                     [T4 Burning quay sprint: urgency, checkpoint]
                                                                         |
                                                     [F1 Escape pier: BOSS Malik] -> [F2 Helipad at the pier end: Emre, END]
```

### Optional areas
| Area | Reward | How it is marked |
|---|---|---|
| Yard tunnel end locker | Bio stash | Blue light + green "reward" lamp inside the locker |
| Crane cabin (yard) | Nano stash | Visible from the yard: lit cabin window, ladder silhouette |
| Maze crane cabin (top, 22 m) | Nano stash + drop-the-container shortcut | Red beacon, ladder lit blue |
| Customs side office | Nano stash + intel #1 | Desk lamp through an open door, off the main hall |
| Customs storage shelf | Bio stash | Green lamp on the shelf |
| Dry dock hull | Nano stash | Lamp inside the hull opening, seen from the overlook |
| Office block side room | Bio stash | Green lamp, door ajar |

Reward lamp colour **green** (new, only for optional rewards) so it never competes with warm critical-path light or blue Shadow light.

---

## 4. Zones (blockout specs)

### A1 · Railway bridge (start) · 0:00-1:30
- **Dimensions:** 40 m x 8 m deck at 12 m, broken end facing south-east.
- **Function:** story + orientation. Playable briefing (Vural on the radio while walking).
- **Lighting:** cold moonlight; the view frames L1 crane (centre), L3 tanker (left-centre, red), L2 boat (far right, orange) and the blue tunnel lamp. Lightning reveals the whole port every 20-40 s.
- **Exit:** the broken end of the bridge, lit by a warm lamp on the landing below; visible on spawn.
- **Story beat:** derailed freight cars on the bridge, a cartel sniper nest (empty, cigarette butts) at the broken end.

### A2 · Descent (tutorial) · 1:30-3:00
Same beats and measured sizes as v1, but the lane **turns 90° south** after the landing so the yard opens up as a reveal:
1. 12 m drop -> shock wave (landing pad of crushed containers).
2. Pipe racks, 130 cm gap -> slide.
3. 400 cm concrete block -> double jump (500 is out of reach by design).
4. 600 cm gap at 400 cm -> jump + dash; climb-out step in the gap.
5. 2 guards facing away under a flickering lamp -> first takedown.
- **Fallback:** none needed (no fight). **Checkpoint** after the takedown (placeholder until M1 row 10).

### B · Entrance Yard · 3:00-6:00
- **Dimensions:** 55 m x 60 m open lot, entered from the west at the top of a 2.5 m loading ramp (prospect position: the player sees the whole yard first).
- **Storm:** tanker in front of the main gate (east wall), stripes + leaking fuel decal + red light; 3 explosive barrels, 2 ramps. Arena: 2 waves, ~12 (2 Glass Cannons on raised spots). **Arena spawns only from the east gate and over the north/south walls on visible ladders**, never from the west.
- **Shadow:** flooded tunnel along the north wall (entrance blue, 25 m from the start ramp, visible from it), then crane walkways (Glass Cannon lookout patrols them), 2 fuse boxes, each darkens half the yard.
- **Fallback position:** the west loading ramp top (elevated, back against the descent wall, 2 low covers).
- **Tactical options:** (1) tanker opener, (2) flank along the walkway level, (3) lights out then pick them off in the dark.
- **Story beat:** cartel camp by the gate: tarp shelter, burning barrel, card table, a van with open doors full of crates.
- **Exit:** the main gate (warm, double-height) leads into T1; the tunnel exit joins T1 from the north side.

### T1 · Gate passage (release) · ~20 m
Narrow 6 m covered passage, rain noise drops, an ammo crate, **checkpoint**. The crane (L1) is framed at the passage end.

### C · Container Maze · 6:00-10:00
- **Dimensions:** 80 m x 80 m. Three **streets** (west, north, south) lead into a central **crane plaza** (24 m x 24 m). Streets bend (no straight line of sight from T1 to the exit).
- **Stacks:** 1-3 high, varied by purpose: low cover (1) along streets, walls (3) between streets, **high ground** (2-3 with stair steps) around the plaza for Gözcüler and for the player.
- **Arena trigger:** when the player enters the plaza (not at the maze entry): the street gives ~15 m of read time with a view into the plaza through a gap.
- **Support intro:** the first Technician tethers 3 Fedai *in view* on the plaza floor under the crane light.
- **Crane setpiece (placeholder until M2):** ladder up the crane leg to the cabin at 22 m; hanging container above the plaza; Shadow players cross the plaza through the crane arm.
- **Fallback position:** the west street mouth (narrow, 2 m wide, covered from the plaza Gözcüler).
- **Tactical options:** (1) take the high ground ring, (2) kill the Technician first from a side street, (3) crane drop (later).
- **Story beat:** an opened container with drug crates spilling out, a forklift mid-load: the cartel was shipping tonight.
- **Exit:** a lit loading ramp in the south-east corner of the plaza, visible from the plaza centre within 3 s.

### T2 · Loading ramp down (release) · ~20 m
Covered ramp down 3 m into customs. Rain becomes the drumming on a metal roof. **Checkpoint**.

### D · Customs warehouse · 10:00-11:30
- **D1 Hall (quiet):** 30 m x 20 m interior, high shelves, one cold work lamp; side office with intel #1 (innocent voice message) and a Nano stash; Bio stash on a shelf. No enemies: the breather.
- **D2 Glass office (Chrono teaching):** at the far end a glass booth; 4 smugglers behind it see the player (scripted full bar, one pop-up line "Q - Chrono-Reflex", glass breaks, time slows).
- **Fallback:** the shelf aisle the player came from.
- **Exit:** a stair to the mezzanine on the east wall, warm lamp at the top.

### T3 · Mezzanine catwalk overlook · ~40 m
- 8 m high catwalk along the dry dock's west edge. **Prospect-refuge:** the player sees all dock guards and both patrols, the lit office block on the far side, and the boat (L2) beyond. **Checkpoint**.
- Shadow choice: scaffold ladder down into the dock's dark side. Storm choice: drop onto the hull deck (shock wave).

### E1 · Dry dock no. 4 · 11:30-12:45
- Pit 40 m x 25 m, 6 m deep, half-built hull in the middle (a walkway through it), scaffolds along the walls, steps out on two sides.
- Guards: 2 quay patrols, 1 pit patrol, 2 Gözcüler (hull, crane) - short alarm arena if spotted.
- **Fallback:** the hull interior (one entrance each side).

### E2-E3 · Office block and cell · 12:45-13:30
- A narrow corridor (2 m), a single flickering lamp, the cell door at the end lit from inside (light leaks under the door).
- Door kick (F, placeholder), the room: two chairs facing, coffee steaming + half-drunk tea, no restraints, drag marks + single footprints, the clean rectangle in the shelf dust. **No UI highlight.** Bio stash in the side room.
- Leaving: the back door is already open to the quay, alarm sirens start, the boat lights flare: T4.

### T4 · Burning quay sprint · ~40 m
Fuel fire on the water along the quay, sparks, a short straight run east with barrels to dodge. Urgency through motion, no enemies. **Checkpoint** at the pier gate.

### F1 · Escape pier (boss) · 13:30-16:30
- **Dimensions:** 45 m x 30 m deck, 3 tiers: front deck (wood), middle crates, toppled containers at the back (Malik's phase-2 high ground), fuel drums along the edges, the boat moored at the end.
- **Fallback:** the pier gatehouse at the entry (2 walls, low window).
- **Tactical options:** dash out of the hook line, use the drums against the Fedai, shoot the hydraulic tank after a hook throw.
- Stand-in until Malik exists: Elite + 4 waves (as v1).

### F2 · Helipad (end) · 16:30-18:00
At the **far end** of the pier past the boat (v1 had it behind the player). Interrogation spot against a container wall next to it; helicopter lands with Emre in it; walking up to it starts the ride cutscene (`AAegisHelipadScene`, 22.12.2026); level end.

---

## 5. Encounter list

| ID | Zone | Type | Enemies | Tactical options | Fallback |
|---|---|---|---|---|---|
| E01 | A2 | Stealth takedown | 2 Fedai (idle, backs turned) | Takedown / shoot | Descent lane |
| E02 | B | Stealth or arena (2 waves) | 5 placed (2 patrols, 2 gate, 1 lookout) + ~12 arena | Tanker / walkway flank / lights out | West ramp top |
| E03 | C2 | Arena (3 waves, GDD) | 6F+T / 4F+2G+T / Elite+4F | High ring / Technician first / crane drop | West street mouth |
| E04 | D2 | Scripted Chrono arena | 4 smugglers | Chrono headshots / fall back and peek | Shelf aisle |
| E05 | E1 | Stealth or short arena | 5 placed + short arena | Scaffold sneak / hull drop / overlook snipe | Hull interior |
| E06 | F1 | Boss | Malik + max 4 Fedai | Dash hooks / drums / weak point | Pier gatehouse |

---

## 6. Pacing chart

```
Time        | Activity              | Tension | Notes
0:00-1:30   | Story / orientation   | Low     | Bridge view of all 3 landmarks, radio briefing
1:30-3:00   | Tutorial traversal    | Low-Med | Movement set, first takedown
3:00-6:00   | Stealth or combat     | Med-High| First route choice
6:00-6:30   | Release (T1)          | Low     | Checkpoint, ammo, crane framed
6:30-10:00  | Arena                 | High    | Support intro, high ground, 3 waves
10:00-11:30 | Release + teaching    | Low->Spike | Quiet hall, then Chrono spike
11:30-12:45 | Control from above    | Med     | Overlook, then stealth or short fight
12:45-13:30 | Story (cell)          | Low     | Emotional drop: "Geç kaldık"
13:30-14:00 | Urgent sprint         | Med     | Fire, sirens, motion
14:00-16:30 | Boss                  | Peak    | Malik (stand-in for now)
16:30-18:00 | Resolution            | Low     | Interrogation, helicopter, end
```

---

## 7. Readability checklist (to verify in the rebuilt grey box)

- [ ] From each zone entrance the next exit light is the brightest warm spot in view within 3 s (screenshot per entrance).
- [ ] Shadow entrances (tunnel, walkway step, scaffold ladder) are blue and visible from the route choice point.
- [ ] Every optional reward has a green lamp visible from the main path.
- [x] No arena spawn point is behind the player's entry direction or out of view (trace from the entry to each spawn).
- [x] Every arena has a fallback position within 15 m of its entry.
- [x] No accidental falls on the critical path (the customs/pit edge case is gone).
- [x] Landmarks L1/L2/L3 visible from the bridge (one screenshot).
- [ ] Walk-through start -> helipad without combat: 4-6 min; with fights: 16-20 min (hand playtest).

## 8. Build plan (after Nebil's go)

1. Rewrite `Tools/Env/build_ch1_rusty_rain.py` to the v2 coordinates (same kit, same tags, same arena DAs; arena spawn points moved; new green reward lamp helper; checkpoint markers until M1 row 10).
2. Re-run `test_ch1.py`, adapted to the new coordinates (tutorial, patrols, ledge drop, Shadow geometry, arenas) and add checks for checklist items 4-6.
3. Screenshots: bridge view (landmarks), each zone entrance, top-down "after" next to `ch1_before_topdown.png`.
4. Hand playtest by Nebil for timing and confusion moments; iterate.
