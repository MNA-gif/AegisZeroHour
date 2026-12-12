// GDD §4.14 Style and chapter report [AYAR] · DA_StyleTuning. The GDD gives the ranks (D C B A S VALKYRIE) and the rules
// (variety, air kills, slide kick, kills inside Chrono raise it; repeats give less; damage lowers it); every number is "Not in GDD" (play-test guess).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisStyleTuning.generated.h"

UENUM(BlueprintType)
enum class EAegisStyleRank : uint8
{
	D, C, B, A, S, Valkyrie
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisStyleTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Points needed for C, B, A, S, VALKYRIE (D starts at 0). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranks") TArray<float> RankThresholds = { 250.f, 600.f, 1100.f, 1800.f, 2800.f };
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranks", meta = (ClampMin = "100")) float MaxScore = 3600.f;

	// ---- Points per action ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Points") float KillPoints = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Points") float HeadshotBonus = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Points") float GloryKillPoints = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Points") float StealthKillPoints = 120.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Points") float AirKillBonus = 80.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Points") float SlideKickPoints = 140.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Points") float ChronoKillBonus = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Points") float WeakPointBonus = 70.f;

	// ---- Variety: the same action again and again pays less ----
	/** The last N distinct actions are remembered. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variety", meta = (ClampMin = "1")) int32 VarietyMemory = 8;
	/** Each repeat inside the memory lowers the payout by this much, down to MinRepeatMultiplier. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variety", meta = (ClampMin = "0", ClampMax = "1")) float RepeatPenalty = 0.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variety", meta = (ClampMin = "0", ClampMax = "1")) float MinRepeatMultiplier = 0.3f;
	/** An action that is not in the memory at all pays this much extra. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variety", meta = (ClampMin = "1")) float FreshActionMultiplier = 1.25f;

	// ---- Decay and damage ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Decay", meta = (ClampMin = "0", Units = "s")) float DecayDelay = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Decay", meta = (ClampMin = "0")) float DecayPerSecond = 90.f;
	/** Score lost per point of health + armor damage taken. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Decay", meta = (ClampMin = "0")) float DamageTakenPenalty = 4.f;

	// ---- Report ----
	/** Grade letters from the average rank (D .. S) and a separate letter for the whole chapter. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Report") EAegisStyleRank StormMedalAverageRank = EAegisStyleRank::S;
	/** Alarms allowed for the "Hayalet" (Ghost) medal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Report", meta = (ClampMin = "0")) int32 GhostMedalMaxAlarms = 0;
};
