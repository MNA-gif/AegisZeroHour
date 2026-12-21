// GDD §4.4 Health, armor and damage model

#include "GAS/AegisAttributeSet_Vitals.h"
#include "GAS/AegisCombatant.h"
#include "Data/AegisVitalsTuning.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "GameplayEffectExtension.h"

void UAegisAttributeSet_Vitals::PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue)
{
	Super::PreAttributeChange(Attribute, NewValue);

	if (Attribute == GetHealthAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.f, GetMaxHealth());
	}
	else if (Attribute == GetArmorAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.f, GetMaxArmor());
	}
}

void UAegisAttributeSet_Vitals::PostGameplayEffectExecute(const FGameplayEffectModCallbackData& Data)
{
	Super::PostGameplayEffectExecute(Data);

	if (Data.EvaluatedData.Attribute == GetIncomingDamageAttribute())
	{
		ResolveDamage(Data);
	}
	else if (Data.EvaluatedData.Attribute == GetHealthAttribute())
	{
		SetHealth(FMath::Clamp(GetHealth(), 0.f, GetMaxHealth()));   // Bio-Gel pickups etc.
	}
	else if (Data.EvaluatedData.Attribute == GetArmorAttribute())
	{
		SetArmor(FMath::Clamp(GetArmor(), 0.f, GetMaxArmor()));     // Armor nano shards
	}
}

static int32 AegisPlatesFor(float ArmorValue, float PlateSize)
{
	return PlateSize > 0.f ? FMath::CeilToInt(ArmorValue / PlateSize - KINDA_SMALL_NUMBER) : 0;
}

void UAegisAttributeSet_Vitals::ResolveDamage(const FGameplayEffectModCallbackData& Data)
{
	const float Damage = GetIncomingDamage();
	SetIncomingDamage(0.f);
	if (Damage <= 0.f)
	{
		return;
	}

	UAbilitySystemComponent& TargetASC = Data.Target;
	IAegisCombatant* Combatant = Cast<IAegisCombatant>(TargetASC.GetAvatarActor());
	const UAegisVitalsTuning* Tuning = Combatant ? Combatant->GetVitalsTuning() : nullptr;

	FAegisDamageResult Result;
	Result.IncomingDamage = Damage;
	Result.Instigator = Data.EffectSpec.GetContext().GetInstigator();
	for (const FGameplayTag& Tag : Data.EffectSpec.GetDynamicAssetTags())
	{
		if (Tag.MatchesTag(AegisTags::Damage_Type))
		{
			Result.DamageType = Tag;
			break;
		}
	}
	Result.bHeadshot = Data.EffectSpec.GetDynamicAssetTags().HasTagExact(AegisTags::Damage_Headshot);

	const float PlateSize = (Tuning && Tuning->ArmorPlateCount > 0) ? GetMaxArmor() / Tuning->ArmorPlateCount : 0.f;

	if (GetHealth() <= 0.f)
	{
		return;   // already dead
	}

	if (TargetASC.HasMatchingGameplayTag(AegisTags::State_Invulnerable))
	{
		Result.bBlocked = true;
		Result.PlatesLeft = AegisPlatesFor(GetArmor(), PlateSize);
		if (Combatant) { Combatant->HandleDamageResult(Result); }
		return;
	}

	// GDD §4.4: while there is armor, armor takes its share; what the armor cannot take goes to health.
	const float AbsorbShare = Tuning ? Tuning->ArmorAbsorbShare : 0.f;
	const float OldArmor = GetArmor();
	if (OldArmor > 0.f)
	{
		Result.ArmorDamage = FMath::Min(Damage * AbsorbShare, OldArmor);
	}
	Result.HealthDamage = Damage - Result.ArmorDamage;

	SetArmor(OldArmor - Result.ArmorDamage);
	// GDD §18.1.3: a lethal hit may put the player on the ground instead (Emre revives him).
	if (Combatant && GetHealth() - Result.HealthDamage <= 0.f && Combatant->TryPreventDeath(Result))
	{
		Result.HealthDamage = FMath::Max(0.f, GetHealth() - 1.f);
	}
	SetHealth(FMath::Clamp(GetHealth() - Result.HealthDamage, 0.f, GetMaxHealth()));

	Result.PlatesLeft = AegisPlatesFor(GetArmor(), PlateSize);
	Result.PlatesLost = FMath::Max(0, AegisPlatesFor(OldArmor, PlateSize) - Result.PlatesLeft);
	Result.bKilled = GetHealth() <= 0.f;

	if (Combatant)
	{
		Combatant->HandleDamageResult(Result);
	}
}
