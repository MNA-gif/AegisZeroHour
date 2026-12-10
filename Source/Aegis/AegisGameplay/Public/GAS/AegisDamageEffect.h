// GDD §16.2 M0 step 4 · damage GameplayEffect
// Instant effect that adds the SetByCaller.Damage magnitude to Vitals.IncomingDamage.
// GE_Damage (Blueprint child) is the asset designers use; it keeps this setup.

#pragma once

#include "CoreMinimal.h"
#include "GameplayEffect.h"
#include "AegisDamageEffect.generated.h"

UCLASS()
class AEGISGAMEPLAY_API UAegisDamageEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UAegisDamageEffect();
};
