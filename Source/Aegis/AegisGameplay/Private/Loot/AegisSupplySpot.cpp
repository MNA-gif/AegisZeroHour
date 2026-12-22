// GDD §4.7 · AAegisSupplySpot

#include "Loot/AegisSupplySpot.h"
#include "Loot/AegisLootSubsystem.h"
#include "Loot/AegisPickup.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

AAegisSupplySpot::AAegisSupplySpot()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AAegisSupplySpot::BeginPlay()
{
	Super::BeginPlay();
	GetWorldTimerManager().SetTimer(Timer, this, &AAegisSupplySpot::Check, 0.4f, true, FMath::FRandRange(0.2f, 0.6f));
}

void AAegisSupplySpot::Check()
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (bLying)
	{
		if (Pickup.IsValid() && !Pickup->IsActorBeingDestroyed()) { return; }
		bLying = false;
		if (RespawnSeconds <= 0.f) { GetWorldTimerManager().ClearTimer(Timer); return; }
		NextAt = Now + RespawnSeconds;
	}
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	const UAegisLootSubsystem* Loot = GetWorld()->GetSubsystem<UAegisLootSubsystem>();
	const UAegisLootTuning* Tuning = Loot ? Loot->GetTuning() : nullptr;
	if (!P || !Tuning || Now < NextAt || FVector::Dist(P->GetActorLocation(), GetActorLocation()) > ActiveRange) { return; }
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	UClass* Class = Tuning->PickupClass ? Tuning->PickupClass.Get() : AAegisPickup::StaticClass();
	// Not in the list of the loot subsystem: the cap of pickups on the ground must not take it away.
	if (AAegisPickup* New = GetWorld()->SpawnActor<AAegisPickup>(Class, GetActorLocation() + FVector(0.f, 0.f, Tuning->HoverHeight), FRotator::ZeroRotator, Params))
	{
		New->InitPickup(Type, Tuning);
		Pickup = New;
		bLying = true;
		++Given;
	}
}
