// GDD §4.7 · AAegisSupplySpot

#include "Loot/AegisSupplySpot.h"
#include "Loot/AegisLootSubsystem.h"
#include "Loot/AegisPickup.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TimerManager.h"

AAegisSupplySpot::AAegisSupplySpot()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Crate = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Crate"));
	Crate->SetupAttachment(RootComponent);
	Crate->SetCollisionProfileName(TEXT("BlockAll"));
}

void AAegisSupplySpot::BeginPlay()
{
	Super::BeginPlay();
	GetWorldTimerManager().SetTimer(Timer, this, &AAegisSupplySpot::Check, 0.4f, true, FMath::FRandRange(0.2f, 0.6f));
}

void AAegisSupplySpot::SetCrateGlow(float Glow)
{
	if (!Crate->GetStaticMesh()) { return; }
	const int32 Slot = Crate->GetMaterialIndex(TEXT("Glow"));
	if (Slot != INDEX_NONE)
	{
		if (UMaterialInstanceDynamic* M = Crate->CreateDynamicMaterialInstance(Slot)) { M->SetScalarParameterValue(TEXT("Glow"), Glow); }
	}
}

void AAegisSupplySpot::Check()
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (bLying)
	{
		if (Pickup.IsValid() && !Pickup->IsActorBeingDestroyed()) { return; }
		bLying = false;
		SetCrateGlow(CrateGlowEmpty);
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
	if (AAegisPickup* New = GetWorld()->SpawnActor<AAegisPickup>(Class, GetActorLocation() + FVector(0.f, 0.f, Tuning->HoverHeight + PickupHeight), FRotator::ZeroRotator, Params))
	{
		New->InitPickup(Type, Tuning);
		Pickup = New;
		bLying = true;
		++Given;
		SetCrateGlow(CrateGlowFull);
	}
}
