// Not in GDD: test target for weapons (M0 step 5). Body + head (head has the component tag "Head"),
// takes damage through GAS like every combatant (GDD §4.4), resets itself after "dying".

#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemInterface.h"
#include "GameFramework/Actor.h"
#include "GAS/AegisCombatant.h"
#include "AegisTrainingDummy.generated.h"

class UStaticMeshComponent;
class UAbilitySystemComponent;
class UAegisAttributeSet_Vitals;
class UAegisVitalsTuning;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisDummyDamagedSignature, const FAegisDamageResult&, Result);

UCLASS()
class AEGISGAMEPLAY_API AAegisTrainingDummy : public AActor, public IAbilitySystemInterface, public IAegisCombatant
{
	GENERATED_BODY()

public:
	AAegisTrainingDummy();

	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override { return AbilitySystem; }
	virtual const UAegisVitalsTuning* GetVitalsTuning() const override { return VitalsTuning; }
	virtual void HandleDamageResult(const FAegisDamageResult& Result) override;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Dummy") void ResetVitals();
	UFUNCTION(BlueprintPure, Category = "Aegis|Dummy") float GetHealth() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Dummy") float GetTotalDamage() const { return TotalDamage; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Dummy") float GetLastDamage() const { return LastDamage; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Dummy") int32 GetHitCount() const { return HitCount; }
	/** Clears the counters above (not the health). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Dummy") void ClearStats();

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Dummy") FAegisDummyDamagedSignature OnDamaged;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Dummy") TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Dummy") TObjectPtr<UStaticMeshComponent> Head;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|GAS") TObjectPtr<UAbilitySystemComponent> AbilitySystem;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|GAS") TObjectPtr<UAegisAttributeSet_Vitals> VitalsSet;

	/** DA_Vitals_TrainingDummy. */
	UPROPERTY(EditAnywhere, Category = "Aegis|Dummy") TObjectPtr<UAegisVitalsTuning> VitalsTuning;

	/** Not in GDD: seconds before a "dead" dummy is full again. */
	UPROPERTY(EditAnywhere, Category = "Aegis|Dummy", meta = (ClampMin = "0", Units = "s")) float ResetDelay = 1.f;

private:
	float TotalDamage = 0.f;
	float LastDamage = 0.f;
	int32 HitCount = 0;
	FTimerHandle ResetTimer;
};
