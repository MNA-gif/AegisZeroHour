// GDD §7.1 Chapter 1 · "Bölüm geçiş ara sahnesi" · AAegisHelipadScene

#include "Story/AegisHelipadScene.h"
#include "Data/AegisHelipadSceneData.h"
#include "Data/AegisRotorWashData.h"
#include "Menu/AegisInGameUISubsystem.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Enemies/AegisEnemyBase.h"
#include "Interaction/AegisStoryTrigger.h"
#include "AegisPlayerCharacter.h"
#include "Companion/AegisCompanion.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Environment/AegisAirComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
	UStaticMeshComponent* MakeMesh(AActor* Owner, const TCHAR* Name, USceneComponent* Parent)
	{
		UStaticMeshComponent* M = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		M->SetupAttachment(Parent);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetCanEverAffectNavigation(false);
		return M;
	}

	USkeletalMeshComponent* MakePerson(AActor* Owner, const TCHAR* Name, USceneComponent* Parent)
	{
		USkeletalMeshComponent* M = Owner->CreateDefaultSubobject<USkeletalMeshComponent>(Name);
		M->SetupAttachment(Parent);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetCanEverAffectNavigation(false);
		M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		return M;
	}

	float Smooth(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }
}

AAegisHelipadScene::AAegisHelipadScene()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;   // the spray is placed relative to this frame's camera
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Pad"));

	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetupAttachment(RootComponent);
	Trigger->SetBoxExtent(FVector(300.f, 500.f, 300.f));
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);   // never stops bullets or sight (see AAegisStoryTrigger)
	Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Trigger->SetGenerateOverlapEvents(true);
	Trigger->SetCanEverAffectNavigation(false);
	Trigger->ShapeColor = FColor(255, 170, 60);

	Flight = CreateDefaultSubobject<USceneComponent>(TEXT("Flight"));
	Flight->SetupAttachment(RootComponent);
	Body = MakeMesh(this, TEXT("Body"), Flight);
	MainRotorPivot = CreateDefaultSubobject<USceneComponent>(TEXT("MainRotorPivot"));
	MainRotorPivot->SetupAttachment(Flight);
	MainRotor = MakeMesh(this, TEXT("MainRotor"), MainRotorPivot);
	RotorHub = MakeMesh(this, TEXT("RotorHub"), MainRotorPivot);
	TailRotorPivot = CreateDefaultSubobject<USceneComponent>(TEXT("TailRotorPivot"));
	TailRotorPivot->SetupAttachment(Flight);
	TailRotor = MakeMesh(this, TEXT("TailRotor"), TailRotorPivot);

	Emre = MakePerson(this, TEXT("Emre"), Flight);
	Kaelen = MakePerson(this, TEXT("Kaelen"), Flight);
	Pilot = MakePerson(this, TEXT("Pilot"), Flight);
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(RootComponent);
	Camera->SetUsingAbsoluteLocation(true);
	Camera->SetUsingAbsoluteRotation(true);
	RideLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("RideLight"));
	RideLight->SetupAttachment(Flight);
	RideLight->SetIntensityUnits(ELightUnits::Candelas);
	RideLight->SetAttenuationRadius(500.f);
	RideLight->SetSourceRadius(25.f);
	RideLight->SetVisibility(false);
	HullLight = CreateDefaultSubobject<USpotLightComponent>(TEXT("HullLight"));
	HullLight->SetupAttachment(Flight);
	HullLight->SetUsingAbsoluteLocation(true);
	HullLight->SetUsingAbsoluteRotation(true);
	HullLight->SetIntensityUnits(ELightUnits::Candelas);
	HullLight->SetInnerConeAngle(14.f);
	HullLight->SetOuterConeAngle(30.f);
	HullLight->SetAttenuationRadius(4000.f);
	HullLight->SetVolumetricScatteringIntensity(0.f);
	HullLight->SetVisibility(false);

	RotorAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("RotorAudio"));
	RotorAudio->SetupAttachment(Flight);
	RotorAudio->bAutoActivate = false;
	SearchLight = CreateDefaultSubobject<USpotLightComponent>(TEXT("SearchLight"));
	SearchLight->SetupAttachment(Flight);
	SearchLight->SetRelativeLocation(FVector(190.f, 0.f, 45.f));
	SearchLight->SetOuterConeAngle(15.f);
	SearchLight->SetInnerConeAngle(7.f);
	SearchLight->SetAttenuationRadius(6500.f);
	SearchLight->SetLightColor(FLinearColor(0.82f, 0.92f, 1.f));
	SearchLight->SetVolumetricScatteringIntensity(9.f);
	SearchLight->SetVisibility(false);
	Strobe = CreateDefaultSubobject<UPointLightComponent>(TEXT("Strobe"));
	Strobe->SetupAttachment(Flight);
	Strobe->SetRelativeLocation(FVector(-430.f, 0.f, 210.f));
	Strobe->SetLightColor(FLinearColor(1.f, 0.08f, 0.04f));
	Strobe->SetAttenuationRadius(1600.f);
	Strobe->SetCastShadows(false);
	Strobe->SetVisibility(false);
	CabinLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("CabinLight"));
	CabinLight->SetupAttachment(Flight);
	CabinLight->SetRelativeLocation(FVector(10.f, -40.f, 214.f));
	CabinLight->SetLightColor(FLinearColor(1.f, 0.16f, 0.08f));
	CabinLight->SetIntensity(14.f);
	CabinLight->SetAttenuationRadius(420.f);
	CabinLight->SetCastShadows(false);
	CabinLight->SetVisibility(false);
	WashAsset = TSoftObjectPtr<UAegisRotorWashData>(FSoftObjectPath(TEXT("/Game/Aegis/Data/Story/DA_RotorWash.DA_RotorWash")));
	Tags.Add(TEXT("StoryTrigger"));
}

