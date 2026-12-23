// GDD §14.3 AAegisArenaDirector, GDD §5.2 AI Director, GDD §4.15 checkpoints (arena start / end), GDD §5.1 Elite limit per chapter

#include "Arena/AegisArenaDirector.h"
#include "Kismet/GameplayStatics.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Arena/AegisArenaDoor.h"
#include "Arena/AegisArenaSpawnPoint.h"
#include "Data/AegisArenaData.h"
#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisCombatTuning.h"
#include "Engine/CollisionProfile.h"
#include "AegisGameplay.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"

int32 UAegisArenaData::GetPointsFor(TSubclassOf<AAegisEnemyBase> EnemyClass) const
{
	const AAegisEnemyBase* CDO = EnemyClass ? EnemyClass->GetDefaultObject<AAegisEnemyBase>() : nullptr;
	return GetPointsForData(CDO ? CDO->GetEnemyData() : nullptr);
}

int32 UAegisArenaData::GetPointsForData(const UAegisEnemyData* EnemyData) const
{
	if (EnemyData)
	{
		if (const int32* Points = RolePoints.Find(EnemyData->GetDirectorRole()))
		{
			return FMath::Max(1, *Points);
		}
	}
	return FMath::Max(1, DefaultRolePoints);
}

AAegisArenaDirector::AAegisArenaDirector()
{
	PrimaryActorTick.bCanEverTick = true;

	StartVolume = CreateDefaultSubobject<UBoxComponent>(TEXT("StartVolume"));
	RootComponent = StartVolume;
	StartVolume->SetBoxExtent(FVector(500.f, 500.f, 200.f));
	StartVolume->SetCollisionProfileName(UCollisionProfile::DefaultProjectile_ProfileName);
	StartVolume->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	StartVolume->SetCollisionResponseToAllChannels(ECR_Ignore);
	StartVolume->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	StartVolume->SetGenerateOverlapEvents(true);
	StartVolume->ShapeColor = FColor(255, 120, 0);
}

void AAegisArenaDirector::BeginPlay()
{
	Super::BeginPlay();
	Stream.GenerateNewSeed();
	StartVolume->OnComponentBeginOverlap.AddUniqueDynamic(this, &AAegisArenaDirector::HandleStartOverlap);
	for (AAegisArenaDoor* Door : Doors)
	{
		if (Door)
		{
			Door->InitDoor(ArenaData);
		}
	}
	if (!ArenaData)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: no ArenaData, the arena will not start."), *GetName());
	}
}

void AAegisArenaDirector::HandleStartOverlap(UPrimitiveComponent* OverlappedComp, AActor* Other, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& Sweep)
{
	const APawn* Pawn = Cast<APawn>(Other);
	if (State == EAegisArenaState::Idle && Pawn && Pawn->IsPlayerControlled())
	{
		StartArena();
	}
}

void AAegisArenaDirector::StartArena()
{
	if (State != EAegisArenaState::Idle || !ArenaData || ArenaData->Waves.Num() == 0)
	{
		return;
	}
	ActivatedTime = GetWorld()->GetTimeSeconds();
	State = EAegisArenaState::Active;
	for (AAegisArenaDoor* Door : Doors)
	{
		if (Door)
		{
			Door->SetOpen(false);
		}
	}
	// GDD §4.15: checkpoint at the start of every arena (the save system comes in M1).
	UE_LOG(LogAegisGameplay, Log, TEXT("[Arena] %s started: %d waves, doors locked (checkpoint: arena start)"), *GetName(), ArenaData->Waves.Num());
	OnArenaStarted.Broadcast();
	BeginWave(0);
}

void AAegisArenaDirector::BeginWave(int32 Index)
{
	WaveIndex = Index;
	WaveSpentPoints = 0;
	GroupSpentPoints = 0;
	bSendingGroup = false;
	WaveStartTime = GetWorld()->GetTimeSeconds() + (Index == 0 ? ArenaData->FirstWaveDelay : ArenaData->WaveStartDelay);
	const FAegisArenaWave* Wave = GetWave();
	UE_LOG(LogAegisGameplay, Log, TEXT("[Arena] wave %d/%d: budget %d, group %d, refill below %d"),
		Index + 1, ArenaData->Waves.Num(), Wave ? Wave->Budget : 0, Wave ? Wave->GroupPoints : 0, Wave ? Wave->RefillBelowPoints : 0);
	OnWaveStarted.Broadcast(Index);
}

