// GDD §5.2 AI architecture · enemy StateTree nodes, GDD §5.1 ranged combat (Support / Glass Cannon), GDD §5.3 Ch1 Elite chain throw

#include "StateTree/AegisStateTreeNodes.h"
#include "AegisAIController.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisPerchPoint.h"
#include "EngineUtils.h"
#include "Data/AegisEnemyData.h"
#include "StateTreeExecutionContext.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavigationSystem.h"

namespace AegisST
{
	template <typename TNode>
	AAegisAIController* GetController(FStateTreeExecutionContext& Context, const TNode& Node)
	{
		return Cast<AAegisAIController>(Context.GetInstanceData(Node).AIController);
	}

	/** Controller with a living enemy pawn that is not frozen in a stagger; null otherwise. */
	static bool IsBusy(const AAegisAIController* C)
	{
		const AAegisEnemyBase* Enemy = C ? C->GetEnemy() : nullptr;
		return !Enemy || Enemy->IsDead() || Enemy->IsStaggered();
	}
}

// ---------------------------------------------------------------- Wait for target

EStateTreeRunStatus FAegisSTTask_WaitForTarget::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	AAegisAIController* C = AegisST::GetController(Context, *this);
	if (AegisST::IsBusy(C))
	{
		return EStateTreeRunStatus::Failed;
	}
	if (C->GetTarget())
	{
		return EStateTreeRunStatus::Succeeded;
	}
	C->UpdateInvestigate(DeltaTime);
	return EStateTreeRunStatus::Running;
}

// ---------------------------------------------------------------- Chase

EStateTreeRunStatus FAegisSTTask_ChaseTarget::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	AAegisAIController* C = AegisST::GetController(Context, *this);
	if (AegisST::IsBusy(C) || !C->GetTarget())
	{
		return EStateTreeRunStatus::Failed;
	}

	AAegisEnemyBase* Enemy = C->GetEnemy();
	const UAegisEnemyData* Data = Enemy->GetEnemyData();
	AActor* Target = C->GetTarget();
	const float Dist = FVector::Dist(Target->GetActorLocation(), Enemy->GetActorLocation());

	// GDD §5.3 Ch1 Elite: throw the chain from mid range (needs a ranged attack token, GDD §5.2).
	if (Enemy->IsChaining())
	{
		C->StopMovement();
		return EStateTreeRunStatus::Running;
	}
	if (C->HasAttackToken())
	{
		C->ReleaseAttackToken();   // the token of a finished chain throw
	}
	if (Data->bChainPull && Dist >= Data->ChainMinRange && Dist <= Data->ChainMaxRange && Enemy->CanStartChain()
		&& C->LineOfSightTo(Target) && C->TryAcquireRangedToken())
	{
		C->StopMovement();
		if (Enemy->StartChain(Target))
		{
			return EStateTreeRunStatus::Running;
		}
		C->ReleaseAttackToken();
	}

	if (Dist <= Data->AttackRange)
	{
		C->StopMovement();
		// GDD §5.2: only token holders attack; the others wait in place.
		return C->TryAcquireMeleeToken() ? EStateTreeRunStatus::Succeeded : EStateTreeRunStatus::Running;
	}

	if (Dist <= Data->HoldDistance && !C->CanAcquireMeleeToken())
	{
		C->StopMovement();
		return EStateTreeRunStatus::Running;
	}

	bool bMoveFailed = false;
	if (C->GetMoveStatus() != EPathFollowingStatus::Moving)
	{
		bMoveFailed = C->MoveToActor(Target, Data->AttackRange * 0.5f, /*bStopOnOverlap*/ true, /*bUsePathfinding*/ true,
		                             /*bCanStrafe*/ true) == EPathFollowingRequestResult::Failed;
	}
	// On a ledge with no way down on the navmesh (partial path / no path) and the target below: jump down.
	C->TryLedgeDrop(Target, bMoveFailed);
	return EStateTreeRunStatus::Running;
}

void FAegisSTTask_ChaseTarget::ExitState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const
{
	if (AAegisAIController* C = AegisST::GetController(Context, *this))
	{
		if (AAegisEnemyBase* Enemy = C->GetEnemy(); Enemy && Enemy->IsChaining())
		{
			Enemy->CancelChain();
			C->ReleaseAttackToken();
		}
		C->StopMovement();
	}
}

// ---------------------------------------------------------------- Melee attack