void AAegisHelipadScene::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyLook();   // the editor shows it landed on the pad
}

void AAegisHelipadScene::ApplyLook()
{
	if (!Data) { return; }
	WashData = WashAsset.LoadSynchronous();
	bOwnHelicopter = !Data->BodyMesh && WashData && WashData->BodyMesh;
	const FAegisHeliCabin& Seats = Cabin();
	const FVector Size(Data->PeopleScale);
	const auto Seat = [&Size](USkeletalMeshComponent* C, USkeletalMesh* Mesh, UAnimSequence* Anim, const FVector& At, float Yaw)
	{
		C->SetSkeletalMeshAsset(Mesh);
		C->SetRelativeTransform(FTransform(FRotator(0.f, Yaw, 0.f), At, Size));
		if (Mesh && Anim) { C->PlayAnimation(Anim, true); }
	};
	Seat(Emre, Data->EmreMesh, Data->EmreIdle, Seats.EmreSeat, Seats.PassengerYaw);
	AAegisCompanion::UpgradeBody(Emre);
	Seat(Kaelen, Data->KaelenMesh, Data->KaelenIdle, Seats.KaelenSeat, Seats.PassengerYaw);
	Seat(Pilot, Data->PilotMesh, Data->PilotIdle, Seats.PilotSeat, 0.f);
	if (Data->PilotMaterial) { for (int32 i = 0; i < Pilot->GetNumMaterials(); ++i) { Pilot->SetMaterial(i, Data->PilotMaterial); } }
	Kaelen->SetVisibility(false);
	RideLight->SetRelativeLocation(Seats.LightAt);
	if (bOwnHelicopter)
	{
		Body->SetStaticMesh(WashData->BodyMesh);
		Body->SetRelativeTransform(FTransform::Identity);
		MainRotor->SetStaticMesh(WashData->MainRotorMesh);
		MainRotorPivot->SetRelativeTransform(FTransform::Identity);
		MainRotor->SetRelativeLocation(FVector::ZeroVector);
		RotorHub->SetStaticMesh(nullptr);
		TailRotor->SetStaticMesh(WashData->TailFanMesh);
		TailRotorPivot->SetRelativeTransform(FTransform(WashData->TailFanPivot));
		TailRotor->SetRelativeLocation(-WashData->TailFanPivot);
		return;
	}
	const float S = Data->MeshScale;
	const FRotator Yaw(0.f, Data->MeshYaw, 0.f);
	Body->SetStaticMesh(Data->BodyMesh);
	Body->SetRelativeTransform(FTransform(Yaw, FVector::ZeroVector, FVector(S)));
	// The rotor meshes share the body's pivot: hang each one under a pivot at its hub so it spins in place.
	MainRotor->SetStaticMesh(Data->MainRotorMesh);
	RotorHub->SetStaticMesh(Data->RotorHubMesh);
	TailRotor->SetStaticMesh(Data->TailRotorMesh);
	MainRotorPivot->SetRelativeTransform(FTransform(Yaw, Yaw.RotateVector(Data->MainRotorPivot * S), FVector(S)));
	TailRotorPivot->SetRelativeTransform(FTransform(Yaw, Yaw.RotateVector(Data->TailRotorPivot * S), FVector(S)));
	MainRotor->SetRelativeLocation(-Data->MainRotorPivot);
	RotorHub->SetRelativeLocation(-Data->MainRotorPivot);
	TailRotor->SetRelativeLocation(-Data->TailRotorPivot);
}

