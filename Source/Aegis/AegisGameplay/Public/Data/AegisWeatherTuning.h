// GDD §7.1 Chapter 1 atmosphere [ZORUNLU] · DA_WeatherTuning: heavy rain, wet materials, lightning on the horizon every 20-40 s.
// GDD numbers: lightning interval 20-40 s. Everything else is marked "Not in GDD" (tuned by eye in L_Test_Port).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisWeatherTuning.generated.h"

class UAegisAirTuning;
class UNiagaraSystem;
class UMaterialParameterCollection;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisWeatherTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Niagara rain (streaks around the camera + splashes around the actor). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets")
	TSoftObjectPtr<UNiagaraSystem> RainSystem;

	/** Not in GDD (Karahan 22.12.2026, §19.7): rain round the camera, splashes, drops on screen and weapon. Set = replaces RainSystem. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets")
	TSoftObjectPtr<UAegisAirTuning> Air;

	/** MPC_Weather: scalars Wetness, RainIntensity, LightningFlash read by M_PortSurface / M_RainStreak. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets")
	TSoftObjectPtr<UMaterialParameterCollection> WeatherCollection;

	/** Not in GDD: 0 = dry, 1 = soaked. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rain", meta = (ClampMin = "0", ClampMax = "1"))
	float Wetness = 1.f;

	/** Not in GDD: 0 = no rain, 1 = heavy downpour. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rain", meta = (ClampMin = "0", ClampMax = "1"))
	float RainIntensity = 1.f;

	/** GDD §7.1: lightning every 20-40 s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lightning", meta = (ClampMin = "1"))
	float LightningIntervalMin = 20.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lightning", meta = (ClampMin = "1"))
	float LightningIntervalMax = 40.f;

	/** Not in GDD: length of one flash pulse (s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lightning", meta = (ClampMin = "0.02"))
	float FlashDuration = 0.18f;

	/** Not in GDD: chance of a second pulse right after the first. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lightning", meta = (ClampMin = "0", ClampMax = "1"))
	float DoubleFlashChance = 0.6f;

	/** Not in GDD: gap between the two pulses (s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lightning", meta = (ClampMin = "0"))
	float DoubleFlashGap = 0.12f;

	/** Not in GDD: peak intensity of the flash directional light (lux). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lightning", meta = (ClampMin = "0"))
	float FlashLightIntensity = 6.f;

	/** Not in GDD: cold blue-white flash colour. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lightning")
	FLinearColor FlashColor = FLinearColor(0.75f, 0.85f, 1.f);
};
