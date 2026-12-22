// GDD §7.3 "Bölüm geçiş ara sahnesi" · AAegisBoatScene (see header).

#include "Story/AegisBoatScene.h"

#include "AegisPlayerCharacter.h"
#include "AegisUI.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Companion/AegisCompanion.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisBoatSceneData.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/AegisAirComponent.h"
#include "Environment/AegisSandstorm.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/AegisWeaponPickup.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Menu/AegisInGameUISubsystem.h"
#include "Sound/SoundBase.h"

namespace
{
	float Ease(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }
}

AAegisBoatScene::AAegisBoatScene()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Hull = CreateDefaultSubobject<USceneComponent>(TEXT("Hull"));
	Hull->SetupAttachment(RootComponent);
	auto MakeMesh = [this](const TCHAR* Name, USceneComponent* Parent)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(Parent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		return C;
	};
	Boat = MakeMesh(TEXT("Boat"), Hull);
	Sea = MakeMesh(TEXT("Sea"), RootComponent);
	Sea->SetCastShadow(false);
	Gun = MakeMesh(TEXT("Gun"), Hull);
	Bottle = MakeMesh(TEXT("Bottle"), Hull);
	Beam = MakeMesh(TEXT("Beam"), Hull);
	Beam->SetCastShadow(false);
	Beam->SetVisibility(false);
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(RootComponent);
	Camera->bConstrainAspectRatio = false;

	DeckLight = CreateDefaultSubobject<USpotLightComponent>(TEXT("DeckLight"));
	DeckLight->SetupAttachment(Hull);
	DeckLight->SetRelativeLocationAndRotation(FVector(-70.f, 0.f, 372.f), FRotator(-34.f, 180.f, 0.f));
	DeckLight->SetIntensityUnits(ELightUnits::Candelas);
	DeckLight->SetIntensity(60.f);
	DeckLight->SetAttenuationRadius(1500.f);
	DeckLight->SetInnerConeAngle(18.f);
	DeckLight->SetOuterConeAngle(52.f);
	DeckLight->SetLightColor(FLinearColor(1.f, 0.72f, 0.42f));
	DeckLight->SetVolumetricScatteringIntensity(1.5f);
	CabinLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("CabinLight"));
	CabinLight->SetupAttachment(Hull);
	CabinLight->SetRelativeLocation(FVector(-86.f, -90.f, 268.f));
	CabinLight->SetIntensityUnits(ELightUnits::Candelas);
	CabinLight->SetIntensity(3.f);
	CabinLight->SetAttenuationRadius(420.f);
	CabinLight->SetLightColor(FLinearColor(1.f, 0.10f, 0.05f));
	PulseLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("PulseLight"));
	PulseLight->SetupAttachment(Hull);
	PulseLight->SetIntensityUnits(ELightUnits::Candelas);
	PulseLight->SetIntensity(0.f);
	PulseLight->SetAttenuationRadius(520.f);
	PulseLight->SetLightColor(FLinearColor(0.35f, 0.7f, 1.f));
	PulseLight->SetCastShadows(false);
	BowLight = CreateDefaultSubobject<USpotLightComponent>(TEXT("BowLight"));
	BowLight->SetupAttachment(Hull);
	BowLight->SetRelativeLocationAndRotation(FVector(60.f, 0.f, 640.f), FRotator(-11.f, 6.f, 0.f));
	BowLight->SetIntensityUnits(ELightUnits::Candelas);
	BowLight->SetIntensity(1100.f);
	BowLight->SetAttenuationRadius(9000.f);
	BowLight->SetInnerConeAngle(5.f);
	BowLight->SetOuterConeAngle(12.f);
	BowLight->SetLightColor(FLinearColor(0.85f, 0.93f, 1.f));
	BowLight->SetVolumetricScatteringIntensity(0.9f);
	for (ULightComponent* L : { (ULightComponent*)DeckLight, (ULightComponent*)CabinLight, (ULightComponent*)PulseLight, (ULightComponent*)BowLight }) { L->SetVisibility(false); }

	SeaAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("SeaAudio"));
	SeaAudio->SetupAttachment(RootComponent);
	SeaAudio->bAutoActivate = false;
	SeaAudio->bAllowSpatialization = false;
	EngineAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("EngineAudio"));
	EngineAudio->SetupAttachment(Hull);
	EngineAudio->bAutoActivate = false;
	EngineAudio->bAllowSpatialization = false;
	Tags.Add(TEXT("StoryTrigger"));
}

