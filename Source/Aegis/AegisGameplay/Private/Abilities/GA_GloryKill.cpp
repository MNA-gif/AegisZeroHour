// GDD §4.8 Glory Kill

#include "Abilities/GA_GloryKill.h"
#include "AegisPlayerCharacter.h"
#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisCombatTuning.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "Data/AegisFeelTuning.h"
#include "Abilities/AbilityTask_WaitOwnerTime.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Weapons/AegisFPRigComponent.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Kismet/GameplayStatics.h"
#include "HAL/IConsoleManager.h"

// Testing / screenshots: always play this animation (0..8 = direction * 3 + variation), -1 = choose.
static TAutoConsoleVariable<int32> CVarAegisGloryForce(TEXT("aegis.GloryKill.Force"), -1,
	TEXT("Glory kill animation to play: -1 = best for the approach, else the number in DA_FPRig.GloryKills (0..8 = direction * 3 + variation, 9.. = GDD 19.9: on the floor, limbs)."));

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

namespace
{
	// The memory of the last kill is one number: those of a blade in the hands count from here.
	constexpr int32 BladeKills = 100;

	int32 MoveDirection(const TArray<FAegisFPMove>& Kills, int32 Index)
	{
		const int32 D = Kills[Index].Direction;
		return D >= 0 ? D : Index / 3;
	}

	/** GDD §19.9: a body that is thrown down needs a fall animation, free space behind it and a floor to land on. */
	bool CanPlay(const FAegisFPMove& Move, const AAegisEnemyBase& Enemy, const FVector& Dir)
	{
		for (const FAegisFPEventKey& E : Move.Events)
		{
			if (E.Event == EAegisFPEvent::Fall && !Enemy.CanFallInExecution(E.Bone == TEXT("Face"))) { return false; }
		}
		if (Move.FloorRoom <= 0.f) { return true; }
		FCollisionQueryParams Params(SCENE_QUERY_STAT(GloryRoom), false, &Enemy);
		const FVector From = Enemy.GetActorLocation() - FVector(0.f, 0.f, 25.f);
		const FVector To = From + Dir.GetSafeNormal2D() * Move.FloorRoom;
		FHitResult Hit;
		if (Enemy.GetWorld()->SweepSingleByChannel(Hit, From, To, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(22.f), Params)) { return false; }
		const float Half = Enemy.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		return Enemy.GetWorld()->LineTraceSingleByChannel(Hit, To, To - FVector(0.f, 0.f, Half + 10.f), ECC_WorldStatic, Params);
	}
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

	// The player stays on the side it came from; the enemy turns to face it (front / air) or away (back).
	FVector Away = (Player->GetActorLocation() - Enemy->GetActorLocation()).GetSafeNormal2D();
	if (Away.IsNearlyZero())
	{
		Away = Enemy->GetActorForwardVector();
	}
	BlowDir = -Away;

	// GDD §4.8: 3 directions (front / back = player behind the enemy / air = player in the air) x 3 variations (wrist
	// blade, hydraulic fist, weapon stock); the best direction for the approach, a variation that is not the one just played.
	const bool bAir = Player->GetCharacterMovement()->IsFalling();
	const bool bBehind = FVector::DotProduct(Enemy->GetActorForwardVector(), Away) < -0.3f;
	int32 Dir = bAir ? 2 : bBehind ? 1 : 0;
	UAegisFPRigComponent* Rig = Player->GetFPRig();
	const UAegisFPRigData* RigData = Rig ? Rig->GetRigData() : nullptr;
	const FAegisFPMove* Move = nullptr;
	int32 Index = INDEX_NONE;
	if (RigData && Rig->IsRigReady())
	{
		// Not in GDD (Emrecan 22.12.2026): the greatsword has its own executions.
		const AAegisWeaponBase* Held = Player->GetWeaponInventory() ? Player->GetWeaponInventory()->GetCurrentWeapon() : nullptr;
		const bool bBlade = Held && Held->IsMelee() && Held->GetWeaponData()->GloryKills.Num() > 0;
		const TArray<FAegisFPMove>& Kills = bBlade ? Held->GetWeaponData()->GloryKills : RigData->GloryKills;
		const int32 First = bBlade ? BladeKills : 0;
		const int32 Forced = CVarAegisGloryForce.GetValueOnGameThread();
		if (Kills.IsValidIndex(Forced))
		{
			Index = Forced;
			Dir = MoveDirection(Kills, Forced);
		}
		else
		{
			TArray<int32> Options;
			for (int32 I = 0; I < Kills.Num(); ++I)
			{
				if (I + First != Player->GetLastExecutionVariant() && MoveDirection(Kills, I) == Dir && CanPlay(Kills[I], *Enemy, BlowDir))
				{
					Options.Add(I);
				}
			}
			Index = Options.Num() > 0 ? Options[FMath::RandRange(0, Options.Num() - 1)] : INDEX_NONE;
		}
		Move = Kills.IsValidIndex(Index) ? &Kills[Index] : nullptr;
		Index += Move ? First : 0;
	}
	Enemy->SetExecutionFacing(Dir == 1 ? -Away : Away);

