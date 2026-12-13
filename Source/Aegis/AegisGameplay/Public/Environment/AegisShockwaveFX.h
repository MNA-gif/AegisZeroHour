// GDD §4.2 Movement system · AAegisShockwaveFX: the look of one landing shock wave (crack decal, dust or water ring
// and wall, debris, flash). Spawned by the player; removes itself. Values: UAegisSlamFXSettings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisShockwaveFX.generated.h"

class UAegisSlamFXSettings;
class UStaticMeshComponent;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;
class UDecalComponent;

UCLASS(NotBlueprintable)
class AEGISGAMEPLAY_API AAegisShockwaveFX : public AActor
{
	GENERATED_BODY()

public:
	AAegisShockwaveFX();

	/** Spawns the look at the feet. Power 0..1 (fall height). Returns the actor (null without settings). */
	static AAegisShockwaveFX* SpawnShockwave(UWorld* World, const UAegisSlamFXSettings* Settings, const FVector& Feet, float Radius, float Power, const AActor* Ignore = nullptr);

	/** True when the floor under the impact is water (tag or water volume). */
	static bool IsWaterAt(UWorld* World, const UAegisSlamFXSettings* Settings, const FVector& Feet, const AActor* Ignore);

	UFUNCTION(BlueprintPure, Category = "Aegis|Shockwave") bool IsWater() const { return bWater; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Shockwave") float GetRadius() const { return Radius; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Shockwave") float GetPower() const { return Power; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Shockwave") UDecalComponent* GetCrack() const { return Crack; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Shockwave") int32 GetDebrisCount() const { return Debris.Num(); }

	virtual void Tick(float DeltaSeconds) override;

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Ring;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Wall;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> DebrisIsm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Flash;
	UPROPERTY(Transient) TObjectPtr<UDecalComponent> Crack;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> RingMid;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> WallMid;
	UPROPERTY(Transient) TObjectPtr<const UAegisSlamFXSettings> Settings;

private:
	void Start(const UAegisSlamFXSettings* InSettings, float InRadius, float InPower, bool bInWater, float InFloorZ);

	struct FBit
	{
		FVector P, V;
		FRotator R, RV;
		float Scale = 1.f;
		int32 Bounces = 0;
	};
	TArray<FBit> Debris;
	float Age = 0.f;
	float Radius = 400.f;
	float Power = 0.f;
	float FloorZ = 0.f;
	bool bWater = false;
};
