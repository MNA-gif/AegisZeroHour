// GDD §6.1 Silah edinme / §7.1-7.2 Ganimet · AAegisWeaponPickup

#include "Loot/AegisWeaponPickup.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Data/AegisWeaponData.h"
#include "Enemies/AegisEnemyBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Weapons/AegisWeaponBase.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

AAegisWeaponPickup::AAegisWeaponPickup()
{
	PrimaryActorTick.bCanEverTick = true;
	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetBoxExtent(FVector(120.f, 120.f, 120.f));
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);
	Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Trigger->SetGenerateOverlapEvents(true);
	Trigger->SetCanEverAffectNavigation(false);
	RootComponent = Trigger;
	Stand = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Stand"));
	Stand->SetupAttachment(Trigger);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cyl.Succeeded()) { Stand->SetStaticMesh(Cyl.Object); }
	Stand->SetRelativeLocation(FVector(0.f, 0.f, -95.f));
	Stand->SetRelativeScale3D(FVector(0.9f, 0.9f, 0.5f));
	Stand->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Stand->SetCanEverAffectNavigation(false);
	Model = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
	Model->SetupAttachment(Trigger);
	Model->SetRelativeLocation(FVector(0.f, 0.f, 0.f));
	Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Model->SetCanEverAffectNavigation(false);
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SpecularScale = 0.f;
	Glow->SetupAttachment(Trigger);
	Glow->SetRelativeLocation(FVector(0.f, 0.f, 80.f));
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(80.f);
	Glow->SetAttenuationRadius(500.f);
	Glow->SetLightColor(FLinearColor(1.f, 0.7f, 0.3f));
	Glow->SetCastShadows(false);
	Tags.Add(TEXT("WeaponPickup"));
}

void AAegisWeaponPickup::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (Weapon && Weapon->GetWorldMesh()) { Model->SetStaticMesh(Weapon->GetWorldMesh()); }
	Model->SetRelativeScale3D(FVector(1.6f));
}

void AAegisWeaponPickup::BeginPlay()
{
	Super::BeginPlay();
	SetAvailable(Mode == EAegisWeaponPickupMode::Placed);
}

void AAegisWeaponPickup::SetAvailable(bool bOn)
{
	bAvailable = bOn;
	const bool bShow = bOn && Mode != EAegisWeaponPickupMode::StartKit;
	Model->SetVisibility(bShow);
	Stand->SetVisibility(bShow);
	Glow->SetVisibility(bShow);
}

bool AAegisWeaponPickup::GiveTo(APawn* Pawn)
{
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(Pawn);
	UAegisWeaponInventoryComponent* Inv = P ? P->GetWeaponInventory() : nullptr;
	if (!Inv || !Weapon || bTaken) { return false; }
	const bool bHad = Inv->GetWeaponIds().Contains(Weapon->WeaponId);
	AAegisWeaponBase* W = Inv->AddWeaponById(Weapon->WeaponId);
	if (!W) { return false; }
	bTaken = true;
	SetAvailable(false);
	// A new weapon goes straight into the hands.
	if (Mode != EAegisWeaponPickupMode::StartKit && !bHad) { W->RequestInspect(); Inv->EquipSlot(Inv->GetWeaponIds().Find(Weapon->WeaponId)); }
	if (Mode != EAegisWeaponPickupMode::StartKit && !bHad && !Line.IsEmpty())
	{
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(LineSpeaker, Line, 4.f); }
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("%s: %s %s"), *GetName(), *Weapon->WeaponId.ToString(), bHad ? TEXT("(already owned)") : TEXT("taken"));
	return true;
}

void AAegisWeaponPickup::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bTaken) { SetActorTickEnabled(false); return; }
	APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Mode == EAegisWeaponPickupMode::StartKit)
	{
		if (P && !bStartKitDone)
		{
			bStartKitDone = true;   // one frame after BeginPlay: the carry-over has been applied by then
			GiveTo(P);
			SetActorTickEnabled(false);
		}
		return;
	}
	if (!bAvailable && Mode == EAegisWeaponPickupMode::AfterBoss && RewardBoss && RewardBoss->IsDead())
	{
		SetAvailable(true);
		Rise = 0.f;
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: boss down, %s is out"), *GetName(), Weapon ? *Weapon->WeaponId.ToString() : TEXT("?"));
	}
	if (!bAvailable) { return; }
	Spin = FMath::Fmod(Spin + 45.f * DeltaSeconds, 360.f);
	Rise = FMath::Min(1.f, Rise + DeltaSeconds);
	Model->SetRelativeLocation(FVector(0.f, 0.f, -40.f + 40.f * Rise + 6.f * FMath::Sin(GetWorld()->GetTimeSeconds() * 2.f)));
	Model->SetRelativeRotation(FRotator(0.f, Spin, 0.f));
	if (P && Trigger->IsOverlappingActor(P)) { GiveTo(P); }
}
