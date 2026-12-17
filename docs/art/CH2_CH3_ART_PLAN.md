# AEGIS: ZERO HOUR — Chapters 2 and 3: Art, Character and Enemy Plan

**Owner:** Emrecan Garip · **Date:** 16.12.2026

On 16 December we agreed as a team to finish the game with three chapters instead of five. Chapter 1 (Rusty Rain) is already playable, so this plan is about the two that come next in the GDD: White Silence (§7.2) and Crimson Temple (§7.3). I keep the Chapter 4–5 models in the project in case we come back to them, but I am not spending time on them now.

I wrote this after playing the current build, reading the latest commits from Nebil and Kartal, and going through the GDD chapter by chapter. It covers what still has to be made, where each piece comes from, and who picks it up.

> **Status on 17.12.2026:** Chapter 2 is done. The level is built, dressed and playable end to end, the heavy enemies and Frost have their own animation sets, Emre is on screen, and the snow, visor frost, music and ambience are in. Its PIE suite `ch2` passes (36/36). The tables below are the plan as I wrote it on 16.12; the last column of §7 shows what happened to each step. Chapter 3 has its own build plan in `CH3_CRIMSON_TEMPLE_PLAN.md`.

Related: `ART_DIRECTION.md` (rules), `ART_PIPELINE.md` (how), `ASSET_LIST.md` (what exists), `ART_PRODUCTION_PLAN.md` (15.12, 5-chapter version, now replaced for Ch2–3 by this file).

---

## 1. Where the project stands (repo state 1e9863e, 16.12.2026)

| Area | State | Gap for Ch2–3 |
|---|---|---|
| Chapter 1 | Fully playable, art pass on all zones (Nebil), Tripo enemies wired, real armor plates, audio and menus (Kartal) | Reference quality bar for Ch2–3 |
| Ch2 / Ch3 enemies (8) | Tripo meshes imported, wired to `DA_Enemy_*` by `setup_tripo_enemies.py`, abilities in code (revive, burrow, dome, aura slow, mortar) | **All 8 use only 3 animation sets** (Kallari / Murdock / Belica). A 2.5 m Cryo Juggernaut moves like a light assassin; Sand Claw has no burrow animation |
| Bosses Frost, Haddad | Meshes + boss logic (`UAegisBossData`), plates fitted | Frost and the **Drill-Colossus (a mech) use the Rusher set**; no wind-up / strike montages of their own |
| Emre | Companion AI done (follow, hack, callouts) | **No visible body in game** (`SK_Emre` exists, not hooked) |
| Dr. Kerem Kaya | Not modelled | Needed for the Ch3 L7 holo clip and the empty pod |
| Levels | `L_Ch1_RustyRain` only | **`L_Ch2_WhiteSilence` and `L_Ch3_CrimsonTemple` do not exist** |
| Hero props | Ch2: cryo pod, N₂ tank, ice wall, poster, hack terminal. Ch3: sandstone pillar, server tower, sun mirror, prototype vault, Aegis tent | Turbine, laser grid, heat vent, elevator platform, cargo-plane interior; sand drill, sarcophagus, torch, scaffolding |

In short, the models are there. What we don't have yet is enemies that move like what they are, the two levels themselves, Emre and Kerem actually showing up on screen, and the weather and impact effects that make each chapter feel different from the port.

---

## 2. Free sources (checked 16.12.2026)

| Source | What it gives us | Licence / rule |
|---|---|---|
| **Quixel Megascans on Fab** | The whole library is free again since Nov 2026: snow, ice, frost, sand, sandstone, rock cliffs, decals, debris | Fab Standard License; usable in our project. Not committed raw to the public repo (see §2.1) |
| **Fab Limited-Time Free, 15–29 Dec 2026** | **Frostscape** (CropCraft, winter forest environment) → Ch2 exterior blizzard; **Inspection System Pro** (3D item viewer) → intel items | Claim before **29.12.2026**; stays in the library |
| **Paragon heroes (Fab, free forever)** | AAA characters with full animation sets. The team already uses Kallari, Murdock, Belica | Free; do not use the name "Paragon" in the game |
| **Game Animation Sample (GASP), UE 5.8 update** | 500+ AAA locomotion / traversal animations on the UE5 Mannequin, free to retarget | Free (Epic sample) |
| **Poly Haven / ambientCG** | CC0 textures, HDRIs, props (Nebil used 15 Poly Haven props in Ch1) | CC0: may be committed |
| **Tripo free plan** | 200 credits / month after the paid month (≈ 4 rigged characters or 6 props) | Use only for story-unique assets |
| **MetaHuman Creator** | Free realistic faces/bodies for cinematic characters | Free in UE; heavy, use for cinematics only |

### 2.1 Licence rule for the repo
Our repo is public, so Fab content (Megascans, Paragon, Frostscape, GASP) can't go into it. Each of us adds these packs from our own Fab library, the same way we already handle Paragon and Lyra. Their folders stay in `.gitignore` and `README.md` lists what you need. Only our own work and CC0 assets get committed.

---

