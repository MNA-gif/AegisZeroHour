# Aegis: Zero Hour

First-person action game (Unreal Engine 5.8, C++). Design: `docs/GDD.md`. Progress and next steps: `docs/PROGRESS.md` (newest on top). Milestone plan: `docs/M1_PLAN.md`. Chapter 1 level design: `docs/levels/L_Ch1_RustyRain_LDD.md`.

## Team

| Member | Area | Main documents |
|---|---|---|
| Muhammed Nebil Arslan | Gameplay systems, integration, Chapter 1 level design | `docs/PROGRESS.md`, `docs/M1_PLAN.md`, `docs/MECHANICS_PLAN.md`, `docs/levels/` |
| Karahan Yüce | Gameplay feel (ground slam, glory kills, gore, ragdolls), Blender props | `docs/PROGRESS.md` |
| Emrecan Garip | Character and environment art (Tripo pipeline, models, import), Chapter 2 level, Chapter 3 plan | `docs/art/ART_DIRECTION.md`, `docs/art/ART_PIPELINE.md`, `docs/art/ASSET_LIST.md`, `docs/art/CH2_CH3_ART_PLAN.md`, `docs/art/CH3_CRIMSON_TEMPLE_PLAN.md` |
| Kartal Yavuz | User interface (main menu, pause menu, settings, loading and report screens), music and sound | `docs/PROGRESS.md`, `docs/debug.md` |

Every `docs/PROGRESS.md` entry and commit message starts with the author's name (`[Name] area: what changed`).

## Setup

1. **Unreal Engine 5.8** (Epic Games Launcher) and **Visual Studio 2022** with "Game development with C++".
2. **Git LFS** before cloning: `git lfs install`, then `git clone <repo url>`.
3. **Add the Epic / Fab packs.** They are free, but their licence does not allow them in a repository. In the Epic Games Launcher (Fab, "Add to project" -> AegisZeroHour), add:
   - **Paragon: Kallari** -> `Content/ParagonKallari/` (Rusher enemy)
   - **Paragon: Lt. Belica** -> `Content/ParagonLtBelica/` (Support enemy)
   - **Paragon: Murdock** -> `Content/ParagonMurdock/` (Glass Cannon enemy)
   - **Paragon: Steel**, **Paragon: Grux**, **Paragon: Howitzer** -> `Content/ParagonSteel/`, `ParagonGrux/`, `ParagonHowitzer/` (attack, hit and death clips for the Chapter 2-3 heavies and bosses, set by `Tools/Content/setup_heavy_anims.py`)
   - **Frostscape** (CropCraft) -> `Content/Frostscape/` (snow, cliffs and trees of the Chapter 2 surface, placed by `Tools/Env/dress_ch2_exterior.py`)
   - **Lyra Starter Game**: create it as a separate project, then copy its `Content/Weapons/`, `Content/Effects/` and `Content/Audio/` folders into this project's `Content/` with the same paths (weapon models, effects, and the weapon fire / impact sounds: without `Audio/` every gun is silent). Then run `Tools/Content/tone_weapons_armor.py` once in the editor: it colours the near-white Lyra guns dark metal (`Content/Weapons/` is not in git, so that change does not come with a pull).
   Details and licences: `ThirdPartyLicenses/`.
4. Right-click `AegisZeroHour.uproject` -> **Generate Visual Studio project files**, open the `.sln`, build **Development Editor / Win64**, then open the project.
5. Optional: the editor plugin **VibeUE** (Fab) is used for AI-assisted editing (Claude via MCP, see `CLAUDE.md`). Without it, disable it in Edit -> Plugins.

6. Optional, NVIDIA RTX cards: **DLSS**. Close the editor and run `Tools/Setup/install_dlss.ps1` (downloads NVIDIA's plugin, shows its licence, installs into `Plugins/NVIDIA/`, which is not in git). Without it the game uses TSR. NVIDIA Reflex comes with the engine. See `ThirdPartyLicenses/NVIDIA_DLSS.md`.

## Play

Open `Content/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain` (Chapter 1), `Content/Aegis/Levels/L_Ch2_WhiteSilence/L_Ch2_WhiteSilence` (Chapter 2) or `Content/Aegis/Levels/L_Ch3_CrimsonTemple/L_Ch3_CrimsonTemple` (Chapter 3) and press Play. Finishing a chapter opens the next one and carries the weapons over. Controls: `docs/GDD.md` §4.1 (WASD, Space jump / double jump, Shift dash, Ctrl slide, LMB fire, V suppressor, Q Chrono, F takedown / execution, E interact).

## Tests and tools

- PIE test suites: `Tools/Tests/` (run with `run_suites.py`, results in `Saved/Tests/`). Chapter 1: `ch1` (34 checks), `ch1story` and `ch1play` (play-test bot, bridge -> helipad). Chapter 2: `ch2` (36 checks).
- The Chapter 1 grey box is built by `Tools/Env/build_ch1_rusty_rain.py` (re-runnable); the port kit meshes by `Tools/Env/build_port_kit.py`.
- Chapter 2 is built by `Tools/Env/build_ch2_white_silence.py`, then dressed by `dress_ch2_exterior.py`, `dress_ch2_interior.py` and `Tools/Content/setup_ch2_ambience.py` (all re-runnable).
- Chapter 3 is built by `Tools/Env/build_ch3_crimson_temple.py` from the kits in `Tools/Content/Models/Desert` (`setup_desert_kit.py`, `setup_ch3_data.py`), then `bake_rain_height.py` and `place_map_edges.py` (all re-runnable). Suites: `ch3`, `ch3play` (bot, ways `tombs` and `pool`), `edges3`.

## Rules

Code, assets, commits and docs in English. Commit messages: `[Name] area: what changed`. Gameplay numbers live in the `DA_*` data assets, not in code. Never commit passwords, API keys, tokens or Claude session logs.
