// GDD §14.3 Core classes · AAegisWeaponBase, GDD §6 Weapons, GDD §4.10 Weapon system

#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Data/AegisWeaponData.h"
#include "Data/AegisWeaponRules.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisCharacterMovementComponent.h"
#include "AegisGameplay.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "NiagaraComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisDetectionComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraDataInterfaceArrayFunctionLibrary.h"

static TAutoConsoleVariable<int32> CVarAegisWeaponDebug(
	TEXT("aegis.Weapon.Debug"), 0,
	TEXT("1 = draw weapon traces and log every shot."),
	ECVF_Cheat);

AAegisWeaponBase::AAegisWeaponBase()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetActorEnableCollision(false);

	ViewMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ViewMesh"));
	ViewMesh->SetupAttachment(RootComponent);
	ViewMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ViewMesh->SetCastShadow(false);
	ViewMesh->SetCanEverAffectNavigation(false);
	// Drawn with the camera's first-person depth scale, so it does not sink into walls.
	ViewMesh->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);

	MuzzleLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("MuzzleLight"));
	MuzzleLight->SetupAttachment(ViewMesh);
	MuzzleLight->SetVisibility(false);
	MuzzleLight->SetCastShadows(false);
	MuzzleLight->SetAttenuationRadius(600.f);
}

FVector AAegisWeaponBase::GetMuzzleLocation() const
{
	return ViewMesh->GetComponentTransform().TransformPosition(Data ? Data->MuzzleOffset : FVector::ZeroVector);
}

void AAegisWeaponBase::InitView()
{
	if (!Data)
	{
		return;
	}
	ViewMesh->SetStaticMesh(Data->ViewMesh);
	ViewMesh->SetRelativeTransform(FTransform(Data->ViewRotation, Data->ViewOffset, Data->ViewScale));
	MuzzleLight->SetRelativeLocation(Data->MuzzleOffset);
	MuzzleLight->SetLightColor(Data->MuzzleLightColor);
	MuzzleLight->SetIntensity(Data->MuzzleLightIntensity);

	// The weapon sits on the owner's camera (the player's first-person camera).
	if (UCameraComponent* Camera = GetOwner() ? GetOwner()->FindComponentByClass<UCameraComponent>() : nullptr)
	{
		AttachToComponent(Camera, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		const UAegisWeaponRules* Rules = Inventory ? Inventory->GetRules() : nullptr;
		if (Rules)
		{
			Camera->SetEnableFirstPersonScale(true);
			Camera->SetFirstPersonScale(Rules->ViewModelDepthScale);
		}
	}
}

void AAegisWeaponBase::UpdateView(float DeltaSeconds)
{
	if (!Data)
	{
		return;
	}
	Kick = FMath::FInterpTo(Kick, 0.f, DeltaSeconds, Data->ViewKickRecovery);
	const FVector Offset = Data->ViewOffset - FVector(Data->ViewKickBack * Kick, 0.f, 0.f);
	const FRotator Rot = (FRotator(Data->ViewKickPitch * Kick, 0.f, 0.f).Quaternion() * Data->ViewRotation.Quaternion()).Rotator();
	ViewMesh->SetRelativeLocationAndRotation(Offset, Rot);
	if (MuzzleLight->IsVisible() && LocalTime >= MuzzleLightOffTime)
	{
		MuzzleLight->SetVisibility(false);
	}
}

void AAegisWeaponBase::PlayShotEffects(const FVector& Aim, const TArray<FHitResult>& Hits, const TArray<FVector>& TraceEnds)
{
	if (!Data)
	{
		return;
	}
	Kick = FMath::Min(Kick + 1.f, 2.f);
	if (Data->MuzzleLightIntensity > 0.f)
	{
		MuzzleLight->SetVisibility(true);
		MuzzleLightOffTime = LocalTime + Data->MuzzleLightTime;
	}

	const FVector Muzzle = GetMuzzleLocation();
	if (Data->MuzzleFlashFX)
	{
		if (UNiagaraComponent* Flash = UNiagaraFunctionLibrary::SpawnSystemAttached(Data->MuzzleFlashFX, ViewMesh, NAME_None, Data->MuzzleOffset,
			FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, /*bAutoDestroy*/ true, /*bAutoActivate*/ false))
		{
			Flash->SetVariableVec3(TEXT("User.Direction"), Aim);
			Flash->SetVariableBool(TEXT("User.Trigger"), true);
			Flash->Activate(true);
			++EffectsSpawned;
		}
	}
	if (Data->TracerFX && TraceEnds.Num() > 0)
	{
		if (UNiagaraComponent* Tracer = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Data->TracerFX, Muzzle, Aim.Rotation(),
			FVector(1.f), /*bAutoDestroy*/ true, /*bAutoActivate*/ false))
		{
			Tracer->SetVariablePosition(TEXT("User.MuzzlePosition"), Muzzle);
			UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayVector(Tracer, TEXT("User.ImpactPositions"), TraceEnds);
			Tracer->SetVariableBool(TEXT("User.Trigger"), true);
			Tracer->Activate(true);
			++EffectsSpawned;
		}
	}

	// Impacts: one system for world hits, one for characters.
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		UNiagaraSystem* System = Pass == 0 ? Data->ImpactFX.Get() : Data->CharacterImpactFX.Get();
		if (!System)
		{
			continue;
		}
		TArray<FVector> Positions, Normals;
		for (const FHitResult& Hit : Hits)
		{
			const bool bCharacter = Hit.GetActor() && Hit.GetActor()->IsA<APawn>();
			if (bCharacter == (Pass == 1))
			{
				Positions.Add(Hit.ImpactPoint);
				Normals.Add(Hit.ImpactNormal);
			}
		}
		if (Positions.Num() == 0)
		{
			continue;
		}
		if (UNiagaraComponent* Impact = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, System, Positions[0], Normals[0].Rotation(),
			FVector(1.f), true, false))
		{
			UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayPosition(Impact, TEXT("User.ImpactPositions"), Positions);
			UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayVector(Impact, TEXT("User.ImpactNormals"), Normals);
			Impact->SetVariableInt(TEXT("User.NumberOfHits"), Positions.Num());
			Impact->SetVariablePosition(TEXT("User.MuzzlePosition"), Muzzle);
			Impact->Activate(true);
			++EffectsSpawned;
		}
	}
}

