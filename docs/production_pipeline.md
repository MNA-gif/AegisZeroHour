# AEGIS: ZERO HOUR — Production pipeline

Who built which phase, and how a feature gets into the game. Put together on 24.12.2026 from [PROGRESS.md](PROGRESS.md), the milestones in
[GDD.md](GDD.md) §15, the plans ([M1](M1_PLAN.md), [mechanics](MECHANICS_PLAN.md), [art](art/ART_PRODUCTION_PLAN.md)) and the Git history. The
details, test numbers and open problems of every phase are in the PROGRESS entry of that date.

## 1. Team

| Member | Area |
|---|---|
| **Karahan Yüce** | Game design document, bosses, effects, HUD, loading screen, animation, gameplay feel, Chapter 3 level, rework of Chapters 1, 2 and 4, cutscenes, bug fixing, tests, package |
| **Muhammed Nebil Arslan** | Gameplay systems, integration, Chapter 1 level design, first playable version of Chapter 4 |
| **Emrecan Garip** | 3D modelling, character and environment art, first version of the Chapter 2 level, Chapter 3 plan |
| **Kartal Yavuz** | Main menu, pause menu, settings, report screen, music and sound |

## 2. Phases

| Phase | Date | Who | Content | See it in the build |
|---|---|---|---|---|
| **M0 Prototype** | 08.-09.12. | Nebil | C++ skeleton, input, movement, damage, first weapons, Rusher, glory kill, Chrono-Reflex, loot, test arena | Movement and fighting everywhere |
| **M1 Core systems** | 09.-10.12. | Nebil | Enemy roles, stealth and alarm, first HUD, economy, patrols | Stealth way and patrols of Chapter 1 |
| **M2 Chapter 1, grey box** | 10.-11.12. | Nebil | Level design on paper, grey box, harbour kit, play-test bot | Way through Chapter 1 |
| **Mechanics A and B** | 12.12. | Nebil | Mods and workbench, three more weapons, armour plates, style, difficulty, saving, Emre, enemy variants, boss phases, accessibility | Workbench, report, difficulty |
| **Feel, part 1** | 13.12. | Karahan | Ragdolls with joints, first-person arms, ground slam by height, gore, breakable props | Ground slam from a height |
| **Characters** | 14.-15.12. | Emrecan | Art direction, 31 characters, chapter props, weapon models, art production plan | Enemies and bosses |
| **Wiring of the art** | 14.-16.12. | Nebil | Models connected to the enemies, art pass of Chapter 1, real recordings | Chapter 1 |
| **Front end and audio** | 16.12. | Kartal | Main menu, settings, first loading screen, pause menu, chapter report, music, weapon and enemy sounds | Menu, pause, end of a chapter |
| **Chapter 2** | 16.-17.12. | Emrecan | Plan, grey box, exterior, mechanics, blizzard, heavy enemy animations; Chapters 1 and 2 playable from start to end | Chapter 2 |
| **World pass** | 20.-22.12. | Nebil | Harbour sea, yard and dry dock, voices, helicopter scene, Malik's face and death scene, workbench screen | Chapters 1 and 2 |
| **Playtest revision 1** (GDD §18) | 21.-22.12. | Karahan | Emre's combat behaviour, boss entrances, executions, sky, barrels, buildings, gore sounds, voice mix | Boss entrances |
| **Playtest revision 2** (GDD §19) | 22.12. | Karahan | Weapon feel, ragdolls with weight, blood and bullet holes, map borders, storm and helicopter landing, glacier start, Reflex and DLSS option | Shooting, start of Chapter 2 |
| **Chapter 3** (GDD §19.11) | 22.12. | Karahan | Dig, temple, server hall and boat: C++, 65 models, level, tests | Chapter 3 |
| **Release check, revision 3** (GDD §20) | 22.12. | Emrecan | Crash into Chapter 2 fixed, Shipping build, glide, footsteps, opening, death screen (pistol and greatsword were removed on 23.12.) | Glide, footsteps, opening |
| **Chapter 4** | 22.-23.12. | Nebil | Neon Abattoir playable to the credits, voices of Chapters 3 and 4 | Chapter 4 |
| **Playtest revision 4** (GDD §21) | 23.12. | Karahan | True checkpoints, new arms and five weapon models, Kaelen's armour, glory kills, Kolos, boss signatures, Seraphim, all chapters filled, light puzzle, HUD, loading screen, effects, first package of this version | The whole game |
| **Full check** | 23.12. | Emrecan | Newest main built and tested from start to end, build errors after a pull fixed | |
| **Last list** | 23.-24.12. | Nebil | Emre's new body, cutscene fixes, energy weapon sounds, workbenches in every chapter, Shipping package | Cutscenes, Vektor and ARC-9 |

