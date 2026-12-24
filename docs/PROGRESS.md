# Progress (newest on top)

Format per entry: date · name · Done / Next / Problems.

---

## OPEN LIST (Karahan, 23.12.2026 request, GDD §21) — work top to bottom, one commit + push each, no questions to the user

1. [done] Checkpoint brings the chapter back to that moment, death stops the world (§21.1)
2. [done] Shotgun recoil teleport, spawns in sight / in dead ends, pistol + sword + ammo crates removed (§21.2)
3. [done] First-person hands: new armoured arms, new hold (§21.3)
4. [done] Five new weapon models with moving parts, red dots, right click aims everywhere, inspect moves (§21.4)
5. [done] Kaelen's model sharpened (§21.5), glory kills slower + new ones + no repeats (§21.6)
6. [done] Emre: locomotion animations, EMP rescue with the hand, enemy marker (§21.7)
7. [done] Chapter 3 boss KOLOS (§21.9)
8. [done] Signatures of Malik, Frost, the twins, Vural (§21.8)
9. [done] Final boss SERAPHIM (§21.10)
10. [done] Chapter 1 rebuilt surroundings, helipad container (§21.11)
11. [done] Chapter 2 and 3 filled, stairs, floors, new light puzzle, Heatwave_Front (§21.11)
12. [done] Chapter 4 atmosphere, boat scene ship + sea, Chapter 3 -> 4 scene (§21.11)
13. [done] HUD made new: Crysis style, panels in perspective, they lag behind the camera (§21.12, added by Karahan during the work)
14. [done] §21.12: loot message, main menu executions, loading screen, intro sounds, last plain-text UI [done]; effects [done]
15. [done] All suites, play every chapter, first package, final pass

Finished before: the 21.12.2026 list (GDD §18) and the 22.12.2026 list (GDD §19). Left for Karahan: accept the NVIDIA licence (`Tools/Setup/install_dlss.ps1`), then test DLSS.

---

## 24.12.2026 (3) · Emrecan · Context files checked for the hand-in
**Done:** six bugs of 15., 17. and 22.12. that stood only in this log are in `debug.md` now. The production pipeline has the Git names, the missing commits and Emrecan's skills. The VibeUE guide stood twice in `CLAUDE.md`, now once.
**Tested:** every link and every commit number in the documents; no change to the game.
**Next:** slides, build and video for the upload.

## 24.12.2026 (2) · Karahan · Documents for the hand-in
**Done:** `docs/design.md` and `docs/production_pipeline.md` put together from the GDD, the art documents, this log and the Git history. Fifteen bugs of 13., 22. and 23.12.2026 that stood only in this log are in `docs/debug.md` now. The production pipeline names the commits and progress entries of every member. Readme lists the new files.
**Tested:** links and dates checked against the files and commits; no change to the game.
**Next:** slides, video, build.

## 24.12.2026 · Nebil · Nebil's list: Emre's body and chatter, cutscene fixes
**Done**
- Emre has a new body: Fab pack Survival Character (not in the repository, see README), built onto his own skeleton by `Tools/Content/make_emre_survival.py`; `init_unreal.py` makes it on every computer that has the pack, without the pack he keeps `SK_Emre`.
- Emre only speaks to mark a dangerous enemy, to help the player and in the story. Jokes, cheering, reload, kill and "you are hurt" lines are out of the code. His barks never talk over somebody, a story line cuts them off (`PushBark`).
- Malik's death scene: he lay 10 cm deep in the deck. The locomotion anim kept his feet planted while he was lying; a clip with the curve `FullBody` now owns the legs too. New clip `A_Malik_Dying`, and `RestOnFloor` keeps every part above the floor.
- Message at the end of Chapter 1 ("Yemi yuttular..."): a key sound per typed letter (10 variations) and a confirmation when it is sent, both ElevenLabs. New `SentSound` / `SentVolume` in `DA_HelipadScene_Ch1`; `Tools/Content/make_message_sfx.py`, `setup_message_sound.py`; check in suite `ch1story`.
- Vektor and ARC-9 have energy-weapon sounds (ElevenLabs): three shots each, cell out / in, charge-up at the end of the reload, empty click. The gunpowder shots and tails are out. `make_energy_weapon_sfx.py`, `setup_energy_weapon_sound.py`.
- Every chapter has a workbench at the start and one before the boss: new in Chapter 3 (records room, just before the door to Kolos) and Chapter 4 (corridor before the theatre, so before the first bosses, the twins; it replaces the garden bench, a gray cube sunk into the flower bed). The start benches of both chapters have the real bench model now. `add_boss_benches.py`.
- Ch4 rotunda, Vural throws Emre: 5 new ElevenLabs sounds (shield on, shield burst, grab, throw, landing) replace the old mixes (`make_vural_shield_sfx.py`, `setup_vural_shield_sound.py`). Emre chokes in his own voice while he is held (`make_emre_choke.py`).
- Shipping package (2.8 GB, `BuildCookRun -clientconfig=Shipping`, 6.5 min): menu opens; a Development package from the same cook opened all four chapters for about 1 min each without a crash or a missing asset. Four `static UObject*` assets (armour chips, gibs, power strips) are loaded normally now: garbage collection could free them on a chapter change.
- The crackling explosion on a killing shot is gone: Lyra's "robot destroyed" played on every kill and four times at once when a shotgun hit broke all armor plates. Now a short body thump with a bone crack (`SFX_Kill`) and one metal break at a time (`SFX_PlateBreak`). `make_kill_sfx.py`, `setup_kill_sound.py`.
- The Breacher kicks harder: view climb 2.6 -> 4.4 degrees (80 % settles back), model kick 5.5 -> 11 cm and 6.5 -> 11 degrees, slower return.
- First-person weapons are held 6 cm lower (`ViewOffset` of the five weapons, `setup_weapons.py`); aiming is unchanged.
- Ending of Chapter 4: the helicopter on the terrace has its main rotor and tail fan now (standing still; `L_Ch4_NeonAbattoir`, `build_ch4_scenes.py`).
- Chapter 1 helicopter: closed cabin with black see-through windows, as in the original model. The side walls and windows face inwards in the file, so the near wall was never drawn and the cabin looked open: hull and glass are two-sided now, new `M_MH6_Glass` (`Tools/Content/setup_mh6_materials.py`; run it once on every computer that has the MH-6 meshes).
- Chapter 4: Nano Repair Drone and Angel Relay (the women) stand on the floor instead of hovering 90 cm above it.
- Chapter 4: Vural's scene always runs before the fight, also when the player walks around its trigger.
- Cutscenes: rain and wind fade out while a scene runs, the wind beats and the sea loop are gone.
- Chapter 4 drone: the ascension scene started an elevator hum and two wind loops, Vural's scene three heartbeats, and nothing ever stopped them, so they lay under the whole chapter. A looping sound of a scene now plays once and ends with the scene; hum and wind are out of the ascension scene.
- Fingers: 73 clips (scenes, bosses, enemies, locomotion) had fingers bent backwards, now a natural half-closed hand (`fix_fingers.py`). Main menu executions: the five `A_Menu_*_K` clips of the suit made again with the right finger direction (`setup_menu_show.py`).
- Ending: Emre and Kaelen no longer go through each other, the arm lies behind the neck.
**Tested**
- Suites, 0 failed in the last run: emre 37 (new: quiet in a plain fight, a Glass Cannon is called out and marked), voice 13, variants 20, bossdeath 10, bossintro 10, bosses 34, glory 143, takedown 10, checkpoint 14, hud 20, ch1story 11, ch1 41, ch2 42, ch3 61, kolos 25, spawns4 8, edges4 4, ch4end 18, ch4play 18 (the bot plays Chapter 4 to the end), death 8, gore 25, ragdoll 12, glasscannon 20, support 17. After the last sound change only ch4play and ch4end were run again.
- Malik lying: pelvis 21 cm above the deck (it was -10). Volumes with `au.DumpActiveSounds`: rain 0.19 -> 0.0006 in the helicopter ride, no loop left after the scenes of Chapter 4.
- Pictures: Malik, helicopter and cabin, Vural, ending, Emre with his rifle, both women.
**Not tested**
- The mix judged by ear; play-tests of Chapters 1-3 by the bot; a package; a computer without the Survival Character pack.
**Problems**
- Techno Priest (Chapter 3) still hovers 90 cm above the floor: the request named only the last chapter.
- `ch1story` measures the rotor by its sound: it needs a sound output on the computer and an editor that is not muted in the background.
**Next**
- Nebil plays the changed scenes. Optimisation (same picture, no frame cap) is measured but not started.

## 23.12.2026 (19) · Karahan · Readme: team areas, list of documents, setup
**Done:** areas of the team brought up to date, every document listed with a link, setup without packs that are no longer needed, controls, Chapter 4, package command.
**Problems:** the 32 rocks in the tunnels and the turbine pit of Chapter 2 have no mesh again (level saved on a PC without Frostscape on 23.12.2026). They are decoration without collision.
**Next:** give these rocks a mesh of our own Arctic kit, then no PC needs Frostscape.

## 23.12.2026 (18) · Karahan · Final pass: every suite, every chapter, first package (GDD §21)
**Done**
- First packaged game. It showed two things the editor hid: the muzzle light burnt the left arm white (the light now stands ahead of the hands), and the effect data was dropped from memory at every garbage collection (now held as long as the level runs).
- Review of the effect code: the flash and the gravity beam keep the player's time in Chrono-Reflex, thermal view skips dead bodies and warms Malik's head.
- Chapter 1: up to 32 shadowed lights per pixel (the engine warned about 16 on the screen); the frame time did not change.
- Public repository: the raw Paragon death clips are out of the current tree and are made on each computer by `init_unreal.py`; `Plugins/VibeUE` and `_to_delete` are ignored.
**Tested**
- Every suite passes in its last run. The bot plays Chapters 1, 2, 3 and 4 from start to end with real input: every arena, every boss, no stuck spot. After that came the changes above; the 12 suites they touch were run again, the four bot runs were not.
- Package: intro, menu, CONTINUE with an old save, NEW GAME, loading screens, all four chapters open and fire; HUD at 21:9 and 1440p.
**Problems**
- Lyra sound layers are still inside committed files (`SFX_Foot_*`, `SFX_Gore_*`, slam, chain, glory, see `CC0_Sounds.md`), and older commits still hold the Paragon clips. A public repository should not have them: replace the sounds, decide about the history.
- Source and licence of the three music files are not written down (`CC0_Sounds.md`).
- Not tested: gamepad, DLSS (licence), sound judged by ear, a whole play-through inside the package.
**Next**
- Karahan plays and writes down what feels wrong.

## 23.12.2026 (17) · Karahan · Effects made new (GDD §21.12)
**Done**
- One place for every look: `DA_ShotFX` (11 muzzles, 8 surfaces, 17 named bursts), drawn by the puff pool (`AegisShotFX`). Every shot, hit and blast has light, glow, particles, dust or smoke and a sound.
- Muzzle flash per weapon (star and side jets, violet and blue lightning, suppressed Wraith), for enemies by damage type and for Emre; tracers for all.
- Bullet impacts per surface with their own sounds (they were silent): dust plume along the shot, chips, sparks, splash. CC0 recordings, `make_impact_sfx.py`.
- Vektor: gravity wave as rings with lightning and torn-up dust, a beam while something is held, own sounds. ARC-9: real lightning, singularity with a disc and infalling light. Kodiak: modelled shock grenade.
- Barrel fire with torn flames, nitrogen burst and frozen steam as real volumes (`setup_mist.py`), dash / slide / double jump / glide bursts, prop breaks, EMP sparks.
- Thermal scope: the whole picture is a heat image (it was rectangles).
- Chapter 1: rain on the weapon is clear water (it looked like black holes), bench lamps no longer burn the weapon white.
**Tested**
- weapons 24, breacher 41, arsenal 17, mods 24, barrel 12, recoil 8, variants 20, emre 36, slam 17, glide 10, movement 31, feel 11, damage 11, hud 20, chrono 19, glasscannon 20, gpu 4, fps 10: all passed. gore 24 of 25, then 25 of 25 in a second run (one arm shot missed). enemy 16 of 17: the glory kill check still expected the old 1.1 s; the check is updated, the suite is run again in the final pass.
- Frame time with constant fire and three barrels at once: 16.7 to 17.2 ms on the test map, Chapter 1 and Chapter 2 (capped at 60 fps, so the headroom is not measured).
- Seen in play: test map, Chapter 1, Chapter 2. Not yet seen: effects in Chapters 3 and 4, new sounds by ear.
**Next**
- Open list 15: all suites, the play bots through every chapter, the bosses in their arenas, clean build and Shipping build.

## 23.12.2026 (16) · Karahan · No plain-text screens left (GDD §21.12)

- **In the world** (`AegisHUDScenes.cpp`, drawn like the Crysis panels): death screen with a heart line that stops and starts again, hack objective with parts and a ring over the terminal, boat scene visor, story cards, warning plate with hazard stripes, encrypted message window, boss finisher prompt, tags for the companion's mark. Long subtitles break into rows and stay between the corner panels. Key hints stay away while a cutscene owns the screen.
- **Menus** (`AegisMenuParts.h/.cpp`, new shared parts): cut-corner plates that draw their edge when they appear, 28 drawn line icons, info rows with bars, key caps instead of "[ENTER] SELECT", screen heads. Main menu, difficulty (values as bars), load, settings, pause, controls, quit dialogs and the chapter report all use them. The report shows the picture of its chapter, a ring that fills up to the grade, and medals with icons.
- **Fixed:** the entrance of a part started again in every frame below about 3 fps (menu entry invisible); engine focus rectangle around the menu entries.
- **Tested:** hud, controls, access, voice, economy, takedown, death, upgrade, emre, bossdeath, ch1story suites pass (153 checks); every screen photographed.
- **Not checked by eye:** Chapter 4 warning plate, finisher prompt in a real boss fight, HUD at 1440p and 21:9.

## 23.12.2026 (15) · Karahan · Main menu executions, loading screen (GDD §21.12)

- **Main menu:** Kaelen no longer stands there with empty hands. Four executions follow each other: helmet crushed, arm torn off and held up, lifted by the throat with the wrist blade, head as a trophy. Between them the lamps stutter and fail, lightning shows the next one. Data: `DA_MenuShow` (`UAegisMenuShowData`), clips and data from `Tools/Content/setup_menu_show.py`, actor `AAegisMenuShowcase`. With the violence filter on he stands alone.
- **Loading screen:** picture of the chapter (taken in the game, `Tools/Content/setup_loading_screens.py`), name, place, field notes that change, and a bar with the real progress. `UAegisFrontEndSubsystem::OpenMap` streams every asset the map needs in small groups (1300-1750 per chapter), opens the map, and holds the picture and the game until the frames run smoothly. Works in PIE too; the movie player draws the same widget while a packaged game opens the map.
- **Tested:** all four executions and the change between them filmed; loads of chapters 1-4 from the menu filmed and logged (bar moves all the time, 7-10 s in the editor).
- **Opening sounds:** the synthesiser is gone. `Tools/Content/make_intro_mix.py` mixes only recordings (CC0): rain, thunder, a heart, a clock, struck and stretched steel, cut to the times of the sequence, with 0.17 s of real silence before zero. New sounds for the failing lamps and the thunder of the menu. Checked by spectrogram and loudness (-13.6 LUFS, the old one had -13.7), **not by ear**.
- **Not tested yet:** loading screen in a packaged build.

## 23.12.2026 (14) · Karahan · Chapter 4: garden above the clouds, ride into the light (GDD §21.11)

- **Heaven kit** (`Tools/Content/Models/Heaven/build_heaven.py`, 25 meshes `SM_Hv_*`, materials `setup_heaven.py`, level script `Tools/Env/dress_ch4.py`): blossom trees, lawn, flower beds, rose arches, fountain with falling water, vines from the glass roof, urns, box trees, petals on the marble. Plants move in walking gusts. Butterflies, doves, drifting leaves, cloud puffs and light shafts are cards that their material moves (no tick).
- **Outside:** palace front with columns, domes and a golden sun, open golden lift shaft, marble base, twelve isles with waterfalls. The storm side of the tower is new too (fins, hundreds of lit windows, pipes, beacons).
- **"Ascension" scene** (45 s, `DA_Scene_Ch4_Ascension`): the lift in the storm, the tower, cloud swallows the cabin, out over the clouds in front of the sun, doors open, Emre and Kaelen walk into the garden. Choir: "Fantasy Choir 1" (CC0, Snabisch), its two swells sit on the break through the cloud and on the garden. `AAegisStoryScene` can now ride along with a cast member, carry lamps, call lightning and own a lift.
- **Sound:** birds and fountain from real recordings (CC0).
- **Tested:** scene filmed in real time from the step onto the lift; `ch4play` 17/18, the one failure was the bot waiting for the scene (start box is smaller now, checked again from the lift).

## 23.12.2026 (13) · Karahan · Chapter 2 filled, new boat and sea (GDD §21.11)

- **Facility kit for the cryo station** (`Tools/Content/Models/Arctic/build_facility.py`, 30 meshes `SM_FW_*`; level script `Tools/Env/dress_ch2.py`): chillers, pumps, dewars, cabinets, benches with samples, robot arms, pod cranes, turbine housings, fallen vents, icicles, a control room with a wall of screens. Tunnel, pod hall, turbine gallery, pod room, yard and control room are full now, the two dark halls are lit.
- **Walls** wear a new material (`M_ColdWall`): panels with ribs and screws, kick plate, colour stripe, run-off marks, glazed ice, frost that climbs from the floor.
- **Boat scene:** a new 20 m patrol boat with painted hull, real wheelhouse (screens, helm), radar arch and deck gear (`Models/Ocean/build_boat.py`), a new sea (waves, foam, wake, moon glitter), storm sky, bow spray, lightning that lights all of it. Shots look through the real windscreen.
- **Hold SPACE to skip** works the same in every scene (`FAegisHoldSkip`): boat, helipad ride, KOLOS, story scenes. The name card of the bosses is new, without the wide dark band.
- **Tested:** suites ch2 42/42, spawns2 10/10, edges2 4/4; boat scene filmed shot by shot; skip tried with a held key. `ch2play`: no stuck spot; the longest jump of the turbine gallery (9.3 m, the limit of jump + dash) is a metre shorter now, because the bot fell there.

## 23.12.2026 (12) · Karahan · HUD made new, Crysis style (GDD §21.12)

- **Panels in perspective** (`AegisHUDPanels.cpp`, `AegisHoloCanvas`): vitals left, weapon right, turned 23 degrees. They lag behind the camera with a spring, sink on a landing, shake and split into red / cyan on a hit. The crosshair stays fixed; "camera shake" in the settings makes it all calmer.
- **Vitals:** 20 cells with a trail of what was lost, armour plates that break off, red pulse at low health. **Weapon:** silhouette, one mark per round, falling cases, reload sweep, weapon list.
- **New drawings** for style rank, dash and Chrono, boss bars with phase notches, objectives, subtitles, key prompts that fill while held, upgrade banner, downed screen.
- **Loot card:** opening a cache shows icon, name and amount of what was won; so does a new weapon.
- **Font** Rajdhani (OFL) for the HUD and all menus. **Workbench pictures** are renders of the real weapon models (`render_cards.py`).
- **Tested:** films on the test map and in Chapter 3; suites hud 20/20, weapons 24/24, economy 9/9, takedown 10/10, upgrade 17/17. Still to look at: 1440p, 21:9, cost.

## 23.12.2026 (11) · Karahan · Chapter 3 filled, stairs and floors repaired, puzzle of light (GDD §21.11)

- **Own model kit for the dig** (`Tools/Content/Models/Desert/build_dig_world.py`, 34 meshes `SM_DW_*`; level script `Tools/Env/dress_ch3.py`): trucks, conveyors, gantries, cabins, tents, finds on tables, ruins, obelisks, a buried colossus, dead trees, cables, lamps. Camp, dig, temple and server hall are full now.
- **Watch towers** have stairs one can walk up (they stood the wrong way round), the last step of the temple stairs is flat, and stepping over an edge is eased for the camera.
- **Bumpy floors** keep their look, their collision is flat.
- **Puzzle of light:** three mirrors are turned by hand, the beam is reflected live and lights three eyes one after the other; a wrong angle shows where the light goes. Own sounds (`make_temple_sfx.py`).
- **`Heatwave_Front`** plays in the part of the storm, from the strongest gust to the shelter.
- **Tested:** `ch3play` 9/9 from the camp to the chapter report in two runs (seal hall, siege, KOLOS in 119 s, vault, boat), no stuck spot, 60 fps.

## 23.12.2026 · Emrecan · Newest main checked from start to end

**Fixed:** main did not compile after a clean pull, and the Shipping game target did not compile at all, so no package was possible (see debug.md). Tests of ch1story, ch2, loot and the Chapter 4 bot follow the new rules; the bot had a goal on top of the assembly line.

**Tested:** the play bots finished all four chapters (ch1play 5/5, ch2play 8/8, ch3play 9/9, ch4play 18/18, ch4end 18/18); all 21 suites run pass (bosses 34, glory 143, emre 36, ch1 41, ch2 42, ch3 59, kolos 25, checkpoint 14 and the smaller ones). `death` and `weapons` each failed once in the first run after a fresh pull and passed when repeated, cause not proven.

**Not tested:** a real package (only the Shipping compile), a playthrough by a person, sounds by ear.

**For the package:** make it on a computer that has the Fab packs: without them the MH-6 helicopter of Chapter 1 and the fire effects (Vefects, CinematicIndoorExplosion) are missing.

---

## 23.12.2026 (10) · Karahan · Chapter 1 stands in a working freight harbour (GDD §21.11)

- **Own model kit** (`Tools/Content/Models/Port/build_port_world.py`, `Tools/Content/build_port.py`, 38 meshes `SM_PW_*`): loco, wagons, goods sheds with platforms, steel railway bridge, gantries, container stacks, quay, tugs, tanks, silos, signal box, trucks, stacker, cars, goods.
- **The empty square under the bridge is a freight station:** two lit goods sheds, a train with a wagon one walks through, a signal box to climb, rubble of the torn bridge, four guards (two on patrol). The bridge goes on over the water.
- **Behind the walls:** container field with gantries, tank farm, sidings, silos, quays with ships; ships and tugs round the dry dock and the pier. Level script: `Tools/Env/place_ch1_port.py` (zones yard, around, dock, helipad, night).
- **Helipad:** the containers the helicopter flew into are gone; landing seen in play.
- **Night:** more light from the sky (moon 1.7, sky 1.5); it was near black away from the lamps.
- **Bug found on the way:** after a long fall at a low frame rate the landing spring of the first-person weapon exploded and left the weapon off the screen; it is solved in short steps now. A name clash (`Ease`) broke some unity builds.
- **Tested:** `ch1play` 5/5 (bridge to helipad, no stuck spot), 83-100 fps in the station. `ch1` 40/41: the one miss was the old number of patrols (5, now 7), expectation corrected and not run again yet.

## 23.12.2026 (9) · Karahan · SERAPHIM on the throne (GDD §21.10)

**The final boss is new.** Sterling is a faceless knight in white and gold with a halo, long skirt plates, wings of blue light and a sword of light.

- **Model** (`Tools/Content/Models/Seraphim/`): skinned armour on the shared skeleton, halo, sword, eight pairs of skirt plates, feathers, throne, curtains. All made in our own scripts.
- **Rig** (`AAegisSeraphimRig`, base `AAegisBossRig`): 2 wings of single feathers that open one after the other, beat, fold and burst; swinging plates; sword trail; petals. Wind in the hall through `MPC_Seraphim` (curtains, petals, dust).
- **Scene on the throne** (33 s, `Scene_Sterling`): he sits with a hand on the sword, takes it, stands up, opens the wings feather by feather and rises; the wind fills the curtains, the throne sinks and the fight begins.
- **Attacks:** marked dive from the air, charged sword wave, a string of orbs out of the palm, combo of three cuts, vanish and strike from behind; phase 2: rain of swords. He fights on the ground and in the air, both can be hit. 11000 health.
- **The end:** the wings burst, he falls, the last look and the ending follow.
- **Story scenes** can be skipped (hold Space / A) and send cues to a boss (`EAegisSceneEvent::Cue`); a boss can act in his own scene.
- `BodyBloodLimit` / `BodyWoundScale` in the enemy data: white armour gets bloody but not black.

**Tests:** `bosses` 34/34, `bossintro` 10/10, `ch4play` from the throne room to the last picture 8/8 (beaten in 69 s by a bot that does not miss, 60 fps). Every attack, the scene and the end looked at in play.
**Fixed on the way:** the ending did not start when the player stood at the door of the hall.
**Known:** the sounds were only measured, not heard. Skipping was tested through its function, not with the key.

---

## 23.12.2026 (8) · Karahan · Every boss fights in his own way (GDD §21.8)

**Bosses of Chapters 1, 2 and 4 are no longer soldiers with more health.** Each has attacks that only he has, new body language and his own weapon in his hands.

- **Malik, the port:** a gantry crane (own model, `BP_PortCrane` on the pier) carries containers over the player and drops them on the marked spot (Malik is hurt too when he stands there); he swings a fuel barrel on his chain and throws it, the ground burns, the barrel can be shot down; the cargo hook on real links pulls the player in.
- **Frost, the cold:** a wall of ice freezes the player. Frozen: only the cold hurts, nobody fires, F three times breaks the ice (key, blows left and cracks on the screen). Ice spikes run along the floor.
- **Kastor and Polluks, the bond:** a live arc between the two sweeps the arena. Nobody rises again: the survivor calls the dead twin's weapon into his other hand and fights with both. Own models of the arc hammer and the arc cannon.
- **Vural, the wolf:** smoke with false images (the real one has a shadow; hitting him ends the trick and opens him), a marked dive from the air, a knife in the back out of the smoke.
- **Bodies:** `UAegisLocomotionAnim` for all five (`DA_Loco_*`), keyed moves in `Tools/Content/boss_body_moves.py`, weapons held with real hand axes, own close blows instead of the old montages that jumped off the floor. New health: 5200, 6800, 3600 + 3400, 9000.
- **Code:** `AAegisBossMove` and its children (`Bosses/`), `UAegisPlayerFreezeComponent`, `UAegisChainComponent`. Data and models: `setup_boss_moves.py`, `Models/Bosses/build_boss_props.py`, `make_boss_sfx.py`.

**Tests:** suite `bosses` written again for the new rules 34/34, `bossintro` 10/10, `ch1` 41/41. Every signature looked at in play in the test map, Malik also on his pier.
**For the team:** the steps of Kastor and Vural come from Paragon: Kallari and are not in the (public) repository; the editor makes them at its first start when the pack is installed.
**Known:** Frost, the twins and Vural were not yet fought in their own arenas (the play-through of point 15). The sounds were only measured, not heard.

---

## 23.12.2026 (7) · Karahan · KOLOS wakes up (GDD §21.9)

**The boss of Chapter 3 is new.** A colossus of forged iron and brass, 40 m above the arena when he stands, sleeps in the chasm behind the pit; only his head looks over the edge. He takes the place of Haddad's drill armour.

- **Model** (`Tools/Content/Models/Kolos/build_kolos.py`): 25 meshes, 47 moving parts: split mask with lit eyes and jaw, furnace grate, turbine, bellows, flywheel and gear on one shoulder, four pistons on the other, stacks, hands with fingers, the spike with the energy core.
- **Rig and moves in C++** (`AAegisKolos`): rigid Nanite pieces, two-bone arms, springs for weight, 14 moves as keys and cues in `DA_Kolos` (`kolos_moves.py`). No skeletal mesh.
- **Awakening** cut to `Colossal War Horn` (39.6 s): slow approach, gears and pistons, silence in front of the dead eye, eyes and hand on 17.0, second hand on 26.2, he stands up into the horn, bends down on 35.5. Second try: the last 6 s. The battle song starts with the fight and loops.
- **Attacks:** rock, fist, both fists (phase 2), high sweep (slide or duck), low sweep (double jump), eye beam (phase 3). Shock rings are jumped. After 3 or 4 attacks he overheats, falls onto the edge and the core stands out of his back: 1.5 x damage, in again 5 s after the first hit or after 10 s.
- **Supplies** for every 6 % of damage, at least 7 s apart, never more than 3 on the floor.
- **The end:** the cylinders burst, the eyes die, he claws at the edge and slides into the abyss.
- **Cloud pool** `AAegisPuffFX` (dust, steam, smoke, sparks, stones) for him and all later effects.
- **The pit** is open to a real chasm in the east; the vault with the Vektor stands in the north. Map edges, navigation and rain height were made again.

**Tests:** new suite `kolos` 26 checks (every attack hits who stands still and misses the right answer, core, supplies, phases, the end, vault); the play-test bot beats him in about 170 s with 8 to 12 hits taken, 16 supplies, 60 fps, and walks on to the boat scene.
**Known:** suite `bosses` still expects the old health values and the old twins (6 checks): it is made again with point 8. The sounds were only measured, not heard.

---

## 23.12.2026 (6) · Karahan · Emre has a body: steps, rescue with the hand, enemy marker (GDD §21.7)

**Why he slid:** path following gave him no acceleration, so the enemy Animation Blueprint stayed in its idle pose at 650 cm/s, and his mesh was turned 90 degrees against his way.

**Done:**
- **Own animation instance** `UAegisLocomotionAnim` + data `DA_Loco_Rifle` (`Tools/Content/setup_locomotion.py`): walk, run and sprint in four directions, stride matched to the real speed, turning on the spot, lean, crouch and kneel, feet flat on the floor, aim with the spine, head follows the player, both hands on the weapon (his own Wraith), recoil. Usable for every body with the UE5 bone names.
- **Moves from keys:** magazine change, pack throw, EMP slam, helping hand, typing at a terminal, pointing at an enemy.
- **Rescue:** he runs up, slams the EMP (own model, `Tools/Content/Models/Props/build_emp.py`) on the floor, the wave throws the enemies back, he kneels and holds out his hand; the player's hand takes it and the pull lifts the view. The visor light shows his face, the HUD keeps only a thin line.
- **Enemy marker:** the enemy he warns about is marked for 4 s, an arrow at the edge when it is off the screen; a line that names a direction is only said when it is true for the player's view.
- The view follows a crouch or slide within a tenth of a second instead of jumping.
- Emre comes back to the player after 1.4 s of falling (also during a rescue).

**Tests:** emre 36/36 (new: planted foot, faces his way, marker, arrow, hand on hand), feel 11/11, glory 143/143, fparms 27/27, weapons 24/24. Looked at in play from the side and from the first person. The scenes with Emre (boat, helipad) are checked with points 10 and 12.

---

## 23.12.2026 (5) · Karahan · Kaelen's new armour, glory kills with weight (GDD §21.5, §21.6)

**Done:**
- **Kaelen:** the blurry AI model is replaced by real geometry built in Blender by script (`Tools/Content/Models/Kaelen`): about 200 plates over an undersuit, helmet with visor, pauldrons, knees, boots, holster. Same asset name and skeleton, so the menu, the helicopter and the Chapter 4 scenes use it at once. Arms and hands are the first-person pieces. `setup_kaelen.py` imports it, with 3 LODs.
- **Leg** of the kicks and stomps: from the same model (was cloth trousers).
- **Glory kills slower:** `weigh()` in `fp_glory_moves.py` measures how far each hand travels and limits its speed (reach 1.5 m/s, blow 3.3 m/s, view 85 deg/s); the strain before a tear is 1.55 x longer; at most 2.8 s. The camera stands further away, the enemy's face stays up.
- **Six new ones** (21 in all): skull crush, headbutt, uppercut, backbreaker, behead, air head rip. The last two moves are out of the draw.
- **Open arm end fixed:** the shoulder always points away from the view, and a shoulder piece continues the arm.
- **Menu lights:** red and blue were swapped (`unreal.Color` is B, G, R by position); fixed.

**Tested (PIE suites):** glory 143, fparms 27, takedown 10, gore 25, weapons 24; all 21 moves and Kaelen's 8 animations looked at in screenshots.
**Not tested:** the Chapter 4 scenes and the helicopter ride with the new model in play.
**Next:** Emre (§21.7).
**Problems:** the menu pose is still plain (point 14).

## 23.12.2026 (4) · Karahan · New first-person arms, five new weapons, inspect moves (GDD §21.3, §21.4)

**Done:**
- **Arms:** modelled from zero in Blender by script (`Tools/Content/Models/Arms/build_fp_arms.py`): thick plated gloves, wrist seal, forearm and elbow armour. The pieces sit rigidly on the bones, so they do not stretch in glory kills. The weapon is held close, bottom right; hands and half a forearm are seen.
- **Weapons:** Breacher, Wraith, Kodiak, Vektor and ARC-9 modelled from zero (`Tools/Content/Models/Weapons/build_*.py`), the AI-generated ones are gone. Moving parts (`FAegisWeaponPart`): bolts, pump, coil rings, vents, jaws, claws, triggers; they are driven by shots, heat, spin or the trigger. Casings fly out. Own hard-surface material (`M_HardSurface`) with wear on the edges.
- **Sights:** no scope any more, every weapon has a red dot or holo sight; the dot is part of the glass and stays on the target. Right click aims on every weapon, the cross fades out.
- **Special key** (C / middle mouse / D-pad up) for what right click did before; **inspect key** (T / D-pad left).
- **Reload and inspect moves:** ten new ones, one of its own per weapon (`Tools/Content/fp_weapon_moves.py`). The inspect move plays when a weapon is picked up for the first time, with the background out of focus; fire, aim, dash or damage cut it.
- Weapon stands in the four chapters show the new models.

