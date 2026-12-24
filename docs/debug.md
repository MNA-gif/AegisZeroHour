# Debug log (newest on top)

## 23.12.2026 · Karahan · Left arm burns white while shooting, only in the package
- **When I:** fired fast in the first packaged game.
- **I expected:** the same picture as in the editor.
- **But:** the left arm turned white at every shot. The slow-motion films made in the editor had not shown it.
- **Cause:** the light of the muzzle flash stood a few centimetres from the left hand. Light falls off with the square of the distance, so the hand got far too much of it.
- **The fix:** in first person the light stands 110 cm ahead of the muzzle (`AegisShotFX::Muzzle`).
- **Did it work?** Yes: checked in the Shipping package at normal speed, the arm keeps its colour and the walls still light up.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `61a16b0`.

## 23.12.2026 · Karahan · Effect data disappears in the package
- **When I:** tested the new effects in the packaged game.
- **I expected:** the looks from the effect data asset, as in the editor.
- **But:** the data asset was removed from memory at every garbage collection.
- **Cause:** only a soft pointer in the project settings named the asset, and that does not keep it alive. The editor holds loaded assets itself, so play in editor hides the mistake.
- **The fix:** the effect actor holds the asset in a `UPROPERTY` as long as the level runs (`AAegisPuffFX::Looks`).
- **Did it work?** Yes: checked in the package.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `61a16b0`.

## 23.12.2026 · Karahan · The shotgun teleports the player backwards
- **When I:** fired the Breacher while moving.
- **I expected:** recoil in the view and the weapon only.
- **But:** the player was thrown back.
- **My prompt:** "pompalıda ateş ederken hareket halindeysek bizi geriye ışınlıyor bu hata çözülsün."
- **Cause:** the hit stop changed the player's own time scale in the middle of a frame, so one movement step counted 20 times.
- **The fix:** time scales change only between frames, through one function (`AAegisPlayerCharacter::SetOwnTimeScale`).
- **Did it work?** Yes: new suite `recoil` 8/8.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `b7bc464`.

## 23.12.2026 · Karahan · A checkpoint does not bring the chapter back
- **When I:** died and came back at a checkpoint.
- **I expected:** the chapter as it was at the checkpoint.
- **But:** enemies killed after the checkpoint stayed dead, and the game went on behind the death screen.
- **My prompt:** "checkpointe dönmek gerçek anlamda checkpointe döndürmüyor öldürdüğümüz düşmanlar vs hala ölü haldeler"
- **Cause:** only the player was put back; arenas, doors, puzzles and enemies kept their state.
- **The fix:** the save holds the state of every arena, door, terminal, pickup, puzzle and placed enemy (`IAegisProgress`). After death the level is loaded again and put into that state. Death slows the world down and then pauses it.
- **Did it work?** Yes: `checkpoint` 14/14, `death` 8/8.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `a164ba0`.

## 23.12.2026 · Emrecan · main does not compile after a pull, and no package could be made
- **When I:** pulled `d894f97` and built the editor, then the Shipping game target.
- **I expected:** `Result: Succeeded` for both.
- **But:** the editor stopped with C2084 (`Ease` already has a body, `AegisSeraphimMoves.cpp`), the game target with C2039 (`GetComponent` is not a member of `ADirectionalLight`, `AegisSkyShift.cpp`).
- **Cause:** (1) `AegisSeraphim.cpp` and `AegisSeraphimMoves.cpp` both had an `Ease(float)` in their anonymous namespace. A unity build puts them into one file. Files that git sees as changed are compiled alone, so it worked on the computer they were written on. (2) `ADirectionalLight::GetComponent` exists only with editor data.
- **The fix:** `MoveEase` in the moves file, `GetLightComponent()` in the sky shift. `LeftPad` of the two menu files had the same risk: now `PausePad`.
- **Did it work?** Yes: editor (Development) and game (Shipping) both build; `bosses` 34/34.

## 23.12.2026 · Emrecan · Emre stands next to the downed player and does not revive
- **When I:** ran the `ch3` suite after the greatsword work.
- **I expected:** Emre at the server terminal within 12 s.
- **But:** he needed more than 25 s, twice in a row.
- **Log (own probe):** `emre 29089 150 v 0 REVIVE ... player 29250 150` for 20 s: 161 cm away, `ReviveReach` is 160.
- **Cause:** the walk aimed at a point 90 cm from the player, and a move ends up to 75 cm before its goal (acceptance 40 + capsule), so he could come to rest outside the reach.
- **The fix:** `AAegisCompanion::UpdateRevive` aims 40 cm from the player, and he also revives when he has come to rest within 1.5 x the reach.
- **Did it work?** Yes: six falls from six directions and 161-1200 cm, revived after 2.5-3.9 s each; emre 29/29, ch3 45/45, ch3play 9/9.

