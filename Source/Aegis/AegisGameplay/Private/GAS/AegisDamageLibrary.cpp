// GDD §4.4 Damage model, GDD §5.1 Support bond damage resistance

#include "GAS/AegisDamageLibrary.h"
#include "Combat/AegisPlayerFreezeComponent.h"
#include "Data/AegisDifficultySubsystem.h"
#include "GAS/AegisDamageEffect.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "AegisPlayerCharacter.h"
#include "Data/AegisCombatTuning.h"
#include "Enemies/AegisEnemyBase.h"

bool UAegisDamageLibrary::ApplyDamage(AActor* Instigator, AActor* Target, float Amount, FGameplayTag DamageType, TSubclassOf<UGameplayEffect> DamageEffect, bool bHeadshot)
{
	UAbilitySystemComponent* TargetASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Target);
	if (!TargetASC || Amount <= 0.f)
	{
		return false;
	}
	if (UAegisPlayerFreezeComponent::BlocksDamage(Target)) { return false; }   // GDD 21.8: in the ice only the cold hurts

	if (!DamageEffect)
	{
		DamageEffect = UAegisDamageEffect::StaticClass();
	}

	FGameplayEffectContextHandle Context = TargetASC->MakeEffectContext();
	Context.AddInstigator(Instigator, Instigator);

	const FGameplayEffectSpecHandle Spec = TargetASC->MakeOutgoingSpec(DamageEffect, 1.f, Context);
	if (!Spec.IsValid())
	{
		return false;
	}

	// GDD §4.6: the player deals +40 % damage in Overdrive.
	const AAegisPlayerCharacter* PlayerInstigator = Cast<AAegisPlayerCharacter>(Instigator);
	const UAbilitySystemComponent* InstigatorASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Instigator);
	if (PlayerInstigator && PlayerInstigator->GetCombatTuning() && InstigatorASC && InstigatorASC->HasMatchingGameplayTag(AegisTags::State_Overdrive_Active))
	{
		Amount *= PlayerInstigator->GetCombatTuning()->OverdriveDamageMultiplier;
	}

	// GDD §4.15: the difficulty scales the damage the player takes.
	if (Cast<AAegisPlayerCharacter>(Target))
	{
		Amount *= UAegisDifficultySubsystem::GetCurrentData(Target)->DamageTakenMultiplier;
	}

	// GDD §5.1: an enemy bonded by a Support takes 30 % less damage.
	if (const AAegisEnemyBase* EnemyTarget = Cast<AAegisEnemyBase>(Target))
	{
		Amount *= EnemyTarget->GetDamageTakenMultiplierFrom(Instigator);
	}

	Spec.Data->SetSetByCallerMagnitude(AegisTags::SetByCaller_Damage, Amount);
	if (DamageType.IsValid())
	{
		Spec.Data->AddDynamicAssetTag(DamageType);
	}
	if (bHeadshot)
	{
		Spec.Data->AddDynamicAssetTag(AegisTags::Damage_Headshot);
	}

	TargetASC->ApplyGameplayEffectSpecToSelf(*Spec.Data.Get());
	return true;
}
