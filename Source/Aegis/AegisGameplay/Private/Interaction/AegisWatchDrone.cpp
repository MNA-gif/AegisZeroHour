// GDD §7.3 katakomplar · AAegisWatchDrone (see header).

#include "Interaction/AegisWatchDrone.h"

#include "AegisGameplay.h"
#include "Components/SplineComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisPatrolRoute.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

AAegisWatchDrone::AAegisWatchDrone()
{
	PrimaryActorTick.bCanEverTick = true;
	Tags.Add(TEXT("WatchDrone"));
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCanEverAffectNavigation(false);
	Cone = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Cone"));
	Cone->SetupAttachment(Mesh);
	Cone->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Cone->SetCastShadow(false);
	Lamp = CreateDefaultSubobject<USpotLightComponent>(TEXT("Lamp"));
	Lamp->SetupAttachment(Mesh);
	Lamp->SetIntensityUnits(ELightUnits::Candelas);
	Lamp->SetIntensity(55.f);
	Lamp->SetCastShadows(false);
	Lamp->SetVolumetricScatteringIntensity(1.5f);
}

void AAegisWatchDrone::BeginPlay()
{
	Super::BeginPlay();
	Cone->SetStaticMesh(ConeMesh);
	const float Wide = Range * FMath::Tan(FMath::DegreesToRadians(HalfAngle));
	Cone->SetWorldScale3D(FVector(Range / 100.f, Wide / 40.f, Wide / 40.f));
	ConeMID = ConeMesh ? Cone->CreateDynamicMaterialInstance(0) : nullptr;
	Lamp->SetAttenuationRadius(Range * 1.25f);
	Lamp->SetOuterConeAngle(HalfAngle);
	Lamp->SetInnerConeAngle(HalfAngle * 0.8f);
	Clock = GetUniqueID() % 17;
	// The mesh's collision is only for bullets: it must not push anybody.
	Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	if (Route) { Along = Route->GetSpline()->GetDistanceAlongSplineAtLocation(GetActorLocation(), ESplineCoordinateSpace::World); }
}

bool AAegisWatchDrone::SeesPlayer(FVector& OutAt, float& OutShare) const
{
	const ACharacter* P = UGameplayStatics::GetPlayerCharacter(this, 0);
	if (!P) { return false; }
	OutAt = P->GetActorLocation();
	const FVector Eye = Mesh->GetComponentLocation(), Head = OutAt + FVector(0.f, 0.f, P->GetSimpleCollisionHalfHeight() * 0.7f);
	OutShare = P->bIsCrouched ? 0.55f : 1.f;
	for (const FVector& To : { Head, OutAt })
	{
		const FVector D = To - Eye;
		if (D.Size() > Range || FVector::DotProduct(D.GetSafeNormal(), Mesh->GetForwardVector()) < FMath::Cos(FMath::DegreesToRadians(HalfAngle))) { continue; }
		FHitResult Hit;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(AegisDroneSight), false, this);
		Q.AddIgnoredActor(P);
		if (!GetWorld()->LineTraceSingleByChannel(Hit, Eye, To, ECC_Visibility, Q)) { return true; }
	}
	return false;
}

void AAegisWatchDrone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bDown)
	{
		DownFor += DeltaSeconds;
		Lamp->SetIntensity(DownFor < 1.6f && FMath::Fmod(DownFor, 0.17f) < 0.06f ? 30.f : 0.f);
		return;
	}
	if (Master && Master->IsDead()) { Fall(GetActorLocation() + FVector(0.f, 0.f, 60.f)); return; }
	Clock += DeltaSeconds;
	Quiet = FMath::Max(0.f, Quiet - DeltaSeconds);

	FVector PlayerAt;
	float Share = 1.f;
	const bool bSees = SeesPlayer(PlayerAt, Share);
	Meter = FMath::Clamp(Meter + (bSees ? DeltaSeconds * Share / FMath::Max(SeeSeconds, 0.05f) : -DeltaSeconds * 0.6f), 0.f, 1.f);

	// Fly the route; stop and stare while somebody is in the light.
	const FVector Here = GetActorLocation();
	FVector Goal = Here;
	FRotator Look = GetActorRotation();
	if (Route)
	{
		const USplineComponent* S = Route->GetSpline();
		const float Length = S->GetSplineLength();
		if (Meter < 0.05f)
		{
			Along += Dir * Speed * DeltaSeconds;
			if (Along > Length || Along < 0.f)
			{
				if (S->IsClosedLoop()) { Along = FMath::Fmod(Along + Length, Length); }
				else { Dir = -Dir; Along = FMath::Clamp(Along, 0.f, Length); }
			}
		}
		Goal = S->GetLocationAtDistanceAlongSpline(Along, ESplineCoordinateSpace::World) + FVector(0.f, 0.f, Height - 50.f + 9.f * FMath::Sin(Clock * 1.7f));
		const FVector Way = S->GetDirectionAtDistanceAlongSpline(Along, ESplineCoordinateSpace::World) * Dir;
		Look = FRotator(-24.f, Way.Rotation().Yaw + 26.f * FMath::Sin(Clock * 0.8f), 0.f);
	}
	if (Meter > 0.05f && bSees) { Look = (PlayerAt - Here).Rotation(); }
	SetActorLocationAndRotation(FMath::VInterpTo(Here, Goal, DeltaSeconds, 4.f), FMath::RInterpTo(GetActorRotation(), Look, DeltaSeconds, 3.2f));

	const FLinearColor Calm(0.15f, 0.65f, 1.f), Warn(1.f, 0.55f, 0.05f), Alarm(1.f, 0.05f, 0.03f);
	const FLinearColor C = Meter < 0.5f ? FMath::Lerp(Calm, Warn, Meter * 2.f) : FMath::Lerp(Warn, Alarm, Meter * 2.f - 1.f);
	Lamp->SetLightColor(C);
	if (ConeMID) { ConeMID->SetVectorParameterValue(TEXT("Color"), C); }

	if (Meter >= 1.f && Quiet <= 0.f)
	{
		Quiet = 7.f;
		++Calls;
		if (AlarmSound) { UGameplayStatics::PlaySoundAtLocation(this, AlarmSound, Here); }
		int32 Coming = 0;
		for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
		{
			UAegisDetectionComponent* D = It->GetDetection();
			if (D && !It->IsDead() && FVector::Dist(It->GetActorLocation(), Here) < CallRadius && D->Investigate(PlayerAt)) { ++Coming; }
		}
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: calls %d guards"), *GetName(), Coming);
	}
}

bool AAegisWatchDrone::ApplyBreakDamage(float Damage, FVector From, float Force)
{
	if (bDown || Damage <= 0.f) { return false; }
	Fall(From);
	return true;
}

void AAegisWatchDrone::Fall(const FVector& From)
{
	bDown = true;
	Meter = 0.f;
	Cone->SetVisibility(false);
	if (DownSound) { UGameplayStatics::PlaySoundAtLocation(this, DownSound, GetActorLocation()); }
	Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Mesh->SetSimulatePhysics(true);
	Mesh->AddImpulse((GetActorLocation() - From).GetSafeNormal() * 260.f + FVector(0.f, 0.f, 90.f), NAME_None, true);
	Mesh->AddAngularImpulseInDegrees(FVector(240.f, 420.f, 90.f), NAME_None, true);
}
