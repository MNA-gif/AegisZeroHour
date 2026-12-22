// GDD §14.3 Core classes · AAegisWeaponBase, GDD §6 Weapons, GDD §4.10 Weapon system

#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisBladeWave.h"
#include "Environment/AegisBreakableProp.h"
#include "Data/AegisBreakableData.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "AbilitySystemInterface.h"
#include "GAS/AegisCombatant.h"
#include "AegisPlayerCharacter.h"
#include "Data/AegisFeelTuning.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisWeaponData.h"
#include "Data/AegisWeaponRules.h"
#include "Combat/AegisBulletHoleSubsystem.h"
#include "Data/AegisBulletHoleSettings.h"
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
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "NiagaraComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisModStore.h"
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
	ViewMesh->SetReceivesDecals(false);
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
	if (Data->SlideMesh && !SlidePart) { SlidePart = MakePart(Data->SlideMesh); }
	if (Data->MagazineMesh && !MagazinePart) { MagazinePart = MakePart(Data->MagazineMesh); }
	if (Data->BeamMesh && !BeamPart) { InitBeam(); }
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

UStaticMeshComponent* AAegisWeaponBase::MakePart(UStaticMesh* Mesh)
{
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this);
	Part->SetStaticMesh(Mesh);
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Part->SetCastShadow(false);
	Part->SetReceivesDecals(false);
	Part->SetCanEverAffectNavigation(false);
	Part->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	Part->SetupAttachment(ViewMesh);
	Part->RegisterComponent();
	return Part;
}

bool AAegisWeaponBase::IsMelee() const
{
	return Data && Data->Kind == EAegisWeaponKind::Melee;
}

int32 AAegisWeaponBase::GetSpareAmmo() const
{
	if (!Data || !Inventory) { return 0; }
	return Data->bInfiniteReserve ? MAX_int32 : Inventory->GetReserve(Data->AmmoPool);
}

void AAegisWeaponBase::UpdateParts(float DeltaSeconds, float MoveSlide, int32 MagazineState, float Fall, const FTransform& HandWorld)
{
	if (!Data) { return; }
	if (BeamPart) { UpdateBeam(DeltaSeconds); }
	if (SlidePart)
	{
		// A shot throws it back at once, the spring brings it home; an empty magazine holds it back until a fresh one is in
		// and the hand has pulled the slide (the last key of the reload move that holds it open).
		float Release = 0.5f;
		for (const FAegisFPScalarKey& Key : Data->ReloadMove.Slide)
		{
			if (Key.Value >= 0.5f) { Release = FMath::Max(Release, Key.Time / FMath::Max(0.01f, Data->ReloadMove.Duration)); }
		}
		const bool bHeldBack = AmmoInMagazine <= 0 && (!bReloading || MagazineState != 0 || GetReloadProgress() < Release);
		SlideBack = bHeldBack ? 1.f : FMath::Max(0.f, SlideBack - DeltaSeconds / Data->SlideReturnTime);
		SlidePart->SetRelativeLocation(Data->SlideTravel * FMath::Max(SlideBack, MoveSlide));
	}
	if (MagazinePart)
	{
		MagazinePart->SetHiddenInGame(MagazineState == 3 || ViewMesh->bHiddenInGame);
		if (MagazineState == 2)
		{
			// Where the magazine sits when this hand holds it in the well, moved along with the hand.
			MagazinePart->SetWorldTransform(Data->LeftHandMagazine.Inverse() * HandWorld);
		}
		else
		{
			const FVector Down = ViewMesh->GetComponentQuat().UnrotateVector(FVector::DownVector);
			const FVector Out = FVector(0.f, -0.12f, -1.f).GetSafeNormal() * FMath::Min(Fall * 160.f, 14.f);   // slides out of the grip, then falls
			MagazinePart->SetRelativeLocationAndRotation(MagazineState == 1 ? Out + Down * 490.f * FMath::Square(FMath::Max(0.f, Fall - 0.06f)) : FVector::ZeroVector,
				MagazineState == 1 ? FRotator(0.f, 0.f, FMath::Max(0.f, Fall - 0.06f) * 160.f) : FRotator::ZeroRotator);
		}
	}
}

void AAegisWeaponBase::InitBeam()
{
	BeamPart = MakePart(Data->BeamMesh);
	BeamPart->SetHiddenInGame(true);
	BeamLight = NewObject<UPointLightComponent>(this);
	BeamLight->SetupAttachment(ViewMesh);
	BeamLight->SetRelativeLocation(FMath::Lerp(Data->BeamRoot, Data->BeamTip, 0.45f));
	BeamLight->SetCastShadows(false);
	BeamLight->SetLightColor(Data->BeamLightColor);
	BeamLight->SetAttenuationRadius(Data->BeamLightRadius);
	BeamLight->SetIntensity(0.f);
	BeamLight->RegisterComponent();
	if (Data->BeamHum)
	{
		BeamAudio = NewObject<UAudioComponent>(this);
		BeamAudio->SetupAttachment(RootComponent);
		BeamAudio->bAutoActivate = false;
		BeamAudio->bAllowSpatialization = false;
		BeamAudio->SetSound(Data->BeamHum);
		BeamAudio->RegisterComponent();
	}
	if (Data->BeamTrailMaterial)
	{
		BeamTrail = NewObject<UProceduralMeshComponent>(this);
		BeamTrail->SetupAttachment(RootComponent);
		BeamTrail->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BeamTrail->SetCastShadow(false);
		BeamTrail->SetReceivesDecals(false);
		BeamTrail->SetCanEverAffectNavigation(false);
		BeamTrail->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		BeamTrail->RegisterComponent();
		BeamTrail->SetVisibility(false);
	}
}

void AAegisWeaponBase::FlashBeam()
{
	if (BeamPart) { BeamFlashNow = 1.f; }
}

