// GDD §4.5 Chrono-Reflex

#include "Abilities/GA_ChronoReflex.h"
#include "Combat/AegisChronoComponent.h"
#include "AegisGameplayTags.h"

UGA_ChronoReflex::UGA_ChronoReflex()
{
	InstancingPolicy = EGameplayAbilityInstancingPolicy::InstancedPerActor;
	// No Chrono during a glory kill (input is locked there anyway).
	ActivationBlockedTags.AddTag(AegisTags::State_Invulnerable_Execution);
}

UAegisChronoComponent* UGA_ChronoReflex::FindChrono(const FGameplayAbilityActorInfo* ActorInfo)
{
	const AActor* Avatar = ActorInfo ? ActorInfo->AvatarActor.Get() : nullptr;
	return Avatar ? Avatar->FindComponentByClass<UAegisChronoComponent>() : nullptr;
}

bool UGA_ChronoReflex::CanActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayTagContainer* SourceTags, const FGameplayTagContainer* TargetTags, FGameplayTagContainer* OptionalRelevantTags) const
{
	if (!Super::CanActivateAbility(Handle, ActorInfo, SourceTags, TargetTags, OptionalRelevantTags))
	{
		return false;
	}
	const UAegisChronoComponent* Comp = FindChrono(ActorInfo);
	return Comp && Comp->CanStartChrono();
}

void UGA_ChronoReflex::ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData)
{
	UAegisChronoComponent* Comp = FindChrono(ActorInfo);
	if (!Comp || !CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
		return;
	}

	Chrono = Comp;
	Comp->OnChronoEnded.AddDynamic(this, &UGA_ChronoReflex::HandleChronoEnded);
	if (!Comp->StartChrono())
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
	}
}

void UGA_ChronoReflex::HandleChronoEnded()
{
	EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, false);
}

void UGA_ChronoReflex::EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled)
{
	if (UAegisChronoComponent* Comp = Chrono.Get())
	{
		Comp->OnChronoEnded.RemoveDynamic(this, &UGA_ChronoReflex::HandleChronoEnded);
		// Cancelled from outside (e.g. CancelAllAbilities): switch the slow-motion off too.
		Comp->StopChrono();
	}
	Chrono.Reset();
	Super::EndAbility(Handle, ActorInfo, ActivationInfo, bReplicateEndAbility, bWasCancelled);
}