void AAegisWeaponBase::InitWeapon(const UAegisWeaponData* InData, UAegisWeaponInventoryComponent* InInventory)
{
	Data = InData;
	Inventory = InInventory;
	AmmoInMagazine = Data ? Data->MagazineSize : 0;
	bHasSuppressor = Data && Data->bStartsWithSuppressor;
	bSuppressorAttached = bHasSuppressor;
	InitView();
}

bool AAegisWeaponBase::IsSuppressed() const
{
	return (Data && Data->bSuppressed) || IsSuppressorAttached();
}

void AAegisWeaponBase::ToggleSuppressor()
{
	if (!bHasSuppressor)
	{
		return;
	}
	bSuppressorAttached = !bSuppressorAttached;
	UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] Suppressor %s"), bSuppressorAttached ? TEXT("on") : TEXT("off"));
	OnSuppressorChanged.Broadcast(bSuppressorAttached);
}

void AAegisWeaponBase::SetHasSuppressor(bool bHas, bool bAttached)
{
	bHasSuppressor = bHas;
	bSuppressorAttached = bHas && bAttached;
	OnSuppressorChanged.Broadcast(bSuppressorAttached);
}

void AAegisWeaponBase::SetEquipped(bool bInEquipped)
{
	bEquipped = bInEquipped;
	SetActorTickEnabled(bEquipped);
	SetActorHiddenInGame(!bEquipped);
	if (!bEquipped)
	{
		bTriggerHeld = false;
		bSemiShotPending = false;
		bAiming = false;
		CancelReload();
	}
	else
	{
		ResyncFireClock();
		// An empty magazine with ammo in the pool reloads as soon as the weapon is in hand.
		if (AmmoInMagazine <= 0)
		{
			StartReload();
		}
	}
}

bool AAegisWeaponBase::IsFullAuto() const
{
	if (!Data)
	{
		return false;
	}
	return Data->FireMode == EAegisFireMode::Automatic || (Data->AltFire == EAegisAltFire::ToggleFullAuto && bFullAuto);
}

float AAegisWeaponBase::CurrentRPM() const
{
	if (!Data)
	{
		return 1.f;
	}
	const bool bToggled = Data->AltFire == EAegisAltFire::ToggleFullAuto && bFullAuto;
	return FMath::Max(1.f, bToggled ? Data->FullAutoRPM : Data->RPM);
}

bool AAegisWeaponBase::HasAnyAmmo() const
{
	return AmmoInMagazine > 0 || (Data && Inventory && Inventory->GetReserve(Data->AmmoPool) > 0);
}

void AAegisWeaponBase::ResyncFireClock()
{
	// No "saved up" shots after idling, reloading or switching.
	NextFireTime = FMath::Max(NextFireTime, LocalTime);
}