EStateTreeRunStatus FAegisSTTask_MeleeAttack::EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const
{
	AAegisAIController* C = AegisST::GetController(Context, *this);
	if (AegisST::IsBusy(C) || !C->GetTarget())
	{
		return EStateTreeRunStatus::Failed;
	}
	return C->GetEnemy()->StartAttack(C->GetTarget()) ? EStateTreeRunStatus::Running : EStateTreeRunStatus::Failed;
}

EStateTreeRunStatus FAegisSTTask_MeleeAttack::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	const AAegisAIController* C = AegisST::GetController(Context, *this);
	if (AegisST::IsBusy(C))
	{
		return EStateTreeRunStatus::Failed;
	}
	return C->GetEnemy()->IsAttacking() ? EStateTreeRunStatus::Running : EStateTreeRunStatus::Succeeded;
}

void FAegisSTTask_MeleeAttack::ExitState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const
{
	if (AAegisAIController* C = AegisST::GetController(Context, *this))
	{
		if (AAegisEnemyBase* Enemy = C->GetEnemy())
		{
			Enemy->CancelAttack();
		}
		C->ReleaseAttackToken();
	}
}

// ---------------------------------------------------------------- Ranged combat (GDD §5.1, §5.2)

namespace AegisST
{
	/** A NavMesh point about Step cm away from the threat; tries straight away first, then turned to the sides. */
	static bool FindFleePoint(const UWorld* World, const FVector& From, const FVector& Threat, float Step, FVector& OutPoint)
	{
		const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(World);
		if (!Nav)
		{
			return false;
		}
		FVector Away = (From - Threat).GetSafeNormal2D();
		if (Away.IsNearlyZero())
		{
			Away = FVector::ForwardVector;
		}
		for (const float Yaw : { 0.f, 35.f, -35.f, 70.f, -70.f, 110.f, -110.f })
		{
			FNavLocation NavPoint;
			const FVector Wanted = From + Away.RotateAngleAxis(Yaw, FVector::UpVector) * Step;
			if (Nav->ProjectPointToNavigation(Wanted, NavPoint, FVector(200.f, 200.f, 300.f))
				&& FVector::DistSquared2D(NavPoint.Location, Threat) > FVector::DistSquared2D(From, Threat))
			{
				OutPoint = NavPoint.Location;
				return true;
			}
		}
		return false;
	}

	/** Not in GDD: standing on a perch = within this distance of it. */
	static constexpr float PerchArriveRadius = 120.f;

	static bool IsOnPerch(const AActor* Enemy, const AAegisPerchPoint* Perch)
	{
		const FVector Delta = Enemy->GetActorLocation() - Perch->GetActorLocation();
		return Delta.Size2D() <= PerchArriveRadius && FMath::Abs(Delta.Z) <= 200.f;
	}

	/** GDD §5.1 Glass Cannon: the highest free perch in reach that is far enough from the target and sees it. */
	static AAegisPerchPoint* FindPerch(const AAegisEnemyBase* Enemy, const AActor* Target, const AAegisPerchPoint* Skip)
	{
		const UAegisEnemyData* D = Enemy->GetEnemyData();
		UWorld* World = Enemy->GetWorld();
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisPerchSight), false, Target);
		for (TActorIterator<AAegisEnemyBase> It(World); It; ++It)
		{
			Params.AddIgnoredActor(*It);
		}
		AAegisPerchPoint* Best = nullptr;
		float BestHeight = -UE_BIG_NUMBER, BestDist = UE_BIG_NUMBER;
		for (TActorIterator<AAegisPerchPoint> It(World); It; ++It)
		{
			AAegisPerchPoint* Perch = *It;
			const FVector Spot = Perch->GetActorLocation();
			const float ToTarget = FVector::Dist(Spot, Target->GetActorLocation());
			const float ToEnemy = FVector::Dist(Spot, Enemy->GetActorLocation());
			if (Perch == Skip || !Perch->IsFreeFor(Enemy) || ToEnemy > D->PerchSearchRadius
				|| ToTarget < D->PerchMinTargetDistance || ToTarget > D->RangedMaxRange)
			{
				continue;
			}
			FHitResult Block;
			if (World->LineTraceSingleByChannel(Block, Perch->GetEyeLocation(), Target->GetActorLocation(), ECC_Visibility, Params))
			{
				continue;   // a wall between the perch and the target
			}
			// Higher first (50 cm steps), then the nearest.
			const float Height = FMath::RoundToFloat(Spot.Z / 50.f);
			if (Height > BestHeight || (Height == BestHeight && ToEnemy < BestDist))
			{
				Best = Perch;
				BestHeight = Height;
				BestDist = ToEnemy;
			}
		}
		return Best;
	}

	static void ReleasePerch(FAegisSTRangedCombatData& Data, const AAegisEnemyBase* Enemy)
	{
		if (AAegisPerchPoint* Perch = Data.Perch.Get())
		{
			Perch->Release(Enemy);
			Data.DroppedPerch = Perch;
		}
		Data.Perch.Reset();
		Data.PerchNoSight = 0.f;
	}
}

