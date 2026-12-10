// GDD §4.9 Stealth · light level for detection (M1 decision: designer-placed volumes, not light probes).
// A box that says how lit the space inside it is (0 = dark, 1 = lit). Where volumes overlap the highest Priority wins
// (equal priority: the darker one). Fuse boxes (GDD §4.9) will change LightLevel at run time.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisLightVolume.generated.h"

class UBoxComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisLightVolume : public AActor
{
	GENERATED_BODY()

public:
	AAegisLightVolume();

	/** 0 = dark (sight range drops to DA_DetectionTuning.DarkSightRadius), 1 = lit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Light", meta = (ClampMin = "0", ClampMax = "1"))
	float LightLevel = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Light")
	int32 Priority = 0;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Light") void SetLightLevel(float NewLevel) { LightLevel = FMath::Clamp(NewLevel, 0.f, 1.f); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Light") bool ContainsPoint(FVector Location) const;

	/** Light level at a world point: the winning volume's level, or Default outside every volume. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Light", meta = (WorldContext = "WorldContext"))
	static float GetLightLevelAt(const UObject* WorldContext, FVector Location, float Default);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Light") TObjectPtr<UBoxComponent> Box;
};
