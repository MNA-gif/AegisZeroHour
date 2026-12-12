// GDD §4.15 Difficulty and save · DA_Difficulty_* (Novice, Operator, Valkyrie, Zero Hour)

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisDifficultyData.generated.h"

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisDifficultyData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty") FName DifficultyId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty") FText DisplayName;
	/** Damage the player takes (x0.5 / x1 / x1.5 / x2). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty", meta = (ClampMin = "0")) float DamageTakenMultiplier = 1.f;
	/** Arena budgets and alive enemy counts (x0.8 / x1 / x1.2 / x1.3). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty", meta = (ClampMin = "0.1")) float EnemyCountMultiplier = 1.f;
	/** The GDD's "telegraph" seconds (1.6 / 1.2 / 1.0 / 0.8). Enemy telegraph times are scaled by this / ReferenceTelegraph. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty", meta = (ClampMin = "0.1", Units = "s")) float TelegraphSeconds = 1.2f;
	/** Operator is the reference difficulty (1.2 s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty", meta = (ClampMin = "0.1", Units = "s")) float ReferenceTelegraph = 1.2f;
	/** 0 = use DA_CombatTuning (20 %); Novice 0.30. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty", meta = (ClampMin = "0", ClampMax = "1")) float GloryKillThresholdOverride = 0.f;
	/** 0 = use DA_LootTuning; Valkyrie lowers the loot need thresholds to 25 %. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty", meta = (ClampMin = "0", ClampMax = "1")) float LootNeedThresholdOverride = 0.f;
	/** Zero Hour: checkpoints only at the start of a chapter. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty") bool bCheckpointsOnlyAtChapterStart = false;
	/** Game speed setting (Accessibility) is allowed (Novice and Operator only). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty") bool bGameSpeedAllowed = true;
	/** Zero Hour unlocks when the game has been finished. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Difficulty") bool bLockedUntilGameFinished = false;

	float GetTelegraphScale() const { return ReferenceTelegraph > 0.f ? TelegraphSeconds / ReferenceTelegraph : 1.f; }
};
