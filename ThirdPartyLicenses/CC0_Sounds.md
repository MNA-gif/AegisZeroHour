# Sounds made from real recordings

All files in `Content/Aegis/Audio` (SFX, UI, Footsteps, Music, Ambience; 54 sounds) are built by `Tools/Content/make_real_sfx.py`
from the recordings below (layers per sound: see the `SFX` and `LONG` tables there). Downloaded 16.12.2026.

## CC0 1.0 (public domain), from OpenGameArt

| Used for | Pack | Author | Page |
|---|---|---|---|
| MUS_MainMenu | Dark Sci-Fi Audio Pack ("title") | SRG774 | https://opengameart.org/content/dark-sci-fi-audio-pack |
| MUS_Ch1_Explore | Claimed by the Void (loop) | Vitalezzz | https://opengameart.org/content/claimed-by-the-void |
| MUS_Ch1_Combat | Open Warfare | Ruskerdax | https://opengameart.org/content/open-warfare |
| AMB_Rain_Loop | Rain (loopable) | Ylmir | https://opengameart.org/content/rain-loopable |
| SFX_Chrono_Heartbeat | Heartbeat sounds | bart | https://opengameart.org/content/heartbeat-sounds |
| Break_*, Chain_*, Glory_*, Land, Slam | 100 CC0 metal and wood SFX; 75 CC0 breaking / falling / hit SFX; 100 CC0 SFX; 100 CC0 SFX #2 | rubberduck | https://opengameart.org/content/100-cc0-metal-and-wood-sfx , https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx , https://opengameart.org/content/100-cc0-sfx , https://opengameart.org/content/100-cc0-sfx-2 |
| MUS_Ch4_Ascension (the ride above the clouds) | Fantasy Choir: 3 orchestral pieces ("Fantasy Choir 1"), downloaded 23.12.2026 | Snabisch | https://opengameart.org/content/fantasy-choir-3-orchestral-pieces |
| SFX_Garden_Birds_Loop | Ambient Bird Sounds, downloaded 23.12.2026 | isaiah658 | https://opengameart.org/content/ambient-bird-sounds |
| SFX_Fountain_Loop | Park Ambiences (river), downloaded 23.12.2026; 100 CC0 SFX #2 (loop_water_02) | thimras; rubberduck | https://opengameart.org/content/park-ambiences , https://opengameart.org/content/100-cc0-sfx-2 |
| SFX_Step_* | 100 CC0 metal and wood SFX; 75 CC0 breaking / falling / hit SFX; 100 CC0 SFX; 100 CC0 SFX #2; 40 CC0 water / splash / slime SFX | rubberduck | (above), https://opengameart.org/content/40-cc0-water-splash-slime-sfx |
| GlassCannon_* | 50 CC0 Sci-Fi SFX; 60 CC0 Sci-Fi SFX; 25 CC0 bang / firework SFX | rubberduck | https://opengameart.org/content/50-cc0-sci-fi-sfx , https://opengameart.org/content/60-cc0-sci-fi-sfx , https://opengameart.org/content/25-cc0-bang-firework-sfx |
| Glory_Rip, Glory_HeadPop | 8 wet squish, slurp impacts | independent.nu | https://opengameart.org/content/8-wet-squish-slurp-impacts |
| Break_Wood | 35 wooden cracks / hits / destructions | independent.nu | https://opengameart.org/content/35-wooden-crackshitsdestructions |
| Glory_* (bone crunch layer, 20.12.2026) | 2 wooden squish splatter sequences (crack11, crack12) | qubodup | https://opengameart.org/content/2-wooden-squish-splatter-sequences |
| Glory_BladeOut, Glory_Stab | 20 Sword Sound Effects | StarNinjas | https://opengameart.org/content/20-sword-sound-effects-attacks-and-clashes |
| Chain_Hit, Break_Concrete, Glory_* | Impact | qubodup | https://opengameart.org/content/impact |

## Epic Games Lyra Starter Game (Unreal content licence, see Lyra.md)

SFX_UI_*, MUS_Stinger_ChapterComplete, SFX_OffScreenWarning, SFX_Chrono_Enter / Exit, and layers (explosion, melee, whoosh, landing)
in SFX_Slam, Chain_*, Glory_*, GlassCannon_*, Break_Concrete and Land_Metal. Use only inside Unreal Engine projects; keep the repo private.

## Explosion sounds (CC0 1.0, OpenGameArt), downloaded 20.12.2026, imported as is

| Asset (`Content/Aegis/Audio/SFX/Explosion/`) | File | Pack | Author | Page |
|---|---|---|---|---|
| SFX_Explosion_Big (used: `DA_TelegraphFX.BlastSound`) | Chunky Explosion.mp3 | Chunky Explosion | Joth | https://opengameart.org/content/chunky-explosion |
| SFX_Explosion_01 .. 04 | explosion1.ogg, explosion2.ogg, explosion3.ogg, explosions4.ogg | Explosions | EZduzziteh | https://opengameart.org/content/explosions-4 |

