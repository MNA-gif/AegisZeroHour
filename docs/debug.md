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

## 23.12.2026 · Karahan · Enemies appear in front of the player or stay in dead ends
- **When I:** fought in the arenas.
- **I expected:** enemies to come from out of sight and to reach the player.
- **But:** some appeared before the player's eyes, others stood in narrow places nobody could see.
- **My prompt:** "bazı düşmanlar gözümüzün önünde spawn oluyor veya çok dar bir alana giriyorlar asla göremiyoruz spawn noktalarınıda çöz."
- **Cause:** a spawn point was used without asking whether the player sees it and whether a way leads out of it. Six points have no way into their arena.
- **The fix:** a point must be out of sight, far enough away, with room and a way to the player; else a free place behind cover is used, else the enemy waits. Enemies that are stuck out of reach and sight are moved.
- **Did it work?** Yes: new suites `spawns1` 10/10, `spawns2` 10/10, `spawns3` 8/8, `spawns4` 8/8.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `b7bc464`.

## 23.12.2026 · Karahan · Chapter 3: stairs nobody can climb, floors that shake the view
- **When I:** walked through the dig and the temple.
- **I expected:** to walk up the towers and the temple stairs.
- **But:** the tower stairs could not be climbed, the player got stuck on the last temple step, and the view bounced on uneven floors.
- **My prompt:** "etraftaki kulelerdeki merdivenler ters üstüne çıkamıyoruz, tapınaktaki merdivenlerin son basamağına takılıyoruz, bazı zeminler şekilli ve yürürken karakter yukarı aşağı ediyor"
- **Cause:** the tower stairs stood the wrong way round, the last temple step had an edge, and the collision of the floors followed every stone.
- **The fix:** stairs turned, last step flat, flat collision under floors that keep their look, the camera eases over an edge.
- **Did it work?** Yes: `ch3play` 9/9 in two runs, no stuck spot.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `e9cf0b0`.

## 23.12.2026 · Karahan · Red and blue lights of the main menu are swapped
- **When I:** looked at Kaelen's new armour in the menu.
- **I expected:** the light colours written in the script.
- **But:** red lamps were blue and blue ones red.
- **Cause:** `unreal.Color(a, b, c)` takes its values in the order blue, green, red.
- **The fix:** always name them: `unreal.Color(r=, g=, b=, a=)`.
- **Did it work?** Yes: checked in screenshots.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `3a998bb`.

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

## 22.12.2026 · Karahan · Arms shake while running, and aiming looks into the weapon
- **When I:** ran with a weapon and aimed with the right mouse button.
- **I expected:** steady arms and a view through the sight.
- **But:** the arms went up and down 7 times a second, and the camera sat inside the receiver of the rifle.
- **Cause:** (1) the walk movement of the arms followed the stride, which is very short at running speed. (2) The eye point of the rifle was its front post, ahead of the red dot sight.
- **The fix:** the movement is limited to 1.25 cycles per second (`BobMaxRate`), the camera shake is smooth noise, the eye stands 26-27 cm behind the sight.
- **Did it work?** Yes: fast shake of the hand 0.33 cm before, 0.03 cm after; `feel` 11/11, `fparms` 27/27.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `2922b6a`.

## 22.12.2026 · Karahan · Executed enemies fly 5 to 7 m into the air
- **When I:** killed an enemy with one of the new moves on the floor.
- **I expected:** the body to stay there.
- **But:** it shot up 5-7 m.
- **Cause:** the body started a few centimetres inside the floor, and the physics solver pushed it out with great force.
- **The fix:** the body is lifted out first and goes limp; in the first physics steps it may not get faster than the death pushed it.
- **Did it work?** Yes: `glory` 105/105 with a new check that the body stays on the floor, `ragdoll` 12/12.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `b440ee0`.

