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
| **Revision 4a: checkpoints and spawns** (GDD §21.1, §21.2) | 23.12. | Karahan | A checkpoint restores the chapter, death stops the world, shotgun and spawn bugs fixed | Die after a checkpoint |
| **Revision 4b: hands, weapons, armour** (§21.3-§21.6) | 23.12. | Karahan | New first-person arms, five weapon models with moving parts, reload and inspect moves, Kaelen's armour, slower and new glory kills | Inspect a weapon (T), glory kill (F) |
| **Revision 4c: Emre's movement** (§21.7) | 23.12. | Karahan | Walk and run animations, rescue with the hand, enemy marker | Go down near Emre |
| **Revision 4d: bosses** (§21.8-§21.10) | 23.12. | Karahan | Kolos, signature attacks of every boss, Seraphim | Every boss fight |
| **Revision 4e: chapters filled** (§21.11) | 23.12. | Karahan | Freight harbour, cryo station, dig and temple with the light puzzle, boat scene, garden and ascension scene | All chapters |
| **Revision 4f: HUD, menus, loading screen** (§21.12) | 23.12. | Karahan | HUD in perspective, menu parts and icons, new report, new loading screen, menu executions, opening sounds | From the menu to the report |
| **Revision 4g: effects, final pass** (§21.12) | 23.12. | Karahan | Muzzle flashes, impacts, blasts, lightning, steam; all suites; package with two errors found and fixed | Every fight |
| **Full check** | 23.12. | Emrecan | Newest main built and tested from start to end, build errors after a pull fixed | All four chapters can be played to the end |
| **Last list** | 23.-24.12. | Nebil | Emre's new body, cutscene fixes, energy weapon sounds, workbenches in every chapter, Shipping package | Cutscenes, Vektor and ARC-9 |

**Change of plan:** the GDD plans five chapters. There was no time for a fifth, so its ending was moved into Chapter 4
([levels/Ch4_NeonAbattoir.md](levels/Ch4_NeonAbattoir.md)).

## 3. Contribution of every member

Where the work of each person can be checked. All commits are in `GitLog.txt` of the hand-in and on GitHub.
Git names: `MNA-gif` is Muhammed Nebil Arslan, `Emrecan28` is Emrecan Garip.

### Karahan Yüce
| What | Commits | PROGRESS |
|---|---|---|
| Ragdolls, first-person arms, ground slam, gore | `75c73da` `2abeb3b` `bbe17df` `8a43f6e` | 13.12. |
| Playtest revision 1 | `6f0a111` `2b516ff` `9d6e089` `b41135d` `aaa1c92` | 22.12. (three entries) |
| Playtest revision 2 | `2922b6a` `371df0d` `ad2509b` `4c5c04d` `b380cdb` `b440ee0` `3f7f032` | 22.12. (seven entries) |
| Chapter 3 | `61d8864` to `ca429b1` | 22.12. (two entries) |
| Checkpoints, spawns, shotgun | `a164ba0` `b7bc464` | 23.12. (3) |
| Arms, weapons, armour, glory kills, Emre's movement | `9c98d88` `3a998bb` `d22ff0e` `caf89ce` | 23.12. (4) to (6) |
| Bosses | `137a351` `b78114e` `d894f97` | 23.12. (7) to (9) |
| Chapters filled, scenes | `505610c` `e9cf0b0` `e209b0f` `e72c572` `f38c82a` | 23.12. (10), (11), (13), (14) |
| HUD, menus, loading screen, opening sounds | `420990b` `235edb4` `4fc561c` `b5ea651` | 23.12. (12), (15), (16) |
| Effects, final pass, package | `cd5d613` `61a16b0` | 23.12. (17), (18) |

Bugs in `debug.md`: 15. Game design document: `docs/GDD.md`; its playtest revisions are §18, §19 and §21.

