// GDD §7.1 Chapter 1 atmosphere [ZORUNLU] · Weather controller: starts the rain, sets wetness in MPC_Weather and flashes lightning every 20-40 s.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisWeatherController.generated.h"

class UAegisWeatherTuning;
class UNiagaraComponent;
class UDirectionalLightComponent;
class UMaterialParameterCollection;

/** Place one per level. Rain streaks follow the camera (view recycler); splashes stay around this actor, so put it on the main floor. */
UCLASS()
class AEGISGAMEPLAY_API AAegisWeatherController : public AActor
{
	GENERATED_BODY()

public:
	AAegisWeatherController();

	/** Empty = /Game/Aegis/Data/DA_WeatherTuning. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weather")
	TObjectPtr<UAegisWeatherTuning> Tuning;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weather")
	TObjectPtr<UNiagaraComponent> Rain;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weather")
	TObjectPtr<UDirectionalLightComponent> FlashLight;

	/** §19.7 rain round the camera, on the screen and on the weapon (DA_WeatherTuning.Air). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weather")
	TObjectPtr<class UAegisAirComponent> Air;

	/** Starts a lightning flash now (also used by aegis.Weather.Lightning). */
	UFUNCTION(BlueprintCallable, Category = "Weather")
	void TriggerLightning();

	/** Writes Wetness / RainIntensity to MPC_Weather and scales the rain. */
	UFUNCTION(BlueprintCallable, Category = "Weather")
	void ApplyWeather(float InWetness, float InRainIntensity);

	UFUNCTION(BlueprintPure, Category = "Weather")
	float GetFlashAlpha() const { return FlashAlpha; }

	UFUNCTION(BlueprintPure, Category = "Weather")
	float GetNextLightningTime() const { return NextLightningTime; }

	UFUNCTION(BlueprintPure, Category = "Weather")
	int32 GetLightningCount() const { return LightningCount; }

	/** True while the camera has a roof above it (rain streaks hidden: tunnel, customs, offices). */
	UFUNCTION(BlueprintPure, Category = "Weather")
	bool IsCameraSheltered() const { return bSheltered; }

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void ScheduleNextLightning();
	void SetFlash(float Alpha);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> Collection;

	float FlashStartTime = -1.f;
	bool bDoubleFlash = false;
	float FlashAlpha = 0.f;
	float NextLightningTime = 0.f;
	int32 LightningCount = 0;
	bool bSheltered = false;
	float NextShelterCheck = 0.f;
	void UpdateShelter();
};
