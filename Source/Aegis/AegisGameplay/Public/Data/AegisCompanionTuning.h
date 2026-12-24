// GDD §4.13 / §18.1 Emre companion AI [AYAR] · DA_CompanionTuning.
// §18.1 (21.12.2026) numbers: hit chance 75 % at 5 m / 35 % at 25 m, 9 damage a shot, bursts of 3-6, 30-round magazine,
// 2.2 s reload; supply under 35 % health (45 s) / 20 % ammo (30 s), lock 0.25 s turn, 0.5 s flight, +60 health or half
// an ammo pool, 0.5 s extra no-damage; revive every 300 s, bleed-out 25 s, EMP 1200 cm, 5 s stun, 600-1200 cm/s push,
// 2.5 s revive, 50 % health, 2 s no-damage. Positions, scores and timings not listed there: Not in GDD (Karahan 21.12.2026).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisCompanionTuning.generated.h"

class USkeletalMesh;
class UStaticMesh;
class USoundBase;
class UNiagaraSystem;
class UAnimMontage;
class UAegisSlamFXSettings;
class UMaterialInterface;
class UAegisLocomotionSet;
class UAegisWeaponData;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisCompanionTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---- Following ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", Units = "cm")) float FollowMinDistance = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", Units = "cm")) float FollowMaxDistance = 600.f;
	/** Far spot when the player crouches (stealth). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", Units = "cm")) float StealthDistance = 700.f;
	/** GDD §4.13 [YASAK]: never inside the player's aim line; half angle of the forbidden cone. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", ClampMax = "90", Units = "deg")) float AimConeHalfAngle = 25.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", Units = "s")) float RepathInterval = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", Units = "cm/s")) float RunSpeed = 650.f;
	/** Sprint to a downed player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", Units = "cm/s")) float SprintSpeed = 820.f;
	/** Teleports next to the player when further than this (never stuck behind). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", Units = "cm")) float CatchUpTeleportDistance = 2500.f;
	/** Keeps this clear of doorways: radius used to keep away from the player's walking direction. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Follow", meta = (ClampMin = "0", Units = "cm")) float PathClearRadius = 120.f;

	// ---- Callouts (Fragile and Support enemies in view) ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts", meta = (ClampMin = "0", Units = "cm")) float CalloutRange = 3500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts", meta = (ClampMin = "0", Units = "s")) float CalloutCooldown = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> FragileLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> SupportLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> RusherLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> AlarmQuips;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> CrouchQuips;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> HackStartLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> HackDoneLines;
	/** GDD §21.7: the enemy he talks about is marked this long; a line that names a direction is only said when it is true for the player's view. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts", meta = (ClampMin = "0", Units = "s")) float MarkTime = 4.f;
	/** Context chatter (cold, new weapon, a promise to his mother): at least 2 per chapter. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> ChatterLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts", meta = (ClampMin = "0", Units = "s")) float ChatterInterval = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts", meta = (ClampMin = "0", Units = "s")) float LineDuration = 3.f;
	/** §18.1.4: the same combat bark is not said again within this time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts", meta = (ClampMin = "0", Units = "s")) float BarkRepeatGap = 20.f;
	/** Combat barks (§18.1.4). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> KillLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> ReloadLines;
	/** A glory-staggered enemy is left to the player ("Abi, senin!"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> GloryLeaveLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> PraiseLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> PlayerHurtLines;

	// ---- Weapon and fighting (§18.1.1) ----
	// ---- Body (GDD §21.7) ----
	/** The model that levels, scenes and BP_Emre use (in the repository). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") TObjectPtr<USkeletalMesh> OldBody;
	/** The better model on the same skeleton (Fab "Survival Character", not in the repository: Tools/Content/make_emre_survival.py). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") TSoftObjectPtr<USkeletalMesh> BodyMesh;
	/** Clips, weapon holds and body moves (UAegisLocomotionAnim). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") TObjectPtr<UAegisLocomotionSet> Locomotion;
	/** His weapon: world model, grips and muzzle of the player's weapon data. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") TObjectPtr<UAegisWeaponData> GunData;
	/** While he fights he moves slower than on the way (strafing at a run looks like skating). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "50", Units = "cm/s")) float CombatSpeed = 460.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "50", Units = "cm/s")) float StealthSpeed = 260.f;

	/** Old gun mesh, used only without GunData. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") TObjectPtr<USkeletalMesh> WeaponMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") FName WeaponSocket = TEXT("weapon");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") FVector WeaponLocation = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") FRotator WeaponRotation = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") float WeaponScale = 1.f;
	/** Socket on the weapon mesh for the muzzle (falls back to the hand socket + MuzzleForward). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") FName MuzzleSocket = TEXT("Muzzle");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (Units = "cm")) float MuzzleForward = 25.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "cm")) float EngageRange = 3000.f;
	/** A glory-staggered enemy is left to the player this long (only while the player is within GloryLeaveRange); then Emre finishes it.
	 *  Not in GDD (Karahan 21.12.2026): without it a staggered enemy recovers, staggers again at Emre's next hit and Emre never kills. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "s")) float GloryLeaveTime = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "cm")) float GloryLeaveRange = 1500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.1", Units = "s")) float TargetRescoreInterval = 1.5f;
	/** Human delay before he shoots at a new target. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "s")) float ReactionDelay = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "1")) int32 BurstMin = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "1")) int32 BurstMax = 6;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.03", Units = "s")) float BurstShotInterval = 0.11f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "s")) float BurstPauseMin = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "s")) float BurstPauseMax = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0")) float DamagePerShot = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "cm")) float NearRange = 500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "cm")) float FarRange = 2500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", ClampMax = "1")) float HitChanceNear = 0.75f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", ClampMax = "1")) float HitChanceFar = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", ClampMax = "1")) float HeadshotChance = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "1")) float HeadshotMultiplier = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "1")) int32 MagazineSize = 30;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0.1", Units = "s")) float ReloadTime = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") TObjectPtr<USoundBase> ShotSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") TObjectPtr<USoundBase> ReloadSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") TObjectPtr<UNiagaraSystem> TracerFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") TObjectPtr<UNiagaraSystem> MuzzleFX;
	/** Played once a burst (upper body). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") TObjectPtr<UAnimMontage> FireMontage;
	/** Looping one-knee pose: behind cover between bursts, while reloading, while reviving (Tools/Content/make_emre_kneel.py). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") TObjectPtr<UAnimMontage> KneelMontage;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat") FLinearColor MuzzleFlashColor = FLinearColor(1.f, 0.7f, 0.35f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0")) float MuzzleFlashIntensity = 6000.f;

	// ---- Combat position (§18.1.1) ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "0", Units = "cm")) float CombatDistanceMin = 400.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "0", Units = "cm")) float CombatDistanceMax = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "0.2", Units = "s")) float PositionInterval = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "4", ClampMax = "48")) int32 PositionSamples = 16;
	/** Enemies closer than this make a spot bad. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "0", Units = "cm")) float EnemyKeepAway = 600.f;
	/** A cover is a wall this high (blocks a trace at 60 cm, leaves one at 150 cm free). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "0", Units = "cm")) float CoverProbeLength = 160.f;
	/** From each sample he looks this far toward the threat for a low cover to stand behind. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "0", Units = "cm")) float CoverSearchLength = 600.f;
	/** Burst pauses are this much longer behind cover (he stays down instead of bobbing). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "1")) float CoverPauseScale = 2.2f;
	/** From kneeling to the first shot of a burst. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Position", meta = (ClampMin = "0", Units = "s")) float StandUpTime = 0.3f;

	// ---- Supply toss (§18.1.2) ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", ClampMax = "1")) float HealthThreshold = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", ClampMax = "1")) float AmmoThreshold = 0.20f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", Units = "s")) float HealthCooldown = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", Units = "s")) float AmmoCooldown = 30.f;
	/** He walks closer first when further than this. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", Units = "cm")) float SupplyMaxDistance = 1800.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0.05", Units = "s")) float LockTurnTime = 0.25f;
	/** From the call to the pack leaving his hand. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", Units = "s")) float ThrowDelay = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0.1", Units = "s")) float FlightTime = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", Units = "cm")) float FlightArc = 70.f;
	/** The view holds on the caught pack for a moment, then goes back. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", Units = "s")) float CatchHold = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0.05", Units = "s")) float ReturnTime = 0.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", Units = "s")) float InvulnTail = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0")) float HealAmount = 60.f;
	/** Share of the held weapon's reserve cap. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply", meta = (ClampMin = "0", ClampMax = "1")) float AmmoPoolShare = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") TObjectPtr<UStaticMesh> HealthPackMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") TObjectPtr<UStaticMesh> AmmoPackMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") float PackScale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") FLinearColor HealthGlow = FLinearColor(1.f, 0.25f, 0.2f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") FLinearColor AmmoGlow = FLinearColor(1.f, 0.75f, 0.2f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") TObjectPtr<USoundBase> ThrowSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") TObjectPtr<USoundBase> CatchHealthSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") TObjectPtr<USoundBase> CatchAmmoSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") TArray<FText> HealthLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Supply") TArray<FText> AmmoLines;

	// ---- Downed and revive (§18.1.3) ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") bool bCanRevive = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "s")) float ReviveCooldown = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "1", Units = "s")) float BleedOutTime = 25.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm/s")) float DownedCrawlSpeed = 60.f;
	/** Extra drop of the view on top of the crouch (eye ~45 cm above the floor). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm")) float DownedEyeDrop = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (Units = "deg")) float DownedRoll = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0.05", Units = "s")) float DownedFallTime = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm")) float EmpThrowRange = 800.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm")) float EmpRadius = 1200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "s")) float EmpStunTime = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm/s")) float EmpPushMin = 600.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm/s")) float EmpPushMax = 1200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm/s")) float EmpPushUp = 350.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "s")) float EmpBossSlowTime = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0.1", Units = "s")) float EmpFlightTime = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm")) float EmpArc = 160.f;
	/** GDD §21.7: he runs up to the player, goes down on a knee and slams the EMP on the floor; it blows at EmpSlamTime of the move "Emp". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm")) float EmpPlantRange = 230.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "s")) float EmpSlamTime = 0.95f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "s")) float EmpEndTime = 1.45f;
	/** He kneels this far from the player for the helping hand. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "50", Units = "cm")) float HelpDistance = 112.f;
	/** Soft light of the player's visor on his face during the help (candela). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0")) float HelpLight = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<USoundBase> EmpArmSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<USoundBase> HandClaspSound;
	/** He only throws the EMP when an enemy in combat is this close to the player (EmpRadius x this). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0")) float EmpNeededRadiusScale = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0.1", Units = "s")) float ReviveTime = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm")) float ReviveReach = 160.f;
	/** No downed state when Emre is farther than this (GDD §7.2: he is away in a service tunnel; a revive must never teleport him in).
	 *  Not in GDD (Karahan 21.12.2026). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "cm")) float ReviveMaxDistance = 4000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0.05", ClampMax = "1")) float ReviveHealthFraction = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive", meta = (ClampMin = "0", Units = "s")) float ReviveInvulnTime = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<UStaticMesh> EmpMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<UMaterialInterface> EmpMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") float EmpScale = 0.14f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") FLinearColor EmpColor = FLinearColor(0.35f, 0.7f, 1.f);
	/** The blast look (ring, wall, flash) on the floor. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<UAegisSlamFXSettings> EmpBlastFX;
	/** Sparks on every stunned enemy. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<UNiagaraSystem> EmpSparkFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<USoundBase> EmpBlastSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<USoundBase> EmpStunLoopSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<USoundBase> DownedSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TObjectPtr<USoundBase> ReviveSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TArray<FText> DownedLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TArray<FText> EmpLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Revive") TArray<FText> ReviveLines;

	// ---- Hacking ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hack", meta = (ClampMin = "0", Units = "cm")) float HackRadius = 220.f;
};
