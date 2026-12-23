// GDD §12 Menus / §4.14 Chapter report · in-game menus (see header).

#include "Menu/AegisInGameUISubsystem.h"

#include "AegisPlayerCharacter.h"
#include "Companion/AegisPlayerAssistComponent.h"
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
#include "Combat/AegisChronoComponent.h"
#include "Data/AegisSaveSubsystem.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Menu/SAegisChapterReport.h"
#include "AegisHUD.h"
#include "Menu/SAegisControls.h"
#include "Widgets/Layout/SBox.h"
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
	RemoveWidget(CardHolder);
	RemoveWidget(HintHolder);
	Card.Reset();
	Hint.Reset();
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
	if (Key == EKeys::H && !Pause.IsValid() && !Report.IsValid() && LocalPC() && !LocalPC()->IsPaused())
	{
		const TSharedPtr<SViewport> View = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetGameViewportWidget() : nullptr;
		if (View.IsValid() && View->HasAnyUserFocusOrFocusedDescendants()) { ShowControls(!IsControlsShown()); return true; }
	}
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
	UpdateControls(DeltaTime);
}

// ---------------------------------------------------------------------------------------------------------------------
// GDD §19.6 Controls: the card at the start of Chapter 1 and the Chrono-Reflex reminders
// ---------------------------------------------------------------------------------------------------------------------

void UAegisInGameUISubsystem::RemoveWidget(TSharedPtr<SWidget>& Holder)
{
	if (Holder.IsValid() && GEngine && GEngine->GameViewport) { GEngine->GameViewport->RemoveViewportWidgetContent(Holder.ToSharedRef()); }
	Holder.Reset();
}

void UAegisInGameUISubsystem::ShowControls(bool bShow)
{
	bCardOffered = true;
	if (!bShow)
	{
		if (Card.IsValid()) { Card->Hide(); }
		return;
	}
	APlayerController* PC = LocalPC();
	if (!PC || !GEngine || !GEngine->GameViewport || IsControlsShown()) { return; }
	RemoveWidget(CardHolder);
	CardHolder = SNew(SBox).Visibility(EVisibility::HitTestInvisible).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0.f, 0.f, 46.f, 60.f))
		[SAssignNew(Card, SAegisControlsCard).Owner(PC).Live(true)];
	GEngine->GameViewport->AddViewportWidgetContent(CardHolder.ToSharedRef(), 20);
	AegisUI::PlaySound(PC, AegisUI::ESound::Boot);
}

bool UAegisInGameUISubsystem::IsControlsShown() const { return Card.IsValid() && !Card->IsLeaving(); }
TArray<FString> UAegisInGameUISubsystem::GetControlRows() const { return Card.IsValid() ? Card->GetRows() : TArray<FString>(); }
int32 UAegisInGameUISubsystem::GetControlsDone() const { return Card.IsValid() ? Card->GetDone() : 0; }
FString UAegisInGameUISubsystem::GetKeyHint() const { return Hint.IsValid() && !Hint->IsGone() ? Hint->GetText() : FString(); }

void UAegisInGameUISubsystem::ShowKeyHint(const FText& Title, const FText& Line, float Seconds)
{
	APlayerController* PC = LocalPC();
	const AAegisPlayerCharacter* Player = PC ? Cast<AAegisPlayerCharacter>(PC->GetPawn()) : nullptr;
	const TArray<FKey> Keys = Player ? Player->GetControlKeys(EAegisControl::Chrono) : TArray<FKey>();
	if (Keys.Num() == 0 || !GEngine || !GEngine->GameViewport) { return; }
	RemoveWidget(HintHolder);
	HintHolder = SNew(SBox).Visibility(EVisibility::HitTestInvisible).HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(FMargin(0.f, 210.f, 0.f, 0.f))
		[SAssignNew(Hint, SAegisKeyHint).Key(AAegisPlayerCharacter::GetKeyLabel(Keys[0])).Title(Title).Line(Line).Seconds(Seconds)];
	GEngine->GameViewport->AddViewportWidgetContent(HintHolder.ToSharedRef(), 21);
	AegisUI::PlaySound(PC, AegisUI::ESound::Change);
	SinceHint = 0.f;
	++ChronoHints;
}

