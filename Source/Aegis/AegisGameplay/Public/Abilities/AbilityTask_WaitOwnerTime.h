// GDD §4.5 Chrono-Reflex · wait measured on the owner's clock instead of the world timer.
// UAbilityTask_WaitDelay runs on world time, so under Chrono (world 0.25) a 0.8 s glory kill took 3.2 real seconds.
// This task ticks with the ability system component, whose delta carries the owner's CustomTimeDilation
// (the player is compensated to real time during Chrono).

#pragma once

#include "CoreMinimal.h"
#include "Abilities/Tasks/AbilityTask.h"
#include "AbilityTask_WaitOwnerTime.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisWaitOwnerTimeSignature);

UCLASS()
class AEGISGAMEPLAY_API UAbilityTask_WaitOwnerTime : public UAbilityTask
{
	GENERATED_BODY()

public:
	UAbilityTask_WaitOwnerTime(const FObjectInitializer& ObjectInitializer);

	UPROPERTY(BlueprintAssignable) FAegisWaitOwnerTimeSignature OnFinish;

	UFUNCTION(BlueprintCallable, Category = "Ability|Tasks", meta = (HidePin = "OwningAbility", DefaultToSelf = "OwningAbility", BlueprintInternalUseOnly = "TRUE"))
	static UAbilityTask_WaitOwnerTime* WaitOwnerTime(UGameplayAbility* OwningAbility, float Time);

	virtual void TickTask(float DeltaTime) override;

private:
	float Remaining = 0.f;
};
