// GDD §14.3 AAegisAIController, GDD §5.2 AI architecture, GDD §4.9 detection

#include "AegisAIController.h"
#include "AegisAI.h"
#include "AegisAttackTokenSubsystem.h"
#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisCombatTuning.h"
#include "Components/StateTreeAIComponent.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Enemies/AegisPatrolRoute.h"
#include "StateTree.h"
#include "DrawDebugHelpers.h"
#include "NavigationSystem.h"
#include "Data/AegisDetectionTuning.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavigationData.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"

bool AAegisAIController::bFreezeAll = false;

// GDD §14.6: detection cones and indicators. The cone has the sight range of this moment (shorter in the dark):
// green = meter empty, white = filling, yellow = suspicious, red = detected (with a line to the target); the meter
// value is written above the enemy.
static TAutoConsoleVariable<int32> CVarAegisShowDetection(
	TEXT("aegis.AI.ShowDetection"), 0,
	TEXT("aegis.AI.ShowDetection 0|1 - draw each enemy's sight cone and detection meter (green empty, white, yellow suspicious, red detected)."),
	ECVF_Cheat);

AAegisAIController::AAegisAIController()
{
	StateTreeAI = CreateDefaultSubobject<UStateTreeAIComponent>(TEXT("StateTreeAI"));
	StateTreeAI->SetStartLogicAutomatically(false);

	bAttachToPawn = true;
}

AAegisEnemyBase* AAegisAIController::GetEnemy() const
{
	return Cast<AAegisEnemyBase>(GetPawn());
}

void AAegisAIController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);

	AAegisEnemyBase* Enemy = GetEnemy();
	const UAegisEnemyData* Data = Enemy ? Enemy->GetEnemyData() : nullptr;
	if (!Data)
	{
		UE_LOG(LogAegisAI, Warning, TEXT("%s: possessed pawn has no UAegisEnemyData, AI stays idle."), *GetName());
		return;
	}

	if (UAegisDetectionComponent* Detection = Enemy->GetDetection())
	{
		Detection->OnAlarmStateChanged.AddUniqueDynamic(this, &AAegisAIController::HandleAlarmStateChanged);
	}

	Enemy->OnDamaged.AddUniqueDynamic(this, &AAegisAIController::HandleEnemyDamaged);
	Enemy->OnAlerted.AddUniqueDynamic(this, &AAegisAIController::HandleEnemyAlerted);
	if (AActor* Alerted = Enemy->GetAlertTarget())
	{
		SetTarget(Alerted);
	}

	PostLocation = Enemy->GetActorLocation();
	PostRotation = Enemy->GetActorRotation();
	PatrolStop = -1;
	bPatrolMoving = false;

	if (Data->StateTree)
	{
		StateTreeAI->SetStateTree(Data->StateTree);
		StateTreeAI->StartLogic();
	}
	else
	{
		UE_LOG(LogAegisAI, Warning, TEXT("%s: %s has no StateTree."), *GetName(), *Data->GetName());
	}

	if (bFreezeAll)
	{
		SetFrozen(true);
	}
}

