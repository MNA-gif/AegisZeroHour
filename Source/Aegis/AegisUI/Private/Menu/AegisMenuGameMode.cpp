// GDD §12 Menus · main menu level classes (see header).

#include "Menu/AegisMenuGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Data/AegisUserOptions.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/HUD.h"
#include "GameFramework/SpectatorPawn.h"
#include "Kismet/GameplayStatics.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Menu/AegisIntroSettings.h"
#include "Menu/AegisMusicSubsystem.h"
#include "Menu/SAegisFrontEnd.h"
#include "Menu/SAegisIntro.h"
#include "Sound/SoundBase.h"

// =====================================================================================================================
// AAegisMenuGameMode
// =====================================================================================================================

AAegisMenuGameMode::AAegisMenuGameMode()
{
	PlayerControllerClass = AAegisMenuPlayerController::StaticClass();
	HUDClass = AHUD::StaticClass();
	DefaultPawnClass = ASpectatorPawn::StaticClass();
	bStartPlayersAsSpectators = true;
}

// =====================================================================================================================
// AAegisMenuPlayerController
// =====================================================================================================================

AAegisMenuPlayerController::AAegisMenuPlayerController()
{
	bShowMouseCursor = true;
	bEnableClickEvents = false;
	bAutoManageActiveCameraTarget = false;
}

AActor* AAegisMenuPlayerController::FindCamera(FName Tag) const
{
	for (TActorIterator<ACameraActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Tag)) { return *It; }
	}
	return nullptr;
}

void AAegisMenuPlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (!IsLocalController()) { return; }

	UAegisUserOptions::ApplyAudio(this);

	// Title shot first; the menu widget moves the camera when the screen changes.
	if (AActor* Cam = FindCamera(TEXT("MenuCam_Title")))
	{
		SetViewTarget(Cam);
		CurrentShot = TEXT("MenuCam_Title");
	}

	UAegisFrontEndSubsystem* FE = UAegisFrontEndSubsystem::Get(this);
	const bool bSkipTitle = FE && FE->HasSeenTitle();
	const bool bCredits = FE && FE->TakeCredits();
	bIntro = !bSkipTitle && !bCredits && UAegisIntroSettings::Get()->bPlayOpening && GEngine && GEngine->GameViewport;

	if (GEngine && GEngine->GameViewport)
	{
		SAssignNew(Menu, SAegisFrontEnd)
			.Owner(this)
			.SkipTitle(bSkipTitle)
			.Credits(bCredits)
			.PlayIntro(bIntro)
			.OnScreenChanged(FOnAegisMenuScreen::CreateUObject(this, &AAegisMenuPlayerController::HandleScreenChanged));
		GEngine->GameViewport->AddViewportWidgetContent(Menu.ToSharedRef(), 10);

		FInputModeUIOnly Mode;
		Mode.SetWidgetToFocus(Menu);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		SetInputMode(Mode);
		FSlateApplication::Get().SetAllUserFocus(Menu, EFocusCause::SetDirectly);
	}

	// Menu music and rain (GDD §10: the Aegis theme in the main menu). Assets in Project Settings > Aegis Audio.
	// With the opening sequence the music waits for its end (TickIntro).
	const UAegisAudioSettings* Audio = UAegisAudioSettings::Get();
	if (!bIntro) { StartMusic(2.5f); }
	if (USoundBase* Rain = Audio->MainMenuAmbience.LoadSynchronous())
	{
		if (UAudioComponent* Amb = UGameplayStatics::CreateSound2D(this, Rain, Audio->MainMenuAmbienceVolume, 1.f, 0.f, nullptr, false, false))
		{
			Amb->FadeIn(3.f, Audio->MainMenuAmbienceVolume);
		}
	}
}

void AAegisMenuPlayerController::StartMusic(float FadeSeconds)
{
	if (bMusicStarted) { return; }
	bMusicStarted = true;
	if (USoundBase* Track = MenuMusic ? MenuMusic.Get() : UAegisAudioSettings::Get()->MainMenuMusic.LoadSynchronous())
	{
		Music = UGameplayStatics::CreateSound2D(this, Track, 1.f, 1.f, 0.f, nullptr, true, false);
		if (Music) { Music->FadeIn(FadeSeconds); }
	}
}

void AAegisMenuPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	if (bIntro) { TickIntro(); }
}

