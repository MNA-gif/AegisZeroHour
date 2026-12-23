// GDD §6.2 ARC-9 chain arc · AAegisBeamFx

#include "Weapons/AegisBeamFx.h"
#include "Environment/AegisShotFX.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AAegisBeamFx::AAegisBeamFx()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cylinder.Succeeded())
	{
		Mesh->SetStaticMesh(Cylinder.Object);
	}
	SetActorEnableCollision(false);
}

void AAegisBeamFx::Init(const FVector& A, const FVector& B, const FLinearColor& Color, float Width, float Life)
{
	if (AegisShotFX::Pool(GetWorld()))
	{
		// GDD §21.12: real lightning instead of a glowing stick; this actor has nothing left to do.
		AegisShotFX::Bolt(GetWorld(), A, B, Color, Width, Life);
		Mesh->SetVisibility(false);
		SetActorTickEnabled(false);
		SetLifeSpan(0.01f);
		return;
	}
	const FVector Delta = B - A;
	const float Length = FMath::Max(1.f, Delta.Size());
	// The engine cylinder is 100 cm high along Z, 100 cm wide.
	SetActorLocationAndRotation((A + B) * 0.5f, FRotationMatrix::MakeFromZ(Delta).Rotator());
	SetActorScale3D(FVector(Width / 100.f, Width / 100.f, Length / 100.f));
	LifeTotal = LifeLeft = FMath::Max(0.01f, Life);
	BeamColor = Color;
	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Aegis/Materials/M_Graybox.M_Graybox")))
	{
		Material = UMaterialInstanceDynamic::Create(Base, this);
		Material->SetVectorParameterValue(TEXT("Color"), Color);
		Material->SetScalarParameterValue(TEXT("Glow"), 8.f);
		Mesh->SetMaterial(0, Material);
	}
	SetLifeSpan(Life + 0.05f);
}

void AAegisBeamFx::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	LifeLeft -= DeltaSeconds;
	if (Material)
	{
		Material->SetScalarParameterValue(TEXT("Glow"), 8.f * FMath::Clamp(LifeLeft / LifeTotal, 0.f, 1.f));
	}
}
