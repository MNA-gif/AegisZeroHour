# Aegis: Zero Hour

First-person action game made with Unreal Engine 5.8 and C++. Four chapters, five weapons, executions, slow motion (Chrono-Reflex), a companion who fights beside you, and bosses with their own attacks and scenes.

| Chapter | Place | Boss |
|---|---|---|
| 1 · Rusty Rain | Harbour at night, in the rain | Captain "Hook" Malik |
| 2 · White Silence | Glacier and cryo station in Siberia | Warden Frost |
| 3 · Crimson Temple | Dig, temple and server hall in the desert | Kolos, a mechanical colossus 40 m tall |
| 4 · Neon Abattoir | From the factory to the garden above the clouds | The twins Kastor and Polluks, then Seraphim |

## Team

| Member | Area | Main documents |
|---|---|---|
| **Karahan Yüce** | **Game design:** the game design document (GDD). **Bosses:** design of every boss, their signature attacks and scenes, among them Kolos and Seraphim. **Effects:** muzzle flashes, impacts, explosions, lightning, steam, blood and gore, weather. **HUD:** design and effects of the perspective HUD. **Loading screen.** **Animation:** glory kills, first-person arms, reload and inspect moves, movement of Emre and the bosses, fixes of older animations. **Gameplay feel:** movement, recoil, hits, ragdolls, ground slam, checkpoints and death. **Chapters:** Chapter 3 level, rework of Chapters 1, 2 and 4, cutscenes. Bug fixing, tests and the packaged game | [GDD](docs/GDD.md), [Progress log](docs/PROGRESS.md), [Working rules and known traps](CLAUDE.md), [Sound sources](ThirdPartyLicenses/CC0_Sounds.md) |
| **Muhammed Nebil Arslan** | Gameplay systems, integration, Chapter 1 level design, first playable version of Chapter 4 | [M1 plan](docs/M1_PLAN.md), [Mechanics plan](docs/MECHANICS_PLAN.md), [Chapter 1 level design](docs/levels/L_Ch1_RustyRain_LDD.md), [Chapter 1 yard](docs/levels/Ch1_Yard_Redesign.md), [Chapter 4](docs/levels/Ch4_NeonAbattoir.md), [Risk review](docs/reviews/2026-12-14_what_can_break.md) |
| **Emrecan Garip** | 3D modelling, character and environment art (Tripo pipeline, models, import), first version of the Chapter 2 level, Chapter 3 plan | [Art direction](docs/art/ART_DIRECTION.md), [Art pipeline](docs/art/ART_PIPELINE.md), [Production plan](docs/art/ART_PRODUCTION_PLAN.md), [Asset list](docs/art/ASSET_LIST.md), [Chapter 2 and 3 art plan](docs/art/CH2_CH3_ART_PLAN.md), [Crimson Temple plan](docs/art/CH3_CRIMSON_TEMPLE_PLAN.md) |
| **Kartal Yavuz** | User interface (main menu, pause menu, settings, report screen), music and sound | [Debug log](docs/debug.md), [Progress log](docs/PROGRESS.md) (entries of 16.12.2026) |

Every entry in the progress log and every commit message starts with the author's name (`[Name] area: what changed`).

## Documents

| Document | What is in it |
|---|---|
| [docs/GDD.md](docs/GDD.md) | Game design document (Turkish): world, mechanics, weapons, enemies, bosses, chapters, HUD, technical design. §18, §19 and §21 are the revisions and the roadmap after the playtests. If another document disagrees, the GDD wins. **Contains spoilers** |
| [docs/design.md](docs/design.md) | The design on a few pages: pillars, core loop, combat, look, HUD, sound |
| [docs/production_pipeline.md](docs/production_pipeline.md) | Every phase with date and name, how features and assets get into the game, use of AI agents |
| [docs/PROGRESS.md](docs/PROGRESS.md) | What was done, tested and left open, newest on top |
| [CLAUDE.md](CLAUDE.md) | Working rules, build commands and the list of known traps |
| [docs/debug.md](docs/debug.md) | Bugs that took long to find, with their cause |
| [docs/M1_PLAN.md](docs/M1_PLAN.md), [docs/MECHANICS_PLAN.md](docs/MECHANICS_PLAN.md) | Plans of the first milestones (finished) |
| [docs/levels/](docs/levels/) | Level design of Chapter 1 and Chapter 4 |
| [docs/art/](docs/art/) | Art direction, pipeline, production plans, asset list |
| [docs/reviews/](docs/reviews/) | Review of what can break the game |
| [ThirdPartyLicenses/](ThirdPartyLicenses/) | Source and licence of every pack, sound, font and texture |