void AAegisMenuPlayerController::TickIntro()
{
	const TSharedPtr<SAegisIntro> Intro = Menu.IsValid() ? Menu->GetIntro() : nullptr;
	const UAegisIntroSettings& D = *UAegisIntroSettings::Get();
	const bool bOver = !Intro.IsValid() || !Intro->IsPlaying();
	if (!bOver && Intro->HasStarted() && !IntroSound)
	{
		if (USoundBase* S = D.Sound.LoadSynchronous()) { IntroSound = UGameplayStatics::SpawnSound2D(this, S, D.SoundVolume, 1.f, FMath::Max(0.f, Intro->GetTime())); }
	}

	float Alpha = 0.f;
	const int32 Shot = bOver ? -1 : Intro->GetShot(Alpha);
	const ACameraActor* A = D.Shots.IsValidIndex(Shot) ? Cast<ACameraActor>(FindCamera(D.Shots[Shot].From)) : nullptr;
	const ACameraActor* B = D.Shots.IsValidIndex(Shot) ? Cast<ACameraActor>(FindCamera(D.Shots[Shot].To)) : nullptr;
	if (A && B)
	{
		if (!IntroCamera)
		{
			IntroCamera = GetWorld()->SpawnActor<ACameraActor>();
			IntroCamera->GetCameraComponent()->bConstrainAspectRatio = false;
		}
		const UCameraComponent* CA = A->GetCameraComponent();
		const UCameraComponent* CB = B->GetCameraComponent();
		UCameraComponent* C = IntroCamera->GetCameraComponent();
		IntroCamera->SetActorLocationAndRotation(FMath::Lerp(A->GetActorLocation(), B->GetActorLocation(), Alpha), FQuat::Slerp(A->GetActorQuat(), B->GetActorQuat(), Alpha));
		C->SetFieldOfView(FMath::Lerp(CA->FieldOfView, CB->FieldOfView, Alpha));
		C->PostProcessSettings = CA->PostProcessSettings;
		C->PostProcessSettings.DepthOfFieldFocalDistance = FMath::Lerp(CA->PostProcessSettings.DepthOfFieldFocalDistance, CB->PostProcessSettings.DepthOfFieldFocalDistance, Alpha);
		if (GetViewTarget() != IntroCamera) { SetViewTarget(IntroCamera); }
		if (Shot != IntroShot)
		{
			// A hard cut: no motion blur and no temporal history over it.
			IntroCamera->GetCameraComponent()->NotifyCameraCut();
			if (PlayerCameraManager) { PlayerCameraManager->SetGameCameraCutThisFrame(); }
		}
	}
	else if (IntroShot >= 0 || bOver)
	{
		if (AActor* Cam = FindCamera(CurrentShot)) { if (GetViewTarget() == IntroCamera) { SetViewTarget(Cam); } }
	}
	IntroShot = Shot;

	if (bOver || Intro->IsPastZero()) { StartMusic(bOver ? 1.5f : 3.f); }
	if (bOver)
	{
		// Skipped: the sound of the sequence goes quickly; at its natural end only the tail is left.
		if (IntroSound && IntroSound->IsPlaying()) { IntroSound->FadeOut(0.5f, 0.f); }
		bIntro = false;
	}
}

float AAegisMenuPlayerController::GetIntroTime() const
{
	const TSharedPtr<SAegisIntro> Intro = Menu.IsValid() ? Menu->GetIntro() : nullptr;
	return Intro.IsValid() && Intro->IsPlaying() ? Intro->GetTime() : -1.f;
}
void AAegisMenuPlayerController::IntroSeek(float Seconds) { if (Menu.IsValid() && Menu->GetIntro()) { Menu->GetIntro()->Seek(Seconds); } }
void AAegisMenuPlayerController::IntroSkip() { if (Menu.IsValid()) { Menu->EndIntro(); } }

void AAegisMenuPlayerController::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Menu.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Menu.ToSharedRef());
	}
	Menu.Reset();
	// FInputModeUIOnly sets IgnoreInput and NoCapture on the game viewport, which outlive this controller:
	// give the next level (gameplay PCs never set an input mode) normal game input back.
	if (IsLocalController())
	{
		SetInputMode(FInputModeGameOnly());
		bShowMouseCursor = false;
	}
	Super::EndPlay(Reason);
}

void AAegisMenuPlayerController::HandleScreenChanged(int32 Screen)
{
	FName Shot = TEXT("MenuCam_Main");
	if (Screen == SAegisFrontEnd::Title) { Shot = TEXT("MenuCam_Title"); }
	else if (Screen == SAegisFrontEnd::Difficulty) { Shot = TEXT("MenuCam_Deploy"); }
	AActor* Cam = FindCamera(Shot);
	if (!Cam) { Cam = FindCamera(TEXT("MenuCam_Main")); Shot = TEXT("MenuCam_Main"); }
	if (Cam && Shot != CurrentShot)
	{
		CurrentShot = Shot;
		SetViewTargetWithBlend(Cam, CameraBlendTime, VTBlend_Cubic);
	}
}

