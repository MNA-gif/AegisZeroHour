// GDD §7.2 Kriyojenik Kapsül Salonu · AAegisNitrogenTank

#include "Environment/AegisNitrogenTank.h"
#include "Environment/AegisShotFX.h"
#include "AegisGameplay.h"
#include "Environment/AegisFreezeComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

namespace AegisNitrogen
{
	static const TCHAR* CloudMesh = TEXT("/Engine/BasicShapes/Sphere.Sphere");
	static const TCHAR* CloudMaterial = TEXT("/Game/Aegis/Materials/Ch2/M_NitrogenCloud.M_NitrogenCloud");
	static const TCHAR* BurstSound = TEXT("/Game/Aegis/Audio/SFX/Ch2/SFX_Nitrogen_Burst.SFX_Nitrogen_Burst");
}

AAegisNitrogenTank::AAegisNitrogenTank()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Cloud = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Cloud"));
	Cloud->SetupAttachment(Mesh);
	Cloud->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Cloud->SetCastShadow(false);
	Cloud->SetVisibility(false);
	Cloud->SetUsingAbsoluteScale(true);
	Cloud->SetCanEverAffectNavigation(false);
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Mesh);
	Glow->SetRelativeLocation(FVector(0.f, 0.f, 120.f));
	Glow->SetIntensity(60.f);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetAttenuationRadius(450.f);
	Glow->SetLightColor(FLinearColor(0.45f, 0.75f, 1.f));
	Glow->SetCastShadows(false);
	Tags.Add(TEXT("NitrogenTank"));
}

void AAegisNitrogenTank::BeginPlay()
{
	Super::BeginPlay();
	OnBroken.AddUniqueDynamic(this, &AAegisNitrogenTank::HandleBroken);
	if (UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, AegisNitrogen::CloudMesh)) { Cloud->SetStaticMesh(Sphere); }
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, AegisNitrogen::CloudMaterial))
	{
		CloudMID = UMaterialInstanceDynamic::Create(M, this);
		Cloud->SetMaterial(0, CloudMID);
	}
}

void AAegisNitrogenTank::HandleBroken(AAegisBreakableProp* /*Prop*/)
{
	Burst();
}

void AAegisNitrogenTank::Burst()
{
	if (bBurst) { return; }
	bBurst = true;
	if (!IsBroken()) { Break(GetActorLocation() + FVector(0.f, 0.f, 100.f), 1.5f); }   // Break() calls back into here: bBurst stops it
	const FVector At = Mesh->Bounds.Origin;
	LastFrozen = UAegisFreezeComponent::FreezeInRadius(this, At, FreezeRadius, FreezeSeconds, this);

	if (APawn* P = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		if (FVector::Dist(P->GetActorLocation(), At) <= FreezeRadius)
		{
			P->CustomTimeDilation = PlayerSlowScale;
			SlowedPlayer = P;
			SlowUntil = GetWorld()->GetTimeSeconds() + PlayerSlowSeconds;
		}
	}
	if (USoundBase* S = LoadObject<USoundBase>(nullptr, AegisNitrogen::BurstSound)) { UGameplayStatics::PlaySoundAtLocation(this, S, At); }
	Cloud->SetWorldLocation(At);
	AegisShotFX::Burst(GetWorld(), TEXT("Nitrogen"), At, FVector::UpVector, FreezeRadius * 0.6f);   // GDD §21.12: ring, shards, clouds along the floor
	Cloud->SetVisibility(true);
	Glow->SetIntensity(400.f);
	BurstAt = GetWorld()->GetTimeSeconds();
	SetActorTickEnabled(true);
	UE_LOG(LogAegisGameplay, Log, TEXT("%s burst: %d enemies frozen"), *GetName(), LastFrozen);
}

void AAegisNitrogenTank::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = GetWorld()->GetTimeSeconds();
	if (SlowUntil > 0.0 && Now >= SlowUntil)
	{
		if (APawn* P = SlowedPlayer.Get()) { P->CustomTimeDilation = 1.f; }
		SlowUntil = 0.0;
	}
	if (BurstAt >= 0.0)
	{
		const float T = float(Now - BurstAt) / FMath::Max(CloudSeconds, 0.1f);
		// The cloud rolls out to the freeze radius in the first 15 %, then thins out.
		const float Grow = FMath::Clamp(T / 0.15f, 0.f, 1.f);
		const float R = FreezeRadius * (0.35f + 0.65f * FMath::Sqrt(Grow)) * (1.f + 0.15f * T);
		Cloud->SetWorldScale3D(FVector(R / 50.f, R / 50.f, R / 80.f));   // the engine sphere is 100 cm across
		if (CloudMID) { CloudMID->SetScalarParameterValue(TEXT("Opacity"), 0.85f * (1.f - FMath::Clamp(T, 0.f, 1.f))); }
		Glow->SetIntensity(400.f * FMath::Max(0.f, 1.f - 3.f * T));
		if (T >= 1.f)
		{
			Cloud->SetVisibility(false);
			BurstAt = -1.0;
		}
	}
	if (BurstAt < 0.0 && SlowUntil <= 0.0) { SetActorTickEnabled(false); }
}
