// GDD §2 glossary "Arena" (doors lock) · gray box arena door

#include "Arena/AegisArenaDoor.h"
#include "Data/AegisArenaData.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AAegisArenaDoor::AAegisArenaDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	// Default size: 50 cm thick, 400 cm wide, 300 cm high (level-blockout R4); the level may rescale the panel.
	Panel = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Panel"));
	Panel->SetupAttachment(Root);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Panel->SetStaticMesh(Cube.Object);
	}
	Panel->SetRelativeScale3D(FVector(0.5f, 4.f, 3.f));
	Panel->SetRelativeLocation(FVector(0.f, 0.f, 150.f));
	Panel->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Root);
	Light->SetRelativeLocation(FVector(0.f, 0.f, 350.f));
	Light->SetAttenuationRadius(600.f);
	Light->SetCastShadows(false);
}

void AAegisArenaDoor::BeginPlay()
{
	Super::BeginPlay();
	if (!bStateSet)   // the director may already have opened or closed the door
	{
		bTargetOpen = bOpenAtStart;
		OpenAlpha = bOpenAtStart ? 1.f : 0.f;
	}
	ApplyAlpha();
}

void AAegisArenaDoor::InitDoor(const UAegisArenaData* InData)
{
	Data = InData;
	if (Data && Data->DoorMaterial)
	{
		PanelMaterial = Panel->CreateDynamicMaterialInstance(0, Data->DoorMaterial);
	}
	ApplyAlpha();
}

void AAegisArenaDoor::SetOpen(bool bOpen, bool bInstant)
{
	bTargetOpen = bOpen;
	bStateSet = true;
	const float MoveTime = Data ? Data->DoorMoveTime : OwnMoveTime;
	if (bInstant || MoveTime <= 0.f)
	{
		OpenAlpha = bOpen ? 1.f : 0.f;
		SetActorTickEnabled(false);
	}
	else
	{
		SetActorTickEnabled(true);
	}
	ApplyAlpha();
}

void AAegisArenaDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float MoveTime = FMath::Max(Data ? Data->DoorMoveTime : OwnMoveTime, KINDA_SMALL_NUMBER);
	OpenAlpha = FMath::FInterpConstantTo(OpenAlpha, bTargetOpen ? 1.f : 0.f, DeltaSeconds, 1.f / MoveTime);
	ApplyAlpha();
	if (OpenAlpha == (bTargetOpen ? 1.f : 0.f))
	{
		SetActorTickEnabled(false);
	}
}

void AAegisArenaDoor::ApplyAlpha()
{
	if (!bLayoutCached)
	{
		ClosedLocation = Panel->GetRelativeLocation();
		PanelHeight = Panel->GetStaticMesh() ? Panel->GetStaticMesh()->GetBounds().BoxExtent.Z * 2.f * Panel->GetRelativeScale3D().Z : 0.f;
		bLayoutCached = true;
	}
	// Sink the whole panel below the floor when open.
	Panel->SetRelativeLocation(ClosedLocation - FVector(0.f, 0.f, PanelHeight * OpenAlpha));
	const bool bBlocking = OpenAlpha < 1.f;
	Panel->SetCollisionEnabled(bBlocking ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	Panel->SetVisibility(OpenAlpha < 1.f);

	const FLinearColor Color = Data ? (bTargetOpen ? Data->DoorOpenColor : Data->DoorLockedColor) : FLinearColor::White;
	Light->SetLightColor(Color);
	Light->SetIntensity(Data ? Data->DoorLightIntensity : 0.f);
	if (PanelMaterial)
	{
		PanelMaterial->SetVectorParameterValue(TEXT("Color"), Color);
		PanelMaterial->SetScalarParameterValue(TEXT("Glow"), Data ? Data->DoorGlow : 0.f);
	}
}