void AAegisWeaponBase::StartFire()
{
	bTriggerHeld = true;
	bSemiShotPending = true;
	ResyncFireClock();
	TryFire();
}

void AAegisWeaponBase::StopFire()
{
	bTriggerHeld = false;
}

void AAegisWeaponBase::AltFirePressed()
{
	if (!Data || !bEquipped)
	{
		return;
	}

	switch (Data->AltFire)
	{
	case EAegisAltFire::AimZoom:
		bAiming = true;
		break;
	case EAegisAltFire::ToggleFullAuto:
		bFullAuto = !bFullAuto;
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: %s"), *Data->WeaponId.ToString(), bFullAuto ? TEXT("full auto") : TEXT("semi auto"));
		break;
	default:
		break;
	}
}

void AAegisWeaponBase::AltFireReleased()
{
	if (Data && Data->AltFire == EAegisAltFire::AimZoom)
	{
		bAiming = false;
	}
}

void AAegisWeaponBase::StartReload()
{
	if (!Data || !Inventory || bReloading || AmmoInMagazine >= Data->MagazineSize || Inventory->GetReserve(Data->AmmoPool) <= 0)
	{
		return;
	}

	bReloading = true;
	ReloadEndTime = LocalTime + Data->ReloadTime;
	if (CVarAegisWeaponDebug.GetValueOnGameThread() > 0)
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: reload (%.2f s)"), *Data->WeaponId.ToString(), Data->ReloadTime);
	}
}

void AAegisWeaponBase::CancelReload()
{
	bReloading = false;
}

void AAegisWeaponBase::FinishReload()
{
	bReloading = false;
	if (!Data || !Inventory)
	{
		return;
	}

	AmmoInMagazine += Inventory->ConsumeReserve(Data->AmmoPool, Data->MagazineSize - AmmoInMagazine);
	ResyncFireClock();
}

void AAegisWeaponBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Own clock: DeltaSeconds already carries this actor's time dilation (Chrono Reflex, M0 step 7).
	LocalTime += DeltaSeconds;
	UpdateView(DeltaSeconds);

	if (bReloading && LocalTime >= ReloadEndTime)
	{
		FinishReload();
	}

	TryFire();
}

void AAegisWeaponBase::TryFire()
{
	if (!Data || !bEquipped || bReloading || (Inventory && Inventory->IsSwitching()))
	{
		return;
	}

	const bool bAuto = IsFullAuto();
	const double Interval = 60.0 / CurrentRPM();

	// Several shots in one frame are possible at low frame rates (1100 RPM = one shot every 54 ms).
	for (int32 Guard = 0; Guard < 16; ++Guard)
	{
		const bool bWantsShot = bAuto ? bTriggerHeld : bSemiShotPending;
		if (!bWantsShot || LocalTime < NextFireTime || bReloading)
		{
			break;
		}

		bSemiShotPending = false;
		if (!FireShot())
		{
			break;
		}
		NextFireTime += Interval;
	}
}

float AAegisWeaponBase::DamageFalloff(float Distance) const
{
	if (!Data || Distance <= Data->FalloffStartRange)
	{
		return 1.f;
	}
	if (Distance >= Data->FalloffEndRange || Data->FalloffEndRange <= Data->FalloffStartRange)
	{
		return Data->FalloffMinMultiplier;
	}
	const float Alpha = (Distance - Data->FalloffStartRange) / (Data->FalloffEndRange - Data->FalloffStartRange);
	return FMath::Lerp(1.f, Data->FalloffMinMultiplier, Alpha);
}

