// GDD §4.5 Chrono-Reflex · UGA_ChronoReflex (GDD §14.3)
// Q (IA_Chrono) activates it when UAegisChronoComponent::CanStartChrono (>= 25 % bar, no cooldown).
// The ability lives as long as the slow-motion: it ends when the bar is empty or Q is pressed again (early cancel).
// State.Chrono.Active is set by the component, so the tag is right also when Chrono is started from a script.

#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "GA_ChronoReflex.generated.h"

class UAegisChronoComponent;

UCLASS()
class AEGISGAMEPLAY_API UGA_ChronoReflex : public UGameplayAbility
{
	GENERATED_BODY()

public:
	UGA_ChronoReflex();

	virtual bool CanActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayTagContainer* SourceTags = nullptr, const FGameplayTagContainer* TargetTags = nullptr,
		FGameplayTagContainer* OptionalRelevantTags = nullptr) const override;

	virtual void ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData) override;

	virtual void EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled) override;

private:
	static UAegisChronoComponent* FindChrono(const FGameplayAbilityActorInfo* ActorInfo);

	UFUNCTION() void HandleChronoEnded();

	TWeakObjectPtr<UAegisChronoComponent> Chrono;
};
