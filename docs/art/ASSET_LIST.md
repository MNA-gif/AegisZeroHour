# AEGIS: ZERO HOUR — Asset List

**Owner:** Emrecan Garip
Every character and environment asset, its status and how to reproduce it. Rules: `ART_DIRECTION.md`. Steps: `ART_PIPELINE.md`.

**Status:** `planned` → `generated` (Tripo base mesh) → `rigged` → `exported` (FBX ready) → `imported` (in UE, own `MI_<Name>`) → `wired` (set on its Data Asset, but its chapter is not built yet) → `in game` (used in a level and checked in PIE) → `approved`.

**State on 17.12.2026:** the game ships with Chapters 1–3. Everything used by Chapters 1 and 2 is `in game` and covered by the PIE suites (`ch1`, `ch1play`, `ch1story`, `ch2`). Chapter 3 content waits for its level (plan: `CH3_CRIMSON_TEMPLE_PLAN.md`). Chapters 4–5 models stay in the project for later.

**Common settings (all rows unless noted):** Tripo HD `v3.1-20260211`, PBR on, 2K textures, characters in T-pose, rig spec `unreal` (biped), FBX export with embedded textures. Source files go to `Tools/Content/Models/Tripo/...` and are imported by `Tools/Content/import_tripo_assets.py`.

Tripo IDs are kept so every asset can be found again in the Tripo Studio library and regenerated.

---

## 1. Chapter 1 — Rusty Rain (vertical slice, GDD §15 M2)

### 1.1 Characters

| Asset | GDD | Role / colour | Tris | Status | Tripo model (base → rigged) | Export ID |
|---|---|---|---|---|---|---|
| `SK_Boss_Malik` | §2.2, §7.1 | Boss, hook arm, back hydraulic tank = weak point | 40k | in game | `01a2738a-b8e0-74f5-925c-ff8b50a62a2d` → `01a2738b-ae27-70cc-84a0-4ec377ec3689` | `01a2738e-878f-7809-a39d-44bbe1bde458` |
| `SK_Ch1_Fedai` | §5.3 | Rusher, **orange** | 30k | in game | `01a2738a-70ca-7166-8498-0873fa008c57` → `01a2738b-b7da-752b-a0bb-55f941f81793` | `01a2738c-efcc-703e-a56a-b94922d7a0d6` |
| `SK_Ch1_Technician` | §5.3 | Support (signal jammer), **cyan** | 30k | in game | `01a2738a-8717-72e0-a804-4571b2db5de9` → `01a2738b-6d27-70ad-9860-64bdb97938c4` | `01a2738d-0b49-78f6-9371-a638300391fa` |
| `SK_Ch1_Lookout` | §5.3 | Glass Cannon (flare / grenadier lookout), **red** | 30k | in game | `01a2738b-e1d1-75ed-a375-8d6eb5194aa2` → `01a2738d-1e83-7a03-8a12-b08d13c7300c` | `01a2738e-76fc-7151-8cb0-4239590e29ff` |
| `SK_Ch1_ChainFedai` | §5.3 | Elite (chain pull), orange + gold | 35k | in game | `01a2738b-f0a5-7a27-8dea-9514e62c13b1` → `01a2738d-75cd-7ba8-95da-a9772d50dc88` | `01a2738e-9ab1-77cc-bd92-56a7bbb7025a` |

### 1.2 Environment (Port kit dressing)