void AAegisArenaDirector::FinishArena(bool bSkipped)
{
	if (State == EAegisArenaState::Cleared)
	{
		return;
	}
	if (bSkipped)
	{
		RemoveAliveEnemies();
	}
	Alive.Reset();
	bSendingGroup = false;
	State = EAegisArenaState::Cleared;
	for (AAegisArenaDoor* Door : Doors)
	{
		if (Door)
		{
			Door->SetOpen(true);
		}
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("[Arena] %s cleared%s: doors open (checkpoint: arena end)"), *GetName(), bSkipped ? TEXT(" (skipped)") : TEXT(""));
	OnArenaCleared.Broadcast();
}

void AAegisArenaDirector::RemoveAliveEnemies()
{
	for (const TWeakObjectPtr<AAegisEnemyBase>& Weak : Alive)
	{
		if (AAegisEnemyBase* Enemy = Weak.Get())
		{
			if (AController* Controller = Enemy->GetController())
			{
				Controller->UnPossess();
				Controller->Destroy();
			}
			Enemy->Destroy();
		}
	}
	Alive.Reset();
}

void AAegisArenaDirector::ResetArena()
{
	RemoveAliveEnemies();
	SpawnRecords.Reset();
	State = EAegisArenaState::Idle;
	WaveIndex = -1;
	WaveSpentPoints = 0;
	GroupSpentPoints = 0;
	EnemyCursor = 0;
	MaxAliveSeen = 0;
	EliteSpawns = 0;   // a retried arena sends its Elite again
	bSendingGroup = false;
	for (AAegisArenaDoor* Door : Doors)
	{
		if (Door)
		{
			Door->SetOpen(Door->bOpenAtStart);
		}
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("[Arena] %s reset"), *GetName());
}

int32 AAegisArenaDirector::SkipActiveArenas(UWorld* World)
{
	int32 Count = 0;
	for (TActorIterator<AAegisArenaDirector> It(World); It; ++It)
	{
		if (It->GetState() == EAegisArenaState::Active)
		{
			It->FinishArena(true);
			++Count;
		}
	}
	return Count;
}

const FAegisArenaWave* AAegisArenaDirector::GetWave() const
{
	return ArenaData && ArenaData->Waves.IsValidIndex(WaveIndex) ? &ArenaData->Waves[WaveIndex] : nullptr;
}

int32 AAegisArenaDirector::GetWaveCount() const
{
	return ArenaData ? ArenaData->Waves.Num() : 0;
}

void AAegisArenaDirector::PruneDead()
{
	Alive.RemoveAll([](const TWeakObjectPtr<AAegisEnemyBase>& Weak)
	{
		return !Weak.IsValid() || (Weak->IsDead() && !Weak->IsRevivePending());
	});
}

int32 AAegisArenaDirector::GetAliveCount() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<AAegisEnemyBase>& Weak : Alive)
	{
		Count += (Weak.IsValid() && !Weak->IsDead()) ? 1 : 0;
	}
	return Count;
}

int32 AAegisArenaDirector::GetAlivePoints() const
{
	int32 Points = 0;
	for (const TWeakObjectPtr<AAegisEnemyBase>& Weak : Alive)
	{
		if (Weak.IsValid() && !Weak->IsDead() && ArenaData)
		{
			Points += ArenaData->GetPointsFor(Weak->GetClass());
		}
	}
	return Points;
}

TArray<AAegisEnemyBase*> AAegisArenaDirector::GetAliveEnemies() const
{
	TArray<AAegisEnemyBase*> Result;
	for (const TWeakObjectPtr<AAegisEnemyBase>& Weak : Alive)
	{
		if (Weak.IsValid() && !Weak->IsDead())
		{
			Result.Add(Weak.Get());
		}
	}
	return Result;
}

int32 AAegisArenaDirector::ScaledBudget(const FAegisArenaWave& Wave) const
{
	// GDD §4.15: the difficulty scales how many enemies come (x0.8 / x1 / x1.2 / x1.3).
	return FMath::RoundToInt(Wave.Budget * UAegisDifficultySubsystem::GetCurrentData(this)->EnemyCountMultiplier);
}

void AAegisArenaDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (State != EAegisArenaState::Active)
	{
		return;
	}

	PruneDead();
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextLostCheck) { NextLostCheck = Now + 1.0; RescueLostEnemies(); }
	const FAegisArenaWave* Wave = GetWave();
	if (!Wave || Now < WaveStartTime)
	{
		return;
	}

	const bool bBudgetLeft = WaveSpentPoints < ScaledBudget(*Wave) && Wave->Enemies.Num() > 0;
	if (!bSendingGroup && bBudgetLeft && (Alive.Num() == 0 || GetAlivePoints() < Wave->RefillBelowPoints)
		&& Now >= NextGroupTime && IsPlayerInReach() && !IsOvertaken())
	{
		bSendingGroup = true;
		GroupSpentPoints = 0;
		NextSpawnTime = Now;
	}

	if (bSendingGroup && Now >= NextSpawnTime)
	{
		if (TrySpawnOne())
		{
			NextSpawnTime = Now + ArenaData->SpawnInterval;
		}
		if (GroupSpentPoints >= Wave->GroupPoints || WaveSpentPoints >= ScaledBudget(*Wave))
		{
			bSendingGroup = false;
			NextGroupTime = Now + ArenaData->GroupInterval;
		}
	}

	if (!bSendingGroup && WaveSpentPoints >= ScaledBudget(*Wave) && Alive.Num() == 0)
	{
		if (ArenaData->Waves.IsValidIndex(WaveIndex + 1))
		{
			BeginWave(WaveIndex + 1);
		}
		else
		{
			FinishArena(false);
		}
	}
}

bool AAegisArenaDirector::IsOvertaken() const
{
	// Not in GDD (Karahan 21.12.2026): only the newest active arena sends enemies. An arena the player ran past waits
	// (its sent enemies keep fighting) and goes on once the newer one is cleared and the player is back in reach.
	for (TActorIterator<AAegisArenaDirector> It(GetWorld()); It; ++It)
	{
		if (*It != this && It->State == EAegisArenaState::Active && It->ActivatedTime > ActivatedTime)
		{
			return true;
		}
	}
	return false;
}

bool AAegisArenaDirector::IsPlayerInReach() const
{
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Player || !ArenaData || ArenaData->LeashDistance <= 0.f)
	{
		return true;
	}
	// The arena is everything between its entry and its spawn points: in a long hall the far end is still inside
	// (22.12.2026: the pod hall locked its doors and waited for ever while the player stood at the other end).
	FBox Box = StartVolume->Bounds.GetBox();
	for (const AAegisArenaSpawnPoint* Point : SpawnPoints)
	{
		if (Point) { Box += Point->GetSpawnLocation(); }
	}
	return FMath::Sqrt(Box.ComputeSquaredDistanceToPoint(Player->GetActorLocation())) <= ArenaData->LeashDistance;
}

