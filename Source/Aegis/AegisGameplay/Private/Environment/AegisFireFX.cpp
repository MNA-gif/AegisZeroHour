// GDD §11 Visual direction (§7.1 burning port) · AAegisFireFX (Not in GDD, Karahan 21.12.2026)

#include "Environment/AegisFireFX.h"
#include "Data/AegisFireData.h"
#include "Components/MaterialBillboardComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/Pawn.h"

AAegisFireFX::AAegisFireFX()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.f;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Root);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetSourceRadius(25.f);
	Light->SetSoftSourceRadius(40.f);

	Embers = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Embers"));
	Embers->SetupAttachment(Root);
	Embers->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Embers->SetCastShadow(false);
	Embers->SetUsingAbsoluteLocation(true);
	Embers->SetUsingAbsoluteRotation(true);
	Embers->SetUsingAbsoluteScale(true);
	Embers->SetCanEverAffectNavigation(false);
}

int32 AAegisFireFX::GetEmberCount() const
{
	return Embers ? Embers->GetInstanceCount() : 0;
}

void AAegisFireFX::BurnOut(float Seconds)
{
	BurnFor = FMath::Max(0.5f, Seconds);
	BurnAge = 0.f;
}

void AAegisFireFX::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Build();
}

void AAegisFireFX::BeginPlay()
{
	Super::BeginPlay();
	Build();
}

void AAegisFireFX::Build()
{
	for (UMaterialBillboardComponent* F : Flames)
	{
		if (F)
		{
			F->DestroyComponent();
		}
	}
	Flames.Reset();
	FlameMaterials.Reset();
	CardIntensity.Reset();
	EmberState.Reset();
	if (Embers)
	{
		Embers->ClearInstances();
	}
	if (!Data)
	{
		Light->SetIntensity(0.f);                       // never the engine's 5000 cd default
		return;
	}
	Rng.Initialize(Seed != 0 ? Seed : static_cast<int32>(GetTypeHash(GetFName())));
	FlickerSeed = Rng.FRandRange(0.f, 100.f);

	// Flames: one card per flame, spread over the fire's radius, the middle ones the tallest.
	const int32 Count = Data->FlameCount + FMath::RoundToInt(Data->FlamesPerMetre * Radius / 100.f);
	auto AddCard = [this](UMaterialInterface* Mat, const FVector& Rel, float HalfW, float HalfH, float SeedValue, float Intensity)
	{
		UMaterialBillboardComponent* Card = NewObject<UMaterialBillboardComponent>(this, NAME_None, RF_Transient);
		Card->SetupAttachment(Root);
		Card->SetRelativeLocation(Rel);
		Card->SetCastShadow(false);
		Card->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, this);
		MID->SetScalarParameterValue(TEXT("Seed"), SeedValue);
		MID->SetScalarParameterValue(TEXT("Intensity"), Intensity);
		Card->AddElement(MID, nullptr, /*bSizeIsInScreenSpace*/ false, HalfW, HalfH, nullptr);
		Card->RegisterComponent();
		Flames.Add(Card);
		FlameMaterials.Add(MID);
		CardIntensity.Add(Intensity);
	};
	if (Data->FlameMaterial)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float R = Radius * FMath::Sqrt(Rng.FRand());
			const float A = Rng.FRandRange(0.f, 2.f * PI);
			const float Centre = Radius > 0.f ? 1.f - 0.45f * R / Radius : 1.f;
			const float J = 1.f + Rng.FRandRange(-Data->FlameSizeJitter, Data->FlameSizeJitter);
			const float H = Data->FlameHeight * Scale * J * Centre * (i == 0 ? 1.15f : 1.f);
			const float W = Data->FlameWidth * Scale * J;
			const FVector Rel(R * FMath::Cos(A) + Rng.FRandRange(-8.f, 8.f) * Scale, R * FMath::Sin(A) + Rng.FRandRange(-8.f, 8.f) * Scale, H * 0.42f);
			AddCard(Data->FlameMaterial, Rel, W * 0.5f, H * 0.5f, Rng.FRandRange(0.f, 100.f), Data->FlameIntensity);
		}
	}
	if (bSmoke && Data->SmokeMaterial)
	{
		const float Spread = 1.f + Radius / 300.f;
		for (int32 i = 0; i < Data->SmokeCards; ++i)
		{
			const float S = Data->SmokeSize * Scale * Spread * (1.f + 0.35f * i);
			const FVector Rel(Rng.FRandRange(-20.f, 20.f), Rng.FRandRange(-20.f, 20.f), (Data->SmokeBase + Data->SmokeStep * i) * Scale * FMath::Sqrt(Spread));
			AddCard(Data->SmokeMaterial, Rel, S * 0.5f, S * 0.5f, Rng.FRandRange(0.f, 100.f), 1.f - 0.25f * i);
		}
	}

	// Light: warm, soft, flickers in Tick.
	Light->SetRelativeLocation(FVector(0.f, 0.f, Data->LightHeight * Scale));
	Light->SetLightColor(Data->LightColor);
	Light->SetIntensity(Data->LightIntensity * Scale * (1.f + Radius / 400.f));
	Light->SetAttenuationRadius(Data->LightRadius * FMath::Sqrt(Scale) * (1.f + Radius / 500.f));
	Light->SetCastShadows(Data->bCastShadows);
	Light->SetVolumetricScatteringIntensity(Data->VolumetricScattering);

	if (Embers && Data->EmberMesh && Data->EmberCount > 0)
	{
		Embers->SetStaticMesh(Data->EmberMesh);
		if (Data->EmberMaterial)
		{
			Embers->SetMaterial(0, Data->EmberMaterial);
		}
		const int32 N = Data->EmberCount + FMath::RoundToInt(Data->EmberCount * Radius / 300.f);
		TArray<FTransform> T;
		for (int32 i = 0; i < N; ++i)
		{
			FEmber E;
			E.P = GetActorLocation() + FVector(Rng.FRandRange(-1.f, 1.f) * (30.f * Scale + Radius), Rng.FRandRange(-1.f, 1.f) * (30.f * Scale + Radius), Rng.FRandRange(0.f, 200.f) * Scale);
			E.V = FVector(Rng.FRandRange(-1.f, 1.f) * Data->EmberDrift, Rng.FRandRange(-1.f, 1.f) * Data->EmberDrift, Data->EmberRiseSpeed * Rng.FRandRange(0.6f, 1.3f));
			E.Life = Data->EmberLife * Rng.FRandRange(0.5f, 1.2f);
			E.Age = Rng.FRandRange(0.f, E.Life);
			EmberState.Add(E);
			T.Add(FTransform(FQuat::Identity, E.P, FVector(Data->EmberSize * 0.01f)));
		}
		Embers->AddInstances(T, /*bShouldReturnIndices*/ false, /*bWorldSpace*/ true);
	}
}