## 3. Chapter 2 — White Silence (Siberian cryo foundry)

### 3.1 Visual targets (GDD §7.2, ART_DIRECTION §4)
Exterior: blinding white blizzard, 20 m visibility. Interior: cobalt blue, frozen steam, orange emergency lights as contrast. Helios "climate research" posters with polar-bear children (irony).

### 3.2 Zone-by-zone art list
| Zone (GDD time) | Needs | Source |
|---|---|---|
| T1 Cargo plane (0:00–1:00) | Plane interior, cargo nets, workbench (exists) | Tripo: plane interior shell; Megascans straps/crates |
| Elevator shaft (1:00–2:30) | Huge ice shaft, elevator platform, falling snow | Megascans ice cliffs + Tripo platform; Niagara snowfall |
| Cooling tunnels (2:30–6:30) | Pipes, vents (Shadow route), steam valve (gameplay) | Kit-bash: Megascans metal + our `M_PortWeathered` style made frosty |
| Cryo pod hall arena (6:30–10:30) | 100+ pods (exists), 8 N₂ tanks (exists), multi-level catwalks | Instanced Tripo pods; catwalks from the Ch1 port kit re-skinned |
| Turbine gallery (10:30–12:00) | Rotating turbine blades (platforming), breakable ice walls | **Tripo: turbine blade**; ice wall → Chaos Fracture |
| High-security pod (12:00–13:30) | Kerem's empty pod with condensation, terminal (L4 line) | Tripo pod variant + decal |
| Pod courtyard boss (13:30–17:00) | Laser grid, 3 terminals with cable lights, heat vents | Tripo: laser emitter + heat vent; emissive cable spline |
| Exterior / windows | Blizzard landscape | **Frostscape** + Megascans snow |

### 3.3 Enemies (GDD §5.3) — motion and look
| Enemy (role) | Look check | Animation today → target (free) |
|---|---|---|
| Ice Breaker Commando (Rusher, axe + shield charge) | White insulated armor, orange role trim | Kallari → **Paragon Steel** (shield bash / charge) or Paragon Greystone (heavy melee) |
| Thermal Shield Medic (Support, revive) | Cyan heat-glow backpack visible in snow | Belica → keep Belica; add a revive montage from GASP crouch pose |
| Rail Rifle Sniper (Glass Cannon) | Red laser + glowing rail coils | Murdock → keep (sniper set fits) |
| **Cryo Juggernaut** (Elite, slow aura) | Heavy, frost particles around | Kallari → **Paragon Grux or Rampage** (heavy, slow, ground slam) |
| **Warden Frost** (boss, 2.5 m, cryo mortar + ice shield) | Blue-glowing back tanks (phase 3 cue) | Rusher set → **Paragon Grux / Steel**: shield charge (phase 2), mortar wind-up |

### 3.4 VFX list
Blizzard (Niagara, wind-driven), breath fog on the visor (post-process mask), freeze + shatter of enemies (ice material layer + `make_gibs.py` ice chunks), N₂ explosion cloud, frozen steam from pipes, cryo-fog phase 3 (volumetric fog + heat-vent lights).

*How it was done (17.12):* the blizzard became `AAegisSnowfall` (instanced flakes round the camera) instead of Niagara, because it is cheaper and can hide under roofs. The breath and frost are drawn by the HUD instead of a post-process mask. Freeze and shatter use `UAegisFreezeComponent` with Voronoi ice pieces. The rest is as listed.

---

## 4. Chapter 3 — Crimson Temple (Gobi bio-mechanical dig site)

### 4.1 Visual targets (GDD §7.3)
Golden volumetric sun shafts through broken sandstone domes, red sandstone, cold white server lights; brutalist Helios concrete towers growing out of the ancient temple. Sandstorm every 90 s (10 m visibility).

### 4.2 Zone-by-zone art list
| Zone | Needs | Source |
|---|---|---|
| Canyon camp T2 | Aegis tent (exists), workbench, crates | Tripo + Megascans |
| Canyon descent / outer dig (2:00–5:30) | Canyon walls, sand dunes, scaffolds, drill ramps, long sight lines (Kodiak range) | **Megascans desert rocks / sand / sandstone cliffs**; Tripo scaffold tower |
| Catacombs (Shadow) | Narrow tomb corridors, sarcophagi, torches (shootable) | Megascans ruins pieces + Tripo sarcophagus |
| Sand pool (Storm) | Central rotating drill, sinking-sand material | **Tripo: giant sand drill**; panning sand material (world-aligned) |
| Seal hall (9:00–10:00) | 3 sun mirrors (exist), light beam, L7 holo niche | Emissive beam + holo material with Kerem |
| Server temple defence (10:00–13:30) | Server tower (exists) in a temple hall, 3 entrances | Tripo tower + Megascans pillars |
| Drill pit boss (14:30–17:00) | Round pit, 3-storey scaffold (breakable), sinking-sand core | Kit from Ch1 catwalk pieces re-skinned in rust + sand |
| Ending (17:00–18:00) | Speedboat at night on a stormy sea | Ch1 escape boat (exists) + Water plugin |

