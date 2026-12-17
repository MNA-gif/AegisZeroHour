# M1 plan (approved by Nebil 09.12.2026, order changed: HUD second)

> **Status on 17.12.2026:** every step below is done. This file is kept as the record of how M1 was planned.

GDD §15 M1 "Core systems": 3 enemy roles + attack tokens + AI Director, loot algorithm, detection / stealth,
workbench and economy, save / checkpoint, HUD. Done when: in a gray box chapter the Shadow and Storm routes can be
played end to end.

Already done in M0 (no work left for M1):
- Attack tokens (melee).
- AI Director (`AAegisArenaDirector`).
- Loot algorithm (`UAegisLootSubsystem`).

Order below: each step is one PIE-tested change, like the M0 list. Sizes: S < half a day, M ≈ 1 day, L > 1 day.

| # | Step | GDD | Size | Main pieces |
|---|---|---|---|---|
| 1 | Role tags + points for all roles **done 09.12.2026** | §5.1, §5.2 | S | `Enemy.Role.Support/GlassCannon/Elite` tags; `DA_Arena_*` RolePoints 3 / 3 / 8; arena test with mixed waves |
| 12 → 2 | HUD (moved up) **done 09.12.2026** | §4.3, §12 | L | helmet HUD: health / armor, ammo, Chrono bar, dash charges, detection arrows, pickup messages, Overdrive red tint (HUD only listens to events); the Canvas crosshair and ammo counter move into it |
| 2 | Support enemy **done 09.12.2026** | §5.1 | M | `BP_Enemy_Support`, `ST_Support`: stays back, energy bond to ≤ 4 allies within 1500 cm (+30 % damage resistance, +25 % fire rate, glow), flees when the player comes close; first ranged attack + ranged tokens |
| 3 | Glass Cannon enemy **done 09.12.2026** | §5.1, §5.2 | M | `BP_Enemy_GlassCannon`: high ground / back line, 1.2 s red laser + rising sound telegraph, 70 damage shot; off-screen rule (x0.5 damage + sound warning before the first shot) |
| 4 | Elite variant **done 09.12.2026** | §5.1 | S | role data x2.5 health + one new ability; max 3 per chapter |
| 5 | Detection component **done 09.12.2026** | §4.9 | L | `UAegisDetectionComponent`: meter fed by distance, light level, stance, noise events; white → yellow → red arc over the enemy; `aegis.AI.ShowDetection` shows the meter too |
| 6 | Alarm states **done 09.12.2026** | §4.9 | M | Hidden / Suspicious / Search / Combat with the GDD timers (15 s, 60 s, 45 s); Combat starts the zone's Storm arena through `AAegisArenaDirector` |
| 7 | Stealth takedown + fuse boxes **done 09.12.2026** | §4.9 | M | `UGA_StealthTakedown` (behind, ≤ 150 cm, not in Combat, F, 1.2 s; witnesses become Suspicious; loot already handles the kill type); fuse box (E hold 1.5 s, sight range −50 %) |
| 8 | Economy subsystem **done 09.12.2026** | §4.12 | M | `UAegisEconomySubsystem`: Nano-Alloy / Bio-Polymer units, 3 fragments = 1 unit, stashes, `aegis.Economy.Report`; moves the counters off the player |
| 9 | Workbench **done** (`AAegisWorkbench`, suites `upgrade`, `mods`) | §4.11, §4.12 | L | workbench actor + mod data (`DA_Mod_*`, 5 weapons × 3 mods, armor mods), buy flow, Bio-Gel Efficiency mod (loot +40 %) |
| 10 | Save / checkpoints **done** (`UAegisSaveSubsystem`, `AAegisCheckpoint`; respawn at the chapter start fixed 17.12) | §4.15 | M | `USaveGame` (3 slots + auto), checkpoint actor, arena start / end checkpoints (`ResetArena` on death), `aegis.Checkpoint.Next/Prev` |
| 11 | Difficulty **done** (`UAegisDifficultySubsystem`, `DA_Difficulty_*`) | §4.15 | S | `DA_Difficulty_*` (damage taken x1.0 / x1.5 / x2.0, enemy health, reaction time, Valkyrie loot need 25 %) |
| 13 | Gray box chapter **built in the real level `L_Ch1_RustyRain` 10.12.2026 (all 6 zones; played end to end by the `ch1play` bot since 14.12)** | §15 M1 | L | `L_Test_Chapter`: one zone with a Shadow route (patrols, stash, fuse box) and a Storm route (arena), both played end to end |

## Decisions (Nebil, 09.12.2026)
1. Order: HUD moves up to step 2; the rest keeps the order above.
2. Ranged attacks (Support, Glass Cannon) are hitscan with a visible tracer (Lyra tracer FX), not projectiles.
3. Light level for detection comes from designer-placed light volumes (dark / lit areas), not light probes.
4. Support and Glass Cannon get new Paragon character models (Nebil adds the packs from Fab; licence notes in `ThirdPartyLicenses/`).

## Questions for Nebil (answered, kept for history)
1. Is this order OK? Option: do the HUD (12) earlier, so the hand tests are easier to read.
2. **Ranged attack:** hitscan with a visible tracer, or real projectiles? Projectiles need the "player-owned projectiles keep real time in Chrono" fix from step 7.
3. **Light level for detection:** trigger volumes per area (simple, designer-controlled), or a light probe sample (automatic, more expensive)? The GDD allows both; the suggestion is volumes.
4. **Sounds / art:** Support beam, laser and alarm sounds need downloads (CC0). The name, source, licence and size of each will be asked before downloading.
