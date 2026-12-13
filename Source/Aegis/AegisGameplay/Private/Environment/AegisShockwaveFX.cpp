// GDD §4.2 Movement system · AAegisShockwaveFX

#include "Environment/AegisShockwaveFX.h"
#include "Data/AegisSlamFXSettings.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/DecalComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/PhysicsVolume.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "Kismet/GameplayStatics.h"

AAegisShockwaveFX::AAegisShockwaveFX()
{
	PrimaryActorTick.bCanEverTick = true;
	SetCanBeDamaged(false);
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	auto MakeFxMesh = [this](UStaticMeshComponent* C)
	{
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetReceivesDecals(false);
		C->SetCanEverAffectNavigation(false);
		C->SetGenerateOverlapEvents(false);
	};
	Ring = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ring"));
	MakeFxMesh(Ring);
	Wall = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Wall"));
	MakeFxMesh(Wall);
	DebrisIsm = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Debris"));
	MakeFxMesh(DebrisIsm);
	DebrisIsm->SetCastShadow(true);
	DebrisIsm->SetUsingAbsoluteLocation(true);
	DebrisIsm->SetUsingAbsoluteRotation(true);

	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(RootComponent);
	Flash->SetRelativeLocation(FVector(0.f, 0.f, 60.f));
	Flash->SetCastShadows(false);
	Flash->SetIntensity(0.f);
}

bool AAegisShockwaveFX::IsWaterAt(UWorld* World, const UAegisSlamFXSettings* InSettings, const FVector& Feet, const AActor* Ignore)
{
	if (!World || !InSettings)
	{
		return false;
	}
	// A water physics volume around the feet (shallow water the player stands in) ...
	TArray<FOverlapResult> Overlaps;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisShockWater), false, Ignore);
	World->OverlapMultiByChannel(Overlaps, Feet + FVector(0.f, 0.f, 20.f), FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(30.f), Params);
	for (const FOverlapResult& O : Overlaps)
	{
		const APhysicsVolume* Vol = Cast<APhysicsVolume>(O.GetActor());
		if (Vol && Vol->bWaterVolume)
		{
			return true;
		}
	}
	// ... or a floor tagged as water.
	FHitResult Hit;
	if (World->LineTraceSingleByChannel(Hit, Feet + FVector(0.f, 0.f, 40.f), Feet - FVector(0.f, 0.f, 120.f), ECC_Visibility, Params))
	{
		const FName Tag = InSettings->WaterTag;
		return (Hit.GetActor() && Hit.GetActor()->ActorHasTag(Tag)) || (Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(Tag));
	}
	return false;
}

AAegisShockwaveFX* AAegisShockwaveFX::SpawnShockwave(UWorld* World, const UAegisSlamFXSettings* InSettings, const FVector& Feet, float InRadius, float InPower, const AActor* Ignore)
{
	if (!World || !InSettings)
	{
		return nullptr;
	}
	// Sit on the real floor (the feet are a few cm above it) and face its normal; the player's own capsule is skipped.
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisShockFloor), false, Ignore);
	FVector Floor = Feet;
	FVector Normal = FVector::UpVector;
	if (World->LineTraceSingleByChannel(Hit, Feet + FVector(0.f, 0.f, 40.f), Feet - FVector(0.f, 0.f, 150.f), ECC_Visibility, Params))
	{
		Floor = Hit.ImpactPoint;
		Normal = Hit.ImpactNormal;
	}
	const bool bInWater = IsWaterAt(World, InSettings, Feet, Ignore);
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FRotator Rot = FRotationMatrix::MakeFromZ(Normal).Rotator();
	AAegisShockwaveFX* Fx = World->SpawnActor<AAegisShockwaveFX>(AAegisShockwaveFX::StaticClass(), Floor + Normal * 2.f, Rot, SpawnParams);
	if (Fx)
	{
		Fx->Start(InSettings, InRadius, FMath::Clamp(InPower, 0.f, 1.f), bInWater, Floor.Z);
		if (!bInWater && InSettings->CrackDecal)
		{
			const float Size = FMath::Max(InSettings->CrackSizeMin, InRadius * InSettings->CrackSizeShare);
			// Decal X = projection axis (down into the floor), random turn so two cracks never look the same.
			const FRotator DecalRot = FRotationMatrix::MakeFromXZ(-Normal, FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector()).Rotator();
			Fx->Crack = UGameplayStatics::SpawnDecalAtLocation(World, InSettings->CrackDecal, FVector(InSettings->CrackDepth, Size, Size), Floor, DecalRot, InSettings->CrackLife);
			if (Fx->Crack)
			{
				Fx->Crack->SetFadeOut(FMath::Max(0.f, InSettings->CrackLife - InSettings->CrackFadeTime), InSettings->CrackFadeTime, false);
				Fx->Crack->SortOrder = -2;   // under blood pools and splats
			}
		}
	}
	return Fx;
}