| Asset | GDD | Use in level | Tris | Nanite | Status | Tripo model | Export ID |
|---|---|---|---|---|---|---|---|
| `SM_Port_Container_40ft` | §7.1 | Container maze, yard | 20k | yes | in game | `01a27390-3685-7202-bf35-4c6da19143a4` | `01a27391-90d0-7c58-bf36-ee5582a336da` |
| `SM_Port_FuelTanker` | §7.1 Yard | Storm route opener: "shoot me" tanker (landmark L3) | 40k | yes | in game | `01a2738f-b010-73a8-ab4b-de8bfc0db9d2` | `01a27390-0b7c-738b-ab71-33acbd197373` |
| `SM_Port_EscapeBoat` | §7.1 Boss | Malik's escape boat on the pier (landmark L2 orange light) | 40k | yes | in game | `01a2738f-b02a-779b-a4f3-3ad8b704ef66` | `01a27391-8d6c-7d68-95c2-f5cc13cf9b19` |
| `SM_Port_FuelBarrel` | §7.1 | Explosive barrel (arenas, boss fire phase) | 6k | no | in game | `01a27390-0c3c-76e6-9a4c-89c22ef71297` | `01a27391-8e5d-7743-b7a2-24449b7c356b` |
| `SM_Port_FuseBox` | §4.9 | Fuse box (Shadow route, lights off) | 8k | no | imported | `01a27391-93e6-76a6-893a-20c2c2069229` | `01a27393-38d5-71ad-b6fb-f6885ac28cbd` |
| `SM_Port_CraneCabin` | §7.1 Maze | Crane setpiece cabin (landmark L1 beacon) | 30k | yes | in game | `01a27393-255a-7e17-be18-cddf34bb582e` | `01a27394-849c-7784-966c-4b80b29cccf4` |
| `SM_Port_Bollard` | §7.1 | Pier dressing, low cover | 5k | no | imported | `01a27393-263a-744f-84e9-e22cf45ea7fa` | `01a27394-6ce3-737c-b9b6-b148994a3e6e` |
| `SM_Port_InterrogationTable` | §3.3 L1 | Dry dock office cell: table, 2 chairs, coffee mug + half tea glass, no restraints | 15k | no | in game | `01a27391-6fb5-7a6d-a7d9-8fae8cf46c55` | `01a27393-3997-7a6e-91b7-e235007cceae` |
| `SM_Aegis_Workbench` | §4.11 | Workbench (Ch1 bridge bench + T1–T5) | 25k | yes | imported | `01a27392-d661-76a7-a9cb-1fdb629bba15` | `01a27393-5545-7ab7-bb05-b4e3f6f25ab0` |


## 2. Story and companion characters

| Asset | GDD | Tris | Textures | Status | Tripo model (base → rigged) | Export ID |
|---|---|---|---|---|---|---|
| `SK_Emre` | §2.2, §4.13 | 45k | 4K | in game | `01a2738e-0cce-7016-b3dc-e1fe973b3609` → `01a27390-1fd9-779b-bce0-8cfa81eb7e64` | `01a27391-b856-7dcf-b852-bb4ddfd9a92a` |
| `SK_Kaelen_Valkyrie` (MK-IX suit, cinematic third person) | §2.2, §4.3 | 50k | 4K | in game (main menu) | `01a2738e-86ba-7c0e-8b0a-7945121b0f78` → `01a27390-52c6-76f1-a950-7f92856b3518` | `01a27391-bf94-7c5a-b4c6-1e87c3d11bea` |

## 3. Chapters 2–5

Generated ahead of the Ch1 vertical slice so the whole cast exists for blockouts and cinematics (team decision 14.12.2026). Same settings as above; bosses and hero characters use 4K textures. Rigged characters use the `unreal` spec; drones are static meshes (they fly, no skeleton needed).

### Characters (Chapters 2–5)