const FAegisHeliCabin& AAegisHelipadScene::Cabin() const
{
	return bOwnHelicopter ? WashData->Cabin : Data->Cabin;
}

void AAegisHelipadScene::BeginPlay()
{
	Super::BeginPlay();
	ApplyLook();
	Flight->SetVisibility(false, true);
	if (WashData && WashData->WashMesh)
	{
		for (UMaterialInterface* M : WashData->WashMaterials)
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
			C->SetStaticMesh(WashData->WashMesh);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCanEverAffectNavigation(false);
			C->SetCastShadow(false);
			C->SetupAttachment(RootComponent);
			C->RegisterComponent();
			C->SetWorldScale3D(FVector(WashData->WashRadius / 600.0));
			C->SetVisibility(false);
			WashMeshes.Add(C);
			WashMIDs.Add(C->CreateDynamicMaterialInstance(0, M));
		}
	}
	if (ChapterExit) { ChapterExit->bLocked = true; }
}

void AAegisHelipadScene::Play()
{
	if (Phase != EAegisHelipadPhase::Waiting || !Data) { return; }
	Flight->SetVisibility(true, true);
	Kaelen->SetVisibility(false);
	RideLight->SetVisibility(false);
	HullLight->SetVisibility(false);
	if (Data->RotorSound)
	{
		RotorAudio->SetSound(Data->RotorSound);
		RotorAudio->AttenuationSettings = Data->RotorAttenuation;
		RotorAudio->SetVolumeMultiplier(Data->RotorVolume);
		RotorAudio->FadeIn(Data->RotorFadeIn, 1.f);
	}
	SetPhase(EAegisHelipadPhase::Approach);
	TickFlight(0.f, 0.0);
	UE_LOG(LogTemp, Log, TEXT("%s: helipad scene starts"), *GetName());
}

void AAegisHelipadScene::SetPhase(EAegisHelipadPhase NewPhase)
{
	Phase = NewPhase;
	PhaseStart = GetWorld()->GetTimeSeconds();
}

FVector AAegisHelipadScene::PlayerLocation() const
{
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	return P ? P->GetActorLocation() : GetActorLocation();
}

float AAegisHelipadScene::GetHeightAbovePad() const
{
	return Flight->GetRelativeLocation().Z;
}

void AAegisHelipadScene::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Phase == EAegisHelipadPhase::Waiting)
	{
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		if (P && Trigger->IsOverlappingActor(P)) { bPlayerInside = true; }
		if (bPlayerInside && (!WaitForDead || WaitForDead->IsDead())) { Play(); }
		return;
	}
	if (!Data) { return; }
	const double T = GetWorld()->GetTimeSeconds() - PhaseStart;

	// Rotors turn the whole time the helicopter is out.
	const float Main = FMath::Fmod(GetWorld()->GetTimeSeconds() * Data->MainRotorSpeed, 360.0);
	const float Tail = FMath::Fmod(GetWorld()->GetTimeSeconds() * Data->TailRotorSpeed, 360.0);
	const float BaseYaw = bOwnHelicopter ? 0.f : Data->MeshYaw;
	MainRotorPivot->SetRelativeRotation(FRotator(0.f, BaseYaw + Main, 0.f));
	TailRotorPivot->SetRelativeRotation(FRotator(0.f, BaseYaw, 0.f).Quaternion() * FQuat(bOwnHelicopter ? FVector::YAxisVector : FVector::XAxisVector, FMath::DegreesToRadians(Tail)));

	TickFlight(DeltaSeconds, T);
	TickWind(DeltaSeconds);
	if (bOnBoard && Phase != EAegisHelipadPhase::Done && SkipKey.Tick(UGameplayStatics::GetPlayerController(this, 0), DeltaSeconds))
	{
		// On board: straight to Vural's message. There: to the report.
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { for (const FAegisStoryLine& L : Data->Lines) { Subs->StopVoice(L.Speaker); } }
		if (Phase == EAegisHelipadPhase::Cut) { PhaseStart = GetWorld()->GetTimeSeconds() - Data->CutDuration - Data->ReportDelay; }
		else { NextLine = Data->Lines.Num(); BeginCut(); }
		return;
	}
	switch (Phase)
	{
	case EAegisHelipadPhase::Boarding: TickBoarding(); break;
	case EAegisHelipadPhase::Takeoff: TickTakeoff(T); break;
	case EAegisHelipadPhase::Lines: TickLines(T); break;
	case EAegisHelipadPhase::Cut:
	case EAegisHelipadPhase::Done: TickCut(T); break;
	default: break;
	}
	if (bOnBoard) { UpdateCamera(DeltaSeconds); }
}