void AAegisWeaponBase::LaunchBladeWave(const FVector& From, const FRotator& Aim, float CutAngle)
{
	if (!Data || !Data->HeavyWave.Mesh || !GetWorld()) { return; }
	FActorSpawnParameters Params;
	Params.Owner = this;
	Params.Instigator = Cast<APawn>(GetOwner());
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FRotator Rot = (Aim.Quaternion() * FRotator(0.f, 0.f, 90.f - CutAngle).Quaternion()).Rotator();
	if (AAegisBladeWave* Wave = GetWorld()->SpawnActor<AAegisBladeWave>(From + Aim.Vector() * Data->HeavyWave.StartDistance, Rot, Params))
	{
		Wave->Launch(this, Data->HeavyWave, Data->BeamLightColor);
		++EffectsSpawned;
	}
}

void AAegisWeaponBase::UpdateBeam(float DeltaSeconds)
{
	const bool bShown = bEquipped && ViewMesh->IsVisible() && !ViewMesh->bHiddenInGame;
	BeamClock = bShown ? BeamClock + DeltaSeconds : 0.f;
	BeamLit = FMath::Clamp((BeamClock - Data->BeamIgniteDelay) / Data->BeamIgniteTime, 0.f, 1.f);
	BeamFlashNow = FMath::Max(0.f, BeamFlashNow - DeltaSeconds / Data->BeamFlashTime);

	// Speed of the tip as the eye sees it (camera space), so turning the head draws no trail.
	const FTransform View = ViewMesh->GetRelativeTransform();
	const float Speed = bHasBeamView && DeltaSeconds > KINDA_SMALL_NUMBER
		? static_cast<float>(FVector::Dist(View.TransformPosition(Data->BeamTip), LastBeamView.TransformPosition(Data->BeamTip))) / DeltaSeconds : 0.f;
	const float Fast = FMath::SmoothStep(Data->BeamTrailMinSpeed, FMath::Max(Data->BeamTrailMinSpeed + 1.f, Data->BeamTrailFullSpeed), Speed) * BeamLit;
	BeamSwing = FMath::FInterpTo(BeamSwing, Fast, DeltaSeconds, Fast > BeamSwing ? 30.f : 9.f);

	BeamPart->SetHiddenInGame(BeamLit <= 0.f || !bShown);
	BeamPart->SetScalarParameterValueOnMaterials(TEXT("Ignite"), FMath::Min(BeamLit, BeamKeep >= 0.999f ? 1.f : BeamKeep / 1.1f));
	BeamPart->SetScalarParameterValueOnMaterials(TEXT("Swing"), FMath::Max(BeamSwing, BeamFlashNow));
	const float Flicker = 0.9f + 0.1f * FMath::PerlinNoise1D(BeamClock * 17.f);
	BeamLight->SetIntensity(Data->BeamLightIntensity * BeamLit * Flicker * (1.f + 0.6f * BeamSwing + (Data->BeamFlash - 1.f) * FMath::Square(BeamFlashNow)));
	if (BeamAudio)
	{
		if (BeamLit > 0.f && !BeamAudio->IsPlaying()) { BeamAudio->Play(); }
		else if (BeamLit <= 0.f && BeamAudio->IsPlaying()) { BeamAudio->Stop(); }
		BeamAudio->SetVolumeMultiplier(FMath::Max(0.001f, Data->BeamHumVolume * BeamLit * (1.f + Data->BeamHumSwingVolume * BeamSwing)));
		BeamAudio->SetPitchMultiplier(1.f + Data->BeamHumSwingPitch * BeamSwing);
	}
	if (BeamTrail) { UpdateBeamTrail(DeltaSeconds, View, bShown ? Fast : 0.f); }
	LastBeamView = View;
	bHasBeamView = bShown;
}

void AAegisWeaponBase::UpdateBeamTrail(float DeltaSeconds, const FTransform& View, float Strength)
{
	constexpr int32 Rows = 40, Sub = 5;
	BeamTrailNow = Strength;
	for (FBeamSample& S : BeamSamples) { S.Age += DeltaSeconds; }
	BeamSamples.RemoveAll([this](const FBeamSample& S) { return S.Age >= Data->BeamTrailTime; });
	if (Strength > 0.f || BeamSamples.Num() > 0)
	{
		// Steps in between, turned and not only moved, so a fast swing draws an arc.
		const float From = BeamSamples.Num() > 0 ? BeamSamples[0].Strength : 0.f;
		for (int32 I = 1; I <= Sub; ++I)
		{
			const float A = static_cast<float>(I) / Sub;
			FTransform Mid = View;
			if (bHasBeamView) { Mid.Blend(LastBeamView, View, A); }
			BeamSamples.Insert({ Mid.TransformPosition(Data->BeamRoot), Mid.TransformPosition(Data->BeamTip), DeltaSeconds * (1.f - A), FMath::Lerp(From, Strength, A) }, 0);
		}
	}
	if (BeamSamples.Num() > 600) { BeamSamples.SetNum(600); }
	const bool bDraw = BeamSamples.Num() >= 2;
	if (BeamTrail->IsVisible() != bDraw) { BeamTrail->SetVisibility(bDraw); }
	if (!bDraw) { return; }

	TArray<FVector> Points, Normals;
	TArray<FVector2D> UVs;
	TArray<FLinearColor> Colors;
	int32 At = 0;
	for (int32 I = 0; I < Rows; ++I)
	{
		// Rows at even ages, so the trail is as long at 30 as at 240 frames per second.
		const float Age = Data->BeamTrailTime * I / (Rows - 1);
		while (At < BeamSamples.Num() - 2 && BeamSamples[At + 1].Age < Age) { ++At; }
		const FBeamSample& A = BeamSamples[At];
		const FBeamSample& B = BeamSamples[At + 1];
		const float K = B.Age > A.Age ? FMath::Clamp((Age - A.Age) / (B.Age - A.Age), 0.f, 1.f) : 1.f;
		const FBeamSample S{ FMath::Lerp(A.Root, B.Root, K), FMath::Lerp(A.Tip, B.Tip, K), FMath::Lerp(A.Age, B.Age, K), FMath::Lerp(A.Strength, B.Strength, K) };
		const float U = FMath::Clamp(S.Age / Data->BeamTrailTime, 0.f, 1.f);
		for (int32 J = 0; J < 2; ++J)
		{
			Points.Add(J == 0 ? S.Root : S.Tip);
			Normals.Add(FVector::BackwardVector);
			UVs.Add(FVector2D(U, J));
			Colors.Add(FLinearColor(S.Strength, S.Strength, S.Strength, S.Strength));
		}
	}
	if (BeamTrail->GetNumSections() == 0)
	{
		TArray<int32> Tris;
		for (int32 I = 0; I < Rows - 1; ++I)
		{
			const int32 K = I * 2;
			Tris.Append({ K, K + 1, K + 2, K + 1, K + 3, K + 2 });
		}
		BeamTrail->CreateMeshSection_LinearColor(0, Points, Tris, Normals, UVs, Colors, TArray<FProcMeshTangent>(), false);
		BeamTrail->SetMaterial(0, Data->BeamTrailMaterial);
	}
	else
	{
		BeamTrail->UpdateMeshSection_LinearColor(0, Points, Normals, UVs, Colors, TArray<FProcMeshTangent>());
	}
}