## 22.12.2026 · Karahan · Test runner crashes the editor and fills the memory
- **When I:** ran several test suites one after the other.
- **I expected:** one suite to end before the next one starts.
- **But:** two editor crashes, and once 49 GB of memory in use.
- **Cause:** loading a level lets the editor's interface run. That called `run_suites.py` again from inside `load_level`, and it saved the level and started play in the middle of the load.
- **The fix:** the runner refuses to be called again while it is working (`busy`).
- **Did it work?** Yes: the following runs of all listed suites ended normally.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `2b516ff`.

## 22.12.2026 · Karahan · Dead bodies keep moving on the ground
- **When I:** killed enemies and looked at the bodies.
- **I expected:** bodies that come to rest.
- **But:** they kept twitching and creeping over the floor.
- **My prompt:** "ragdollar öldükten sonra yerde breakdance yapıyor"
- **Cause:** the limbs of one body collided with each other and pushed each other on without end.
- **The fix:** the limbs of a body ignore physics bodies.
- **Did it work?** Yes: at rest after about 1.2 s, `gore` 19/19.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `6f0a111`.

## 22.12.2026 · Emrecan · Crash on the way from Chapter 1 to Chapter 2 (`-game`)
- **When I:** played with `UnrealEditor.exe <project> -game` and finished Chapter 1.
- **I expected:** Chapter 2 to load.
- **But:** the game closed with the Unreal crash window, every time.
- **Output Log:** `EXCEPTION_ACCESS_VIOLATION reading address 0x0000000000000000`, UnrealEd <- Engine <- `UAnimSequence::PostLoad` <- `UEngine::LoadMap`. The addresses match `UEditorEngine::BeginTransaction` and `USkeleton::AccumulateCurveMetaData` in the DLL export tables.
- **Cause:** `UAnimCurveMetaData::AddCurveMetaData` calls `GEditor->BeginTransaction` without a null check, and GEditor is null in `-game`. It runs when an animation has material / morph curves its skeleton does not know. Three retargeted clips (Frost `Emote_Master_ShieldBang_T3_Tripo`, Haddad `Death_Tripo`, SandClaw `Death_A_Tripo`) added 18 curves to `SK_Ch1_Fedai_Skeleton` on every load.
- **My prompt:** "oyun hata veriyor 2. bölüme geçerken kapatıyor kendini".
- **The fix:** `Tools/Setup/fix_skeleton_curves.py` loads every animation in the editor and saves the skeletons that got new curves. The first try saved only the Paragon skeletons and changed nothing: measure which skeleton grows, do not guess.
- **Did it work?** Yes: the second run of the script saves 0 skeletons, Chapter 1 -> 2 and 2 -> 3 load and keep running. PIE never crashed on this, because GEditor exists there.

## 22.12.2026 · Emrecan · The packaged game would have had no chapters
- **When I:** checked the packaging settings before the first package.
- **I expected:** the menu and every chapter to be cooked.
- **But:** the chapter maps were not on any list, and the cook commandlet ended with exit code 1.
- **Cause:** one always-cook folder in `DefaultGame.ini` switches off "cook everything", and no maps were listed. The GameFeatures plugin had no `GameFeatureData` rule, which counts as a cook error.
- **The fix:** menu and chapters in `MapsToCook`, folders of assets loaded by path in `DirectoriesToAlwaysCook`, the missing rule added. A new chapter map must be added there.
- **Did it work?:** The settings were in before the first package; the Shipping packages of 23. and 24.12. were made on other computers of the team and open the menu.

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

## 17.12.2026 · Emrecan · Death sends the player into the void or leaves him dead
- **When I:** read the code and the levels of Chapters 1 and 2 from start to end.
- **I expected:** a respawn at the last safe place.
- **But:** dying before the first checkpoint left the player dead for good, a death in Chapter 2 used the coordinates of Chapter 1, and a fall off the world never ended.
- **Cause:** the death handler was bound only when a checkpoint was touched, and the save subsystem outlives the map, so the old checkpoint came along.
- **The fix:** `UAegisSaveSubsystem::BeginLevel` binds the handler in every map, a checkpoint remembers its map, `FellOutOfWorld` counts as a death, KillZ set on both maps.
- **Did it work?:** Yes: suite `ch1story` checks death without a checkpoint and KillZ, 7/7.

