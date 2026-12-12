// GDD §4.12 stash

#include "Economy/AegisStash.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AAegisStash::AAegisStash()
{
	PrimaryActorTick.bCanEverTick = false;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Mesh->SetStaticMesh(Cube.Object);
	}
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Mat(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	if (Mat.Succeeded())
	{
		Mesh->SetMaterial(0, Mat.Object);
	}
	// Gray box case 50 x 35 x 30 cm (Not in GDD; a real model comes with the art).
	Mesh->SetRelativeScale3D(FVector(0.5f, 0.35f, 0.3f));
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));
}

static const UAegisEconomyTuning* AegisStashTuning(const UObject* Ctx)
{
	const UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(Ctx);
	return E ? E->GetTuning() : GetDefault<UAegisEconomyTuning>();
}

float AAegisStash::GetInteractHoldTime(const AAegisPlayerCharacter* Player) const
{
	return AegisStashTuning(this)->StashOpenTime;
}

void AAegisStash::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	UpdateLook();
}

void AAegisStash::BeginPlay()
{
	Super::BeginPlay();
	if (const UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(this); E && E->IsStashOpened(GetFName()))
	{
		bOpened = true;   // a loaded save: this stash was emptied before
	}
	UpdateLook();
}

void AAegisStash::UpdateLook()
{
	const UAegisEconomyTuning* T = AegisStashTuning(this);
	const FLinearColor C = bOpened ? T->OpenStashColor : (Resource == EAegisResourceType::NanoAlloy ? T->NanoStashColor : T->BioStashColor);
	if (UMaterialInstanceDynamic* MID = Mesh->CreateAndSetMaterialInstanceDynamic(0))
	{
		MID->SetVectorParameterValue(TEXT("Color"), C);
	}
}

void AAegisStash::SetContents(EAegisResourceType InResource, int32 InUnits)
{
	Resource = InResource;
	Units = FMath::Max(1, InUnits);
	UpdateLook();
}

bool AAegisStash::Open()
{
	UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(this);
	if (bOpened || !E)
	{
		return false;
	}
	bOpened = true;
	E->AddUnits(Resource == EAegisResourceType::NanoAlloy ? Units : 0, Resource == EAegisResourceType::BioPolymer ? Units : 0);
	E->NotifyStashOpened(this);
	UpdateLook();
	return true;
}