| Ch | Asset | Role / colour | Status | Tripo model (final) | Export ID |
|---|---|---|---|---|---|
| 2 | `SK_Boss_Frost` | Boss Ch2, back N2 tanks = weak point | in game | `01a273a4-a33f-7ec7-9fbf-0ef946d4f96b` | `01a273a5-b59d-7085-a273-be03f52a7a0e` |
| 2 | `SK_Ch2_CryoJuggernaut` | Elite (cold aura) | in game | `01a273a4-334f-7791-83b7-5e3b4200da80` | `01a273a5-a7c1-76c9-a014-aca44f4cd1fd` |
| 2 | `SK_Ch2_IceBreaker` | Rusher, orange | in game | `01a273a3-2926-7e94-a5aa-72990de50c81` | `01a273a4-36cb-71a0-937c-3e4e1ea29f26` |
| 2 | `SK_Ch2_RailSniper` | Glass Cannon, red | in game | `01a273a3-86e8-7b2b-89a9-cf42201de472` | `01a273a4-4766-700e-82d3-c63f7fa0c065` |
| 2 | `SK_Ch2_ThermalMedic` | Support (revive), cyan | in game | `01a273a3-969d-755c-8a7d-1c88149155d4` | `01a273a4-40ca-726b-933d-32ebe5f5a75e` |
| 3 | `SK_Boss_DrillColossus` | Boss Ch3 mech, cockpit glass + back radiators = weak points | imported | `01a273ab-d013-7636-8ef0-0d19d0f7f51b` | `01a273ad-7519-7901-9102-4791c2aa3005` |
| 3 | `SK_Boss_Haddad` | Boss Ch3 pilot (cockpit, finisher) | wired | `01a273aa-5f97-7183-b3ae-27946e2b12e8` | `01a273ab-a12a-758a-a5af-f756e4747d28` |
| 3 | `SK_Ch3_PlasmaMortar` | Glass Cannon, red | wired | `01a273aa-3c39-768d-bc94-d8e6f4fceafd` | `01a273ab-8408-708a-be55-3f9f1298c2f9` |
| 3 | `SK_Ch3_SandClaw` | Elite (burrow) | wired | `01a273aa-6623-7872-9468-d703f5df5ca6` | `01a273ab-9f86-7cf6-952e-0947e1958649` |
| 3 | `SK_Ch3_SandHunter` | Rusher, orange | wired | `01a273a6-0c42-7748-bb48-cf67c29806d8` | `01a273a6-faee-7495-8620-19ca380aa4d4` |
| 3 | `SK_Ch3_TechnoPriest` | Support (dome drone), cyan | wired | `01a273a6-1369-7094-a1b2-4a1d502f552e` | `01a273a7-15f0-79f3-bf33-4435bac591bb` |
| 4 | `SK_Boss_Kastor` | Twin boss Ch4, melee saws | wired | `01a273ad-c0ba-7591-80f6-1a931c7acb58` | `01a273af-3fab-718d-bb77-e49826f31c29` |
| 4 | `SK_Boss_Polluks` | Twin boss Ch4, ranged acid | wired | `01a273ad-cdc0-7cee-8c02-af5020273c38` | `01a273af-3372-78c5-8c4b-7fa01fd7b902` |
| 4 | `SK_Ch4_AdrenalineMutant` | Rusher, orange | wired | `01a273aa-7bcf-7028-a0d1-7e5e61ed37c3` | `01a273ab-934d-75b5-866d-6d1dc1fa8e91` |
| 4 | `SK_Ch4_ArcBomber` | Glass Cannon, red | wired | `01a273aa-447b-7b1a-a16b-59a4c27f579d` | `01a273ab-b05b-77ba-870b-45ecc9583201` |
| 4 | `SK_Ch4_FaultyPrototype` | Elite (teleport, shield) | wired | `01a273ad-ba2a-76c0-8fe2-fb8ba1fdd96d` | `01a273af-4354-7a7a-a66b-1b7e96ab4e53` |
| 4 | `SM_Ch4_NanoRepairDrone` | Support drone (heal), cyan, static mesh | imported | `01a273ab-62c8-7891-b9f2-18fa63b99d7a` | `01a273ad-6fec-732a-abda-55a03b595796` |
| 5 | `SK_Boss_Seraphim01` | Final boss mech, 4 back cores = weak points | imported | `01a273b2-8d6f-7a63-b4de-72b89208d8ac` | `01a273b2-fc16-79ad-9b01-0112fdaaf718` |
| 5 | `SK_Boss_Sterling` | Ch5 cinematic (human) | wired | `01a273b1-b2ba-74eb-8580-953dbf20c366` | `01a273b2-f89c-72a8-8cf4-41d84c80f4dd` |
| 5 | `SK_Boss_Vural` | Boss Ch5a, "Black Wolf" suit, face visible | wired | `01a273b1-2d22-771a-8371-bfd8d998134e` | `01a273b3-00cb-739d-9051-fc3ecbed4fad` |
| 5 | `SK_Ch5_AngelRelay` | Support (area shield), cyan | wired | `01a273ad-ccdc-7a5e-9adc-1aa6d93391a6` | `01a273af-492a-71c4-9c9a-83f652df7401` |
| 5 | `SK_Ch5_GoldenLegionnaire` | Rusher, orange | wired | `01a273ad-fc1d-77ef-99f0-03d8381c0509` | `01a273af-745a-7543-8e8a-bbd38d3a5378` |
| 5 | `SK_Ch5_SeraphimKnight` | Elite / mini boss | wired | `01a273af-ba55-7304-9aba-5ae305b660d9` | `01a273b0-f9bc-7b14-a595-dc48caf0e437` |
| 5 | `SK_Ch5_SunLanceGunner` | Glass Cannon, red (beam) | wired | `01a273ad-bf95-7370-8928-4a86e1c98fb8` | `01a273af-4218-7891-ae51-28b5a0823bcd` |
| 5 | `SK_Lantern` | Story (GDD §3.2 code name), finale only | imported | `01a273b1-66e0-721f-a146-ec8a2ce87e2e` | `01a273b2-f324-781a-acaa-d93aaba587a5` |
| 5 | `SM_Ch5_KerubimDrone` | Final fight resource drone, static mesh | imported | `01a273b6-1d29-7b71-9cff-03fc42db20a4` | `01a273b7-df7b-7a39-bf21-e0f1ac48dd2f` |