void AAegisHelipadScene::TickFlight(float Dt, double T)
{
	const FVector Start = Data->ApproachOffset;
	const FVector Hover(0.f, 0.f, Data->HoverHeight);
	FVector Pos = FVector::ZeroVector;
	FQuat Rot = FQuat::Identity;
	if (Phase == EAegisHelipadPhase::Approach)
	{
		const float A = FMath::Clamp(float(T / Data->ApproachTime), 0.f, 1.f);
		const float E = 1.f - FMath::Square(1.f - A);   // fast in, slows down over the pad
		// Curved path: comes in along the coast and turns onto the pad.
		const FVector C(Start.X * 0.25f, Start.Y, Hover.Z + (Start.Z - Hover.Z) * 0.35f);
		Pos = FMath::Square(1.f - E) * Start + 2.f * (1.f - E) * E * C + FMath::Square(E) * Hover;
		const FVector Dir = 2.f * (1.f - E) * (C - Start) + 2.f * E * (Hover - C);
		const FQuat Heading = FRotator(0.f, Dir.Rotation().Yaw, 0.f).Quaternion();
		const FQuat Facing = FQuat::Slerp(Heading, FQuat::Identity, Smooth((A - 0.55f) / 0.45f));
		const float Pitch = FMath::Lerp(Data->ApproachPitch, Data->FlarePitch, Smooth((A - 0.6f) / 0.3f)) * (1.f - Smooth((A - 0.9f) / 0.1f) * 0.5f);
		const float Roll = Data->ApproachBank * FMath::Sin(PI * A);
		Rot = Facing * FRotator(Pitch, 0.f, Roll).Quaternion();
		Pos.Z += Data->HoverBob * FMath::Sin(T * 2.3) * A;
		if (A >= 1.f) { SetPhase(EAegisHelipadPhase::Settle); }
	}
	else if (Phase == EAegisHelipadPhase::Settle)
	{
		const float S = FMath::Clamp(float(T / Data->SettleTime), 0.f, 1.f);
		Pos = FVector(0.f, 0.f, Hover.Z * (1.f - Smooth(S)) + Data->HoverBob * FMath::Sin(T * 2.3) * (1.f - S));
		Rot = FRotator(Data->FlarePitch * 0.5f * (1.f - Smooth(S)), 0.f, 0.f).Quaternion();
		if (S >= 1.f) { SetPhase(EAegisHelipadPhase::Boarding); }
	}
	else if (RideClock >= 0.0)
	{
		// Cruise along the coast.
		RideClock += Dt;
		const float C = float(RideClock);
		const FVector Dir = FRotator(0.f, Data->RideYaw, 0.f).Vector();
		const FVector At = Data->RideStart + Dir * Data->RideSpeed * C + FVector(0.f, 0.f, Data->HoverBob * 2.f * FMath::Sin(C * 0.9f));
		const FRotator R(Data->RidePitch + Data->RideSway * 0.5f * FMath::Sin(C * 0.7f + 1.f), Data->RideYaw + Data->RideSway * 0.5f * FMath::Sin(C * 0.31f), Data->RideSway * FMath::Sin(C * 0.53f));
		Flight->SetWorldLocationAndRotation(At, R);
		return;
	}
	else if (Phase == EAegisHelipadPhase::Takeoff)
	{
		// Up, the nose comes round to the sea and dips, then away.
		const float A = FMath::Max(0.f, float(T) - Data->BoardFade) / Data->TakeoffTime;
		const float Turn = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, Data->TakeoffYaw);
		const float Go = FMath::Max(0.f, A - 0.3f) / 0.7f;
		Pos = FRotator(0.f, Turn, 0.f).Vector() * Data->TakeoffForward * Go * Go;
		Pos.Z = Data->TakeoffHeight * FMath::Pow(A, 1.6f);
		Rot = FRotator(-15.f * Smooth(Go * 1.6f), Turn * Smooth(A * 1.5f), 7.f * FMath::Sin(PI * FMath::Min(1.f, A * 1.5f))).Quaternion();
	}
	Flight->SetRelativeLocationAndRotation(Pos, Rot);
}

