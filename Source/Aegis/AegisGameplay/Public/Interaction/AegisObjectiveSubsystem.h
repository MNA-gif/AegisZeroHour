// GDD §18.3, §7.3 · UAegisObjectiveSubsystem: one line of "what to do now" for the HUD, with a bar and a place in the world.
// Whoever owns the goal shows it again every tick; it disappears by itself when nobody does.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisObjectiveSubsystem.generated.h"

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisObjective
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadWrite, Category = "Objective") FText Line;
	/** Second, smaller line. */
	UPROPERTY(BlueprintReadWrite, Category = "Objective") FText State;
	/** 0..1, below 0 = no bar. */
	UPROPERTY(BlueprintReadWrite, Category = "Objective") float Progress = -1.f;
	/** Big number at the bar ("%64"). */
	UPROPERTY(BlueprintReadWrite, Category = "Objective") bool bPercent = false;
	UPROPERTY(BlueprintReadWrite, Category = "Objective") FLinearColor Color = FLinearColor(0.25f, 0.92f, 1.f, 1.f);
	/** The highest one is drawn. */
	UPROPERTY(BlueprintReadWrite, Category = "Objective") int32 Priority = 0;
	/** Something is wrong: the line pulses. */
	UPROPERTY(BlueprintReadWrite, Category = "Objective") bool bAlarm = false;
};

UCLASS()
class AEGISGAMEPLAY_API UAegisObjectiveSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Objective", meta = (WorldContext = "WorldContext")) static UAegisObjectiveSubsystem* Get(const UObject* WorldContext);
	/** Shows it for Hold seconds from now on. */
	static void Show(const UObject* WorldContext, FName Key, const FAegisObjective& Objective, float Hold = 0.35f);
	/** The line to draw, false = none. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Objective") bool GetTop(FAegisObjective& Out) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Objective") bool IsShown(FName Key) const;

private:
	struct FEntry { FAegisObjective Objective; double Until = 0.0; };
	TMap<FName, FEntry> Entries;
};