void AAegisFireFX::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Data)
	{
		return;
	}
	Time += DeltaSeconds;
	float Left = 1.f;
	if (BurnFor > 0.f)
	{
		BurnAge += DeltaSeconds;
		if (BurnAge >= BurnFor) { Destroy(); return; }
		Left = FMath::Clamp((BurnFor - BurnAge) / (BurnFor * 0.5f), 0.f, 1.f);
		for (int32 i = 0; i < FlameMaterials.Num(); ++i)
		{
			if (FlameMaterials[i]) { FlameMaterials[i]->SetScalarParameterValue(TEXT("Intensity"), CardIntensity[i] * Left); }
		}
	}
	// Flicker: two noise octaves, never below a glow (embers keep glowing).
	const float N = FMath::PerlinNoise1D(Time * Data->FlickerSpeed * 0.37f + FlickerSeed) * 0.65f
		+ FMath::PerlinNoise1D(Time * Data->FlickerSpeed * 1.3f + FlickerSeed * 2.f) * 0.35f;
	const float F = FMath::Clamp(1.f + N * 2.f * Data->FlickerAmount, 1.f - Data->FlickerAmount, 1.f + Data->FlickerAmount);
	Light->SetIntensity(Data->LightIntensity * Scale * (1.f + Radius / 400.f) * F * Left);
	UpdateEmbers(DeltaSeconds);
}

void AAegisFireFX::UpdateEmbers(float DeltaSeconds)
{
	if (!Embers || EmberState.Num() == 0 || Embers->GetInstanceCount() != EmberState.Num())
	{
		return;
	}
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Player || FVector::DistSquared(Player->GetActorLocation(), GetActorLocation()) > FMath::Square(Data->EmberTickDistance))
	{
		return;
	}
	TArray<FTransform> T;
	T.Reserve(EmberState.Num());
	const FVector Base = GetActorLocation();
	for (FEmber& E : EmberState)
	{
		E.Age += DeltaSeconds;
		if (E.Age >= E.Life)
		{
			E.Age = 0.f;
			E.Life = Data->EmberLife * Rng.FRandRange(0.5f, 1.2f);
			E.P = Base + FVector(Rng.FRandRange(-1.f, 1.f) * (25.f * Scale + Radius), Rng.FRandRange(-1.f, 1.f) * (25.f * Scale + Radius), Rng.FRandRange(20.f, 70.f) * Scale);
			E.V = FVector(Rng.FRandRange(-1.f, 1.f) * Data->EmberDrift, Rng.FRandRange(-1.f, 1.f) * Data->EmberDrift, Data->EmberRiseSpeed * Rng.FRandRange(0.6f, 1.3f));
		}
		// Swirl in the hot air, slow down as they rise and cool.
		E.V.X += FMath::Sin(Time * 3.1f + E.P.Z * 0.02f) * 90.f * DeltaSeconds;
		E.V.Y += FMath::Cos(Time * 2.7f + E.P.X * 0.02f) * 90.f * DeltaSeconds;
		E.V *= FMath::Exp(-0.35f * DeltaSeconds);
		E.P += E.V * DeltaSeconds;
		const float Fade = 1.f - FMath::Square(E.Age / E.Life);
		T.Add(FTransform(FQuat::Identity, E.P, FVector(Data->EmberSize * 0.01f * FMath::Max(0.05f, Fade))));
	}
	Embers->BatchUpdateInstancesTransforms(0, T, /*bWorldSpace*/ true, /*bMarkRenderStateDirty*/ true, /*bTeleport*/ true);
}