## Gore sounds (CC0 1.0, OpenGameArt), downloaded 22.12.2026

Mixed by `Tools/Content/make_gore_mixes.py` into `Tools/Content/Audio/Gore` (39 WAVs), imported by `setup_gore_sounds.py` as
`Content/Aegis/Audio/SFX/Gore/SFX_Gore_*` (BoneCrack, LimbTear, HeadPop, BloodSpurt, BloodSplat, FleshHit, Grab, Slice). LimbTear, HeadPop and
Slice also carry the older SFX_Glory_Rip / HeadPop / Stab mixes as a quiet layer (those contain Lyra sounds, see below: Unreal projects only).

| Pack (file) | Author | Page |
|---|---|---|
| Fleshy Bone Break/Snap SFX (wet_breaks.zip) | Zane Little Music | https://opengameart.org/content/fleshy-bone-breaksnap-sfx |
| Deep Bone Crack/Break SFX (deep_breaks.zip) | Zane Little Music | https://opengameart.org/content/deep-bone-crackbreak-sfx |
| Ripping Into Meat (rippingintomeat.mp3) | Eldritch Grim | https://opengameart.org/content/ripping-into-meat |
| 8 wet squish, slurp impacts | independent.nu, uploaded by qubodup | https://opengameart.org/content/8-wet-squish-slurp-impacts |
| 2 wooden squish splatter sequences | independent.nu, uploaded by qubodup | https://opengameart.org/content/2-wooden-squish-splatter-sequences |
| Squish Sounds Effects (8 files) | EZduzziteh | https://opengameart.org/content/squish-sounds-effects |

## Helicopter sounds (CC0 1.0, OpenGameArt), downloaded 20.12.2026

Built by `Tools/Content/make_heli_loop.py` (the MP3/OGG were decoded by importing them into Unreal and exporting WAV).

| Asset | Source file | Pack | Author | Page |
|---|---|---|---|---|
| SFX_Helicopter_Rotor_Loop (used: `DA_HelipadScene_Ch1.RotorSound`) | helicopter.mp3, clip 0.2-3.6 s, end crossfaded into the start | Helicopter Sounds | aquinn | https://opengameart.org/content/helicopter-sounds |
| SFX_Helicopter_FlyBy (not used yet) | heli.ogg, faded at both ends | Helicopter SFX | WuxiaScrub | https://opengameart.org/content/helicopter-sfx |

## Stash opening sound (CC0 1.0, OpenGameArt), 22.12.2026

Built by `Tools/Content/make_stash_sfx.py` from packs that were already downloaded (no new download).

| Asset | Source file | Pack | Author | Page |
|---|---|---|---|---|
| SFX_Stash_Open (used: `DA_EconomyTuning.StashOpenSound`) | sfx100v2_lock_open_01.ogg | 100 CC0 SFX #2 | rubberduck | https://opengameart.org/content/100-cc0-sfx-2 |
| | fw_02.ogg | 25 CC0 bang / firework SFX | rubberduck | https://opengameart.org/content/25-cc0-bang-firework-sfx |
| | noise_02.ogg | 100 CC0 SFX | rubberduck | https://opengameart.org/content/100-cc0-sfx |

## Pistol reload and plasma blade (CC0 1.0, OpenGameArt), downloaded 22.12.2026

Mixed by `Tools/Content/make_sidearm_sfx.py` into `Tools/Content/Audio/Sidearms/SFX_Pistol_*` and `SFX_Blade_*`, imported by `setup_sidearms.py` as
`Content/Aegis/Audio/Sidearms/*`. The sounds of the blade are synthesised by the same script.

| Pack | Author | Page |
|---|---|---|
| Gun Reload Sound Effects | bmaczero | https://opengameart.org/content/gun-reload-sound-effects |
| Gun reload sounds | Joaken | https://opengameart.org/content/gun-reload-sounds |
| 2 Gun Reloads | starninjas | https://opengameart.org/content/2-gun-reloads |
| equipment clicks III | Jahalo dev | https://opengameart.org/content/equipment-clicks-iii |

## Footsteps (CC0 1.0, OpenGameArt), downloaded 22.12.2026

Mixed by `Tools/Content/make_footsteps.py` into `Tools/Content/Audio/Footsteps/SFX_Foot_*` (72 WAVs), imported by `setup_footsteps.py` as
`Content/Aegis/Audio/Footsteps/SFX_Foot_*`. The weight layer, the landings and the suit foley also contain Lyra sounds (`Lyra.md`: Unreal projects only).

| Pack | Author | Page |
|---|---|---|
| Fantozzi's Footsteps (Grass/Sand & Stone) | Fantozzi, uploaded by Raassh | https://opengameart.org/content/fantozzis-footsteps-grasssand-stone |
| Metal footsteps on concrete | Thimras | https://opengameart.org/content/metal-footsteps-on-concrete |
| 9 Wet Snow Steps | qubodup | https://opengameart.org/content/9-wet-snow-steps |
| 42 Snow And Gravel Footsteps | Corsica_S, uploaded by qubodup | https://opengameart.org/content/42-snow-and-gravel-footsteps |

