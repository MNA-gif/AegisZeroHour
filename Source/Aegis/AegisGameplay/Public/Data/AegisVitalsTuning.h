// GDD §4.4 Health, armor and damage model · tuning values [AYAR]
// The real values live in DA_VitalsTuning. The defaults below are only safe fallbacks (GDD §16.1.3).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisVitalsTuning.generated.h"

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisVitalsTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Health at start. No automatic regeneration. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Health", meta = (ClampMin = "1"))
	float MaxHealth = 100.f;

	/** Armor at start (all plates). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0"))
	float MaxArmor = 100.f;

	/** Armor is shown and lost in plates (4 x 25). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "1"))
	int32 ArmorPlateCount = 4;

	/** Share of incoming damage the armor takes while there is armor; the rest goes to health. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0", ClampMax = "1"))
	float ArmorAbsorbShare = 0.7f;
};