void AAegisWeaponBase::PlayStrikeImpact(const FHitResult& Hit)
{
	FlashBeam();
	// A body gets the effect for characters (or none, the wound does the rest): the one for walls is a cloud of concrete dust.
	UNiagaraSystem* System = !Data ? nullptr : Cast<APawn>(Hit.GetActor()) ? Data->CharacterImpactFX.Get() : Data->ImpactFX.Get();
	if (!System) { return; }
	if (UNiagaraComponent* Impact = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, System, Hit.ImpactPoint, Hit.ImpactNormal.Rotation(), FVector(1.f), true, false))
	{
		UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayPosition(Impact, TEXT("User.ImpactPositions"), { FVector(Hit.ImpactPoint) });
		UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayVector(Impact, TEXT("User.ImpactNormals"), { FVector(Hit.ImpactNormal) });
		Impact->SetVariableInt(TEXT("User.NumberOfHits"), 1);
		Impact->SetVariablePosition(TEXT("User.MuzzlePosition"), GetMuzzleLocation());
		Impact->Activate(true);
		++EffectsSpawned;
	}
}

void AAegisWeaponBase::UpdateView(float DeltaSeconds)
{
	if (!Data)
	{
		return;
	}
	UpdatePowerStrips();
	for (UStaticMeshComponent* Strip : PowerStrips)
	{
		if (Strip && Strip->IsVisible() != ViewMesh->IsVisible()) { Strip->SetVisibility(ViewMesh->IsVisible()); }
	}
	Kick = FMath::FInterpTo(Kick, 0.f, DeltaSeconds, Data->ViewKickRecovery);
	ApplyViewTransform();
	if (MuzzleLight->IsVisible() && LocalTime >= MuzzleLightOffTime)
	{
		MuzzleLight->SetVisibility(false);
	}
}

void AAegisWeaponBase::ApplyViewTransform()
{
	if (!Data)
	{
		return;
	}
	// Kick, then the rig's motion rotating the whole model around its rest point (the hands follow through the grips).
	const FQuat Proc = ProcRotation.Quaternion();
	const bool bHasSight = !Data->SightOffset.IsNearlyZero();
	const float KickView = Kick * (bHasSight ? FMath::Lerp(1.f, Data->AimViewKick, AimAlpha) : 1.f);
	const FVector Local = -FVector(Data->ViewKickBack * KickView, 0.f, 0.f);
	if (const UAegisWeaponRules* Rules = bEquipped && Inventory ? Inventory->GetRules() : nullptr)
	{
		if (UCameraComponent* Camera = Cast<UCameraComponent>(GetRootComponent() ? GetRootComponent()->GetAttachParent() : nullptr))
		{
			Camera->SetFirstPersonScale(bHasSight ? FMath::Lerp(Rules->ViewModelDepthScale, Rules->ViewModelAimDepthScale, AimAlpha) : Rules->ViewModelDepthScale);
		}
	}
	// Not in GDD (Karahan 21.12.2026): aiming brings the sight window onto the eye line (barrel along the view).
	FVector RestOffset = Data->ViewOffset;
	FQuat RestRot = Data->ViewRotation.Quaternion();
	if (bHasSight && AimAlpha > 0.f)
	{
		const float A = FMath::SmoothStep(0.f, 1.f, AimAlpha);
		const FQuat AimRot = Data->AimRotation.Quaternion();
		const FVector AimOffset = FVector(Data->AimEyeDistance, 0.f, 0.f) - AimRot.RotateVector(Data->SightOffset * Data->ViewScale);
		RestOffset = FMath::Lerp(RestOffset, AimOffset, A);
		RestRot = FQuat::Slerp(RestRot, AimRot, A);
	}
	const FVector Offset = RestOffset + ProcLocation + Proc.RotateVector(Local);
	const FRotator KickNow(Data->ViewKickPitch * KickView, KickRot.Yaw * KickView, KickRot.Roll * KickView);
	const FQuat Rot = Proc * KickNow.Quaternion() * RestRot;
	ViewMesh->SetRelativeLocationAndRotation(Offset, Rot);
}

float AAegisWeaponBase::GetReloadProgress() const
{
	if (!bReloading || !Data)
	{
		return 0.f;
	}
	const float Total = FMath::Max(0.01f, ReloadDuration);
	return FMath::Clamp(1.f - static_cast<float>(ReloadEndTime - LocalTime) / Total, 0.f, 1.f);
}

