// GDD §5.3 Plasma Mortar / Ark Bomber / Adrenaline Mutant death blast · AAegisMortarShell: a ground ring marks the target; after Delay the area explodes.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameplayTagContainer.h"
#include "AegisMortarShell.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;

UCLASS()
class AEGISGAMEPLAY_API AAegisMortarShell : public AActor
{
	GENERATED_BODY()

public:
	AAegisMortarShell();
	virtual void Tick(float DeltaSeconds) override;

	/** Sets the strike. Where = ground point. Damage hits the player once if inside Radius (and within 250 cm height). */
	void Init(AActor* InSource, const FVector& Where, float InDelay, float InRadius, float InDamage, FGameplayTag InDamageType, const FLinearColor& Color);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool HasExploded() const { return bExploded; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetRadius() const { return Radius; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetTimeLeft() const { return FMath::Max(0.f, Delay - Age); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool DidHitPlayer() const { return bHitPlayer; }

private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ring;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Fill;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> RingMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> FillMat;
	TWeakObjectPtr<AActor> Source;
	float Delay = 1.5f;
	float Age = 0.f;
	float Radius = 300.f;
	float Damage = 30.f;
	FGameplayTag DamageType;
	FLinearColor Tint = FLinearColor::Red;
	bool bExploded = false;
	bool bHitPlayer = false;
};
