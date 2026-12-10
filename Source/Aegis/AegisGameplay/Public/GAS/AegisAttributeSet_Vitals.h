// GDD §14.3 Core classes · UAegisAttributeSet_Vitals (Health, MaxHealth, Armor, MaxArmor)
// GDD §4.4 Damage model: while there is armor, armor takes 70 % of a hit and health 30 %; armor overflow goes to health.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "AegisAttributeSet_Vitals.generated.h"

UCLASS()
class AEGISGAMEPLAY_API UAegisAttributeSet_Vitals : public UAttributeSet
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadOnly, Category = "Vitals") FGameplayAttributeData Health;
	ATTRIBUTE_ACCESSORS_BASIC(UAegisAttributeSet_Vitals, Health)

	UPROPERTY(BlueprintReadOnly, Category = "Vitals") FGameplayAttributeData MaxHealth;
	ATTRIBUTE_ACCESSORS_BASIC(UAegisAttributeSet_Vitals, MaxHealth)

	UPROPERTY(BlueprintReadOnly, Category = "Vitals") FGameplayAttributeData Armor;
	ATTRIBUTE_ACCESSORS_BASIC(UAegisAttributeSet_Vitals, Armor)

	UPROPERTY(BlueprintReadOnly, Category = "Vitals") FGameplayAttributeData MaxArmor;
	ATTRIBUTE_ACCESSORS_BASIC(UAegisAttributeSet_Vitals, MaxArmor)

	/** Meta attribute: damage effects add to it, PostGameplayEffectExecute splits it into armor and health. */
	UPROPERTY(BlueprintReadOnly, Category = "Vitals") FGameplayAttributeData IncomingDamage;
	ATTRIBUTE_ACCESSORS_BASIC(UAegisAttributeSet_Vitals, IncomingDamage)

	virtual void PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue) override;
	virtual void PostGameplayEffectExecute(const FGameplayEffectModCallbackData& Data) override;

private:
	void ResolveDamage(const FGameplayEffectModCallbackData& Data);
};