void AAegisWeaponBase::PlayShotEffects(const FVector& Aim, const TArray<FHitResult>& Hits, const TArray<FVector>& TraceEnds)
{
	if (!Data)
	{
		return;
	}
	const int32 Power = GetPowerLevel();
	const AAegisPlayerCharacter* PowerOwner = Cast<AAegisPlayerCharacter>(GetOwner());
	const UAegisFeelTuning* PowerFeel = PowerOwner ? PowerOwner->GetFeelTuning() : nullptr;
	const float KickStep = 1.f + (PowerFeel ? PowerFeel->UpgradeViewKickPerLevel * Power : 0.f);
	Kick = FMath::Min(Kick + KickStep, 2.f * KickStep);
	SlideBack = 1.f;
	PlayFireSound(Power);
	if (Data->MuzzleLightIntensity > 0.f)
	{
		MuzzleLight->SetIntensity(Data->MuzzleLightIntensity * (1.f + (PowerFeel ? PowerFeel->UpgradeMuzzleLightPerLevel * Power : 0.f)));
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

	// GDD §19.4: holes with depth in walls, floors, crates.
	if (UAegisBulletHoleSubsystem* Holes = UAegisBulletHoleSubsystem::Get(this, Inventory && Inventory->GetRules() ? Inventory->GetRules()->BulletHoles.Get() : nullptr))
	{
		const float Scale = Hits.Num() > 1 ? 0.75f : 1.f;
		for (const FHitResult& Hit : Hits)
		{
			Holes->AddHole(Hit, (Hit.TraceEnd - Hit.TraceStart).GetSafeNormal(), Scale);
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
			// GDD §19.4: an enemy bleeds or throws armour chips; the pack's grey smoke puff on top hid both.
			const AAegisEnemyBase* Bleeder = Cast<AAegisEnemyBase>(Hit.GetActor());
			if (Bleeder && Bleeder->IsGoreAllowed()) { continue; }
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
	bHasSuppressor = Data && Data->bStartsWithSuppressor;
	bSuppressorAttached = bHasSuppressor;
	AltChargeCount = Data ? static_cast<float>(Data->AltCharges) : 0.f;
	AmmoInMagazine = Data ? GetMagazineSize() : 0;
	RefreshMods();
	AmmoInMagazine = Data ? GetMagazineSize() : 0;
	if (UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this))
	{
		Mods->OnModBought.AddUniqueDynamic(this, &AAegisWeaponBase::HandleModBought);
	}
	InitView();
}

void AAegisWeaponBase::HandleModBought(const UAegisModData* Mod)
{
	if (Mod && Data && Mod->Category == EAegisModCategory::Weapon && Mod->WeaponId == Data->WeaponId)
	{
		RefreshMods();
	}
}

FAegisModStats AAegisWeaponBase::GetModStats() const
{
	const UAegisModSubsystem* Mods = Data ? UAegisModSubsystem::Get(this) : nullptr;
	return Mods ? Mods->GetWeaponStats(Data->WeaponId) : FAegisModStats();
}

int32 AAegisWeaponBase::GetPowerLevel() const
{
	const UAegisModSubsystem* Mods = Data ? UAegisModSubsystem::Get(this) : nullptr;
	return Mods ? Mods->GetWeaponPowerLevel(Data->WeaponId) : 0;
}

void AAegisWeaponBase::UpdatePowerStrips()
{
	const int32 Level = GetPowerLevel();
	if (Level == ShownPowerLevel || !ViewMesh || !ViewMesh->GetStaticMesh()) { return; }
	ShownPowerLevel = Level;
	for (UStaticMeshComponent* Old : PowerStrips) { if (Old) { Old->DestroyComponent(); } }
	PowerStrips.Reset();
	const AAegisPlayerCharacter* Shooter = Cast<AAegisPlayerCharacter>(GetOwner());
	const UAegisFeelTuning* Feel = Shooter ? Shooter->GetFeelTuning() : nullptr;
	static UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	static UMaterialInterface* Graybox = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Aegis/Materials/M_Graybox.M_Graybox"));
	if (!Feel || !Cube || !Graybox) { return; }
	// Glowing strips on the side of the weapon the camera sees, one per level, along the barrel axis.
	const FBox B = ViewMesh->GetStaticMesh()->GetBoundingBox();
	const FVector Ext = B.GetExtent();
	const bool bAlongY = Ext.Y >= Ext.X;
	const float Len = (bAlongY ? Ext.Y : Ext.X) * 2.f;
	const float Seg = Len * Feel->UpgradeStripSize.X;
	const FVector Anchor = Data && !Data->UpgradeStripPoint.IsNearlyZero() ? Data->UpgradeStripPoint : B.Min + Feel->UpgradeStripAnchor * (B.Max - B.Min);
	for (int32 i = 0; i < Level; ++i)
	{
		UStaticMeshComponent* S = NewObject<UStaticMeshComponent>(this);
		S->SetStaticMesh(Cube);
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->SetCastShadow(false);
		S->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		S->RegisterComponent();
		S->AttachToComponent(ViewMesh, FAttachmentTransformRules::KeepRelativeTransform);
		const float Step = i * Feel->UpgradeStripStep * Len;
		const FVector Pos = bAlongY ? Anchor + FVector(Feel->UpgradeStripSize.Y * 0.5f, Step, 0.f) : Anchor + FVector(Step, Feel->UpgradeStripSize.Y * 0.5f, 0.f);
		const FVector Size = bAlongY ? FVector(Feel->UpgradeStripSize.Y, Seg, Feel->UpgradeStripSize.Z) : FVector(Seg, Feel->UpgradeStripSize.Y, Feel->UpgradeStripSize.Z);
		S->SetRelativeLocation(Pos);
		S->SetRelativeScale3D(Size / 100.f);
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Graybox, this);
		M->SetVectorParameterValue(TEXT("Color"), Feel->UpgradeStripColor);
		M->SetScalarParameterValue(TEXT("Glow"), Feel->UpgradeStripGlow);
		S->SetMaterial(0, M);
		S->SetVisibility(ViewMesh->IsVisible());
		PowerStrips.Add(S);
	}
}

void AAegisWeaponBase::PlayFireSound(int32 Power)
{
	if (!Data) { return; }
	const AAegisPlayerCharacter* Shooter = Cast<AAegisPlayerCharacter>(GetOwner());
	const UAegisFeelTuning* Feel = Shooter ? Shooter->GetFeelTuning() : nullptr;
	const bool bQuiet = IsSuppressed();
	float Volume = Data->FireVolume * (bQuiet ? Data->SuppressedVolume : 1.f);
	float Pitch = Data->FirePitch * (bQuiet ? Data->SuppressedPitch : 1.f);
	if (Feel)
	{
		Volume *= 1.f + Feel->UpgradeFireVolumePerLevel * Power;
		Pitch = FMath::Max(0.3f, Pitch + Feel->UpgradeFirePitchPerLevel * Power);
	}
	Pitch *= FMath::FRandRange(0.97f, 1.03f);
	LastShotPitch = Pitch;
	auto Pick = [](const TArray<TObjectPtr<USoundBase>>& List) -> USoundBase* { return List.IsEmpty() ? nullptr : List[FMath::RandHelper(List.Num())].Get(); };
	if (USoundBase* Punch = Pick(Data->FireSounds)) { UGameplayStatics::PlaySound2D(this, Punch, Volume, Pitch); ++ShotSoundsPlayed; }
	if (!bQuiet)
	{
		if (USoundBase* Tail = Pick(Data->FireTailSounds)) { UGameplayStatics::PlaySound2D(this, Tail, Volume * 0.7f, Pitch); }
	}
	if (Feel && Power > 0)
	{
		if (USoundBase* Layer = Pick(Feel->UpgradeShotLayer)) { UGameplayStatics::PlaySound2D(this, Layer, Feel->UpgradeShotLayerVolumePerLevel * Power * (bQuiet ? 0.4f : 1.f), Pitch * 0.8f); }
	}
}

int32 AAegisWeaponBase::GetMagazineSize() const
{
	if (!Data) { return 0; }
	const int32 Override = GetModStats().MagazineSizeOverride;
	return Override > 0 ? Override : Data->MagazineSize;
}

float AAegisWeaponBase::GetAimZoom() const
{
	if (!Data) { return 1.f; }
	const float Override = GetModStats().AimZoomOverride;
	return FMath::Max(1.f, Override > 0.f ? Override : Data->AimZoom);
}

float AAegisWeaponBase::GetAimSpeedScale() const
{
	const float T = GetModStats().AimTimeMultiplier;
	return T > 0.f ? 1.f / T : 1.f;
}

bool AAegisWeaponBase::IsThermalActive() const
{
	return bAiming && GetModStats().bThermalVision;
}

void AAegisWeaponBase::RefreshMods()
{
	if (!Data) { return; }
	// A removable mod (the Wraith suppressor) is the one the weapon can put on and off with V.
	if (const UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this))
	{
		for (const UAegisModData* Mod : Mods->GetModsForWeapon(Data->WeaponId))
		{
			if (Mod->bRemovable && Mods->IsOwned(Mod->ModId) && !bHasSuppressor)
			{
				bHasSuppressor = true;
				bSuppressorAttached = true;
				OnSuppressorChanged.Broadcast(true);
			}
		}
	}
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

void AAegisWeaponBase::SetEquipped(bool bInEquipped, bool bKeepVisible)
{
	bEquipped = bInEquipped;
	SetActorTickEnabled(bEquipped);
	SetActorHiddenInGame(!bEquipped && !bKeepVisible);
	if (!bEquipped) { MuzzleLight->SetVisibility(false); }
	if (BeamPart)
	{
		// The edge goes out with the grip and burns up again on the next draw.
		BeamClock = 0.f;
		BeamSamples.Reset();
		bHasBeamView = false;
		UpdateBeam(0.f);
	}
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
	return !IsMelee() && (AmmoInMagazine > 0 || GetSpareAmmo() > 0);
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
	case EAegisAltFire::AimGrenade:
	{
		// Hold = aim; a second tap right after the first throws the shock grenade (GDD §6.2, [ZORUNLU] double tap).
		const bool bDoubleTap = LocalTime - LastAltPressTime <= Data->AltDoubleTapWindow;
		bAiming = true;
		if (bDoubleTap)
		{
			ThrowShockGrenade();
			LastAltPressTime = -100.0;
		}
		else
		{
			LastAltPressTime = LocalTime;
		}
		break;
	}
	case EAegisAltFire::GravityWave:
		bAltHeld = true;
		AltPressTime = LocalTime;
		break;
	case EAegisAltFire::Singularity:
		LaunchSingularity();
		break;
	case EAegisAltFire::HeavyMelee:
		if (AAegisPlayerCharacter* Shooter = Cast<AAegisPlayerCharacter>(GetOwner())) { Shooter->SwingWeapon(true); }
		break;
	default:
		break;
	}
}