`SFX_Jet_Glide_Loop` (jet glide) is mixed by the same script from our own `SFX_Wind_Blizzard` and `SFX_Steam_Hiss` (`Generated_SFX.md`) and filtered noise.

## KOLOS, the boss of Chapter 3 (CC0 1.0, OpenGameArt), downloaded 23.12.2026

Layered, pitched down and filtered by `Tools/Content/make_kolos_sfx.py` into `Tools/Content/Audio/Kolos/SFX_Kolos_*` (17 WAVs), imported by `setup_kolos.py` as
`Content/Aegis/Audio/SFX/Ch3/Kolos/*`. His two pieces of music (`MUS_Kolos_*`) come from the user.

| Pack | Author | Page |
|---|---|---|
| Steam release sounds | bart | https://opengameart.org/content/steam-release-sounds |
| Steamboat engine sound | Spring Spring | https://opengameart.org/content/steamboat-engine-sound |
| 30 CC0 SFX loops | rubberduck | https://opengameart.org/content/30-cc0-sfx-loops |
| 100 CC0 metal and wood SFX | rubberduck | https://opengameart.org/content/100-cc0-metal-and-wood-sfx |
| 75 CC0 breaking / falling / hit SFX | rubberduck | https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx |
| 100 CC0 SFX | rubberduck | https://opengameart.org/content/100-cc0-sfx |
| 100 CC0 SFX #2 | rubberduck | https://opengameart.org/content/100-cc0-sfx-2 |
| 25 CC0 bang / firework SFX | rubberduck | https://opengameart.org/content/25-cc0-bang-firework-sfx |
| 50 CC0 sci-fi SFX | rubberduck | https://opengameart.org/content/50-cc0-sci-fi-sfx |
| Cave in | StarNinjas | https://opengameart.org/content/cave-in |
| Moving boulder | TheMightyGlider | https://opengameart.org/content/moving-boulder |
| Earthquake and open sesame | mieki256 | https://opengameart.org/content/earthquake-and-open-sesame |
| Engine/mechanic working sound | jwiese (CC-BY 3.0 or CC0; used under CC0) | https://opengameart.org/content/enginemechanic-working-sound |
| Swishes sound pack | artisticdude | https://opengameart.org/content/swishes-sound-pack |
| Chunky explosion | Joth | https://opengameart.org/content/chunky-explosion |

The bosses of Chapters 1, 2 and 4 (`make_boss_sfx.py`) and SERAPHIM (`make_seraphim_sfx.py`, `Tools/Content/Audio/Seraphim/SFX_Seraph_*`) are mixed from the same packs.

## Opening sequence and main menu (CC0 1.0, OpenGameArt), downloaded 23.12.2026

Mixed by `Tools/Content/make_intro_mix.py` into `Tools/Content/Audio/UI/SFX_Intro_Opening.wav`, `SFX_Menu_LampFail.wav` and `SFX_Menu_Thunder.wav`
(imported by `Tools/Env/setup_intro.py`). Only recordings: rain, thunder, a heart, a clock, steel. The steel, bangs and doors come from the rubberduck packs above.

| Recording | Author | Page |
|---|---|---|
| Rain + Long Thunder | WuxiaScrub | https://opengameart.org/content/rain-long-thunder |
| AMB Rain Loop 1 | Kresiek The Furry | https://opengameart.org/content/amb-rain-loop-1 |
| Rain in the Gutter Loop | Ogrebane | https://opengameart.org/content/rain-gutter-loop |
| Storm Arwen 2022 | Tsorthan Grove | https://opengameart.org/content/storm-arwen-2022 |
| Heartbeat (single sound) | Independent.nu, submitted by qubodup | https://opengameart.org/content/heartbeat-single-sound |
| Ticking clock | bart | https://opengameart.org/content/ticking-clock |

## Bullet impacts and weapon blasts, 23.12.2026

`Tools/Content/make_impact_sfx.py` mixes `Tools/Content/Audio/Impacts/*` only from the rubberduck packs listed above (100 CC0 SFX, 100 CC0 SFX #2, 100 CC0 metal and wood SFX, 75 CC0 breaking / falling / hit SFX, 25 CC0 bang / firework SFX, 50 CC0 sci-fi SFX). No new download.

## Music brought by Karahan, 23.12.2026

`MUS_Heatwave_Front` (Heatwave_Front.mp3), `MUS_Kolos_Awakening` (Colossal War Horn.mp3) and `MUS_Kolos_Battle` (BOSS3SONG.mp3) are files of the team. The war horn was made by
Karahan with a music generator from an own prompt. Generator and licence terms of the three files: not recorded yet, Karahan has to add them.
