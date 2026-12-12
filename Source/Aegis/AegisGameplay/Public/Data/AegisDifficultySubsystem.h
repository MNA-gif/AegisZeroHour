// GDD §4.15 Difficulty · UAegisDifficultySubsystem: the chosen difficulty (kept across levels, saved).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Data/AegisDifficultyData.h"
#include "AegisDifficultySubsystem.generated.h"

UCLASS()
class AEGISGAMEPLAY_API UAegisDifficultySubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Difficulty", meta = (WorldContext = "WorldContext"))
	static UAegisDifficultySubsystem* Get(const UObject* WorldContext);
	/** The current difficulty asset; a default object (all x1) when the assets are missing. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Difficulty", meta = (WorldContext = "WorldContext"))
	static const UAegisDifficultyData* GetCurrentData(const UObject* WorldContext);

	/** 0 Novice, 1 Operator (default), 2 Valkyrie, 3 Zero Hour. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Difficulty") bool SetDifficulty(int32 Index);
	UFUNCTION(BlueprintPure, Category = "Aegis|Difficulty") int32 GetDifficultyIndex() const { return Index; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Difficulty") const UAegisDifficultyData* GetData() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Difficulty") void SetGameFinished(bool bFinished) { bGameFinished = bFinished; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Difficulty") bool IsGameFinished() const { return bGameFinished; }

private:
	int32 Index = 1;
	bool bGameFinished = false;
};