bool AAegisWeaponBase::FireShot()
{
	if (AmmoInMagazine <= 0)
	{
		bTriggerHeld = false;
		bSemiShotPending = false;
		if (Data && Inventory && Inventory->GetReserve(Data->AmmoPool) > 0)
		{
			StartReload();
		}
		else if (Inventory)
		{
			// GDD §4.10: dry-fire click, then switch to the next weapon that has ammo.
			Inventory->HandleOutOfAmmo(this);
		}
		return false;
	}

	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	AController* OwnerController = OwnerPawn ? OwnerPawn->GetController() : nullptr;
	if (!OwnerController)
	{
		return false;
	}

	--AmmoInMagazine;
	++ShotsFired;
	if (OwnerPawn->IsPlayerControlled())
	{
		// GDD §4.9: enemies hear the shot (500 cm suppressed, 4000 cm otherwise).
		UAegisDetectionComponent::ReportNoise(this, OwnerPawn->GetActorLocation(),
			IsSuppressed() ? EAegisNoiseType::SuppressedGunshot : EAegisNoiseType::Gunshot, OwnerPawn);
	}

	FVector ViewLocation;
	FRotator ViewRotation;
	OwnerController->GetPlayerViewPoint(ViewLocation, ViewRotation);
	const FVector Aim = ViewRotation.Vector();

	// GDD §4.2: sliding makes the weapon more accurate.
	float SpreadDeg = Data->SpreadDegrees;
	const UAegisCharacterMovementComponent* Move = OwnerPawn->FindComponentByClass<UAegisCharacterMovementComponent>();
	const UAegisWeaponRules* Rules = Inventory ? Inventory->GetRules() : nullptr;
	if (Move && Move->IsSliding() && Rules)
	{
		SpreadDeg *= Rules->SlideSpreadMultiplier;
	}
	const float SpreadRad = FMath::DegreesToRadians(SpreadDeg);

	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisWeaponTrace), /*bTraceComplex*/ false);
	Params.AddIgnoredActor(this);
	Params.AddIgnoredActor(OwnerPawn);
	Params.bReturnPhysicalMaterial = false;

	const bool bDebug = CVarAegisWeaponDebug.GetValueOnGameThread() > 0;
	TMap<TObjectPtr<AActor>, float> DamageByTarget;
	TSet<TObjectPtr<AActor>> HeadshotTargets;
	int32 PelletsHit = 0;
	int32 Headshots = 0;
	TArray<FHitResult> EffectHits;
	TArray<FVector> TraceEnds;

	for (int32 Pellet = 0; Pellet < Data->PelletsPerShot; ++Pellet)
	{
		const FVector Dir = SpreadRad > 0.f ? FMath::VRandCone(Aim, SpreadRad) : Aim;
		const FVector End = ViewLocation + Dir * Data->MaxRange;

		FHitResult Hit;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, ViewLocation, End, ECC_Visibility, Params);

		if (bDebug)
		{
			DrawDebugLine(GetWorld(), ViewLocation, bHit ? Hit.ImpactPoint : End, bHit ? FColor::Red : FColor::Silver, false, 1.f, 0, 0.5f);
		}
		TraceEnds.Add(bHit ? FVector(Hit.ImpactPoint) : End);
		if (bHit)
		{
			EffectHits.Add(Hit);
		}

		AActor* HitActor = bHit ? Hit.GetActor() : nullptr;
		if (!HitActor)
		{
			continue;
		}

		const bool bHead = (Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("Head")))
			|| Hit.BoneName.ToString().Contains(TEXT("head"));

		float PelletDamage = Data->Damage * DamageFalloff(Hit.Distance) * (IsSuppressorAttached() ? Data->SuppressorDamageMultiplier : 1.f);
		if (bHead)
		{
			PelletDamage *= Data->HeadshotMultiplier;
			++Headshots;
			HeadshotTargets.Add(HitActor);
		}

		++PelletsHit;
		DamageByTarget.FindOrAdd(HitActor) += PelletDamage;
		if (AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(HitActor))
		{
			Enemy->NoteBulletHit(Hit, Dir);   // the limbs this shot hit come off if it kills
		}
	}

	// One damage event per target per shot (a Breacher blast is one hit, not nine).
	for (const TPair<TObjectPtr<AActor>, float>& Pair : DamageByTarget)
	{
		UAegisDamageLibrary::ApplyDamage(OwnerPawn, Pair.Key, Pair.Value, Data->DamageType, nullptr, HeadshotTargets.Contains(Pair.Key));
	}

	if (bDebug)
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("%s shot #%d: %d/%d pellets hit, %d head, mag %d, pool %d"),
			*Data->WeaponId.ToString(), ShotsFired, PelletsHit, Data->PelletsPerShot, Headshots, AmmoInMagazine,
			Inventory ? Inventory->GetReserve(Data->AmmoPool) : 0);
	}

	// Recoil: a small upward camera kick.
	if (APlayerController* PC = Cast<APlayerController>(OwnerController))
	{
		FRotator Control = PC->GetControlRotation();
		Control.Pitch = FRotator::NormalizeAxis(Control.Pitch) + Data->RecoilPitch;
		PC->SetControlRotation(Control);
	}

	PlayShotEffects(Aim, EffectHits, TraceEnds);
	OnShotFired.Broadcast(PelletsHit, Headshots);

	// Empty magazine with ammo in the pool: reload by itself.
	if (AmmoInMagazine <= 0 && Inventory && Inventory->GetReserve(Data->AmmoPool) > 0)
	{
		StartReload();
	}
	return true;
}
