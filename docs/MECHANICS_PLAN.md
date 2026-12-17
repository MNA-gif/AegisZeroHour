# Mechanics plan (12.12.2026)

> **Status on 17.12.2026:** Phase A and Phase B are in the game, and each package has its own PIE suite (`feel`, `armor`, `glory`, `upgrade`, `mods`, `arsenal`, `bosses`, `emre`...). The full regression of 37 suites passed on 17.12. This file is kept as the plan we worked from.

Scope (Nebil, 12.12.2026): all gameplay mechanics of the GDD, full quality, Ultrakill / Doom Eternal / Trepang2 feel.
Not in scope: art direction, environment, level design. Order below = order of work. Every step: C++ + data asset,
build, PIE test (`Tools/Tests/test_*.py`), PROGRESS entry, commit `[Nebil] area: what changed`.

Audit of what already exists (see PROGRESS): movement (slide, double jump, dash, slam, mantle, coyote, buffer), Glory Kill at 20 %
(logic only), Chrono-Reflex, loot, detection / alarm, takedown, HUD, economy counters, Wraith + Breacher, Rusher / Support /
Glass Cannon / Elite chain, arena director, dismemberment. Missing: game feel (hit feedback, FOV / camera effects, VFX),
ragdolls, armor shedding, tank enemy, workbench + mods, 3 weapons, style, difficulty, save, Overdrive polish, Emre, bosses.

## Phase A: what Nebil asked for first

| # | Package | GDD | What |
|---|---|---|---|
| A1 | Hit feel + ragdoll | §4.3, §4.8 | Hit marker (normal / head / kill / armor), hit-stop on kills, per-weapon camera shake + FOV punch, enemy hit flash + physical hit reaction (partial ragdoll blend on the hit bone), death ragdoll with impulse from the killing shot (shotgun launches), corpse fade, blood / hydraulic fluid decal + burst. All values in `UAegisFeelTuning` |
| A2 | Armor shedding + Tank | §5.1 (Elite / heavy), new | `FAegisArmorPlate` data on enemies: plates take damage, break off as physical shards, the plate spot turns into a glowing yellow weak point; one weak-point hit kills. New heavy "Tank" enemy (no stagger, big health, 5 plates). Optional armor shard pickups (tunable) |
| A3 | Dash / slide / double jump feel | §4.2 | Dash: FOV punch, speed lines (post process), chromatic pulse, camera roll, thruster flash + light, wind sound hook, ghost trail, HUD charge pips. Slide: sparks, camera dip, wind, speed lines. Double jump: thruster blue burst. Slam: shock ring + dust + camera shake |
| A4 | Glory Kill polish | §4.8 | 3 directions x 3 variants (front / back / air), camera lunge + blend (0.15 s), hit-stop, gore burst, rewards x1.5 + 3 shards, Chrono +25 %, no repeat |
| A5 | Workbench + mods | §4.11, §4.12, §6.2 | `UAegisWeaponModData`, `UAegisArmorModData`, workbench actor + screen, buy flow (economy exists), mod effects in weapons / movement / Chrono |
| A6 | Missing weapons | §6 | Kodiak (+ shock grenade), Vektor (gravity wave, hold, hook), ARC-9 (chain arc, singularity) with their mods, 5-slot inventory, quick swap, weapon wheel |

## Phase B: rest of the GDD mechanics

| # | Package | GDD |
|---|---|---|
| B1 | Style system + chapter report | §4.14 |
| B2 | Difficulty assets + telegraph scaling + loot thresholds | §4.15 |
| B3 | Save / checkpoints (3 slots + auto) | §4.15 |
| B4 | Overdrive full (trigger, HUD, rules) + Valkyrie voice lines (subtitle events) | §4.6, §4.3 |
| B5 | Emre companion AI | §4.13 |
| B6 | Enemy variants per chapter (Ch2-5 roles) + elites | §5.3 |
| B7 | Boss mechanics (phases, scripted finishes) | §8, §7 |
| B8 | Accessibility settings (camera shake, chromatic, flicker, game speed, violence) | §13 |
| B9 | Debug console commands (rest of §14.6) | §14.6 |

## Rules for every package
- No numbers in code: `DA_*` data assets (GDD §14.1); "Not in GDD" values marked in the header comment.
- Every C++ file starts with `// GDD §x.y Name`.
- Chrono-safe: anything timed uses the actor's own clock or real time where the player must stay at normal speed.
- Test in PIE; add a test script; keep the old suites green.
