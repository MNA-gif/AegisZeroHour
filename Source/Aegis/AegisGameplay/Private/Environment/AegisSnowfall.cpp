// GDD §7.2 Atmosfer · AAegisSnowfall

#include "Environment/AegisSnowfall.h"
#include "AegisGameplay.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"

AAegisSnowfall::AAegisSnowfall()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;   // after the camera moved this frame
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Flakes = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Flakes"));
	Flakes->SetupAttachment(RootComponent);
	Flakes->SetAbsolute(true, true, true);
	Flakes->SetMobility(EComponentMobility::Movable);
	Flakes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Flakes->SetCastShadow(false);
	Flakes->SetCanEverAffectNavigation(false);
	Flakes->bDisableCollision = true;
	Tags.Add(TEXT("Snowfall"));
}

void AAegisSnowfall::BeginPlay()
{
	Super::BeginPlay();
	if (FlakeMesh) { Flakes->SetStaticMesh(FlakeMesh); }
	if (FlakeMaterial) { Flakes->SetMaterial(0, FlakeMaterial); }
	FRandomStream R(GetUniqueID());
	Pos.SetNum(FlakeCount);
	Phase.SetNum(FlakeCount);
	Xf.SetNum(FlakeCount);
	for (int32 i = 0; i < FlakeCount; ++i)
	{
		Pos[i] = FVector(R.FRandRange(-0.5f, 0.5f) * BoxSize.X, R.FRandRange(-0.5f, 0.5f) * BoxSize.Y, R.FRandRange(-0.5f, 0.5f) * BoxSize.Z);
		Phase[i] = R.FRandRange(0.f, 2.f * PI);
		Xf[i] = FTransform(FQuat::Identity, Pos[i], FVector(FlakeSize / 100.f));
	}
	Flakes->AddInstances(Xf, false, true);
	Flakes->SetVisibility(false);
}

bool AAegisSnowfall::CameraInArea(const FVector& Cam) const
{
	return AreaExtent.IsNearlyZero() || FBox::BuildAABB(AreaCenter, AreaExtent).IsInsideOrOn(Cam);
}

void AAegisSnowfall::GetVisorCold(const UObject* WorldContext, float& OutFrost, float& OutBreath)
{
	OutFrost = 0.f;
	OutBreath = 0.f;
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return; }
	for (TActorIterator<AAegisSnowfall> It(World); It; ++It)
	{
		if (It->Frost <= OutFrost) { continue; }
		OutFrost = It->Frost;
		// A breath: quick fog-up, slow clear, once per period.
		const float P = FMath::Max(It->BreathPeriod, 1.f);
		const float T = FMath::Fmod(It->Time, P) / P;
		const float B = T < 0.12f ? T / 0.12f : FMath::Max(0.f, 1.f - (T - 0.12f) / 0.45f);
		OutBreath = B * It->Frost;
	}
}

void AAegisSnowfall::Tick(float Dt)
{
	Super::Tick(Dt);
	Time += Dt;
	const APlayerCameraManager* CamMgr = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!CamMgr || Pos.Num() == 0) { return; }
	const FVector Cam = CamMgr->GetCameraLocation();

	if (bHideUnderRoof && Time >= NextShelterCheck)
	{
		NextShelterCheck = Time + 0.2f;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisSnowShelter), false, CamMgr->GetViewTarget());
		bSheltered = GetWorld()->LineTraceSingleByChannel(Hit, Cam, Cam + FVector(0.f, 0.f, RoofHeight), ECC_Visibility, Params);
	}
	const bool bNow = CameraInArea(Cam) && !(bHideUnderRoof && bSheltered);
	// The visor frosts over in a second outside, clears in three under a roof / indoors.
	Frost = FMath::FInterpConstantTo(Frost, CameraInArea(Cam) ? VisorFrost * (bSheltered && bHideUnderRoof ? 0.35f : 1.f) : 0.f, Dt,
		CameraInArea(Cam) ? 0.8f : 0.33f);
	if (bNow != bActive)
	{
		bActive = bNow;
		Flakes->SetVisibility(bActive);
	}
	if (!bActive) { return; }

	const float Gust = 1.f + GustStrength * (0.5f + 0.5f * FMath::Sin(2.f * PI * Time / FMath::Max(GustPeriod, 0.5f)))
		* (0.6f + 0.4f * FMath::Sin(2.f * PI * Time / (FMath::Max(GustPeriod, 0.5f) * 0.37f)));
	const FVector Half = BoxSize * 0.5f;
	const FVector Base = Wind * Gust - FVector(0.f, 0.f, FallSpeed);
	for (int32 i = 0; i < Pos.Num(); ++i)
	{
		const float Ph = Phase[i];
		const FVector Swirl(FMath::Sin(Time * 1.3f + Ph) , FMath::Cos(Time * 1.1f + Ph * 1.7f), 0.5f * FMath::Sin(Time * 0.9f + Ph * 2.3f));
		const FVector V = Base * (0.75f + 0.25f * FMath::Sin(Ph * 3.1f)) + Swirl * Turbulence;
		FVector P = Pos[i] + V * Dt;
		// Wrap round the camera box (positions are world space; the box is centred on the camera).
		FVector L = P - Cam;
		L.X = FMath::Fmod(L.X + Half.X + 1000.f * BoxSize.X, BoxSize.X) - Half.X;
		L.Y = FMath::Fmod(L.Y + Half.Y + 1000.f * BoxSize.Y, BoxSize.Y) - Half.Y;
		L.Z = FMath::Fmod(L.Z + Half.Z + 1000.f * BoxSize.Z, BoxSize.Z) - Half.Z;
		P = Cam + L;
		Pos[i] = P;
		// A streak along the velocity: long axis X of the flake mesh.
		const float Speed = V.Size();
		const float S = FlakeSize / 100.f;
		Xf[i] = FTransform(V.GetSafeNormal().ToOrientationQuat(), P, FVector(S * (1.f + Speed * StreakPerSpeed), S, S));
	}
	Flakes->BatchUpdateInstancesTransforms(0, Xf, /*bWorldSpace*/ true, /*bMarkRenderStateDirty*/ true, /*bTeleport*/ true);
}
