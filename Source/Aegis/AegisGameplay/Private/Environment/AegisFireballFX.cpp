// GDD §18.5 Explosive red barrels · AAegisFireballFX

#include "Environment/AegisFireballFX.h"
#include "Environment/AegisShotFX.h"
#include "Data/AegisExplosiveData.h"
#include "Components/MaterialBillboardComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

AAegisFireballFX::AAegisFireballFX()
{
	PrimaryActorTick.bCanEverTick = true;
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	RootComponent = Light;
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(0.f);
	Light->SetCastShadows(false);
}

AAegisFireballFX* AAegisFireballFX::SpawnFireball(UWorld* World, const UAegisExplosiveData* Look, const FVector& Centre, float Scale, const FLinearColor& Tint)
{
	if (!World || !Look) { return nullptr; }
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAegisFireballFX* F = World->SpawnActor<AAegisFireballFX>(StaticClass(), FTransform(Centre), P);
	if (F) { F->Start(Look, FMath::Max(0.05f, Scale), Tint); }
	// GDD §21.0: flash, sparks, rolling dust, smoke that stays and glowing scraps around the fire itself.
	AegisShotFX::Burst(World, TEXT("Fire"), Centre, FVector::UpVector, Look->Radius * 0.55f * FMath::Sqrt(FMath::Max(0.05f, Scale)), Tint);
	return F;
}

void AAegisFireballFX::Start(const UAegisExplosiveData* InLook, float InScale, const FLinearColor& Tint)
{
	Look = InLook;
	Scale = InScale;
	const FVector Centre = GetActorLocation();
	Light->SetLightColor(FLinearColor(1.f, 0.45f, 0.14f) * Tint);
	Light->SetAttenuationRadius(Look->Radius * 2.6f * FMath::Sqrt(Scale));
	Light->SetIntensity(Look->LightIntensity * Scale);
	for (int32 i = 0; i < Look->FireballCards && Look->FireballMaterial; ++i)
	{
		UMaterialBillboardComponent* Card = NewObject<UMaterialBillboardComponent>(this);
		Card->SetupAttachment(RootComponent);
		Card->SetUsingAbsoluteLocation(true); Card->SetUsingAbsoluteScale(true); Card->SetUsingAbsoluteRotation(true);
		Card->SetCastShadow(false);
		Card->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Look->FireballMaterial, this);
		Mid->SetScalarParameterValue(TEXT("Seed"), FMath::FRandRange(0.f, 50.f));
		Mid->SetScalarParameterValue(TEXT("Intensity"), 0.f);
		Mid->SetVectorParameterValue(TEXT("Tint"), Tint);
		const float Size = Look->FireballSize * Scale * FMath::FRandRange(0.6f, 1.f);
		Card->AddElement(Mid, nullptr, false, Size * 0.5f, Size * 0.5f, nullptr);
		FVector Dir = FMath::VRand();
		Dir.Z = FMath::Abs(Dir.Z);
		Card->SetWorldLocation(Centre + Dir * 25.f * Scale);
		Card->RegisterComponent();
		Cards.Add(Card);
		Materials.Add(Mid);
		CardState.Add({ (Dir * FMath::FRandRange(180.f, 520.f) + FVector(0.f, 0.f, 160.f)) * Scale, Size });
	}
	SetLifeSpan(FMath::Max(Look->FireballSeconds, Look->LightSeconds) + 0.1f);
}

void AAegisFireballFX::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Look) { return; }
	Age += DeltaSeconds;
	const float L = FMath::Clamp(Age / Look->LightSeconds, 0.f, 1.f);
	Light->SetIntensity(Look->LightIntensity * Scale * FMath::Square(1.f - L));
	const float A = FMath::Clamp(Age / Look->FireballSeconds, 0.f, 1.f);
	for (int32 i = 0; i < Cards.Num(); ++i)
	{
		if (!Cards[i]) { continue; }
		CardState[i].Velocity *= FMath::Exp(-3.f * DeltaSeconds);
		Cards[i]->AddWorldOffset((CardState[i].Velocity + FVector(0.f, 0.f, 90.f * Scale)) * DeltaSeconds);
		const float Grow = CardState[i].Size * 0.5f * (0.35f + 0.95f * (1.f - FMath::Pow(1.f - A, 4.f)));   // bursts open, then only drifts
		if (Cards[i]->Elements.Num() > 0)
		{
			Cards[i]->Elements[0].BaseSizeX = Grow;
			Cards[i]->Elements[0].BaseSizeY = Grow;
			Cards[i]->MarkRenderStateDirty();
		}
		Materials[i]->SetScalarParameterValue(TEXT("Intensity"), Look->FireballIntensity);
		Materials[i]->SetScalarParameterValue(TEXT("Age"), A);   // the material cools the fire down to black smoke
	}
}