void AAegisWeaponBase::AltFireReleased()
{
	if (!Data) { return; }
	if (Data->AltFire == EAegisAltFire::AimZoom || Data->AltFire == EAegisAltFire::AimGrenade)
	{
		bAiming = false;
	}
	else if (Data->AltFire == EAegisAltFire::GravityWave && bAltHeld)
	{
		bAltHeld = false;
		if (bHolding)
		{
			ReleaseGrab(true);   // let go = throw
		}
		else if (LocalTime - AltPressTime < Data->HoldDelay)
		{
			FireGravityWave();   // quick tap = wave
		}
	}
}

void AAegisWeaponBase::StartReload()
{
	if (!Data || !Inventory || bReloading || IsMelee() || AmmoInMagazine >= GetMagazineSize() || GetSpareAmmo() <= 0)
	{
		return;
	}

	bReloading = true;
	const FAegisModStats Mods = GetModStats();
	float ReloadTime = Data->ReloadTime * Mods.ReloadTimeMultiplier;
	if (Mods.ReloadTimeOverride > 0.f)
	{
		ReloadTime = Mods.ReloadTimeOverride;   // Automatic Feed Drum: the drum swap
	}
	if (Mods.FastReloadEvery > 0 && (ReloadsDone + 1) % Mods.FastReloadEvery == 0)
	{
		ReloadTime = Mods.FastReloadTime;       // Double Magazine: every second reload is quick
	}
	ReloadEndTime = LocalTime + ReloadTime;
	ReloadDuration = ReloadTime;
	// A weapon with its own reload move plays its sounds at the moments the hands do it (AegisFPRigComponent).
	if (Data->ReloadOutSound && Data->ReloadMove.Events.IsEmpty()) { UGameplayStatics::PlaySound2D(this, Data->ReloadOutSound); }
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

	++ReloadsDone;
	if (Data->ReloadInSound && Data->ReloadMove.Events.IsEmpty()) { UGameplayStatics::PlaySound2D(this, Data->ReloadInSound); }
	const int32 Missing = GetMagazineSize() - AmmoInMagazine;
	AmmoInMagazine += Data->bInfiniteReserve ? Missing : Inventory->ConsumeReserve(Data->AmmoPool, Missing);
	ResyncFireClock();
}