### Environment (Chapters 2–5)

| Asset | Use in level | Status | Tripo model | Export ID |
|---|---|---|---|---|
| `SM_Arctic_CryoPod` | Ch2 pod hall + Kerem's empty pod (L4 terminal nearby) | in game | `01a273b0-acbf-7d40-b65c-1ee9141fb72f` | `01a273b2-fd7a-73d7-82eb-f40e646c83a5` |
| `SM_Arctic_NitrogenTank` | Ch2 explosive freeze tank (arena, Frost phase 2) | in game | `01a273b0-87b2-704f-a8ea-93fc27f7d412` | `01a273b2-fc24-7910-bd59-dbc960a3972a` |
| `SM_Arctic_IceWall` | Ch2 breakable wall (Breacher / Dragon's Breath) | in game | `01a273b1-19de-76fa-9249-99e5f0d1724d` | `01a273b2-f579-7462-9200-0b46bd7932d4` |
| `SM_Arctic_HeliosPoster` | Ch2 "relief face" poster (GDD §2.1 rule) | in game | `01a273b0-f5ff-748b-b5d8-4d09314d0ce2` | `01a273b3-0c04-7c02-be4c-5d1ac12a1fdc` |
| `SM_Shared_HackTerminal` | Emre hack points, L4/L6/L10 terminals | in game | `01a273b1-13cd-7bae-a472-0ca6c26e42cd` | `01a273b3-0a84-775c-b875-687995840467` |
| `SM_Desert_SandstonePillar` | Ch3 temple | imported | `01a273b2-5414-7563-b7af-43343cb3ec04` | `01a273b4-e53b-719b-acdb-8188db90ce1e` |
| `SM_Desert_ServerTower` | Ch3 server temple (defence sequence) | imported | `01a273b2-3c15-71a5-8f0a-dc7c31f2f65c` | `01a273b4-ffe7-798e-8e01-ac01f3d77aec` |
| `SM_Desert_SunMirror` | Ch3 seal hall puzzle | imported | `01a273b2-568f-7993-ac94-0d0b5b97fef0` | `01a273b4-cd11-75d9-ba0f-fa92e8b05411` |
| `SM_Desert_PrototypeVault` | Ch3 Vektor reward | imported | `01a273b2-81b9-7670-ab0b-4dfd91e46c38` | `01a273b4-e2df-75f7-93ee-57b35ad2d737` |
| `SM_Desert_AegisTent` | Ch3 canyon camp T2 | imported | `01a273b2-8149-7eb6-a26d-8e75e03052fe` | `01a273b4-dc21-7370-b5dd-b54e6e69be40` |
| `SM_BioLab_GlassTank` | Ch4 sterilisation blocks / assembly line | imported | `01a273b4-5d5c-743e-93fd-207cfb0de862` | `01a273b6-a94e-7838-88ad-47ad960c9387` |
| `SM_BioLab_SurgicalChair` | Ch4 operating room (L9: straps opened, not cut) | imported | `01a273b4-469b-7800-b4d9-3eda0e1f61c2` | `01a273b6-ac47-709b-a6ac-5b490192c6a5` |
| `SM_BioLab_OperatingTable` | Ch4 amphitheatre (twins finisher) | imported | `01a273b4-631e-71a9-8a66-efcf482abe15` | `01a273b6-b347-7d96-8148-0297e4159aed` |
| `SM_Shared_HeliosSign` | Ch4 platform sign + Ch5 menu tower sign | imported | `01a273b4-a17d-76ae-b0d1-006e2874bd98` | `01a273b6-bb5c-7994-97fc-0d60dafe4c48` |
| `SM_BioLab_CoreVault` | Ch4 ARC-9 reward | imported | `01a273b4-470d-74ed-88bf-ca10999a34ba` | `01a273b6-c3a3-7406-b1bc-7c771780d71c` |
| `SM_Tower_MarbleColumn` | Ch5 gallery (Vural fight, breakable) | imported | `01a273b5-b4b3-7cb2-b31c-ef5af7831ea6` | `01a273b6-c945-7d55-b4f7-0d572f3d3ce4` |
| `SM_Tower_NeuralThrone` | Ch5 presidential room | imported | `01a273b7-1de7-7b93-9c96-9ff9e3a1aa29` | `01a273b7-ee9f-77fd-a318-ca1494f62cbb` |
| `SM_Tower_DonationKiosk` | Ch5 "happy refugee" holograms | imported | `01a273b5-fa55-7f1b-8148-4701a50d7ad7` | `01a273b7-d72b-7e22-a485-80d5543b3f1a` |
| `SM_Tower_GardenBench` | Ch5 botanical garden (Emre scene, T5) | imported | `01a273b6-7691-7dff-b343-144637dfe0b0` | `01a273b7-f191-7a97-970d-09dd1bfd25f1` |

## 4. Weapons (GDD §6.1)

Tripo HD `v3.5-20261108`, geometry `detailed`, 4K PBR, static meshes for `/Game/Aegis/Weapons/<Name>/`.

| Asset | GDD | Status | Tripo model | Export ID |
|---|---|---|---|---|
| `SM_Wpn_Wraith` | VX-9 SMG | imported | `01a27952-7cd5-7894-b549-4a2b81d555d1` | `01a27954-a6e5-7215-91b5-5746132a3fb6` |
| `SM_Wpn_Breacher` | M1014-X shotgun | imported | `01a27952-04c9-7578-8cd8-0a03e671c386` | `01a27954-b7c4-741e-b36c-8a11f96f665f` |
| `SM_Wpn_Kodiak` | AK-74M rifle | imported | `01a27951-f4bf-7d3d-bbcd-9c136ef23152` | `01a27955-0459-790e-9d8d-a57fcfaa2a67` |
| `SM_Wpn_Vektor` | HL-07 pulse / gravity rifle | imported | `01a27952-78f7-7e4a-b1a6-dc4c5e2f00ec` | `01a27954-cf88-73ec-ba01-4f5bd46320e0` |
| `SM_Wpn_ARC9` | ARC-9 arc cannon | planned (Chapter 4 weapon, out of scope) | | |

## 5. Made in code (Chapter 2, no Tripo)

| Asset | Made by | Use |
|---|---|---|
| `SM_Break_IceWall`, `SM_Break_NitrogenTank_Piece_*`, ice shards | `Tools/Content/setup_ch2_mechanics.py` (Geometry Script, Voronoi) | Breakable ice walls, bursting N₂ tanks |
| `M_FrozenOverlay`, `M_NitrogenCloud`, `MI_FrozenSteam`, `M_LaserBeam`, `M_HackDoor`, `M_TurbineBlade` | `setup_ch2_mechanics.py`, `Tools/Env/dress_ch2_interior.py` | Frozen enemies, N₂ cloud and steam, laser grid, hack doors, turbines |
| `SM_SnowFlake`, `M_SnowFlake` | `Tools/Content/setup_ch2_ambience.py` | `AAegisSnowfall` (blizzard, ice dust) |
| `T_VisorFrost`, `T_VisorBreath` | `Tools/Content/make_ch2_music.py` | Cold visor on the HUD |
| `MUS_Ch2_Explore`, `MUS_Ch2_Combat`, `AMB_Ch2_Facility`, Ch2 SFX | `make_ch2_music.py`, `make_ch2_sfx.py` | Chapter 2 music, room tone and sound effects |

## 6. Change log

| Date | Who | Change |
|---|---|---|
| 14.12.2026 | Emrecan | Art direction, pipeline and this list written. Ch1 characters (Malik + 4 cartel roles), Emre, Kaelen/Valkyrie and 9 Ch1 props generated, rigged (characters) and exported as FBX. Import script `Tools/Content/import_tripo_assets.py`. |
| 14.12.2026 | Emrecan | Chapters 2–5: 24 rigged characters (15 enemies incl. 4 elites; 8 boss meshes incl. Drill-Colossus, Seraphim-01 and Sterling; Lantern) and 2 static drones exported; 19 environment props exported. Import script discovers every FBX by folder. |
| 15.12.2026 | Emrecan | Material fix (`fix_tripo_materials.py`, master `M_TripoPBR_v2`); 4 weapons generated at v3.5 / 4K. |
| 16.12.2026 | Emrecan | Team decision: three chapters. Tripo enemies and bosses wired to their Data Assets (`setup_tripo_enemies.py`), heavy animation sets for the big Ch2–3 enemies (`setup_heavy_anims.py`). |
| 17.12.2026 | Emrecan | Emre on screen (`setup_emre_tripo.py`). Chapter 2 built and dressed with the Ch2 enemies, Frost and the Arctic props in the level; breakables, snow, visor frost, music and ambience made in code (§5). Status column updated to the real state. |