## 22.12.2026 · Karahan · Chapter 3 begins 12 m under the desert
- **When I:** came into Chapter 3 from Chapter 2.
- **I expected:** to stand in the camp.
- **But:** the player fell out of the map. PlayerStart, checkpoint 1, Emre and the whole camp stood 12 m under the ground. The test suite was green.
- **Cause:** (1) the build script measured the ground with a trace through the world, and that does not see actors spawned in the same run. It hit nothing and used height 0. (2) The suite started at a position written by hand, not at the PlayerStart.
- **The fix:** the script asks the ground mesh itself. The Chapter 3 suites start at the level's own PlayerStart and check that the start, the bench and every checkpoint stand on free ground.
- **Did it work?** Yes: `ch3` 45/45, `edges3` 4/4, the bot walks from the camp through both arenas.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `ca429b1`.

## 22.12.2026 · Karahan · Dead bodies hang in the air or jump up
- **When I:** killed enemies, above all in Chrono-Reflex.
- **I expected:** bodies that fall and stay down.
- **But:** some hung in the air, others lay on the ground and then jumped back up.
- **My prompt:** "ragdoll bazı durumlarda havada asılı kalıyor yerdeyken kapanmıyor ragdoll fiziği, veya kapandıktan sonra havaya ışınlanıyor"
- **Measured:** a body falling with 195 cm/s left one step with 813 cm/s upwards.
- **Cause:** (1) in slowed time the physics solver threw a falling body upwards. (2) The freeze after 3 s put the bones back into the animation pose.
- **The fix:** `UAegisActiveRagdollComponent`: a body may only lose speed or fall, and it goes to sleep on the ground instead of being frozen.
- **Did it work?** Yes: new suite `ragdoll` 12/12 (8 bodies at normal speed, 8 in slowed time).
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `371df0d`.

## 22.12.2026 · Emrecan · Crash on the way from Chapter 1 to Chapter 2 (`-game`)
- **When I:** played with `UnrealEditor.exe <project> -game` and finished Chapter 1.
- **I expected:** Chapter 2 to load.
- **But:** the game closed with the Unreal crash window, every time.
- **Output Log:** `EXCEPTION_ACCESS_VIOLATION reading address 0x0000000000000000`, UnrealEd <- Engine <- `UAnimSequence::PostLoad` <- `UEngine::LoadMap`. The addresses match `UEditorEngine::BeginTransaction` and `USkeleton::AccumulateCurveMetaData` in the DLL export tables.
- **Cause:** `UAnimCurveMetaData::AddCurveMetaData` calls `GEditor->BeginTransaction` without a null check, and GEditor is null in `-game`. It runs when an animation has material / morph curves its skeleton does not know. Three retargeted clips (Frost `Emote_Master_ShieldBang_T3_Tripo`, Haddad `Death_Tripo`, SandClaw `Death_A_Tripo`) added 18 curves to `SK_Ch1_Fedai_Skeleton` on every load.
- **My prompt:** "oyun hata veriyor 2. bölüme geçerken kapatıyor kendini".
- **The fix:** `Tools/Setup/fix_skeleton_curves.py` loads every animation in the editor and saves the skeletons that got new curves. The first try saved only the Paragon skeletons and changed nothing: measure which skeleton grows, do not guess.
- **Did it work?** Yes: the second run of the script saves 0 skeletons, Chapter 1 -> 2 and 2 -> 3 load and keep running. PIE never crashed on this, because GEditor exists there.

## 20.12.2026 · Nebil · Accessibility game speed lost after the first kill
- **When I:** checked the project against the game-feel skill ("one owner of game speed, restore the speed that was there before").
- **I expected:** the GDD §13 game speed option (50-100 %) to slow the whole game.
- **But:**
  - It was applied only when the slider moved in the menu: a level load started at 1.0.
  - The first kill hit-stop and every Chrono-Reflex end set the world back to 1.0 (`SetGlobalTimeDilation(this, 1.f)`).
  - `GetEffectiveGameSpeed` read the difficulty data without a null check.
- **My prompt:** "bu skillere göre yaptığımız her şeyi bi düzenle" → items 1, 2, 5, 7.
- **The fix:**
  - `UAegisAccessibilityLibrary::SetWorldTimeScale(ctx, effect)` is now the one place that writes the world dilation: game speed × effect.
  - Hit-stop, Chrono and `ApplyGameSpeed` go through it, and the player applies the game speed at BeginPlay.