bool AAegisArenaDirector::TrySpawnOne()
{
	const FAegisArenaWave* Wave = GetWave();
	if (!Wave || Wave->Enemies.Num() == 0 || SpawnPoints.Num() == 0)
	{
		return false;
	}
	if (Alive.Num() >= ArenaData->MaxAliveEnemies)
	{
		return false;   // GDD §5.2: wait until there is room
	}

	const TSubclassOf<AAegisEnemyBase> EnemyClass = Wave->Enemies[EnemyCursor % Wave->Enemies.Num()];

	// GDD §5.1: at most MaxElitesPerChapter Elites in one chapter (level); a capped Elite is skipped.
	auto IsCappedElite = [this](TSubclassOf<AAegisEnemyBase> Class)
	{
		const AAegisEnemyBase* EnemyCDO = Class ? Class->GetDefaultObject<AAegisEnemyBase>() : nullptr;
		const UAegisEnemyData* Data = EnemyCDO ? EnemyCDO->GetEnemyData() : nullptr;
		if (!Data || !Data->bElite)
		{
			return false;
		}
		const UAegisCombatTuning* Tuning = EnemyCDO->GetCombatTuning() ? EnemyCDO->GetCombatTuning() : GetDefault<UAegisCombatTuning>();
		return CountEliteSpawns(GetWorld()) >= Tuning->MaxElitesPerChapter;
	};
	if (IsCappedElite(EnemyClass))
	{
		++EnemyCursor;
		bool bAllCapped = true;
		for (const TSubclassOf<AAegisEnemyBase>& Class : Wave->Enemies)
		{
			bAllCapped &= IsCappedElite(Class);
		}
		if (bAllCapped)
		{
			WaveSpentPoints = ScaledBudget(*Wave);   // nothing else to buy in this wave
		}
		UE_LOG(LogAegisGameplay, Log, TEXT("[Arena] Elite limit reached: %s skipped"), *GetNameSafe(EnemyClass));
		return false;
	}
	const int32 Cost = ArenaData->GetPointsFor(EnemyClass);
	if (!EnemyClass || WaveSpentPoints + Cost > ScaledBudget(*Wave))
	{
		WaveSpentPoints = ScaledBudget(*Wave);   // the rest of the budget cannot buy this enemy: the wave is spent
		return false;
	}

	bool bVisible = false, bDrop = false;
	float Distance = 0.f;
	int32 PointIndex = INDEX_NONE;
	FVector Floor;
	const AAegisEnemyBase* CDO = EnemyClass->GetDefaultObject<AAegisEnemyBase>();
	if (!FindSpawnSpot(CDO, Floor, PointIndex, bVisible, Distance, bDrop))
	{
		return false;
	}
	const float HalfHeight = CDO && CDO->GetCapsuleComponent() ? CDO->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 0.f;
	const FVector Location = Floor + FVector(0.f, 0.f, HalfHeight + 2.f + (bDrop ? ArenaData->DropInHeight : 0.f));

	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Player = PC ? PC->GetPawn() : nullptr;
	const FRotator Facing = Player ? FRotator(0.f, (Player->GetActorLocation() - Location).Rotation().Yaw, 0.f) : GetActorRotation();

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	AAegisEnemyBase* Enemy = GetWorld()->SpawnActor<AAegisEnemyBase>(EnemyClass, Location, Facing, Params);
	++EnemyCursor;
	if (!Enemy)
	{
		return false;
	}
	if (Player)
	{
		Enemy->Alert(Player);
	}

	Alive.Add(Enemy);
	if (Enemy->GetEnemyData() && Enemy->GetEnemyData()->bElite)
	{
		++EliteSpawns;
	}
	WaveSpentPoints += Cost;
	GroupSpentPoints += Cost;
	MaxAliveSeen = FMath::Max(MaxAliveSeen, Alive.Num());

	FAegisArenaSpawnRecord& Record = SpawnRecords.AddDefaulted_GetRef();
	Record.Wave = WaveIndex;
	Record.SpawnPointIndex = PointIndex;
	Record.DistanceToPlayer = Distance;
	Record.bVisibleToPlayer = bVisible;
	Record.AliveAfterSpawn = Alive.Num();
	UE_LOG(LogAegisGameplay, Log, TEXT("[Arena] spawn %s at point %d (%.0f cm%s), wave %d spent %d/%d, alive %d"),
		*Enemy->GetName(), PointIndex, Distance, bVisible ? TEXT(", VISIBLE") : TEXT(""), WaveIndex + 1, WaveSpentPoints, Wave->Budget, Alive.Num());
	return true;
}

int32 AAegisArenaDirector::CountEliteSpawns(const UWorld* World)
{
	int32 Count = 0;
	for (TActorIterator<AAegisArenaDirector> It(World); It; ++It)
	{
		Count += It->EliteSpawns;
	}
	return Count;
}

bool AAegisArenaDirector::GetPlayerView(FVector& OutLocation, FRotator& OutRotation) const
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->GetPawn())
	{
		return false;
	}
	PC->GetPlayerViewPoint(OutLocation, OutRotation);
	return true;
}