**Change of plan:** the GDD plans five chapters. There was no time for a fifth, so its ending was moved into Chapter 4
([levels/Ch4_NeonAbattoir.md](levels/Ch4_NeonAbattoir.md)).

## 3. How a feature gets into the game

1. **Write it down.** The wish goes into the GDD with a number (§18, §19, §20 and §21 came from play-tests). The open list stands on top of `PROGRESS.md`.
2. **Read first.** The AI agent reads `CLAUDE.md`, the GDD section and the newest progress entries.
3. **Build it.** Systems in C++, numbers in data assets (`DA_*`), levels and assets by repeatable scripts (`Tools/Env`, `Tools/Content`).
4. **Test it in the editor.** About 60 test scripts in `Tools/Tests` cover the systems; bots play Chapters 1 to 4 with real input.
5. **Look at it.** Screenshots or a film of the running game, compared with the references. A green test is not enough.
6. **Write and share.** Entry in `PROGRESS.md`, long bugs in `debug.md`, traps in `CLAUDE.md`, commit `[Name] area: what changed`, push.
7. **Play it.** A person plays, and the findings start the next round.

## 4. How an asset gets into the game

| Asset | Way | Document |
|---|---|---|
| Characters | Brief, Tripo model and rig, import script, animation retarget, check in play | [art/ART_PIPELINE.md](art/ART_PIPELINE.md) |
| Weapons, arms, Kolos, chapter kits | Blender by script (`Tools/Content/Models`), import script, hard-surface material | PROGRESS of 22. and 23.12.2026 |
| Levels | Paper layout, grey box, play bot, dressing, light, borders, play bot again | [levels/](levels/) |
| Sound | Recordings (CC0) or ElevenLabs, mix script, import script, loudness check | `ThirdPartyLicenses/` |
| Voices | Lines from the GDD, ElevenLabs, mastering | `ThirdPartyLicenses/ElevenLabs_VO.md` |

## 5. AI agents

| Part | What we use it for |
|---|---|
| **Claude Code** | Writes code and scripts, runs builds and tests, keeps the documents up to date |
| **Context files** | `CLAUDE.md` (rules and known traps), `GDD.md`, `design.md`, `PROGRESS.md`, `debug.md`, this file |
| **MCP and VibeUE** | Connects Claude to the Unreal editor (`.mcp.json`): Python in the editor, play in editor, screenshots |
| **Skills** | The Unreal skills that come with VibeUE; on Nebil's computer also skills for level design, game feel and shooters |
| **Tripo, ElevenLabs, Blender** | Characters, voices and sounds, own models |

## 6. Package

Close the editor and run `RunUAT.bat BuildCookRun` for Win64 Shipping (command in the README). Before that: build the editor and the game
target on a clean tree, run the suites that the change touches. After it: start the package, open the menu and all four chapters.

## 7. Still open

- 32 decorative rocks in Chapter 2 have no mesh when the level was saved on a computer without the Frostscape pack.
- Not tested: gamepad, DLSS, a full play-through by a person inside the package.
- Some committed sounds contain layers from Lyra and have to be replaced (`ThirdPartyLicenses/CC0_Sounds.md`).