void AAegisAIController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateLedgeDrop();
	if (CVarAegisShowDetection.GetValueOnGameThread() == 0)
	{
		return;
	}
	const AAegisEnemyBase* MyPawn = GetEnemy();
	const UAegisDetectionComponent* Detection = MyPawn ? MyPawn->GetDetection() : nullptr;
	if (!Detection || !MyPawn->GetEnemyData() || MyPawn->IsDead())
	{
		return;
	}
	FVector Eye;
	FRotator EyeRotation;
	MyPawn->GetActorEyesViewPoint(Eye, EyeRotation);
	const bool bHasTarget = Target.IsValid();
	FColor Color = FColor::Green;
	switch (Detection->GetStage())
	{
	case EAegisDetectionStage::Noticing: Color = FColor::White; break;
	case EAegisDetectionStage::Suspicious: Color = FColor::Yellow; break;
	case EAegisDetectionStage::Detected: Color = FColor::Red; break;
	default: break;
	}
	const float HalfAngle = FMath::DegreesToRadians(MyPawn->GetEnemyData()->SightConeDegrees * 0.5f);
	DrawDebugCone(GetWorld(), Eye, MyPawn->GetActorForwardVector().GetSafeNormal2D(), Detection->GetSightRadiusNow(), HalfAngle, FMath::DegreesToRadians(10.f), 16, Color, false, -1.f, 0, 2.f);
	static const TCHAR* StateNames[] = { TEXT("Hidden"), TEXT("Suspicious"), TEXT("Search"), TEXT("Combat") };
	DrawDebugString(GetWorld(), Eye + FVector(0.f, 0.f, 60.f), FString::Printf(TEXT("%s %.0fs  %.0f%%  light %.1f  x%.1f"),
		StateNames[uint8(Detection->GetAlarmState())], Detection->GetAlarmTimeLeft(), Detection->GetMeter() * 100.f,
		Detection->GetLightLevelNow(), Detection->GetStanceMultiplierNow()), nullptr, Color, 0.f, true);
	if (bInvestigating)
	{
		DrawDebugLine(GetWorld(), MyPawn->GetActorLocation(), InvestigatePoint, FColor::Yellow, false, -1.f, 0, 1.f);
	}
	if (bHasTarget)
	{
		DrawDebugLine(GetWorld(), Eye, Target->GetActorLocation(), FColor::Red, false, -1.f, 0, 2.f);
	}
}

void AAegisAIController::OnUnPossess()
{
	ReleaseAttackToken();
	StateTreeAI->StopLogic(TEXT("Unpossessed"));
	ClearFocus(EAIFocusPriority::Gameplay);
	Super::OnUnPossess();
}

void AAegisAIController::SetTarget(AActor* NewTarget)
{
	if (Target.Get() == NewTarget)
	{
		return;
	}
	Target = NewTarget;
	if (NewTarget)
	{
		if (AAegisEnemyBase* Enemy = GetEnemy(); Enemy && Enemy->GetDetection())
		{
			Enemy->GetDetection()->MarkDetected(NewTarget);   // damage / arena alert: no meter needed
		}
		SetFocus(NewTarget);
		UE_LOG(LogAegisAI, Log, TEXT("%s target -> %s"), *GetNameSafe(GetPawn()), *NewTarget->GetName());
	}
	else
	{
		ClearFocus(EAIFocusPriority::Gameplay);
	}
}

void AAegisAIController::HandleAlarmStateChanged(EAegisAlarmState OldState, EAegisAlarmState NewState)
{
	bInvestigating = false;
	SearchWaitLeft = 0.f;
	if (NewState == EAegisAlarmState::Combat)
	{
		// GDD §4.9: full meter, a hit, an arena alert or the zone's alarm.
		const AAegisEnemyBase* Enemy = GetEnemy();
		AActor* Detected = Enemy && Enemy->GetDetection() ? Enemy->GetDetection()->GetDetectedActor() : nullptr;
		const APawn* DetectedPawn = Cast<APawn>(Detected);
		if (!Target.IsValid() && DetectedPawn && DetectedPawn->IsPlayerControlled())
		{
			SetTarget(Detected);
		}
		return;
	}
	if (OldState == EAegisAlarmState::Combat)
	{
		// 45 s without contact: the target is lost (GDD §4.9 Combat -> Search).
		SetTarget(nullptr);
		ReleaseAttackToken();
		StopMovement();
		UE_LOG(LogAegisAI, Log, TEXT("%s lost the target -> Search"), *GetNameSafe(GetPawn()));
	}
	else
	{
		StopMovement();
	}
}

