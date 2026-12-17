# Chapter 3 "Crimson Temple" · build plan (Emrecan, 17.12.2026)

This is the plan I'll follow once there's disk space for the desert assets. It uses what we built for Chapter 2 wherever it can, so most of the work is layout, art and a handful of new mechanics. GDD §7.3 is the source for everything here; the art list is in `CH2_CH3_ART_PLAN.md` §4.

## 1. Before I start (at home)

- **Disk:** at least 15 GB free on C:. The Megascans desert set and the Chapter 3 Tripo props need about 6 GB, and a build plus the derived data cache takes the rest.
- **Fab (free, add to the AegisZeroHour project):**
  - Megascans: desert rocks, sandstone cliffs, sand dunes surface, ancient sandstone ruins, broken pillars (5 to 8 packs, roughly 4 GB).
  - Paragon Khaimera (already claimed; not yet added): the burrow / emerge montages for the Sand Hunter and the Sand Claw.
- **Tripo (next free credits):** giant sand drill, sarcophagus, server tower in a temple niche, prototype weapon crate, scaffold tower.
- **Git:** pull first. Everything from Fab stays out of the repo (it's in `.gitignore`).

## 2. Layout (grey box first, `Tools/Env/build_ch3_crimson_temple.py`)

Same builder style as Chapter 2: port kit pieces, every actor tagged `Ch3`, re-runnable. The map is `L_Ch3_CrimsonTemple`, so Chapter 2's exit finds it on its own.

| Zone | GDD time | Size (approx.) | What's there |
|---|---|---|---|
| T2 Canyon camp | 0:00–1:00 | 30 × 20 m | Workbench, start kit (Kodiak), Emre's question to Vural (story trigger) |
| Canyon rim | 1:00–2:00 | path | Briefing while walking (Vural's angry line, "Hareket et.") |
| Canyon descent + outer dig | 2:00–5:30 | 160 × 80 m, 3 levels | Long sight lines (30–60 m) for the Kodiak, mortar gunners on high scaffolds, drill ramps and dunes (Storm), old dig tunnels in the canyon wall (Shadow) |
| Catacombs / sand pool | 5:30–9:00 | corridors + a 40 m round pool | Shadow: tomb corridors with shootable torches, patrol drones. Storm: the sand pool with the central drill |
| Seal hall | 9:00–10:00 | 20 × 20 m | Three sun mirrors and a light beam to the door, innocent intel, the L7 holo niche |
| Server temple | 10:00–13:30 | 40 × 40 m, 3 entrances | 3-minute defence, Sand Claw at minute 2 |
| Server logs | 13:30–14:30 | side room | Emre's "they copied his mind" lines, L6 terminal (never read out) |
| Drill pit | 14:30–17:00 | round pit, r 30 m, 3-storey scaffold | Haddad and the Drill-Colossus |
| Speedboat | 17:00–18:00 | exit | Chapter exit and the L8 visor moment (story trigger) |

Invisible walls round every open edge and a KillZ under the lowest floor, as in Chapter 2.

## 3. Mechanics: what exists and what's new

| GDD mechanic | Plan | Status |
|---|---|---|
| Story lines, intel, L6 / L7 / L8 | `AAegisStoryTrigger` (lines from GDD §7.3) | exists |
| Kodiak start kit, Vektor after the boss | `AAegisWeaponPickup` (StartKit / AfterBoss) | exists |
| Shootable torches instead of fuse boxes | `AAegisBreakableProp` + `AAegisLightVolume` (same idea as the Ch1 fuse boxes) | small addition |
| Defence: Emre pulls data for 3 min, enemy fire on the server pauses it | `AAegisHackTerminal` with 180 s, plus a new flag: pause while the server tower takes damage | small C++ change |
| Sandstorm every 90 s for 20 s, 10 m visibility | New `AAegisSandstorm`: cycles the height fog the way `AAegisFrostArena` does for Frost's phase 3, plus wind sound and a sand particle wall | new (about half a day) |
| Sinking sand: pulled toward the drill within 8 m | New `AAegisSinkingSand`: a radius around the drill that pulls the player in; double jump and slide get you out | new (about half a day) |
| Rotating drill in the sand pool | `AAegisRotatingHazard` with one long blade (or a hub-only spin) | exists |
| Techno-Priest shield dome (can't shoot in, must walk in) | New actor that blocks Visibility from outside only, or a dome flag on the Support enemy | new (needs Nebil's OK, it touches enemy code) |
| Seal hall mirrors (E to turn) | New `AAegisSunMirror` interactable + beam check | new (about half a day) |
| Haddad phase 2 burrow, scaffold collapse | Boss data has the attacks already (`setup_heavy_anims.py`); the burrow and the scaffold collapse need a boss hook | new, with Nebil |
| Sand Hunter / Sand Claw emerging from the sand | Khaimera montages (Paragon) on the Tripo skeleton | content |

## 4. Art pass (after the grey box plays)

`Tools/Env/dress_ch3_exterior.py` and `dress_ch3_interior.py`, tagged `Ch3Art`, no collision, the same way as Chapter 2. Megascans cliffs and dunes outside, sandstone ruin pieces in the catacombs, warm golden light shafts through the domes (volumetric fog), cold white server light inside the temple.

## 5. Tests

A `ch3` suite in `run_suites.py` with the same checks as `ch2`: content counts, start kit, bounds and KillZ, sandstorm cycle, sinking sand pull, defence timer (pauses when the server is hit), Haddad phases and the Vektor pickup, story lines and the chapter exit. After that, the full regression.

## 6. Order of work

1. Pull, build, add the Fab packs (needs the free disk space).
2. Grey box + KillZ + story lines + weapon pickups; play it once end to end.
3. New mechanics: sandstorm, sinking sand, defence pause, mirrors (each with its test).
4. Enemy montages (Khaimera) and Haddad's burrow phase with Nebil.
5. Art pass, screenshots, the `ch3` suite and the full regression, then push.