	FVector Dest;
	const USkeletalMeshComponent* EnemyMesh = Enemy->GetMesh();
	if (Move && Move->StandOff > 0.f && EnemyMesh && EnemyMesh->GetBoneIndex(Move->TargetBone) != INDEX_NONE)
	{
		// The move is keyed for its target bone at StandOff from the eye: place the player from where that bone will be
		// once the body has turned to its execution facing (bodies lean differently: Kallari's head is far forward).
		const FVector BoneLocal = Enemy->GetActorTransform().InverseTransformPosition(Enemy->GetExecutionBonePoint(Move->TargetBone));
		const FVector Facing = Dir == 1 ? -Away : Away;
		const FVector Bone = Enemy->GetActorLocation() + FRotator(0.f, Facing.Rotation().Yaw, 0.f).RotateVector(BoneLocal);
		Dest = FVector(Bone.X, Bone.Y, Enemy->GetActorLocation().Z) + Away * Move->StandOff;
	}
	else
	{
		const float Gap = Player->GetCapsuleComponent()->GetScaledCapsuleRadius() + Enemy->GetCapsuleComponent()->GetScaledCapsuleRadius() + Tuning->GloryKillStandOff;
		Dest = Enemy->GetActorLocation() + Away * Gap;
	}
	// Never inside the body: keep the eye clear of the enemy's centre, the hands reach further instead.
	float ReachExtra = 0.f;
	if (Move && Enemy->GetEnemyData())
	{
		const FVector Center = Enemy->GetActorLocation();
		const float Flat = FVector::DotProduct(FVector(Dest.X - Center.X, Dest.Y - Center.Y, 0.f), Away.GetSafeNormal2D());
		const float Need = Enemy->GetEnemyData()->ExecutionEyeClearance;
		if (Flat < Need)
		{
			ReachExtra = Need - Flat;
			Dest += Away.GetSafeNormal2D() * ReachExtra;
		}
	}
	Dest.Z = Player->GetActorLocation().Z;
	if (bAir || Dir == 2)
	{
		// From the air the player comes down onto the enemy and ends on its floor.
		Dest.Z = Enemy->GetActorLocation().Z - Enemy->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()
			+ Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f;
	}
	const FRotator Look = (Enemy->GetActorLocation() - Dest).Rotation();
	const float Pitch = Move ? Move->LookPitch : -10.f;
	float Duration = Tuning->GloryKillDuration;
	if (Move)
	{
		Player->StartExecutionMotion(Dest, FRotator(Pitch, Look.Yaw, 0.f), Player->GetFeelTuning()->GloryKillLungeTime, Index, true);
		if (AAegisWeaponBase* Weapon = Player->GetWeaponInventory() ? Player->GetWeaponInventory()->GetCurrentWeapon() : nullptr)
		{
			Weapon->CancelReload();
		}
		Rig->PlayMove(*Move, Enemy, ReachExtra);
		Rig->OnMoveEvent.AddUniqueDynamic(this, &UGA_GloryKill::HandleRigEvent);
		bRigBound = true;
		Duration = Move->Duration;
	}
	else
	{
		// No arms rig: the old camera-only execution (two camera styles per direction).
		int32 Variant = Dir * 2;
		if (Player->GetLastExecutionVariant() == Variant)
		{
			Variant += 1;
		}
		Player->StartExecutionMotion(Dest, FRotator(Pitch, Look.Yaw, 0.f), Player->GetFeelTuning()->GloryKillLungeTime, Variant);
	}

	Player->OnGloryKillStarted.Broadcast(Enemy);

	// Player clock: 0.8 real seconds also under Chrono-Reflex (GDD §4.5).
	UAbilityTask_WaitOwnerTime* Wait = UAbilityTask_WaitOwnerTime::WaitOwnerTime(this, Duration);
	Wait->OnFinish.AddDynamic(this, &UGA_GloryKill::HandleFinished);
	Wait->ReadyForActivation();

