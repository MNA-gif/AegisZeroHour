// GDD §4.9 Stealth takedown

#include "Abilities/GA_StealthTakedown.h"
#include "AegisPlayerCharacter.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Data/AegisCombatTuning.h"
#include "Components/SkeletalMeshComponent.h"
#include "HAL/IConsoleManager.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisFeelTuning.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisFPRigComponent.h"
#include "AegisGameplayTags.h"
#include "Abilities/AbilityTask_WaitOwnerTime.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

static TAutoConsoleVariable<int32> CVarAegisTakedownForce(TEXT("aegis.Takedown.Force"), -1,
	TEXT("Stealth takedown to play: -1 = random (never the same twice), 0.. = index in DA_FPRig Takedowns."));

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
		SavedControlRotation = PC->GetControlRotation();
		PC->SetIgnoreMoveInput(true);
		PC->SetIgnoreLookInput(true);
		bInputLocked = true;
	}
	Player->GetCharacterMovement()->StopMovementImmediately();

	// GDD §18.7: a first-person takedown (key data in DA_FPRig, Tools/Content/fp_glory_moves.py): glide up to its back, the
	// hands take hold of it, the body follows them and sinks down.
	UAegisFPRigComponent* Rig = Player->GetFPRig();
	const UAegisFPRigData* RigData = Rig && Rig->IsRigReady() ? Rig->GetRigData() : nullptr;
	const FAegisFPMove* Move = nullptr;
	const AAegisWeaponBase* Held = Player->GetWeaponInventory() ? Player->GetWeaponInventory()->GetCurrentWeapon() : nullptr;
	const bool bBlade = Held && Held->IsMelee() && Held->GetWeaponData()->Takedowns.Num() > 0;   // Not in GDD (Emrecan 22.12.2026)
	if (RigData && (bBlade || RigData->Takedowns.Num() > 0))
	{
		const TArray<FAegisFPMove>& Moves = bBlade ? Held->GetWeaponData()->Takedowns : RigData->Takedowns;
		const int32 Forced = CVarAegisTakedownForce.GetValueOnGameThread();
		int32 Index = Moves.IsValidIndex(Forced) ? Forced : FMath::RandRange(0, Moves.Num() - 1);
		if (Index == LastMove && Forced < 0) { Index = (Index + 1) % Moves.Num(); }
		LastMove = Index;
		Move = &Moves[Index];
	}
	const FVector Back = -Enemy->GetActorForwardVector().GetSafeNormal2D();
	const float Gap = Player->GetCapsuleComponent()->GetScaledCapsuleRadius() + Enemy->GetCapsuleComponent()->GetScaledCapsuleRadius() + Tuning->StealthTakedownStandOff;
	FVector Dest = Enemy->GetActorLocation() + Back * Gap;
	float ReachExtra = 0.f;
	const USkeletalMeshComponent* Mesh = Enemy->GetMesh();
	if (Move && Move->StandOff > 0.f && Mesh && Mesh->GetBoneIndex(Move->TargetBone) != INDEX_NONE)
	{
		const FVector Bone = Mesh->GetBoneLocation(Move->TargetBone);
		Dest = FVector(Bone.X, Bone.Y, 0.f) + Back * Move->StandOff;
		// Never inside the body.
		const FVector Center = Enemy->GetActorLocation();
		const float Flat = FVector::DotProduct(FVector(Dest.X - Center.X, Dest.Y - Center.Y, 0.f), Back);
		const float Need = Enemy->GetEnemyData() ? Enemy->GetEnemyData()->ExecutionEyeClearance : 54.f;
		if (Flat < Need) { ReachExtra = Need - Flat; Dest += Back * ReachExtra; }
	}
	Dest.Z = Player->GetActorLocation().Z;
	Enemy->SetExecutionFacing(-Back);
	const float Duration = Move ? Move->Duration : Tuning->StealthTakedownDuration;
	if (Move)
	{
		Player->StartExecutionMotion(Dest, FRotator(Move->LookPitch, (-Back).Rotation().Yaw, 0.f), Player->GetFeelTuning()->GloryKillLungeTime, Player->GetLastExecutionVariant(), true);
		if (AAegisWeaponBase* Weapon = Player->GetWeaponInventory() ? Player->GetWeaponInventory()->GetCurrentWeapon() : nullptr) { Weapon->CancelReload(); }
		Rig->PlayMove(*Move, Enemy, ReachExtra);
		Rig->OnMoveEvent.AddUniqueDynamic(this, &UGA_StealthTakedown::HandleRigEvent);
		bRigBound = true;
	}
	else
	{
		Player->SetActorLocation(Dest, false, nullptr, ETeleportType::TeleportPhysics);
		if (PC) { PC->SetControlRotation(FRotator(-10.f, (-Back).Rotation().Yaw, 0.f)); }
	}

	Player->OnStealthTakedownStarted.Broadcast(Enemy);
	TellWitnesses();

	UAbilityTask_WaitOwnerTime* Wait = UAbilityTask_WaitOwnerTime::WaitOwnerTime(this, Duration);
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