float AAegisWeaponBase::GetCurrentSpread() const
{
	if (!Data)
	{
		return 0.f;
	}
	float SpreadDeg = (Data->SpreadDegrees + Bloom) * GetModStats().SpreadMultiplier * FMath::Lerp(1.f, Data->AimSpreadMultiplier, AimAlpha);
	const APawn* OwnerPawn = Cast<APawn>(GetOwner());
	const UAegisCharacterMovementComponent* Move = OwnerPawn ? OwnerPawn->FindComponentByClass<UAegisCharacterMovementComponent>() : nullptr;
	const UAegisWeaponRules* Rules = Inventory ? Inventory->GetRules() : nullptr;
	if (Move && Move->IsSliding() && Rules)
	{
		SpreadDeg *= Rules->SlideSpreadMultiplier;   // GDD §4.2: sliding makes the weapon more accurate
	}
	return SpreadDeg;
}

FVector AAegisWeaponBase::GetSightInCamera() const
{
	if (!Data || !ViewMesh)
	{
		return FVector::ZeroVector;
	}
	return ViewMesh->GetRelativeTransform().TransformPosition(Data->SightOffset);
}

void AAegisWeaponBase::UpdateRecoil(float DeltaSeconds)
{
	if (!Data)
	{
		return;
	}
	Bloom = FMath::Max(0.f, Bloom - Data->SpreadRecovery * DeltaSeconds);
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	APlayerController* PC = OwnerPawn ? Cast<APlayerController>(OwnerPawn->GetController()) : nullptr;
	if (!PC)
	{
		RecoilPending = FRotator::ZeroRotator;
		return;
	}
	FRotator Add = FRotator::ZeroRotator;
	if (RecoilPendingTime > 0.f && !RecoilPending.IsNearlyZero())
	{
		const float Share = FMath::Min(1.f, DeltaSeconds / RecoilPendingTime);
		Add = RecoilPending * Share;
		RecoilPending -= Add;
		RecoilPendingTime = FMath::Max(0.f, RecoilPendingTime - DeltaSeconds);
		if (RecoilPendingTime <= 0.f) { Add += RecoilPending; RecoilPending = FRotator::ZeroRotator; }
	}
	// Settle back once the trigger rests (not between shots of a burst).
	const bool bResting = !bTriggerHeld || LocalTime - LastShotLocalTime > 60.0 / FMath::Max(1.f, CurrentRPM()) * 2.5;
	if (bResting && (RecoilToRecover > 0.f || !FMath::IsNearlyZero(RecoilYawToRecover)))
	{
		const float Step = Data->RecoilRecoverySpeed * DeltaSeconds;
		const float P = FMath::Min(RecoilToRecover, Step);
		const float Y = FMath::Clamp(RecoilYawToRecover, -Step, Step);
		RecoilToRecover -= P;
		RecoilYawToRecover -= Y;
		Add -= FRotator(P, Y, 0.f);
	}
	if (!bTriggerHeld && LocalTime - LastShotLocalTime > 0.3)
	{
		BurstShots = 0;
	}
	if (!Add.IsNearlyZero())
	{
		FRotator Control = PC->GetControlRotation();
		Control.Pitch = FMath::Clamp(FRotator::NormalizeAxis(Control.Pitch) + Add.Pitch, -89.f, 89.f);
		Control.Yaw += Add.Yaw;
		PC->SetControlRotation(Control);
	}
}

void AAegisWeaponBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Own clock: DeltaSeconds already carries this actor's time dilation (Chrono Reflex, M0 step 7).
	LocalTime += DeltaSeconds;
	if (Data)
	{
		const bool bSights = bAiming && !bReloading && (Data->AltFire == EAegisAltFire::AimZoom || Data->AltFire == EAegisAltFire::AimGrenade);
		AimAlpha = FMath::Clamp(AimAlpha + (bSights ? 1.f : -1.f) * DeltaSeconds * GetAimSpeedScale() / Data->AimRaiseTime, 0.f, 1.f);
	}
	UpdateRecoil(DeltaSeconds);
	UpdateView(DeltaSeconds);
	UpdateAlt(DeltaSeconds);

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

bool AAegisWeaponBase::FireSceneShot()
{
	if (!Data) { return false; }
	CancelReload();
	AmmoInMagazine = FMath::Max(AmmoInMagazine, FMath::Max(1, Data->AmmoPerShot));
	return FireShot();
}