void AAegisShockwaveFX::Start(const UAegisSlamFXSettings* InSettings, float InRadius, float InPower, bool bInWater, float InFloorZ)
{
	Settings = InSettings;
	Radius = InRadius;
	Power = InPower;
	bWater = bInWater;
	FloorZ = InFloorZ;
	const UAegisSlamFXSettings& S = *Settings;

	Ring->SetStaticMesh(S.RingMesh);
	Wall->SetStaticMesh(S.WallMesh);
	if (UMaterialInterface* M = bWater ? S.WaterRingMaterial : S.DustRingMaterial) { RingMid = UMaterialInstanceDynamic::Create(M, this); Ring->SetMaterial(0, RingMid); }
	if (UMaterialInterface* M = bWater ? S.WaterWallMaterial : S.DustWallMaterial) { WallMid = UMaterialInstanceDynamic::Create(M, this); Wall->SetMaterial(0, WallMid); }
	Ring->SetRelativeScale3D(FVector(0.05f));
	Wall->SetRelativeScale3D(FVector(0.05f));

	// Debris: concrete bits, or water drops on water.
	UStaticMesh* BitMesh = bWater ? S.WaterDropMesh.Get() : (S.DebrisMeshes.Num() > 0 ? S.DebrisMeshes[FMath::RandRange(0, S.DebrisMeshes.Num() - 1)].Get() : nullptr);
	if (BitMesh)
	{
		DebrisIsm->SetStaticMesh(BitMesh);
		if (UMaterialInterface* M = bWater ? S.WaterDropMaterial.Get() : S.DebrisMaterial.Get()) { DebrisIsm->SetMaterial(0, M); }
		const int32 Count = FMath::RoundToInt(FMath::Lerp(static_cast<float>(S.DebrisCountMin), static_cast<float>(S.DebrisCountMax), Power)) * (bWater ? 2 : 1);
		const FVector Origin = GetActorLocation();
		TArray<FTransform> Xfs;
		for (int32 i = 0; i < Count; ++i)
		{
			FBit B;
			const float Yaw = FMath::FRandRange(0.f, 2.f * PI);
			const FVector Out(FMath::Cos(Yaw), FMath::Sin(Yaw), 0.f);
			const float Speed = FMath::FRandRange(S.DebrisSpeedMin, FMath::Lerp(S.DebrisSpeedMin, S.DebrisSpeedMax, 0.35f + 0.65f * Power));
			const float Up = FMath::FRandRange(0.45f, 1.1f);
			B.P = Origin + Out * FMath::FRandRange(10.f, 45.f) + FVector(0.f, 0.f, 4.f);
			B.V = (Out * (bWater ? 0.45f : 1.f) + FVector(0.f, 0.f, Up * (bWater ? 1.6f : 1.f))).GetSafeNormal() * Speed;
			B.R = FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f));
			B.RV = FRotator(FMath::FRandRange(-720.f, 720.f), FMath::FRandRange(-720.f, 720.f), FMath::FRandRange(-720.f, 720.f));
			B.Scale = FMath::FRandRange(S.DebrisScaleMin, S.DebrisScaleMax) * (bWater ? 0.06f : 1.f);
			Debris.Add(B);
			Xfs.Add(FTransform(B.R, B.P, FVector(B.Scale)));
		}
		DebrisIsm->AddInstances(Xfs, false, true);
	}

	Flash->SetLightColor(S.FlashColor);
	Flash->SetAttenuationRadius(Radius * 1.3f);
	Flash->SetIntensity(bWater ? 0.f : FMath::Lerp(S.FlashIntensityMin, S.FlashIntensityMax, Power));
	SetLifeSpan(FMath::Max3(S.RingTime + S.RingFadeTime, S.WallTime, S.DebrisLife) + 0.2f);
}