### 4.3 Enemies
| Enemy (role) | Look check | Animation today → target (free) |
|---|---|---|
| Sand Hunter (Rusher, emerges from sand) | Sand suit, gas mask, orange trim | Kallari → keep Kallari for speed; add an **emerge montage** (GASP climb-up / Paragon Khaimera) |
| Techno-Priest (Support, shield dome drone) | Cyan drone visible above him | Belica → keep; drone = Tripo static mesh |
| Plasma Mortar Gunner (Glass Cannon) | Red telegraph circles | Murdock → **Paragon Howitzer** or Murdock (heavy weapon stance) |
| **Sand Claw** (Elite, tunnels) | Huge claws, sand trail | Kallari → **Paragon Grux / Khaimera** (beast-like) + burrow montage |
| **Haddad + Drill-Colossus** (boss, mech) | Cockpit glass weak point, back coolers | Rusher set → **Paragon Howitzer** (a pilot in a mech suit: closest match) |

### 4.4 VFX list
Sandstorm wall + 10 m fog, sand burst on emerge / burrow, sinking-sand swirl, god rays (volumetric fog + Lumen), mortar red circles (decal), drill dust, server sparks when hit, overheated mech flames (phase 3).

---

## 5. Story cast on screen

| Character | Where | Plan |
|---|---|---|
| **Emre** | Companion Ch2–3, every cinematic | Hook `SK_Emre` to `AAegisCompanion` with the GASP locomotion set (retarget Manny → Tripo, same as enemies). Highest-impact single task: the companion is invisible today |
| **Dr. Kerem Kaya** | Ch3 L7 holo clip (3 s), Ch2 pod (absent) | Tripo character (50 credits) or MetaHuman; shown only through a holo material, so low detail is fine |
| **Vural** | Radio only in Ch2–3 | Portrait for the radio HUD (render of `SK_Boss_Vural`) |
| **Kaelen** | First person; cinematics | `SK_Kaelen_Valkyrie` (exists) for Sequencer shots |

---

## 6. What else we can do (beyond assets)

1. **Give the game a proper ending.** With three chapters, Chapter 3 is now the last one. Its GDD ending already works as a cliffhanger: the boat at night, Vural's signal matching the Helios relay, and the second relay that flashes for half a second (L8). I'd add an end card ("AEGIS WILL RETURN") and the credits (GDD §3.4) right after it, so the game feels finished rather than cut short.
2. **Chapter intro cards / loading screens** per chapter: a render of the level + chapter name in the menu style Kartal made.
3. **Intel items with Inspection System Pro:** the 3 intel records per chapter (GDD §7.0) become 3D items the player can turn in hand.
4. **Enemy readability pass:** role colour visible at 30 m in snow (white on white is the risk in Ch2) and in a sandstorm (Ch3): stronger emissive role trim, check by screenshot.
5. **Trailer / showcase:** a 60 s Sequencer fly-through of the three chapters for the presentation.

---

## 7. Order of work and owners

| # | Task | Owner | Needs |
|---|---|---|---|
| 1 | Claim the free packs (§2) on every member's Fab account; Frostscape before 29.12 | Everyone | Fab login |
| 2 | Retarget Paragon Steel / Grux / Howitzer (+ Khaimera) to the Tripo skeleton; set `AnimClass` / montages for the 5 heavy Ch2–3 enemies and both bosses | Emrecan + Nebil (same pipeline as `setup_tripo_enemies.py`) | Paragon packs · **done 16.12** (`setup_heavy_anims.py`; Khaimera still to add for Ch3) |
| 3 | Emre on screen (`SK_Emre` + GASP locomotion) | Emrecan | GASP · **done 17.12** with the Tripo support ABP (`setup_emre_tripo.py`); GASP later if we want more |
| 4 | Grey box `L_Ch2_WhiteSilence` and `L_Ch3_CrimsonTemple` from the GDD tables (gameplay first) | Level owner (team decision) | — · **Ch2 done 17.12** by Emrecan (`build_ch2_white_silence.py`) |
| 5 | Art pass Ch2 (Frostscape + Megascans + Tripo props), same method as Nebil's Ch1 pass (no collision on dressing) | Emrecan | 1, 4 · **done 17.12** (`dress_ch2_exterior.py`, `dress_ch2_interior.py`) |
| 6 | Art pass Ch3 (Megascans desert + Tripo drill) | Emrecan | 1, 4 |
| 7 | Tripo (next 200 free credits): turbine blade, sand drill, laser emitter, Kerem | Emrecan | Credits |
| 8 | VFX: blizzard, freeze-shatter, sandstorm, sinking sand | Emrecan / Karahan | — · **Ch2 done 17.12** (snowfall, visor frost, freeze-shatter); Ch3 ones in its plan |
| 9 | Ending card + credits after Ch3; chapter intro cards | Kartal (UI) + Emrecan (renders) | — |

Every finished step gets a `[Emrecan]` entry in `docs/PROGRESS.md` and a row update in `ASSET_LIST.md`.