void AAegisAIController::UpdateInvestigate(float DeltaSeconds)
{
	AAegisEnemyBase* Enemy = GetEnemy();
	UAegisDetectionComponent* Detection = Enemy ? Enemy->GetDetection() : nullptr;
	if (!Detection || bFrozen)
	{
		return;
	}
	const UAegisDetectionTuning* T = Detection->GetTuning();
	const EPathFollowingStatus::Type Status = GetMoveStatus();
	switch (Detection->GetAlarmState())
	{
	case EAegisAlarmState::Suspicious:
	{
		// Walk to the last sight / noise point; a newer stimulus moves the goal.
		const FVector Point = Detection->GetLastStimulusLocation();
		if (!bInvestigating || FVector::Dist2D(Point, InvestigatePoint) > T->InvestigateAcceptRadius)
		{
			InvestigatePoint = Point;
			bInvestigating = true;
			MoveToLocation(Point, T->InvestigateAcceptRadius, true, true, true, false);
		}
		break;
	}
	case EAegisAlarmState::Search:
	{
		// Walk random points around the search centre, standing a while at each.
		if (bInvestigating && Status == EPathFollowingStatus::Moving)
		{
			break;
		}
		if (bInvestigating)
		{
			bInvestigating = false;
			SearchWaitLeft = T->SearchPointWait;
		}
		SearchWaitLeft -= DeltaSeconds;
		if (SearchWaitLeft <= 0.f)
		{
			FVector Point;
			if (UNavigationSystemV1::K2_GetRandomReachablePointInRadius(this, Detection->GetSearchCenter(), Point, T->SearchRadius))
			{
				InvestigatePoint = Point;
				bInvestigating = true;
				MoveToLocation(Point, T->InvestigateAcceptRadius, true, true, true, false);
			}
			SearchWaitLeft = T->SearchPointWait;
		}
		break;
	}
	default:
		if (bInvestigating)
		{
			bInvestigating = false;
			StopMovement();
			bPatrolMoving = false;
			PatrolStop = -1;          // rejoin the route at the nearest stop
		}
		UpdatePatrol(DeltaSeconds, T);
		break;
	}
}

bool AAegisAIController::TryLedgeDrop(AActor* ChaseTarget, bool bMoveFailed)
{
	AAegisEnemyBase* Enemy = GetEnemy();
	const UAegisCombatTuning* T = Enemy ? Enemy->GetCombatTuning() : nullptr;
	UCharacterMovementComponent* Move = Enemy ? Enemy->GetCharacterMovement() : nullptr;
	if (!T || !Move || !ChaseTarget || !Move->IsMovingOnGround() || bFrozen)
	{
		return false;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now - LastLedgeDropTime < T->LedgeDropCooldown)
	{
		return false;
	}
	const FVector Feet = Enemy->GetActorLocation() - FVector(0.f, 0.f, Enemy->GetSimpleCollisionHalfHeight());
	const float Drop = Feet.Z - ChaseTarget->GetActorLocation().Z + ChaseTarget->GetSimpleCollisionHalfHeight();
	if (Drop < T->LedgeDropMinHeight || Drop > T->LedgeDropMaxHeight)
	{
		return false;
	}

	// Only from the end of a partial path: a full path means the navmesh has a way down already.
	const UPathFollowingComponent* PF = GetPathFollowingComponent();
	const FNavPathSharedPtr Path = PF ? PF->GetPath() : nullptr;
	const bool bPartial = Path.IsValid() && Path->IsValid() && Path->IsPartial();
	const bool bNoPath = bMoveFailed;              // no path at all (not even a partial one)
	if (!bPartial && !bNoPath)
	{
		return false;
	}
	if (bPartial && FVector::Dist2D(Path->GetEndLocation(), Enemy->GetActorLocation()) > T->LedgeDropEdgeRadius)
	{
		return false;   // still walking to the ledge
	}

	FVector Dir = ChaseTarget->GetActorLocation() - Enemy->GetActorLocation();
	Dir.Z = 0.f;
	if (!Dir.Normalize())
	{
		Dir = Enemy->GetActorForwardVector();
	}
	StopMovement();
	Enemy->SetActorRotation(Dir.Rotation());
	// Straight up first (a walkway rail would stop a sideways launch), the push toward the target comes near the top
	// of the jump in UpdateLedgeDrop.
	Enemy->LaunchCharacter(FVector(0.f, 0.f, T->LedgeDropUpSpeed), true, true);
	PendingDropDir = Dir;
	bDropPending = true;
	LastLedgeDropTime = Now;
	++LedgeDrops;
	UE_LOG(LogAegisAI, Verbose, TEXT("%s: ledge drop %.0f cm toward %s"), *Enemy->GetName(), Drop, *ChaseTarget->GetName());
	return true;
}

