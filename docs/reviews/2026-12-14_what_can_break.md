# What can break the game · review 14.12.2026 (Nebil + Claude)

Built from the full 33-suite run (33/33 green after the fixes below) and hand probes in PIE on `L_Ch1_RustyRain`
and `L_Test_Movement`. Ordered by risk (how likely x how bad). "Fixed" items are already done in this session.

| # | Risk | Status |
|---|------|--------|
| 1 | Death before the first checkpoint = soft lock | open |
| 2 | Walking off the edge of the sea bed = endless fall | open |
| 3 | Fresh clone without Lyra `Content/Audio` = every gun silent | fixed (files restored, README) |
| 4 | No death screen at all | open |
| 5 | Boss attacks and the enemy melee run at the same time | open (only the animation clash is fixed) |
| 6 | Missing third-party assets fail silently | open |
| 7 | Tests that aim at fixed heights break when a model changes | fixed for `feel` |

## 1 · Death before the first checkpoint = soft lock (high)
- **How to reproduce:** open `L_Ch1_RustyRain`, play, die before `Ch1_Checkpoint_01` (x -10400). The player start is at x -17600.
  (Python: `AegisDamageLibrary.apply_damage(pawn, pawn, 10000, ...)`.)
- **What happens:** the player is dead (hp 0) and nothing else happens. `UAegisSaveSubsystem::HandlePlayerDied` only respawns
  `if HasCheckpoint()`, and there is no death screen or restart button. Checked: after 7 s, still dead, same pawn.
- **Fix idea:** activate a chapter-start checkpoint at the player start (a `BP_Checkpoint` with `bChapterStart` there, or
  `ActivateCheckpoint` from the chapter's BeginPlay). The fallback with no checkpoint is a chapter restart (`OpenLevel` of the current map).

## 2 · Walking off the edge of the sea bed = endless fall (high)
- **How to reproduce:** in Ch1, jump off the pier into the sea, walk out to sea (the sea bed `W0_World_SeaBed_097` ends at
  x 27000 / y +-4500-5000), and keep walking.
- **What happens:** the player falls at 4000 cm/s for ever. World KillZ is the default -1048575 (about 260 s of falling), there is
  no kill volume and no blocking wall, and there is no `FellOutOfWorld` handling (UE would destroy the pawn without a death event).
- **Fix idea:** set the world KillZ to about -2000, and override `FellOutOfWorld` on the player so that it counts as a death
  (lethal damage, so #1's respawn takes over). Add blocking volumes along the sea-bed edge.

## 3 · Fresh clone without Lyra `Content/Audio` = every gun silent (high, fixed)
- **Found by:** the `upgrade` suite ("Every shot plays a fire sound": the shot was fired, but 0 sounds played). All 5 `DA_Weapon_*` had
  null `FireSounds`: the 83 Lyra sound packages under `/Game/Audio/Sounds` and 37 sound classes, submixes and modulation assets were missing
  from disk. `.gitignore` excludes `Content/Audio/` (Epic content), and the README only told members to copy `Weapons/` and `Effects/`.
- **Fixed:** copied back from the local Lyra Starter Game project (same paths). The README now lists `Content/Audio/` too.
  Also restored: `NS_CharacterDash`, `NS_JumpPad`, `SM_Pistol` (+ textures and materials) and the Dash materials.
- **Still true:** Emrecan and Karahan must copy `Content/Audio/` from Lyra as well, or their builds are silent.

## 4 · No death screen at all (medium)
- **How to reproduce:** die anywhere. After a checkpoint the auto respawn comes after 3 s (`AutoRespawnDelay`) with no UI, so
  the player sees a frozen first-person view with the gun still up.
- **Fix idea:** a short "YOU DIED" overlay plus a Restart Checkpoint button (also the way out of #1).

## 5 · Boss attacks and the enemy melee run at the same time (medium)
- **Found by:** sampling Malik's montages in PIE. The boss component starts an attack (shotgun burst), and the enemy base AI starts its
  own telegraph and strike in the same frame. Gameplay: both can hit. Visual: the melee montage used to cut off the boss montage.
- **Fixed (visual only):** `UAegisBossComponent::IsAttackAnimating()`; the enemy telegraph and strike montages wait while a boss attack
  with its own body language is running.
- **Fix idea (gameplay):** the enemy melee should not start while `BossComp->IsAttackAnimating()`.

## 6 · Missing third-party assets fail silently (medium)
- Null references to Lyra or Paragon assets only show as "no sound" or "no effect". Also missing (pre-existing, harmless): Paragon preview
  meshes `Kurohane`, `SKM_Manny`/`SKM_Quinn` (referenced by the Kallari physics asset and `NS_JumpPad` previews) and
  `SM_Tacticia_ArmHolo`.
- **Fix idea:** an editor startup check that lists null `FireSounds` / `FireTailSounds` / effects in the weapon and enemy DAs, with a
  "copy Content/Audio from Lyra" hint.

## 7 · Tests that aim at fixed heights (low, fixed)
- `feel` aimed level from the eye at a Rusher; the hunched Tripo Rusher is shorter, so the shot went over the head (8 FAIL).
  The test now aims at `spine_03`. `variants` failed once from timing (19/19 on re-run).

## Not tested
- Packaged build; Chapter 2+ maps; Malik's defeat cinematic; save/load across chapters; co-op/companion death edge cases.