void AAegisShockwaveFX::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Settings)
	{
		return;
	}
	const UAegisSlamFXSettings& S = *Settings;
	Age += DeltaSeconds;

	// Ring: shoots out to the full radius (ease out), then thins and fades.
	const float RingA = FMath::Clamp(Age / S.RingTime, 0.f, 1.f);
	const float RingEase = 1.f - FMath::Pow(1.f - RingA, 1.8f);   // readable from eye height: not all in the first frames
	const float RingFade = 1.f - FMath::Clamp((Age - S.RingTime * 0.6f) / S.RingFadeTime, 0.f, 1.f);
	Ring->SetRelativeScale3D(FVector(FMath::Max(0.02f, Radius / 100.f * RingEase), FMath::Max(0.02f, Radius / 100.f * RingEase), 1.f));
	if (RingMid) { RingMid->SetScalarParameterValue(TEXT("Fade"), RingFade); RingMid->SetScalarParameterValue(TEXT("Progress"), RingA); }
	Ring->SetVisibility(RingFade > 0.f);

	// Dust wall: rolls out slower, rises, hangs and thins out.
	const float WallA = FMath::Clamp(Age / S.WallTime, 0.f, 1.f);
	const float WallEase = 1.f - FMath::Pow(1.f - WallA, 2.2f);
	const float WallR = Radius * S.WallRadiusShare * FMath::Max(0.05f, WallEase) / 100.f;
	const float WallH = FMath::Lerp(S.WallHeightMin, S.WallHeightMax, Power) / 100.f * FMath::Clamp(WallA * 3.f, 0.15f, 1.f);
	Wall->SetRelativeScale3D(FVector(WallR, WallR, WallH));
	if (WallMid) { WallMid->SetScalarParameterValue(TEXT("Fade"), FMath::Sin(PI * FMath::Min(1.f, WallA * 1.15f + 0.04f)) * (1.f - WallA * 0.4f)); WallMid->SetScalarParameterValue(TEXT("Progress"), WallA); }
	Wall->SetVisibility(WallA < 1.f);

	// Flash: a hot pulse at the impact.
	Flash->SetIntensity(bWater ? 0.f : FMath::Lerp(S.FlashIntensityMin, S.FlashIntensityMax, Power) * FMath::Max(0.f, 1.f - Age / S.FlashTime));

	// Debris: ballistic, bounces twice on the floor, shrinks away at the end.
	if (Debris.Num() > 0)
	{
		TArray<FTransform> Xfs;
		Xfs.Reserve(Debris.Num());
		const float LifeLeft = S.DebrisLife - Age;
		const float Shrink = FMath::Clamp(LifeLeft / 0.4f, 0.f, 1.f);
		for (FBit& B : Debris)
		{
			if (B.Bounces < 3)
			{
				B.V.Z -= S.DebrisGravity * DeltaSeconds;
				B.P += B.V * DeltaSeconds;
				B.R += B.RV * DeltaSeconds;
				const float Ground = FloorZ + 3.f * B.Scale;
				if (B.P.Z < Ground && B.V.Z < 0.f)
				{
					B.P.Z = Ground;
					++B.Bounces;
					B.V = FVector(B.V.X * 0.45f, B.V.Y * 0.45f, -B.V.Z * 0.3f);
					B.RV *= 0.5f;
					if (bWater || B.V.Z < 40.f)
					{
						B.Bounces = 3;   // water drops vanish, bits come to rest
					}
				}
			}
			const float Sc = B.Scale * (bWater && B.Bounces >= 3 ? 0.f : Shrink);
			Xfs.Add(FTransform(B.R, B.P, FVector(FMath::Max(Sc, 0.001f))));
		}
		DebrisIsm->BatchUpdateInstancesTransforms(0, Xfs, true, true, true);
	}
}