### Muhammed Nebil Arslan
| What | Commits | PROGRESS |
|---|---|---|
| Prototype, core systems, Chapter 1 grey box | `a6421c8` `efdb162` | 08. to 11.12. |
| Mechanics A and B (12 commits marked `[Nebil]`, made with Karahan's Git identity) | `98da163` to `e415106` | 12.12. |
| Characters connected, Chapter 1 art, recordings | `cb25fdd` `c638704` `1e9863e` | 14. and 16.12. |
| World pass, voices, scenes | `60c0411` | 20. to 22.12. |
| Chapter 4, merge | `cf6a684` `4765653` | 23.12. |
| Last list, package | `b74a71b` | 24.12. |

Bugs in `debug.md`: 2.

### Emrecan Garip
| What | Commits | PROGRESS |
|---|---|---|
| Art direction, characters, props, weapon models | `c467066` `f83d3c8` `a5dc6e5` `dbcd0d2` | 14. and 15.12. |
| Chapter 2, heavy enemy animations, Chapter 3 plan | `68a60a8` `2376d73` `d91d5ec` `613b2b5` | 16. and 17.12. |
| Release check, glide, footsteps, opening, death screen | `e2649b9` `03b660c` `7c74e18` `4198fec` `a69484d` `584ff94` | 22.12. |
| Revive fix, build fixes, full check | `4748c66` `d36e588` `9591b01` `4a20281` | 23.12. |

Bugs in `debug.md`: 9.

### Kartal Yavuz
| What | Commits | PROGRESS |
|---|---|---|
| Main menu, settings, pause menu, chapter report, music | `9d0f296` | 16.12. |
| Enemy voices, weapon sounds, footsteps, surfaces | `ae24113` | 16.12. |

Bugs in `debug.md`: 3.

## 4. How a feature gets into the game

1. **Write it down.** The wish goes into the GDD with a number (§18, §19, §20 and §21 came from play-tests). The open list stands on top of `PROGRESS.md`.
2. **Read first.** The AI agent reads `CLAUDE.md`, the GDD section and the newest progress entries.
3. **Build it.** Systems in C++, numbers in data assets (`DA_*`), levels and assets by repeatable scripts (`Tools/Env`, `Tools/Content`).
4. **Test it in the editor.** About 60 test scripts in `Tools/Tests` cover the systems; bots play Chapters 1 to 4 with real input.
5. **Look at it.** Screenshots or a film of the running game, compared with the references. A green test is not enough.
6. **Write and share.** Entry in `PROGRESS.md`, long bugs in `debug.md`, traps in `CLAUDE.md`, commit `[Name] area: what changed`, push.
7. **Play it.** A person plays, and the findings start the next round.

## 5. How an asset gets into the game

| Asset | Way | Document |
|---|---|---|
| Characters | Brief, Tripo model and rig, import script, animation retarget, check in play | [art/ART_PIPELINE.md](art/ART_PIPELINE.md) |
| Weapons, arms, Kolos, chapter kits | Blender by script (`Tools/Content/Models`), import script, hard-surface material | PROGRESS of 22. and 23.12.2026 |
| Levels | Paper layout, grey box, play bot, dressing, light, borders, play bot again | [levels/](levels/) |
| Sound | Recordings (CC0) or ElevenLabs, mix script, import script, loudness check | `ThirdPartyLicenses/` |
| Voices | Lines from the GDD, ElevenLabs, mastering | `ThirdPartyLicenses/ElevenLabs_VO.md` |

## 6. AI agents

| Part | What we use it for |
|---|---|
| **Claude Code** | Writes code and scripts, runs builds and tests, keeps the documents up to date |
| **Context files** | `CLAUDE.md` (rules and known traps), `GDD.md`, `design.md`, `PROGRESS.md`, `debug.md`, this file |
| **MCP and VibeUE** | Connects Claude to the Unreal editor (`.mcp.json`): Python in the editor, play in editor, screenshots |
| **Skills** | The Unreal skills that come with VibeUE; on Nebil's computer also skills for level design, game feel and shooters; on Emrecan's computer his own skills `my-workflow`, `ue-git-collab`, `ue-packaging-release` and `ui-hud-kit` |
| **Tripo, ElevenLabs, Blender** | Characters, voices and sounds, own models |

## 7. Package

Close the editor and run `RunUAT.bat BuildCookRun` for Win64 Shipping (command in the README). Before that: build the editor and the game
target on a clean tree, run the suites that the change touches. After it: start the package, open the menu and all four chapters.

## 8. Still open

- 32 decorative rocks in Chapter 2 have no mesh when the level was saved on a computer without the Frostscape pack.
- Not tested: gamepad, DLSS, a full play-through by a person inside the package.
- Some committed sounds contain layers from Lyra and have to be replaced (`ThirdPartyLicenses/CC0_Sounds.md`).