- **Did it work?** Yes: `test_fps` measured the dilation at each step:

  | When | Dilation |
  |---|---|
  | Game speed applied | 0.70 |
  | During the hit-stop | 0.028 |
  | After the hit-stop | 0.70 |
  | Chrono on | 0.175 |
  | After Chrono | 0.70 |

  `chrono` 19/19, `feel` 11/11 and `access` 11/11 still pass.

## 20.12.2026 · Nebil · Warden Frost dies to one bullet / before the fight
- **When I:** let the ch2play bot play the Frost yard (plates on the boss since 1e9863e).
- **I expected:** Frost (4000 hp) to be a 3-phase fight after all three laser terminals are hacked.
- **But:** a damage hook logged one Wraith hit of 4752.8 just after "plate ChestFront broke, weak point open": Frost died in 1 s. After that fix he still died during the laser phase: he walked out through the first open strip.
- **Output Log:** `BP_Boss_Frost_C_1 plate ChestFront broke, weak point open` then `killed by BP_AegisPlayer_C_0` 0.07 s later.
- **My prompt:** play the game like a human, clear the chapters, fix what you find.
- **The fix:** `ProcessPelletHit` uses the one-hit weak point (`bWeakPointKills`) only for non-bosses; bosses take x2. `AAegisFrostArena` holds Frost behind the laser line with a 0 damage multiplier until `LaserGrid->IsFullyOpen()`.
- **Did it work?** Yes: 0 hits on Frost before the grid fell, then beaten by shooting in 26 s, report opened at the exit.

## 16.12.2026 · Kartal · Player cannot move after New Game from the main menu
- **When I:** chose New Game -> Operator in the main menu (PIE) and Ch1 loaded.
- **I expected:** the player to move and jump with the keyboard and mouse.
- **But:** the player stood still; a SpaceBar key sent to the viewport did nothing (z stayed 1290.15, velocity 0).
- **Output Log:** nothing (no warning or error).
- **My prompt:** build the main menu, title screens and menus professionally, on the game's theme.
- **The fix:** `FInputModeUIOnly` (set by the menu controller) turns on IgnoreInput and NoCapture on the game viewport, and those stay after the level changes because the gameplay controller never sets an input mode. `AAegisMenuPlayerController::EndPlay` now sets `FInputModeGameOnly` and hides the cursor.
- **Did it work?** Yes: after the rebuild the same SpaceBar key made the player jump (z 1290 -> 1387, velocity 267).

## 16.12.2026 · Kartal · Editor MCP dead after a restart (port 8000 taken)
- **When I:** killed the editor (SIGTERM) while PIE was running, built, and started it again.
- **I expected:** the new editor to answer MCP calls at 127.0.0.1:8000.
- **But:** every MCP call hung (no answer, no error); the editor itself was fine.
- **Output Log:** old editor crash in `UAssetEditorSubsystem::FindEditorsForAssetAndSubObjects` <- `UEditorEngine::EndPlayMap` during shutdown; `lsof -iTCP:8000` showed `CrashReportClient` (of the old editor) listening on port 8000.
- **My prompt:** "test et sorunsuz calissin yeter".
- **The fix:** close the crash reporter (`kill <pid>`), restart the editor. Always stop PIE before closing the editor.
- **Did it work?** Yes: the new editor listened on 8000 and the PIE tests ran.

## 16.12.2026 · Kartal · Pause key handled only by polling
- **When I:** opened the pause menu with P and pressed P / Esc again.
- **I expected:** the menu to close.
- **But:** it stayed open: the menu had Slate focus, so `WasInputKeyJustPressed` on the player controller never saw the key (and Esc stops PIE in the editor).
- **The fix:** an `IInputProcessor` registered by `UAegisInGameUISubsystem` sees every key before focus routing; menus also take focus back when they lose it.
- **Did it work?** Yes: Esc and P open and close the menu in PIE, and the player can jump after Resume.

## 13.12.2026 · Karahan · Bullets stop in the air in front of the boss
- **When I:** ran the Chapter 1 tests, boss fight on the pier.
- **I expected:** shots and enemy sight to go through the checkpoint box.
- **But:** both stopped at the invisible box.
- **Cause:** the engine's collision profile `OverlapOnlyPawn` still blocks the Visibility channel, and weapons and sight use that channel.
- **The fix:** `AAegisCheckpoint` ignores every channel, only pawns overlap.
- **Did it work?** Yes: `ch1play` 5/5 from the bridge to the helipad.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `8a43f6e`.