	if (!Move)
	{
		// The killing blow lands a bit before the end (hit-stop, FOV punch, shake).
		UAbilityTask_WaitOwnerTime* Strike = UAbilityTask_WaitOwnerTime::WaitOwnerTime(this, Duration * Player->GetFeelTuning()->GloryKillStrikeAt);
		Strike->OnFinish.AddDynamic(this, &UGA_GloryKill::HandleStrike);
		Strike->ReadyForActivation();
	}
}

void UGA_GloryKill::HandleRigEvent(EAegisFPEvent Event, FName Bone, float Strength, AActor* /*EventTarget*/)
{
	AAegisEnemyBase* Enemy = Target.Get();
	if (!Player.IsValid() || !Enemy)
	{
		return;
	}
	if (Event != EAegisFPEvent::Sound && Event != EAegisFPEvent::Throw)
	{
		if (AAegisWeaponBase* Held = Player->GetWeaponInventory() ? Player->GetWeaponInventory()->GetCurrentWeapon() : nullptr) { Held->FlashBeam(); }
	}
	switch (Event)
	{
	case EAegisFPEvent::Strike:
		if (!bKilled)
		{
			Enemy->ReactToBlow(Bone, BlowDir, Strength);
		}
		Player->ExecutionBlow(Strength);
		break;
	case EAegisFPEvent::Gore:
	case EAegisFPEvent::Grab:
	{
		// The piece flies away from the player and up (a head pops up, an arm is torn off to the side).
		const FVector Fling = (BlowDir + FVector(0.f, 0.f, 0.6f)).GetSafeNormal();
		if (!Enemy->SeverLimb(Bone, Fling, Strength))
		{
			// Gore off / no piece: still a burst at the bone.
			const USkeletalMeshComponent* Mesh = Enemy->GetMesh();
			Enemy->SpawnWoundFX(Mesh && Mesh->GetBoneIndex(Bone) != INDEX_NONE ? Mesh->GetBoneLocation(Bone) : Enemy->GetActorLocation(), -BlowDir, Strength);
		}
		else if (Event == EAegisFPEvent::Grab && Player->GetFPRig())
		{
			Player->GetFPRig()->HoldPiece(Enemy->GetLastGib(), Bone);
		}
		Player->ExecutionBlow(Strength);
		break;
	}
	case EAegisFPEvent::Fall:
		Enemy->FallInExecution(Bone == TEXT("Face"), Strength);
		break;
	case EAegisFPEvent::Burst:
	{
		// GDD §19.9: crushed against the floor; the blood goes out flat to all sides.
		const FVector Side = (BlowDir * 0.5f + FVector(0.f, 0.f, -0.35f)).GetSafeNormal();
		Enemy->BurstHead(Side);
		Player->ExecutionBlow(Strength);
		break;
	}
	case EAegisFPEvent::Throw:
		if (UAegisFPRigComponent* Rig = Player->GetFPRig()) { Rig->ThrowPiece(); }
		break;
	case EAegisFPEvent::Kill:
		Player->ExecutionStrike();
		// GDD §19.9: a kick (Strength above 1) sends the body flying.
		if (Strength > 1.05f) { Enemy->SetKillBlow(BlowDir, 330.f * Strength, 110.f * Strength, false); }
		KillTarget();
		break;
	default:
		break;
	}
}

void UGA_GloryKill::KillTarget()
{
	AAegisEnemyBase* Enemy = Target.Get();
	if (Enemy && Player.IsValid() && !bKilled)
	{
		Enemy->FinishGloryKill(Player.Get());
		bKilled = true;
	}
}

void UGA_GloryKill::UnbindRig()
{
	if (bRigBound && Player.IsValid())
	{
		if (UAegisFPRigComponent* Rig = Player->GetFPRig())
		{
			Rig->OnMoveEvent.RemoveDynamic(this, &UGA_GloryKill::HandleRigEvent);
		}
	}
	bRigBound = false;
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
		KillTarget();   // a move without a Kill event: the enemy dies at the end
		Player->OnGloryKill.Broadcast(Enemy);
	}
	EndAbility(CurrentSpecHandle, CurrentActorInfo, CurrentActivationInfo, true, false);
}

void UGA_GloryKill::EndAbility(const FGameplayAbilitySpecHandle Handle, const FGameplayAbilityActorInfo* ActorInfo,
	const FGameplayAbilityActivationInfo ActivationInfo, bool bReplicateEndAbility, bool bWasCancelled)
{
	UnbindRig();
	if (!bKilled)
	{
		if (Player.IsValid() && Player->GetFPRig())
		{
			Player->GetFPRig()->StopMove();
		}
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