EStateTreeRunStatus FAegisSTTask_RangedCombat::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	FInstanceDataType& Data = Context.GetInstanceData(*this);
	AAegisAIController* C = Cast<AAegisAIController>(Data.AIController);
	if (AegisST::IsBusy(C) || !C->GetTarget())
	{
		return EStateTreeRunStatus::Failed;
	}
	AAegisEnemyBase* Enemy = C->GetEnemy();
	const UAegisEnemyData* EnemyData = Enemy->GetEnemyData();
	AActor* Target = C->GetTarget();
	const float Dist = FVector::Dist(Target->GetActorLocation(), Enemy->GetActorLocation());

	// The shot (telegraph + recovery) is over: give the token back so other shooters get a turn.
	if (Data.bShooting && !Enemy->IsAttacking())
	{
		Data.bShooting = false;
		C->ReleaseAttackToken();
	}

	// GDD §5.1: flees when the player comes close; fleeing beats shooting.
	// Not from a player on another floor (Ch4 plant 23.12.2026: a bomber on the mezzanine kept "fleeing" from the player under it).
	FVector FleePoint;
	const bool bSameFloor = FMath::Abs(Target->GetActorLocation().Z - Enemy->GetActorLocation().Z) < 250.f || C->LineOfSightTo(Target);
	// Already fleeing, or a place to flee to; in a corner it stands and shoots.
	const bool bFlee = EnemyData->FleeDistance > 0.f && Dist < EnemyData->FleeDistance && bSameFloor
		&& ((Data.bFleeing && C->GetMoveStatus() == EPathFollowingStatus::Moving)
			|| AegisST::FindFleePoint(C->GetWorld(), Enemy->GetActorLocation(), Target->GetActorLocation(), EnemyData->FleeStep, FleePoint));
	if (bFlee)
	{
		AegisST::ReleasePerch(Data, Enemy);
		if (Enemy->IsAttacking())
		{
			Enemy->CancelAttack();
			Data.bShooting = false;
			C->ReleaseAttackToken();
		}
		if (!Data.bFleeing || C->GetMoveStatus() != EPathFollowingStatus::Moving)
		{
			C->MoveToLocation(FleePoint, 50.f, /*bStopOnOverlap*/ true, /*bUsePathfinding*/ true, /*bProjectDestinationToNavigation*/ false, /*bCanStrafe*/ true);
			Data.bFleeing = true;
		}
		return EStateTreeRunStatus::Running;
	}
	if (Data.bFleeing)
	{
		if (C->GetMoveStatus() == EPathFollowingStatus::Moving)
		{
			return EStateTreeRunStatus::Running;   // finish the flight first
		}
		Data.bFleeing = false;
	}

	if (Enemy->IsAttacking())
	{
		return EStateTreeRunStatus::Running;
	}

	const bool bSees = C->LineOfSightTo(Target);

	// GDD §5.1 Glass Cannon: take a high point and shoot from there.
	if (EnemyData->bUsesPerches)
	{
		Data.PerchSearchCooldown -= DeltaTime;
		if (AAegisPerchPoint* Perch = Data.Perch.Get())
		{
			const bool bOn = AegisST::IsOnPerch(Enemy, Perch);
			Data.PerchNoSight = (bOn && !bSees) ? Data.PerchNoSight + DeltaTime : 0.f;
			if (!Perch->IsFreeFor(Enemy) || Data.PerchNoSight > EnemyData->PerchNoSightTime
				|| FVector::Dist(Perch->GetActorLocation(), Target->GetActorLocation()) < EnemyData->PerchMinTargetDistance)
			{
				AegisST::ReleasePerch(Data, Enemy);
			}
		}
		if (!Data.Perch.IsValid() && Data.PerchSearchCooldown <= 0.f)
		{
			Data.PerchSearchCooldown = 1.f;   // Not in GDD: look for a perch once a second
			if (AAegisPerchPoint* Found = AegisST::FindPerch(Enemy, Target, Data.DroppedPerch.Get()))
			{
				Found->Claim(Enemy);
				Data.Perch = Found;
				C->StopMovement();
			}
		}
		if (AAegisPerchPoint* Perch = Data.Perch.Get())
		{
			if (!AegisST::IsOnPerch(Enemy, Perch))
			{
				if (C->GetMoveStatus() != EPathFollowingStatus::Moving)
				{
					const EPathFollowingRequestResult::Type Move = C->MoveToLocation(Perch->GetActorLocation(), 50.f,
						/*bStopOnOverlap*/ false, /*bUsePathfinding*/ true, /*bProjectDestinationToNavigation*/ true, /*bCanStrafe*/ true);
					if (Move == EPathFollowingRequestResult::Failed)
					{
						AegisST::ReleasePerch(Data, Enemy);   // no path up there
					}
				}
				return EStateTreeRunStatus::Running;
			}
			if (C->GetMoveStatus() == EPathFollowingStatus::Moving)
			{
				C->StopMovement();
			}
			if (bSees && Dist <= EnemyData->RangedMaxRange && C->TryAcquireRangedToken())
			{
				if (Enemy->StartAttack(Target))
				{
					Data.bShooting = true;
				}
				else
				{
					C->ReleaseAttackToken();
				}
			}
			return EStateTreeRunStatus::Running;
		}
	}

	// Walk in until in sight and not much farther than PreferredRange (up to 25 % farther it holds and shoots).
	const float WantedRange = FMath::Min(EnemyData->PreferredRange, EnemyData->RangedMaxRange);
	const float HoldRange = FMath::Min(WantedRange * 1.25f, EnemyData->RangedMaxRange);
	if (!bSees || Dist > HoldRange)
	{
		if (C->GetMoveStatus() != EPathFollowingStatus::Moving)
		{
			C->MoveToActor(Target, bSees ? WantedRange * 0.9f : 100.f, /*bStopOnOverlap*/ true, /*bUsePathfinding*/ true, /*bCanStrafe*/ true);
		}
		return EStateTreeRunStatus::Running;
	}

	if (C->GetMoveStatus() == EPathFollowingStatus::Moving)
	{
		C->StopMovement();
	}
	// GDD §5.2: only token holders shoot; the others hold their spot.
	if (C->TryAcquireRangedToken())
	{
		if (Enemy->StartAttack(Target))
		{
			Data.bShooting = true;
		}
		else
		{
			C->ReleaseAttackToken();
		}
	}
	return EStateTreeRunStatus::Running;
}

