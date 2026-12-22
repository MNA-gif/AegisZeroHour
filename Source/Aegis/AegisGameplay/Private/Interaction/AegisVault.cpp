// GDD §7.3 Ganimet · AAegisVault (see header).

#include "Interaction/AegisVault.h"

#include "AegisGameplay.h"
#include "Arena/AegisDrillPit.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Companion/AegisCompanion.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/AegisWeaponPickup.h"
#include "Sound/SoundBase.h"

AAegisVault::AAegisVault()
{
	PrimaryActorTick.bCanEverTick = true;
	Crate = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Crate"));
	RootComponent = Crate;
	Lid = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lid"));
	Lid->SetupAttachment(Crate);
	Lid->SetRelativeLocation(FVector(0.f, 72.f, 120.f));
	Lid->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Lid->SetCanEverAffectNavigation(false);
	Inside = CreateDefaultSubobject<UPointLightComponent>(TEXT("Inside"));
	Inside->SetupAttachment(Crate);
	Inside->SetRelativeLocation(FVector(0.f, 0.f, 105.f));
	Inside->SetIntensityUnits(ELightUnits::Candelas);
	Inside->SetIntensity(0.f);
	Inside->SetAttenuationRadius(700.f);
	Inside->SetLightColor(FLinearColor(0.45f, 0.75f, 1.f));
	Inside->SpecularScale = 0.f;
}

void AAegisVault::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!P || (Pit && !Pit->IsOver())) { return; }
	AAegisCompanion* Emre = nullptr;
	for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { Emre = *It; break; }
	const FVector Front = GetActorLocation() - GetActorRightVector() * 150.f;   // the lid opens to the back (+y)
	if (!bStarted)
	{
		if (FVector::Dist(P->GetActorLocation(), GetActorLocation()) > StartDistance) { return; }
		bStarted = true;
		if (Emre)
		{
			Emre->bFollowing = false;
			// Too far away (he climbs out of the pit): he comes in through the door behind the player instead of making them wait.
			if (FVector::Dist(Emre->GetActorLocation(), Front) > 2600.f) { Emre->TeleportTo(P->GetActorLocation() - P->GetActorForwardVector() * 260.f, P->GetActorRotation()); }
			Emre->MoveNear(Front);
		}
	}
	Waited += DeltaSeconds;
	if (!bWorking)
	{
		if (Emre && FVector::Dist2D(Emre->GetActorLocation(), Front) > 140.f && Waited < 9.f) { return; }
		bWorking = true;
		if (Emre) { Emre->SetActorRotation(FRotator(0.f, (GetActorLocation() - Emre->GetActorLocation()).Rotation().Yaw, 0.f)); }
		if (!EmreLine.IsEmpty()) { if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(TEXT("Emre"), EmreLine, 3.6f); } }
		if (LockSound) { UGameplayStatics::PlaySoundAtLocation(this, LockSound, GetActorLocation()); }
	}
	Working += DeltaSeconds;
	if (Working < LockSeconds) { return; }
	if (Opened <= 0.f && OpenSound) { UGameplayStatics::PlaySoundAtLocation(this, OpenSound, GetActorLocation()); }
	Opened = FMath::Min(1.f, Opened + DeltaSeconds / FMath::Max(OpenSeconds, 0.1f));
	const float K = Opened * Opened * (3.f - 2.f * Opened);
	Lid->SetRelativeRotation(FRotator(0.f, 0.f, -OpenAngle * K));
	Inside->SetIntensity(26.f * K);
	if (Opened >= 1.f)
	{
		if (Pickup) { Pickup->Unlock(); }
		if (Emre) { Emre->bFollowing = true; }
		SetActorTickEnabled(false);
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: open"), *GetName());
	}
}