void AAegisBoatScene::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (!Data) { return; }
	Boat->SetStaticMesh(Data->BoatMesh);
	Sea->SetStaticMesh(Data->SeaMesh);
	if (Data->SeaMaterial) { Sea->SetMaterial(0, Data->SeaMaterial); }
	Gun->SetStaticMesh(Data->GunMesh);
	Bottle->SetStaticMesh(Data->BottleMesh);
	Bottle->SetRelativeLocation(Data->BottleAt);
	Beam->SetStaticMesh(Data->BeamMesh);
	if (Data->BeamMaterial) { Beam->SetMaterial(0, Data->BeamMaterial); }
}

void AAegisBoatScene::BeginPlay()
{
	Super::BeginPlay();
	// The set is dark and still until it is needed.
	SetActorHiddenInGame(true);
	if (ChapterExit) { ChapterExit->bLocked = true; }
}

void AAegisBoatScene::Play()
{
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (bRunning || bDone || !Data || !P) { return; }
	bRunning = true;
	Clock = -Data->FadeOut;
	if (P->GetAssist()) { P->GetAssist()->SetCinematicLock(true); }
	UE_LOG(LogAegisUI, Log, TEXT("%s: boat scene starts"), *GetName());
}

void AAegisBoatScene::Night()
{
	bNight = true;
	SetActorHiddenInGame(false);
	for (ULightComponent* L : { (ULightComponent*)DeckLight, (ULightComponent*)CabinLight, (ULightComponent*)PulseLight, (ULightComponent*)BowLight }) { L->SetVisibility(true); }
	if (Storm) { Storm->SetActorTickEnabled(false); }
	if (Sun)
	{
		Sun->SetActorRotation(Data->MoonAngle);
		Sun->GetLightComponent()->SetIntensity(Data->MoonIntensity);
		Sun->GetLightComponent()->SetLightColor(Data->MoonColor);
	}
	if (Sky) { Sky->GetLightComponent()->SetIntensity(Data->SkyLight); }
	if (Fog)
	{
		Fog->SetActorLocation(FVector(Fog->GetActorLocation().X, Fog->GetActorLocation().Y, GetActorLocation().Z - 300.f));
		UExponentialHeightFogComponent* F = Fog->GetComponent();
		F->SetFogDensity(Data->FogDensity);
		F->SetFogInscatteringColor(Data->FogColor);
		F->SetDirectionalInscatteringColor(FLinearColor::Black);
		F->SetSkyAtmosphereAmbientContributionColorScale(FLinearColor::Black);
		F->SetStartDistance(0.f);
	}
	if (UAegisAirComponent* Air = UAegisAirComponent::Get(this)) { Air->SetAmount(0.f, 0.1f); }
	if (Data->Air)
	{
		AAegisAirActor* A = GetWorld()->SpawnActorDeferred<AAegisAirActor>(AAegisAirActor::StaticClass(), GetActorTransform());
		if (A) { A->Air->Tuning = Data->Air; A->FinishSpawning(GetActorTransform()); }
	}
	const TArray<FName> Slots = Boat->GetMaterialSlotNames();   // the lamps: bright enough to see, not white boxes
	for (int32 i = 0; i < Slots.Num(); ++i)
	{
		if (!Slots[i].ToString().Contains(TEXT("Glow"))) { continue; }
		if (UMaterialInstanceDynamic* M = Boat->CreateDynamicMaterialInstance(i)) { M->SetScalarParameterValue(TEXT("Glow"), Data->LampGlow); M->SetVectorParameterValue(TEXT("Color"), FLinearColor(1.f, 0.70f, 0.38f)); }
	}
	if (Data->SeaMaterial) { SeaMID = Sea->CreateDynamicMaterialInstance(0, Data->SeaMaterial); }
	if (Data->SeaSound) { SeaAudio->SetSound(Data->SeaSound); SeaAudio->FadeIn(1.5f, 0.8f); }
	if (Data->EngineSound) { EngineAudio->SetSound(Data->EngineSound); EngineAudio->FadeIn(1.5f, 0.35f); }
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->SetViewTarget(this); }
	if (Data->EmreClass)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Emre = GetWorld()->SpawnActor<AAegisCompanion>(Data->EmreClass, GetActorTransform().TransformPosition(Data->EmreAt), FRotator::ZeroRotator, Params);
	}
	if (Emre)
	{
		Emre->bFollowing = false;
		Emre->bHelpInCombat = false;
		Emre->SetActorEnableCollision(false);
		Emre->GetCharacterMovement()->DisableMovement();
		Emre->AttachToComponent(Hull, FAttachmentTransformRules::KeepRelativeTransform);
		Emre->SetActorRelativeLocation(Data->EmreAt + FVector(0.f, 0.f, 96.f));
		Emre->SetActorRelativeRotation(FRotator(0.f, Data->EmreYaw, 0.f));
		if (USkeletalMeshComponent* W = Emre->GetWeaponMesh()) { W->SetVisibility(false, true); }
		TArray<USkeletalMeshComponent*> Meshes;
		Emre->GetComponents(Meshes);
		for (USkeletalMeshComponent* M : Meshes)
		{
			if (M->GetBoneIndex(Data->HandBone) == INDEX_NONE) { continue; }
			Gun->AttachToComponent(M, FAttachmentTransformRules::KeepRelativeTransform, Data->HandBone);
			Gun->SetRelativeTransform(Data->GunInHand);
			GunHolder = M;
			break;
		}
	}
}

