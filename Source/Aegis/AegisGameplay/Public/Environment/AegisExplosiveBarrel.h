// GDD §18.5 Explosive red barrels · AAegisExplosiveBarrel: any hit lights it, a moment later it blows up: heavy area damage,
// light enemies die at once and lose limbs, other barrels follow one after the other. Values: UAegisExplosiveData.

#pragma once

#include "CoreMinimal.h"
#include "Environment/AegisBreakableProp.h"
#include "AegisExplosiveBarrel.generated.h"

class UAegisExplosiveData;
class UAegisSlamFXSettings;
class UPointLightComponent;
class UMaterialBillboardComponent;
class UMaterialInstanceDynamic;
class AAegisFireFX;
class AAegisEnemyBase;

UCLASS()
class AEGISGAMEPLAY_API AAegisExplosiveBarrel : public AAegisBreakableProp
{
	GENERATED_BODY()

public:
	AAegisExplosiveBarrel();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool ApplyBreakDamage(float Damage, FVector From, float Force = 1.f) override;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Explosive") TObjectPtr<UAegisExplosiveData> Explosive;

	/** Blows up after Delay seconds (once). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Explosive") void Ignite(float Delay);
	UFUNCTION(BlueprintPure, Category = "Aegis|Explosive") bool HasExploded() const { return bExploded; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Explosive") bool IsLit() const { return FuseLeft >= 0.f; }
	/** Tests: what the last explosion did. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Explosive") int32 GetLastKills() const { return LastKills; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Explosive") float GetLastPlayerDamage() const { return LastPlayerDamage; }
	/** Seconds after the start of the level at which it blew up (-1 = not yet). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Explosive") float GetExplodedAt() const { return ExplodedAt; }

private:
	void Explode();
	void HurtEnemies(const FVector& Centre, AActor* Source);
	void HurtPlayer(const FVector& Centre);
	void StartLook(const FVector& Centre);
	void UpdateLook(float DeltaSeconds);
	bool IsBehindWall(const FVector& Centre, const AActor* Target) const;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Explosive") TObjectPtr<UPointLightComponent> Flash;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialBillboardComponent>> Cards;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> CardMaterials;
	TArray<FVector> CardVelocity;
	TArray<float> CardSize;
	FVector BlastCentre = FVector::ZeroVector;
	FVector LitFrom = FVector::ZeroVector;
	float FuseLeft = -1.f;
	float LookAge = -1.f;
	float ExplodedAt = -1.f;
	float LastPlayerDamage = 0.f;
	int32 LastKills = 0;
	bool bExploded = false;
};