int32 AAegisMenuPlayerController::GetMenuScreen() const { return Menu.IsValid() ? Menu->GetScreen() : -1; }
void AAegisMenuPlayerController::MenuGoTo(int32 Screen) { if (Menu.IsValid()) { Menu->GoTo(Screen); } }
bool AAegisMenuPlayerController::MenuActivate(const FString& Label) { return Menu.IsValid() && Menu->Activate(Label); }
TArray<FString> AAegisMenuPlayerController::GetMenuEntries() const { return Menu.IsValid() ? Menu->GetEntryLabels() : TArray<FString>(); }
void AAegisMenuPlayerController::MenuBack() { if (Menu.IsValid()) { Menu->Back(); } }

// =====================================================================================================================
// AAegisMenuShowcase
// =====================================================================================================================

AAegisMenuShowcase::AAegisMenuShowcase()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;

	// Bind pose is a T-pose facing +X, arms along -Y (left) / +Y (right).
	auto Add = [this](const TCHAR* Bone, FVector Axis, float Deg) { Pose.Add({ FName(Bone), Axis, Deg }); };
	Add(TEXT("upperarm_l"), FVector::XAxisVector, 74.f);
	Add(TEXT("upperarm_r"), FVector::XAxisVector, -74.f);
	Add(TEXT("upperarm_l"), FVector::ZAxisVector, -8.f);
	Add(TEXT("upperarm_r"), FVector::ZAxisVector, 8.f);
	Add(TEXT("lowerarm_l"), FVector::YAxisVector, -18.f);
	Add(TEXT("lowerarm_r"), FVector::YAxisVector, -18.f);
	Add(TEXT("thigh_l"), FVector::XAxisVector, -3.f);
	Add(TEXT("thigh_r"), FVector::XAxisVector, 3.f);
	Add(TEXT("spine_03"), FVector::YAxisVector, 3.f);
	Add(TEXT("head"), FVector::YAxisVector, 6.f);
}

void AAegisMenuShowcase::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	bPosed = false;
	ApplyPose();
}

void AAegisMenuShowcase::ApplyPose()
{
	if (!Mesh || !Mesh->GetSkinnedAsset()) { return; }
	// Back to the bind pose, then each rotation on top of the current component-space rotation (parents first, so children follow).
	for (int32 i = 0; i < Mesh->GetNumBones(); ++i) { Mesh->ResetBoneTransformByName(Mesh->GetBoneName(i)); }
	for (const FAegisShowcaseBone& B : Pose)
	{
		if (Mesh->GetBoneIndex(B.Bone) == INDEX_NONE) { continue; }
		const FTransform Cur = Mesh->GetBoneTransformByName(B.Bone, EBoneSpaces::ComponentSpace);
		const FQuat Delta(B.Axis.GetSafeNormal(), FMath::DegreesToRadians(B.Degrees));
		Mesh->SetBoneRotationByName(B.Bone, (Delta * Cur.GetRotation()).Rotator(), EBoneSpaces::ComponentSpace);
	}
	SpineRest = Mesh->GetBoneTransformByName(TEXT("spine_03"), EBoneSpaces::ComponentSpace).GetRotation();
	HeadRest = Mesh->GetBoneTransformByName(TEXT("head"), EBoneSpaces::ComponentSpace).GetRotation();
	bPosed = true;
}

void AAegisMenuShowcase::BeginPlay()
{
	Super::BeginPlay();
	ApplyPose();
}

void AAegisMenuShowcase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bPosed || !Mesh) { return; }
	Clock += DeltaSeconds;
	const float Breath = FMath::Sin(Clock * 2.f * PI / FMath::Max(0.5f, BreathPeriod)) * BreathDegrees;
	const float Scan = FMath::Sin(Clock * 2.f * PI / FMath::Max(1.f, HeadScanPeriod)) * HeadScanDegrees;
	if (Mesh->GetBoneIndex(TEXT("spine_03")) != INDEX_NONE)
	{
		Mesh->SetBoneRotationByName(TEXT("spine_03"), (FQuat(FVector::YAxisVector, FMath::DegreesToRadians(Breath)) * SpineRest).Rotator(), EBoneSpaces::ComponentSpace);
	}
	if (Mesh->GetBoneIndex(TEXT("head")) != INDEX_NONE)
	{
		Mesh->SetBoneRotationByName(TEXT("head"), (FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(Scan)) * HeadRest).Rotator(), EBoneSpaces::ComponentSpace);
	}
}
