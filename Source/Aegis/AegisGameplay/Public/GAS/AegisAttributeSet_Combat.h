// GDD §14.3 Core classes · UAegisAttributeSet_Combat (ChronoEnergy, DashCharges, StyleScore)
// ChronoEnergy is the Chrono-Reflex bar in percent, 0..100 (GDD §4.5, filled from M0 step 7).
// DashCharges mirrors UAegisCharacterMovementComponent, which owns the dash (GDD §4.2).
// StyleScore is used by the chapter report (GDD §4.14).

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "AegisAttributeSet_Combat.generated.h"

UCLASS()
class AEGISGAMEPLAY_API UAegisAttributeSet_Combat : public UAttributeSet
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "Combat") FGameplayAttributeData ChronoEnergy;
	ATTRIBUTE_ACCESSORS_BASIC(UAegisAttributeSet_Combat, ChronoEnergy)

	UPROPERTY(BlueprintReadOnly, Category = "Combat") FGameplayAttributeData DashCharges;
	ATTRIBUTE_ACCESSORS_BASIC(UAegisAttributeSet_Combat, DashCharges)

	UPROPERTY(BlueprintReadOnly, Category = "Combat") FGameplayAttributeData StyleScore;
	ATTRIBUTE_ACCESSORS_BASIC(UAegisAttributeSet_Combat, StyleScore)

	virtual void PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue) override;
};