void AAegisBoatScene::HoldGun()
{
	// The grip sits in the right hand and the hand guard in the left one, whatever the pose does.
	if (!GunHolder || GunHolder->GetBoneIndex(Data->OtherHandBone) == INDEX_NONE) { return; }
	const FVector R = GunHolder->GetSocketLocation(Data->HandBone), L = GunHolder->GetSocketLocation(Data->OtherHandBone);
	const FVector Hold = (Data->GunGuard - Data->GunGrip).GetSafeNormal(), Want = (L - R).GetSafeNormal();
	if (Want.IsNearlyZero()) { return; }
	const FQuat Base = FRotationMatrix::MakeFromYZ(Want, FVector::UpVector).ToQuat();
	const FQuat Q = FQuat::FindBetweenNormals(Base.RotateVector(Hold), Want) * Base;
	Gun->SetWorldLocationAndRotation(R - Q.RotateVector(Data->GunGrip), Q);
}

void AAegisBoatScene::PlaceCamera(const FRotator& Roll, float Up)
{
	if (Data->Shots.Num() == 0) { return; }
	int32 i = 0;
	while (Data->Shots.IsValidIndex(i + 1) && Clock >= Data->Shots[i + 1].At) { ++i; }
	const FAegisBoatShot& S = Data->Shots[i];
	const float Until = Data->Shots.IsValidIndex(i + 1) ? Data->Shots[i + 1].At : Data->End;
	const float K = Ease((Clock - S.At) / FMath::Max(Until - S.At, 0.1f));
	// Hand-held: a little unrest on top of the way.
	const FVector Hand(1.6f * FMath::Sin(Clock * 1.7f), 1.9f * FMath::Sin(Clock * 1.31f + 2.f), 1.4f * FMath::Sin(Clock * 2.3f + 1.f));
	const FTransform Ride(FRotator(Roll.Pitch * S.Ride, 0.f, Roll.Roll * S.Ride), FVector(0.f, 0.f, Up * S.Ride));
	const FVector At = Ride.TransformPosition(FMath::Lerp(S.From, S.To, K) + Hand), Look = Ride.TransformPosition(FMath::Lerp(S.LookFrom, S.LookTo, K) + Hand * 0.6f);
	FRotator R = (Look - At).Rotation();
	const FVector Fwd = R.Vector();
	R.Roll = (Roll.Roll * Fwd.X + Roll.Pitch * -Fwd.Y) * S.Ride * 0.8f;
	Camera->SetRelativeLocationAndRotation(At, R);
	Camera->SetFieldOfView(S.Fov);
}

