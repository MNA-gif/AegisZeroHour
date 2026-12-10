// GDD §16.2 M0 step 4 · damage GameplayEffect

#include "GAS/AegisDamageEffect.h"
#include "GAS/AegisAttributeSet_Vitals.h"
#include "AegisGameplayTags.h"

UAegisDamageEffect::UAegisDamageEffect()
{
	DurationPolicy = EGameplayEffectDurationType::Instant;

	FSetByCallerFloat SetByCaller;
	SetByCaller.DataTag = AegisTags::SetByCaller_Damage;

	FGameplayModifierInfo Modifier;
	Modifier.Attribute = UAegisAttributeSet_Vitals::GetIncomingDamageAttribute();
	Modifier.ModifierOp = EGameplayModOp::Additive;
	Modifier.ModifierMagnitude = FGameplayEffectModifierMagnitude(SetByCaller);
	Modifiers.Add(Modifier);
}