bool AAegisArenaDirector::IsPointVisibleToPlayer(FVector FloorLocation) const
{
	FVector ViewLocation;
	FRotator ViewRotation;
	if (!ArenaData || !GetPlayerView(ViewLocation, ViewRotation))
	{
		return false;
	}
	const FVector Target = FloorLocation + FVector(0.f, 0.f, ArenaData->SightTestHeight);
	const FVector ToTarget = (Target - ViewLocation).GetSafeNormal();
	const float CosHalf = FMath::Cos(FMath::DegreesToRadians(ArenaData->ViewHalfAngle));
	if (FVector::DotProduct(ViewRotation.Vector(), ToTarget) < CosHalf)
	{
		return false;   // outside the view cone
	}

	FCollisionQueryParams Query(SCENE_QUERY_STAT(AegisArenaSight), false);
	Query.AddIgnoredActor(GetWorld()->GetFirstPlayerController()->GetPawn());
	for (const TWeakObjectPtr<AAegisEnemyBase>& Weak : Alive)
	{
		if (Weak.IsValid())
		{
			Query.AddIgnoredActor(Weak.Get());
		}
	}
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByChannel(Hit, ViewLocation, Target, ECC_Visibility, Query);
}

bool AAegisArenaDirector::CanReachPlayer(const FVector& Floor) const
{
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!Player || !Nav) { return true; }
	FNavLocation From, To;
	if (!Nav->ProjectPointToNavigation(Floor, From, FVector(120.f, 120.f, 200.f))) { return false; }
	// The player may be in the air or on a crate: the floor under him counts.
	if (!Nav->ProjectPointToNavigation(Player->GetActorLocation(), To, FVector(350.f, 350.f, 900.f))) { return true; }
	const UNavigationPath* Path = UNavigationSystemV1::FindPathToLocationSynchronously(GetWorld(), From.Location, To.Location);
	return Path && Path->IsValid() && !Path->IsPartial();
}

