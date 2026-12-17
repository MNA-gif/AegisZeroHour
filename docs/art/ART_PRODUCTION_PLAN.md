# AEGIS: ZERO HOUR — Art Production Plan (Chapters 1–5)

**Owner:** Emrecan Garip · **Date:** 15.12.2026
**Related:** `ART_DIRECTION.md` (rules), `ART_PIPELINE.md` (how), `ASSET_LIST.md` (what exists).

> **Update 16.12.2026:** we cut the game down to three chapters. For Chapters 2 and 3, follow `CH2_CH3_ART_PLAN.md`. I'm keeping this file because it records how we got here and what Chapters 4–5 would need if we ever pick them up again.

I wrote this plan when our Tripo credits ran out, to work out three things: what each chapter still needs before it looks finished, where each asset should come from (Tripo, Fab or our own Blender work), and what order to make things in with the budget we had left.

---

## 1. Where we are

| Area | Done | Missing |
|---|---|---|
| Characters | 31 rigged Tripo characters: all 5 factions × 4 roles, all bosses, Emre, Kaelen (suit), Sterling, Lantern | Hooked to the enemy Data Assets (needs IK retarget from the Paragon skeleton); higher-detail versions of bosses / heroes |
| Weapons | 4 of 5 (Wraith, Breacher, Kodiak, Vektor; Tripo v3.5, 4K) | ARC-9; grip profiles for the FP arms |
| Chapter 1 | 9 hero props, grey box dressed | Real environment kit (buildings, cranes, ship, ground), lighting pass |
| Chapters 2–5 | 19 hero props (pods, pillars, tanks, throne…) | Environment kit for every chapter (levels are not built yet) |

## 2. Budget and sources

### 2.1 Tripo
- Monthly credits reset on the billing cycle. The Free plan still gives **200 credits / month** without payment; purchased extra credits never expire (Tripo pricing page, 15.12.2026).
- Costs: HD v3.5 = 30 credits, v3.1 = 15, rigging = 20 per model.
- What 200 credits buys: about **4 rigged characters** (v3.5 + rig = 50) **or 6 v3.5 props**. One Starter month (750 credits) ≈ 15 rigged characters.
- **Use Tripo only for what is unique to our story:** bosses, Emre / Kaelen / Sterling / Lantern, Helios props with our logo, weapons. Generic walls, floors and buildings come from Fab kits (Tripo is bad at modular architecture).

### 2.2 Fab
- Fab gives away limited-time free content every two weeks; claimed items stay in the library. Check `fab.com/limited-time-free` every two weeks and claim anything that fits (sci-fi, industrial, snow, desert, lab, luxury).
- **Licence rule (same as Paragon / Lyra today):** Fab content must **not** be committed to our public GitHub repo. Every member adds the pack to the project from Fab himself. We keep a list of required packs in `README.md` and ignore their folders in `.gitignore`.
- Prefer packs that list **UE 5.x, Nanite, Lumen, PBR** and, for characters, **rigged to the UE5 (Manny) skeleton** so Karahan's animations work without retargeting.

### 2.3 Our own work (Blender / Unreal)
- Kitbash: combine Fab kit pieces with Tripo hero props, re-texture with `M_TripoPBR_v2` parameters so Helios gold / Aegis graphite stay consistent (ART_DIRECTION §2).
- Decals, posters and signs (Helios slogan, warning stencils) made in Blender/Photoshop: cheap and very visible.

## 3. Chapter-by-chapter plan

Candidate Fab packs below were found on 15.12.2026; check price and engine version before buying. "Kit" = walls, floors, buildings. "Hero" = story props and bosses (ours).

### Chapter 1 · Rusty Rain (harbour, night, rain)
| Need | Source | Candidates / notes |
|---|---|---|
| Container port kit (cranes, containers, docks, warehouses) | Fab | "Realistic Modular Container Port Environment" (112 meshes, blueprints); Leartes "Container Port Environment" (522 meshes, ships, docks) |
| Wet asphalt, puddles, rust materials | Existing Ambient CG textures in repo + rain decals | Already in `/Game/Aegis/Environment/Port/Textures` |
| Hero props | Tripo (done) | Tanker, boat, crane cabin, office cell set, barrels |
| Enemies | Tripo (done) | Cartel ×4 + Malik |
| To add | Tripo, next credits | Gantry crane silhouette (landmark L1), neon bar sign, Helios aid crates with weapons inside |