// GDD §19.7 (Karahan 22.12.2026): the landing is felt: spray and scraps fly off the pad, the rain bends away, the wind pushes the
// player back, the ground trembles and jolts when the skids touch it.
void AAegisHelipadScene::TickWind(float Dt)
{
	if (!WashData) { return; }
	const float Low = 1.f - FMath::Clamp(GetHeightAbovePad() / WashData->WashHeight, 0.f, 1.f);
	const float Off = FMath::Clamp(float(FVector(Flight->GetRelativeLocation().X, Flight->GetRelativeLocation().Y, 0.0).Size()) / 2600.f, 0.f, 1.f);
	const bool bFlying = Phase == EAegisHelipadPhase::Takeoff || bOnBoard;
	const bool bStanding = Phase == EAegisHelipadPhase::Boarding;
	const bool bJolt = bStanding && !bTouchedDown;
	if (bJolt)
	{
		bTouchedDown = true;
		WashJolt = 0.75f;
	}
	const float Goal = RideClock >= 0.0 ? 0.f : bStanding ? WashData->WashOnPad : Smooth(Low) * (1.f - Off);
	if (RideClock >= 0.0) { Wash = WashJolt = 0.f; }
	Wash = FMath::FInterpTo(Wash - WashJolt, Goal, Dt, 1.6f);
	WashJolt = FMath::FInterpTo(WashJolt, 0.f, Dt, 2.2f);
	Wash += WashJolt;
	WashClock += Dt;
	const FVector Pad = GetActorLocation();
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : Pad;
	for (int32 i = 0; i < WashMeshes.Num(); ++i)
	{
		WashMeshes[i]->SetVisibility(Wash > 0.02f);
		WashMIDs[i]->SetVectorParameterValue(TEXT("Center"), FLinearColor(float(Pad.X), float(Pad.Y), float(Pad.Z)));
		WashMIDs[i]->SetVectorParameterValue(TEXT("Eye"), FLinearColor(float(Eye.X), float(Eye.Y), float(Eye.Z)));
		WashMIDs[i]->SetScalarParameterValue(TEXT("Strength"), Wash);
		WashMIDs[i]->SetScalarParameterValue(TEXT("Radius"), WashData->WashRadius);
		WashMIDs[i]->SetScalarParameterValue(TEXT("Clock"), WashClock);
	}
	if (UAegisAirComponent* Air = UAegisAirComponent::Get(this)) { Air->SetDownwash(Pad, Wash); }

	SearchLight->SetVisibility(true);
	SearchLight->SetIntensity(WashData->SearchLight * (bStanding ? 0.35f : 1.f));
	// The beam leads to the pad on the way in, then sweeps slowly.
	const FVector Aim = (Pad + FVector(420.f * FMath::Sin(WashClock * 0.9f), 300.f * FMath::Sin(WashClock * 0.63f), 0.f)) - SearchLight->GetComponentLocation();
	SearchLight->SetWorldRotation(bStanding || bFlying ? Flight->GetComponentRotation() + FRotator(bFlying ? -25.f : -9.f, 14.f * FMath::Sin(WashClock * 0.5f), 0.f) : Aim.Rotation());
	Strobe->SetVisibility(true);
	CabinLight->SetVisibility(true);
	const float Beat = FMath::Fmod(WashClock, 1.15f);
	Strobe->SetIntensity(WashData->Strobe * (Beat < 0.07f || (Beat > 0.16f && Beat < 0.23f) ? 1.f : 0.f));

	AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player || bFlying) { return; }
	const FVector To = Player->GetActorLocation() - Pad;
	const float Near = 1.f - FMath::Clamp(float(To.Size()) / WashData->ShakeRadius, 0.f, 1.f);
	Player->AddCameraShake(WashData->Rumble * Wash * Smooth(Near) * 14.f * Dt);   // the shake decays by 14 per second: this holds it
	if (bJolt && Near > 0.f)
	{
		Player->AddCameraShake(WashData->TouchdownShake * Smooth(Near));
		if (WashData->TouchdownSound) { UGameplayStatics::PlaySoundAtLocation(this, WashData->TouchdownSound, Pad); }
	}
	const float Push = FMath::Clamp(1.f - float(To.Size2D()) / WashData->WashRadius, 0.f, 1.f) * Wash * WashData->PlayerPush;
	if (Push > 1.f) { Player->GetCharacterMovement()->AddImpulse(To.GetSafeNormal2D() * Push * Dt, true); }
}