void AAegisBoatScene::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Data || bDone) { return; }
	if (!bRunning)
	{
		if (After && After->IsTaken())
		{
			Waited += DeltaSeconds;
			if (Waited >= AfterDelay) { Play(); }
		}
		return;
	}
	Clock += DeltaSeconds;
	if (Clock < 0.f) { return; }
	if (!bNight) { Night(); }

	// The boat climbs a swell and drops: slow big waves with a faster one on top.
	Travel += Data->Speed * DeltaSeconds;
	if (SeaMID) { SeaMID->SetScalarParameterValue(TEXT("Travel"), Travel); }
	const float Swell = FMath::Sin(Clock * 1.15f), Chop = FMath::Sin(Clock * 2.63f + 0.8f);
	const FRotator Roll(Data->PitchDegrees * (0.75f * FMath::Cos(Clock * 1.15f) + 0.25f * Chop), 0.f, Data->RollDegrees * (0.7f * FMath::Sin(Clock * 0.83f + 1.f) + 0.3f * FMath::Sin(Clock * 2.1f)));
	const float Up = Data->Heave * (0.8f * Swell + 0.2f * Chop);
	Hull->SetRelativeLocationAndRotation(FVector(0.f, 0.f, Up), Roll);
	PlaceCamera(Roll, Up);

	// Lightning.
	while (Data->Lightning.IsValidIndex(NextFlash) && Clock >= Data->Lightning[NextFlash])
	{
		++NextFlash;
		FlashLeft = 0.42f;
		if (Data->ThunderSound) { UGameplayStatics::PlaySound2D(this, Data->ThunderSound, 0.8f, FMath::FRandRange(0.85f, 1.05f)); }
	}
	FlashLeft = FMath::Max(0.f, FlashLeft - DeltaSeconds);
	if (Sun)
	{
		const float F = FlashLeft > 0.f ? FMath::Square(FlashLeft / 0.42f) * (FMath::Fmod(FlashLeft, 0.16f) > 0.05f ? 1.f : 0.25f) : 0.f;
		Sun->GetLightComponent()->SetIntensity(Data->MoonIntensity + Data->Flash * F);
	}

	// Emre lifts a bottle with the pull of the Vektor and lets it fall.
	const float Rise = Ease((Clock - Data->BottleUp) / 1.1f) * (1.f - FMath::Square(FMath::Clamp((Clock - Data->BottleDown) / 0.32f, 0.f, 1.f)));
	const bool bLift = Clock >= Data->BottleUp && Clock < Data->BottleDown;
	HoldGun();
	// It floats up into the line of the barrel, wherever his hands hold the gun.
	FVector High = Data->BottleAt + FVector(0.f, 0.f, Data->BottleRise);
	if (GunHolder) { High = Hull->GetComponentTransform().InverseTransformPosition(Gun->GetComponentTransform().TransformPosition(FVector(0.f, Data->BottleAhead, 0.f)) + FVector(0.f, 0.f, Data->BottleRise * 0.7f)); }
	Bottle->SetRelativeLocation(FMath::Lerp(Data->BottleAt, High + FVector(0.f, 5.f * FMath::Sin(Clock * 2.1f), 4.f * FMath::Sin(Clock * 3.3f)), Rise));
	Bottle->SetRelativeRotation(FRotator(24.f * FMath::Sin(Clock * 1.4f) * Rise, Clock * 95.f * Rise, 18.f * Rise));
	if (bLift && !bPulse && Data->PulseSound) { UGameplayStatics::PlaySound2D(this, Data->PulseSound, 0.7f); }
	bPulse = bLift;
	Beam->SetVisibility(bLift);
	PulseLight->SetIntensity(bLift ? 26.f + 6.f * FMath::Sin(Clock * 31.f) : 0.f);
	PulseLight->SetWorldLocation(Bottle->GetComponentLocation() + FVector(0.f, 0.f, 20.f));
	if (bLift)
	{
		const FVector Muzzle = Gun->GetComponentTransform().TransformPosition(Data->GunMuzzle), To = Bottle->GetComponentLocation() + FVector(0.f, 0.f, 12.f);
		Beam->SetWorldLocationAndRotation(Muzzle, (To - Muzzle).Rotation());
		Beam->SetWorldScale3D(FVector(FVector::Dist(Muzzle, To) / 100.f, 0.05f, 0.05f));
	}

	while (Data->Lines.IsValidIndex(NextLine) && Clock >= Data->Lines[NextLine].At)
	{
		const FAegisBoatLine& L = Data->Lines[NextLine++];
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(L.Speaker, L.Text, L.Duration); }
	}
	const float Marks[] = { Data->VisorOn, Data->TraceA, Data->TraceB, Data->Match, Data->VisorOff };
	while (Ticked < 5 && Clock >= Marks[Ticked])
	{
		USoundBase* Snd = Ticked == 0 || Ticked == 4 ? Data->VisorOnSound : Data->VisorTickSound;
		if (Snd) { UGameplayStatics::PlaySound2D(this, Snd, 0.8f, Ticked == 3 ? 0.7f : 1.f); }
		++Ticked;
	}

	if (Clock >= Data->End)
	{
		bDone = true;
		SeaAudio->FadeOut(1.f, 0.f);
		EngineAudio->FadeOut(1.f, 0.f);
		if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)); P && P->GetAssist()) { P->GetAssist()->SetCinematicLock(false); }
		if (ChapterExit)
		{
			ChapterExit->bLocked = false;
			ChapterExit->EndChapter();
		}
		else if (UAegisInGameUISubsystem* UI = UAegisInGameUISubsystem::Get(this)) { UI->ShowChapterReport(); }
		UE_LOG(LogAegisUI, Log, TEXT("%s: boat scene done"), *GetName());
	}
}

float AAegisBoatScene::GetBlack() const
{
	if (!Data || (!bRunning && !bDone)) { return 0.f; }
	if (bDone) { return 1.f; }
	if (Clock < 0.f) { return 1.f - FMath::Clamp(-Clock / FMath::Max(Data->FadeOut, 0.1f), 0.f, 1.f); }
	const float In = 1.f - FMath::Clamp((Clock - 0.5f) / FMath::Max(Data->FadeIn, 0.1f), 0.f, 1.f);
	return FMath::Max(In, 1.f - FMath::Clamp((Data->End - 0.3f - Clock) / 1.4f, 0.f, 1.f));
}

const AAegisBoatScene* AAegisBoatScene::FindActive(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return nullptr; }
	for (TActorIterator<AAegisBoatScene> It(World); It; ++It) { if (It->bRunning) { return *It; } }
	return nullptr;
}
