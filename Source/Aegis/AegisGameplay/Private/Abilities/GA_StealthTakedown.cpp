// GDD §4.9 Stealth takedown

#include "Abilities/GA_StealthTakedown.h"
#include "AegisPlayerCharacter.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Data/AegisCombatTuning.h"
#include "AegisGameplayTags.h"
#include "Abilities/AbilityTask_WaitOwnerTime.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

UGA_StealthTakedown::UGA_StealthTakedown()
{
	InstancingPolicy = EGameplayAbilityInstancingPolicy::InstancedPerActor;
	// Same "busy in a finisher" state as the glory kill: input locked, not hurt (Not in GDD for the takedown).
	ActivationOwnedTags.AddTag(AegisTags::State_Invulnerable_Execution);
}

AAegisEnemyBase* UGA_StealthTakedown::FindTarget(const AAegisPlayerCharacter* InPlayer)
{
	const UAegisCombatTuning* Tuning = InPlayer ? InPlayer->GetCombatTuning() : nullptr;
	if (!Tuning || !InPlayer->GetWorld())
	{
		return nullptr;
	}
	const float RearCos = FMath::Cos(FMath::DegreesToRadians(Tuning->StealthTakedownRearAngle * 0.5f));
	AAegisEnemyBase* Best = nullptr;
	float BestDistSq = FMath::Square(Tuning->StealthTakedownRange);
	for (TActorIterator<AAegisEnemyBase> It(InPlayer->GetWorld()); It; ++It)
	{
		if (!It->CanBeTakenDown())
		{
			continue;
		}
		const FVector ToPlayer = InPlayer->GetActorLocation() - It->GetActorLocation();
		const float DistSq = ToPlayer.SizeSquared2D();
		if (DistSq > BestDistSq || FMath::Abs(ToPlayer.Z) > Tuning->StealthTakedownRange)
		{
			continue;
		}
		// GDD: from behind (inside the rear arc).
		if (FVector::DotProduct(-It->GetActorForwardVector().GetSafeNormal2D(), ToPlayer.GetSafeNormal2D()) < RearCos)
		{
			continue;
		}
		BestDistSq = DistSq;
		Best = *It;
	}
	return Best;
}

bool UGA_StealthTakedown::CanActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayTagContainer* SourceTags, const FGameplayTagContainer* TargetTags, FGameplayTagContainer* OptionalRelevantTags) const
{
	return Super::CanActivateAbility(Handle, ActorInfo, SourceTags, TargetTags, OptionalRelevantTags)
		&& FindTarget(Cast<AAegisPlayerCharacter>(ActorInfo->AvatarActor.Get())) != nullptr;
}

void UGA_StealthTakedown::ActivateAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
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
	Enemy->BeginStealthTakedown(Player.Get());

	APlayerController* PC = Cast<APlayerController>(Player->GetController());
	if (PC)
	{
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
		bInputLocked = true;
	}
	Player->GetCharacterMovement()->StopMovementImmediately();

	// Placeholder animation: step right behind the enemy and face its back.
	const FVector Back = -Enemy->GetActorForwardVector().GetSafeNormal2D();
	const float Gap = Player->GetCapsuleComponent()->GetScaledCapsuleRadius() + Enemy->GetCapsuleComponent()->GetScaledCapsuleRadius() + Tuning->StealthTakedownStandOff;
	FVector Dest = Enemy->GetActorLocation() + Back * Gap;
	Dest.Z = Player->GetActorLocation().Z;
	Player->SetActorLocation(Dest, false, nullptr, ETeleportType::TeleportPhysics);
	if (PC)
	{
		PC->SetControlRotation(FRotator(-10.f, (-Back).Rotation().Yaw, 0.f));
	}

	Player->OnStealthTakedownStarted.Broadcast(Enemy);
	TellWitnesses();

	UAbilityTask_WaitOwnerTime* Wait = UAbilityTask_WaitOwnerTime::WaitOwnerTime(this, Tuning->StealthTakedownDuration);
	Wait->OnFinish.AddDynamic(this, &UGA_StealthTakedown::HandleFinished);
	Wait->ReadyForActivation();
}

void UGA_StealthTakedown::TellWitnesses()
{
	const AAegisPlayerCharacter* P = Player.Get();
	AAegisEnemyBase* Victim = Target.Get();
	if (!P || !P->GetWorld())
	{
		return;
	}
	for (TActorIterator<AAegisEnemyBase> It(P->GetWorld()); It; ++It)
	{
		if (*It != Victim && !It->IsDead() && It->GetDetection())
		{
			It->GetDetection()->WitnessTakedown(P->GetActorLocation(), Victim);
		}
	}
}

void UGA_StealthTakedown::HandleFinished()
{
	AAegisEnemyBase* Enemy = Target.Get();
	if (Enemy && Player.IsValid())
	{
		TellWitnesses();
		Enemy->FinishStealthTakedown(Player.Get());
		bKilled = true;
		Player->OnStealthTakedown.Broadcast(Enemy);
	}
	EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, false);
}

void UGA_StealthTakedown::EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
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
		}
		bInputLocked = false;
	}
	Target.Reset();
	Super::EndAbility(Handle, ActorInfo, ActivationInfo, bReplicateEndAbility, bWasCancelled);
}