bool AAegisArenaDirector::HasRoom(const AAegisEnemyBase* Kind, const FVector& Floor) const
{
	const UCapsuleComponent* Cap = Kind ? Kind->GetCapsuleComponent() : nullptr;
	const float R = Cap ? Cap->GetScaledCapsuleRadius() : 40.f, H = Cap ? Cap->GetScaledCapsuleHalfHeight() : 90.f;
	return !GetWorld()->OverlapBlockingTestByChannel(Floor + FVector(0.f, 0.f, H + 12.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(R, H));
}

bool AAegisArenaDirector::FindSpawnSpot(const AAegisEnemyBase* Kind, FVector& OutFloor, int32& OutIndex, bool& bOutVisible, float& OutDistance, bool& bOutDrop)
{
	FVector View;
	FRotator ViewRotation;
	const bool bHasPlayer = GetPlayerView(View, ViewRotation);
	const double Now = GetWorld()->GetTimeSeconds();
	bOutDrop = false;
	auto Take = [&](const FVector& Floor, int32 Index, bool bVisible)
	{
		OutFloor = Floor; OutIndex = Index; bOutVisible = bVisible;
		OutDistance = bHasPlayer ? FVector::Dist2D(Floor, View) : 0.f;
		NoSpotSince = -1.0;
		return true;
	};

	// 1. The designer's points: out of sight, far enough, with a way to the player.
	TArray<int32> Good, FarSeen;
	bool bAnyReach = false;
	int32 Farthest = INDEX_NONE;
	float FarthestDist = -1.f;
	for (int32 i = 0; i < SpawnPoints.Num(); ++i)
	{
		if (!SpawnPoints[i]) { continue; }
		const FVector Loc = SpawnPoints[i]->GetSpawnLocation();
		const float Dist = bHasPlayer ? FVector::Dist2D(Loc, View) : 0.f;
		if (Dist > FarthestDist) { Farthest = i; FarthestDist = Dist; }
		if (!CanReachPlayer(Loc)) { continue; }
		bAnyReach = true;
		if (!HasRoom(Kind, Loc)) { continue; }
		const bool bVisible = bHasPlayer && IsPointVisibleToPlayer(Loc);
		if (!bVisible && Dist >= ArenaData->MinSpawnDistance) { Good.Add(i); }
		else if (bVisible && Dist >= ArenaData->VisibleSpawnDistance) { FarSeen.Add(i); }
	}
	if (Good.Num() > 0) { const int32 i = Good[Stream.RandHelper(Good.Num())]; return Take(SpawnPoints[i]->GetSpawnLocation(), i, false); }

	// 2. A free place behind something, a short run away.
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (bHasPlayer && Nav && Player)
	{
		const float Near = FMath::Max(ArenaData->MinSpawnDistance, 1200.f);
		for (int32 Try = 0; Try < 10; ++Try)
		{
			const FVector At = Player->GetActorLocation() + FRotator(0.f, Stream.FRandRange(0.f, 360.f), 0.f).Vector() * Stream.FRandRange(Near, Near + 2600.f);
			FNavLocation L;
			if (!Nav->ProjectPointToNavigation(At, L, FVector(200.f, 200.f, 350.f))) { continue; }
			if (FVector::Dist2D(L.Location, View) < Near || IsPointVisibleToPlayer(L.Location) || !HasRoom(Kind, L.Location) || !CanReachPlayer(L.Location)) { continue; }
			return Take(L.Location, INDEX_NONE, false);
		}
	}

	// 3. Everything is in view: give the player a moment to look away.
	if (NoSpotSince < 0.0) { NoSpotSince = Now; }
	if (bHasPlayer && Now - NoSpotSince < ArenaData->HiddenSpawnWait) { return false; }
	if (FarSeen.Num() > 0) { const int32 i = FarSeen[Stream.RandHelper(FarSeen.Num())]; bOutDrop = false; return Take(SpawnPoints[i]->GetSpawnLocation(), i, true); }

	// 4. Last resort: it jumps down into the arena from above the picture, it never just appears.
	if (Farthest == INDEX_NONE) { return false; }
	const FVector Loc = SpawnPoints[Farthest]->GetSpawnLocation();
	FHitResult Roof;
	bOutDrop = bAnyReach && !GetWorld()->LineTraceSingleByChannel(Roof, Loc + FVector(0.f, 0.f, 100.f), Loc + FVector(0.f, 0.f, ArenaData->DropInHeight + 300.f), ECC_Visibility);
	return Take(Loc, Farthest, IsPointVisibleToPlayer(Loc));
}

void AAegisArenaDirector::RescueLostEnemies()
{
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Player || ArenaData->LostEnemySeconds <= 0.f) { return; }
	for (const TWeakObjectPtr<AAegisEnemyBase>& W : Alive)
	{
		AAegisEnemyBase* E = W.Get();
		if (!E || E->IsDead() || E->IsBuried() || E->GetBoss()) { Lost.Remove(W); continue; }
		FLost& L = Lost.FindOrAdd(W);
		const FVector At = E->GetActorLocation(), Floor = At - FVector(0.f, 0.f, E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		FCollisionQueryParams Q(SCENE_QUERY_STAT(AegisLostEnemy), false, E);
		Q.AddIgnoredActor(Player);
		FHitResult Hit;
		const bool bSees = !GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0.f, 0.f, 60.f), Player->GetActorLocation() + FVector(0.f, 0.f, 50.f), ECC_Visibility, Q);
		const bool bMoved = FVector::Dist(At, L.At) > 60.f;
		if (bMoved) { L.At = At; }
		if (bSees || (bMoved && CanReachPlayer(Floor))) { L.Seconds = 0.f; continue; }
		L.Seconds += 1.f;
		if (L.Seconds < ArenaData->LostEnemySeconds || IsPointVisibleToPlayer(Floor)) { continue; }
		FVector To; int32 Index; bool bVisible, bDrop; float Dist;
		const double Keep = NoSpotSince;
		const bool bFound = FindSpawnSpot(E, To, Index, bVisible, Dist, bDrop) && !bVisible;
		NoSpotSince = Keep;
		if (!bFound) { continue; }
		E->TeleportTo(To + FVector(0.f, 0.f, E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.f), (Player->GetActorLocation() - To).Rotation(), false, true);
		E->GetCharacterMovement()->StopMovementImmediately();
		E->Alert(const_cast<APawn*>(Player));
		L = FLost();
		++Rescued;
		UE_LOG(LogAegisGameplay, Log, TEXT("[Arena] %s was cut off for %.0f s: it comes in again %.0f cm away"), *E->GetName(), ArenaData->LostEnemySeconds, Dist);
	}
}

void AAegisArenaDirector::RestoreProgressState(int32 NewState)
{
	if (NewState >= 10)   // the checkpoint lay inside a running arena: that wave starts again
	{
		StartArena();
		if (State == EAegisArenaState::Active && NewState > 10 && ArenaData->Waves.IsValidIndex(NewState - 10)) { BeginWave(NewState - 10); }
		return;
	}
	State = EAegisArenaState::Cleared;
	for (AAegisArenaDoor* Door : Doors) { if (Door) { Door->SetOpen(true, true); } }
}
