// GDD §18.1 Emre companion 2.0 · AAegisCompanionThrowable

#include "Companion/AegisCompanionThrowable.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"

AAegisCompanionThrowable::AAegisCompanionThrowable()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	RootComponent = Body;
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Body);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(30.f);
	Glow->SetAttenuationRadius(260.f);
	Glow->SetCastShadows(false);
	SetCanBeDamaged(false);
}

void AAegisCompanionThrowable::Launch(EAegisThrowKind InKind, const FVector& From, const FVector& To, float InFlightTime, float InArc,
	UStaticMesh* Mesh, UMaterialInterface* Material, float Scale, const FLinearColor& GlowColor, TFunction<FVector()> InTargetFn,
	TFunction<void(AAegisCompanionThrowable*)> InOnArrive)
{
	Kind = InKind;
	Start = From;
	End = To;
	FlightTime = FMath::Max(0.05f, InFlightTime);
	Arc = InArc;
	Age = 0.f;
	TargetFn = MoveTemp(InTargetFn);
	OnArrive = MoveTemp(InOnArrive);
	if (Mesh) { Body->SetStaticMesh(Mesh); }
	if (Material) { Body->SetMaterial(0, Material); }
	if (UMaterialInstanceDynamic* Mid = Body->CreateDynamicMaterialInstance(0))
	{
		Mid->SetVectorParameterValue(TEXT("Color"), GlowColor);
		Mid->SetScalarParameterValue(TEXT("Glow"), Kind == EAegisThrowKind::Emp ? 8.f : 2.f);
	}
	Body->SetWorldScale3D(FVector(Scale));
	Glow->SetLightColor(GlowColor);
	Glow->SetIntensity(Kind == EAegisThrowKind::Emp ? 60.f : 25.f);
	// A tumbling throw: the pack turns over once, the grenade spins fast.
	Spin = Kind == EAegisThrowKind::Emp ? FRotator(720.f, 360.f, 0.f) : FRotator(-360.f, 180.f, 90.f);
	SetActorLocation(From);
}

void AAegisCompanionThrowable::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bArrived) { return; }
	Age += DeltaSeconds;
	if (TargetFn) { End = TargetFn(); }   // the player may move during the flight: the pack still ends in his hand
	const float A = FMath::Clamp(Age / FlightTime, 0.f, 1.f);
	const FVector P = FMath::Lerp(Start, End, A) + FVector(0.f, 0.f, Arc * 4.f * A * (1.f - A));
	SetActorLocation(P);
	AddActorWorldRotation(Spin * (DeltaSeconds / FlightTime));
	if (Kind == EAegisThrowKind::Emp)
	{
		Glow->SetIntensity(40.f + 40.f * FMath::Abs(FMath::Sin(Age * 40.f)));   // a charging flicker
	}
	if (A >= 1.f)
	{
		bArrived = true;
		if (OnArrive) { OnArrive(this); }
		Destroy();
	}
}
