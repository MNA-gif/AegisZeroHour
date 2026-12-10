// GDD §4.9 Stealth · alarm zone

#include "Enemies/AegisAlarmZone.h"
#include "Enemies/AegisEnemyBase.h"
#include "Arena/AegisArenaDirector.h"
#include "Components/BoxComponent.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Engine/World.h"

AAegisAlarmZone::AAegisAlarmZone()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	Box->SetBoxExtent(FVector(2000.f, 2000.f, 500.f));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetCanEverAffectNavigation(false);
	Box->ShapeColor = FColor(255, 120, 40);
}

bool AAegisAlarmZone::ContainsPoint(FVector Location) const
{
	const FVector Local = Box->GetComponentTransform().InverseTransformPosition(Location);
	const FVector Extent = Box->GetUnscaledBoxExtent();
	return FMath::Abs(Local.X) <= Extent.X && FMath::Abs(Local.Y) <= Extent.Y && FMath::Abs(Local.Z) <= Extent.Z;
}

AAegisAlarmZone* AAegisAlarmZone::FindZoneAt(const UObject* WorldContext, FVector Location)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<AAegisAlarmZone> It(World); It; ++It)
	{
		if (It->ContainsPoint(Location))
		{
			return *It;
		}
	}
	return nullptr;
}

void AAegisAlarmZone::Register(UAegisDetectionComponent* Member)
{
	if (!Member || Members.Contains(Member))
	{
		return;
	}
	Members.Add(Member);
	Member->SetZone(this);
}

void AAegisAlarmZone::Unregister(UAegisDetectionComponent* Member)
{
	Members.Remove(Member);
}

TArray<UAegisDetectionComponent*> AAegisAlarmZone::GetMembers() const
{
	TArray<UAegisDetectionComponent*> Out;
	for (const TWeakObjectPtr<UAegisDetectionComponent>& M : Members)
	{
		if (M.IsValid())
		{
			Out.Add(M.Get());
		}
	}
	return Out;
}

EAegisAlarmState AAegisAlarmZone::GetZoneState() const
{
	EAegisAlarmState Best = EAegisAlarmState::Hidden;
	for (const TWeakObjectPtr<UAegisDetectionComponent>& M : Members)
	{
		const AAegisEnemyBase* Enemy = M.IsValid() ? Cast<AAegisEnemyBase>(M->GetOwner()) : nullptr;
		if (Enemy && !Enemy->IsDead() && M->GetAlarmState() > Best)
		{
			Best = M->GetAlarmState();
		}
	}
	return Best;
}

void AAegisAlarmZone::RaiseCombat(UAegisDetectionComponent* Source, AActor* Target)
{
	if (bRaising)
	{
		return;
	}
	TGuardValue<bool> Guard(bRaising, true);
	++CombatRaises;
	AActor* Player = Target ? Target : UGameplayStatics::GetPlayerPawn(this, 0);
	for (const TWeakObjectPtr<UAegisDetectionComponent>& M : TArray<TWeakObjectPtr<UAegisDetectionComponent>>(Members))
	{
		if (M.IsValid() && M.Get() != Source && M->GetAlarmState() != EAegisAlarmState::Combat)
		{
			M->JoinCombat(Player);
		}
	}
	if (StormArena && StormArena->GetState() == EAegisArenaState::Idle)
	{
		StormArena->StartArena();
	}
}

void AAegisAlarmZone::ShareContact(UAegisDetectionComponent* Source)
{
	if (bSharing)
	{
		return;
	}
	TGuardValue<bool> Guard(bSharing, true);
	for (const TWeakObjectPtr<UAegisDetectionComponent>& M : Members)
	{
		if (M.IsValid() && M.Get() != Source)
		{
			M->NoteContact(false);
		}
	}
}

void AAegisAlarmZone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Members.RemoveAll([](const TWeakObjectPtr<UAegisDetectionComponent>& M) { return !M.IsValid(); });
	// The arena's reinforcements belong to the zone (GDD §4.9: "reinforcements stay" when Combat ends).
	if (StormArena)
	{
		for (AAegisEnemyBase* Enemy : StormArena->GetAliveEnemies())
		{
			if (Enemy && Enemy->GetDetection() && !Members.Contains(Enemy->GetDetection()))
			{
				Register(Enemy->GetDetection());
			}
		}
	}
}