void AAegisHelipadScene::TickBoarding()
{
	if (FVector::Dist2D(PlayerLocation(), Flight->GetComponentLocation()) > Data->BoardDistance) { return; }
	SetPhase(EAegisHelipadPhase::Takeoff);
	BoardStart = GetWorld()->GetTimeSeconds();
	HoldWorld(true);
	UE_LOG(LogTemp, Log, TEXT("%s: the player boards"), *GetName());
}

void AAegisHelipadScene::HoldWorld(bool bHold)
{
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It) { It->SetCinematicHold(bHold); }
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!P) { return; }
	if (bHold)
	{
		P->GetCharacterMovement()->StopMovementImmediately();
		if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory()) { Inv->StopFire(); Inv->AltFireReleased(); Inv->AimReleased(); }
	}
	if (UAegisPlayerAssistComponent* A = P->GetAssist()) { A->SetCinematicLock(bHold); }
	if (APlayerController* PC = Cast<APlayerController>(P->GetController()))
	{
		PC->SetIgnoreMoveInput(bHold);
		PC->SetIgnoreLookInput(bHold);
	}
}

void AAegisHelipadScene::TickTakeoff(double T)
{
	if (!bOnBoard && T >= Data->BoardFade)
	{
		bOnBoard = true;
		SetTickGroup(TG_PrePhysics);   // the camera flies along: it must be moved before the view is taken from it
		Kaelen->SetVisibility(true);
		if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
		{
			P->SetSceneHidesRig(true);
			P->SetActorHiddenInGame(true);
			if (APlayerController* PC = Cast<APlayerController>(P->GetController())) { PC->SetViewTarget(this); }
		}
	}
	if (bOnBoard && T >= Data->BoardFade + Data->TakeoffTime && StoryClear()) { StartRide(); }
}

void AAegisHelipadScene::StartRide()
{
	RideClock = 0.0;
	TickFlight(0.f, 0.0);
	RideLight->SetIntensity(Data->RideLight);
	RideLight->SetLightColor(Data->RideLightColor);
	RideLight->SetVisibility(true);
	RotorAudio->AdjustVolume(Data->RotorRideFade, Data->RotorVolumeInRide);
	RotorAudio->SetLowPassFilterEnabled(true);
	RotorAudio->SetLowPassFilterFrequency(Data->RotorLowPassInRide);
	StartLines();
	UE_LOG(LogTemp, Log, TEXT("%s: the ride starts"), *GetName());
}

bool AAegisHelipadScene::WantsSkip() const
{
	const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC || NextLine == 0 || GetWorld()->GetTimeSeconds() - LineStart < 0.5) { return false; }
	for (const FKey& K : { EKeys::SpaceBar, EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom })
	{
		if (PC->WasInputKeyJustPressed(K)) { return true; }
	}
	return false;
}