bool AAegisWeaponBase::FireShot()
{
	if (IsMelee())
	{
		AAegisPlayerCharacter* Fighter = Cast<AAegisPlayerCharacter>(GetOwner());
		return Fighter && Fighter->SwingWeapon(false);
	}
	if (AmmoInMagazine <= 0)
	{
		bTriggerHeld = false;
		bSemiShotPending = false;
		if (GetSpareAmmo() > 0)
		{
			StartReload();
		}
		else if (Inventory)
		{
			// GDD §4.10: dry-fire click, then switch to the next weapon that has ammo.
			if (Data && Data->DryFireSound && LocalTime >= NextDryFireTime)
			{
				UGameplayStatics::PlaySound2D(this, Data->DryFireSound);
				NextDryFireTime = LocalTime + 0.35;
			}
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

	AmmoInMagazine = FMath::Max(0, AmmoInMagazine - FMath::Max(1, Data->AmmoPerShot));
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
	// The aim is the control rotation: camera shake / tilt / FOV kicks (game feel) never move where the shot goes.
	ViewRotation = OwnerController->GetControlRotation();
	const FVector Aim = ViewRotation.Vector();

	// GDD §4.2: sliding makes the weapon more accurate.
	const FAegisModStats Mods = GetModStats();
	const float SpreadDeg = GetCurrentSpread();
	const float SpreadRad = FMath::DegreesToRadians(SpreadDeg);

	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisWeaponTrace), /*bTraceComplex*/ false);
	Params.AddIgnoredActor(this);
	Params.AddIgnoredActor(OwnerPawn);
	Params.bReturnPhysicalMaterial = true;   // bullet holes and sparks per surface

	const bool bDebug = CVarAegisWeaponDebug.GetValueOnGameThread() > 0;
	TMap<TObjectPtr<AActor>, float> DamageByTarget;
	TSet<TObjectPtr<AActor>> HeadshotTargets;
	int32 PelletsHit = 0;
	int32 Headshots = 0;
	TArray<FHitResult> EffectHits;
	TArray<FVector> TraceEnds;

	TMap<TObjectPtr<AActor>, int32> PelletCounts;

	// Close-range power (GDD §19.1): pellets that reached the body / the head of each enemy, and the way they came.
	struct FPowerHit { int32 Body = 0; int32 Head = 0; bool bAimedHead = false; FVector Point = FVector::ZeroVector; };
	TMap<TObjectPtr<AActor>, FPowerHit> PowerHits;

	if (Data->Kind == EAegisWeaponKind::Arc)
	{
		// Chain arc (ARC-9): one ray finds the first target, the arc jumps on from there.
		ApplyArcShot(ViewLocation, Aim, Mods);
		PelletsHit = 1;
	}
	else for (int32 Pellet = 0; Pellet < Data->PelletsPerShot; ++Pellet)
	{
		// The first pellet of a blast goes exactly where the crosshair points.
		const FVector FirstDir = SpreadRad > 0.f && !(Pellet == 0 && Data->PelletsPerShot > 1) ? FMath::VRandCone(Aim, SpreadRad) : Aim;
		FVector SegStart = ViewLocation;
		FVector SegDir = FirstDir;
		float Travelled = 0.f;
		int32 PierceLeft = Mods.PierceEnemies;
		int32 BouncesLeft = Mods.Ricochets;
		FCollisionQueryParams PelletParams = Params;
		bool bFirstSegment = true;

		// A bullet can go through enemies (Armor Piercing Core / Tungsten Round), thin cover and bounce (Dense Current).
		for (int32 Segment = 0; Segment < 8; ++Segment)
		{
			const FVector End = SegStart + SegDir * FMath::Max(1.f, Data->MaxRange - Travelled);
			FHitResult Hit;
			const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, SegStart, End, ECC_Visibility, PelletParams);
			if (bDebug)
			{
				DrawDebugLine(GetWorld(), SegStart, bHit ? Hit.ImpactPoint : End, bHit ? FColor::Red : FColor::Silver, false, 1.f, 0, 0.5f);
			}
			if (bFirstSegment)
			{
				TraceEnds.Add(bHit ? FVector(Hit.ImpactPoint) : End);
				if (bHit) { EffectHits.Add(Hit); }
				bFirstSegment = false;
			}
			if (!bHit)
			{
				break;
			}
			Travelled += Hit.Distance;

			AActor* HitActor = Hit.GetActor();
			AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(HitActor);
			const bool bDamageable = HitActor && (HitActor->GetClass()->ImplementsInterface(UAegisCombatant::StaticClass()) || Cast<IAbilitySystemInterface>(HitActor)) && !(Enemy && Enemy->IsDead());
			if (bDamageable)
			{
				const bool bHead = (Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("Head")))
					|| Hit.BoneName.ToString().Contains(TEXT("head"));

				float PelletDamage = Data->Damage * DamageFalloff(Travelled) * (IsSuppressorAttached() ? Data->SuppressorDamageMultiplier : 1.f) * Mods.DamageMultiplier;
				if (Enemy && Mods.ArmoredDamageMultiplier != 1.f && (Enemy->GetArmor() > 0.f || Enemy->GetPlatesLeft() > 0))
				{
					PelletDamage *= Mods.ArmoredDamageMultiplier;   // Armor Piercing Core: +60 % against armor
				}
				if (bHead)
				{
					PelletDamage *= Data->HeadshotMultiplier;
					++Headshots;
					HeadshotTargets.Add(HitActor);
				}
				++PelletsHit;
				PelletCounts.FindOrAdd(HitActor) += 1;
				if (Enemy)
				{
					Enemy->NoteBulletHit(Hit, SegDir);   // the limbs this shot hit come off if it kills
					// Armor plates take the hit, a weak point turns it lethal (damage that goes on to the body).
					const float Before = PelletDamage;
					PelletDamage = Enemy->ProcessPelletHit(Hit, SegDir, PelletDamage);
					if (Travelled <= Data->PowerRange && PelletDamage >= Before * 0.5f)
					{
						FPowerHit& PH = PowerHits.FindOrAdd(HitActor);
						(bHead ? PH.Head : PH.Body) += 1;
						PH.bAimedHead |= bHead && Pellet == 0;
						if (Pellet == 0 || PH.Point.IsZero()) { PH.Point = Hit.ImpactPoint; }
					}
				}
				DamageByTarget.FindOrAdd(HitActor) += PelletDamage;
				if (PierceLeft > 0)
				{
					--PierceLeft;
					PelletParams.AddIgnoredActor(HitActor);
					SegStart = Hit.ImpactPoint + SegDir;
					continue;
				}
				break;
			}
			// World hit.
			if (AAegisBreakableProp* Prop = Cast<AAegisBreakableProp>(HitActor))
			{
				// Not in GDD (Karahan 13.12.2026): bullets chip props apart too.
				const float Scale = Prop->Data ? Prop->Data->BulletDamageScale : 1.f;
				Prop->ApplyBreakDamage(Data->Damage * DamageFalloff(Travelled) * Mods.DamageMultiplier * Scale, FVector(Hit.ImpactPoint) - SegDir * 60.f, 0.7f);
			}
			if (HitActor)
			{
				if (Mods.bPierceThinCover && Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("Thin")))
				{
					PelletParams.AddIgnoredComponent(Hit.GetComponent());
					SegStart = Hit.ImpactPoint + SegDir;
					continue;
				}
				if (!Enemy && BouncesLeft > 0)
				{
					--BouncesLeft;
					SegDir = (SegDir - 2.f * FVector::DotProduct(SegDir, Hit.ImpactNormal) * FVector(Hit.ImpactNormal)).GetSafeNormal();
					SegStart = Hit.ImpactPoint + Hit.ImpactNormal * 2.f;
					continue;
				}
			}
			break;
		}
	}

	// One damage event per target per shot (a Breacher blast is one hit, not nine).
	for (const TPair<TObjectPtr<AActor>, float>& Pair : DamageByTarget)
	{
		float ShotDamage = Pair.Value;
		bool bHeadshot = HeadshotTargets.Contains(Pair.Key);
		AAegisEnemyBase* PowerTarget = Cast<AAegisEnemyBase>(Pair.Key.Get());
		const FPowerHit* PH = PowerTarget && !PowerTarget->IsDead() ? PowerHits.Find(Pair.Key) : nullptr;
		if (PH)
		{
			const UAegisEnemyData* ED = PowerTarget->GetEnemyData();
			const float Total = PowerTarget->GetMaxHealth() + PowerTarget->GetMaxArmor();
			const bool bHeadBlow = PH->bAimedHead || PH->Head >= 2;
			if (ED && !ED->bElite && !PowerTarget->GetBoss() && Total <= Data->MediumMaxHealth)
			{
				PowerTarget->SetPowerBlow();
				if (bHeadBlow)
				{
					ShotDamage = FMath::Max(ShotDamage, PowerTarget->GetHealth() + PowerTarget->GetArmor() + 1.f);
				}
				else if (PH->Body >= Data->MediumBodyPellets)
				{
					ShotDamage = FMath::Max(ShotDamage, Total / Data->MediumBodyShots + 1.f);
				}
			}
			bHeadshot = bHeadBlow || (bHeadshot && PH->Body < Data->MediumBodyPellets);
			if (Data->KillThrowSpeed > 0.f)
			{
				PowerTarget->SetKillBlow(Aim, Data->KillThrowSpeed, Data->KillThrowUp, Data->bBurstHead && bHeadBlow);
			}
		}
		UAegisDamageLibrary::ApplyDamage(OwnerPawn, Pair.Key, ShotDamage, Data->DamageType, nullptr, bHeadshot);
		if (PH)
		{
			PowerTarget->ClearKillBlow();
			const bool bKilled = PowerTarget->IsDead();
			if (Data->ImpactBlood > 0.f)
			{
				PowerTarget->SpawnWoundFX(PH->Point, Aim, Data->ImpactBlood * (bKilled ? 1.4f : 1.f));    // out of the back
				PowerTarget->SpawnWoundFX(PH->Point, -Aim, Data->ImpactBlood * 0.6f);                     // back at the shooter
			}
			if (Data->ImpactSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->ImpactSound, PH->Point); }
			if (AAegisPlayerCharacter* Feeler = Cast<AAegisPlayerCharacter>(OwnerPawn))
			{
				Feeler->AddCameraShake(Data->ImpactShake * (bKilled ? 1.5f : 1.f));
				Feeler->ExtendHitStop(bKilled ? Data->KillHitStop : Data->ImpactHitStop);
			}
		}
		if (AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(Pair.Key.Get()); Enemy && !Enemy->IsDead())
		{
			// Dragon's Breath: the target burns. Shock Choke: enough pellets in one shot stagger it.
			if (Mods.BurnDPS > 0.f && Mods.BurnDuration > 0.f)
			{
				Enemy->ApplyBurn(Mods.BurnDPS, Mods.BurnDuration, OwnerPawn);
			}
			const int32* Count = PelletCounts.Find(Pair.Key);
			if (Mods.StaggerPelletThreshold > 0 && Count && *Count >= Mods.StaggerPelletThreshold)
			{
				Enemy->ApplyStagger(Mods.StaggerTime);
			}
		}
	}

	if (bDebug)
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("%s shot #%d: %d/%d pellets hit, %d head, mag %d, pool %d"),
			*Data->WeaponId.ToString(), ShotsFired, PelletsHit, Data->PelletsPerShot, Headshots, AmmoInMagazine,
			Inventory ? Inventory->GetReserve(Data->AmmoPool) : 0);
	}

	// Recoil (Not in GDD values, Karahan 21.12.2026): a short push up and to the side that grows over a burst; the view
	// settles part of the way back when the trigger is let go. Aiming steadies it.
	if (Cast<APlayerController>(OwnerController))
	{
		BurstShots = (LocalTime - LastShotLocalTime) < 60.0 / CurrentRPM() * 2.5 ? BurstShots + 1 : 0;
		LastShotLocalTime = LocalTime;
		const float Ramp = FMath::Min(1.f + Data->RecoilRamp * BurstShots, Data->RecoilRampMax);
		const float AimSteady = FMath::Lerp(1.f, Data->AimRecoilMultiplier, AimAlpha);
		const float Pitch = Data->RecoilPitch * Mods.RecoilMultiplier * Ramp * AimSteady;
		const float Yaw = Data->RecoilYaw * Mods.RecoilMultiplier * AimSteady * FMath::Clamp(FMath::FRandRange(-1.f, 1.f) + Data->RecoilYawBias, -1.f, 1.f);
		RecoilPending += FRotator(Pitch, Yaw, 0.f);
		RecoilPendingTime = Data->RecoilKickTime;
		RecoilToRecover += Pitch * Data->RecoilRecoveryShare;
		RecoilYawToRecover += Yaw * Data->RecoilRecoveryShare;
		Bloom = FMath::Min(Bloom + Data->SpreadPerShot, Data->SpreadMax);
		KickRot = FRotator(0.f, FMath::FRandRange(-1.f, 1.f) * Data->ViewKickYaw, FMath::FRandRange(-1.f, 1.f) * Data->ViewKickRoll);
	}
	if (AAegisPlayerCharacter* Shooter = Cast<AAegisPlayerCharacter>(OwnerPawn))
	{
		// Upgraded weapons kick the camera a little harder (feel only: aim recoil above stays as the mods set it).
		Shooter->AddCameraShake(Data->RecoilPitch * Mods.RecoilMultiplier * Shooter->GetFeelTuning()->ShotShakePerRecoil
			* (1.f + Shooter->GetFeelTuning()->UpgradeShotShakePerLevel * GetPowerLevel()));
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
