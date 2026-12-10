// GDD §4.5 Chrono-Reflex · owner-clock wait

#include "Abilities/AbilityTask_WaitOwnerTime.h"

UAbilityTask_WaitOwnerTime::UAbilityTask_WaitOwnerTime(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	bTickingTask = true;
}

UAbilityTask_WaitOwnerTime* UAbilityTask_WaitOwnerTime::WaitOwnerTime(UGameplayAbility* OwningAbility, float Time)
{
	UAbilityTask_WaitOwnerTime* Task = NewAbilityTask<UAbilityTask_WaitOwnerTime>(OwningAbility);
	Task->Remaining = Time;
	return Task;
}

void UAbilityTask_WaitOwnerTime::TickTask(float DeltaTime)
{
	Super::TickTask(DeltaTime);
	Remaining -= DeltaTime;
	if (Remaining <= 0.f)
	{
		if (ShouldBroadcastAbilityTaskDelegates())
		{
			OnFinish.Broadcast();
		}
		EndTask();
	}
}