### Chapter 2 · White Silence (Siberian cryo foundry)
| Need | Source | Candidates / notes |
|---|---|---|
| Snow research base exterior + labs | Fab | "Arctic Research Center"; "Arctic Base" (150+ assets); "Ultimate Subglacial Research Station"; "Arctic Outpost – Snowy Military Base" |
| Hero props | Tripo (done) | Cryo pods, N₂ tanks, ice wall, Helios poster, hack terminal |
| Enemies | Tripo (done) | Arctic faction ×4 + Frost |
| To add | Tripo | Frozen turbine blade (puzzle), cargo plane interior for T1 |

### Chapter 3 · Crimson Temple (Gobi temple + data centre)
| Need | Source | Candidates / notes |
|---|---|---|
| Temple / canyon kit | Fab | "The Lost Temple" (Leartes, canyon + monumental stone); "Dawn Of Osiris – Scifi Egypt Modular Pack" (sandstone + sci-fi corridors: closest to our "ancient vs machine" brief) |
| Hero props | Tripo (done) | Sandstone pillar, server tower, sun mirror, prototype vault, Aegis tent |
| Enemies | Tripo (done) | Hazmat faction ×4 + Haddad + Drill-Colossus |
| To add | Tripo | Giant sand drill (set piece) |

### Chapter 4 · Neon Abattoir (ocean bio-lab, storm)
| Need | Source | Candidates / notes |
|---|---|---|
| Lab interior kit | Fab | "Modular Lab Asset Pack" (139 assets: incubation chambers, cryo tanks, bio-reactors); "Modular Sci-Fi Research Facility"; "Abandoned Lab Facility" (horror tone) |
| Hero props | Tripo (done) | Specimen tank, surgical chair (L9), operating table, core vault, Helios sign |
| Enemies | Tripo (done) | Bio-ops ×3 + repair drone + Kastor & Polluks |
| To add | Fab or Tripo | Platform exterior / storm ocean (Water plugin), ARC-9 weapon |

### Chapter 5 · Golden Cage (Helios tower)
| Need | Source | Candidates / notes |
|---|---|---|
| Luxury tower interior | Fab | "Modular Industrial Penthouse: Luxury Loft"; "Luxury Classical Indoor Swimming Pool – Grand Hotel Atrium" (columns, arches: white/gold palette); "Royal Office" (Sterling's office) |
| Hero props | Tripo (done) | Marble column, neural throne, donation kiosk, garden bench, Kerubim drone |
| Enemies | Tripo (done) | Elite faction ×4 + Vural + Sterling + Seraphim-01 |
| To add | Tripo | Golden angel statue (lobby), tower elevator |

## 4. Enemy design check (GDD §5.3, ART_DIRECTION §3)

Every faction already has its 4 roles in Tripo. Before final, each enemy must pass:
1. **Role colour** visible at 30 m (Rusher orange, Support cyan, Glass Cannon red, Elite gold trim).
2. **Faction look** distinct from the other chapters: Cartel (wet rags, welded scrap), Arctic (white insulated armour, frost), Hazmat (sand suits, gas masks), Bio-ops (black rubber, toxic green, test subjects), Elite (white ceramic + gold, angelic).
3. **Animated** through the IK retarget from the Paragon ABPs (Nebil / Karahan have the Paragon packs).
If a Tripo enemy fails 1 or 2, regenerate it with the next credits (v3.5 + rig = 50 credits) or replace it with a Fab character rigged to the UE5 skeleton and re-coloured.

## 5. Order of work

| # | Task | Who | Needs |
|---|---|---|---|
| 1 | IK retarget Paragon → Tripo skeleton; set `CharacterMesh` / `AnimClass` for Chapter 1 enemies and Malik | Emrecan + Nebil (Paragon on his PC) | Nothing to buy |
| 2 | Chapter 1 Fab port kit; replace the grey box look around the existing layout (collision stays) | Emrecan | One Fab pack, licence rule §2.2 |
| 3 | Grip profiles for the 4 Tripo weapons, then swap `ViewMesh` | Karahan (FP arms owner) | — |
| 4 | Pick and add one Fab kit per chapter (2–5) for whoever builds those levels | Emrecan | Fab packs |
| 5 | Next Tripo credits: ARC-9, gantry crane, sand drill, angel statue; v3.5 remakes of Malik and Kaelen | Emrecan | 200+ credits |
| 6 | Lighting / post-process LUT per chapter (ART_DIRECTION §4) | Emrecan + level owner | — |

Every finished step gets a `[Emrecan]` entry in `docs/PROGRESS.md` and a row update in `ASSET_LIST.md`.
