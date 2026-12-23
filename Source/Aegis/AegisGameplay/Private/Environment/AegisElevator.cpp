// GDD §7.2 Asansör şaftı · AAegisElevator

#include "Environment/AegisElevator.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

AAegisElevator::AAegisElevator()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;   // move before the character so it rides along without jitter
	Platform = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Platform"));
	RootComponent = Platform;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded()) { Platform->SetStaticMesh(Cube.Object); }
	Platform->SetMobility(EComponentMobility::Movable);
	Platform->SetCollisionProfileName(TEXT("BlockAll"));
	Platform->SetCanEverAffectNavigation(false);
	StepOn = CreateDefaultSubobject<UBoxComponent>(TEXT("StepOn"));
	StepOn->SetupAttachment(Platform);
	StepOn->SetCollisionResponseToAllChannels(ECR_Ignore);
	StepOn->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	StepOn->SetGenerateOverlapEvents(true);
	StepOn->SetCanEverAffectNavigation(false);
	Hum = CreateDefaultSubobject<UAudioComponent>(TEXT("Hum"));
	Hum->SetupAttachment(Platform);
	Hum->bAutoActivate = false;
	Tags.Add(TEXT("Elevator"));
}

void AAegisElevator::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	// The engine cube is 100 cm and centred: the platform's top face is Size.Z / 2 above the actor origin.
	if (CabinMesh)
	{
		Platform->SetStaticMesh(CabinMesh);
		Platform->SetWorldScale3D(FVector::OneVector);   // the first construction, before the cabin was set, scaled it as a platform
		StepOn->SetUsingAbsoluteScale(true);
		StepOn->SetBoxExtent(FVector(Size.X * 0.5f - 20.f, Size.Y * 0.5f - 20.f, 60.f));
		StepOn->SetRelativeLocation(FVector(0.f, 0.f, 62.f));
		return;
	}
	Platform->SetWorldScale3D(Size / 100.f);
	if (PlatformMaterial) { Platform->SetMaterial(0, PlatformMaterial); }
	// Trigger slab 120 cm tall standing on the top face (absolute scale, so the extent is in cm).
	StepOn->SetUsingAbsoluteScale(true);
	StepOn->SetBoxExtent(FVector(Size.X * 0.5f - 20.f, Size.Y * 0.5f - 20.f, 60.f));
	StepOn->SetRelativeLocation(FVector(0.f, 0.f, 50.f + 60.f / FMath::Max(Size.Z / 100.f, 0.01f)));
}

void AAegisElevator::BeginPlay()
{
	Super::BeginPlay();
	TopLocation = GetActorLocation();
	if (USoundBase* S = LoadObject<USoundBase>(nullptr, TEXT("/Game/Aegis/Audio/SFX/Ch2/SFX_Elevator_Hum.SFX_Elevator_Hum"))) { Hum->SetSound(S); }
}

void AAegisElevator::StartRide()
{
	if (bLocked || bMoving || bArrived || StartAt >= 0.0) { return; }
	StartAt = GetWorld()->GetTimeSeconds() + StartDelay;
	UE_LOG(LogAegisGameplay, Log, TEXT("%s: ride starts in %.1f s"), *GetName(), StartDelay);
}

void AAegisElevator::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bArrived) { return; }
	// Locked again (gate, or a scene that shows the ride itself): it forgets that somebody stepped on.
	if (bLocked && !bMoving) { StartAt = -1.0; return; }
	if (StartAt < 0.0)
	{
		if (const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0)) { if (StepOn->IsOverlappingActor(P)) { StartRide(); } }
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < StartAt) { return; }
	if (!bMoving)
	{
		bMoving = true;
		if (Hum->Sound) { Hum->Play(); }
	}
	// Ease in and out over the ride.
	Progress = FMath::Clamp(float(Now - StartAt) / FMath::Max(RideSeconds, 0.1f), 0.f, 1.f);
	const float E = FMath::InterpEaseInOut(0.f, 1.f, Progress, 2.f);
	SetActorLocation(TopLocation - FVector(0.f, 0.f, Travel * E));
	if (Progress >= 1.f)
	{
		bMoving = false;
		bArrived = true;
		Hum->FadeOut(0.6f, 0.f);
		UE_LOG(LogAegisGameplay, Log, TEXT("%s arrived"), *GetName());
	}
}

void AAegisElevator::RestoreProgressState(int32 State)
{
	bArrived = true;
	bLocked = false;
	Progress = 1.f;
	SetActorLocation(TopLocation - FVector(0.f, 0.f, Travel));
}