**Tested (PIE suites):** inspect 31 (new), weapons 24, breacher 41, arsenal 17, controls 9, fparms 27, recoil 8, access 10, mods 24, hud 20, takedown 10, loot 22, glory 106, chrono 19, gore 25, feel 11; all moves looked at in screenshots.
**Not tested:** the stands in the chapters by eye, a gamepad, a packaged build.
**Next:** Kaelen's model and the glory kills (§21.5, §21.6). In two glory kills (arm rip, neck tear) the open end of the upper arm comes into view.
**Problems:** none open.

## 23.12.2026 (3) · Karahan · Checkpoints, death, shotgun recoil, spawns, sidearms removed (GDD §21.1, §21.2)

**Done:**
- **Checkpoint = the chapter at that moment.** The save holds the state of every arena, door, trigger, vault, terminal, fuse box, pickup, puzzle and placed enemy (`IAegisProgress`). After death the level is loaded again and put back into that state: enemies killed after the checkpoint live again, the ones killed before it stay dead. Pause menu: RESTART FROM CHECKPOINT.
- **Death stops the world:** slow motion, then pause behind the death screen.
- **Shotgun teleport:** hit stop changed the player's own time scale in the middle of a frame, so one movement step counted 20 times. Time scales now change between frames only (`AAegisPlayerCharacter::SetOwnTimeScale`).
- **Spawns:** out of sight, far enough, with room and a way to the player; else a free place behind cover; else wait; last resort a jump down from above. Enemies that are stuck out of reach and sight are moved.
- **Removed:** pistol, sword, ammo crates (24 / 23 / 20 in Ch1 / Ch2 / Ch3). Emre's ammo throws and enemy drops cover running dry. Emrecan's work stays in the git history.

**Tested (PIE suites):** checkpoint 14/14, death 8/8 (second run, first run 6/8 before the clock fix), recoil 8/8, spawns1 10/10, spawns2 10/10, spawns3 8/8, spawns4 8/8, weapons 24/24 (one earlier run 23/24, effect count, did not come back), hud 20, loot 22, glory 106, chrono 19, arena 21.
**Not tested:** CONTINUE from the main menu, a packaged build.
**Problems:** six spawn points have no way into their arena and are skipped now (Ch1 `B1_Yard_Storm_Spawn_05`, `C2_Plaza_Arena_Spawn_05`; Ch2 `Z1_ShaftAmbush_Spawn_03`, `Z3_PodHall_Spawn_03` to `05`).

## 23.12.2026 (2) · Nebil · Merge with Emrecan's work of 22.12

**Done:** both sides kept. Binary files that both had changed: our version is the base, Emrecan's part was put back with his own scripts (`setup_footsteps.py`, `setup_glide.py`, `place_ammo.py`: 24 ammo crates in Ch1, 23 in Ch2). Code: a cutscene and the death fall both hide the weapon; the opening does not play when the menu opens on the credits. `L_Ch4_NeonAbattoir` and `L_MainMenu_End` added to `MapsToCook`.
**Tested:** full editor build; suites sidearms 23, weapons 24, fparms 27, takedown 10, glory 106, gore 25, hud 20, loot 22, voice 13, ch1story 11, bossdeath 10, edges4 4, ch1 41, ch2 42, ch4end 18, ch3 45, death 13 (first run 12).
**Not tested:** Chapter 4 with the pistol and the greatsword in the play bot, the new voices by ear, a packaged build.
**Next:** Nebil plays Chapter 4 from the menu and listens to the voices.
**Problems:** if the picture hangs for a moment while the player dies, the pause behind the death screen comes later (`TickDeath` counts at most 0.1 s per frame); seen once, on the first death of the test.

## 23.12.2026 · Nebil · Chapter 4 "Neon Abattoir" playable to the credits, voices of Chapters 3 and 4

**Done:**
- **Chapter 4** (`L_Ch4_NeonAbattoir`, plan in `docs/levels/Ch4_NeonAbattoir.md`): platform, lab, theatre with the twins and the ARC-9, lift, garden, gallery, Vural, throne room, Sterling in two phases, ending, credits, end menu. Chapter 5 of the plan is folded into it. Built by `Tools/Env/build_ch4_*.py`, data by `Tools/Content/setup_ch4_data.py`.
- **Voices:** 140 new ElevenLabs recordings, all spoken lines of Chapters 3 and 4 and Emre's fight chatter (`DA_VoiceTable` 215 lines). Vural has the radio effect only on radio lines (`"radio": false` in `vo_lines.json` = face to face). Sterling's last "Sen..." has no voice on purpose. Steps without ffmpeg: `decode_mp3.ps1`, `master_vo_py.py`, `import_new_vo.py`, `make_radio_fx.py`, `make_voice_table.py`.
- Vural's and Sterling's cutscene lines moved so that the recordings do not overlap (`build_ch4_scenes.py`).
- The Chapter 4 test bot walks round cover to an enemy it cannot see.

**Tested:** play bot on Chapter 4: deck 22 s, bridges 39 s, plant 60 s, twins 45 s, lift, garden, gallery 36 s, Vural's scene and Vural 36 s; Sterling to the end menu in the earlier `ch4end` run. Every line of the Vural, Sterling, ending and boat scenes has its recording in the table; recording lengths checked against the scene times.
**Not tested:** the last full bot run was closed from outside during Sterling's scene, so no complete run from start to end in one go; the new voices have not been heard in the game or by ear; a packaged build.
**Next:** merge with Emrecan's work of 22.12, run those suites, Nebil listens to the voices.
**Problems:** the play bots overwrite the autosave.

## 22.12.2026 (5) · Nebil · Glory kills: heavy finish + louder tearing

**Done:** the end of all 15 glory kills is heavier: the pull slows down and the body trembles, then it gives way at full speed, then the view stays on the result. Only data: table `HEAVY` in `Tools/Content/fp_glory_moves.py`, `build_all()` writes it to `DA_FPRig` (0.8-1.95 s became 1.04-2.32 s, player invulnerable all the time). `DA_FeelTuning`: hit stop 0.12 -> 0.17 s, shake 1.4 -> 1.9, FOV punch 7 -> 9. New sound layer on top of the old one: `SFX_GloryHeavy_Strain / Tear / Crush / BladeRip / BoneSnap` (17 waves, `setup_glory_heavy.py`). Fixed: `setup_gore_sounds.py` would have written only 9 of the 15 moves.
**Tested:** PIE pictures of 6 moves; `au.DumpActiveSounds` shows the new sounds in 8 moves; suites glory 106 (new check: every move has its heavy sound), gore 25, feel 11, takedown 10, fparms 27, all passed.
**Not tested:** listening by ear (Nebil), packaged build.
**Next:** the sounds are INTERIM (our CC0 gore mixes, pitched down, `make_glory_heavy.py`). ElevenLabs refused every run on 22.12 (server error, nothing charged); the 5 prompts wait in flow `rGHmmjS6cuh7jAgfNLe2`. When it works: save the takes under the same names in `Tools/Content/Audio/GloryHeavy`, run `setup_glory_heavy.py`.
**Problems:** the editor is silent while its window is not in front (sound count 0): keep it in front for sound checks.

## 22.12.2026 (4) · Nebil · Stash: opening sound

**Done:** taking a stash plays `SFX_Stash_Open` at the case: the lock clicks, then the LEDs short out with an electric crackle. The flicker is no longer random: `StashLedFlicker` (14 steps over `StashLedOffTime`) drives the light, and the sound is built on the same steps, so the crackle drops when the light drops. Made from CC0 recordings already on disk (`Tools/Content/make_stash_sfx.py`, `setup_stash_sound.py`), full volume within 3 m, gone at 18 m (`ATT_Stash`). `DA_EconomyTuning`: `StashOpenSound`, `StashOpenVolume` 0.8.
**Tested:** PIE on L_Ch1: `au.DumpActiveSounds` lists the sound at volume 0.8 right after opening each of the 3 stashes. Suites: economy 9 (new check: the sound is set and as long as the flicker), ch1 41, ch2 42, all passed.
**Not tested:** listening by ear (Nebil), packaged build.
**Next:** Nebil listens; louder / quieter = `StashOpenVolume`.
**Problems:** changing `StashLedOffTime` or `StashLedFlicker` needs the same change in `make_stash_sfx.py`, or light and sound drift apart.

## 22.12.2026 (3) · Nebil · Stash: sci-fi case with LED strips

**Done:** every stash (all chapters) is `SM_StashCase` instead of the wooden military crate: own model, made with Geometry Script by `Tools/Content/setup_stash_case.py` (no download, about the size of the old crate, so nothing was moved). LED strips round the lid, on the lid edges, the ends and the lock ring, in the resource colour (blue Nano-Alloy, green Bio-Polymer), with a slow band of light running along them. Taking the stash makes them flicker and go out in 0.7 s; the small light above goes with them. A stash emptied before (loaded save) is dark from the start. Old behaviour removed: the glow over the whole crate (`StashGlowMaterial` is empty now).
Numbers in `DA_EconomyTuning`: `StashLedGlow` 5, `StashLedOffTime` 0.7, `StashLedSlot`.
**Tested:** PIE on L_Ch1, 3 stashes (1 Nano, 2 Bio): screenshots full, flickering out and empty; LED level goes 1 -> 0. Suites: economy 8 (new LED check), ch1 41, ch2 42, all passed; upgrade 17 on the second run (first run: 'Upgraded shot is deeper' failed once, 1.47 -> 1.39, the shot pitch is partly random).
**Not tested:** Chapter 2 and 3 by eye; a packaged build.
**Next:** a power-down / opening sound for the case (there is none yet).
**Problems:** none known.

## 22.12.2026 (2) · Nebil · End of Chapter 1: the helicopter ride as a cutscene

**Done:** the MH-6 lands as before, but Emre stays seated in it. Walking up to it (5.6 m, `BoardDistance`) starts a cutscene: take-off, Emre's and Vural's lines in flight over the city with four camera shots, then Vural's message and the report as before. Old behaviour removed: Emre jumping out, slipping and walking to the player. Space / Enter / gamepad A skips a line. The rotor goes from 0.80 to 0.22 volume with a low pass once in the cabin. No rain inside the cabin (`UAegisAirComponent::SetIndoors`). The MH-6 windows are clear glass now (they were opaque black).
Everything is in `DA_HelipadScene_Ch1` (seats and shots per helicopter: `FAegisHeliCabin`; for the Kestrel in `DA_RotorWash`). Seated animations, seats, shots and glass: `Tools/Content/setup_heli_ride.py`, run it after `place_ch1_story.py`. The MH-6 meshes are not in git: whoever has them runs the script once with `HELI_STEPS=("data",)` for the glass.
**Tested:** PIE on L_Ch1, walked to the helicopter with the move input, 20 screenshots of the scene with the MH-6 and 20 with the Kestrel; Space skips Emre's line and then Vural's; rotor volume read from the audio engine. Suites: ch1story 11, voice 13, bossdeath 10, air 9, hud 20, emre 29, all passed.
**Not tested:** listening to the mix; a packaged build; the gamepad and Enter for skipping.
**Next:** Nebil watches the scene.
**Problems:** Emre and Kaelen have no face bones, so their lips do not move.

## 22.12.2026 · Nebil · New workbench screen, every weapon its own model in hand

**Done:** the Wraith and the Kodiak were the same rifle in hand, the Breacher and the ARC-9 the same shotgun. Wraith, Breacher, Kodiak and Vektor now use Emrecan's Tripo models (`SM_<Name>_View`, turned and scaled copies of `SM_Wpn_<Name>`), with hands, muzzle and sights set for each. The glass of the Wraith's holo sight is cut open. Script: `Tools/Content/setup_weapon_models.py`; run its "data" step after `tune_weapon_feel.py` or `setup_fp_arms.py`.
The workbench screen is new (`AegisHUDWorkbench.cpp`, colours and fonts of the main menu): weapon cards with side illustrations, the open weapon large with its type, mods as cards, stats with the selected mod. Weapons not found yet are grey shapes. Same keys. Pictures: `Tools/Content/make_weapon_art.ps1` (from the models), `setup_workbench_ui.py` (import, `DA_HUD` > Workbench Cards).
**Tested:** mods 24, upgrade 17, fparms 27, weapons 24, breacher 38, arsenal 17, feel 11, hud 20, glory 105, all passed; hip view of the 4 weapons and 5 bench pages looked at in PIE (Ch1).
**Not tested:** the packaged game, screens that are not 16:9, frame time with the new models (59k triangles each).
**Next:** a model of its own for the ARC-9.
**Problems:** the ARC-9 has no model yet: it keeps the shotgun, its picture is tinted blue. The Kodiak's scope is solid, so aiming looks over it, not through it.

## 22.12.2026 · Nebil · Malik has a real face: MetaHuman head, moving mouth

**Done:** Malik's Tripo head (814 triangles, no face bones) is replaced by a MetaHuman head, in the fight and in the death scene. `SK_Boss_Malik_Headless` is his old body without the head; `BP_Malik_Head` (face, grey beard, mustache, brows, stubble) hangs on the head bone. New on every enemy: `DA_Enemy_*` > Head Actor Class / Head Actor Transform. The mouth and the expression follow the 3 recordings (`A_Malik_Face_01..03`, made from the sound by the MetaHuman plugin; one per line in `DA_Boss_Malik`). The head shot removes the new head too.
Script: `Tools/Content/setup_malik_head.py` (faces, Blueprint, data). By hand in the asset: `ABP_Malik_Face_PostProcess` is Epic's face post process without the pose copy from the body, plus 2 Transform Bone nodes that fold away the MetaHuman's chest.
New recording for a line = run the script with `MALIK_HEAD_STEPS = ("face", "data")`.
**Tested:** on engine 5.8.4: bossdeath 10, bosses 24 (2 of 3 runs, see Problems), bossintro 10, gore 25, ragdoll 12, gpu 5 (DLSS), voice 13, ch1story 10, ch1 41; every shot of the scene looked at in PIE.
**Not tested:** lip sync by eye and ear at normal speed; the packaged game; a teammate's PC without the MetaHuman plugin; frame time next to the old head.
**Next:** play the scene once and judge the lip sync.
**Problems:** in 1 of 3 runs `bosses` failed "Weak window opens after the hook": the hook never started. The face has no blood on it, only the body.

## 22.12.2026 · Nebil · Malik's death is a scene: he speaks dying on the ground, then the shot to the head

**Done:** a lethal hit no longer kills Malik. He falls on his back, wounded and moving (`A_Malik_Dying`, his own loop), and says his 3 lines with one camera shot each. After the last line the view goes back to Kaelen next to him: the player pulls the trigger (or it fires by itself after 6 s) and his head bursts. Space skips a line. Code `AAegisBossDeath`; every number in `DA_Boss_Malik` > Death Scene (`Tools/Content/setup_boss_death.py`; run it after `setup_glory_falls.py`). `aegis.Boss.DeathScene 0` turns it off. His 3 lines left the `Ch1_Story_AfterMalik` trigger.
His voice is the old recording processed on the PC (`make_dying_vo.py`): slower, half whisper, trembling, breaths in the pauses, fading out.
**Tested:** `bossdeath` 10/10 (also with the new voice), ch1story 10, bosses 24, bossintro 10, ch1 41, voice 13, gore 25, ragdoll 12, all passed; every shot looked at in PIE.
**Not tested:** the voice by ear; gamepad; the packaged game.
**Next:** listen to the voice. If the 3 ElevenLabs takes arrive (flow `hgxqEpX46J3v00HM8Pyt`, started once, still "pending"), they can replace it.
**Problems:** the Tripo model has no face bones, so his mouth does not move (solved by the entry above).

## 22.12.2026 · Nebil · DLSS runs for the first time (plugin 8.9.0 installed on Nebil's PC)