void UAegisInGameUISubsystem::UpdateControls(float DeltaTime)
{
	APlayerController* PC = LocalPC();
	AAegisPlayerCharacter* Player = PC ? Cast<AAegisPlayerCharacter>(PC->GetPawn()) : nullptr;
	const AAegisHUD* Hud = PC ? Cast<AAegisHUD>(PC->GetHUD()) : nullptr;
	const bool bCovered = !Player || Player->IsDead() || (Hud && Hud->IsSceneOnScreen()) || Pause.IsValid() || Report.IsValid() || bBenchWasOpen;
	for (const TSharedPtr<SWidget>& W : { CardHolder, HintHolder })
	{
		if (W.IsValid()) { W->SetVisibility(bCovered ? EVisibility::Collapsed : EVisibility::HitTestInvisible); }
	}
	if (Card.IsValid() && Card->IsGone()) { RemoveWidget(CardHolder); Card.Reset(); }
	if (Hint.IsValid() && Hint->IsGone()) { RemoveWidget(HintHolder); Hint.Reset(); }
	if (bCovered || PC->IsPaused()) { return; }

	// A long loading frame counts as one short one, and nothing opens before the key bindings are there to be shown.
	const float Real = FMath::Min(static_cast<float>(FApp::GetDeltaTime()), 0.1f);
	if (Player->GetControlKeys(EAegisControl::Chrono).Num() == 0) { return; }
	LevelTime += Real;
	SinceHint += Real;

	// Chapter 1, at its start, not in a loaded save further in.
	if (!bCardOffered && LevelTime > 2.5f)
	{
		bCardOffered = true;
		const UAegisFrontEndSubsystem* FE = UAegisFrontEndSubsystem::Get(this);
		if (FE && FE->GetChapterInfo(FString()).Number == 1)
		{
			for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
			{
				if (FVector::Dist2D(It->GetActorLocation(), Player->GetActorLocation()) < 3000.0) { ShowControls(true); break; }
			}
		}
	}

	UAegisChronoComponent* Chrono = Player->GetChrono();
	if (!Chrono) { return; }
	const bool bActive = Chrono->IsChronoActive();
	if (bActive && !bChronoWasActive)
	{
		++ChronoUses;
		if (Hint.IsValid()) { Hint->Hide(); }
	}
	bChronoWasActive = bActive;
	// Whoever has used it twice knows the key.
	if (bActive || !Chrono->CanStartChrono() || ChronoUses >= 2 || ChronoHints >= 5 || IsControlsShown()) { return; }
	if (Player->GetAssist() && Player->GetAssist()->IsDowned()) { return; }

	int32 Fighting = 0;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (!It->IsDead() && It->GetDistanceTo(Player) < 2500.f && It->GetDetection() && It->GetDetection()->GetAlarmState() == EAegisAlarmState::Combat) { ++Fighting; }
	}
	const float Health = Player->GetHealth() / FMath::Max(1.f, Player->GetMaxHealth());
	if (!bReadyHintGiven && Fighting > 0)
	{
		bReadyHintGiven = true;
		ShowKeyHint(NSLOCTEXT("AegisControls", "HintReady", "CHRONO-REFLEX READY"), NSLOCTEXT("AegisControls", "HintReadyD", "Slow the world down. You keep your speed."), 6.f);
	}
	else if (SinceHint > 25.f && ((Fighting >= 1 && Health < 0.45f) || Fighting >= 4))
	{
		ShowKeyHint(NSLOCTEXT("AegisControls", "HintNeed", "SLOW TIME NOW"), NSLOCTEXT("AegisControls", "HintNeedD", "Chrono-Reflex is charged."), 4.f);
	}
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
	const AAegisPlayerCharacter* Dead = PC ? Cast<AAegisPlayerCharacter>(PC->GetPawn()) : nullptr;
	if (Dead && Dead->IsDead()) { return false; }   // the death screen holds the game; the way back is running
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