void AAegisHelipadScene::UpdateCamera(float Dt)
{
	const TArray<FAegisRideShot>& Shots = Cabin().Shots;
	const double Now = GetWorld()->GetTimeSeconds();
	// The last shot whose line has begun. The first line's shot also covers the silence before it.
	int32 Want = 0;
	const int32 Said = Phase == EAegisHelipadPhase::Takeoff ? -1 : FMath::Max(0, NextLine - 1);
	const float Since = NextLine > 0 ? float(Now - LineStart) : 0.f;
	for (int32 i = 0; i < Shots.Num(); ++i)
	{
		if (Shots[i].Line < Said || (Shots[i].Line == Said && Since >= Shots[i].At)) { Want = i; }
	}
	if (!Shots.IsValidIndex(Want)) { return; }
	ShotTime += Dt;
	if (Want != Shot)
	{
		Shot = Want;
		ShotTime = 0.f;
		if (APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(this, 0)) { M->SetGameCameraCutThisFrame(); }
	}
	const FAegisRideShot& S = Shots[Shot];
	const FTransform Heli = Flight->GetComponentTransform();
	const FVector Local = FMath::Lerp(S.From, S.To, FMath::Clamp(ShotTime / FMath::Max(0.1f, S.Seconds), 0.f, 1.f));
	const FVector Look = Heli.TransformPosition(S.Look);
	FVector At;
	switch (S.Space)
	{
	case EAegisRideSpace::Follow: At = Heli.GetLocation() + FRotator(0.f, Heli.Rotator().Yaw, 0.f).RotateVector(Local); break;
	case EAegisRideSpace::Pad: At = GetActorTransform().TransformPosition(Local); break;
	default: At = Heli.TransformPosition(Local); break;
	}
	// In the cabin the horizon tilts, the people do not.
	FRotator R = (Look - At).Rotation();
	if (S.Space == EAegisRideSpace::Cabin) { R = FRotationMatrix::MakeFromXZ(Look - At, Heli.GetUnitAxis(EAxis::Z)).Rotator(); }
	const float C = float(Now);
	R.Pitch += Data->RideCameraShake * (FMath::PerlinNoise1D(C * 1.1f) + 0.35f * FMath::PerlinNoise1D(C * 9.f));
	R.Yaw += Data->RideCameraShake * FMath::PerlinNoise1D(C * 0.9f + 50.f);
	R.Roll += Data->RideCameraShake * FMath::PerlinNoise1D(C * 0.7f + 90.f);
	Camera->SetWorldLocationAndRotation(At, R);
	Camera->SetFieldOfView(S.Fov);
	if (UAegisAirComponent* Air = UAegisAirComponent::Get(this)) { Air->SetIndoors(S.Space == EAegisRideSpace::Cabin); }
	const float Side = Heli.InverseTransformPosition(At).Y < 0.0 ? -1.f : 1.f;
	HullLight->SetVisibility(true);
	{
		const FVector Off(Data->HullLightAt.X, FMath::Abs(Data->HullLightAt.Y) * Side, Data->HullLightAt.Z);
		const FVector From = Heli.GetLocation() + FRotator(0.f, Heli.Rotator().Yaw, 0.f).RotateVector(Off);
		HullLight->SetWorldLocationAndRotation(From, (Heli.TransformPosition(FVector(-60.f, 0.f, 170.f)) - From).Rotation());
		HullLight->SetLightColor(Data->RideLightColor);
		HullLight->SetIntensity(Data->HullLight * (S.Space == EAegisRideSpace::Cabin ? Data->HullLightInCabin : S.Space == EAegisRideSpace::Pad ? Data->HullLightOnPad : 1.f));
	}
	if (RideClock >= 0.0)
	{
		// The red cabin lamp becomes the lights of the city that pass the open door.
		const float K = FMath::Frac(float(RideClock) / Data->CityLightEvery);
		const FVector Mid = Cabin().LightAt;
		CabinLight->SetRelativeLocation(FVector(Mid.X + 260.f * (1.f - 2.f * K), Mid.Y + 60.f * Side, Mid.Z - 10.f));
		CabinLight->SetLightColor(Data->CityLightColor);
		CabinLight->SetIntensityUnits(ELightUnits::Candelas);
		CabinLight->SetIntensity(Data->CityLight * FMath::Square(FMath::Sin(PI * K)));
	}
	FPostProcessSettings& PP = Camera->PostProcessSettings;
	PP.bOverride_DepthOfFieldFocalDistance = true;
	PP.DepthOfFieldFocalDistance = FMath::Max(30.f, FVector::Dist(At, Look));
	PP.bOverride_DepthOfFieldFstop = true;
	PP.DepthOfFieldFstop = Data->RideFstop;
}

float AAegisHelipadScene::GetLetterbox() const
{
	return BoardStart < 0.0 || !Data ? 0.f : Smooth(float((GetWorld()->GetTimeSeconds() - BoardStart) / Data->BoardFade));
}

float AAegisHelipadScene::GetBoardBlack() const
{
	if (BoardStart < 0.0 || !Data) { return 0.f; }
	const float X = float((GetWorld()->GetTimeSeconds() - BoardStart) / Data->BoardFade);
	return bOnBoard ? FMath::Clamp(2.2f - X, 0.f, 1.f) : FMath::Clamp(X, 0.f, 1.f);
}

bool AAegisHelipadScene::StoryClear() const
{
	return !WaitForStory || !WaitForStory->HasStarted() || WaitForStory->IsFinished();
}

void AAegisHelipadScene::StartLines()
{
	SetPhase(EAegisHelipadPhase::Lines);
	NextLine = 0;
	NextLineAt = GetWorld()->GetTimeSeconds() + (Data->Lines.Num() ? Data->Lines[0].Delay : 0.f);
}

