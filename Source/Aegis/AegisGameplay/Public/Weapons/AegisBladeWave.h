// Not in GDD (Emrecan 22.12.2026) · crescent of plasma thrown by the heavy cleave of the greatsword (UAegisWeaponData::HeavyWave)

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisWeaponData.h"
#include "AegisBladeWave.generated.h"

class AAegisEnemyBase;
class AAegisWeaponBase;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS(NotBlueprintable)
class AEGISGAMEPLAY_API AAegisBladeWave : public AActor
{
	GENERATED_BODY()

public:
	AAegisBladeWave();
	void Launch(AAegisWeaponBase* From, const FAegisBladeWaveData& InData, const FLinearColor& Color);
	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetCutCount() const { return Cut.Num(); }

private:
	void CutEnemies(const FVector& From, float Step);
	bool FindWall(const FVector& From, const FVector& To, FHitResult& Wall) const;

	UPROPERTY(VisibleAnywhere, Category = "Wave") TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, Category = "Wave") TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient) FAegisBladeWaveData Data;
	TWeakObjectPtr<AAegisWeaponBase> Weapon;
	TArray<TWeakObjectPtr<AAegisEnemyBase>> Cut;
	float Flown = 0.f;
};
