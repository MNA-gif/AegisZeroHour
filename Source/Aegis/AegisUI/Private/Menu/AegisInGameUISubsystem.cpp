// GDD §12 Menus / §4.14 Chapter report · in-game menus (see header).

#include "Menu/AegisInGameUISubsystem.h"

#include "AegisPlayerCharacter.h"
#include "Combat/AegisStyleSubsystem.h"
#include "Components/BoxComponent.h"
#include "Economy/AegisWorkbench.h"
#include "Engine/GameViewportClient.h"
#include "Widgets/SViewport.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Menu/AegisMenuGameMode.h"
#include "Menu/AegisMusicSubsystem.h"
#include "Menu/AegisUIStyle.h"
#include "Menu/SAegisChapterReport.h"
#include "Menu/SAegisPauseMenu.h"
#include "Framework/Application/IInputProcessor.h"
#include "TimerManager.h"

/** Sees every key before Slate routes it to the focused widget. */
class FAegisMenuKeyProcessor : public IInputProcessor
{
public:
	explicit FAegisMenuKeyProcessor(UAegisInGameUISubsystem* InOwner) : Owner(InOwner) {}
	virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
	{
		UAegisInGameUISubsystem* O = Owner.Get();
		return O && !InKeyEvent.IsRepeat() && O->HandleMenuKey(InKeyEvent.GetKey());
	}
	virtual const TCHAR* GetDebugName() const override { return TEXT("AegisMenuKeys"); }
	TWeakObjectPtr<UAegisInGameUISubsystem> Owner;
};

UAegisInGameUISubsystem* UAegisInGameUISubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<UAegisInGameUISubsystem>() : nullptr;
}

bool UAegisInGameUISubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && Super::ShouldCreateSubsystem(Outer);
}

void UAegisInGameUISubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (FSlateApplication::IsInitialized())
	{
		KeyProcessor = MakeShared<FAegisMenuKeyProcessor>(this);
		FSlateApplication::Get().RegisterInputPreProcessor(KeyProcessor);
	}
}

void UAegisInGameUISubsystem::Deinitialize()
{
	if (KeyProcessor.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(KeyProcessor);
	}
	KeyProcessor.Reset();
	if (GEngine && GEngine->GameViewport)
	{
		if (Pause.IsValid()) { GEngine->GameViewport->RemoveViewportWidgetContent(Pause.ToSharedRef()); }
		if (Report.IsValid()) { GEngine->GameViewport->RemoveViewportWidgetContent(Report.ToSharedRef()); }
	}
	Pause.Reset();
	Report.Reset();
	Super::Deinitialize();
}

APlayerController* UAegisInGameUISubsystem::LocalPC() const
{
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	// The main menu level has its own front end.
	return (PC && PC->IsLocalController() && !PC->IsA<AAegisMenuPlayerController>()) ? PC : nullptr;
}

bool UAegisInGameUISubsystem::CanOpenPause() const
{
	APlayerController* PC = LocalPC();
	return PC && !Pause.IsValid() && !Report.IsValid() && !bBenchWasOpen && !AAegisWorkbench::GetOpenBench(this) && !PC->IsPaused()
		&& FPlatformTime::Seconds() - LastClosed > 0.25 && GEngine && GEngine->GameViewport;
}

bool UAegisInGameUISubsystem::HandleMenuKey(const FKey& Key)
{
	const bool bPauseKey = Key == EKeys::Escape || Key == EKeys::P || Key == EKeys::Gamepad_Special_Right;
	if (!bPauseKey || !GetWorld() || !LocalPC()) { return false; }
	if (Pause.IsValid())
	{
		// Esc steps back (closes from the main page), P / Start close the menu.
		if (Key == EKeys::Escape) { Pause->Back(); }
		else if (Pause->GetScreen() == SAegisPauseMenu::Main) { Pause->RequestClose(); }
		else { Pause->Back(); }
		return true;
	}
	if (Report.IsValid()) { return false; }
	// Only while the game viewport has focus: a key typed into an editor panel during PIE is not ours.
	const TSharedPtr<SViewport> Viewport = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetGameViewportWidget() : nullptr;
	if (!Viewport.IsValid() || !Viewport->HasAnyUserFocusOrFocusedDescendants()) { return false; }
	// Esc closes an open workbench; the bench handles that key itself.
	if (!CanOpenPause()) { return false; }
	return OpenPauseMenu();
}

void UAegisInGameUISubsystem::Tick(float DeltaTime)
{
	// Esc closes an open bench in the same frame: no pause on the frame after a bench was open.
	bBenchWasOpen = AAegisWorkbench::GetOpenBench(this) != nullptr;
}

void UAegisInGameUISubsystem::EnterMenuMode(TSharedRef<SWidget> Focus)
{
	APlayerController* PC = LocalPC();
	if (!PC) { return; }
	PC->SetPause(true);
	PC->bShowMouseCursor = true;
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Focus);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	FSlateApplication::Get().SetAllUserFocus(Focus, EFocusCause::SetDirectly);
}

