# Chapter 4 "Neon Abattoir" (last chapter)

Nebil, 22-23.12.2026. The game ends here: Chapter 5 of the GDD (§7.5) is folded into this level because there is no time for a
fifth one. `docs/GDD.md` was left as it is on purpose; where the two differ, this page is what is in the game.

Map: `/Game/Aegis/Levels/L_Ch4_NeonAbattoir/L_Ch4_NeonAbattoir`. The player walks along +X the whole way.

## Way through

| Part | X (m) | What happens |
|---|---|---|
| Z1 dock and deck | -84 to 17 | start at the boat, stairs up, arena `Deck` (2 waves) |
| Z2 laboratory | 17 to 124 | reception, glass bridges (arena `Bridges`, 3 waves), plant (arena `Plant`, 4 waves, doors closed) |
| Z3 theatre | 124 to 180 | the empty chair and the record, then Kastor and Polluks drop in; the ARC-9 is the prize |
| Z4 lift and garden | 180 to 224 | the lift rides 120 m up through the clouds, quiet garden, workbench |
| Z5 gallery | 224 to 322 | arena `Gallery`, Vural's betrayal, Emre dies, Overdrive, Vural (3 phases) |
| Z6 throne room | 330 to 394 | Sterling in Seraphim-01 (2 phases), the ending, credits |

Everything after the lift is at z = 12000 cm, the throne room at 12900.

## What changed against the GDD

- The Helios tower is the top of the platform. No tower lobby, no outer dome, no four-storey assembly line.
- The twins do not revive each other. Sterling has no flying phase between platforms.
- The gallery is one floor below the throne room and nobody says Emre's name there: Vural says "caylak" and "o cocuk". That keeps
  clue L14. All seven clues L9 to L15 are in.
- L13: Sterling's last word "Sen..." is only a subtitle. The missing voice is intended, do not record it.

## How it is built

Run in the editor, PIE stopped. Every step can be run again; it replaces only what it made.

| Step | Script |
|---|---|
| own models and materials | `Tools/Content/build_ocean.py` |
| level parts: low half, high half, world, fights, cutscenes | `Tools/Env/build_ch4_low.py`, `build_ch4_high.py`, `build_ch4_world.py`, `build_ch4_play.py`, `build_ch4_scenes.py` |
| boss numbers, names, phases | `Tools/Content/setup_ch4_data.py` |
| sounds, music, cutscene poses | `setup_ch4_audio.py`, `setup_ch4_anims.py` |
| rain map, air, map edges | `Tools/Env/bake_rain_height.py`, `Tools/Content/setup_air_ch4.py`, `Tools/Env/place_map_edges.py` |

- After `play` always run `scenes`: `play` replaces the bosses the scenes point at.
- Never run `world` while the navigation is still building (the editor crashed).
- A cutscene is an `AAegisStoryScene` in the level: shots, figures and lines are data on the actor, there is no Level Sequence.

## Tests

`Tools/Tests/run_suites.py`: `ch4play` plays the whole chapter, `ch4end` from the twins to the credits, `edges4` checks the map edges.
