// GDD §4.13 Emre companion AI [AYAR] · DA_CompanionTuning. GDD numbers: support shot 10 % of the player's damage, leaves 1 % health,
// ammo throw under 10 % ammo once per 90 s, 4+ warning lines per enemy type. Distances and timings: Not in GDD.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisCompanionTuning.generated.h"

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
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> AmmoLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> HackStartLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> HackDoneLines;
	/** Context chatter (cold, new weapon, a promise to his mother): at least 2 per chapter. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts") TArray<FText> ChatterLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts", meta = (ClampMin = "0", Units = "s")) float ChatterInterval = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Callouts", meta = (ClampMin = "0", Units = "s")) float LineDuration = 3.f;

	// ---- Support shots (GDD §4.13) ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support Shot", meta = (ClampMin = "0", Units = "cm")) float ShotRange = 3000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support Shot", meta = (ClampMin = "0.05", Units = "s")) float ShotInterval = 0.9f;
	/** Fraction of the player's current weapon damage per shot. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support Shot", meta = (ClampMin = "0", ClampMax = "1")) float PlayerDamageFraction = 0.10f;
	/** Emre never kills: he leaves the enemy at this fraction of max health. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support Shot", meta = (ClampMin = "0", ClampMax = "1")) float LeaveHealthFraction = 0.01f;
	/** Minimum damage when the player's weapon is unknown. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support Shot", meta = (ClampMin = "0")) float FallbackPlayerDamage = 20.f;

	// ---- Ammo toss (GDD §4.13) ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0", ClampMax = "1")) float AmmoThreshold = 0.10f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0", Units = "s")) float AmmoCooldown = 90.f;

	// ---- Hacking ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hack", meta = (ClampMin = "0", Units = "cm")) float HackRadius = 220.f;
};
