// GDD §4.8 Glory Kill

#include "Abilities/GA_GloryKill.h"
#include "AegisPlayerCharacter.h"
#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisCombatTuning.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "Data/AegisFeelTuning.h"
#include "Abilities/AbilityTask_WaitOwnerTime.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

UGA_GloryKill::UGA_GloryKill()
{
	InstancingPolicy = EGameplayAbilityInstancingPolicy::InstancedPerActor;
	// GDD §4.8: full invulnerability during the animation.
	ActivationOwnedTags.AddTag(AegisTags::State_Invulnerable_Execution);
}

AAegisEnemyBase* UGA_GloryKill::FindTarget(const AAegisPlayerCharacter* InPlayer)
{
	const UAegisCombatTuning* Tuning = InPlayer ? InPlayer->GetCombatTuning() : nullptr;
	if (!Tuning || !InPlayer->GetWorld())
	{
		return nullptr;
	}

	AAegisEnemyBase* Best = nullptr;
	float BestDistSq = FMath::Square(Tuning->GloryKillRange);
	for (TActorIterator<AAegisEnemyBase> It(InPlayer->GetWorld()); It; ++It)
	{
		if (!It->IsGloryKillable())
		{
			continue;
		}
		const float DistSq = FVector::DistSquared(It->GetActorLocation(), InPlayer->GetActorLocation());
		if (DistSq <= BestDistSq)
		{
			BestDistSq = DistSq;
			Best = *It;
		}
	}
	return Best;
}

bool UGA_GloryKill::CanActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayTagContainer* SourceTags, const FGameplayTagContainer* TargetTags, FGameplayTagContainer* OptionalRelevantTags) const
{
	if (!Super::CanActivateAbility(Handle, ActorInfo, SourceTags, TargetTags, OptionalRelevantTags))
	{
		return false;
	}
	return FindTarget(Cast<AAegisPlayerCharacter>(ActorInfo->AvatarActor.Get())) != nullptr;
}

void UGA_GloryKill::ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, const FGameplayEventData* TriggerEventData)
{
	bKilled = false;
	bInputLocked = false;
	Player = Cast<AAegisPlayerCharacter>(ActorInfo->AvatarActor.Get());
	AAegisEnemyBase* Enemy = FindTarget(Player.Get());

	if (!Player.IsValid() || !Enemy || !CommitAbility(Handle, ActorInfo, ActivationInfo))
	{
		EndAbility(Handle, ActorInfo, ActivationInfo, true, true);
		return;
	}

	Target = Enemy;
	const UAegisCombatTuning* Tuning = Player->GetCombatTuning();
	Enemy->BeginGloryKill(Player.Get());

	// Lock movement and look input for the animation.
	APlayerController* PC = Cast<APlayerController>(Player->GetController());
	if (PC)
	{
		SavedControlRotation = PC->GetControlRotation();
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
		bInputLocked = true;
	}
	Player->GetCharacterMovement()->StopMovementImmediately();

	// Placeholder animation: step in front of the enemy (from the side the player came from) and face it.
	FVector Away = (Player->GetActorLocation() - Enemy->GetActorLocation()).GetSafeNormal2D();
	if (Away.IsNearlyZero())
	{
		Away = Enemy->GetActorForwardVector();
	}
	const float Gap = Player->GetCapsuleComponent()->GetScaledCapsuleRadius() + Enemy->GetCapsuleComponent()->GetScaledCapsuleRadius() + Tuning->GloryKillStandOff;
	FVector Dest = Enemy->GetActorLocation() + Away * Gap;
	Dest.Z = Player->GetActorLocation().Z;
	// GDD §4.8 variants: front / back (player behind the enemy) / air (player in the air), two each, never the same twice in a row.
	const bool bAir = Player->GetCharacterMovement()->IsFalling();
	const bool bBehind = FVector::DotProduct(Enemy->GetActorForwardVector(), Away) < -0.3f;
	const int32 Base = bAir ? 2 : bBehind ? 1 : 0;
	int32 Variant = Base * 2;
	if (Player->GetLastExecutionVariant() == Variant)
	{
		Variant += 1;
	}
	const FRotator Look = (Enemy->GetActorLocation() - Dest).Rotation();
	Player->StartExecutionMotion(Dest, FRotator(-10.f, Look.Yaw, 0.f), Player->GetFeelTuning()->GloryKillLungeTime, Variant);

	Player->OnGloryKillStarted.Broadcast(Enemy);

	// Player clock: 0.8 real seconds also under Chrono-Reflex (GDD §4.5).
	UAbilityTask_WaitOwnerTime* Wait = UAbilityTask_WaitOwnerTime::WaitOwnerTime(this, Tuning->GloryKillDuration);
	Wait->OnFinish.AddDynamic(this, &UGA_GloryKill::HandleFinished);
	Wait->ReadyForActivation();

	// The killing blow lands a bit before the end (hit-stop, FOV punch, shake).
	UAbilityTask_WaitOwnerTime* Strike = UAbilityTask_WaitOwnerTime::WaitOwnerTime(this, Tuning->GloryKillDuration * Player->GetFeelTuning()->GloryKillStrikeAt);
	Strike->OnFinish.AddDynamic(this, &UGA_GloryKill::HandleStrike);
	Strike->ReadyForActivation();
}

void UGA_GloryKill::HandleStrike()
{
	if (Player.IsValid() && !bKilled)
	{
		Player->ExecutionStrike();
	}
}

void UGA_GloryKill::HandleFinished()
{
	AAegisEnemyBase* Enemy = Target.Get();
	if (Enemy && Player.IsValid())
	{
		Enemy->FinishGloryKill(Player.Get());
		bKilled = true;
		Player->OnGloryKill.Broadcast(Enemy);
	}
	EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, false);
}

void UGA_GloryKill::EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled)
{
	if (!bKilled)
	{
		if (AAegisEnemyBase* Enemy = Target.Get())
		{
			Enemy->AbortGloryKill();
		}
	}

	if (bInputLocked && Player.IsValid())
	{
		if (APlayerController* PC = Cast<APlayerController>(Player->GetController()))
		{
			PC->SetIgnoreMoveInput(false);
			PC->SetIgnoreLookInput(false);
			// GDD §4.8: back to the direction the player looked before (0.15 s blend arrives with the animations).
			if (Player.IsValid()) { Player->StartControlBlend(SavedControlRotation, Player->GetFeelTuning()->GloryKillBlendBack); }
		}
		bInputLocked = false;
	}

	Target.Reset();
	Super::EndAbility(Handle, ActorInfo, ActivationInfo, bReplicateEndAbility, bWasCancelled);
}
