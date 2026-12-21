// GDD §5.3 Plasma Mortar / Ark Bomber / Adrenaline Mutant death blast · AAegisMortarShell: a glowing ring is projected on the
// ground at the target and fills up; after Delay the area explodes (Niagara blast in the attack colour). Look: UAegisTelegraphFXSettings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameplayTagContainer.h"
#include "AegisMortarShell.generated.h"

class UDecalComponent;
class UMaterialInstanceDynamic;
class UNiagaraComponent;
class UAudioComponent;
class UAegisTelegraphFXSettings;

UCLASS()
class AEGISGAMEPLAY_API AAegisMortarShell : public AActor
{
	GENERATED_BODY()

public:
	AAegisMortarShell();
	virtual void Tick(float DeltaSeconds) override;

	/** Sets the strike. Where = ground point. Damage hits the player once if inside Radius (and within 250 cm height).
	 *  bLeavesFire: burning fuel stays on the ground for a few seconds after the blast (look only). */
	void Init(AActor* InSource, const FVector& Where, float InDelay, float InRadius, float InDamage, FGameplayTag InDamageType, const FLinearColor& Color, bool bInLeavesFire = false);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool HasExploded() const { return bExploded; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetRadius() const { return Radius; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetTimeLeft() const { return FMath::Max(0.f, Delay - Age); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool DidHitPlayer() const { return bHitPlayer; }
	/** True while the ground warning is shown (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsWarningVisible() const;
	/** Number of fuel flames still burning (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetFireCount() const;

private:
	void Explode();
	void PutOutFire();

	UPROPERTY() TObjectPtr<UDecalComponent> Warning;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> WarningMat;
	UPROPERTY() TArray<TObjectPtr<UNiagaraComponent>> Fires;
	UPROPERTY() TObjectPtr<UAudioComponent> FireAudio;
	UPROPERTY() TObjectPtr<const UAegisTelegraphFXSettings> FX;
	TWeakObjectPtr<AActor> Source;
	TWeakObjectPtr<class AAegisFireFX> OwnFire;   // our own flames, when the Niagara fire is not in this copy of the project
	FTimerHandle FireTimer;
	float Delay = 1.5f;
	float Age = 0.f;
	float Radius = 300.f;
	float Damage = 30.f;
	FGameplayTag DamageType;
	FLinearColor Tint = FLinearColor::Red;
	bool bLeavesFire = false;
	bool bExploded = false;
	bool bHitPlayer = false;
};