## Setup

1. **Unreal Engine 5.8** (Epic Games Launcher) and **Visual Studio 2022** with "Game development with C++".
2. **Git LFS** before cloning: `git lfs install`, then `git clone <repo url>`.
3. **Add the Epic / Fab packs.** They are free, but their licence does not allow them in a repository. In the Epic Games Launcher (Fab, "Add to project" -> AegisZeroHour), add:
   - **Paragon: Kallari** -> `Content/ParagonKallari/` (Rusher enemy)
   - **Paragon: Lt. Belica** -> `Content/ParagonLtBelica/` (Support enemy)
   - **Paragon: Murdock** -> `Content/ParagonMurdock/` (Glass Cannon enemy)
   - **Lyra Starter Game**: create it as a separate project, then copy its `Content/Weapons/`, `Content/Effects/` and `Content/Audio/` folders into this project's `Content/` with the same paths (Emre's weapon, effects and sounds: without `Audio/` many of them are silent). Then run `Tools/Content/tone_weapons_armor.py` once in the editor.
   - **Survival Character** (Fab, free) -> `Content/Survival_Character/` (Emre's body; without it he keeps the old model)
   - Optional: **Perfect Fire VFX - Free** (Vefects) -> `Content/Vefects/` and **Cinematic Indoor Explosion** (SergeyIwanski) -> `Content/CinematicIndoorExplosion/` (extra fire and blast of area attacks). **Frostscape** (CropCraft) -> `Content/Frostscape/` (32 decorative rocks in Chapter 2; set them with `Tools/Env/relink_ch2_rocks.py`). **Paragon: Steel**, **Grux**, **Howitzer**: only to make the clips of the heavy enemies again (`Tools/Content/setup_heavy_anims.py`).

   On its first start the editor makes some animations from the Paragon packs by itself (`Content/Python/init_unreal.py`), because they may not be in the repository.
   Details and licences: `ThirdPartyLicenses/`.
4. Right-click `AegisZeroHour.uproject` -> **Generate Visual Studio project files**, open the `.sln`, build **Development Editor / Win64**, then open the project.
5. Optional: the editor plugin **VibeUE** (Fab) is used for AI-assisted editing (Claude via MCP, see `CLAUDE.md`) and by the test suites. Without it, disable it in Edit -> Plugins.
6. Optional, NVIDIA RTX cards: **DLSS**. Close the editor and run `Tools/Setup/install_dlss.ps1` (downloads NVIDIA's plugin, shows its licence, installs into `Plugins/NVIDIA/`, which is not in git). Without it the game uses TSR. NVIDIA Reflex comes with the engine. See `ThirdPartyLicenses/NVIDIA_DLSS.md`.

## Play

Open `Content/Aegis/Levels/L_MainMenu` and press Play for the whole game, or open one chapter: `L_Ch1_RustyRain`, `L_Ch2_WhiteSilence`, `L_Ch3_CrimsonTemple` or `L_Ch4_NeonAbattoir`. Finishing a chapter opens the next one and carries the weapons over.

| Key | Action | Key | Action |
|---|---|---|---|
| W A S D | Move | 1 - 5 | Weapons |
| Space | Jump, twice: double jump | R | Reload |
| Shift | Dash | F | Melee, glory kill, silent kill |
| Ctrl | Slide, in the air: ground slam | E (hold) | Use |
| Left mouse | Fire | Q | Chrono-Reflex |
| Right mouse | Aim | V | Suppressor |
| C / middle mouse | Special of the weapon | T | Inspect weapon |

## Tests and tools

- **Test suites:** `Tools/Tests/`, run with `run_suites.py`, results in `Saved/Tests/`. They cover weapons, movement, enemies, bosses, executions, saving, HUD and every chapter. `ch1play`, `ch2play`, `ch3play` and `ch4play` are bots that play a chapter from start to end with real input.
- **Levels:** built and dressed by the scripts in `Tools/Env/` (`build_*`, `dress_*`, `place_*`).
- **Models, effects, animations and data:** `Tools/Content/`; Blender sources in `Tools/Content/Models/`.
- **Package:** close the editor and run `Engine/Build/BatchFiles/RunUAT.bat BuildCookRun -project=<path>/AegisZeroHour.uproject -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -archive -archivedirectory=<folder>`. The first package takes about 30 minutes.

## Rules

Code, assets, commits and docs in English. Commit messages: `[Name] area: what changed`. Gameplay numbers live in the `DA_*` data assets, not in code. Never commit passwords, API keys, tokens or Claude session logs.
