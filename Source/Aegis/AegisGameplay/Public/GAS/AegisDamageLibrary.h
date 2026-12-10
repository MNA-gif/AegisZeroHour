// GDD §4.4 Damage model · the one way gameplay code deals damage (weapons, shock wave, enemies)

#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AegisDamageLibrary.generated.h"

class UGameplayEffect;

UCLASS()
class AEGISGAMEPLAY_API UAegisDamageLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Applies Amount damage to Target through its ability system (armor / health split happens in the Vitals set).
	 * DamageEffect defaults to UAegisDamageEffect. Returns false if the target has no ability system.
	 * bHeadshot adds the Damage.Headshot tag (read back as FAegisDamageResult::bHeadshot).
	 */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Damage", meta = (DefaultToSelf = "Instigator"))
	static bool ApplyDamage(AActor* Instigator, AActor* Target, float Amount, FGameplayTag DamageType, TSubclassOf<UGameplayEffect> DamageEffect = nullptr, bool bHeadshot = false);
};