void AAegisHelipadScene::TickLines(double T)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < NextLineAt && WantsSkip())
	{
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->StopVoice(Data->Lines[NextLine - 1].Speaker); }
		NextLineAt = Now;
	}
	if (bEmreTalking && !Emre->IsPlaying())
	{
		bEmreTalking = false;
		Emre->PlayAnimation(Data->EmreIdle, true);
	}
	if (bKaelenRadio && !Kaelen->IsPlaying())
	{
		bKaelenRadio = false;
		Kaelen->PlayAnimation(Data->KaelenIdle, true);
	}
	while (NextLine < Data->Lines.Num() && Now >= NextLineAt)
	{
		const FAegisStoryLine& L = Data->Lines[NextLine];
		float Hold = L.Duration;
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this))
		{
			Subs->Push(L.Speaker, L.Text, L.Duration);
			if (!L.Sound) { Hold = FMath::Max(Hold, Subs->GetVoiceDuration(L.Text)); }	// wait for the voice before the next line
		}
		if (L.Sound) { UGameplayStatics::PlaySound2D(this, L.Sound); }
		if (L.Speaker == TEXT("Emre") && Data->EmreTalk)
		{
			Emre->PlayAnimation(Data->EmreTalk, false);
			bEmreTalking = true;
		}
		if (L.Speaker == TEXT("Vural") && Data->KaelenRadio)
		{
			Kaelen->PlayAnimation(Data->KaelenRadio, false);
			bKaelenRadio = true;
		}
		LineStart = Now;
		++NextLine;
		NextLineAt = Now + Hold + (Data->Lines.IsValidIndex(NextLine) ? Data->Lines[NextLine].Delay : 0.f);
	}
	if (NextLine >= Data->Lines.Num() && Now >= NextLineAt + Data->CutDelay)
	{
		BeginCut();
	}
}

void AAegisHelipadScene::BeginCut()
{
	SetPhase(EAegisHelipadPhase::Cut);
	CutStart = GetWorld()->GetTimeSeconds();
	TypedChars = 0;
	bSentPlayed = false;
	if (RotorAudio->IsPlaying()) { RotorAudio->AdjustVolume(Data->CutFadeTime, Data->RotorVolumeInCut); }
	UE_LOG(LogTemp, Log, TEXT("%s: cut to Vural"), *GetName());
}

void AAegisHelipadScene::TickCut(double T)
{
	bool bSent = false;
	const int32 Typed = GetCutTyped(bSent).Len();
	if (Typed > TypedChars)
	{
		if (Data->TypeSound) { UGameplayStatics::PlaySound2D(this, Data->TypeSound, Data->TypeVolume, FMath::FRandRange(0.92f, 1.08f)); }
		TypedChars = Typed;
	}
	if (bSent && !bSentPlayed && Phase == EAegisHelipadPhase::Cut)
	{
		bSentPlayed = true;
		if (Data->SentSound) { UGameplayStatics::PlaySound2D(this, Data->SentSound, Data->SentVolume); }
	}
	if (Phase == EAegisHelipadPhase::Cut && T >= Data->CutDuration + Data->ReportDelay)
	{
		SetPhase(EAegisHelipadPhase::Done);
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
		{
			PC->ResetIgnoreMoveInput();
			PC->ResetIgnoreLookInput();
		}
		RotorAudio->Stop();
		if (UAegisAirComponent* Air = UAegisAirComponent::Get(this)) { Air->SetIndoors(false); }
		if (ChapterExit)
		{
			ChapterExit->bLocked = false;
			ChapterExit->EndChapter();
		}
		else if (UAegisInGameUISubsystem* UI = UAegisInGameUISubsystem::Get(this))
		{
			UI->ShowChapterReport();
		}
		bReportOpened = true;
		UE_LOG(LogTemp, Log, TEXT("%s: helipad scene done, chapter report"), *GetName());
	}
}

float AAegisHelipadScene::GetCutAlpha() const
{
	if (CutStart < 0.0 || !Data) { return 0.f; }
	return FMath::Clamp(float((GetWorld()->GetTimeSeconds() - CutStart) / Data->CutFadeTime), 0.f, 1.f);
}

FString AAegisHelipadScene::GetCutTyped(bool& bOutSent) const
{
	bOutSent = false;
	if (CutStart < 0.0 || !Data) { return FString(); }
	const FString Full = Data->CutMessage.ToString();
	const double Since = GetWorld()->GetTimeSeconds() - CutStart - Data->CutFadeTime - Data->CutTypeDelay;
	if (Since <= 0.0) { return FString(); }
	const int32 N = FMath::Min(Full.Len(), int32(Since * Data->CutTypeRate));
	bOutSent = N >= Full.Len() && Since * Data->CutTypeRate >= Full.Len() + Data->CutTypeRate * 0.6;
	return Full.Left(N);
}

FText AAegisHelipadScene::GetCutSentText() const
{
	return Data ? Data->CutSent : FText::GetEmpty();
}

const AAegisHelipadScene* AAegisHelipadScene::FindActive(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return nullptr; }
	for (TActorIterator<AAegisHelipadScene> It(World); It; ++It)
	{
		if (It->BoardStart >= 0.0) { return *It; }
	}
	return nullptr;
}