**Done:** the DLSS plugin is installed and built on Nebil's PC (RTX 5070 Ti Laptop). `Tools/Setup/install_dlss.ps1` goes on from where a dropped download stopped (it started from zero before) and tries again by itself.
**Tested:** build; `gpu` 5/5 with the real plugin; the log shows DLSS drawing (1375x850 -> 2061x1273 in Quality). GPU time per frame, Ch1 start, editor PIE, 2 runs in each of 2 passes: TSR 100 % 8.4 ms, DLAA 7.7, TSR 67 % 5.5, DLSS Quality 5.4, Balanced 4.9, Performance 4.9.
**Not tested:** the settings page by hand, how the picture looks in motion, a packaged game, Ch2 and Ch3.
**Next:** none.
**Problems:** PIE on this PC stays at exactly 60 FPS with no limit set in the game (t.MaxFPS 0, V-Sync off); the cause is not found (perhaps the NVIDIA driver's frame limit). At the Ch1 start the game thread needs about 9 ms, more than the GPU, so DLSS alone does not raise the FPS there.

---

## 22.12.2026 · Nebil · Ch2 ice rocks have their mesh again, Emre's pistol restored on Nebil's PC

**Done:**
- 32 rocks in the tunnels and the turbine pit (`Ch2Art/Rocks`) had no mesh: the level was saved on a PC without Frostscape, which writes empty references into the umap. `Tools/Env/relink_ch2_rocks.py` (re-runnable) sets the mesh from the actor label. Their collision was on, although they are decoration; it is now off.
- `SK_Pistol` (+ skeleton, physics asset) copied from the local Lyra project to `Content/Weapons/Pistol/Mesh/`. Without it Emre's weapon is invisible. `Content/Weapons/` is git-ignored: a member who does not have the file copies it from Lyra too.

**Tested:** `emre` 29/29, `ch2` 42/42; in PIE the weapon component holds `SK_Pistol` on `hand_r`, visible, with its `Muzzle` socket; editor pictures of Emre and the pit rocks.
**Not tested:** `ch2play`; the rocks seen in play.
**Next:** none.
**Problems:** saving L_Ch2 on a PC without Frostscape empties the 32 rocks again. Install the pack there, or run the script afterwards on a PC that has it.
## 22.12.2026 · Emrecan · Glide, footsteps, pistol + plasma greatsword, more ammo, opening, death screen (GDD §20)

**Done:**
- **Glide:** hold Space while falling from a height. **Footsteps:** new recordings for everyone on eight surfaces.
- **Pistol (2) and plasma greatsword (3)**, always carried, not in the save list; collected weapons are on 1 and 4-7. `Tools/Content/setup_sidearms.py`, `knife_moves.py`; values in `DA_Weapon_Pistol` / `DA_Weapon_Knife`.
- **Pistol reload:** magazine out, new one in, slide racked, each step with its own sound (events on the reload move; `make_sidearm_sfx.py`).
- **Plasma greatsword** (replaces the knife and the first blade; the weapon id is still `Knife`): about 1.5 m, held with both hands. Model `build_knife.py`, materials `M_BladeBeam/Halo/Trail/Spine/Wave`, sounds `make_sidearm_sfx.py`, poses `knife_moves.py`, all applied by `setup_sidearms.py`.
  - Three wide slashes, a heavy cleave that sends a plasma wave (`AAegisBladeWave`), kills cut the limbs along the line of the cut (`NoteBladeCut`).
  - 8 executions and 2 takedowns of its own (`GloryKills` / `Takedowns` in the weapon data), used by `GA_GloryKill` / `GA_StealthTakedown` while the sword is in the hands.
  - Rig: `bTwoHandedHilt`, `ElbowDrop`, moves with `bFlow` run on one curve through their keys, `Bury` hides the part of the blade inside a body.
- **Death screen:** the weapon drops, the view falls, then the world is paused until the respawn (`UAegisSaveSubsystem::TickDeath`, real time). Everything held is released, so nothing is stuck afterwards.
- **Loot of a close kill** no longer hangs in the air on the player's or the enemy's head.
- **Pistol meshes are not in git** (cut from the Lyra pistol, the repository is public): `Content/Python/init_unreal.py` makes them at the first editor start.
- **Ammo:** more drops, bigger pickups, open ammo crates in all three chapters (24 / 23 / 20), `Tools/Env/place_ammo.py`.
- **Opening:** team names, three shots in the rain, countdown, logo, then the title. Any key skips. `SAegisIntro`, `Tools/Env/setup_intro.py`, Project Settings > Game > Aegis Opening.

**Tested:** PIE suites with the greatsword: sidearms 23/23, weapons 24, fparms 27, arsenal 17, hud 20, loot 22, takedown 10, glory 105, gore 25, death 13/13, emre 29, phaseb 24, all passed. All swings, 8 executions, 2 takedowns and the wave were looked at frame by frame. The opening ran in the real game window (`-game`) without an error.

Chapters with these changes: ch1story 10, ch1 41, ch2 42, ch3 45, and the play bots finished all three chapters (ch1play 5/5, ch2play 8/8, ch3play 9/9).

**Fixed on the way:** Emre could stop 161 cm from the downed player with a revive reach of 160 cm and never revive (see debug.md).

**Not tested:** a real package, a playthrough by a person, the sound levels by ear.

**Next:** play the three chapters once from the menu and judge the ammo amount (`DT_LootRules`, `DA_LootTuning`); package a Shipping build on a PC with 40 GB free.

**Problems:** the editor crashed once in D3D12 / Slate during `shot showui` at the start of PIE; the real game window ran the same opening without a crash. The repository is public and already holds gibs cut from Paragon meshes: decide in the team whether to make it private.

---

## 22.12.2026 · Emrecan · Release check: crash on the way to Chapter 2, Shipping build, packaging lists, cleanup

**Done:**
- **Crash when Chapter 2 loads in `-game` (see debug.md):** 18 curves were missing on the shared `SK_Ch1_Fedai_Skeleton`. New `Tools/Setup/fix_skeleton_curves.py` finds and saves such skeletons; run it after retargeting animations.
- **The Shipping target did not compile:** `AegisBoatScene.cpp` used `ADirectionalLight::GetComponent()`, which exists only in the editor. Now `GetLightComponent()`.
- **The chapters were missing from a packaged build:** `DefaultGame.ini` had one always-cook folder and no maps, and that switches off "cook everything". The menu and the three chapters are in `MapsToCook` now, the folders of assets loaded by path in `DirectoriesToAlwaysCook`. **A new chapter map must be added there.**
- The cook commandlet ended with exit code 1 (GameFeatures plugin without a `GameFeatureData` rule), which stops packaging: rule added to `DefaultGame.ini`.
- `M_Graybox` had no Nanite usage flag, so Nanite meshes with it got the default material (Chapter 3).
- Deleted `Content/Aegis/_to_delete` (147 assets) and three redirectors that nothing used (still in the git history).

**Tested:** Editor and Shipping build succeeded. `-game`: Chapter 1 -> 2 and 2 -> 3 opened with the `open` command, each ran 25 s without a crash.

**Not tested:** a playthrough, the PIE suites after these changes, a real package (this PC has about 15 GB free, it needs about 40).

**Next:** free disk space, package, play the exe from the menu to the end of Chapter 3. Feature freeze until the final (24.12.2026).

---

## 22.12.2026 · Karahan · Chapter 3 start was under the ground

**Done:**
- The PlayerStart, checkpoint 1, Emre, the bench and the whole camp stood 12 m under the desert floor, so a player coming from Chapter 2 fell out of the map. The build script measured the ground with a world trace that cannot see actors spawned in the same run. It now asks the field mesh; the cover of the outer dig follows the dunes too. Level, navmesh, roof map and map borders rebuilt.
- Checkpoint 2 lay inside a stack of pipes: pipes moved.
- The Chapter 3 suites start at the level's own PlayerStart and check that the start, the bench and every checkpoint stand on free ground.

**Tested:** `ch3` 45/45, `edges3` 4/4, bot from the camp through both dig arenas (74 s, not stuck), pictures of the dig.
**Next:** the bot run of the temple half was stopped early (Karahan wanted to play); nothing was changed there.

---

## 22.12.2026 · Karahan · Chapter 3 "Red Temple" (§7.3, §19.11)

**Done:**
- **The whole chapter, camp to boat:** canyon camp and slide, outer dig with the shield priests, temple front, sun hall with the mirror puzzle, two ways down (torch-lit catacombs or the flooded pool), seal door, three-minute server defence, records with the red light, drill pit, vault, night boat scene, chapter report. Chapter 2 leads into it.
- **Own models:** canyon, temple and dig kits (`Tools/Content/Models/Desert`), own HL-07 Vektor (`Models/Weapons/build_vektor.py`), sand and stone materials, sandstorm (`DA_Air_Ch3`), roof map.
- **Rourke Haddad, Drill Colossus:** three phases (drill and waves, under the sand, open cockpit). He breaks out of the sand overheated and stands still: that is the time to run round to the two coolers on his back. The pilot is silenced by hand.
- **Emre** hacks, catches up at once when he is far behind a called terminal (he used to walk for up to a minute), never stays locked out of a room, is quiet in cutscenes and is never drawn inside the camera.
- **Map border:** 202 invisible walls.
- **Boat scene:** Emre holds the Vektor in both hands, the beam starts at the muzzle and carries the bottle in front of him, his face is in the picture.
- **Fixed on the way, all chapters:** a staggered enemy is no longer painted orange (the execution mark over the head stays), the Chrono card no longer covers the subtitles, a plasma or ice blast at the player's feet no longer whites out the screen, bare white balls on enemies whose armour broke (now an ember), fires without data burned with the engine's 5000 cd light, a new weapon goes into the hands at once.

**Tested (PIE):** `ch3` 43/43 three times in a row, `ch1` 41, `ch2` 42, `edges` / `edges2` / `edges3` 4 each, the mechanic suites each green on their last run (the ones a late fix touched were run again). The bot `ch3play` plays camp to boat both ways with real input: 9/9, 442 s (tombs) and 501 s (pool), about 60 fps, 53-57 in the worst 5 %.

**Problems:** the bot beats Haddad in about a minute with god mode on; how long a person needs is not measured. The sandstorm loop is loud (-8 LUFS) and was not judged by ear.

---

## 22.12.2026 · Karahan · NVIDIA Reflex and DLSS (§19.10)

**Done:**
- **Settings > Video:** UPSCALING (TSR, DLAA, DLSS Quality / Balanced / Performance / Ultra Performance) and NVIDIA REFLEX (Off / On / On + Boost). What the PC cannot run is grey and the description says why; the picture then stays on TSR (`UAegisGpuFeatures`). The choice is saved with the player's options.
- **Reflex** is part of the engine and on for everybody with a GeForce card.
- **DLSS** is an NVIDIA plugin with its own licence, so it is not in the repo: each developer runs `Tools/Setup/install_dlss.ps1` once and accepts the licence there (`ThirdPartyLicenses/NVIDIA_DLSS.md`, README step 6). Without it the project opens and plays as before.

**Tested (PIE, RTX 4070 Laptop):** `gpu` 4/4: the three Reflex modes reach the plugin (the engine keeps Reflex off inside the editor, the test switches it on with `t.EnableReflexInEditor`), fallback to TSR without the DLSS plugin. Picture of the settings page.

**Problems:** DLSS itself is not tested yet: the plugin has to be installed first (licence).

---

## 22.12.2026 · Karahan · Six new executions (§19.9)

**Done:**
- **Six new glory kills** next to the nine old ones (the head rip is untouched): thrown to the floor and the head crushed under the boot (from the front, from behind and as a landing from the air), a leg torn off, one arm torn off from behind, both arms torn off and a kick that throws the body away. The torn piece stays in the hand for a moment and is thrown. Own first-person leg (`Characters/Player/Leg`), moves in `Tools/Content/fp_glory_moves.py`.
- **Falls:** `setup_glory_falls.py` makes a fall on the back and on the face for every enemy skeleton, also for the Tripo bodies (IK retarget).
- **Fixed on the way:** a body killed on the floor started a few cm inside it and the solver shot it 5-7 m into the air. It is lifted out first, goes limp, and no body may leave the first physics steps faster than the death pushed it. This was one more source of "ragdolls hang in the air".

**Tested (PIE):** `glory` 105/105 (new: the body stays on the floor afterwards), `takedown` 10/10, `ragdoll` 12/12, `gore` 25/25, `feel` 11/11. Pictures of all six moves.

**Problems:** none open.

---

## 22.12.2026 · Karahan · Chapter 2 starts on a glacier (§19.8)

**Done:**
- **The empty concrete plate is gone.** Its art came from a Fab pack that is not in the repo. Own models now (`Tools/Content/Models/Arctic`, `setup_arctic_kit.py`, `build_ch2_glacier.py`): snowfield with crevasses that glow blue, 16-25 m ice walls, seracs, spikes, drifts, a mountain range on the horizon; the cargo plane as a real hull with ramp and tail, the winch tower over the shaft, a storm-torn camp (tents, radio mast, sled, carrier with one burning headlight, guide poles). Rocks in the tunnels and the rim of the boss yard use the same ice.
- **Air:** `DA_Air_Ch2`: snow in three depths, spindrift over the ground, gusts, frost that grows in from the rim of the visor and fogs with the breath, snow that settles on weapon and arms. Baked roof map, so it does not snow inside the facility.
- **Map border:** 36 invisible walls. The first version had two walls in the jump gaps of the turbine gallery (found by the play bot); gaps that are part of the path are now listed in `place_map_edges.py` (`add`).
- A wing or a crane high above the head no longer counts as a roof (`RoofHeight`).

**Tested (PIE):** `ch2`, `ch2play`, `edges2` (numbers in the commit), pictures of the start, the camp, the shaft and the plane.

**Problems:** none open.

---

## 22.12.2026 · Karahan · Chapter 1 storm and the helicopter landing (§19.7)

**Done:**
- **Rain (`UAegisAirComponent`, `DA_Air_Ch1`):** 7000 streaks placed by the shader round the camera, falling at 29 m/s, with a wind that turns after the player and blows into the eyes in gusts. Splashes, low mist and spray are further layers of the same component. A baked roof height map (`Tools/Env/bake_rain_height.py`) keeps it dry indoors.
- **Water on the screen and on the weapon:** beads and runners refract the picture outdoors and dry under a roof; weapon and arms carry beads through an overlay material.
- **Storm sky:** heavier clouds, lightning inside the clouds and a branched bolt; the flash light comes from the side of the bolt.
- **Helicopter landing:** rotor wind (ring of spray, scraps, bent rain, a push on the player), rumble that grows with the approach, a jolt at touchdown, search light, strobe, red cabin light. Values: `DA_RotorWash`.
- **Our own helicopter "Kestrel"** (`Tools/Content/Models/Vehicles/build_kestrel.py`): the MH-6 of the scene is a Fab asset outside the repo, so without the pack Emre jumped out of thin air. The Kestrel now flies whenever the MH-6 is missing.
- **Fixed:** the controls card showed no keys when it opened during the first load of Chapter 1.
**Tested:** suites `air` (new), `ch1story`, `controls`, `ch1`, `ch1play`: 9/9, 10/10, 9/9, 41/41, 5/5 (and `edges` 4/4). Pictures of rain, bolt, approach, touchdown.
**Next:** point 9 (Chapter 2 glacier start), then Chapter 2 air and border.
**Problems:** nobody has listened to the landing yet; `DA_RotorWash.TouchdownSound` is empty.

---

## 22.12.2026 · Karahan · Map border, floating lights, controls card (§19.5, §19.6)

**Done:**
- **Invisible walls:** `Tools/Env/place_map_edges.py` finds the ground a player is meant to reach (navmesh that hangs together with the gameplay actors, minus the empty ground behind the zone walls) and puts pawn blockers round it, 67 m high. Bullets and sight pass. Chapter 1: 60 walls. Run it again after layout changes.
- **Floating lights (Ch1):** the 12 amber way beacons were bare glowing balls in the air: now on wall brackets or poles, half as bright. 98 fill lights without a lamp no longer glow in the fog or mirror as bright spots in the wet ground. `Tools/Env/fix_floating_lights.py`.
- **Controls card:** slides in at the start of Chapter 1 with the real key bindings, ticks off what was tried, big CHRONO-REFLEX [Q] block; H hides / shows it. Reminders under the crosshair in the first fight and when the player is in trouble, until it was used twice. CONTROLS page in the pause menu.

**Tested (PIE):** `edges` 4/4 (1680 pushes through the border, 16 launches of the player), `controls` 9/9, `ch1` 41/41, `ch1play` 5/5 (the bot walks bridge to helipad inside the border).

**Problems:** Chapter 2 has no border yet (its start is rebuilt first).

---

## 22.12.2026 · Karahan · No colour tints, ragdolls with weight, blood, bullet holes (§19.2-19.4)

**Done:**
- **No tint on enemies:** the white hit flash and the yellow telegraph colour over the whole body are gone. 0.45 s before a hit lands a small yellow lens flare lights up at the striking hand or the muzzle (`M_AttackGlint`, `DA_CombatTuning`).
- **Ragdolls:** two bugs made bodies hang and jump: slowed time threw a falling body upwards (195 cm/s down became 813 cm/s up), and the freeze after 3 s snapped the bones back into the animation. Now `UAegisActiveRagdollComponent`: muscles that hold the last pose and give way, legs that try to keep balance, a hand that reaches for the wound, human weights per bone; a body may only lose speed or fall, and it sleeps on the ground, never frozen.
- **Blood:** no blue fluid any more. 16 new procedural stains (drops with beaded rims, splats with spines, exit splatter, pools), thin red film to nearly black depth, runs creep down walls, pools spread. The grey smoke puff on hit enemies is gone. Pickup lights have no highlight (it read as blue blood).
- **Bullet holes with depth:** ray-marched decals, one look each for concrete, metal (glows for a second), wood (along the grain), ice, snow, sand; by physical material, else by name. `DA_BulletHoles`, made by `Tools/Content/setup_bullet_holes.py`.

**Tested (PIE):** new suite `ragdoll` 12/12 (8 bodies in normal and 8 in slowed time), `gore` 25/25, `fps` 10/10, `breacher` 38/38, `enemy` 17/17, `variants` 19/19, `feel` 11/11, `glory` 56/56, `takedown` 10/10, `barrel` 12/12, `bosses` 24/24, `arena` 21/21. Pictures of every surface, of the stains and of the glint.

**Problems:** none open.

---

## 22.12.2026 · Karahan · Weapons, revision 2 (§19.1)

**Done:**
- **Arm shake:** the walk bob followed the stride, so at run speed the arms went up and down 7 times a second. Capped at 1.25 cycles per second (`DA_FPRig` `BobMaxRate`), smooth dip instead of a hard corner. Fast shake (4.5-20 Hz) of the hand: 0.33 cm -> 0.03 cm. Camera shake is smooth noise now, not a random value per frame.
- **Aiming:** the rifle's eye point was its front post, so the camera sat inside the receiver, past the red dot sight. The eye is now 26-27 cm behind the red dot window, with a red dot on the HUD. `ViewModelAimDepthScale` keeps the near plane out of the stock.
- **Wraith:** 820 -> 615 RPM, damage 18 -> 22 (246 -> 225 per second).
- **Breacher:** a medium enemy (health + armor up to 320, no elite, no boss) dies from 2 body shots or 1 head shot up to 10 m; goes through the Ice Breaker's front shield; 17 damage per pellet, tighter cone, the first pellet goes exactly to the crosshair. A kill throws the body back, a head kill bursts the head; shake, hit-stop, blood cloud, heavy sound. All in `DA_Weapon_Breacher` "Power".

**Tested (PIE):** new suite `breacher` 38/38; `feel` 11/11, `weapons` 24/24, `fparms` 27/27, `gore` 22/22, `enemy` 17/17, `mods` 22/22, `upgrade` 17/17. `fps` 9/10: the balance table still counted the medium class as heavy; its limit moved from 220 to 320 (required by the 2-shot rule), rerun with the next step.

**Problems:** a corpse was seen hanging in the air 1.6 s after death (next step).

---

## 22.12.2026 · Karahan · Gore sounds and master limiter (§18.6)

**Done:**
- **8 gore sound sets, 39 sounds** (bone crack, limb tear, head pop, blood spurt, blood on the floor, bullet in flesh, grab, slice), 4-6 variations each, pitch +-8 %, silent at 25 m, at most 6 at once (the least important one stops). Used by bullet kills, barrels, glory kills and takedowns.
- New sound points in the code: bullet in flesh, blood pumping from a stump (follows the body), blood landing near the camera. Slots and limits in `DA_Gore`.
- **Master limiter:** the game had no limiter and clipped on a hit + head rip. `SUB_Master` / `SEP_Master_Limiter` (DefaultEngine.ini `MasterSubmix`), loudest recorded moment now -2.3 dBFS.
- Rebuild: `make_gore_mixes.py <packs>`, `setup_gore_sounds.py`, `setup_master_limiter.py`. Licences: `ThirdPartyLicenses/CC0_Sounds.md`.

**Tested (PIE):** `gore` 22/22 (3 new sound checks; the "arm stays" check no longer counts old pieces), `glory` 56/56, `takedown` 10/10, `barrel` 12/12, `enemy` 17/17, `voice` 13/13. The game output was recorded to WAV: arm / head off at 3 m clearly audible, at 18 m faint, no clipping.

**Not tested:** nobody has listened to the sounds yet (levels and timing were measured only).

---

## 22.12.2026 · Karahan · Playtest revision, part 2: sky, barrels, buildings, prop scale, voices

**Done:**
- **Sky:** procedural night sky in both chapters and the menu (three star layers, Milky Way, moon, drifting clouds; aurora over the Arctic). `Tools/Content/setup_night_sky.py`.
- **Red barrels:** 34 in Ch1, 20 in Ch2. Boiling fireball that cools to black smoke, torn metal, limbs and blood; light and medium enemies die in one blast. The burning barrels have real flames now.
- **Chapter 1 buildings (Blender):** two skylines with cranes and ships; customs hall, port office (second storey, fire escape) and pier gatehouse with windows, cornices, signs, interiors and furniture. Sources and FBX in `Tools/Content/Models/Buildings`, import `setup_ch1_buildings.py`, placement `Tools/Env/place_ch1_buildings.py`.
- **Prop scale:** workbench top at 92 cm (was 46), chests, crates and the generator at real size, new chairs / desks / lockers. `Tools/Env/fix_prop_scale.py` can be run again.
- **Voices:** 75 mastered lines imported; music x0.35 and ambience x0.63 while a line is spoken.
- **Bosses:** area attacks struck twice (two circles, double damage), fixed. Without the marketplace fire / explosion packs the blasts and the burning fuel had no look at all: they now fall back to our own fireball and flames.
- **Arenas:** the 4 s breather between waves no longer delays the first wave (`FirstWaveDelay` 1.2 s).

- **Sea walls:** they stuck 20 cm out of the inner corners at the end of the pier and caught whoever slid along them; they now end exactly on the edge.
- **Test runner:** `run_suites.py` was called again from inside `load_level` and saved / started PIE in the middle of the load (two editor crashes, one 49 GB memory leak). It is guarded now. `builtins.aegis_ch1_only` runs single Ch1 scenarios.

**Tested (PIE):** `ch1` 41/41 (first time without a failure; includes the new ducking check), `ch1play` 5/5, `ch2` 41/41, `arena` 21/21, `bosses` 24/24, `bossintro` 10/10, `emre` 29/29, `enemy` 17/17, `glory` 56/56, `gore` 19/19, `barrel` 12/12, `voice` 13/13. Screenshots of every new building, bench and crate stack looked at.

**Problems:**
- `ch2play` 7/8: the bot still falls into the turbine pit once on the way to Z4 platform 3 (known since 21.12.2026) and gets across on the second try.
- The marketplace packs Vefects Free Fire and CinematicIndoorExplosion are not on this PC and not in git: do not save `DA_TelegraphFX` here, it would clear their references.

**Next:** gore sounds (§18.6), then a full playtest by Karahan.

---

## 22.12.2026 · Karahan · Playtest revision, part 1: feel, Emre 2.0, bosses, executions

**Done:**
- **Feel:** steady first-person arms (soft IK), level weapon poses, real recoil and aiming through the sight (`tune_weapon_feel.py`), Wraith 820 RPM, enemy waves in the arenas, fire effects instead of bare lights.
- **Gore:** textured spatter, exit splatter on walls, blood on the bodies, pools where the body comes to rest. Corpses no longer creep: the limbs of one ragdoll do not push each other any more (at rest after ~1.2 s).
- **Emre 2.0:** armed and fighting from cover; throws health or ammo with a short camera lock during which the player takes no damage; the player goes down instead of dying, Emre throws an EMP grenade and revives them (300 s cooldown).
- **Bosses:** intro close-up with a name card; blockers and a safety net keep everybody out of the sea; the laser grid of the Ch2 boss tells the player what to do and cannot stall. The Ch2 pod hall arena no longer locks the route (its leash covers its spawn points).
- **Executions:** 9 new glory kills (head rip with the head held up to the camera, arm rip, hydraulic fist, neck tear, ...) and 3 animated takedowns. The body is moved and held by the move; the camera follows the target bone. The text prompt is replaced by a marker on the enemy (key, time ring, lock-on, edge arrow; quiet cyan version for takedowns).
- **Explosive barrel** actor with torn metal pieces, scorch and wreck fire (not placed in the chapters yet).

**Tested (PIE):** `gore` 19/19, `barrel` 12/12, `takedown` 10/10, `glory` 56/56, `upgrade` 17/17, `feel` 11/11, `fparms` 27/27, `weapons` 24/24, `enemy` 17/17, `emre` 29/29, `hud` 20/20, `damage` 11/11, `slam` 17/17, `bossintro` 10/10. Screenshots of every execution looked at.

**Problems:** the chapter suites (ch1, ch1play, ch2, ch2play, bosses, arena) run after the sky and barrels are placed.

---

## 21.12.2026 · Nebil · Ch2 world pass: facility surfaces, structure, real lamps, yard rim, wayfinding

**Done:** L_Ch2 was a grey box: the same 4-5 cubes and materials everywhere (226 snow floors, 128 diamond plates, 80+ flat concrete walls), lights hanging in the air, a flat beige yard whose surface trees floated over a gap, and no wayfinding. New `Tools/Env/dress_ch2_world.py`, the same recipe as Chapter 1, in parts (each removes only its own actors):
- `materials()` makes 12 world-space instances of `M_PortWeathered` (`MI_ArcticW_*`): frost creeping up from the floor, one look per zone.
  - Z3: lab white with a steel-blue tint.
  - Z5: dark concrete with a red security band.
  - Z7: concrete with a teal band.
  - Z6: yard concrete.
  - Also concrete floors, galvanized steel, grating, and the T1 hold.
  - Physical materials are set (metal / concrete, with `override_phys_material`), so footsteps and impacts keep their surface sounds.
- `surfaces()` re-materials 141 grey-box pieces. Only slot 0 changes; size and collision stay. The big hall floors are concrete, because the grating sparkled.
- `structure()` breaks up the flat walls:
  - Z3: pilasters, ceiling beams, pipes.
  - Z2: tunnel support arches, a pipe run, a cable tray.
  - Z1: shaft girders and columns.
  - Z4: ceiling girders.
  - Z5 / Z7: bays and beams.
  - T1: hold ribs.
- `yard()` (Z6):
  - buttresses and pipes;
  - a rock rim from the wall tops up to the snowfield (Frostscape cliffs over backing boxes), so nothing floats any more;
  - snow drifts at the foot of the walls.
- `fixtures()`: every floating fill light gets a caged ceiling lamp or a wall security light, and the old light stays at 80 %. Z5 and Z7 get ceiling lamps.
- `details()`: lane and aisle lines, hazard edges, 8 zone signs, Helios posters.
- `wayfinding()`: 15 amber floor arrows along the `ch2play` route and 8 exit beacons.
- `grading()`: `W0_PostProcess_Cold` gets contrast 1.08, grain 0.1, vignette 0.5.
- 536 actors in total, tag `ArtPass_Ch2`, folder `ArtPass_Ch2/*`, all with no collision (checked: 0 with collision).
- Screenshots: `docs/levels/ch2_world_z3_cryohall.png`, `ch2_world_z6_yard.png`, `ch2_world_z2_tunnel.png`.

**Tested:**
- `ch2` 41/41.
- `ch2play` 7/8. The bot played the plane to the control room in 400-447 s, with all arenas, hacks, Frost and the exit report.
- The one failure: in both runs the bot falls into the turbine pit on the way to Z4 platform 3, at (20578, -140). It falls the same way with all 536 new actors hidden (run from `Z4 landing`), so the fall comes from before this pass.
- Editor screenshots of Z2, Z3, Z6, Z7 and T1.

**Not tested:**
- The look in PIE / packaged: `capture_image` could not grab the game viewport, so all screenshots are from the editor camera.
- Frame rate with the 69 new lights; most have no shadows.
- Footstep sounds on the new floors in play.

**Next:**
- Find why the Z4 platform 3 jump fails: is it the bot's blade timing or the platform layout?
- Chapter 1's `MI_PortW_*` instances also have the default physical material (since the 16.12 art pass), so Chapter 1 floors play default footsteps.

**Problems:** see Next.

---

## 20.12.2026 (16) · Nebil · Workbench before each boss, real bench mesh

**Done:**
- `Tools/Env/add_boss_benches.py` places a second workbench before each boss:
  - Ch1 `F1_Pier_Workbench_BeforeBoss` (18550, -1420, 0): on the T4 quay before checkpoint 05, outside the F1 boss start volume (x 19400).
  - Ch2 `Z5_Workbench_BeforeBoss` (25500, -880, -2400): in the Z5 pod room next to checkpoint 05, before the Z6 start volume (x 26100).
  - Each one has a warm lamp `<bench>_Light` (120, radius 400).
- All 4 benches (also A1 and T1) now use the Tripo mesh `SM_Aegis_Workbench` (×1.1, 57 × 110 × 106 cm). Before, they were gray-box cubes; the mesh was imported but never used.
- GDD §4.11 lists the new benches (T0, T0b, T1b).
- New check `s_benches` in `test_ch1` / `test_ch2`: 2 benches, the boss one outside the boss start volume, and each one opens the mod menu when you stand in front and hold Interact.
- `test_ch2` "Kerem's pod" now waits for the alarm and the story line together. The alarm can already be on from an earlier visit to Z5.

**Tested:**
- `ch2` 41/41.
- `ch1` 38/39: the only failure is the old crane-walkway Rusher test.
- All 4 benches opened the menu after 24 frames of holding Interact.
- Editor screenshot of the Z5 bench.

**Not tested:**
- The bench and lamp look in the lit game (only an editor screenshot).
- Buying a mod at the new benches in a real playthrough. Buying itself is covered by `mods` / `upgrade` with a spawned bench.

**Next:** none.

**Problems:** none new.

---

 · Nebil · Skill pass: game speed fix, aim look scale, FPS test suite, chapter pacing tables

**Done:** checked the game against the new gamedev skills (fps-shooter, game-feel, level-design). Nebil picked items 1, 2, 5 and 7.
- **(1) Game speed bug** (see debug.md): `UAegisAccessibilityLibrary::SetWorldTimeScale` is the one owner of the world time dilation. The game speed option now survives hit-stops and Chrono, and is applied at level start.
- **(2) Aim look scale:** while aiming, look speed is multiplied by tan(aim FOV/2) / tan(hip FOV/2): Kodiak ×1.8 zoom → 0.466. The strength is in `UAegisWeaponRules::AimLookScaleStrength` (1 = full, 0 = off).
- **(5) `Tools/Tests/test_fps.py`** (new suite `fps`):
  - TTK table: 5 weapons × 28 enemies, effective HP = health + armor. Written to `Saved/Tests/fps_ttk_table.txt`.
  - Bands:
    - fodder ≤ 1 s with the best weapon, ≤ 1.5 s with the Wraith;
    - heavies 0.5–6 s;
    - bosses ≥ 5 s.
  - Wraith fire rate at 30 / 60 / 144 FPS.
  - A point-blank hit.
  - The aim look scale.
  - Game speed through a hit-stop and Chrono.
- **(7) `Tools/Levels/chapter_beats.py`:** Ch1 (14 beats, from the LDD pacing chart) and Ch2 (9 beats, from GDD §7.2).
  - New check `s_pacing` in `test_ch1` / `test_ch2`. It checks the level-design skill rules:
    - the chapter opens with a teach beat;
    - at most 2 spikes in a row;
    - a rest and a checkpoint right before the climax.
  - It also checks that the table matches the built level: zones, every arena director, checkpoints.
  - Ch1 has one allowed exception, with its reason: the burning sprint T4 leads straight into the boss (LDD intent); checkpoints 05/06 give the save.

**Tested:**
- C++ build succeeded.
- `fps` 10/10.
- `ch2` 38/38.
- `ch1` 35/36: the only failure is the old crane-walkway Rusher at hold distance, which already failed in (14).
- `chrono` 19/19, `feel` 11/11, `access` 11/11.

**Not tested:**
- How the scaled aim look feels with a real mouse.
- Game speed in a packaged build.

**Next:**
- Not picked yet:
  - (3) recoil as a decaying offset;
  - (4) first-shot accuracy and growing spread;
  - (6) volume sliders on a dB curve.
- Decide whether T4 → F1 should get a rest beat.

**Problems:** the crane-walkway melee test (Yard) still fails: the Rusher stops 500–900 cm away.

---

## 20.12.2026 (14) · Nebil · Ch1 dry dock pit filled in

**Done:** The E1 dry dock pit is gone (Nebil: "o kuru havuzu kaldır, çok gereksiz ve bug yapıyor"). `Tools/Content/fill_ch1_drydock.py` deleted nothing. It moved the pit floor and everything in the pit up 600 cm (63 actors).
- **Floor:** level with the quay at 0.
- **Hull containers:** now cover on the floor; the 2-high rows are 500 high.
- **Exit steps:** both sets became 2-step towers (250 / 500).
- **Containers moved:** two moved to open the floor (an SE 2-high block and an E low cover).
- **Enemies and stash:** the lookout, guard, perch, patrol, Nano stash (still on the hull top, so the budget is unchanged) and `Spawn_03` were moved onto the new surfaces.
- **Pit lamps:** the 4 wall lamps stand on new poles.
- **Hidden under the floor:** the pit walls, buttresses, pipes and sign. They are kept, so this can be undone.
- **World pass:** `build_ch1_world.py` no longer has a dry gap in the sea there. Sea and quay rebuilt.
- **Tests:**
  - `test_ch1` now checks the filled floor, the towers and the hull lookout at 500.
  - `test_ch1play` has no pit; its "T3 ramp down" point moved to the open floor (10450, 2700).

**Tested:**
- `ch1play` 5/5: helipad in 209 s, E1 Storm won in 13 s, 0 stuck spots. Before this change all 4 runs got stuck in the pit.
- `ch1` 33/34.
- Traces: the heights are as built.
- Screenshot: `docs/levels/ch1_drydock_filled.png`.

**Not tested:**
- A human E1 fight on the new floor.

**Problems:** `ch1` "a melee enemy on the crane walkway gets down to the player" failed 2× (Yard, not the dry dock). The Rusher reaches the ground but stops at 527 / 775 cm against a 500 limit, and the navmesh path is clean, so it is hold distance or token behaviour. Not fixed yet.

---

## 20.12.2026 (13) · Nebil · Ch1 Yard rebuilt as a 3-layer arena; world-pass collision fix

**Done:** The Yard redesign was built (`docs/levels/Ch1_Yard_Redesign.md`, "As built"): `Tools/Content/build_ch1_yard_arena.py`, 39 actors in `B_Yard/Arena`.
- **Layers:** ground 0, terraces 250 (west strip + south terrace, joined to the loading dock), high level 500 (stack + new 28 m bridge + the crane walkway), all in one loop.
- **Landmark:** a gantry over the tanker with a red hanging container.
- **Cover:** 6 pairs of 111 cm barriers.
- **Spawn:** `Storm_Spawn_02` moved up onto the terrace.
- **Patrol:** the yard patrol's south leg now runs on the terrace.
- **Lamps:** the yard lamps went 120 -> 85; the gate stays the brightest.
- **No new loot:** the GDD stash budget is fixed, and pickups cannot be placed.

**Fixed (world pass, entry 12):** every world-pass decoration still had collision (`set_collision_enabled()` does not stick on a placed actor in the editor; `set_collision_profile_name("NoCollision")` does). The sea at z -150 was solid, so you could walk on water and the dry dock pit's exit steps had a ceiling. Now only the fire barrels are solid. The sea's gap over the pit now runs to y 1750 (the pit's north containers reach 1700). Quay walls were rebuilt: 23.

**Tested:**
- `ch1` 34/34. The first run had a fail: the stack ramp's solid base hid `Spawn_03` from the arena entry, so the base became 2 pillars.
- Editor NavMesh: complete paths from the yard ground to the terraces, the stack, the bridge, the walkway and the moved spawn.
- Traces: the surface heights are as built.
- `ch1play`: the Yard Storm fight was won in 39-51 s in all 4 runs.
- Screenshots: `docs/levels/ch1_yard_topdown_after.png`, `ch1_yard_from_dock_after.png`.

**Not tested:**
- A human Storm fight on each layer.
- Whether the Glass Cannons use the bridge.

**Problems:** `ch1play` 4/5 (or 3/5) in all 4 runs after the Yard build. During the E1 dry dock fight the bot drops into the pit's **west channel** (x 10000-10375, between the pit wall and the 5 m hull container column). Its straight-line pit exit then fails 4 times, and it ends up trying to jump the 6 m NW wall: STUCK -> teleported, and the E1 arena is not finished. The same bot passed once right after the world pass. I tried a bot change (SW exit via the channel's south end); it did not help and was reverted. Whether a human can get out of the channel without a double jump onto the 5 m column has not been checked.
**Next:**
- Fix the dry dock west channel: a level fix (steps or a ladder out of the channel) is safer for players than a bot change.
- Then play the Yard once by hand.

## 20.12.2026 (12) · Nebil · Ch1 world pass: harbour sea, quay walls, wayfinding, city backdrop

**Done:** L_Ch1 floated in a black void (no sea, empty sides, the escape boat hanging in the air, no clear way forward). New world pass, all of it in the outliner folder `WorldPass/*` (labels `WP_*`), built by `Tools/Content/build_ch1_world.py` (one function per part, each clears only its own folder, so it can be re-run):
- **Sea:** 7 big planes at z -150 with the new `M_HarbourWater` / `MI_HarbourWater_Ch1` (dark, glossy, two panning wave normals in world space). The dry dock pit and the customs lower floor are left dry.
- **Quay walls:** 27 concrete faces (`MI_PortW_DockConcrete`) from every outer slab edge down into the water.
- **Boat:** `TripoDressing_F1_Pier_EscapeBoat_StandIn_913` lowered 52 cm, so it sits in the water.
- **Atmosphere:** fog takes its colour from the night HDRI cubemap; volumetric fog scatters more; the moon has volumetric scattering 2. Old values are printed by `atmosphere()`.
- **Wayfinding:** 30 amber floor arrows (decal `M_FloorArrow`) at every turn of the critical path plus one every 15 m; 12 amber beacons with lights over the area exits. Both are taken from the bot route `ROUTE` in `test_ch1play.py`.
- **Landmarks:** 6 burning-barrel spots (Tripo fuel barrels, Vefects `NS_Fire_Floor_01`, a warm shadowed light): Yard, Plaza, Customs, Dock N, Quay, Pier.
- **Backdrop:** a city skyline on the north and south shores (81 towers with the lit-window material `M_CityWindows`, red aviation lights), a container terminal with 6 gantry cranes, and 3 ships at anchor.
- Textures and materials are generated by `Tools/Content/ch1_world_assets.py` into `/Game/Aegis/Environment/World`.

Plan only, nothing built: `docs/levels/Ch1_Yard_Redesign.md` (Doom-style 3-layer arena for the Yard, with a top-down).
**Tested:** `ch1` 34/34; `ch1play` 5/5. The bot played bridge -> helipad in 225 s, with no stuck spot, no fall into the sea, and all 5 arenas fought. Editor screenshots: the pier and boat, the city from the quay, the overview.
**Next:**
- Walk through it once in PIE and judge it: arrow brightness, how much the city stands out, fog.
- OK the Yard redesign plan, then build it.
- Then the Plaza and the Drydock with the same recipe.
**Problems:** the sea is a plane without collision; a fall off the quay still lands on the old sea bed (z -320), as before. Not yet tested in PIE: performance with volumetric fog plus the 340 new actors (all have shadows off except the fire lights).

## 20.12.2026 (11) · Nebil · Ch1 helicopter: main rotor spins round its hub

**Done:** The MH-6 main rotor swung round the mast instead of spinning in place. `DA_HelipadScene_Ch1.MainRotorPivot` was the centre of the rotor mesh's bounding box (-12, 4, 203); with 5 blades that box is not centred on the hub. A circle fit through the 5 blade tips gives the hub at (-10.5, -22.0) (tips 318.4-318.7 cm from it, and the RotorHub mesh sits at -10.6, -21.8): `MainRotorPivot` is now (-10.5, -22, 203). Tail rotor pivot was already right (tip circle centre = (4, -381.5, 177.9)). No code change (the C++ default in `AegisHelipadSceneData.h` still says -12, 4: only used for a new data asset).
**Tested:** L_Ch1 in the editor, rotor pivot turned through 5 angles: the hub point stays put (0.0 cm); the old point travelled on a 64 cm circle.
**Next:** watch the helicopter scene at the end of Ch1 once.
**Problems:** none.

## 20.12.2026 (10) · Nebil · Every enemy drops pieces of its own model when it is dismembered

**Done:** All 28 enemy / boss data assets still used the three old limb sets (`SM_Rusher_Gib_*`, `SM_Support_Gib_*`, `SM_GlassCannon_Gib_*`) cut from the old models, so a Tripo enemy dropped an old enemy's arm or head. `Tools/Content/make_gibs.py` was run on each enemy's own `CharacterMesh` (new `Tools/Content/regib_all_enemies.py`): 140 new pieces in `<model folder>/Gibs/SM_<model>_Gib_*` (Paragon Kallari / Belica: in the data asset's folder), and every `GibPieces` entry points to them. The old three sets are no longer used (left in place, recycle later). `test_gore.py`: new check that every enemy type's pieces come from its own model; the Rusher cases expect `SM_Ch1_Fedai_Gib_*`.
**Tested:** asset check: 0 data assets still point to an old piece; piece sizes look right (arms 33-50 cm, legs 55-71 cm, heads 10-23 cm). The `gore` / `glory` suites were NOT run: the user was in PIE (main menu), so the run was cancelled.
**Next:** run `gore` and `glory`; shoot a limb off a few Ch1 / Ch2 enemies and look. Odd pieces to check: `SM_Ch2_CryoJuggernaut_Gib_Head` (only 124 triangles, most of the helmet may be skinned to the neck), `SM_Boss_Malik_Gib_ArmR` (72 cm, the weapon is part of the mesh), Paragon Kallari / Belica arms (100-147 cm: blades / hair in the mesh).
**Problems:** none known.

## 20.12.2026 (9) · Nebil · Glory kill sounds more brutal (bone crunch, wet flesh, body thump)

**Done:** The glory kill hits (`SFX_Glory_Stab / Punch / StockHit / Rip / HeadPop`, also used by `DA_Gore` for limb-off / head-off) were rebuilt in `Tools/Content/make_real_sfx.py` from the CC0 recordings already used: each hit now stacks the impact, a bone crunch (short slices of qubodup's crack recordings), wet flesh (squish / slime), a low body thump (Lyra grenade thump pitched down and low-passed) and a wet tail; 0.6-1.3 s instead of 0.3-0.9 s, +1.5 dB. Low (<200 Hz) energy went from 13-58 % to 44-65 % of the sound, the cracks stay on top. BladeOut unchanged.
`import_real_sfx.py` now runs only as `__main__`: an `exec` with a module name had reimported every SFX (and crashed the editor on a UObject ref-count assert); the extra reimports were reverted with git.
**Tested:** suites `glory` 53/53; `gore` 17/18 (the known "corpse bleeds out into a pool" failure, open since before). Asset registry: all five are still referenced by `DA_FPRig` (Rip / HeadPop also by `DA_Gore`). Duration, class SC_Player and volume checked after the import.
**Next:** listen in a real glory kill. Too much? Lower the thump numbers (the `W + "thump_0x"` layers) or `ADJUST["SFX_Glory_"]` and run `make_real_sfx.py <wav folder> Glory` + `import_real_sfx.run(("SFX_Glory_",))`.
**Problems:** the source WAV folder lives in the session scratchpad (`scratchpad/wav`), not in the repo.

## 20.12.2026 (8) · Nebil · Player hurt feedback (Doom style): edge flash, direction arcs, grunts, low health state, view punch, visor crack

**Done:** Taking damage only gave a small camera shake. Now (numbers in `DA_FeelTuning` "Hurt" and `DA_HUD` "Hurt"):
(1) edge flash, blue while the plates take the hit, red when health does, stronger for bigger hits (0.4 s);
(2) red arcs around the crosshair pointing at the attacker, they follow him for 1.2 s (up to 6);
(3) sounds: Kaelen's pain grunts (6 light, 4 heavy for 25+ damage, at most one per 2.5 s, generated with his ElevenLabs voice, split/trimmed by `Tools/Content/trim_vo.py`), metal tick on a plate hit (`SFX_Chain_Hit`), metal crack when a plate breaks (`SFX_Break_Metal`);
(4) low health under 25 %: red screen edge beating with a heartbeat (`SFX_Hurt_Heartbeat`, a non-looping copy of the Chrono heartbeat), wounded breathing every 7 s, pale colours + vignette (own `HurtPostProcess` component, so it does not fight Chrono), world sounds muffled (`MIX_LowHealth`, SC_World low-pass 2500 Hz);
(5) view punch away from the attacker for hits of 12+ damage (max 3°, scaled by the camera shake option);
(6) glass crack on the visor when a plate breaks (four mirrored looks), visor interference bars when the last plate goes.
The HUD listens to the player's `OnDamaged` / `OnArmorPlateLost`. Textures `T_HurtEdge`, `T_VisorCrack` made by `Tools/Content/make_hurt_textures.py`.
**Tested:** PIE L_Ch1 hits from the right / front-left / behind: arcs at 90 / -60 / 180, blue then red flash, punch 1.5-2.8°, `au.DumpActiveSounds` lists SFX_Chain_Hit, VO_Kaelen_Hurt_*, SFX_Break_Metal, VO_Kaelen_HurtHeavy_*, heartbeat and VO_Kaelen_LowBreath_01. Screenshots: Saved/VibeUE/Captures/capture-game-20261220-184221.png (arc + crack), -184305.png (low health + crack + arc). Found and fixed: the Chrono heartbeat loops, so every beat had started another endless copy. Suites: `hud` 20/20 (5 new checks; the Bio-Gel check now heals only to half), `damage` 11/11, `feel` 11/11, `armor` 8/8, `voice` 13/13.
**Next:** the user listens and plays: are the grunts too frequent, is the low health look too strong, is the crack too much over the aim. All in the two DAs.
**Problems:** none known.

## 20.12.2026 (7) · Nebil · Voice-over for every line already in the game (75 lines, ElevenLabs)

**Done:** All 75 Turkish lines that exist in the game now have a voice: Valkyrie 10, Emre 46, Vural 8, Kaelen 4, Malik 3, Guard (log entries) 2, Terminal 2. One take each, no retries, ~2.2k of the 40k monthly ElevenLabs characters (Starter). Voices: Valkyrie = Ayse (calm female), Emre = Efe (energetic young), Vural = Seyfullah Kartal (older, deep), Kaelen = Yavuz Türkmen, Malik = Arif Yaşaroğlu, Guard = HAKAN, Terminal = Busra. Sources `Tools/Content/Audio/VO/*.mp3`, line list `Tools/Content/vo_lines.json`, assets `/Game/Aegis/Audio/VO/<Speaker>/VO_<Speaker>_<nn>` (SoundWave, class SC_Voice, so the Voice slider controls them). New data class `UAegisVoiceTable` (`DA_VoiceTable`, line text -> recording, built by `Tools/Content/make_voice_table.py`), linked in Project Settings > Aegis Gameplay > VoiceTable. `UAegisSubtitleSubsystem::Push` / `SayOnce` play the matching recording 2D (a new line of the same speaker cuts the old one) and keep the subtitle up for the whole recording; story triggers and the helipad scene wait for the recording before the next line. So every line source (story triggers, helipad scene, Valkyrie, Emre barks, weapon pickups) is voiced without per-line sound slots. Lines not built yet got no voice. Licence: `ThirdPartyLicenses/ElevenLabs_VO.md`.
**Tested:** every line text in DA_CombatTuning, DA_CompanionTuning, DA_HelipadScene_Ch1 and all story triggers / pickups in L_Ch1 and L_Ch2 has a recording (76 uses, 0 missing). PIE: a Valkyrie and a Vural line start their recording (subtitle time = recording + 0.4 s: 2.48 s / 7.28 s), a line without a recording keeps its own time. Suites: `voice` 13/13 (2 new checks: Valkyrie lines start recordings; 75 recordings, none under 1 s), `ch1story` 10/10 (cut wait raised to 40 s, the voiced lines are longer), `emre` 19/19.
**Radio:** Vural's 8 lines play through `SEC_Radio` (`/Game/Aegis/Audio/Mix`: `SEP_Radio_HighPass` 450 Hz -> `SEP_Radio_LowPass` 3000 Hz -> `SEP_Radio_Drive` wave-shaper 2.5, +2 dB), set as the source effect chain of every VO_Vural wave by `Tools/Content/make_radio_fx.py` (checked: chain on all 8 waves, a Vural line starts in PIE; not heard by ear).
**Next:** listen in play (level of the voices next to music and gunfire, how strong the radio filter is); the editor was unfocused, so nothing was heard by ear. New lines need a new generation + a row in vo_lines.json + `make_voice_table.py`.
**Problems:** a line whose text is changed later loses its voice (the table key is the text); `voice` suite check lists all 75 keys.

## 20.12.2026 (6) · Nebil · Ch1 helipad scene: the evac MH-6 lands, Emre jumps out, Vural's message

**Done:** The GDD §7.1 chapter-end cutscene was only subtitles (Emre and Vural spoke inside `Ch1_Story_AfterMalik` with nobody there). New `AAegisHelipadScene` (AegisUI) + data `UAegisHelipadSceneData` (AegisGameplay), asset `/Game/Aegis/Data/Story/DA_HelipadScene_Ch1`, placed by `Tools/Env/place_ch1_story.py` as `Ch1_Story_HelipadScene` on the Ch1 helipad (trigger on the jetty past the Breacher, waits for Malik dead). The helicopter (MH-6 Little Bird, Fab, Hephaestus Studio, our own graphite `MI_MH6_*` materials) flies in over the sea on a curve with bank and flare, settles on the pad with spinning rotors; Emre (BP_Emre) jumps out of the cabin, stumbles on landing (`AM_Support_GloryHit_Back_Tripo`), walks to the player (follows if the player walks on) and stops beside the line of fire (MeetSideAngle 40°, GDD §4.13), turns to him and says his line, then Vural on the radio; his lines wait until Malik's last words are over (`WaitForStory`). Then a cut: fade to black, a dark room with a dim screen and an ember, Vural types "Yemi yuttular. Sibirya'yı hazırlayın." -> "[ GÖNDERİLDİ ]" (HUD `DrawCutCard`), and the scene opens the chapter report. `AAegisChapterExit` got `bLocked`: the helipad exit no longer ends the chapter on touch while the scene is running. All numbers (flight path, times, door, jump, meet distance, cut timing, sound slots) are in the DA. Emre's two lines were removed from `Ch1_Story_AfterMalik`. Licence: `ThirdPartyLicenses/MH6_LittleBird.md`; the four MH-6 meshes are git-ignored (Fab), the MI_MH6 materials are in the repo.
**Tested:** PIE L_Ch1, screenshots of the approach over the sea, the landed helicopter, Emre beside the player, the cut card and the report (Saved/VibeUE/Captures/capture-game-20261220-1451*.png, -1453*.png, -1454*.png). Suite `ch1story` has 3 new checks (helicopter flies in from 26 m and lands at 0 cm; Emre walks to the player, not in the aim line, exit locked; cut then report): 10/10. `ch1play` 5/5, `emre` 19/19. Emre first stood still at the landing spot: the meet point beside the player lay just off the jetty edge, outside the navmesh, and the AI dropped the order. New `AAegisCompanion::MoveNear` projects the spot onto the navmesh (1.5 m search) and reports failure; the scene then tries the other side, then straight toward the player. `MoveToHack` uses it too.
**Sound:** `SFX_Helicopter_Rotor_Loop` (CC0, aquinn, 2.9 s seamless loop cut by `Tools/Content/make_heli_loop.py`, class SC_World) with the new `ATT_Helicopter` (full volume within 15 m, gone by 105 m) is `DA_HelipadScene_Ch1.RotorSound`: it fades in with the approach, follows the helicopter and fades out at the cut (checked in PIE: the rotor audio component plays from the approach to the cut and stops at the cut; not listened to: the editor was unfocused, so au.DumpActiveSounds showed 0). `SFX_Helicopter_FlyBy` (CC0, WuxiaScrub) imported, not used yet. Licence lines in `ThirdPartyLicenses/CC0_Sounds.md`.
**Next:** listen to the rotor loop in play (loop seam, level next to the dialogue). The decoded sources are in `/Game/Aegis/_Scratch/HeliSrc` (not saved). 43 unused imported FBX material instances and 4 redirectors are left in `/Game/Aegis/Vehicles/MH6/Parts` (git-ignored); move them to the recycle bin when the scene is final. The user has not watched the scene yet.
**Problems:** a member without the MH-6 meshes sees the scene without the helicopter (Emre still jumps out of thin air); steps in the licence file.

## 20.12.2026 (5) · Nebil · Tripo enemies: retarget facing fix (arms/legs), MeshYaw -90

**Done:** "The left arms of the enemies stay far back" came from the retarget: Paragon heroes face +Y, Tripo faces +X, and the FK chains / auto-align copied world-space directions, so Tripo arms were 50-105° and legs 25-80° off the source. RTG_Kallari/Murdock/Belica_To_Tripo now reset both retarget poses, turn the Tripo pelvis 90° to the hero's facing, auto-align every bone below it and switch the "Run IK Rig" op off. 91 `_Tripo` clips (Rusher, GlassCannon, Support, Malik, also the A_<Arch>_* clips) regenerated in place (montages keep their references). The clips now face +Y, so 26 Tripo EnemyData got MeshYaw 0 -> -90. PA_Ragdoll_Tripo rebuilt (elbow/knee hinge axes come from the new Jog_Fwd_Tripo). New re-runnable `Tools/Content/fix_tripo_retarget.py`; `setup_tripo_enemies.py` (align_retarget_pose, MESH_YAW) and `fit_armor_plates.py` (forward from the hips, not mesh_yaw) updated. test_gore: the limb kill shot aims and taps again when the Wraith spread misses a small hand target; the pool check prints the corpse state.
**Tested:** limb direction error source vs Tripo on Jog_Fwd: Kallari arms 9° / legs 4°, Belica 3° / 6°, Murdock 8° / 4° (before 50-105° / 25-80°). PIE Ch2 with BP_Enemy Rusher/Support/GlassCannon/Elite: face the player, arms forward on the weapon, run the right way (Saved/VibeUE/Captures/capture-game-20261220-042907.png, -042917.png). Suites: enemy 17/17, elite 16/16, support 17/17, glasscannon 20/20, bosses 24/24, variants 19/19, armor 8/8, glory 53/53, takedown 9/9, detection 14/14, emre 19/19, gore 17/18.
**Next:** the Steel / Grux / Howitzer Paragon packs are not on this PC: 34 Tripo clips of Frost, IceBreaker, CryoJuggernaut, SandClaw, PlasmaMortar and Haddad keep the old twisted retarget (now also turned by MeshYaw -90). Add the packs from Fab, then run `fix_tripo_retarget.py` again. Move /Game/Aegis/_Scratch/RetargetTest and RetargetCheck to the recycle bin.
**Problems:** gore "A corpse bleeds out into a pool" fails: after a flesh shot the Rusher stands in a bent stagger pose; a non-bullet kill (apply_damage) from that pose throws the ragdoll 2-4 m up and it is still in the air when the pool trace runs (PoolDelay 1.2 s). A bullet kill from the same pose (peak 1.1 m) and kills from idle make a pool. Cause in the ragdoll start not found yet.

## 20.12.2026 (4) · Nebil · Stash crates with a glow, loot per enemy role, 3 Bio stashes in Chapter 2
- **Done:** `AAegisStash` uses `DA_EconomyTuning.StashMesh` (`SM_wooden_military_crate`, PolyHaven CC0, already in `ThirdPartyLicenses/ambientCG_PolyHaven.md`, scale 0.9) instead of the gray box cube, also in the editor (it loads the DA from the project settings when there is no game instance). A closed stash glows in its resource colour: overlay `M_StashGlow` (additive Fresnel edge, slow pulse, Glow 0.8) + a small shadowless light above it (120, radius 220 cm); opening it removes both. New `IsGlowing()`. `FAegisLootBaseRow` got `ArmorShardChance` and `BioFragmentChance` (Bio-Polymer fragments had no source before). `DT_LootRules` ammo / Bio-Gel / armor shard / Bio fragment: Rusher 30/12/10/0 %, Support 20/35/5/5 %, Glass Cannon 45/10/5/0 %, Elite 80/60/75/25 %. Chapter 2 got 3 Bio-Polymer stashes (1 unit each, all Exploration): `Z3_Stash_Bio_BehindTank` (behind nitrogen tank 6), `Z5_Stash_Bio_Corner`, `Z6_Stash_Bio_BehindTank` (behind big tank 0); Chapter 2 stashes now Nano 4 / Bio 4 (budget 5 / 4).
- **Tested (PIE):** screenshots of a Bio crate (Z5, 2.5 m and 7 m) and a Nano crate (Z2, 6 m): green / blue edge glow, readable in the dark room; opening `Z5_Stash_Bio_Corner` -> Bio-Polymer 0 -> 1, glow off. Placement: no overlap, 2.5-3.8 m from walls / tanks. Suites: `loot` 22/22, `economy` 7/7, `arena` 21/21, `ch2` 36/36. `test_loot.py` now reads the Rusher row from `DT_LootRules`, allows the extra base shard on glory kill / takedown, and spawns the magnet pickup at 2.4 m (the scatter uses the same seeded stream, so new rolls had pushed it out of the 3.5 m magnet).
- **Next:** Chapter 1 stashes are Nano 6 / Bio 3 (budget 5 / 4). The crate is olive green, so the Bio glow reads less than the Nano one; the user has not seen it in play yet.
- **Problems:** none known.

## 20.12.2026 (3) · Nebil · Boss / mortar area attacks: projected warning ring, real blast, burning fuel
- **Done:** `AAegisMortarShell` (boss mortar rain / fuel throw / ground slam, Plasma Mortar, death blasts) no longer draws two flat engine cylinders. The warning is a decal projected on the floor (`M_TelegraphDecal`: glowing edge ring in the attack colour, fill that grows to the edge over the telegraph time, fast blink in the last 0.5 s). The blast is `NS_IndoorExplosion01` (Fab, Cinematic Indoor Explosion) sized by the radius and tinted by the attack colour (saturated, so Frost's pale blue reads blue). Malik's fuel throw leaves 6 flames of `NS_Fire_Floor_01` + a looping fire sound (Fab, Perfect Fire VFX) for 4 s, look only (no damage). All numbers and assets in the new `DA_TelegraphFX` (`UAegisTelegraphFXSettings`), linked from `DA_CombatTuning.TelegraphFX`. Both Fab packs are git-ignored like Frostscape (licence notes in `ThirdPartyLicenses/`). Suite `bosses` has two new checks (ring visible, fuel burns after the blast): 24/24; `variants` 19/19, `enemy` 17/17.
- **Sound:** CC0 explosion `SFX_Explosion_Big` (Joth, OpenGameArt) is `DA_TelegraphFX.BlastSound`, with `ATT_Explosion` (full volume to 12 m, fades out by 72 m) and `SCON_Explosion` (at most 3 at once, oldest stops), class SC_World (checked in PIE with au.DumpActiveSounds: plays at 0.8 on the blast, next to the fuel fire loop at 0.35; listening by ear still open); 4 more CC0 variants imported (`SFX_Explosion_01..04`, not used yet). Licence: `ThirdPartyLicenses/CC0_Sounds.md`.
- **Next:** random pick + pitch between the 5 explosion sounds (the VibeUE SoundCue service could not open the new cue `SFX_Explosion`, which is still empty and unused). The blast smoke builds over ~1 s and hangs 2-3 s: when Frost drops 6-12 shells at once the arena fills with smoke, lower `BlastSizePerRadius` if it hides too much.
- **Problems:** a member without the two Fab packs sees the ring but no blast or fire (the DA reference is empty on their PC); they add both packs from their Fab library.

## 20.12.2026 (2) · Nebil · Ch1 tidy pass: one container style, no blockout stand-ins
- **Done:** L_Ch1 looked random: two container styles mixed (32 flat blue/orange/green blockout boxes next to 291 red Tripo containers) and blockout stand-ins built from the wrong meshes (card table = flat pillar, crates = squashed barrels, van = squashed container, forklift = squashed platform, office chairs = pillar slices, sandbags = wall slabs, crane cabin = squashed container). Each stand-in now hides its mesh (collision kept, so paths and cover are unchanged) and a real asset with no collision sits in the same box (`ArtPass/Tidy`, label `Tidy_<old label>`, stand-ins tagged `TidyHidden`). New `M_TripoPBR_Tint` (copy of M_TripoPBR_v2 + Desaturate/Tint) and `MI_Port_Container_40ft_Blue/Green/Orange/Grey`; the Tripo containers get one colour per stack/row (115 red, 70 blue, 55 green, 37 grey, 12 orange). Every second wall buttress and pipe bracket hidden (132; they had no collision). C2 crane legs painted orange steel, camp tarp corrugated steel. Backup of the old map: `Saved/Backup/ch1_tidy_20261220/`.
- **Next:** the C2 plaza still has four plain square crane legs; a real gantry crane mesh would read better. The B1 yard is big and empty in the middle (cover only).
- **Problems:** the ch1play bot can still get stuck in the SW corner of the dry dock pit between the container stack and the west wall (seen once in 2 runs, collision there unchanged by this pass).

## 20.12.2026 · Nebil · Play-through bots for Ch1 + Ch2, two boss bugs fixed
- **Done:** Frostscape (Fab, Standard License) installed under `Content/Frostscape/` (git-ignored, 970 MB; every member adds it from Fab, see `ThirdPartyLicenses/Frostscape.md`); L_Ch2 has 0 missing references. New suite `ch2play` (`Tools/Tests/test_ch2play.py`): a bot plays Ch2 like a player with real input from the plane to the control room (elevator, 5 arenas, door hack, turbine jumps timed against the rotor blades, 3 laser hacks guarding Emre, Frost, exit report). Dev option `builtins.aegis_ch2play_from = "<step>"` starts at a step. `ch1play` bot fixes: dry dock pit exit from the foot of the steps, pump shotgun fired once per press, gives up on a target that loses no health for 4 s.
- **Fixed (game):** (1) a plated boss died to one bullet when a plate broke (`bWeakPointKills` also hit bosses; Frost 4000 hp took 4753 from one Wraith shot) -> bosses now take x2 on the weak point (`AegisEnemyBase.cpp`). (2) Frost walked out through the first open laser strip and was killed before the other two hacks -> `AAegisFrostArena` keeps him behind the laser line and at 0 damage until the grid is fully down (`CageMargin`, `IsBossCaged()`). After the fix: 0 hits before the grid fell, Frost beaten in 26 s.
- **Next:** turbine platform 4 -> 5 (750 cm diagonal + rotor at x 22450) still costs the bot 1-2 falls per run; Emrecan may want a wider landing or a slower rotor there. Ammo is tight: the full bot run reached Frost with 2 + 0 kinetic rounds (he still fell in 24 s, Breacher + pickups); consider an ammo cache before the yard.
- **Problems:** `run_suites.py` saves the open level before PIE, so restore the umaps with `git restore` after a test run.

## OPEN WORK (13.12.2026 request, Karahan) - resume here after any stop
Quality bar: Doom Eternal / Ultrakill / Trepang2 / F.E.A.R.; verify each in PIE with screenshots.
1. [done, pushed 75c73da] Ragdolls: jointed PA_Ragdoll_* , no stretch, no sliding corpses.
2. [done, suites green 13.12] Native movement (friction 14, braking 9000, gravity 1.75, jump Z from DA) + no speed lines; mouse smoothing off. Tests fixed to read the DA; re-run suites movement + chrono.
3. [mostly done] F.E.A.R. Chrono: starts full, passive regen, pulse ring material M_PP_ChronoPulse, heartbeat/enter/exit SFX, cold high-contrast look. Left: verify regen in PIE, visible tracers in Chrono.
4. [done, pushed bbe17df] FP arms: Belica heavy-armour sleeves (other slots hidden by material section), grip pose from her idle, hip carry per weapon, stock-jab melee, depth scale 0.45 + near clip 5. Suite `fparms` 27/27.
5. [done, suite `glory` 53/53] Animated glory kills: 9 FAegisFPMove moves (front/back/air x blade/fist/stock, `Tools/Content/fp_glory_moves.py`, set by `setup_fp_arms.py`), enemy flinch montages (`setup_glory_reacts.py`), wrist blade (housing + sliding blade), per-blow hit feel, eye kept out of leaning bodies (`ExecutionEyeClearance` + rig ReachExtra). Checked by screenshots (all 9 on Rusher).
6. [done, suite `gore` extended] Blood + cybernetic fluid: `UAegisGoreSubsystem` (instanced ballistic droplets, pooled splat/pool decals, pumping stump streams, sparks-only with reduced violence), `DA_Gore` + materials/textures (`Tools/Content/setup_gore.py`, `make_splat_textures.py`), stump/neck caps + meat/machine chunks on every cut, bullet-hit sprays, pools under corpses. Dismemberment by hit location existed (killing shot).
7. [done, suite `slam` 17/17] Ground slam by height: power 0..1 from 600 to 2400 cm (radius x1.75, damage x2; GDD values at 600 cm / low slam), enemies thrown, physics pushed, `AAegisBreakableProp` (DA_Break_Crate / Barrier / Cabinet, Voronoi pieces from `Tools/Content/setup_slam.py`, bullets chip them), `AAegisShockwaveFX` (crack decal, dust / water ring + wall, debris, flash, hydraulic puff `SFX_Slam_Hydraulic`), metallic step under 600 cm. Test area SlamTest on L_Test_Movement (-600,-2300).
8. [done, suites `loot` 22/22 + `gore` 18/18] Blender props in the game: loot pickups show SM_Loot_* (FAegisPickupLook.Mesh/MeshScale, glow slot in the GDD §4.7 colour, small coloured light, hover/bob/spin; `Tools/Content/setup_loot_models.py`), armor chips SM_ArmorFrag_Shard_*, shed plates SM_ArmorFrag_Plate_* (`ArmorChipMeshes` / `ShedPlateMeshes` on all 28 enemy DAs), wrist blade M_WristBlade (brushed steel, honed cyan edge; `Tools/Content/setup_blade_material.py`). The "giant blue spheres" were the gray box pickups.
9. [done] 8 enemies on L_Test_Movement (3 test Rushers + Playground_Rusher_4/Elite/Tank/Support/GlassCannon, `Tools/Env/place_playground.py`, tag `Playground`; `aegis.Test.NoPlayground 1` set by run_suites removes them in tests). Full regression of 33 suites: all 33 green (30 at once; chrono look blend, loot bob sampling and the variants ring timing passed on re-run, the loot bob check now samples a full second). Committed + pushed.

## 17.12.2026 (3) · Emrecan · Chapter 2 snow, cold visor, music and ambience
- **Snow:** new `AAegisSnowfall` (C++). Instanced flakes drift with the wind, gust, swirl and wrap round a box that follows the camera, so a few thousand fill the view at any speed; fast flakes stretch into streaks. Two in L_Ch2_WhiteSilence (`Tools/Content/setup_ch2_ambience.py`, tag `Ch2Amb`):
  - `Snow_Blizzard` over the snowfield and down the shaft: 6500 flakes, hidden while the camera has a roof above it (cargo plane, under the rim).
  - `Snow_IceDust` inside the facility: slow ice crystals hanging in the cold air.
  - The pod courtyard has the snow plates of the surface above it, so it stays a covered hall (no snow falls there).
- **Cold visor (GDD §7.2 "the breath fogs the visor"):** the HUD draws frost growing in from the visor rim (strong outside, light inside, fading in about a second) and the breath fogging the lower visor every ~4 s. Textures `T_VisorFrost` / `T_VisorBreath` are made in code.
- **White-out:** a local fog volume over the snowfield (extinction 0.07/m, about 25 m of clear sight). 0.9 was a total white-out.
- **Music and sound (Chapter 2 had no music at all):** `MUS_Ch2_Explore` (sparse metallic pings over a cold D minor drone) and `MUS_Ch2_Combat` (heavy drums, percussion of cracking ice, pulsing bass) are made in code, 90 BPM and 16 bars, so they crossfade in sync. The facility room tone is `AMB_Ch2_Facility`. All come from `Tools/Content/make_ch2_music.py`, and Chapter 2 is registered in `UAegisAudioSettings`.
- **Positional sound:** steam leaks along the tunnel, the four turbines, cryo-pod refrigeration (pod hall, Kerem's pod, yard), and wind in the shaft. The snowfield wind now has a range; before, it was heard inside the whole facility.
- **Bugs found:**
  - Five Chapter 2 one-shots were missing on disk: ice freeze, ice shatter, nitrogen burst, laser off and door open. `setup_ch2_mechanics.py` imported them without saving, so these Chapter 2 events were silent after an editor restart. They are re-imported and saved, `DA_Break_IceWall` points at the shatter again, and the script now saves every sound.
  - The frozen steam sheets were burnt-out white discs. They used an unlit cloud whose colour was far above the dark exposure. They are now dimmed to the scene, and the cloud edge is softened (Fresnel exponent 1.3).
- **Tests:** `test_ch2` has a new `s_ambience` step (9 checks): blizzard hidden in the plane, live on the snowfield, visor frost and breath, the facility switches to ice dust and clears the visor, Chapter 2 music plays, all Chapter 2 sounds exist, positional ambience is placed and the wind has a range. `Tools/Tests/look_ch2.py` is a screenshot helper (`look_start()`, `look(n)` for 8 spots). Results: ch2 36/36, hud 14/14, ch1 34/34.
- **Next:** Chapter 3 (plan in docs/art/CH3_CRIMSON_TEMPLE_PLAN.md) once the disk has space.

## 17.12.2026 (2) · Emrecan · Chapters 1-2 made playable end to end: fixes, Chapter 2 mechanics, Chapter 3 plan
- **Bugs found in a full read of both chapters (fixed):**
  - Dying before the first checkpoint left the player dead for good (review 14.12 #1): now he respawns at the chapter start. `UAegisSaveSubsystem::BeginLevel` (called from the player's BeginPlay) binds the death handler in every map; before, it was only bound once a checkpoint was touched.
  - A checkpoint from the previous chapter carried into the next map (the subsystem outlives the map): a death in Chapter 2 sent the player to Chapter 1's coordinates. The checkpoint now remembers its map and is dropped elsewhere.
  - Falling off the world was an endless fall (review #2): `FellOutOfWorld` on the player counts as a death and respawns; KillZ is set on both maps (Ch1 -2500, Ch2 -4400).
  - No death screen (review #4): the HUD shows a dark red "NEURAL LINK LOST" screen until the respawn, and a dead player can no longer move or shoot.
  - A boss attack and the generic enemy attack could run at the same time (review #5): `StartAttack` waits while a boss attack is animating.
  - Weapons were lost between chapters (every map started with the Wraith only, so Chapter 2's main weapon, the Breacher, was never there). The chapter exit now carries weapons, ammo, health and armor into the next map.
  - Nobody ever got a boss weapon: the Breacher now appears on the jetty after Malik, the Kodiak in Frost's armory (`AAegisWeaponPickup`).
  - Emre could be destroyed: his catch-up teleport put him behind a falling player, below KillZ, and with no Emre no terminal can be hacked (soft lock). He now only catches up to a player on the ground, onto the navmesh, and comes back next to the player if he ever falls out.
  - Rain fell through roofs in the tunnel and customs (16.12 open item): the streaks hide while the camera has a roof above it.
  - A boss standing near a hack terminal paused the hack for ever (Frost waits at the laser grid right next to the terminals): bosses no longer block hacking.
  - Chapter 2 layout: open edges where the player could walk into the void (snowfield, rim, gallery sides, the yard's west side), a 2 m drop at both turbine gallery doors, a stash floating in the air. All closed or given a floor.
- **Chapter 2 mechanics (new C++, GDD §7.2):** `AAegisElevator` (shaft ride with the ambush at the bottom), `AAegisHackBarrier` (hack door #1 and Frost's laser grid, one strip per terminal, bullet-proof while up), `AAegisNitrogenTank` + `UAegisFreezeComponent` (burst freezes enemies within 5 m for 4 s, slows the player to 50 % for 2 s; a slide kick or a ground slam shatters a frozen enemy with glory kill loot; a boss in the burst loses his plates; heavies like the Cryo Juggernaut don't freeze), breakable ice walls in front of both turbine stashes, `AAegisRotatingHazard` (four turbines sweeping the gaps; a hit knocks you into the pit), `AAegisFrostArena` (red alarm at Kerem's pod, the yard wakes Frost behind the grid, cold aura cancelled by heat vents, phase 3 storm fog, fog lifts on defeat).
- **Story:** `AAegisStoryTrigger` plays the GDD lines as subtitles: Ch1 briefing, empty cell, Malik's last words, suppressor failure, Emre's arrival; Ch2 first talk, Emre's duct, nitrogen hint, guard diary (innocent intel), evac terminal (L4 line, never read out), ambush, flight logs with Vural's 1.5 s silence.
- **Content:** `Tools/Content/setup_ch2_mechanics.py` (materials, ice and tank fracture pieces, DAs), `Tools/Content/make_ch2_sfx.py` (8 sounds made in code: freeze, shatter, nitrogen burst, laser off / hum, door, elevator, blizzard wind). Art: `Tools/Env/dress_ch2_interior.py` (glacier walls in the carved tunnels and gallery, frozen steam, ice rocks). Ch1: `Tools/Env/place_ch1_story.py` (run it again after a Ch1 rebuild).
- **Tests:** new suites `ch2` 28/28 (content, start kit, bounds and KillZ, elevator, hack door, nitrogen freeze / shatter / slow, ice wall, turbines, the Frost fight from alarm to Kodiak and the flight logs) and `ch1story` 7/7 (briefing, death without checkpoint, KillZ, cell, Breacher after Malik, carry-over into Chapter 2). Full regression of all 35 suites green: access 11, alarm 13, armor 8, arena 21, arsenal 17, bosses 22, ch1 34, ch1play 5, ch1story 7, ch2 28, cheats 10, chrono 19, damage 11, detection 14, economy 7, elite 16, emre 19, enemy 17, feel 11, fparms 27, glasscannon 20, glory 53, gore 18, hud 14, loot 22, mods 22, movement 31, phaseb 24, slam 17, support 17, takedown 9, upgrade 17, variants 19, voice 11, weapons 24. Timing checks in glory / gore / chrono failed once while the PC was busy and passed on re-run.
- **Test fixes (the game was right, the tests were not):** `movement` expected +5 % even when the slide was already above `SlideJumpMaxSpeed` (GDD: "up to the max"); `variants` measured the death blast by health + armor while the mutant's armor chips were being picked up, now it counts the hits; `arena` crashed passing a garbage-collected enemy to `IsValid`; the `ch1play` bot walked into the fuel tanker after loot with three Rushers on it, and froze on a container edge with an enemy right below it.
- **Chapter 3:** build plan in `docs/art/CH3_CRIMSON_TEMPLE_PLAN.md`; it needs about 15 GB of free disk for the Megascans desert set.
- **Not done:** snow particles in the air (only wind sound and fog so far), Kerem's model (Tripo credits), cinematics (the scenes play as subtitles while you walk).

## 17.12.2026 · Emrecan · Emre on screen, Chapter 2 grey box and first art pass
- **Emre has a body:** `Tools/Content/setup_emre_tripo.py` puts `SK_Emre` on `BP_Emre` with the support enemy's Tripo anim blueprint (same skeleton, so idle / run / cover work as they are). Checked in PIE on the cargo plane: he stands, follows and animates.
- **Chapter 2 is playable end to end as a grey box:** `Tools/Env/build_ch2_white_silence.py` builds `L_Ch2_WhiteSilence` from the GDD §7.2 table: cargo plane start with workbench and start kit, elevator shaft with the Breacher ambush, cooling tunnels with the shadow catwalk (2 snipers, perches, alarm zone, 30 s hack door), the cryo pod hall (3 waves, Juggernaut last), the turbine gallery over the pit with ice walls hiding stashes, Kerem's security pod, Warden Frost's yard (3 hack terminals, heat vents) and the control room exit. Checkpoints CP01-CP05, 4 arena data assets, dynamic navmesh. The map name follows `L_Ch<N>_*`, so Chapter 1's exit already leads here.
- **First art pass:** `Tools/Env/dress_ch2_exterior.py` puts Frostscape snow on the outdoor surfaces, glacier rock on the shaft walls, and rings the snowfield with snowy cliffs, hemlocks and half-buried rocks. Everything it adds is tagged `Ch2Art` and has no collision, so gameplay and tests aren't affected. Frostscape stays out of git (add it from Fab, it's free until 29.12).
- **Needs code (Nebil), marked in the level as `Placeholder_*` actors:** moving elevator in the shaft, nitrogen tanks that freeze enemies when shot, the laser grid in Frost's yard, rotating turbine blades, and the hack terminal opening its door. Breacher (Ch1 loot) and Kodiak (Frost's loot) come from the existing weapon code; ice walls are breakable props for now.
- **Tested:** both scripts run clean on UE 5.8.3 and the level saves; PIE walk with screenshots on the plane, the shaft, the pod hall and the snowfield.
- **Not tested:** a full playthrough with every arena and the Frost fight; no suite covers Chapter 2 yet.
- **Next:** interior frost materials and VFX (blizzard, breath, freeze-shatter), Kerem model when Tripo credits are back, then the Chapter 3 grey box.

## 16.12.2026 · Emrecan · Chapter 2-3 plan, heavy enemy animations, project health check
- **Plan:** the team decided to ship three chapters. `docs/art/CH2_CH3_ART_PLAN.md` lists what White Silence and Crimson Temple still need (levels, enemy motion, Emre and Kerem on screen, weather effects), where each asset comes from (Megascans is free again, Frostscape is free on Fab until 29.12, Paragon, the Game Animation Sample) and who picks up what. `ART_PRODUCTION_PLAN.md` now points to it.
- **Heavy enemies move like heavies:** until now every enemy used the Kallari / Murdock / Belica clips. `Tools/Content/setup_heavy_anims.py` retargets clips from bigger Paragon heroes to the Tripo skeleton and writes them into the data assets: Steel for the Ice Breaker (shield rush and bash), Cryo Juggernaut (ground smash) and Warden Frost (shield charge, ground smash, mortar cast, calling guards); Grux for the Sand Claw (two-hand swipe); Howitzer for the Plasma Mortar (launcher up, fire) and Haddad's Drill-Colossus (charge, missile rain, slam). Locomotion stays on the archetype ABPs; only the montages changed. Re-runnable; a hero pack that is missing is skipped.
- **Health check on my PC after the pull:** the only missing references were the Lyra `Audio` / `Effects` / `Weapons` folders (not in git by design; README step 3). After adding them nothing under `/Game/Aegis` points to a missing asset. The only blueprints that don't compile are the two unused ones in `/Game/Aegis/_to_delete/`; they're not referenced, but if anyone loads them, PIE asks "play anyway?". Worth deleting when we tidy up.
- **Tested (PIE, UE 5.8.3, editor built from the pulled source):** enemy 17/17, bosses 22/22, variants 19/19, elite 16/16, armor 8/8, weapons 24/24, ch1 34/34. The first enemy run failed one timing check (glory kill 0.92 s vs 0.8 s) while another program was busy on the PC; the re-run passed.
- **Not tested:** the new montages by eye in PIE; there are no Chapter 2-3 levels to see them in yet.
- **Next:** Emre on screen (`SK_Emre` + Game Animation Sample locomotion); Frostscape and the Megascans kit once the Chapter 2 grey box exists.
- `.gitignore` now covers every `Content/Paragon*/` pack plus Frostscape, Inspection System Pro, Megascans and `Content/Localization/`, so none of the Fab content can end up in the public repo.

## 16.12.2026 (6) · Nebil · Real armor models on the enemies
- **Done:** every armor plate without its own mesh now shows `SM_ArmorFrag_Plate_A/B` (from `ShedPlateMeshes`) instead of a cube, tinted with `PlateColor`; the plate that flies off is the same one that was worn (`AAegisEnemyBase::InitArmorPlates`, `FitPlateModel`, `BreakPlate`). The cube stays as the hidden hit box.
- **Fixed:** the plate layout was measured on the Tank's skeleton, so on the 13 Tripo enemies and bosses the plates hung in the air, turned and 1.8 times too big. `Tools/Content/fit_armor_plates.py` lays them on each model's own surface (run it after `build_upgrade_feel.py`). Where plates take the hits themselves (bosses, CryoJuggernaut, SandClaw, SeraphimKnight, FaultyPrototype) the hit boxes moved and shrank with them; plate health is unchanged.
- **Colour:** `PlateColor` 0.09 / 0.10 / 0.11 (the first try, 0.045, was too black).
- **Tested:** armor 8/8, weapons 24/24, enemy 17/17, variants 19/19, bosses 22/22, elite 16/16, gore 18/18, ch1 34/34, upgrade 16/17. The failed check compares the pitch of two shots (needs 0.08 difference) while the code adds +-3 % random pitch to each: 1.48 -> 1.40, flaky test, not touched. Seen close up in PIE: Rusher, Elite, CryoJuggernaut, GoldenLegionnaire, Tank, Vural, Frost, Haddad; weapons Wraith, Breacher, Kodiak, Vektor.
- **Build:** full `AegisZeroHourEditor` build succeeded (editor closed).
- **After a pull (everyone):** build the editor target first, then run `Tools/Content/tone_weapons_armor.py` once (the Lyra weapon materials are not in git).

## 16.12.2026 (5) · Nebil · Dark weapons and armor plates
- **Done:** colour only (`Tools/Content/tone_weapons_armor.py`, old values in its header): rifle, pistol and shotgun tint to gunmetal; `PlateColor` of 25 enemies to dark metal. Gold, ice and sand plates keep their colour.
- **Next:** the plates are still engine cubes (`ArmorPlates[].Mesh` is empty). Use `SM_ArmorFrag_Plate_A/B`: they are thin along Z, the plate def along X, and `InitArmorPlates` overwrites material slot 0 with the gray box.
- **Tested:** 4 screenshots in PIE with the Wraith. **Not tested:** suites after this change, pistol and shotgun on screen, enemies from close up.

## 16.12.2026 (4) · Nebil · Chapter 1 art pass, all other zones (A, T, C, D, E, F)
- **Done:** the yard style on the whole map, each zone with its own surface (`zone_instances()` in `build_weathered_material.py`): bridge / descent, maze, customs plaster, dock pit with algae line, peeling office paint, wet pier planks, dark sea. Real fixtures (wall, ceiling, masts) next to every old floating lamp; old lamps stay as weaker fill without fog glow. Moon 0.35 -> 0.8, sky light 0.4 -> 0.65, chapter grading in `W0_PostProcess_Night`. Built by `Tools/Env/dress_ch1_zones.py` (tag `ArtPass_Zones`, folder `ArtPass/Zones`, re-runnable; run it after `dress_ch1_yard.py`).
- **Unchanged:** walls, collision, navmesh. The 709 new actors have no collision.
- **Tested:** ch1 34/34, enemy 17/17, bosses 22/22, elite 16/16, ch1play 5/5. GPU 4.3-6.6 ms in all zones (editor viewport).
- **Open:** `ch1play` is unstable: it got stuck in the E1 dry dock pit in 4 earlier runs today and passed in this one; cause not found. Packaged build not tested. Rain streaks are visible under roofs (tunnel, customs). White boxes on the enemies and the plain white rifle stand out in the new light.

## 16.12.2026 (3) · Nebil · Chapter 1 art pass, first zone: the entrance yard (B1-B3)
- **Done:** yard, tunnel, dock and gate no longer look like a grey box. New `M_PortWeathered` (world-space walls / ground: painted band, dirt, rust runs, puddles with rain rings), `M_PortProp`, `M_PortDecal`; 15 CC0 Poly Haven props; real wall lamps with downward spots instead of floating point lights; pipes, shutters, buttresses, signs, floor lines; grading volume for the yard only. Built by `Tools/Env/build_weathered_material.py`, `build_prop_materials.py`, `dress_ch1_yard.py` (re-runnable, own actors have the tag `ArtPass_B1`, folder `ArtPass/B1_Yard`).
- **Unchanged:** wall positions, collision, navmesh. All new props have NO collision and stand against walls. The 7 old point lights are still in the level, switched off. Both fuse boxes now switch the new lamps of their half (`test_ch1` expects at least 2 lamps instead of exactly 2).
- **Tested:** GPU time in the yard 4.0-4.8 ms before, 4.7-6.4 ms after (editor viewport). enemy 17/17, movement 31/31, ch1 34 passed, 0 failed. `ch1play`: yard arena finishes; still gets stuck in the E1 dry dock pit as before this change.
- **Next:** after Nebil's OK the same style for the other zones (A, C, D, E, T4, F). Open: dry dock stuck spot.
- **Backup:** levels and port materials from before are in `Saved/Backup/pre_art_20261216` (local only).

## 16.12.2026 (2) · Nebil · Real recordings instead of synthesised sounds
- **Done:** all 54 generated sounds (menu, music, rain, Chrono, glory kills, slam, breakables, Glass Cannon, chain, footsteps) rebuilt from real recordings with the same asset names: `make_real_sfx.py` (layers, loudness matched to the old sound) + `import_real_sfx.py`. Weapon fire unchanged. Sources: `ThirdPartyLicenses/CC0_Sounds.md`. `/Game/Aegis/Audio` is now always cooked (loaded by path, a packaged game would have been silent there).
- **Tested:** game output recorded in PIE (menu, Ch1 explore, Ch1 combat, walking + firing): sound present, no clipping. 13 suites green (chrono and gore failed once, then 4/4 clean). **Open:** `ch1play` failed 3 of 3 runs: the bot falls into the dry dock pit (E1) and gets stuck at (10340, 700, -598) or (12222, 1466, -598); it passed 5/5 earlier the same day, cause not found.
- **Not tested:** the sounds by ear, packaged build.
- **Next:** Nebil listens and names what is wrong; change that line in `make_real_sfx.py`, run both scripts.

## 16.12.2026 · Nebil · Pulled Kartal's front end / audio and Emrecan's materials, merged with the Tripo wiring
- **Done:** pulled 4 commits (ae24113) over uncommitted work; 64 files changed on both sides. Took the pulled binaries and put the Tripo wiring back with `setup_tripo_enemies.py` (root scale, set_data) + `setup_boss_anims.py`. Backup of the state before the pull: `Saved/Backup/pre_pull_20261216`. Windows build fix in `AegisMenuWidgets.cpp` (parameter `Text` hid a global, C4459). Local `Content/Audio` completed from Lyra (footsteps, attenuation). `set_data` now skips an asset with missing pack references. Chrono look fixed: `LookAlpha` flickered between 1 and 0.89 every frame while Chrono was on.
- **Tested:** 33 suites: 32 green at once; chrono failed on the flicker and on two test faults (stale head position, passive regen), after the fix 19/19 six times in a row. Main menu opens in PIE.
- **Not tested:** New Game -> Ch1 by hand, pause menu and chapter report, sound balance by ear, packaged build.
- **Next:** top 3 of `docs/reviews/2026-12-14_what_can_break.md`; Emrecan's 4 weapon models need FP grip profiles.

## 16.12.2026 · Kartal · Weapon and enemy sound / animation pass
- **Done:** Enemy voice (GDD §10): `UAegisEnemyData` Voice section (PainSound, DeathSound, AttackSound, AlertSound, PainVoiceChance 0.4, VoiceCooldown 1.6 s, VoiceAttenuation, VoiceSoundClass) played by `AAegisEnemyBase::PlayVoice` (pain on some hits, death cry except headshot kills, effort at melee telegraph, bark when the alarm reaches Combat). `Tools/Content/setup_enemy_voices.py` fills empty slots from the Paragon cues by mesh family (Kallari / LtBelica / Murdock Effort_*), ATT_Foley + SC_Voice, Wraith shot for the 5 Belica ranged enemies without a shot sound, Lyra melee impacts on DA_CombatTuning, equip click on DA_FPRig. Checked in PIE (Ch1, real fire input): alert, attack, pain and death lines play on the enemy with attenuation; weapon fire sounds, muzzle flash, reload animation, Kallari / Murdock enemies animate.
- **Footsteps:** `UAegisEnemyData` Footsteps section (FootstepSounds, attenuation, concurrency, StepStrideWalk 70 / StepStrideRun 125 cm, StepVolumeWalk 0.45 / Run 1.0, StepPitch, StepMinSpeed 60) and `AAegisEnemyBase::UpdateFootsteps` (one step per stride on the ground, stride and volume blend from walk to run speed, random sound never repeated twice, small pitch spread; no anim notifies needed). `setup_enemy_voices.py` gives all 28 enemies Lyra `Lyra_Plyr_Foot_L/R_01-06` + ATT_Footstep_NPC + SCON_Footsteps; heavy enemies (Tank, Juggernaut, Kastor, Polluks, Legionnaire, SeraphimKnight) pitch 0.78, louder, 150 cm stride. Checked in PIE: `au.DumpActiveSounds` lists Lyra_Plyr_Foot_* while enemies move.
- **Footstep surfaces:** surface types in DefaultEngine.ini (1 Metal, 2 Concrete, 3 Wood, 4 Water, 5 Glass, 6 WetConcrete); `Tools/Content/setup_surfaces.py` makes `PM_Surface_*` (/Game/Aegis/Physics/Surfaces) and puts them on the port materials (override_phys_material on). `UAegisFootstepSettings` (Project Settings > Game > Aegis Footsteps) gives each surface a sound set and/or a layer; the enemy traces the ground at every step. 24 synthesised layers (`make_music_ui.py steps` -> Metal, Wood, Splash, Water x6, imported to /Game/Aegis/Audio/Footsteps). Checked in PIE: enemies report WetConcrete / Metal, `au.DumpActiveSounds` shows SFX_Step_Metal_* and SFX_Step_Splash_* with the Lyra steps.
- **Next:** listen with headphones (voice and step volume vs gunfire), Ch2+ maps: run setup_surfaces.py with their materials (Water / Glass are ready but unused in Ch1), a screenshot check of Support (Belica).
- **Problems:** `aegis.AI.Freeze 1` also stops the enemy clock, so voice cooldowns never end in frozen tests (use `disable_movement()` instead). A plain `kill` of the editor on Mac is recorded as a crash; quit with `QUIT_EDITOR`.

## 16.12.2026 · Kartal · Front end phases 2-4: pause menu, chapter report, music and UI sounds
- **Done:** Pause menu `SAegisPauseMenu` (Esc / P / gamepad Start; Resume, Restart from checkpoint, Save game slots 1-3, Difficulty, Settings, Quit to main menu / desktop with confirm; mission status panel; blur + fade). Keys go through a Slate input pre-processor in `UAegisInGameUISubsystem`, so Esc works in PIE and with any focus; no pause while a workbench is open. Chapter report `SAegisChapterReport` (GDD §4.14: count-up stats, grade stamp, GHOST / STORM medals, Continue -> next `L_Ch{N+1}_*` map or the main menu) opened by `AAegisChapterExit` (placed on the Ch1 helipad, `F2_Helipad_ChapterExit`, also in `build_ch1_rusty_rain.py`). Audio made from scratch with `Tools/Content/make_music_ui.py` (pure Python synthesis, Aegis theme D-F-E-A) and imported by `Tools/Content/import_music_ui.py`: 6 UI sounds, main menu theme (64 s loop), Ch1 explore + combat layers (32 s, 120 BPM, in sync), chapter-complete stinger, rain loop; sound classes SC_Music / SC_UI / SC_Voice. `UAegisMusicSubsystem` crossfades the combat layer by alarm state (Search = 0.3, Combat or active arena = 1), ducks music in pause, plays the stinger on the report; tracks and fade times in Project Settings > Game > Aegis Audio (`UAegisAudioSettings`). Credits list Kartal Yavuz. Checked in PIE: pause open / close by Esc and P, difficulty toggle, settings page, input after resume (jump), combat crossfade 0 -> 1, report screen, Continue -> L_MainMenu.
- **Packs (local only, git-ignored):** Paragon Kallari / Lt. Belica / Murdock and Lyra `Weapons`, `Effects`, `Audio` copied into `Content/` from the Epic Launcher vault cache (`/Users/Shared/UnrealEngine/Launcher/VaultCache`, APFS clone `cp -cR`, no extra disk space; the Lyra project folders under Documents are iCloud placeholders). ABP_Enemy_Rusher / GlassCannon / Support now compile; PIE shows Kallari / Murdock enemies, Belica FP arms and the Lyra rifle, firing works (ammo 40 -> 12). Unused leftovers `_to_delete/ABP_Rusher_Broken`, `Dev/ABP_TmpAegis` still do not compile (not referenced by any level).
- **Next:** listen test with headphones and balance volumes; chapter 2-5 music when those levels exist; real weapon / enemy SFX come with the Lyra packs.
- **Problems:** killing the editor during PIE crashed it in `EndPlayMap`, and its CrashReportClient then held the MCP port 8000, so the next editor had no MCP (see `docs/debug.md`). The first PIE after adding the packs builds their textures / shaders for several minutes (editor looks frozen).

## 16.12.2026 · Kartal · Front end phase 1: main menu, title screen, settings, loading screen
- **Done:** `L_MainMenu` (built by `Tools/Env/build_main_menu.py`: the Valkyrie suit posed by `AAegisMenuShowcase`, Ch1 port at night, rain, neon rim lights, three cine cameras) is the game default map. Pure C++ Slate front end in `AegisUI/Menu`: title screen (boot lines, logo, PRESS ANY KEY), main menu (Continue / New Game / Load / Settings / Credits / Quit), difficulty select built from the `DA_Difficulty_*` values (Zero Hour locked until the game is finished), load slots (autosave + 3), settings with Video / Audio / Gameplay / Accessibility tabs (saved; FOV, sensitivity and invert Y now used by `AegisPlayerCharacter`), credits, quit dialog, chapter loading screen (packaged builds only, MoviePlayer), camera blends between screens. `UAegisUserOptions` (GameUserSettings config) holds volumes / FOV / sensitivity. Checked in PIE with screenshots: every screen, and New Game -> Operator opens Ch1 with the player, HUD and working input.
- **Next:** phase 2 pause menu (Esc, not while a workbench is open), phase 3 audio (Music / UI / Voice sound classes, UI sounds `/Game/Aegis/Audio/UI/SFX_UI_*`, menu music `/Game/Aegis/Audio/Music/MUS_MainMenu`, combat music, rain ambience), phase 4 chapter-end report (GDD §4.14).
- **Problems:** the menu UI-only input mode stayed on the game viewport after New Game (player could not move) - fixed, see `docs/debug.md`. Lyra `Content/Audio`, `Weapons`, `Effects` and the Paragon packs are not in the repo (each member adds them), so weapon sounds and models are missing until they are added.

## 15.12.2026 · Emrecan · Art production plan for chapters 1-5
- **Done:** `docs/art/ART_PRODUCTION_PLAN.md`: what every chapter still needs (environment kit, hero props, enemies), where each asset comes from (Tripo for story-unique assets, Fab kits for modular architecture, own kitbash / decals), Tripo credit budget (Free plan 200 credits / month after the paid month), Fab licence rule (packs are added by each member, never committed), per-chapter Fab candidates, enemy readability check and the order of work.
- **Next:** IK retarget Paragon -> Tripo for the Ch1 enemies + Malik (with Nebil); Chapter 1 Fab port kit; next Tripo credits: ARC-9 and landmark props.

## 15.12.2026 · Emrecan · Tripo material fix + weapon models
- **Problem found:** the Tripo master material `M_TripoPBR` did not compile (texture parameters had no default texture of their sampler type), and the material slots were set on array copies, so after the clean-up some meshes had no material. Result: every Tripo mesh rendered grey / WorldGrid in game.
- **Fix:** `Tools/Content/fix_tripo_materials.py` builds `M_TripoPBR_v2` (defaults: DefaultDiffuse / DefaultNormal / a linear Tripo map), marks metallic + roughness maps linear and normal maps as normal maps, and gives every Tripo mesh (found by its `<Name>_basecolor` texture) its own `MI_<Name>` through `StaticMesh.set_material` / a rebuilt `SkeletalMaterial` array. Works without the source FBX files. **Run it once in the editor, then save and commit the changed assets.**
- **Weapons (Tripo HD v3.5, detailed geometry, 4K PBR):** `SM_Wpn_Wraith`, `SM_Wpn_Breacher`, `SM_Wpn_Kodiak`, `SM_Wpn_Vektor` imported on Emrecan's PC into `/Game/Aegis/Weapons/<Name>/` (not pushed yet). ARC-9 not generated: Tripo credits ran out.
- **Not done:** weapons are not set as `ViewMesh` in `DA_Weapon_*`: the FP arms use per-model grip profiles (`Tools/Content/setup_fp_arms.py` PROFILES), which need measuring on the new meshes (Karahan's area). Fix script not yet run (the PC went offline).
- **Next:** run `fix_tripo_materials.py`, check a few meshes and Chapter 1 in PIE, commit; add grip profiles for the Tripo weapons.

## 14.12.2026 (2) · Nebil · Full regression, "what can break" review, Malik's own animations
**Done:**
1. Full 33-suite run. Failing at first: feel 3/11, upgrade 16/17, variants 18/19. Now 33/33 green.
   - feel: the test aimed level from the eye and shot over the shorter Tripo Rusher; it now aims at `spine_03`.
   - upgrade: real bug. The Lyra sound folder `Content/Audio` was missing on disk, so every `DA_Weapon_*` had null FireSounds (silent guns).
     Restored from the local Lyra project: 83 sounds, 37 classes/submixes/modulation, NS_CharacterDash, NS_JumpPad, SM_Pistol and its textures.
     The README now tells members to copy `Content/Audio/` too.
   - variants: timing flake (19/19 on re-run).
2. Review `docs/reviews/2026-12-14_what_can_break.md`: 7 risks with how to reproduce. Open, confirmed in PIE:
   - death before the first Ch1 checkpoint = soft lock;
   - walking off the sea-bed edge = endless fall (KillZ default, no FellOutOfWorld);
   - no death screen.
3. Boss body language (new contract field):
   - `FAegisBossAttack.WindupMontage` / `StrikeMontage`, played by `UAegisBossComponent` (wind-up stretched to the telegraph);
   - `IsAttackAnimating()` keeps the enemy telegraph and strike montages from cutting them off.
4. Malik:
   - Murdock clips retargeted to `Bosses/Malik/Tripo`: shotgun wind-up and fire, fuel throw, hook wind-up (Cast);
   - Murdock locomotion ABP, plus GlassCannon stagger, death and glory hits.
   - Script `Tools/Content/setup_boss_anims.py` (BOSSES table), run at the end of `setup_tripo_enemies.py`.

**Tested:**
- Suites (all 33 green): bosses 22/22, enemy 17, elite 16, glory 53, gore 18, takedown 9, phaseb 24, arena 21, ch1 34, feel 11, upgrade 17, weapons 24.
- PIE Malik montage log: hook wind-up -> elbow, shotgun wind-up 0.4 s -> fire plays to the end (no longer cut by the melee montage).

**Not tested:** fuel throw montage in PIE (phase 2); Malik montages are not checked by a suite yet; packaged build.

**Next:**
- Fix the review's top 3 (checkpoint at the chapter start, KillZ + FellOutOfWorld, death screen), as Nebil chooses.
- Other bosses' animations: only Kallari, Murdock and Belica exist. Grux, Sevarog and others would be a download (ask first).

**Problems:**
- Emrecan and Karahan need `Content/Audio` from Lyra.
- A boss can melee and shoot in the same moment (gameplay overlap, open).

## 14.12.2026 · Nebil · Tripo characters wired to the enemies
- **Done:**
  1. Pulled 18 commits (Karahan + Emrecan), all LFS files, C++ build OK.
  2. Tripo meshes fixed for the game: root bone scale x100 removed on all 31 skeletal meshes (SkeletonModifier + new C++ `UAegisSkeletonTools::UpdateSkeletonRefPoseFromMesh` in AegisEditor). `SK_Ch1_Fedai_Skeleton` is the master; the other 30 list it in `compatible_skeletons`.
  3. Animations: IK rigs IK_Tripo / IK_Kallari / IK_Murdock / IK_Belica + RTG_<Hero>_To_Tripo in `/Game/Aegis/Characters/Retarget`; ABPs and montages retargeted to `Enemies/<Rusher|GlassCannon|Support>/Tripo/*_Tripo`. Ragdoll `PA_Ragdoll_Tripo` (17 bodies, spine_05 body added, slim chest so arm shots work).
  4. New `MeshScale` in `UAegisEnemyData` (Tripo = 1.8, 100 cm export -> 180 cm, GDD §11). 26 enemy DAs point to the Tripo mesh, Tripo ABP, Tripo montages, offset (0,0,-90), yaw 0, scale 1.8, PA_Ragdoll_Tripo. Tank and NanoRepairDrone keep their Paragon / grey-box look (no Tripo model).
  5. Materials: the meshes had no material in slot 0 and the master `M_TripoPBR` did not compile (sRGB DefaultTexture on Linear/Normal samplers -> engine default grey). Both fixed; every mesh uses its own `MI_*`.
  6. Torso hit cylinder radius is now `BodyRadius` in `UAegisEnemyData` (default 35 = old value; Tripo DAs 22): the Tripo arms sat inside the 35 cm cylinder, so arm shots hit the torso and no arm came off.
  7. Enemies did not attack after a hand-run test: `aegis.AI.Freeze` is a console command with a static flag that outlived PIE (enemies kept CustomTimeDilation 0, no detection, no attacks). `AegisAI` module now resets it when a PIE world is cleaned up.
  8. ch1play bot made reliable (`Tools/Tests/test_ch1play.py`): dry dock pit = below the low step (-450, was -300, which restarted every climb from the pit floor), pit exits start at the nearest step and never re-trigger while climbing, water check uses the pit rectangle; no strafing / chasing / backing off into the sea (`safe_move`); an enemy out of sight (Lookout on a roof) is fought from a spot that sees it, reached by a navmesh path (`vantage`).
  9. All of it in one re-runnable script `Tools/Content/setup_tripo_enemies.py`. Old first try moved to `/Game/Aegis/_to_delete/`.
- **Tested:** PIE screenshot on L_Test_Movement: Rusher/Elite/Support/GlassCannon show the textured Tripo models at 180 cm with the retargeted anims. PIE without freeze: Rusher and Tank telegraph, hit and kill the player (100 -> 0 in 10 s); Tripo Body scale 0.44 (22 cm), Tank 0.7. Suites after the build: gore 18/18, enemy 17/17, elite 16/16, support 17/17, glasscannon 20/20, damage 11/11, glory 53/53, takedown 9/9, detection 14/14; ch1 34/34 earlier; ch1play 5/5 in three runs in a row after the bot fixes (207-229 s).
- **Not tested / Problems:** in the Tripo rifle stance the left arm covers the right one from the front, so the right arm comes off only from the side or back (gore test now turns the test enemy; it follows its controller's yaw, which faces the player even when frozen). Bosses use Rusher anims (Polluks GlassCannon); no boss-specific anims yet. Ch2-5 enemies not seen in their own levels.
- **Next:** full 33-suite regression; boss-specific animations.

## 14.12.2026 · Emrecan · Art direction + full cast and chapter props (Tripo)
- **Done:**
  1. **Art documents:** `docs/art/ART_DIRECTION.md` (visual thesis, Aegis vs Helios language, GDD §11 readability rules, chapter palettes, triangle/texture budgets, naming), `docs/art/ART_PIPELINE.md` (Tripo → rig → FBX → UE import → IK retarget → Data Asset → PIE check, quality checklist), `docs/art/ASSET_LIST.md` (every asset with status, GDD reference and Tripo IDs for reproduction; Ch2-5 backlog).
  2. **Chapter 1 characters (Tripo HD v3.1, PBR, auto-rig `unreal`, FBX):** `SK_Boss_Malik`, `SK_Ch1_Fedai` (Rusher, orange), `SK_Ch1_Technician` (Support, cyan), `SK_Ch1_Lookout` (Glass Cannon, red), `SK_Ch1_ChainFedai` (Elite).
  3. **Story characters:** `SK_Emre` (4K), `SK_Kaelen_Valkyrie` (MK-IX suit for cinematics, 4K).
  4. **Chapter 1 props:** container 40 ft, fuel tanker (L3), escape boat (L2), fuel barrel, fuse box, crane cabin (L1), bollard, office cell table set (GDD §3.3 L1), Aegis workbench (T1-T5).
  5. **Chapters 2-5 cast:** 15 enemies (4 per chapter incl. elites, GDD §5.3), bosses Frost, Haddad + Drill-Colossus, Kastor, Polluks, Vural "Black Wolf", Sterling + Seraphim-01, and Lantern (GDD §3.2 code name). All rigged (`unreal`), 4K textures for bosses. Nano-Repair and Kerubim drones as static meshes.
  6. **Chapters 2-5 props (19):** cryo pod, nitrogen tank, ice wall, Helios poster, hack terminal; sandstone pillar, server tower, sun mirror, prototype vault, Aegis tent; glass tank, surgical chair (L9), operating table, core vault, Helios sign; marble column, neural throne, donation kiosk, garden bench.
  7. **Import script** `Tools/Content/import_tripo_assets.py`: imports every FBX under `Tools/Content/Models/Tripo/` to the GDD §14.5 folders by name (skeletal + physics asset for characters; Nanite + simple collision for big props). Re-runnable. Total: 61 assets (31 characters, 2 drones, 28 props incl. the workbench).
  8. **Chapter 1 dressed with the Tripo props** (`Tools/Env/dress_ch1_tripo.py`, re-runnable, `UNDO = True` restores): containers, fuel tanker, escape boat, explosive barrels and the office cell table set replace the grey box look; the grey box pieces stay for collision / navmesh (hidden), the Tripo meshes have no collision, so gameplay and the `ch1` tests are unchanged. Crane cabin added on the crane walkway. Folder `TripoDressing` in the Outliner.
  9. README team table; CLAUDE.md note that art is committed under Emrecan's own identity.
- **Tested (UE 5.8.3, Emrecan's PC):** all 61 FBX imported by `import_tripo_assets.py` (31 skeletal meshes with skeletons, 30 static meshes, Nanite on big props). Tripo names every material `tripo_mat_<id>`, so props made close together overwrote each other's material on import; fixed: every mesh now gets its own `MI_<Name>` of the new master `/Game/Aegis/Materials/Tripo/M_TripoPBR` with its own BaseColor / Normal / Metallic / Roughness textures. Content Browser thumbnails checked.
- **Not tested:** IK retarget of the Paragon ABPs to the Tripo skeleton and `CharacterMesh` / `AnimClass` in the Data Assets (enemies still use Paragon), PIE play-through and the `ch1` / `ch1play` suites after the dressing (only an editor viewport screenshot was checked).
- **Next:** build `RTG_Paragon_To_Tripo`, set `CharacterMesh` / `AnimClass` in the Ch1 enemy and Malik Data Assets (needs the Paragon packs), run the `ch1` suites; then the Ch2-5 enemy / boss Data Assets and level dressing when those levels are built.
- **Problems:** source FBX files are not committed (`.gitignore`, Git LFS quota); the imported `.uasset` files are. Re-import needs the FBX from Tripo Studio (IDs in `docs/art/ASSET_LIST.md`).

## 13.12.2026 · Karahan · Ground slam by height, Blender props in play, 8 enemies on the test map, Ch1 bot green again
- **Done:**
  1. **Ground slam by height (GDD §4.2 Hydraulic Slam, extended, Karahan 13.12.2026):** under 600 cm a plain metallic landing (no wave); from 600 to 2400 cm the power grows 0..1 (radius x1.75, damage x2 at full height). Enemies are thrown and staggered, physics props pushed, crates / barriers / cabinets (`AAegisBreakableProp`, `DA_Break_*`) break into Voronoi pieces, `AAegisShockwaveFX` leaves a crack decal, a dust or water ring + wall, debris, flash and the hydraulic puff. Camera shake, sound volume and pitch scale with the power, so a high slam is felt and a hop is not. The FX floor trace ignores the player (it had spawned the ring on the capsule).
  2. **Blender props in play:** loot pickups show SM_Loot_* models with a glow in the GDD §4.7 colour, a small light, hover / bob / spin; armor chips and shed plates are SM_ArmorFrag_* on all 28 enemies; wrist blade gets M_WristBlade.
  3. **8 enemies on L_Test_Movement** for hand play (`Playground` tag, removed in tests by `aegis.Test.NoPlayground`).
  4. **Bugs found by the tests, fixed:**
     - `AAegisCheckpoint`: the trigger box ("OverlapOnlyPawn") still BLOCKED the Visibility channel, so bullets and enemy sight stopped at the invisible boss checkpoint box on the pier. Now it ignores everything but Pawn overlap.
     - Fire held through a glory kill: the press during the kill is ignored (by design), but the weapon then stayed silent until the trigger was released and pressed again. `Input_FireHeld` (Triggered) restarts fire when the trigger is still down after the kill (suite `glory` +1 case).
     - `run_suites.py` resets `aegis.AI.Freeze 0` / `aegis.God 0` before each suite (console variables outlive PIE: a hand-run script left enemies frozen for the next suite).
  5. **Tests brought up to date:** `enemy` (glory duration in real time, shock wave damage from the slam power, 25 s corpses), `ch1` (Malik and the start-kit stash are not part of the 12-enemy / Nano budget), `ch1play` bot plays like a player: glory kill in reach, stock bash only when dry, runs to a nearby glory-staggered enemy only when nobody is in its face, picks ammo boxes first when low, re-presses reload, backs off when an enemy is straight above (pit edge; view pitch is clamped), point blank counts as seen only on the same level; a DIAG line every 3 s in fights.
- **Tested (PIE):** `slam` 17/17, `loot` 22/22, `gore` 18/18, `glory` 53/53, `enemy` 17/17, `ch1` 34/34, `ch1play` 5/5 (bridge -> helipad in 201 s, 5/5 arenas finished by fighting, out of the dry dock pit by the NE steps). Full regression of 33 suites: all 33 green (30 at once; chrono look blend, loot bob sampling and the variants ring timing passed on re-run, the loot bob check now samples a full second): access 11, alarm 13, armor 8, arsenal 17, bosses 22, cheats 10, chrono 19, damage 11, detection 14, economy 7, elite 16, emre 19, enemy 17, feel 11, fparms 27, glasscannon 20, glory 53, gore 18, hud 14, loot 22, mods 22, movement 31, phaseb 24, slam 17, support 17, takedown 9, upgrade 17, variants 19, voice 11, weapons 24, arena 21, ch1 34, ch1play 5. Screenshots of the slam at 3 / 7 / 24 m, the loot models and the 8 enemies checked.
- **Not tested:** a human playtest of the slam feel and of the 8-enemy fight; sound mix of the new SFX (generated stand-ins).
- **Next:** Ch2-5 levels (on hold by order); real destruction meshes per prop type; tune ammo economy by playtest (the bot reaches some arenas nearly dry).
- **Problems:** `ch1play` is sensitive to ammo luck (need-based drops); before the bot changes it often failed with ammo starvation. `Plugins/VibeUE` (editor tool plugin, 466 MB) is not committed.

## 12.12.2026 · Nebil · Feel pass: armor that falls off, upgrades you feel, chapter-start workbench
- **Done:** VALKYRIE voice lines with the 30 s repeat rule (plate lost, armor depleted, vitals critical, Chrono full, bond detected, suppressor failed), subtitle size / background / speaker options, directional SFX captions, colour-independent role shape icons (suite `voice`). Feel pass (Not in GDD where marked, Nebil 12.12.2026):
  1. **Armor falls off:** every armor hit throws small plate chips at the hit point (`ArmorChipsPerHit`); armored soldiers (Rusher, Elite, IceBreaker, SandHunter, GoldenLegionnaire) now wear 4 plates (Tank layout, same body) that break off one per quarter of armor lost (`bPlatesFollowArmor`, no weak point for them). Tank-like plated heavies keep plates that absorb shots and leave a pulsing yellow weak point (one hit kills); weak point brighter (glow 25, radius 18) and plate hits throw chips too.
  2. **Upgrades you feel:** weapons now have fire sounds (punch + tail layers, suppressed volume/pitch), reload out/in and dry-fire sounds. Power level = active mods (0..3): deeper and louder shot, extra low "power" layer, more view kick / camera shake / muzzle light, bigger hit FOV punch, glowing orange strips on the weapon side (one per level), power pips next to the ammo counter. Workbench: stat bars (now vs with the selected mod, green / red change) for every weapon and the armor tab, every mod shows what it changes; install sound + flash; on closing, the upgraded weapon comes to hand with a "WRAITH UPGRADED - POWER II" banner.
  3. **Workbench at every chapter start:** Ch1 bridge bench `A1_Bridge_Workbench_ChapterStart` + a 2 Nano start-kit stash (builder updated). GDD T1-T5 stay as they are for Ch2-5.
  4. **Slide:** sparks from the floor all through the slide (`SlideSparkFX`, every 0.07 s), metal slide sound.
  5. **Glory kill (GDD §4.8):** the flickering orange diamond over a glory-staggered enemy's head was missing - added (HUD), plus the "[F] Glory Kill" prompt in reach.
- **Tested (PIE):** new suite `upgrade` 17/17 (plates per armor quarter, chips, glory diamond + prompt, slide sparks, fire sounds, power strips, deeper shot, stat preview for all 23 mods, bench buy -> banner -> weapon in hand). Screenshots checked: workbench stat panel, weapon strips, flying plates, orange glory glow + diamond. Full regression of all 28 suites: 25 green at once; gore (armor chips counted as limb pieces -> chips/plates now tagged `ArmorPiece`), weapons (the dry-fire sound had replaced the out-of-ammo switch -> fixed) and variants (flaky ring timing) then green on re-run: gore 11, weapons 24, variants 19, upgrade 17, armor 8.
- **Not tested:** a human playtest of how the sounds mix; the Lyra fire sounds are stand-ins.
- **Next:** Ch2-5 levels with T1-T5 benches (environment work, on hold by order); real armor plate meshes; per-mod weapon attachments.
- **Problems:** the Ch1 start kit adds 2 Nano-Alloy to the chapter (GDD §4.12 budget 5 -> 7 incl. drops); revisit when the economy is balanced by playtest.

## 12.12.2026 · Nebil · Mechanics phase B part 2 (Emre, chapter variants, bosses, accessibility wiring)
- **Done:** Emre companion (`AAegisCompanion`, follow / callouts / non-lethal support shots / ammo toss / hack terminal, Overdrive trigger + end). 16 chapter variants + 4 elites (GDD §5.3) via `FAegisEnemySpecial` and `UAegisEnemyAbilityComponent` (front shield, charge, revive once at 50 %, dome, heal drone, aura slow, buried ambush, burrow, teleport, mortar, solar beam, death blast, hover); builder `Tools/Env/build_variants.py`. 7 bosses (Malik, Frost, Haddad, Kastor, Polluks, Vural, Sterling) via `UAegisBossData` + `UAegisBossComponent` (phases by health, attack set, invulnerable phase beat, weak windows x2, twin bond with 10 s revive clock, Vural ends Overdrive, glory kill / takedown off), builder `Tools/Env/build_bosses.py`; HUD boss bar with phase notches, name card, twin pair bar + revive countdown. Accessibility wired: colour vision filter (engine renderer), toggle aim / toggle slide / hold Chrono, flicker reduction (steady low-health pulse and plate blink), objective markers (`AAegisObjectiveMarker`, off by default). HUD: alt-fire indicator, Kodiak thermal view. Ch1: real checkpoints (5 + boss start), Malik on the pier (his 4 Fedai come from the arena director).
- **Tested (PIE):** all 26 suites in one run: feel 11, armor 8, gore 11, mods 22, enemy 17, weapons 24, movement 31, damage 11, chrono 19, loot 20, takedown 9, glasscannon 20, support 17, elite 16, detection 14, alarm 13, cheats 10, economy 7, hud 14, phaseb 24, arsenal 17, emre 19, variants 19, bosses 22, access 10, arena 21 - all green; `ch1play` 5/5 (bridge -> helipad in 200 s).
- **Not tested:** a human playthrough; the HUD boss bar / thermal view / objective markers by screenshot (logic only); Ch2-5 levels do not exist yet (no environment work by order), so variants / bosses 2-5 are only exercised in L_Test_Movement; Emre has no skeletal mesh yet.
- **Next:** Ch2-5 levels with checkpoints / workbenches (GDD §4.11) and the boss arenas; Sequencer cinematics; colour-independent role icons; subtitle size/background options; Valkyrie voice-line events; boss phase checkpoints option.
- **Problems:** a boss phase transition makes a huge hit harmless for 1.5 s on purpose (tests wait for it); `Revive` keeps the corpse alive only while a Medic or the twin bond holds it (`SetRevivePending`).

## 12.12.2026 · Nebil · Mechanics phase A (arsenal, mods, workbench) + phase B part 1 (style, difficulty, save, accessibility)
- **Done:** 5 weapons with alt fires, 23 workbench mods + workbench actor/HUD, style system (`UAegisStyleSubsystem`, ranks D..VALKYRIE, variety, decay, damage penalty, chapter report with grade + Ghost/Storm medals, HUD rank), 4 difficulty assets (damage, enemy budget, telegraph, glory-kill and loot thresholds, Zero Hour checkpoint rule), save slots + checkpoints + respawn (`UAegisSaveSubsystem`, `AAegisCheckpoint`), accessibility options (shake, chromatic, game speed, violence filter) and console commands `aegis.Style / Difficulty / Save / Load / GrantAllMods`. Suites: 19 regression + arsenal 17/17 + phaseb 24/24 all green.
- **Next:** B4 Overdrive trigger at Emre's death, B5 Emre companion AI, B6 Ch2-5 enemy variants + elites, B7 boss mechanics, remaining accessibility UI (colorblind, flicker, hold/toggle wiring, objective marker), thermal-vision effect, alt-fire HUD indicator, place checkpoints/workbenches in levels, save of collectibles/intel.
- **Problems:** colorblind/flicker/toggle options are stored but not wired to visuals/input yet. Checkpoint actors are not placed in any level yet.

## 11.12.2026 · Nebil · Chapter 1 play-tested by a bot, 4 bugs fixed; private GitHub repo
- **Done:** new play-test bot `Tools/Tests/test_ch1play.py` (suite `ch1play`): plays bridge -> helipad with real input (run, jump, double jump, slide, jump + dash when stuck), shoots, reloads, picks up drops, fights every arena, climbs out of the dry dock pit; logs stuck spots, falls, water, frozen enemies and unfinished arenas. Bugs it found, fixed:
  1. **No suppressor** (GDD §6: start weapon "Wraith with the temporary suppressor"; the Ch1 Shadow route takes lookouts down with it). Every shot was heard at 40 m, so the mandatory customs fight always alarmed the dry dock. New: `UAegisWeaponData::bStartsWithSuppressor` + `SuppressorDamageMultiplier` 0.9 (GDD mod table), `AAegisWeaponBase::ToggleSuppressor / IsSuppressed / SetHasSuppressor / OnSuppressorChanged`, V (`IA_ToggleSuppressor`) bound on the player; `DA_Weapon_Wraith` starts with it. Breaking at the end of Ch1 (GDD §7.4) is not done (no Ch2 yet).
  2. **Enemies under the pier:** navmesh on the seabed, also under the pier deck; pier arena enemies walked there, out of sight, and the arena never ended. Seabed no longer affects navigation.
  3. **Open ramps:** `SM_Port_Ramp_600` was a tilted plate; the bot fell off the T3 catwalk under it and was wedged. Now a closed wedge with one convex hull (all ramps of the kit).
  4. Route notes, not bugs: the maze lane north of the 2-high K3b stack and the way round the pier high ground are narrow but walkable.
- **Tested (PIE):** `ch1` 34/34 (new: suppressor quiet / V loud, no sea navmesh, ramps closed), `ch1play` 5/5 (192 s, 5/5 arenas finished by fighting, no stuck spot, no sea fall), `weapons` 24/24 (+ suppressor default and x0.9). Full regression of the other 16 suites green (detection 14/14 after its noise test removes the suppressor; enemy 17/17 after the test's teleport helper stops the old path; gore 11/11 on re-run, the leg hit failed once).
- **Not tested:** a human playthrough; suppressor HUD icon (none yet: `OnSuppressorChanged` is there for the HUD).
- **Next:** HUD suppressor icon; Ch1 hand playtest; M1 row 9 Workbench, row 10 Save / checkpoints.
- **Problems:** a Python-spawned `NavModifierVolume` had no brush and did nothing; convex decomposition made a hull traces missed (CLAUDE.md gotchas).

## 10.12.2026 · Nebil · Chapter 1 grey box rebuilt to LDD v2
- **Done:** `build_ch1_rusty_rain.py` rewritten to the v2 reverse-S layout (A1 Bridge ... F2 Helipad, 930 meshes, 58 lights, 12 enemies, 5 arenas with `<Arena>_Entry` / `_Fallback` markers, 5 checkpoint placeholders, landmarks L1 crane beacon / L2 orange boat light / L3 tanker warning). Crane walkway = Platform_400 plates (the railed walkway on stacks had no navmesh). Port kit: closed pieces now use one simple box collision (`solid_collision()`; container insides were navmesh islands). The crane cabin Nano stash moved to the plaza high ground (the crane ladder is a placeholder until M2). Sniper-nest sandbags turned along the parapets (they blocked L2).
- **Tested (PIE):** `test_ch1.py` 31/31, new `s_readability`: spawns visible from each arena entry and never behind it, fallback <= 15 m, no drop below -300 on the critical path (200 cm samples), L1/L2/L3 visible from the bridge; all tutorial, Shadow, patrol, lookout, Storm and arena checks on v2 coordinates. The walkway Rusher test now accepts "down and within HoldDistance" (it waits there while others hold the melee tokens). Screenshots `docs/levels/ch1_after_topdown.png`, `ch1_after_bridge_view.png`.
- **Not tested:** LDD checklist items 1-3 (exit light brightest, blue Shadow entrances, green reward lamps) and 8 (walk-through time) need screenshots per entrance and a hand playtest; other regression suites not re-run after the kit collision change.
- **Next:** Nebil plays the chapter by hand; then M1 row 9 Workbench and row 10 Save / checkpoints.
- **Problems:** the walkway Rusher test was flaky at 425 cm (hold distance 450, not attack range 180) -> test limit = HoldDistance + 50.

## 10.12.2026 · Nebil · Chapter 1 redesign (paper layout, level-designer skill)
- **Done:** new user skill `level-designer` (~/.claude/skills). Audit of the v1 grey box + v2 design in `docs/levels/L_Ch1_RustyRain_LDD.md` (intent, reverse-S layout ~520 m, 3 landmarks, thresholds with checkpoints, encounter table with fallbacks, pacing chart, readability checklist). "Before" top-down: `docs/levels/ch1_before_topdown.png`.
- **Next:** Nebil's go -> rebuild the grey box to v2 with the builder, adapt `test_ch1.py`, screenshots, hand playtest.
- **Problems:** none; nothing in the level changed yet.

## 10.12.2026 · Nebil · High enemies no longer stuck (ledge drop) + Ch1 fixes
- **Done:** Nebil reported "enemies up high get stuck when they see us". Cause: the crane walkway is a navmesh island; the chase got a partial path, walked to the edge and waited forever. New `AAegisAIController::TryLedgeDrop` (called by "Aegis Chase Target"): with a partial path (at its end) or no path, and the target 150-900 cm lower, the enemy jumps straight up, then is pushed toward the target near the top (clears ~1 m rails). `UAegisCombatTuning` "AI|Ledge Drop" (min / max height, edge radius, forward 400, up 550, push below 100 cm/s, cooldown 2 s; Not in GDD). Ch1: the walkway guard is now a Glass Cannon (`B1_Yard_Walkway_Lookout`, GDD §7.1 lookouts taken down with the Wraith); `stack()` got a base height, so the dry dock hull containers now stand on the pit floor (they floated at 0..500 and the hull lookout fell into the pit); Nano_Hull stash moved onto a hull stack. Navmesh of L_Ch1 set to **Dynamic** runtime generation (PIE kept getting an empty static navmesh copy -> all MoveTo failed).
- **Tested (PIE):** `test_ch1.py` 26/26: a Rusher put on the walkway with the player 5 m below jumps once (`GetLedgeDrops` 1), lands (z 148) and reaches the player (2.95 m); lookouts stand on walkway z 592 / hull z -12; patrols pass again. Build succeeded.
- **Not tested:** drops into the sea / pit edge cases; other regression suites (chase task changed).

## 10.12.2026 · Nebil · Guard patrols (GDD §4.9 Hidden, §7.1)
- **Done:** Nebil reported "enemies stand still". Cause: Hidden had no behaviour (comment said "patrol routes come with the gray box chapter"). New `AAegisPatrolRoute` (AegisGameplay, spline points = stops, `bLoop` or ping-pong); `AAegisEnemyBase::PatrolRoute` (set on the placed instance); `AAegisAIController::UpdatePatrol`: Hidden walks the route at `WalkSpeed`, waits `PatrolStopWait` at each stop, rejoins at the nearest stop after Suspicious / Search; a guard without a route walks back to its post (spawn point, old facing) after a search. New `UAegisDetectionTuning` fields `PatrolStopWait` 2.5 s, `ReturnToPostDistance` 150 cm (Not in GDD). Ch1: 5 routes (yard loop, crane walkway back and forth, north / south quay, dry dock pit loop); bridge guards, gate guards and lookouts stay posted. `run_suites.py` waits for a running navmesh build before PIE.
- **Tested (PIE):** `test_ch1.py` 24/24, new `s_patrol`: the 5 routed guards moved > 4 m and reached stops in 20 s while staying Hidden, the walkway guard stayed on the walkway (lowest z 592), the 7 posted guards did not drift. By hand: standing in the open yard, the patrolling yard guard walked up, saw the player and started the yard arena. Build succeeded.
- **Not tested:** return-to-post after a search by input; other regression suites (AI controller changed: Hidden branch only).
- **Problems:** the first run failed with "moved 0" because PIE started while `RebuildNavigation` was still running (empty navmesh copy, every MoveTo failed) -> the runner now waits.

## 10.12.2026 · Nebil · Chapter 1 level L_Ch1_RustyRain (GDD §7.1, M1 row 13 in the real level)
- **Done** (decision: no more test maps for content; build straight in the chapter levels). New level `/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain`, built by `Tools/Env/build_ch1_rusty_rain.py` (re-runnable, removes only actors tagged `Ch1`). 414 meshes, 30 lights, 12 placed enemies, 5 arenas, outliner folders per zone, actor names `A1_Bridge_*` ... `F2_Helipad_*`.
  - **A Bridge + descent:** railway bridge at 12 m (player start), lane closed by 3-high container rows; landing (shock wave) -> pipe racks with a 130 cm gap (slide) -> 400 cm concrete block (double jump) -> 600 cm gap at 400 cm (jump + dash) with a climb-out step -> 2 guards with their backs to the lane (first takedown).
  - **B Entrance Yard:** Storm = fuel tanker in front of the main gate (red warning light), barrels, 2 ramps, 5 guards (one Glass Cannon on a perch) in an alarm zone whose Combat starts the yard arena (`DA_Arena_Ch1_Yard`: 2 waves, 12 enemies, 2 Glass Cannons). Shadow = covered tunnel on the north wall (blue entrance light, Bio stash at the end) and crane walkways on 2-high stacks (blue access light, Nano stash on the 750 cm "crane cabin"); 2 fuse boxes, each darkens half of the yard (light volume + 2 lamps).
  - **C Container Maze:** 18 stacks 1-3 high with stair steps, perches on the 3-high tops, crane stand-in (pillar + red light), Nano stash on a top stack; arena `DA_Arena_Ch1_Maze` = GDD 3 waves (6 + Technician / 4 + 2 Glass Cannon + Technician / Elite + 4).
  - **D Customs warehouse:** roofed hall, low partition (glass placeholder), arena of 4 smugglers behind it (`DA_Arena_Ch1_Customs`), 2 stashes, intel placeholder.
  - **E Dry dock no. 4 + office:** 20 x 40 m pit, 6 m deep, hull stand-in, scaffold walkways, way out by steps; 5 guards in an alarm zone + short Storm arena; office/cell with the GDD L1 / L2 props (table, two chairs facing, coffee + tea cups, no restraints), Bio stash.
  - **F Escape pier:** 35 pier tiles, toppled containers as cover, fuel drums, boat stand-in, sea bed with climb-back steps; boss arena with stand-in waves (`DA_Arena_Ch1_Pier_StandIn`: Elite + 4) until Malik exists; helipad (level end marker).
  - Night storm: moon, HDRI sky light, fog, exposure 10, weather controller (rain + lightning). Main path = warm sodium lights, Shadow entrances = blue (GDD §7.0).
  - Port kit: new `SM_Port_Floor_2000`, `Wall_2000`, `Pillar_600`, `Ramp_600`, `PipeRack_400`.
  - Placeholders (`TargetPoint`, folder Placeholders) for what is missing: opening cinematic, tanker explosion, knee-deep water, crane cabin, glass + Chrono pop-up, intel log, door kick + "Geç kaldık", Malik, interrogation, Emre arrival.
  - Not in GDD: every size and position, enemy counts outside the arenas, stash places (budget from §4.12).
  - Test runner: `run_suites.py` knows "ch1" (loads the level and starts PIE on the bridge).
- **Tested (PIE):** new `Tools/Tests/test_ch1.py` 21/21: content (5 arenas, 2 zones with 5 members each, 12 enemies); stashes Nano 4 / Bio 3, 7/7 hidden, `aegis.Economy.Report 1` says "Nano OK / Bio OK"; fuse boxes linked; weather (rain on, wetness 1, lightning at 23.9 s); **tutorial with real input:** running off the bridge lands at x -9877 with the shock wave, slide passes the pipes (standing capsule 176 cm > 130 gap), a plain run is stopped by the 400 block, double jump gets on it (feet 402), jump + dash crosses the gap (lowest 491), the lane leads to the guards; climb-out step 250; guards face away; Shadow geometry (tunnel roof 420, walkway 500 from a 250 step); dry dock steps -350 / -100; Storm: the gate guard sees the player -> zone Combat -> yard arena active, wave 1 alive; maze arena starts with the Support, customs and pier arenas start. Screenshots `Saved/ch1_bridge_view.png`, `Saved/ch1_yard_gate.png`.
- **Not tested / not done:** a full hand playthrough start -> pier (time budget 16-20 min not measured); a full Shadow run without alarm; the dry dock climb-out by input (geometry only); arenas have no doors and no checkpoints (row 10); boss, cinematics, tanker explosion, crane, water, intel, door kick (placeholders); the other regression suites were not re-run (no gameplay code changed, only the kit meshes were rebuilt); rain also falls inside the warehouse.
- **Next:** play the chapter by hand and say what feels wrong; then M1 row 9 Workbench and row 10 Save / checkpoints (needed for the chapter).
- **Problems:** a running jump off the 12 m bridge flies ~15 m and cleared the pipes -> bridge moved 20 m back. Measured double jump is ~216 cm at the feet (not 277), mantle reaches 260 above the feet -> a 500 wall cannot be climbed; the tutorial uses a 400 block. The editor crashed once in D3D12 after `HighResShot` / Slate captures with the window hidden; relaunched, nothing lost (level was saved).

## 10.12.2026 · Nebil · Chapter 1 assets (CC0 textures, port kit, rain + lightning, GDD §7.1)
- **Done** (GDD §7.1 atmosphere: heavy rain with Niagara, wet materials, rusty container maze, lightning on the horizon every 20-40 s).
  - **Textures (CC0):** 8 ambientCG / Poly Haven sets (CorrugatedSteel005, PaintedMetal004, Rust009, Asphalt031, Concrete034, DiamondPlate008A, MetalWalkway013, Planks037A; 37 textures) + HDRI `T_HDRI_MoonlessGolf` in `/Game/Aegis/Environment/Port/Textures`. Licence notes in `ThirdPartyLicenses/ambientCG_PolyHaven.md`.
  - **Material:** `M_PortSurface` (paint tint, detail normal, world-space rust mask, wetness from `MPC_Weather`: darker base colour, glossy, flatter normal, up-facing surfaces wetter) + 12 instances (`MI_Port_*`: asphalt, concrete, steel, plate, walkway, planks, rust, 4 container colours, tanker).
  - **Port kit** (`Tools/Env/build_port_kit.py`, Geometry Script, re-runnable): `SM_Port_Container20/40`, `Floor_400`, `Wall_400`, `Platform_400`, `Walkway_400`, `Pier_400`, `Barrel`, `FuelTanker`; 50 cm grid, complex collision, 200 cm per UV.
  - **Rain:** `NS_Rain` = GPU emitter "Rain" (6000 streaks recycled in the camera view 1-25 m, velocity-aligned 1-1.6 x 40-70 cm sprites, ~1100 cm/s, light wind) + CPU emitter "Splash" (500/s on a 15 m disc around the actor, 0.2-0.3 s). Materials `M_RainStreak` (unlit translucent, brighter during a flash) and `MI_RainSplash`. Fixed bounds 60 x 60 x 45 m.
  - **`AAegisWeatherController`** (C++, one per level): starts the rain, writes Wetness / RainIntensity to `MPC_Weather`, flashes lightning every 20-40 s (own movable directional light + `LightningFlash` in the MPC; quick pulse, 60 % chance of a second pulse). Cheat `aegis.Weather.Lightning`. Numbers in new `DA_WeatherTuning`.
  - **Test map `L_Test_Port`** (`Tools/Env/build_port_test_scene.py`, re-runnable): 48 x 48 m asphalt yard, pier, walls, 12 container stacks (1-3 high), tanker, barrels, catwalk on top of a stack; moonlight, HDRI sky light, volumetric fog, red / blue / orange neon and sodium lamps, warm start landmark; weather controller.
  - Not in GDD: wetness 1, rain intensity 1, flash 0.18 s, double flash 60 % / 0.12 s, flash light 6 lux, all rain particle numbers, the scene layout and light colours.
- **Tested (PIE):** the pawn spawns in `L_Test_Port`; at runtime `MPC_Weather` Wetness = 1 and RainIntensity = 1; the rain component is active with `NS_Rain` and the streaks are visible; the first lightning was scheduled 35.9 s after start (inside 20-40); `aegis.Weather.Lightning` raises the lightning count and the flash lights the yard (checked with a 3 s flash, then set back to 0.18 s); `NS_Rain` compile state UpToDate, no errors. Screenshots `Saved/port_night_yard.png`, `Saved/port_night_corridor.png`, `Saved/port_lightning.png`. C++ build succeeded.
- **Not tested / not done:** splashes are hard to see at game distance (to tune); wet asphalt reflections are weak; screen-space drops and the visor rain layer; rain / thunder sounds; the crane (not built); performance of 6000 GPU particles not measured; regression suites not re-run (no gameplay code changed); the yard is an art test, not a level-blockout layout (no checkpoints, no route).
- **Next:** M1 plan row 9, Workbench (GDD §4.11, §4.12); later the chapter 1 blockout with this kit.
- **Problems:** in a new level the `StartPIE` tool without a start transform spawned the pawn at 0,0,0 (inside the floor) -> pass `startTransform`. Manual exposure bias 3 gave a black screen; 10 works. Moon + flash directional lights gave the forward-shading priority warning -> moon priority 1.

## 09.12.2026 · Nebil · M1 step 9 (Economy subsystem, GDD §4.12)
- **Done** (GDD §4.12: Nano-Alloy and Bio-Polymer units; enemies drop only fragments, 3 fragments = 1 unit (§4.7); whole units come from stashes; chapter budgets Nano / Bio 5/4, 5/4, 6/4, 6/4, 5/3 = 27 / 19; fragments ~20 % of a budget; >= 60 % of stashes on the Shadow route or in exploration areas; `aegis.Economy.Report` from §14.6).
  - **`UAegisEconomySubsystem`** (game instance subsystem, so the resources stay when the chapter map changes): units, loose fragments, fragments collected, stashes opened; `AddFragment`, `AddUnits`, `CanAfford`, `Spend` (refuses and takes nothing if there is not enough; the workbench in row 9 uses it), `ResetEconomy`; events `OnResourcesChanged`, `OnUnitCompleted`, `OnStashOpened`.
  - **Old way removed:** the counters on `AAegisPlayerCharacter` (`AddResources`, `AddResourceFragment`, `GetNanoAlloy`, `GetBioPolymer`, `GetNanoFragments`, `GetBioPolymerFragments`) are gone. Pickups and `aegis.GiveResources` now go to the subsystem; `test_loot.py` and `test_cheats.py` read the subsystem.
  - **`AAegisStash`** (gray box case 50 x 35 x 30 cm, blue = Nano-Alloy, green = Bio-Polymer, dark once opened): `Resource`, `Units`, `Route` (Shadow / Storm / Exploration); hold E (the `IAegisInteractable` from step 8) for 0.5 s to open it once; `SetContents` for stashes spawned at runtime (boss drops later).
  - **`aegis.Economy.Report [chapter]`** prints every stash (name, resource, units, route, place, opened), the totals, the hidden share against 60 % and the chapter budget (stash part = budget x 0.8, within 1 unit = OK, else TOO FEW / TOO MANY), and what the player holds. Chapter 6+ says that nothing may be placed after T5.
  - Data: new `DA_EconomyTuning` (Project Settings > Aegis Gameplay > Economy): fragments per unit 3, chapter budgets, fragment share 0.2, hidden share 0.6, open time 0.5 s, stash colours.
  - Not in GDD: stash open time 0.5 s, stash size and colours, "OK within 1 unit" in the report.
- **Tested (PIE):** new `Tools/Tests/test_economy.py` 7/7: GDD numbers (3, budgets, 27 / 19, 60 %, 20 %); real Nano-Alloy fragment pickups go 0+1 -> 0+2 -> 1+0 with one unit event; 2 Bio-Polymer fragments stay fragments; a stash shows "[E] Open stash", opens after 0.50 s held, +2 Bio-Polymer, then no prompt and a second hold gives nothing; spending 2 Nano with 1 is refused and takes nothing, 1 Nano + 2 Bio is paid; the report with 4 stashes says chapter 1 "Nano OK / Bio OK" and "TOO FEW HIDDEN" (2 of 4), chapter 3 OK, chapter 6 "No GDD budget". `test_loot` 20/20 and `test_cheats` 10/10 on the subsystem. Full regression 280/280 (economy 7, takedown 9, detection 14, alarm 13, elite 16, support 17, glasscannon 20, enemy 17, weapons 23, loot 20, damage 11, chrono 19, cheats 10, gore 11, hud 14, movement 31, arena 21). Screenshot `Saved/economy_stashes.png`.
- **Not tested / not done:** keeping the resources across a real map change (no second chapter map yet); saving them to disk (save system, later); a resource counter on the HUD (it comes with the workbench screen, row 9); boss drops (bosses are M2+); the stash model and opening sound (art).
- **Next:** M1 plan row 9, Workbench (GDD §4.11, §4.12).
- **Problems:** the runtime-spawned stash kept the colour of its default type; fixed with `SetContents`. Non-ASCII characters inside C++ `TEXT()` showed as "Â·"; the report text is ASCII now.

## 09.12.2026 · Nebil · M1 step 8 (Stealth takedown + fuse boxes, GDD §4.9)
- **Done** (GDD §4.9: takedown = F behind the enemy, within 150 cm, enemy not in Combat, 1.2 s silent; witnesses in sight become Suspicious. Fuse box = hold E 1.5 s, the area's lights go out, enemy sight range -50 %, 1-2 enemies turn Suspicious and come to check the box, can be switched back on).
  - **`UGA_StealthTakedown`** (C++, given to the player next to the glory kill): F runs the glory kill first (a staggered enemy), else the takedown. Target = nearest living enemy within 150 cm whose back faces the player (rear arc 120 deg) and that is not in Combat. Placeholder animation like the glory kill: the player snaps behind it, input locked for 1.2 s (player clock), then the enemy dies with kill type `StealthTakedown` (its loot and Chrono gain were already there). No noise. At the start and at the end every other enemy that sees the player turns Suspicious (`WitnessTakedown`; the victim does not count as a found corpse for it, so the GDD row "-> Suspicious" holds). The body stays 90 s (killed outside Combat).
  - **Interaction (GDD §4.1 E hold):** new `IAegisInteractable` interface; the player traces 220 cm from the camera, holds E (`IA_Interact`, now set on `BP_AegisPlayer`) for the object's hold time; one use per press. The workbench (row 9) will use the same interface.
  - **`AAegisFuseBox`** (gray box cube): links `LightVolumes` and light actors. Off: the volumes go to `FuseOffLightLevel` 0 (sight 2500 -> 1200 cm), the lights hide, and 1-2 of the nearest enemies within 30 m that are not in Combat get a stimulus at the box (Suspicious, walk there). On: the saved levels and lights come back.
  - **HUD (only listens):** under the crosshair "[F] Takedown" when a takedown is possible, "[E] Lights off / on" when looking at a box, and a ring around the crosshair that fills while E is held. Texts, sizes in `DA_HUD` (Prompts); the prompt sits 100 px below the centre at text scale 1.5 after the screenshot check.
  - Data: `DA_CombatTuning` (takedown range 150, time 1.2, rear arc 120, stand-off 10; interact range 220), `DA_DetectionTuning` (fuse hold 1.5, off level 0, checkers 1-2, radius 30 m).
  - Not in GDD: rear arc 120 deg, invulnerable during the takedown (same state as the glory kill), interact range 2.2 m, check radius 30 m, box size.
- **Tested (PIE):** new `Tools/Tests/test_takedown.py` 9/9: GDD numbers; F target and "[F] Takedown" only from behind at 1.3 m (not in front, side, 2 m, or when the enemy is in Combat); a real F press: takedown 1.17 s, dies with StealthTakedown, input free again; nobody heard a noise, body 90 s; a witness 19 m away -> Suspicious (not Search / Combat), an enemy looking away stays Hidden; fuse box: "[E] Lights off", ring 0.50 at 0.75 s, released early = nothing; held 1.50 s -> volume dark, lamp off, sight 2500 -> 1200; the nearest enemy turned Suspicious and went to the box, others and a far one stayed Hidden; switched back on, level and lamp restored. Full regression 273/273 (takedown 9, detection 14, alarm 13, elite 16, support 17, glasscannon 20, enemy 17, weapons 23, loot 20, damage 11, chrono 19, cheats 10, gore 11 on the rerun (the known flaky right-leg aim check failed once), hud 14, movement 31, arena 21). Screenshots `Saved/takedown_prompt.png`, `Saved/fusebox_prompt.png`.
- **Not tested / not done:** a real E key hold (tested through `StartInteract` / `StopInteract`, the same functions the input calls); the neck-break / knife animations and sounds (art, M2); a fuse box in a real level with real lights (gray box chapter); gamepad prompts (the texts say [F] / [E]).
- **Next:** M1 plan row 8, Economy subsystem (GDD §4.12).
- **Problems:** a test edit put a comment after a Python line-continuation backslash; the suite runner crashed and left PIE running (fixed; `run_suites.py` reports such crashes in the log).

## 09.12.2026 · Nebil · M1 step 7 (Alarm states, GDD §4.9)
- **Done** (GDD §4.9 alarm table: Hidden / Suspicious / Search / Combat; Suspicious 15 s -> Hidden, Search 60 s -> Suspicious, Combat 45 s without contact -> Search, reinforcements stay; a seen corpse -> Search; Combat starts the zone's Storm route arena).
  - **Alarm state in `UAegisDetectionComponent`** (per enemy): Hidden -> Suspicious when the meter starts to fill or a noise is heard; Suspicious / Search -> Combat when detected (or hit); timers above (Suspicious counts from the last sight / noise). Leaving Combat empties the meter so the player can be detected again. `OnAlarmStateChanged` event.
  - **Behaviour** (`AAegisAIController::UpdateInvestigate`, run by the existing "Aegis Wait For Target" task, so all `ST_*` trees got it without asset edits): Suspicious walks to the last sight / noise point; Search walks random reachable points within 15 m of the search centre (the corpse, or where the player was last seen) and stands 2 s at each; Hidden stands (patrol routes come with the gray box chapter, plan row 13). Walk speed outside Combat (`UAegisEnemyData.WalkSpeed` 250), run speed in Combat.
  - **Flashlight** (GDD "turns its flashlight on"): a spot light on each enemy, on in Suspicious and Search, off in Hidden, Combat and death. Look values in `DA_DetectionTuning` (Flashlight section).
  - **Alarm zone:** new `AAegisAlarmZone` (designer box + `StormArena` link to an `AAegisArenaDirector`). Enemies inside the box and the arena's reinforcements are members. One member in Combat -> all members join Combat with the player as target and the Storm arena starts (once; a cleared arena stays cleared). Contact (any member sees or hits the player) restarts every member's 45 s timer, so the zone drops to Search together.
  - **Corpses:** an enemy killed outside Combat stays 90 s (`StealthCorpseLifeSpan`) so others can find it; killed in Combat keeps the short 2 s. A killing shot no longer turns the dying enemy into a Combat alarm by itself (its gunshot noise still counts).
  - **Debug:** `aegis.AI.ShowDetection 1` text now starts with the alarm state and its time left; a yellow line shows the walk goal.
  - **Old way replaced:** the AI controller takes / drops its target from the alarm state (the `OnDetected` binding is gone). **Also affected:** `test_detection.py` now keeps its enemies still (`disable_movement`) because Suspicious enemies walk to the player and fill faster up close.
  - Not in GDD: walk speed 250, search radius 15 m, 2 s per search point, accept radius 1.2 m, corpse 90 s, flashlight look, Search also uses the flashlight.
- **Tested (PIE):** new `Tools/Tests/test_alarm.py` 13/13 (GDD timers 15 / 60 / 45 in the data; the run shortens them in memory to 5 / 4 / 3 s and puts them back): Hidden at start, walk 250, flashlight off; a heard gunshot -> Suspicious + flashlight + walked 998 -> 380 cm towards the noise; Suspicious -> Hidden after 4.97 s (timer 5); meter starts -> Suspicious, walks to where it saw the player; detected -> Combat, target, run 650, flashlight off; zone: 3 members, one hit -> all 3 in Combat, Storm arena Active, 1 raise; no contact -> all 3 to Search after 2.95 s (timer 3), targets dropped; search points 7-14 m from the centre (last seen spot); Search -> Suspicious after 3.97 s (timer 4) -> Hidden, arena still active; stealth kill: body 90 s, nobody alarmed; witness sees the body -> Search around it; hit while searching -> Combat; kill in Combat -> 2 s body. Full regression 257/257: detection 14, alarm 13, elite 16, support 17, glasscannon 20, enemy 17, weapons 23, loot 20, damage 11, chrono 19, cheats 10, gore 11, hud 14, movement 31, arena 21. Screenshot `Saved/alarm_flashlight.png` (L_Test_Arena: an alarmed Rusher with its flashlight beam on the wall).
- **Not tested / not done:** the real 15 / 60 / 45 s timers in play (only the shortened ones); a zone and arena in a real level (gray box chapter); "Search: doors lock" (needs the zone's doors, gray box); barks; patrol routes in Hidden; Search in groups (now each enemy walks its own random points around the same centre); a corpse found when the body lies under another enemy's ragdoll.
- **Next:** M1 plan row 7, Stealth takedown + fuse boxes (GDD §4.9).
- **Problems:** after the full test run PIE was left on L_Test_Arena, so the first screenshot spawned enemies on the wrong map (fixed by checking the PIE world name). In daylight on L_Test_Movement the flashlight cannot be seen; the arena map is darker.

## 09.12.2026 · Nebil · M1 step 6 (Detection component: stealth meter, GDD §4.9)
- **Done** (GDD §4.9: 70 deg cone, 25 m sight / 12 m in the dark, light is a multiplier, crouch x0.5 / run x1.0 / slide-dash x1.5, noise radii suppressed shot 5 m / shot 40 m / dash 8 m / ground slam 20 m, white -> yellow -> red arc over the enemy).
  - **`UAegisDetectionComponent`** (C++, on every `AAegisEnemyBase`): each frame, if the player is in the cone, in range and not behind a wall (enemies do not block), the meter fills: 0.5 s at <= 5 m up to 3 s at the edge of the range, x stance, x light (x0.5 in full dark). A heard noise adds 0.5. Full meter = detected: `OnDetected` fires once and the AI takes the player as target. No sight or noise for 2 s -> the meter drains 0.2/s. It keeps `LastStimulusLocation` for the alarm states (next step). Uses the enemy's own time (Chrono Reflex / `aegis.AI.Freeze` slow it).
  - **Old way removed:** the AI controller's AIPerception sight sense and `UAegisEnemyData.LoseSightRadius` are gone; sight is only the meter now. **Also affected:** damage and arena alerts still give the target at once (the meter is set full, no arc); `test_enemy.py` sight check waits 4 s instead of 2 s (the meter takes ~1.9 s at 16 m).
  - **Light:** new `AAegisLightVolume` (designer box, `LightLevel` 0..1, `Priority`; M1 decision: volumes, not probes). Outside any volume `DefaultLightLevel` 1 (lit). `SetLightLevel` is ready for the fuse boxes.
  - **Noise:** the player's shots (`bSuppressed` on `UAegisWeaponData`, false for all weapons until mods), dash start and ground-slam landing call `UAegisDetectionComponent::ReportNoise`.
  - **Data:** new `DA_DetectionTuning` (`UAegisDetectionTuning`), linked from `DA_CombatTuning.DetectionTuning`. Arc colours / size in `DA_HUD` (Detection section).
  - **HUD:** `AAegisHUD` draws a ring over each enemy that is noticing: grey empty ring, filled part white below 50 %, yellow from 50 %, full red for 2 s after detection, then hidden.
  - **Debug:** `aegis.AI.ShowDetection 1` cone now has the range of the moment (shorter in the dark) and the meter colour (green / white / yellow / red) plus "meter %, light, stance x" text.
  - Not in GDD: fill times 0.5 / 3 s, near 5 m, dark fill x0.5, noise gain 0.5, drain delay 2 s and 0.2/s, red shown 2 s, default light 1, arc look.
- **Tested (PIE):** new `Tools/Tests/test_detection.py` 14/14 (GDD numbers in the data; 10 m standing lit detected in 1.10 s (expected 1.12); target set when full; HUD arc white then yellow from 50 %, red when detected, hidden after 2 s; behind it / 27 m / behind Block_300 = meter 0; crouch 2.27 s (expected 2.25, stance x0.5); dark volume: range 1200, unseen at 16 m, 4.60 s at 10 m (expected 4.57); drain holds 2 s then falls; a real shot heard 30 m away +0.5, 2 shots = detected, 45 m hears nothing; suppressed / dash / slam heard just inside the radius, not just outside; a real dash heard at 6 m; damage = instant target with no arc). Full regression 244/244: detection 14, elite 16, support 17, glasscannon 20, enemy 17, weapons 23, loot 20, damage 11, chrono 19, cheats 10, gore 11, hud 14, movement 31, arena 21. Screenshot `Saved/detection_arcs.png` (yellow 75 % and white 45 % arcs).
- **Not tested / not done:** a real ground slam heard (tested through `ReportNoise` with the slam type; the slam call sits next to the existing shockwave broadcast); light volumes in a real level (gray box chapter); a seen corpse -> Search and losing the player (alarm states, next step); a suppressor mod.
- **Next:** M1 plan row 6, Alarm states (Hidden / Suspicious / Search / Combat, GDD §4.9 timers 15 s / 60 s / 45 s).
- **Problems:** `AegisEnemyData.h` had broken "§" characters (an earlier PowerShell edit saved it in the wrong encoding); fixed back to UTF-8. In the first test run the player's bullet hit the enemy it was testing noise on (damage = instant detection): noise tests must shoot away from the enemy.

## 09.12.2026 · Nebil · M1 step 5 (Elite variant: chain Rusher "Zincirli Fedai")
- **Done** (GDD §5.1 Elite: role upgraded, health x2.5, a new ability, max 3 per chapter; §5.3 Ch1 Elite "throws a chain and pulls the player"; §5.2 Elite = 8 points).
  - `Content/Aegis/Characters/Enemies/Elite/`: `BP_Enemy_Elite` (copy of the Rusher BP, capsule scale 1.15 so it reads bigger), `DA_Enemy_Elite` (copy of the Rusher DA, `bElite`, chain on), `DA_Vitals_Elite` 375 health (= Rusher 150 x 2.5) / 50 armor. Same Kallari model, Rusher state tree and gib pieces (no new art, licence `Paragon_Kallari.md`).
  - **Chain (C++, `AAegisEnemyBase`, new `Chain` section in `UAegisEnemyData`):** wind-up 0.8 s (telegraph colour + `SFX_Chain_Windup`, aim follows the player until 0.25 s before the throw) -> chain head flies from `hand_r` at 40 m/s up to 18 m (walls stop it, enemies do not) -> on a hit 10 Kinetic damage + `SFX_Chain_Hit`, the player is pulled to 2.2 m at 18 m/s (max 1.2 s) -> the normal Rusher melee follows. Cooldown 6 s.
  - **Counters:** step/dash out of the line after the aim locks (miss); dash i-frame / any `State.Invulnerable` (the chain passes); a stagger (slide kick) stops the wind-up (no cooldown spent); death and glory stagger stop it too.
  - **AI:** `Aegis Chase Target` throws the chain when the target is 6-18 m away, in sight, and a ranged attack token is free (GDD §5.2 token rule); closer than 6 m it fights in melee as before.
  - **Director (GDD §5.1 "max 3 per chapter"):** `DA_CombatTuning.MaxElitesPerChapter` 3; all arena directors of a level together send at most 3 Elites, a capped Elite is skipped (a wave of only Elites then ends). `ResetArena` (retry after death) gives the arena its Elites back.
  - Sounds are our own (`Tools/Content/make_sfx.py`, note in `ThirdPartyLicenses/Generated_SFX.md`).
  - Not in GDD: every chain number above, the 1.15 scale, the chain needing a ranged token.
- **Tested (PIE):** new `Tools/Tests/test_elite.py` 16/16 (data: Elite flag, director role Elite / own role Rusher, 375 = 150 x 2.5, 8 points, max 3; spawned Elite has 375 health; throws from 12 m after a 0.80 s wind-up; chain visible; hook = 10 Kinetic; pulled 989 cm to 211 cm from it in 0.57 s; melee right after; no throw during the 6 s cooldown, a throw right after it; side step after the lock = miss with no damage; invulnerable = pass-through, not moved; stagger in the wind-up = no throw, no cooldown; from 26 m it walks in and throws at 18 m; at 3 m only melee). `test_arena.py` now 21/21 (+ a wave able to buy 5 Elites sends 3 and the arena ends; reset gives them back). Regression: support 17, glasscannon 20, enemy 17, weapons 23, loot 20, damage 11, chrono 19, cheats 10, hud 14 all green; gore 10/11 on the first run (right-leg shot hit the left thigh), 11/11 on the rerun: a flaky aim check that was there before, gore code not touched. Screenshot: Elite next to a Rusher, chain in flight.
- **Not tested / not done:** a real dash through the chain (tested with the same invulnerable tag via `aegis.God`); the chain hitting a wall in a real level; Elite in a level arena wave (GDD Ch1 wave 3: 1 Elite + 4 Rushers) waits for the gray box chapter; a chain model / rattle loop and a throw animation (now the Rusher telegraph / strike montages and a glowing line); barks.
- **Next:** M1 plan row 5, Detection component (GDD §4.9 stealth meter).
- **Problems:** `aegis.AI.ShowDetection` stayed on after `test_cheats.py` (console variables outlive PIE) and drew sight cones in screenshots; the test now turns it off. A global time dilation of 0.0001 broke the Kallari chain-blade physics until PIE restarted (use >= 0.02 for screenshots).

## 09.12.2026 · Nebil · M1 step 4 (Glass Cannon enemy + off-screen rule)
- **Done** (GDD §5.1 Glass Cannon, §5.2 off-screen attack rule). Model: Paragon Murdock (licence `ThirdPartyLicenses/Paragon_Murdock.md`).
  - `BP_Enemy_GlassCannon` / `DA_Enemy_GlassCannon` / `ST_GlassCannon` / `ABP_Enemy_GlassCannon` / `AM_GlassCannon_*` / `SM_GlassCannon_Gib_*`; `DA_Vitals_GlassCannon` 60 health, 0 armor.
  - **Telegraph (GDD):** 1.2 s red laser from the `Muzzle` socket along the aim line (stretched cylinder, brighter towards the shot, blinks once locked) + rising electronic sound (`SFX_GlassCannon_Charge`, stopped if the shot is cancelled); the body glows red. Shot: 70 Kinetic damage, `SFX_GlassCannon_Shot`.
  - **Dash counter:** the aim follows the player until `AimLockTime` 0.3 s before the shot, then locks; a dash out of the line makes it miss. `AimHeightOffset` 50 cm aims at the upper body so the laser points at the view.
  - **High ground:** new `AAegisPerchPoint` (designer-placed). With `bUsesPerches` the `Aegis Ranged Combat` task claims the highest free perch within 30 m that is >= 10 m from the player and sees them, walks up and shoots from it; it gives the perch up when the player comes within 10 m, after 3 s without sight, or when it flees (6 m). One enemy per perch; a dead claimer frees it.
  - **Off-screen rule (all ranged enemies, `DA_CombatTuning`):** a shooter outside the player's screen does x0.5 damage; before its first off-screen shot a warning sound plays (`SFX_OffScreenWarning`, at the shooter). If it goes off screen only at the moment of the shot, the shot waits 0.6 s after the warning. Coming back on screen re-arms the warning.
  - Sounds are our own (made by `Tools/Content/make_sfx.py`, no download; note in `ThirdPartyLicenses/Generated_SFX.md`), Sound Class `SC_World`, attenuation `ATT_EnemyWarning`.
  - New `Tools/Tests/run_suites.py`: runs many PIE test suites in one go (log in `Saved/Tests/suites_log.txt`).
  - Not in GDD: recovery 2.0 s, spread 0.5 deg, range 40 m, preferred 22 m, flee 6 m, lock 0.3 s, perch distances and times, warning lead 0.6 s, laser look.
- **Tested (PIE):** new `Tools/Tests/test_glasscannon.py` 20/20 (data; laser + sound during the aim; shot exactly 1.2 s after the telegraph; 70 Kinetic on screen; aim follows then locks and a 3.5 m side step dodges; stagger cancels shot, laser and sound; off screen: one warning before the first shot, 35 damage x2, back on screen 70; turned away mid-aim: warning at the shot, shot 1.8 s after the telegraph, 35 damage; perch claimed, ramp climbed, shot from the perch; second Glass Cannon does not take it; player close -> given up; dead claimer frees it). Regression all green: support 17 (test now faces the Support and waits for the bonds), enemy 17, weapons 23, loot 20, damage 11, chrono 19, cheats 10, gore 11, hud 14, arena 19. Screenshots: model next to a Rusher, red laser + red glow.
- **Not tested / not done:** headshot one-shot: only the Breacher kills it with one head shot (162); the Wraith needs 3 head bullets (28 each), so GDD's "headshot in one shot" needs the later marksman weapons; stealth kill (M1 step 7); Glass Cannon in an arena wave and perches in a real level (gray box chapter); bark lines; laser/sound art polish.
- **Next:** M1 step 5, Elite variant.
- **Problems:** the editor lost the MCP connection once after a test run (it was running again with a new PID; cause not found). Duplicating the Murdock demo ABP loaded `MurdockPlayerCharacter` again and PIE stopped at the compile-error dialog (see CLAUDE.md).

## 09.12.2026 · Nebil · M1 step 3 (Support enemy)
- **Done** (GDD §5.1 Support, §5.2 ranged tokens). Model: Paragon Lt. Belica (licence note `ThirdPartyLicenses/Paragon_LtBelica.md`).
  - `BP_Enemy_Support` / `DA_Enemy_Support` / `ST_Support` / `ABP_Enemy_Support` / `AM_Support_*` / `SM_Support_Gib_*` / `M_SupportBond`; `DA_Vitals_Support` 120 health, 0 armor.
  - **Bond:** up to `BondMaxTargets` 4 nearest non-Support allies within `BondRadius` 1500 cm. Bonded allies take damage x(1 - 0.3) (`AegisDamageLibrary`) and attack 25 % more often (recovery / 1.25), glow in the Support's colour (`BondedGlow` 0.12) and get a pulsing beam (cylinder + `M_SupportBond`). Bonds drop when an ally leaves the radius, the Support dies, or the Support is staggered (stagger rule Not in GDD); free slots refill.
  - **First ranged attack** (in `AAegisEnemyBase`, any enemy with `bRangedAttack`): hitscan from the muzzle socket with `RangedSpreadDegrees` spread, `RangedDamage` 8 `Damage.Type.Energy`, Lyra tracer FX; the aim time is the telegraph (0.4 s), then recovery 1.2 s.
  - **`Aegis Ranged Combat` StateTree task:** holds at `PreferredRange` 1600 cm (shoots up to x1.25), walks in when it has no line of sight, flees on the NavMesh when the player is within `FleeDistance` 700 cm, and shoots only with a ranged token (`DA_CombatTuning.MaxRangedAttackers` 3). Enemies now use RVO avoidance so they do not get stuck behind each other.
  - All new numbers are DA fields; range, flee, spread, damage, aim/recovery times and look values are Not in GDD.
- **Tested (PIE):** new `Tools/Tests/test_support.py` 17/17 (bond to the 4 nearest only, beam lengths match distances, glow, 20 -> 14 damage, fire rate x1.25, leave radius / stagger / death drop bonds, 3 of 3 shots hit for 8 Energy, a shot every 1.6 s, holds at 18.5 m, flees from 4.2 m to 7 m without shooting, never more than 3 ranged token holders with 5 Supports). Regression all green: enemy 17, weapons 23, loot 20, damage 11, chrono 19, cheats 10, gore 11, hud 14, arena 19. Screenshots: beams + glow, Support aiming at the player.
- **Not tested / not done:** the off-screen rule for ranged enemies (comes with Glass Cannon), barks and sounds (need CC0 downloads), Support in an arena wave, bond beam art polish, a Support dying to gibs in a real fight (gib assets exist, only the shared gib path was tested).
- **Next:** M1 step 4, Glass Cannon (Paragon Murdock).
- **Problems:** opening the Belica demo character Blueprint pops a blocking compile-error dialog (see CLAUDE.md gotchas).

## 09.12.2026 · Nebil · M1 step 2 (helmet HUD)
- **Done** (GDD §12 HUD, §4.3 armor feedback). Nebil said to build it without a mock first.
  - `AAegisHUD` (Canvas, `AegisUI`). It only reads the player and listens to events (`OnArmorPlateLost`, `UAegisLootSubsystem::OnLootCollected`) and never drives gameplay. It draws:
    - **Bottom left:** health bar, 4 armor plates (each fills with its 25 armor), health and armor numbers.
    - **"PLATE LOST":** the lost plate flashes and the text shows for 1.5 s (GDD §4.3).
    - **Low health:** below 25 % the health bar pulses red (GDD §4.3).
    - **Under the crosshair** (GDD §12):
      - The Chrono bar is an arc, coloured charging / ready / active, with a tick at the activation percent (`ChronoMinActivatePercent`).
      - Dash notches sit on a smaller arc; the recharging notch fills up.
    - **Pickup messages** above the vitals: "+ BIO-GEL x2". The same type within 2 s adds up; messages fade out.
    - **Overdrive:** a red full-screen tint while `State.Overdrive.Active` is on (GDD §4.6).
    - **Crosshair and ammo block** as before.
  - Timers use real time, so Chrono does not slow the HUD.
  - New `UAegisHUDData` / `/Game/Aegis/UI/DA_HUD`: every size, colour, time and player-facing text (pickup names, PLATE LOST, RELOADING) moved out of the HUD class. `BP_AegisHUD.HUDData` = DA_HUD. All look values are Not in GDD.
  - Player: `GetArmorPlateCount()`, `GetArmorPlatesLeft()`, `IsInOverdrive()`.
- **Tested (PIE):**
  - New `Tools/Tests/test_hud.py` 14/14:
    - the vitals text matches the player
    - a lost plate drops the count and shows PLATE LOST, which goes away after 1.5 s
    - the low-health warning shows only below 25 %
    - two Bio-Gels give one "BIO-GEL x2" message, which goes away after 2 s
    - the Chrono arc shows 10 / 62 / 100 %
    - the dash notches follow the charges
    - the Overdrive tint shows only while Overdrive is on
    - the ammo block is still there
  - Regression: weapons 23/23, enemy 17/17, loot 20/20, damage 11/11, Chrono 19/19, cheats 10/10, gore 11/11, arena 19/19.
  - Screenshots in L_Test_Movement (PLATE LOST, pickups, Overdrive tint) and L_Test_Arena.
- **Not tested:**
  - Detection arrows (they come with detection, M1 step 6).
  - Style meter, boss bar, radio portrait (later milestones).
  - The look at 4K and on a gamepad.
  - Visor curvature / noise ("diegetic" look; GDD §12): the HUD is flat for now.
- **Next:** M1 step 3, the Support enemy. Nebil adds the Paragon pack for it (suggested: Lt. Belica) from Fab first.
- **Problems:**
  - The editor crashed once in `EnhancedInput` while PIE was stopping, right after a test run in which the player died. No game code was in the call stack. After a relaunch, all suites passed and every StopPIE worked.
  - `capture_image` fails while the editor window is minimized. Restoring the window fixed it.
  - Player-facing texts are `FText` fields in DA_HUD; moving them to `ST_UI` (GDD §16.1.8) is still open.

## 09.12.2026 · Nebil · M1 step 1 (role tags and role points for all roles)
- **Done** (GDD §5.1 roles, §5.2 AI Director points):
  - M1 plan approved (`docs/M1_PLAN.md`, decisions written there):
    - HUD moves up to step 2.
    - Ranged attacks are hitscan with a tracer.
    - Detection light comes from light volumes.
    - Support and Glass Cannon get new Paragon models.
  - Native tags `Enemy.Role.Support`, `Enemy.Role.GlassCannon`, `Enemy.Role.Elite` (they were only in the .ini before).
  - `UAegisEnemyData`:
    - New `bElite` flag: Elite is a variant of a role, not a role of its own.
    - New `GetDirectorRole()`: returns Elite for an Elite, otherwise the role.
    - The AI Director points (`UAegisArenaData::GetPointsForData`, also BlueprintPure) and the loot base row both use the director role.
  - `DA_Arena_Test` RolePoints: Rusher 2, Support 3, Glass Cannon 3, Elite 8 (GDD values).
  - `DT_LootRules`: rows for Support, GlassCannon and Elite. Each is a copy of the Rusher row (ammo 0.3, Bio-Gel 0.15); the values are Not in GDD.
- **Tested (PIE):**
  - arena 19/19, with 3 new checks:
    - points per role, and any Elite = 8
    - an Elite uses the Elite tag for points and loot but keeps its role for behaviour
    - every role has a loot base row
  - loot 20/20.
- **Not tested:** a real mixed wave (no Support / Glass Cannon enemy exists yet; comes with steps 3 and 4).
- **Next:** M1 step 2, the HUD: health / armor, ammo, Chrono bar, dash charges, detection arrows, pickup messages, Overdrive tint. Show a mock first (visual change). Nebil adds the Paragon packs for Support (suggested: Lt. Belica) and Glass Cannon (suggested: Murdock) before step 3.
- **Problems:** first build failed: the tag namespace is `AegisTags`, not `AegisGameplayTags`.

## 09.12.2026 · Nebil · Dismemberment on the killing shot (arms, legs, head)
- **Done** (GDD §4.8 gore rule; the rule itself is Not in GDD, decided by Nebil: only the killing shot, legs included, enemy behaviour unchanged):
  - `Tools/Content/make_gibs.py` (editor tool): cuts limb pieces out of a skeletal mesh by dominant bone weight.
    - Pieces: `upperarm_l/r`, `thigh_l/r` and `head` subtrees.
    - Tentacle bones are left out; in the reference pose they stand out as 2 m rods.
    - Orphan vertices are removed, the pivot sits at the limb root, and each piece gets one convex-hull collision.
    - Re-running it updates the assets in place.
    - Output: `Rusher/Gibs/SM_Rusher_Gib_{ArmL,ArmR,LegL,LegR,Head}`: arm 100 cm, leg 109 cm, head 22 cm.
  - `AAegisGib`: a physics piece that ignores pawns, camera and bullets and removes itself after `GibLifeTime`.
  - `UAegisEnemyData` "Gore" fields: `GibPieces` (bone + mesh), `GibSpeed`, `GibUpSpeed`, `GibSpin`, `GibLifeTime`, `GibFX`. All values are Not in GDD.
  - `AAegisEnemyBase`:
    - Weapons report each bullet hit through `NoteBulletHit`.
    - On a normal (not glory) death, the limbs hit in that frame get `HideBoneByName`; a gib flies along the shot direction and sparks play at the wound.
    - The model's physics bodies now block Visibility (query only), so arms and legs outside the Body volume can be hit.
    - A Body-volume hit counts as torso (nothing comes off). A Head-volume hit or a head bone takes the head.
    - A hit on the skeleton root body (a big hip shape in Kallari's physics asset) uses the nearest bone.
  - `aegis.Gore 0` (reduced violence) turns dismemberment off.
  - `UAegisTestLibrary::SpawnActorForTest`: Python cannot spawn into the PIE world by itself.
- **Tested (PIE):**
  - New `Tools/Tests/test_gore.py` 11/11:
    - each arm, each leg and the head come off on a killing shot, with the bone hidden and the right piece simulating physics
    - a chest kill and a non-killing arm hit take nothing
    - `aegis.Gore 0` takes nothing
    - pieces ignore bullets and pawns, and are gone after 6 s
  - Regression: weapons 23/23, enemy 17/17, loot 20/20, damage 11/11, Chrono 19/19, cheats 10/10, arena 16/16.
  - Slow-motion screenshot: left arm cut at the shoulder, the piece lands behind the Rusher.
- **Not tested:** glory kill (the code skips dismemberment there, but no test covers it); hydraulic fluid / blood (only sparks for now; the GDD gore rule asks for blood + hydraulic fluid + sparks); a settings-menu switch for `aegis.Gore` (no settings menu yet).
- **Next:** blood / hydraulic fluid effect at the wound and on the piece; a "Violence: Full / Reduced" option in the settings menu that sets `aegis.Gore`; gib meshes for the other enemy models.
- **Problems:** first tries hit a leftover live test enemy in the line of fire. Fixed by moving tested enemies away and killing them (Python `destroy_actor` does nothing in PIE).

## 09.12.2026 · Nebil · Weapons get Lyra art: first-person model, muzzle flash, tracer, impact, crosshair, ammo counter
- **Done:**
  - Copied 88 Lyra packages (rifle and shotgun models, 5 Niagara systems and their dependencies) into `Content/Weapons` and `Content/Effects`. Licence note: `ThirdPartyLicenses/Lyra.md`.
  - `UAegisWeaponData` new "View" fields: `ViewMesh`, `ViewOffset/Rotation/Scale`, `MuzzleOffset`, `ViewKickBack/Pitch/Recovery`, `MuzzleFlashFX`, `TracerFX`, `ImpactFX`, `CharacterImpactFX`, muzzle light colour, intensity and time. `UAegisWeaponRules::ViewModelDepthScale` (0.25) feeds the camera's first-person scale, so the gun does not sink into walls.
  - `AAegisWeaponBase`:
    - `ViewMesh` (first-person primitive) is attached to the owner's camera; only the equipped weapon is visible.
    - On each shot: model kick, muzzle light, and Lyra Niagara user parameters (`User.Trigger`, `User.MuzzlePosition`, `User.ImpactPositions` / `ImpactNormals` / `NumberOfHits`), with one tracer per pellet and separate world and character impacts.
    - Module adds `Niagara`.
  - `AAegisHUD` (Canvas):
    - The crosshair gap grows with weapon spread (half while aiming).
    - Bottom right: weapon name and `magazine / pool`; the counter turns red at 25 % of the magazine or less.
    - The HUD only reads.
  - `DA_Weapon_Wraith` uses `SM_Rifle` and `DA_Weapon_Breacher` uses `SM_Shotgun`, both at yaw -92 (barrel = mesh +Y). Muzzles: Wraith (0, 52, 2), Breacher (0, 34, 0). View offsets: Wraith (60, 15, -19), Breacher (53, 15, -18), so the stock stays >= 15 cm in front of the camera (closer, the near clip plane cut the rear half and it looked see-through).
  - `ABP_Enemy_Rusher`: removed the 4 "Cast To KallariPlayerCharacter" nodes with their combo calls, the Attacking bind and the `Character` variable. They loaded the broken Paragon demo Blueprint, which blocked PIE with a "Blueprint compile error" dialog.
- **Tested (PIE):**
  - weapons 23/23 (new: model on `FirstPersonCamera` with the muzzle 85 cm ahead; 57 effects for 19 shots; HUD text `WRAITH | 21 / 240` matches).
  - enemy 17/17, loot 20/20, damage 11/11, Chrono 19/19, cheats 10/10, arena 16/16.
  - Screenshots in L_Test_Arena: tracer runs from the muzzle to the crosshair, sparks at the hit point; Breacher shows a wider crosshair.
- **Not tested:** Breacher's muzzle point by number (only by eye; orientation corrected after Nebil's report, weapons re-run 23/23); fire sounds (not wired yet; Lyra sounds were not copied); the look at 4K.
- **Next:** fire / reload sounds; first-person arms; models for Support / Glass Cannon / Elite (M1).
- **Problems:** the first weapons run right after an editor restart missed all 19 Wraith body shots (first-PIE hitch); the rerun passed 23/23. The editor crashed once in D3D12 during a game-viewport capture (MCP `capture_image`), not in game code. Camera recoil causes strong motion blur on Breacher shots (engine motion blur; can be reduced in post-process later).

## 09.12.2026 · Nebil · Rusher walk/run animation fix
- **Done:** enemies slid in the idle pose while moving. Cause: AI path following set the velocity directly, so `GetCurrentAcceleration` stayed 0 and `ABP_Enemy_Rusher` (Kallari ABP) never left Idle (`IsAccelerating` false). Fix: `AAegisEnemyBase` constructor sets `GetNavMovementProperties()->bUseAccelerationForPaths = true`.
- **Tested (PIE):** chasing Rushers: velocity 650, acceleration 2048, `IsAccelerating` true; screenshot in L_Test_Arena shows the run cycle. arena 16/16, enemy 17/17, loot 20/20, Chrono 19/19.
- **Next:** weapon visuals from Lyra (`../LyraStarterGame/Content/Weapons`: Rifle, Shotgun, Pistol; 1.8 GB content): migrate `SK_Rifle` → Wraith, shotgun → Breacher, plus muzzle flash / tracer / impact, crosshair and ammo counter.
- **Problems:** none new.

## 09.12.2026 · Nebil · Rusher gets the Paragon: Kallari model (no more gray box enemy)
- **Done:**
  - `UAegisEnemyData` new "Character" fields: `CharacterMesh`, `AnimClass`, `HeadBone`, `MeshOffset`, `MeshYaw`, `StateOverlayMaterial`, `TelegraphMontage`, `StrikeMontage`, `StaggerMontage`, `DeathMontage`.
  - `AAegisEnemyBase::InitCharacterMesh`: with a model set, the gray box Body/Head become invisible hit volumes; Head (tag "Head") follows the `head` bone; `FitBodyToMesh` keeps the Body volume under the head every frame (crouched poses had hidden the head inside the body).
  - `UpdateActionMontage`: telegraph (rate fitted to `AttackTelegraphTime`), strike, stagger (loop, stopped at stagger end) and death (holds last frame) play as montages on slot `UpperBody`; the `FullBody` curve (value 1) in `A_Rusher_*` makes them full-body.
  - State colours on the model: `M_EnemyStateOverlay` (additive fresnel) as overlay material for telegraph / stagger / glory stagger.
  - `ABP_Enemy_Rusher` = copy of `Kallari_AnimBlueprint` (locomotion, aim offset, foot IK). Changes: BeginPlay no longer plays `LevelStart_Montage`; `YawDelta` divides by `max(DeltaTimeX, 0.001)` (was a divide-by-zero warning every frame).
  - `DA_Enemy_Rusher` uses all of it. Licence note: `ThirdPartyLicenses/Paragon_Kallari.md`.
- **Tested (PIE):** enemy 17/17, weapons 20/20, Chrono 19/19, loot 20/20, damage 11/11, cheats 10/10, arena 16/16. Line traces at the model: head bone → `Head`, spine/pelvis → `Body` on all 3 Rushers. Screenshot in L_Test_Arena: Rushers run in, attack, telegraph glow visible. 0 "Divide by zero" / overlay warnings after the fixes.
- **Not tested:** movement test (no enemy code in it); glory-kill and death animations only seen through the tests, not by eye.
- **Next:** weapon visuals (first-person model, muzzle flash, tracer, impact, crosshair, ammo counter): needs the Lyra Starter Game from Fab. Then Support / Glass Cannon / Elite models (Belica, Wraith, Grux/Steel) in M1.
- **Problems:**
  - ABPs created with `AnimBlueprintFactory` + `AnimGraphService` in this engine version output an empty pose (all bones scale 0) even with one sequence player; the broken ones are in `Content/Aegis/_to_delete/`. Copying a working ABP is the workaround.
  - `Content/ParagonKallari` is 2.2 GB: do not push it to a public remote (licence); each member adds it from Fab.
  - Old `UAegisEnemyAnimInstance` C++ class removed (unused after the switch).

## 09.12.2026 · Nebil · M0 step 10 (GDD §14.6 console commands) · M0 code list done
- **Done:**
  - `aegis.Overdrive 0|1` (no argument toggles) sets `State.Overdrive.Active` on the player. GDD §4.6 effects that read it:
    - player damage x1.4: `DA_CombatTuning.OverdriveDamageMultiplier`, applied in `UAegisDamageLibrary::ApplyDamage` when the instigator is the player
    - glory kill at 35 % health and Chrono bar x2: these already read the tag
    - dash charge time 0.8 s: `DA_MovementTuning.DashRechargeTimeOverdrive`, `UAegisCharacterMovementComponent::GetDashRechargeTime`
  - `aegis.GiveResources N B`: whole Nano-Alloy / Bio-Polymer units on the player (`AddResources`, `GetNanoAlloy`, `GetBioPolymer`), kept there until `UAegisEconomySubsystem` (M1).
  - `aegis.AI.ShowDetection 0|1`: each enemy's sight cone (green = no target, red = target) and a red line to its target. M0 has sight only.
  - Test: `Tools/Tests/test_cheats.py` (results `Saved/Tests/cheats_results.txt`).
  - §14.6 commands now in the game:
    - `aegis.God`, `aegis.GiveAllWeapons`, `aegis.GiveResources`
    - `aegis.Chrono.Infinite`, `aegis.Overdrive`
    - `aegis.AI.Freeze`, `aegis.AI.ShowDetection`, `aegis.AI.ShowTokens`
    - `aegis.Arena.Skip`, `aegis.Loot.Debug`
- **Tested (PIE):** cheats test 10 passed, 0 failed:
  - `aegis.Overdrive 1` sets the tag; `0` clears it; no argument toggles it.
  - Damage: 10 damage → 10.00 normally, 14.00 in Overdrive. Enemy damage to the player is not boosted (10.00).
  - Chrono: +10 % gain → 20 in Overdrive, 10 without.
  - Dash recharge: 0.78 s in Overdrive, 1.18 s without.
  - Glory stagger reached at 30 % health in Overdrive.
  - `aegis.GiveResources 5 3` → Nano-Alloy 0 → 5, Bio-Polymer 0 → 3.
  - `aegis.AI.ShowDetection 1` is set; screenshot shows red cones on the alerted Rushers and a green cone on the idle one.
  - Re-run after the change: movement 31/31, damage 11/11, weapons 20/20, enemy 17/17, Chrono 19/19, loot 20/20, arena 16/16. 144 checks, all green.
- **Not done (systems come in later milestones, so their commands wait):**
  - `aegis.Checkpoint.Next|Prev` and `aegis.Chapter N`: save / checkpoint, M1.
  - `aegis.Economy.Report`: stashes and economy, M1.
  - `aegis.Style.Debug`: style score, GDD §4.14.
  - Overdrive red HUD tint and music layer (no HUD / music yet); the Overdrive story trigger (M4).
  - Fragment → unit conversion (3 fragments = 1 unit, GDD §4.12) waits for the economy subsystem.
- **Also fixed in `L_Test_Arena`:** all walls raised to 10 m (lintels 3–10 m), NavMesh bounds raised to match.
  - Why: a double jump (~277 cm) plus a mantle (260 cm) reaches ~537 cm above the feet, so the player could climb the old 5 m room walls. From a 3 m platform that is ~837 cm, over the old 8 m arena wall.
  - Rule R3: walls must be ≥ reach + 50.
  - Arena test re-run: 16/16.
- **Risks found (not fixed, need a decision):**
  - The player dying inside an arena does not call `ResetArena`: there is no respawn system yet (M1 save / checkpoint step).
  - Spawns use `AdjustIfPossibleButAlwaysSpawn`: an enemy can appear pushed aside if a spawn point is blocked.
- **Problems:** none new. Note: this step touches 9 files and was built without asking for a plan first, because Nebil was away and said not to wait for answers.
- **Next:**
  - M0 check (GDD §15): Nebil plays `L_Test_Movement` and `L_Test_Arena` by hand with mouse and keyboard and says whether movement and gunplay feel fun. Also try the new debug commands.
  - Then the M1 plan (GDD §15): the 3 enemy roles (Support, Glass Cannon + Elite) with their points in `DA_Arena_*`; detection / stealth; workbench and economy; save / checkpoint; HUD.
  - The first M1 step is a plan to show, not code. Draft: `docs/M1_PLAN.md` (13 steps + 4 questions), waiting for Nebil's OK.

## 09.12.2026 · Nebil · M0 step 9 (L_Test_Arena + AAegisArenaDirector)
- **Done:**
  - `AAegisArenaDirector` (GDD §14.3, §5.2), in `AegisGameplay/Arena/`:
    - The player entering `StartVolume` locks every door.
    - Waves are point budgets sent in groups; a new group comes when the points on the field drop below the threshold.
    - Never more than `MaxAliveEnemies` (14) alive at once.
    - Spawn point choice: outside the player's view cone or behind cover (line trace), and at least 1200 cm away. If none fits: the farthest hidden point, then the farthest point. Each spawn is recorded (`GetSpawnRecords`).
    - After the last wave the doors open.
    - `ResetArena()` (for a retry from the arena-start checkpoint).
    - Events `OnArenaStarted`, `OnWaveStarted`, `OnArenaCleared`. The checkpoint is a log line for now (save system M1).
  - `AAegisArenaDoor`: gray box panel. Closed = red light. Open = panel sunk into the floor, green light.
  - `AAegisArenaSpawnPoint`: arrow, hidden in game.
  - `UAegisArenaData`, `/Game/Aegis/Data/DA_Arena_Test`:
    - role points: only Rusher = 2 for now; the other role tags do not exist yet
    - max 14 alive
    - wave 1 = 12 points, wave 2 = 16 points; groups of 8, refill below 4
    - spawn, door and look values
  - Enemy `Alert(Target)` + `OnAlerted`: arena spawns go for the player at once. `AAegisAIController` listens.
  - Console: `aegis.Arena.Skip` (GDD §14.6) removes the living arena enemies and opens the doors.
  - `/Game/Aegis/Levels/Test/L_Test_Arena` (level-blockout skill):
    - Layout:
      - start room 15 x 15 m → 4 m door → arena 40 x 40 m (walls 8 m) → 4 m door → exit room
      - 2 platforms 3 m high, each with a 15° ramp
      - 7 high covers 250 cm and 7 low covers 100 cm
      - 6 spawn points, 2 of them on the platforms
    - Folders `Area1_Start` / `Area2_Arena` / `Area3_Exit` / `Lights` / `Gameplay`; NavMesh.
    - Lights:
      - dark overall; warm start room, orange arena, cyan exit room
      - guide light over each exit door
      - fixed exposure (post process, brightness 6)
  - Test: `Tools/Tests/test_arena.py` (results `Saved/Tests/arena_results.txt`).
- **Tested (PIE):** arena test 16 passed, 0 failed:
  - Before the start the entry door is open and the exit door closed. Walking in starts the arena and closes both doors; a trace through the entry door is blocked.
  - Wave 1:
    - The first group is 4 Rushers (8 points).
    - The Rushers target the player at once and run in (2885 → 1260 cm in 2.5 s).
    - At 2 points left, the rest of the budget comes (2 Rushers, 12/12 spent).
    - Killing all of them starts wave 2.
  - Cap: lowered to 3 for the test, it held at 3, and one death let the 4th spawn.
  - Totals: all waves cleared → both doors open; 14 Rushers in all; max alive seen 4.
  - Spawn points: all 14 spawns were out of sight; the closest was 1751 cm away.
  - `ResetArena` → idle, doors back. `aegis.Arena.Skip` → 2 enemies removed, cleared, doors open.
  - NavMesh path from all 6 spawn points to the centre (also up the ramps).
  - Re-run: movement 31/31, damage 11/11, weapons 20/20, enemy 17/17, Chrono 19/19, loot 20/20.
  - Screenshots:
    - From the start room, the entry door + guide light is the brightest spot.
    - Inside the arena, the exit guide light is the brightest spot and the floor is lit after adding 4 fill lights.
- **Not done:**
  - Explosive barrels (no system yet).
  - Real checkpoints / save.
  - Support, Glass Cannon and Elite roles (only Rusher points).
  - Off-screen attack rule (GDD §5.2, needs ranged enemies).
  - The hand-played feel of the full loop.
  - `reference.md` metrics gym still not measured; sizes come from the step 3 movement test (jump 117 cm, mantle 120 cm from the ground).
- **Not in GDD (guesses):**
  - group 8 points, refill below 4
  - spawn interval 0.4 s, wave start delay 2 s
  - min spawn distance 1200 cm, view cone 65° half angle, sight test height 120 cm
  - door move time 0.6 s; arena layout sizes
- **Problems:**
  - Python cannot spawn actors in PIE (no `begin_deferred_actor_spawn_from_class`), hence `ResetArena` for the Skip test.
  - Light edits in the same Python call as `StopPIE` change the PIE copies, not the editor level: edit in a separate call.
  - Spawn points 4–6 were never chosen from the entry position (too close or visible); fine for now.
- **Next:** M0 step 10: the M0 console commands left from GDD §14.6: `aegis.Overdrive`, `aegis.GiveResources`, `aegis.AI.ShowDetection`.

## 09.12.2026 · Nebil · M0 step 8 (loot: UAegisLootSubsystem)
- **Done:**
  - `UAegisLootSubsystem` (world): runs the GDD §4.7 algorithm on every `UAegisCombatEventsSubsystem::OnEnemyKilled`:
    - Step 1, base drop by role: `DT_LootRules`, Rusher row: small ammo 30 %, small Bio-Gel 15 %.
    - Step 2, need drops: health < 35 % → 2 Bio-Gel; held weapon ammo < 30 % → 2 universal mags. Each is 85 % likely, x1.5 (ceil = 3) on a glory kill.
    - Step 3: glory kill = 3 armor shards, plus a Nano fragment 12 % of the time. Stealth takedown = 1 shard.
    - Step 4, pity: health < 20 % and > 6 s since the last Bio-Gel → 1 large Bio-Gel.
    - Step 5: at most 12 pickups on the ground (the oldest goes), 350 cm magnet.
  - Subsystem API: `EvaluateDrops` (no spawn, for tests and debug), `MakeContext`, `SpawnDrops`, `SetSeed`, `OnLootCollected`.
  - `AAegisPickup` + `/Game/Aegis/Core/Loot/BP_Pickup`: a gray box glowing sphere. It is pulled in within the magnet radius and collected at 70 cm.
    - Bio-Gel +10 (small) / +25 (large) health; armor shard +5 armor; universal mag 40 rounds (60/40 split, GDD §4.10); small ammo 15.
    - Nano and Bio-Polymer fragments are counted on the player (`GetNanoFragments`) until `UAegisEconomySubsystem` (M1).
    - Bio-Gel, shards and ammo stay on the floor while that value is full.
  - Colours: Bio-Gel green, ammo orange, armor shard blue (GDD §4.7); Nano purple and Bio-Polymer teal are guesses.
  - `DA_LootTuning` (`/Game/Aegis/Data`) holds every number. It is found through Project Settings > Aegis Gameplay (`UAegisGameplaySettings`, `Config/DefaultGame.ini`).
  - Player: `Heal`, `AddArmor`, `GetMaxHealth`, `GetMaxArmor`. Inventory: `GetCurrentAmmoFraction` = (mag + pool) / (mag size + pool cap). Native `Loot.*` tags.
  - Console: `aegis.Loot.Debug 0|1` prints every decision (reasons included) on screen and to the log.
  - Renamed `SM_Chrono` → `MIX_Chrono` (GDD §14.5 uses `SM_` for static meshes); `DA_CombatTuning` follows.
  - Test: `Tools/Tests/test_loot.py` (results `Saved/Tests/loot_results.txt`).
- **Tested (PIE):** loot test 20 passed, 0 failed:
  - Algorithm, 4000 rolls each with seed 1234:
    - base: ammo 0.303 / Bio-Gel 0.145
    - need: Bio-Gel x2 0.854, mags x2 0.840; no need drops at 36 % health / 31 % ammo
    - glory kill: 3 shards every time, x3 need drops 0.845 / 0.848, Nano 0.122
    - takedown: 1 shard
    - pity: 15 % health and 7 s → always; at 5 s or 25 % health → never
    - no `DT_LootRules` row → no base drop
  - Context from the real player: health 0.300, ammo 1.000.
  - Pickups:
    - At 4.2 m it is not pulled; at 3 m it is pulled and collected (health 30 → 40).
    - At full health a Bio-Gel stays.
    - Shard: armor 0 → 5. Universal mag: Kinetic pool 200 → 224. Nano fragment: count 0 → 1.
    - 15 drops → 12 on the ground, the 3 oldest removed.
  - Real kills:
    - A glory kill dropped 3 shards on the floor (z 15). They stayed while armor was full.
    - A normal kill at 30 % health dropped 2 Bio-Gel at the body.
    - The debug log line read "need: health 30% < 35% -> 2 Bio-Gel".
  - Re-run: enemy 17/17, Chrono 19/19, movement 31/31, damage 11/11, weapons 20/20.
  - Screenshot of all 7 pickup types: the colours read clearly after lowering the glow to 1.5–2.
- **Not done:**
  - Difficulty (Valkyrie lowers the need thresholds to 25 %, GDD §4.15): no difficulty system yet.
  - Pickup sound and VFX, HUD pickup message.
  - Bio-Gel Efficiency mod (+40 %, workbench).
  - Stealth takedown (the rule is in, the kill type is not).
  - Bosses' guaranteed Nano + Bio-Polymer.
  - Pickups do not bob or spin.
- **Not in GDD (guesses):**
  - Rusher base chances 30 % / 15 %.
  - Pickup amounts: universal mag 40 rounds, small ammo 15.
  - Which Bio-Gel size drops: small for base and need drops, large for pity.
  - Pickup behaviour: the oldest goes at the cap; full values are not collected; magnet speed 1200 cm/s; collect radius 70 cm; scatter 90 cm.
  - Look: pickup sizes and glow; Nano and Bio-Polymer colours.
  - What "ammo %" means: magazine + pool.
- **Problems:**
  - `EditorAssetLibrary.does_asset_exist` returned False for `DA_LootTuning` once while the asset was loaded; `unreal.load_asset` with the full object path worked.
  - Python cannot set `UAegisGameplaySettings` (soft pointer not exposed), so the ini was written by hand and loaded with `RELOADCFG AegisGameplaySettings`.
- **Next:** M0 step 9: `L_Test_Arena`, a gray box arena with Rushers to play the whole loop (GDD §16.2). Read GDD §7.0 and the arena rules first.

## 09.12.2026 · Nebil · M0 step 7 (Chrono-Reflex)
- **Done:**
  - `UAegisChronoComponent` (player): bar in `ChronoEnergy` (0..100 %), start rules (>= 25 %, 1.0 s cooldown), drain 100 % per 4.0 real s, early cancel keeps the rest. World `SetGlobalTimeDilation(0.25)`; the player and every actor it owns (weapons) get `CustomTimeDilation = 4`, so movement, fire rate, reload and dash timers stay real time. Enemies are never touched one by one, so `aegis.AI.Freeze` and Chrono do not overwrite each other. Sets `State.Chrono.Active`. Events `OnChronoStarted`, `OnChronoEnded`, `OnEnergyGained(Gained, NewEnergy)`.
  - Gains: kill +10, headshot kill +15, Glory Kill +25, stealth takedown +15 (no takedown yet), slide kick stagger +3; x2 in Overdrive (GDD §4.6). Only the player's own kills count.
  - `UGA_ChronoReflex` on Q / RB (`IA_Chrono`, `BP_AegisPlayer.ChronoAction`); Q again = early cancel (`AAegisPlayerCharacter::ToggleChrono`). Blocked during a glory kill.
  - `UAegisCombatEventsSubsystem` (world): `OnEnemyKilled(Enemy, Killer, KillType, bHeadshot)` for every enemy death (Chrono listens; loot in step 8 will too).
  - Headshot flag through the damage path: `ApplyDamage(..., bHeadshot)` adds the native tag `Damage.Headshot` (not in GDD §14.4), `FAegisDamageResult::bHeadshot`, `AAegisEnemyBase::WasKilledByHeadshot`. The weapon sets it when a pellet hit the head.
  - `UAbilityTask_WaitOwnerTime`: the glory kill wait now runs on the player clock (was world time, so 3.2 s under Chrono).
  - Look: the camera post process blends in over 0.15 s: saturation 0.7, ice-blue colour gain, edge chromatic aberration.
  - Sound: `/Game/Aegis/Audio/Mix/SM_Chrono` (fade 0.15 s, `SC_World` pitch 0.8, low-pass 1200 Hz) pushed while Chrono runs; `SC_Player` stays clear. `DA_CombatTuning` has a new "Chrono" section with every value.
  - Console: `aegis.Chrono.Infinite 0|1`.
  - Test: `Tools/Tests/test_chrono.py` (results `Saved/Tests/chrono_results.txt`).
- **Tested (PIE):** Chrono test 19 passed, 0 failed:
  - Q is refused at 0 % and 20 %, starts at 100 %. While on: world 0.25, player x4, weapon x4, tag set, look alpha 1 (saturation 0.70, fringe 3.0), mix pushed.
  - A full bar lasted 3.999 s real time. Off: everything back to 1, tag and mix removed.
  - Cooldown: refused at 0.5 s, accepted at 1.1 s. Early cancel after 1.02 s kept 74.6 %.
  - Speed in Chrono: player walk 708 → 693 cm per 0.8 real s; Wraith 1117 RPM in real time; Rusher 672 → 168 cm/s (ratio 0.250).
  - Freeze during Chrono: enemy 0 → 1, world stays 0.25.
  - Glory kill under Chrono took 0.797 real s and gave +25 (and not +10).
  - Gains: real Wraith headshot kill +15; slide kick +3; damage from another actor +0; body kill in Overdrive +20; plain gain +10; Infinite keeps 100 % after 2 s.
  - Re-run: enemy 17/17, movement 31/31, damage 11/11, weapons 20/20.
  - Screenshots before / after: Chrono reads paler and cooler, with colour fringes on the edges.
- **Not done:**
  - Chrono arc under the crosshair (HUD).
  - Bullet trail ribbons (Niagara), enemy laser sights x3 (no ranged enemy yet), visor flash on exit.
  - "Vuuum" in/out sounds and heartbeat: need CC0 sound files, ask before download. No sound uses `SC_World` / `SC_Player` yet, so the mix was only checked as pushed, not heard.
  - Music layer.
  - Hold-to-use option and "reduce flashing" (settings menu, GDD §13).
  - Chrono I / II upgrades (workbench).
  - Style points for Chrono kills.
- **Not in GDD (guesses):** fringe 3.0, tint (0.85, 0.95, 1.15), blend 0.15 s, world sound pitch 0.8, low-pass 1200 Hz, mix fade 0.15 s, tag `Damage.Headshot`.
- **Problems:**
  - Under Chrono the enemy glory stagger window (3 s, enemy clock) lasts 12 real seconds. This is how a slowed world should work, but check it in play.
  - Projectiles spawned by the player later must be owned by it, or they will be slowed too.
- **Next:** M0 step 8: `UAegisLootSubsystem` (GDD §4.7), listening to `UAegisCombatEventsSubsystem::OnEnemyKilled`. Read GDD §4.7 first.

## 09.12.2026 · Nebil · M0 step 6 (Rusher, StateTree, stagger, Glory Kill)
- **Done:**
  - `UAegisEnemyData` (DA_Enemy_Rusher: role tag, vitals 150 / 50, StateTree, run speed, sight 2500 cm / 70°, melee 40 with 0.5 s telegraph, attack / hit range, recovery, hold distance, slide kick stagger 0.6 s, can stagger / can be glory killed, gray box colours + `M_Graybox` material) and `UAegisCombatTuning` (DA_CombatTuning: glory threshold 20 % / Overdrive 35 %, window 3.0 s, recover to 25 %, range 250 cm, duration 0.8 s, slide kick 15, max 2 melee / 3 ranged attackers).
  - `AAegisEnemyBase` (AegisGameplay): GAS vitals like the player, gray box body + head (`Head` tag for headshots, capsule ignores Visibility so traces hit the meshes), own clock (Chrono-ready), short stagger and glory stagger (`Enemy.State.Staggered`), attack telegraph → hit → recovery, death (tips over, removed after 2 s). Colours: red normal, yellow telegraph, flickering orange glory stagger, grey short stagger. Events `OnDamaged`, `OnStaggered`, `OnStaggerEnded`, `OnAttackTelegraph`, `OnAttackStrike`, `OnDied(Enemy, Killer, KillType)`.
  - `AAegisAIController` (AegisAI): AIPerception sight from the enemy data, StateTree AI component (tree from the data), target stays once seen or when hit. `UAegisAttackTokenSubsystem` (GDD §5.2 tokens). StateTree nodes: Wait For Target, Chase Target, Melee Attack, Staggered + conditions Is Staggered, Has Target.
  - `ST_Rusher`: Root → Staggered (enter: is staggered) / Idle (enter: no target) / Chase → Attack → Root.
  - `UGA_GloryKill` on F (`IA_Execute`): nearest glory-killable enemy within 250 cm, player snaps in front of it, input locked, `State.Invulnerable.Execution` for 0.8 s, enemy dies (kill type GloryKill), look direction restored. Player events `OnGloryKillStarted`, `OnGloryKill`, `OnSlideKick`.
  - Slide kick (GDD §4.2): sliding into an enemy → 15 damage + its slide kick stagger, once per enemy per slide. Landing shock wave now hits enemies: 40 centre → 15 edge, 0.8 s stagger.
  - Console: `aegis.AI.Freeze 0|1`, `aegis.AI.ShowTokens 0|1` (GDD §14.6). Native tags `Enemy.Role.Rusher`, `Enemy.State.Staggered`.
  - `L_Test_Movement`: NavMesh bounds + `Rusher_1..3` in the far corner (folder `Enemies`). Movement, damage and weapon tests now freeze the AI while they run.
  - Test: `Tools/Tests/test_enemy.py` (results `Saved/Tests/enemy_results.txt`).
- **Tested (PIE):** enemy test 17 passed, 0 failed: sees the player at 16 m in the cone; runs and attacks; telegraph → hit 0.500 s; hit = 40 to the player; 3 Rushers → never more than 2 token holders, the third waits; Freeze stops all; 160 + 20 dmg → 20 health → glory stagger 2.98 s, no attack, back to 37.5 (25 %); no glory kill on a healthy enemy or from 4 m; F at 2.2 m: 0.800 s, 30 dmg blocked, enemy dead (GloryKill), yaw restored; slide kick 15 dmg + 0.6 s stagger, ends after 0.600 s; shock wave 33.8 / 21.2 (expected 33.8 / 21.2), 0.8 s stagger; normal kill → removed after 2 s. Re-run: movement 31/31, damage 11/11, weapons 20/20. Screenshot: glory-staggered Rusher orange next to a normal red one.
- **Not done (later steps):** Rusher slide / jump / flank (needs EQS); glory kill loot ×1.5 + 3 armor shards (step 8 loot) and Chrono +25 % / +3 % (step 7, events are ready); 3 × 3 glory kill animations, 0.15 s camera blend, scream sound, gore (M2 art/audio); full detection / alarm model (GDD §4.9, stealth); ranged tokens unused until a ranged enemy exists.
- **Not in GDD (guesses):** Rusher run speed 650, attack range 180 / hit range 230, recovery 0.8 s, hold distance 450, lose sight 3000, corpse 2 s, armor 2 plates, glory kill stand-off 40 cm, slide kick reach 40 cm, glow strengths.
- **Problems:** `UAbilityTask_WaitDelay` runs on world time, so during Chrono-Reflex (world 0.25×) the 0.8 s glory kill would take 3.2 s real time: fix with Chrono in step 7. `aegis.AI.Freeze` sets the enemy's `CustomTimeDilation` to 0; Chrono will also set it, the two must not overwrite each other (step 7).
- **Next:** M0 step 7: `UGA_ChronoReflex` (global time dilation 0.25 + player and weapon compensation, post-process, sound low-pass). Read GDD §4.5 first.

## 08.12.2026 · Nebil · M0 step 5 (weapons: Wraith, Breacher, inventory)
- **Done:**
  - `UAegisWeaponData` (DA_Weapon_*: pool, damage type, fire mode, RPM, alt fire, damage, pellets, headshot ×, falloff, magazine, reserve, reload, spread, recoil) and `UAegisWeaponRules` (DA_WeaponRules: switch 0.25 s, 5 slots, universal ammo 60/40, slide spread ×0.85, zoom blend speed).
  - `AAegisWeaponBase`: hitscan from the view point, one trace per pellet, spread cone (×0.85 while sliding), head = component tag `Head` or bone name with "head", linear falloff, damage summed per target per shot → `UAegisDamageLibrary::ApplyDamage`, small recoil, reload timer, auto reload on empty, own clock (DeltaSeconds, so Chrono time dilation will apply), semi auto / full auto / toggle, aim zoom. Event `OnShotFired(PelletsHit, Headshots)`. Debug cvar `aegis.Weapon.Debug 1`.
  - `UAegisWeaponInventoryComponent` on the player: slots in pickup order (max 5), shared Kinetic / Energy pools (cap = largest `ReserveMax` of the carried weapons of that pool), new weapon = full magazine + its reserve, 0.25 s switch, out of ammo → `OnDryFire` + switch to the next weapon with ammo, `AddUniversalAmmo` 60/40. Events `OnWeaponEquipped`, `OnDryFire`.
  - Player input: Fire (LMB/RT), AltFire (RMB/LT), Reload (R), WeaponSlot 1–5; FOV = base / AimZoom while aiming.
  - Assets: `DA_Weapon_Wraith` (Kinetic, auto 1100 RPM, 14 dmg, head ×2, 40 / 240, falloff 20→50 m to ×0.5, reload 2.0 s, zoom 1.3), `DA_Weapon_Breacher` (Kinetic, semi 180 RPM, right click full auto 300 RPM, 9 × 12, 8 / 48), `DA_WeaponRules`, `DA_Vitals_TrainingDummy` (1000 HP, no armor).
  - `AAegisTrainingDummy` + `BP_TrainingDummy` (Not in GDD, test target: body + head, GAS damage, resets 1 s after "death"). Firing lane in `L_Test_Movement`: `FiringPoint_Range` (−2800, 2500) and dummies at 10 / 30 / 55 m (folder `Testing`).
  - Console: `aegis.GiveAllWeapons` (GDD §14.6).
  - Test: `Tools/Tests/test_weapons.py` (results `Saved/Tests/weapons_results.txt`).
- **Tested (PIE):** weapons test 20 passed, 0 failed: start Wraith 40 / pool 240; held fire 19 shots in 1 s = 1117 RPM; body hit 14; headshot 28; falloff 35 m = 10.57, 55 m = 7.0; R reload 1.95 s, mag 17 → 40, pool 240 → 217; empty mag auto reload; zoom FOV 90 → 69.2 → 90; GiveAllWeapons → Breacher slot 2; key 2 switch 0.23 s; Breacher hold = 1 shot, 9/9 pellets = one 108 damage event; taps limited to 180 RPM; right click full auto 304 RPM and back; universal ammo + pool cap 240; Wraith and pool empty → 1 dry click → auto switch to Breacher. Movement 31/31 and damage 11/11 re-run after the change.
- **Not tested:** slide spread ×0.85 (random cone, no numeric check yet); gamepad triggers; Energy pool (no Energy weapon until Volt, M1).
- **Not in GDD (guesses in the DA_ assets):** Breacher falloff 10→20 m to ×0.2, max range 40 m, head ×1.5, reload 2.5 s, spread 4°, recoil 1°; Wraith spread 0.5°, recoil 0.05°; ammo pool rule "cap = largest ReserveMax of carried weapons of that pool" is my reading of GDD §4.10.
- **Problems:** no crosshair / ammo HUD yet (HUD only listens: `OnShotFired`, `OnWeaponEquipped`, `OnDryFire` are ready); no weapon mesh, muzzle flash or sound (M2 art).
- **Next:** M0 step 6: gray-box Rusher enemy + StateTree + stagger + `UGA_GloryKill`. Read GDD §5 (enemies, AI) and §4.8 (Glory Kill) first.

## 08.12.2026 · Nebil · M0 step 4 (GAS: vitals, combat attributes, damage)
- **Done:**
  - `AAegisPlayerCharacter` owns a `UAbilitySystemComponent` with `UAegisAttributeSet_Vitals` (Health, MaxHealth, Armor, MaxArmor + meta `IncomingDamage`) and `UAegisAttributeSet_Combat` (ChronoEnergy 0..100 %, DashCharges, StyleScore).
  - GDD §4.4 damage split in `PostGameplayEffectExecute`: armor takes 70 % while there is armor, what the armor cannot take goes to health; 4 plates × 25; no regeneration; death broadcast once.
  - `DA_VitalsTuning` (MaxHealth 100, MaxArmor 100, 4 plates, absorb 0.7). `UAegisDamageEffect` (instant, SetByCaller) + `GE_Damage` asset. `UAegisDamageLibrary::ApplyDamage(Instigator, Target, Amount, DamageType)`.
  - `IAegisCombatant` interface (tuning + `HandleDamageResult`), character events `OnDamaged`, `OnArmorPlateLost`, `OnDied` for the HUD.
  - Dash i-frame now sets `State.Invulnerable.Dash`; any `State.Invulnerable.*` tag blocks damage. DashCharges attribute mirrors the movement component.
  - Native tags in `AegisCore/AegisGameplayTags`. New tags (not in GDD §14.4): `State.Invulnerable.Cheat`, `SetByCaller.Damage`.
  - Console: `aegis.God 0|1` (GDD §14.6).
  - `GameplayCueNotifyPaths=/Game/Aegis` in `DefaultGame.ini` (removes the GAS start-up warning; takes effect next editor start).
  - Test: `Tools/Tests/test_damage.py` (results `Saved/Tests/damage_results.txt`).
- **Tested (PIE):** damage test 11 passed, 0 failed: start 100/100; 20 dmg → armor 86 health 94; damage type kept; 86 → 72 loses a plate (event "3 left"); 110 dmg on 72 armor → armor 0, health −38 (50); no armor → full damage to health; dash i-frame blocks (0.1× slow motion); aegis.God 1 blocks, 0 restores; no regen over 2 s; death at 0, broadcast once, health never negative. Movement test re-run after the change: 31 passed, 0 failed.
- **Not done:** death → restart from checkpoint (checkpoints are M1, GDD §4.15); shock wave / slide kick damage to enemies (needs an enemy, M0 step 6); Bio-Gel and nano shard pickups (M1 loot).
- **Next:** M0 step 5: `AAegisWeaponBase` + `UAegisWeaponData`; Wraith (hitscan, auto) and Breacher (shotgun, semi/full auto). Read GDD §4.10 and §6 first.

## 08.12.2026 · Nebil · M0 step 3 (movement component)
- **Done:**
  - `UAegisCharacterMovementComponent` (GDD §4.2): double jump (480 / 560 with vertical reset), coyote time 0.12 s, jump buffer 0.10 s, crouch 400, slide (enter ≥ 600, +350 push, low friction, gravity along slopes, ends below 350 or on release, slide-jump keeps speed, chained slide-jump +5 % up to 1500), dash (750 cm / 0.18 s in move direction, 2 charges, 1.2 s each, i-frame 0.15 s, air dash stops the fall), hydraulic slam (Ctrl in air, 2500 down), landing shock wave event (600+ cm or slam, radius 400), automatic mantle (ledge ≤ hands 140 + 120 cm, 0.35 s).
  - Camera: slide/crouch drop 40 cm (crouched capsule 40 cm shorter), slide tilt 3°.
  - `DA_MovementTuning` holds every value; fields without a GDD number are marked "Not in GDD" (slide friction 250, chain window 0.4 s, dash exit speed 950, hand height 140, mantle up share 0.6).
  - Events for later VFX/sound/damage: `OnJumped`, `OnSlideStarted/Ended`, `OnDashStarted`, `OnGroundSlamStarted`, `OnMantleStarted`, `OnLandingShockwave`.
  - Debug cvar `aegis.Movement.Debug 1` (logs `[Move]` events, draws mantle target and shock wave sphere). Not in GDD §14.6; added for testing.
  - `Tower_700` added to `L_Test_Movement`.
  - Re-runnable test: `Tools/Tests/test_movement.py` (16 scenarios, results in `Saved/Tests/movement_results.txt`).
- **Tested (PIE, injected input):** 31 passed, 0 failed. Run 950, crouch 400, slide 950 → 1296 at entry and still 1100 after 0.8 s, camera −40 cm and roll 3.00°, slide ends after 3.87 s and turns into crouch, slide-jump 1275 → 1275, chained 1251 → 1313 (×1.050), jumps 480 / 560 / no third, coyote 0.05 s → first jump, 0.25 s → only air jump, buffer fired 0.05 s after the press, dash 753 cm, charges 2 → 1 → 0, back at 1.18 s and 2.38 s, i-frame on in the first 0.13 s and off after 0.17 s (0.1× slow motion), air dash vz 0, slam −2533, shock wave on slam and on 700 cm fall, none on 300 cm, mantle 120 cm ledge in 0.33 s, no mantle on 300 cm from the ground, mantle 300 cm after a jump.
- **Not tested / not done:** real keyboard/mouse feel by hand; shock wave damage + stagger and slide kick (need GAS step 4 and an enemy step 6); i-frame is only a flag until GAS (`State.Invulnerable.Dash`); feedback VFX/sound (thruster flash, sparks, "tısss", camera shake, weapon lowering on mantle) waits for real assets; dash into a 30 cm step stops instead of stepping up.
- **Next:** M0 step 4 GAS: `UAegisAttributeSet_Vitals` (Health, MaxHealth, Armor, MaxArmor), `UAegisAttributeSet_Combat` (ChronoEnergy, DashCharges, StyleScore), damage GameplayEffect (armor 70 % / health 30 %, GDD §4.4).

## 08.12.2026 · Nebil · M0 step 2 (player character, camera, helmet frame)
- **Done:**
  - C++: `AAegisGameMode` (abstract), `AAegisPlayerController` (adds `IMC_Default`), `AAegisPlayerCharacter` (first-person camera, Move / Look / Jump), `UAegisMovementTuning` data asset (RunSpeed, GroundAcceleration, AirControl, FirstJumpZVelocity), `AAegisHUD` (adds the helmet frame at 15 % opacity, GDD §4.3).
  - Assets: `BP_AegisGameMode`, `BP_AegisPlayerController`, `BP_AegisPlayer`, `BP_AegisHUD`, `DA_MovementTuning` (GDD §4.2 values), `WBP_HelmetFrame` + `M_HelmetFrame` (graphite oval vignette, placeholder until M2 art).
  - `L_Test_Movement` gray box (floor 60x60 m, 30 cm step, 120 cm ledge, 300 cm block, 16° ramp to a 2 m platform) set as editor startup map, game default map and global game mode.
  - `AndroidFileServer` plugin disabled so the editor stops writing a `SecurityToken` into `DefaultEngine.ini`.
- **Tested (PIE, input injected with `InputService.inject_action`):**
  - Classes at runtime: BP_AegisGameMode_C / BP_AegisPlayerController_C / BP_AegisPlayer_C / BP_AegisHUD_C.
  - Tuning applied: MaxWalkSpeed 950, MaxAcceleration 6000, AirControl 0.65, JumpZ 480 (log line `Movement tuning applied`).
  - Move forward 90 frames: max horizontal speed 950.0 cm/s. Look X for 30 frames: yaw 0 → 75 and the walk followed the new direction.
  - Jump: rose 117.5 cm (theory 480²/2g = 117.6 cm), landed back at the start height.
  - Look Y = -1 (what mouse-up gives after Negate Y): pitch 0 → +50 (looks up).
  - `WBP_HelmetFrame` in viewport at opacity 0.15; screenshot at 1.0 shows the vignette draws (`Saved/VibeUE/Captures/capture-game-20261208-231538.png`).
- **Not tested:** real mouse / keyboard / gamepad by hand (only injected action values); the player spawned at (0,0) instead of the PlayerStart at (-1500,0) (likely PIE "play from camera"; check in a standalone run).
- **Next:** M0 step 3 `UAegisCharacterMovementComponent`: double jump, coyote time, jump buffer, slide (+ slide-jump chain), dash (2 charges + i-frame), ground slam, landing shock wave, mantle; all values in `DA_MovementTuning`.

## 08.12.2026 · Nebil · M0 step 1 (Enhanced Input)
- **Done:** 14 Input Actions from GDD §4.1 and `IMC_Default` (33 mappings) in `Content/Aegis/Core/Input`. Modifiers: WASD swizzle/negate, Look negate Y, DeadZone on sticks and triggers, `IA_WeaponSlot` is Axis1D with Scalar 1–5 on keys 1–5.
- **Tested:** assets re-read from disk: every action and key mapping present, slot 3 scalar = 3. Not tested in PIE yet (no character).
- **Next:** M0 step 2 `AAegisPlayerCharacter` + first-person camera + helmet frame overlay (15 %).
- **Problems / open:** GDD §4.1 maps gamepad Y to both `IA_Interact` (hold) and `IA_WeaponWheel` (hold) → only Interact mapped, wheel has no gamepad key yet. `IA_WeaponSlot` gamepad (D-pad + wheel) not mapped (GDD does not say which D-pad buttons). `IMC_Cinematic` and `IMC_Menu` not made yet. The editor adds an Android File Server `SecurityToken` to `DefaultEngine.ini`; do not commit it.

## 08.12.2026 · Nebil · M0 step 1 (project skeleton)
- **Done:** UE 5.8 C++ project with the five GDD §14.2 modules (AegisCore primary, AegisGameplay, AegisAI, AegisUI, AegisEditor), plugins GameplayAbilities / StateTree / GameplayStateTree / CommonUI / VibeUE, GDD §14.4 gameplay tags in `Config/DefaultGameplayTags.ini`, `Content/Aegis/` folders from §14.5, GDD in `docs/GDD.md`.
- **Next:** M0 step 1 rest: Enhanced Input actions from GDD §4.1 (`IA_*`, `IMC_Default` in `Content/Aegis/Core/Input`), then step 2 `AAegisPlayerCharacter`.
- **Problems:** none yet.