## 17.12.2026 · Emrecan · Weapons are gone in the next chapter
- **When I:** followed the way from Chapter 1 into Chapter 2 in the same check.
- **I expected:** to keep my weapons.
- **But:** every map started with the Wraith only, and nobody ever got the Breacher or the Kodiak.
- **Cause:** the chapter exit carried nothing over, and no boss dropped his weapon.
- **The fix:** the exit carries weapons, ammunition, health and armour; `AAegisWeaponPickup` puts the Breacher on the jetty after Malik and the Kodiak in Frost's armoury.
- **Did it work?:** Yes: carry-over checked in `ch1story` 7/7, the Kodiak in `ch2` 28/28.

## 17.12.2026 · Emrecan · Emre disappears and no terminal can be hacked
- **When I:** checked what Emre does when the player falls off the level.
- **I expected:** Emre to come back with the player.
- **But:** he was destroyed. Without him no hack terminal works, so the chapter could not be finished.
- **Cause:** his catch-up teleport put him behind the falling player, below KillZ.
- **The fix:** he only catches up to a player on the ground and onto the navmesh, and comes back next to the player if he ever falls out.
- **Did it work?:** The suite `emre` passed after it, 19/19; it has no check for this fall.

## 17.12.2026 · Emrecan · Chapter 2 events are silent after an editor restart
- **When I:** checked the Chapter 2 sounds after a restart of the editor.
- **I expected:** the sounds of ice, nitrogen, laser and door.
- **But:** five sounds were missing on the disk.
- **Cause:** `setup_ch2_mechanics.py` imported them with `save = False`, so they existed only in memory.
- **The fix:** imported again and saved; the script saves every sound now.
- **Did it work?:** Yes: `ch2` checks that all Chapter 2 sounds exist, 36/36.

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

## 15.12.2026 · Emrecan · Every Tripo model is grey in the game
- **When I:** looked at the imported characters and props in the level.
- **I expected:** their own textures.
- **But:** all of them were grey or had the grid material.
- **Cause:** (1) `M_TripoPBR` did not compile: its texture parameters had no default texture of the right sampler type. (2) `SkeletalMesh.materials` returns copies in Python, so setting a slot on them changed nothing.
- **The fix:** `fix_tripo_materials.py` builds `M_TripoPBR_v2` with correct defaults, and gives every mesh its own `MI_<Name>` through a new material list.
- **Did it work?:** Yes, after the script ran in the editor: the models have their textures in the game.

## 13.12.2026 · Karahan · Bullets stop in the air in front of the boss
- **When I:** ran the Chapter 1 tests, boss fight on the pier.
- **I expected:** shots and enemy sight to go through the checkpoint box.
- **But:** both stopped at the invisible box.
- **Cause:** the engine's collision profile `OverlapOnlyPawn` still blocks the Visibility channel, and weapons and sight use that channel.
- **The fix:** `AAegisCheckpoint` ignores every channel, only pawns overlap.
- **Did it work?** Yes: `ch1play` 5/5 from the bridge to the helipad.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `8a43f6e`.

## 13.12.2026 · Karahan · The weapon stays silent after a glory kill
- **When I:** kept the fire button pressed through a glory kill.
- **I expected:** the weapon to fire again when the move is over.
- **But:** it fired only after the button was released and pressed again.
- **Cause:** a press during the move is ignored on purpose, and nothing asked afterwards whether the button is still down.
- **The fix:** `Input_FireHeld` starts the fire again when the button is still down after the move.
- **Did it work?** Yes: `glory` 53/53 with one new case.
- **Written down:** 24.12.2026, from the PROGRESS entry of that day and commit `8a43f6e`.
