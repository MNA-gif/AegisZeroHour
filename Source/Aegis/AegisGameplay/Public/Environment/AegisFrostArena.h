// GDD §7.2 Boss: Warden Frost · AAegisFrostArena: the courtyard rules around the boss.
//  - Kerem's pod: lights turn red when the player reaches it (the ambush starts).
//  - Entering the yard wakes Frost even behind the laser grid (phase 1: mortars and guards across the lasers).
//  - Cold aura: near Frost the player is slowed and chilled, except on a heat vent.
//  - Phase 3 "Cryo Storm": the yard fills with fog (visibility ~15 m); the vents and his glowing back tanks guide.
//  - Defeat: the grid opens for good and the fog lifts.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisFrostArena.generated.h"

class AAegisEnemyBase;
class AAegisHackBarrier;
class AExponentialHeightFog;
class ALight;

UCLASS()
class AEGISGAMEPLAY_API AAegisFrostArena : public AActor
{
	GENERATED_BODY()

public:
	AAegisFrostArena();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") TObjectPtr<AAegisEnemyBase> Boss;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") TObjectPtr<AAegisHackBarrier> LaserGrid;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") TObjectPtr<AExponentialHeightFog> Fog;
	/** Yard (world box): the player walking in wakes the boss. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") FVector YardCenter = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") FVector YardExtent = FVector(4000.f, 4000.f, 800.f);
	/** Kerem's pod (world box): the alarm lights come on here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") FVector AmbushCenter = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") FVector AmbushExtent = FVector(600.f, 600.f, 300.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") TArray<TObjectPtr<ALight>> AlarmLights;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") float AlarmIntensity = 120.f;
	/** Heat vents (world centres; each a box of VentExtent). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") TArray<FVector> HeatVents;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") FVector VentExtent = FVector(160.f, 110.f, 250.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost", meta = (Units = "cm")) float ColdAuraRadius = 1000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") float ColdAuraDamagePerSecond = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost", meta = (ClampMin = "0.2", ClampMax = "1")) float ColdAuraSlow = 0.8f;
	/** Fog density in phase 3 (about 15 m of sight with the yard's fog settings). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") float StormFogDensity = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost") float StormFogMaxOpacity = 1.f;
	/** Phase 1 (GDD §7.2): until all three laser strips are down Frost stays this far behind the laser line and takes no damage. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Frost", meta = (Units = "cm")) float CageMargin = 150.f;

	UFUNCTION(BlueprintPure, Category = "Aegis|Frost") bool IsAlarmOn() const { return bAlarm; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Frost") bool IsBossWoken() const { return bWoken; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Frost") bool IsPlayerInColdAura() const { return bInAura; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Frost") bool IsPlayerOnHeatVent() const { return bOnVent; }
	/** 0 = normal fog, 1 = full Cryo Storm. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Frost") float GetStormAlpha() const { return Storm; }
	/** True while the laser grid still has a strip up: Frost is kept on his side and cannot be hurt. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Frost") bool IsBossCaged() const { return bCaged; }
	/** World box test (also used by tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Frost") bool IsOnHeatVent(FVector Where) const;

protected:
	virtual void BeginPlay() override;

private:
	float BaseFogDensity = 0.f;
	float BaseFogOpacity = 1.f;
	float Storm = 0.f;
	float DamageAcc = 0.f;
	bool bAlarm = false;
	bool bWoken = false;
	bool bInAura = false;
	bool bOnVent = false;
	bool bDefeatHandled = false;
	bool bCaged = false;
	float CageSide = 0.f;   // +1 / -1: Frost's side of the laser line along X (from his place at BeginPlay)
};