void AAegisAIController::UpdateLedgeDrop()
{
	if (!bDropPending)
	{
		return;
	}
	AAegisEnemyBase* Enemy = GetEnemy();
	const UAegisCombatTuning* T = Enemy ? Enemy->GetCombatTuning() : nullptr;
	UCharacterMovementComponent* Move = Enemy ? Enemy->GetCharacterMovement() : nullptr;
	if (!T || !Move || Enemy->IsDead())
	{
		bDropPending = false;
		return;
	}
	if (!Move->IsFalling())
	{
		// Landed again before the push (or the launch has not left the ground yet in this frame).
		if (GetWorld()->GetTimeSeconds() - LastLedgeDropTime > 0.2f)
		{
			bDropPending = false;
		}
		return;
	}
	if (Move->Velocity.Z < T->LedgeDropPushBelowUpSpeed)
	{
		Move->Velocity.X = PendingDropDir.X * T->LedgeDropForwardSpeed;
		Move->Velocity.Y = PendingDropDir.Y * T->LedgeDropForwardSpeed;
		bDropPending = false;
	}
}

void AAegisAIController::UpdatePatrol(float DeltaSeconds, const UAegisDetectionTuning* T)
{
	AAegisEnemyBase* Enemy = GetEnemy();
	const AAegisPatrolRoute* Route = Enemy ? Enemy->PatrolRoute.Get() : nullptr;
	const EPathFollowingStatus::Type Status = GetMoveStatus();

	if (!Route || Route->GetNumStops() == 0)
	{
		// No route: stand at the post; after a search walk back there and face the old way.
		if (bReturningToPost)
		{
			if (Status != EPathFollowingStatus::Moving)
			{
				bReturningToPost = false;
				Enemy->SetActorRotation(PostRotation);
			}
		}
		else if (Enemy && FVector::Dist2D(Enemy->GetActorLocation(), PostLocation) > T->ReturnToPostDistance)
		{
			bReturningToPost = true;
			MoveToLocation(PostLocation, T->InvestigateAcceptRadius, true, true, true, false);
		}
		return;
	}

	if (PatrolStop < 0)
	{
		PatrolStop = Route->FindNearestStop(Enemy->GetActorLocation());
		bPatrolMoving = true;
		MoveToLocation(Route->GetStop(PatrolStop), T->InvestigateAcceptRadius, true, true, true, false);
		return;
	}
	if (bPatrolMoving)
	{
		if (Status == EPathFollowingStatus::Moving)
		{
			return;
		}
		bPatrolMoving = false;
		++PatrolStopsReached;
		PatrolWaitLeft = T->PatrolStopWait;
	}
	PatrolWaitLeft -= DeltaSeconds;
	if (PatrolWaitLeft <= 0.f)
	{
		PatrolStop = Route->GetNextStop(PatrolStop, PatrolDirection);
		bPatrolMoving = true;
		MoveToLocation(Route->GetStop(PatrolStop), T->InvestigateAcceptRadius, true, true, true, false);
	}
}