void UAegisInGameUISubsystem::LeaveMenuMode()
{
	APlayerController* PC = LocalPC();
	if (!PC) { return; }
	PC->SetInputMode(FInputModeGameOnly());
	PC->bShowMouseCursor = false;
	PC->SetPause(false);
	FSlateApplication::Get().SetAllUserFocusToGameViewport();
}

bool UAegisInGameUISubsystem::OpenPauseMenu()
{
	APlayerController* PC = LocalPC();
	if (!PC || Pause.IsValid() || Report.IsValid() || !GEngine || !GEngine->GameViewport) { return false; }
	SAssignNew(Pause, SAegisPauseMenu)
		.Owner(PC)
		.OnClosed(FSimpleDelegate::CreateUObject(this, &UAegisInGameUISubsystem::HandlePauseClosed));
	GEngine->GameViewport->AddViewportWidgetContent(Pause.ToSharedRef(), 50);
	EnterMenuMode(Pause.ToSharedRef());
	return true;
}

void UAegisInGameUISubsystem::ClosePauseMenu()
{
	if (Pause.IsValid()) { Pause->RequestClose(); }
}

bool UAegisInGameUISubsystem::IsPauseMenuOpen() const { return Pause.IsValid(); }

void UAegisInGameUISubsystem::HandlePauseClosed()
{
	if (Pause.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Pause.ToSharedRef());
	}
	Pause.Reset();
	LastClosed = FPlatformTime::Seconds();
	LeaveMenuMode();
}

bool UAegisInGameUISubsystem::ShowChapterReport()
{
	APlayerController* PC = LocalPC();
	if (!PC || Report.IsValid() || !GEngine || !GEngine->GameViewport) { return false; }
	if (Pause.IsValid())
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Pause.ToSharedRef());
		Pause.Reset();
	}
	if (UAegisMusicSubsystem* Music = UAegisMusicSubsystem::Get(this)) { Music->PlayChapterComplete(); }
	const UAegisStyleSubsystem* Style = UAegisStyleSubsystem::Get(this);
	UAegisFrontEndSubsystem* FE = UAegisFrontEndSubsystem::Get(this);
	SAssignNew(Report, SAegisChapterReport)
		.Owner(PC)
		.Report(Style ? Style->BuildReport() : FAegisChapterReport())
		.Chapter(FE ? FE->GetChapterInfo(FString()) : FAegisChapterInfo())
		.bHasNextChapter(FE && !FE->GetNextChapterMap().IsEmpty())
		.OnContinue(FSimpleDelegate::CreateUObject(this, &UAegisInGameUISubsystem::HandleReportContinue));
	GEngine->GameViewport->AddViewportWidgetContent(Report.ToSharedRef(), 60);
	EnterMenuMode(Report.ToSharedRef());
	return true;
}

void UAegisInGameUISubsystem::HandleReportContinue()
{
	// The widget stays (black) until the level unloads; the next map's controller gets game input back.
	if (APlayerController* PC = LocalPC())
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->bShowMouseCursor = false;
	}
	if (UAegisFrontEndSubsystem* FE = UAegisFrontEndSubsystem::Get(this)) { FE->OpenNextChapter(); }
}

int32 UAegisInGameUISubsystem::GetPauseScreen() const { return Pause.IsValid() ? Pause->GetScreen() : -1; }
TArray<FString> UAegisInGameUISubsystem::GetPauseEntries() const { return Pause.IsValid() ? Pause->GetEntryLabels() : TArray<FString>(); }
bool UAegisInGameUISubsystem::PauseActivate(const FString& Label) { return Pause.IsValid() && Pause->Activate(Label); }
void UAegisInGameUISubsystem::PauseBack() { if (Pause.IsValid()) { Pause->Back(); } }
void UAegisInGameUISubsystem::ReportAdvance() { if (Report.IsValid()) { Report->Advance(); } }

// =====================================================================================================================
// AAegisChapterExit
// =====================================================================================================================

AAegisChapterExit::AAegisChapterExit()
{
	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetBoxExtent(FVector(400.f, 400.f, 250.f));
	Trigger->SetCollisionProfileName(TEXT("OverlapOnlyPawn"));
	// OverlapOnlyPawn still blocks Visibility (CLAUDE.md): only the pawn overlaps.
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);
	Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Trigger->SetGenerateOverlapEvents(true);
	Trigger->ShapeColor = FColor(92, 200, 255);
	RootComponent = Trigger;
	Trigger->OnComponentBeginOverlap.AddDynamic(this, &AAegisChapterExit::HandleOverlap);
}

void AAegisChapterExit::HandleOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	const AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(OtherActor);
	if (bFired || bLocked || !Player || Player->IsDead()) { return; }
	bFired = true;
	if (Delay > 0.f)
	{
		GetWorldTimerManager().SetTimer(Timer, FTimerDelegate::CreateWeakLambda(this, [this]() { if (UAegisInGameUISubsystem* UI = UAegisInGameUISubsystem::Get(this)) { UI->ShowChapterReport(); } }), Delay, false);
	}
	else
	{
		EndChapter();
	}
}

void AAegisChapterExit::EndChapter()
{
	bFired = true;
	if (UAegisInGameUISubsystem* UI = UAegisInGameUISubsystem::Get(this)) { UI->ShowChapterReport(); }
}