void UGA_StealthTakedown::HandleRigEvent(EAegisFPEvent Event, FName Bone, float Strength, AActor* /*EventTarget*/)
{
	AAegisEnemyBase* Enemy = Target.Get();
	if (!Player.IsValid() || !Enemy) { return; }
	if (Event == EAegisFPEvent::Strike)
	{
		// Quiet: a wound and a small jolt, no hit-stop and no flinch montage (the body is held).
		const USkeletalMeshComponent* Mesh = Enemy->GetMesh();
		const FVector At = Mesh && Mesh->GetBoneIndex(Bone) != INDEX_NONE ? Mesh->GetBoneLocation(Bone) : Enemy->GetActorLocation();
		if (Strength > 0.05f) { Enemy->SpawnWoundFX(At, (Player->GetActorLocation() - At).GetSafeNormal() + FVector(0.f, 0.f, 0.3f), Strength); }
		Player->AddCameraShake(Player->GetFeelTuning()->GloryKillShake * 0.35f);
	}
	else if (Event == EAegisFPEvent::Gore)
	{
		// The greatsword takes the head off (quiet: the piece only drops).
		Enemy->SeverLimb(Bone, (Player->GetActorRightVector() + FVector(0.f, 0.f, 0.4f)).GetSafeNormal(), Strength);
		Player->AddCameraShake(Player->GetFeelTuning()->GloryKillShake * 0.35f);
	}
	else if (Event == EAegisFPEvent::Kill)
	{
		KillTarget();
	}
}

void UGA_StealthTakedown::KillTarget()
{
	AAegisEnemyBase* Enemy = Target.Get();
	if (!Enemy || !Player.IsValid() || bKilled) { return; }
	TellWitnesses();
	bKilled = true;
	Enemy->FinishStealthTakedown(Player.Get());
	Player->OnStealthTakedown.Broadcast(Enemy);
}

void UGA_StealthTakedown::UnbindRig()
{
	if (bRigBound && Player.IsValid() && Player->GetFPRig()) { Player->GetFPRig()->OnMoveEvent.RemoveDynamic(this, &UGA_StealthTakedown::HandleRigEvent); }
	bRigBound = false;
}

void UGA_StealthTakedown::HandleFinished()
{
	KillTarget();   // a move without a Kill event: it dies at the end
	EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, false);
}

void UGA_StealthTakedown::EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled)
{
	const bool bAnimated = bRigBound;
	UnbindRig();
	if (!bKilled)
	{
		if (bAnimated && Player.IsValid() && Player->GetFPRig()) { Player->GetFPRig()->StopMove(); }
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
			if (bAnimated) { Player->StartControlBlend(FRotator(0.f, SavedControlRotation.Yaw, 0.f), Player->GetFeelTuning()->GloryKillBlendBack); }
		}
		bInputLocked = false;
	}
	Target.Reset();
	Super::EndAbility(Handle, ActorInfo, ActivationInfo, bReplicateEndAbility, bWasCancelled);
}