void AAegisAIController::HandleEnemyDamaged(const FAegisDamageResult& Result)
{
	// Shot from behind or out of sight: turn to the attacker (a killing shot alarms nobody by itself, GDD §4.9 stealth).
	const APawn* Attacker = Cast<APawn>(Result.Instigator);
	if (!Result.bKilled && !Target.IsValid() && Attacker && Attacker->IsPlayerControlled())
	{
		SetTarget(Result.Instigator);
	}
}

void AAegisAIController::HandleEnemyAlerted(AActor* AlertTarget)
{
	// Arena spawns know where the player is (GDD §5.2 AI Director).
	if (!Target.IsValid() && AlertTarget)
	{
		SetTarget(AlertTarget);
	}
}

static int32 AegisMaxMelee(const AAegisEnemyBase* Enemy)
{
	const UAegisCombatTuning* Tuning = Enemy ? Enemy->GetCombatTuning() : nullptr;
	return Tuning ? Tuning->MaxMeleeAttackers : GetDefault<UAegisCombatTuning>()->MaxMeleeAttackers;
}

bool AAegisAIController::TryAcquireMeleeToken()
{
	UAegisAttackTokenSubsystem* Tokens = GetWorld()->GetSubsystem<UAegisAttackTokenSubsystem>();
	return Tokens && Tokens->TryAcquire(EAegisAttackToken::Melee, this, AegisMaxMelee(GetEnemy()));
}

bool AAegisAIController::CanAcquireMeleeToken() const
{
	const UAegisAttackTokenSubsystem* Tokens = GetWorld()->GetSubsystem<UAegisAttackTokenSubsystem>();
	return Tokens && Tokens->CanAcquire(EAegisAttackToken::Melee, this, AegisMaxMelee(GetEnemy()));
}

static int32 AegisMaxRanged(const AAegisEnemyBase* Enemy)
{
	const UAegisCombatTuning* Tuning = Enemy ? Enemy->GetCombatTuning() : nullptr;
	return Tuning ? Tuning->MaxRangedAttackers : GetDefault<UAegisCombatTuning>()->MaxRangedAttackers;
}

bool AAegisAIController::TryAcquireRangedToken()
{
	UAegisAttackTokenSubsystem* Tokens = GetWorld()->GetSubsystem<UAegisAttackTokenSubsystem>();
	return Tokens && Tokens->TryAcquire(EAegisAttackToken::Ranged, this, AegisMaxRanged(GetEnemy()));
}

bool AAegisAIController::CanAcquireRangedToken() const
{
	const UAegisAttackTokenSubsystem* Tokens = GetWorld()->GetSubsystem<UAegisAttackTokenSubsystem>();
	return Tokens && Tokens->CanAcquire(EAegisAttackToken::Ranged, this, AegisMaxRanged(GetEnemy()));
}

bool AAegisAIController::HasAttackToken() const
{
	const UAegisAttackTokenSubsystem* Tokens = GetWorld() ? GetWorld()->GetSubsystem<UAegisAttackTokenSubsystem>() : nullptr;
	return Tokens && Tokens->HasToken(this);
}

void AAegisAIController::ReleaseAttackToken()
{
	if (UAegisAttackTokenSubsystem* Tokens = GetWorld() ? GetWorld()->GetSubsystem<UAegisAttackTokenSubsystem>() : nullptr)
	{
		Tokens->Release(this);
	}
}

void AAegisAIController::SetFrozen(bool bFreeze)
{
	if (bFrozen == bFreeze)
	{
		return;
	}
	bFrozen = bFreeze;

	if (bFreeze)
	{
		StopMovement();
		StateTreeAI->PauseLogic(TEXT("aegis.AI.Freeze"));
	}
	else
	{
		StateTreeAI->ResumeLogic(TEXT("aegis.AI.Freeze"));
	}
	if (APawn* ControlledPawn = GetPawn())
	{
		// Also stops the enemy's own clock (attack telegraph, stagger timers).
		ControlledPawn->CustomTimeDilation = bFreeze ? 0.f : 1.f;
	}
}
