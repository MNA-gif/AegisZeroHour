// GDD §4.8 Glory Kill · UGA_GloryKill (GDD §14.3)
// Placeholder "animation" for M0: the player snaps in front of the staggered enemy, looks at it, input is locked and the
// player is invulnerable (State.Invulnerable.Execution) for GloryKillDuration, then the enemy dies.
// The 3 directions x 3 variations animation set and the 0.15 s camera blend arrive with the art (M2).

#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "Data/AegisFPRigData.h"
#include "GA_GloryKill.generated.h"

class AAegisEnemyBase;
class AAegisPlayerCharacter;

UCLASS()
class AEGISGAMEPLAY_API UGA_GloryKill : public UGameplayAbility
{
	GENERATED_BODY()

public:
	UGA_GloryKill();

	/** Nearest glory-killable enemy within GloryKillRange of the player, or null. */
	static AAegisEnemyBase* FindTarget(const AAegisPlayerCharacter* Player);

	virtual bool CanActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayTagContainer* SourceTags = nullptr, const FGameplayTagContainer* TargetTags = nullptr,
		FGameplayTagContainer* OptionalRelevantTags = nullptr) const override;

	virtual void ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData) override;

	virtual void EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
		const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled) override;

private:
	UFUNCTION() void HandleFinished();
	UFUNCTION() void HandleStrike();
	/** Events of the animated move (FP rig): Strike = a blow, Gore = a limb / the head comes off, Kill = the enemy dies. */
	UFUNCTION() void HandleRigEvent(EAegisFPEvent Event, FName Bone, float Strength, AActor* EventTarget);
	void KillTarget();
	void UnbindRig();

	TWeakObjectPtr<AAegisEnemyBase> Target;
	TWeakObjectPtr<AAegisPlayerCharacter> Player;
	FRotator SavedControlRotation;
	bool bInputLocked = false;
	bool bKilled = false;
	bool bRigBound = false;
	/** The last two moves (index in DA_FPRig.GloryKills), newest last: they are out of the next draw (GDD 21.6). */
	TArray<int32> LastPlayed;
	/** Direction the blows travel (player -> enemy, flat). */
	FVector BlowDir = FVector::ForwardVector;
};
