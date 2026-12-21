// GDD §4.9 Stealth takedown · UGA_StealthTakedown
// F behind an enemy (within 150 cm, inside its rear arc) that is not in Combat: a silent 1.2 s takedown, then the enemy
// dies (kill type StealthTakedown: its own loot and Chrono gain). No noise is reported. Every other enemy that sees the
// player during it becomes Suspicious (GDD: "other enemies in sight that see it become Suspicious").
// Placeholder "animation" like the glory kill: the player snaps behind the enemy, input is locked and the player has
// State.Invulnerable.Execution; the neck-break / knife animations come with the art (M2).

#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "Data/AegisFPRigData.h"
#include "GA_StealthTakedown.generated.h"

class AAegisEnemyBase;
class AAegisPlayerCharacter;

UCLASS()
class AEGISGAMEPLAY_API UGA_StealthTakedown : public UGameplayAbility
{
	GENERATED_BODY()

public:
	UGA_StealthTakedown();

	/** The nearest enemy the player can take down now, or null. */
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
	UFUNCTION() void HandleRigEvent(EAegisFPEvent Event, FName Bone, float Strength, AActor* EventTarget);
	void KillTarget();
	void UnbindRig();
	void TellWitnesses();

	TWeakObjectPtr<AAegisEnemyBase> Target;
	TWeakObjectPtr<AAegisPlayerCharacter> Player;
	bool bInputLocked = false;
	bool bKilled = false;
	bool bRigBound = false;
	FRotator SavedControlRotation = FRotator::ZeroRotator;
	int32 LastMove = INDEX_NONE;
};
