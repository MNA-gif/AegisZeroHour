// GDD §4.12 stash

#include "Economy/AegisStash.h"
#include "Economy/AegisEconomySubsystem.h"
#include "AegisGameplaySettings.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"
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

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Mesh);
	Light->SetCastShadows(false);
	Light->SetAbsolute(false, false, true);
	Light->SetIntensity(0.f);
	Light->SetVisibility(false);
}

static const UAegisEconomyTuning* AegisStashTuning(const UObject* Ctx)
{
	if (const UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(Ctx))
	{
		return E->GetTuning();
	}
	// Editor (no game instance): the project DA, so placed stashes show the crate too.
	if (const UAegisEconomyTuning* T = GetDefault<UAegisGameplaySettings>()->EconomyTuning.LoadSynchronous())
	{
		return T;
	}
	return GetDefault<UAegisEconomyTuning>();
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
	const FLinearColor Kind = Resource == EAegisResourceType::NanoAlloy ? T->NanoStashColor : T->BioStashColor;
	const FLinearColor C = bOpened ? T->OpenStashColor : Kind;
	if (T->StashMesh)
	{
		// Real crate: keep its own material, the colour shows in the glow.
		if (Mesh->GetStaticMesh() != T->StashMesh)
		{
			Mesh->SetStaticMesh(T->StashMesh);
			for (int32 i = 0; i < Mesh->GetNumMaterials(); ++i)
			{
				Mesh->SetMaterial(i, nullptr);
			}
		}
		Mesh->SetRelativeScale3D(FVector(T->StashMeshScale));
	}
	else if (UMaterialInstanceDynamic* MID = Mesh->CreateAndSetMaterialInstanceDynamic(0))
	{
		MID->SetVectorParameterValue(TEXT("Color"), C);
	}

	const int32 LedSlot = Mesh->GetMaterialIndex(T->StashLedSlot);
	Leds = nullptr;
	if (LedSlot != INDEX_NONE)
	{
		Mesh->SetMaterial(LedSlot, nullptr);
		Leds = Mesh->CreateDynamicMaterialInstance(LedSlot);
		if (Leds) { Leds->SetVectorParameterValue(TEXT("Color"), Kind); }
	}

	UMaterialInstanceDynamic* Glow = nullptr;
	if (!bOpened && T->StashGlowMaterial)
	{
		Glow = UMaterialInstanceDynamic::Create(T->StashGlowMaterial, this);
		Glow->SetVectorParameterValue(TEXT("Color"), Kind);
		Glow->SetScalarParameterValue(TEXT("Glow"), T->StashGlow);
	}
	Mesh->SetOverlayMaterial(Glow);

	const FBoxSphereBounds B = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBounds() : FBoxSphereBounds(FVector::ZeroVector, FVector(50.f), 50.f);
	Light->SetRelativeLocation(FVector(0.f, 0.f, B.Origin.Z + B.BoxExtent.Z + 40.f));
	Light->SetLightColor(Kind);
	Light->SetAttenuationRadius(T->StashLightRadius);
	SetLedLevel(bOpened ? 0.f : 1.f);
}

void AAegisStash::SetLedLevel(float Level)
{
	const UAegisEconomyTuning* T = AegisStashTuning(this);
	LedLevel = Level;
	if (Leds) { Leds->SetScalarParameterValue(TEXT("Glow"), T->StashLedGlow * Level); }
	Light->SetIntensity(T->StashLightIntensity * Level);
	Light->SetVisibility(T->StashLightIntensity * Level > 0.f);
}

void AAegisStash::TickLedsOff()
{
	// Like a lamp losing power: weaker and weaker, with short drop-outs.
	const UAegisEconomyTuning* T = AegisStashTuning(this);
	const int32 Step = FMath::FloorToInt32(float(GetWorld()->GetTimeSeconds() - LedOffStart) / FMath::Max(T->StashLedOffTime, 0.01f) * T->StashLedFlicker.Num());
	if (!T->StashLedFlicker.IsValidIndex(Step))
	{
		SetLedLevel(0.f);
		GetWorldTimerManager().ClearTimer(LedTimer);
		return;
	}
	SetLedLevel(T->StashLedFlicker[Step]);
}

void AAegisStash::SetContents(EAegisResourceType InResource, int32 InUnits)
{
	Resource = InResource;
	Units = FMath::Max(1, InUnits);
	UpdateLook();
}

bool AAegisStash::IsGlowing() const
{
	return !bOpened && (Leds != nullptr || Mesh->GetOverlayMaterial() != nullptr || Light->IsVisible());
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
	const UAegisEconomyTuning* T = AegisStashTuning(this);
	if (T->StashOpenSound) { UGameplayStatics::PlaySoundAtLocation(this, T->StashOpenSound, GetActorLocation(), T->StashOpenVolume); }
	if (Leds && T->StashLedOffTime > 0.f)
	{
		LedOffStart = GetWorld()->GetTimeSeconds();
		SetLedLevel(1.f);
		GetWorldTimerManager().SetTimer(LedTimer, this, &AAegisStash::TickLedsOff, 0.02f, true);
	}
	return true;
}