void FAegisSTTask_RangedCombat::ExitState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const
{
	FInstanceDataType& Data = Context.GetInstanceData(*this);
	Data.bFleeing = false;
	Data.bShooting = false;
	if (AAegisAIController* C = Cast<AAegisAIController>(Data.AIController))
	{
		AegisST::ReleasePerch(Data, C->GetEnemy());
		Data.DroppedPerch.Reset();
		C->StopMovement();
		if (AAegisEnemyBase* Enemy = C->GetEnemy())
		{
			Enemy->CancelAttack();
		}
		C->ReleaseAttackToken();
	}
}

// ---------------------------------------------------------------- Staggered

EStateTreeRunStatus FAegisSTTask_Staggered::EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const
{
	if (AAegisAIController* C = AegisST::GetController(Context, *this))
	{
		C->StopMovement();
		C->ReleaseAttackToken();
	}
	return EStateTreeRunStatus::Running;
}

EStateTreeRunStatus FAegisSTTask_Staggered::Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const
{
	const AAegisAIController* C = AegisST::GetController(Context, *this);
	const AAegisEnemyBase* Enemy = C ? C->GetEnemy() : nullptr;
	if (!Enemy || Enemy->IsDead())
	{
		return EStateTreeRunStatus::Failed;
	}
	return Enemy->IsStaggered() ? EStateTreeRunStatus::Running : EStateTreeRunStatus::Succeeded;
}

// ---------------------------------------------------------------- Conditions

bool FAegisSTCondition_IsStaggered::TestCondition(FStateTreeExecutionContext& Context) const
{
	const AAegisAIController* C = AegisST::GetController(Context, *this);
	const AAegisEnemyBase* Enemy = C ? C->GetEnemy() : nullptr;
	const bool bStaggered = Enemy && Enemy->IsStaggered();
	return bStaggered != bInvert;
}

bool FAegisSTCondition_HasTarget::TestCondition(FStateTreeExecutionContext& Context) const
{
	const AAegisAIController* C = AegisST::GetController(Context, *this);
	const bool bHasTarget = C && C->GetTarget();
	return bHasTarget != bInvert;
}
