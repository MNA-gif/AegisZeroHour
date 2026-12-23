// GDD §12 Menus / §4.15 Save · in-game pause menu (see header).

#include "Menu/SAegisPauseMenu.h"

#include "AegisPlayerCharacter.h"
#include "Combat/AegisStyleSubsystem.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Data/AegisSaveSubsystem.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Menu/AegisMenuWidgets.h"
#include "Menu/AegisUIStyle.h"
#include "Menu/SAegisControls.h"
#include "Menu/SAegisSettingsPanel.h"
#include "Widgets/Layout/SBackgroundBlur.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "AegisPause"

using namespace AegisUI;

namespace
{
	const float PausePad = 110.f;

	const FText& DifficultyName(int32 Index)
	{
		static const FText Names[] = { LOCTEXT("Novice", "NOVICE"), LOCTEXT("Operator", "OPERATOR"), LOCTEXT("Valkyrie", "VALKYRIE"), LOCTEXT("ZeroHour", "ZERO HOUR") };
		return Names[FMath::Clamp(Index, 0, 3)];
	}
}

void SAegisPauseMenu::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	OnClosed = InArgs._OnClosed;
	Entries.SetNum(EScreen::Count);
	LastFocus.Init(0, EScreen::Count);
	OpenTime = Now();

	TSharedRef<SWidgetSwitcher> SwitcherRef = SNew(SWidgetSwitcher);
	Switcher = SwitcherRef;
	SwitcherRef->AddSlot()[BuildMain()];
	SwitcherRef->AddSlot()[BuildSave()];
	SwitcherRef->AddSlot()[BuildSettings()];
	SwitcherRef->AddSlot()[BuildControls()];
	TWeakObjectPtr<APlayerController> WeakOwner = Owner;
	SwitcherRef->AddSlot()[BuildConfirm(EScreen::ConfirmMenu, LOCTEXT("ToMenuKicker", "ABORT OPERATION"), LOCTEXT("ToMenuTitle", "QUIT TO MAIN MENU?"),
		LOCTEXT("ToMenuYes", "QUIT TO MAIN MENU"), LOCTEXT("ToMenuYesD", "Progress since the last checkpoint or save is lost."),
		[this, WeakOwner]() { LeaveThen([WeakOwner]() { if (UAegisFrontEndSubsystem* F = UAegisFrontEndSubsystem::Get(WeakOwner.Get())) { F->ReturnToMainMenu(); } }); })];
	SwitcherRef->AddSlot()[BuildConfirm(EScreen::ConfirmDesktop, LOCTEXT("ToDeskKicker", "DISCONNECT NEURAL LINK"), LOCTEXT("ToDeskTitle", "QUIT TO DESKTOP?"),
		LOCTEXT("ToDeskYes", "QUIT TO DESKTOP"), LOCTEXT("ToDeskYesD", "Progress since the last checkpoint or save is lost."),
		[this, WeakOwner]() { LeaveThen([WeakOwner]() { if (UAegisFrontEndSubsystem* F = UAegisFrontEndSubsystem::Get(WeakOwner.Get())) { F->QuitGame(); } }); })];

	ChildSlot
	[
		SNew(SOverlay)
		// The paused game, blurred and darkened.
		+ SOverlay::Slot()
		[
			SNew(SBackgroundBlur)
			.BlurStrength_Lambda([this]() { return 7.f * OpenAlpha; })
			.Padding(0.f)
			[
				SNew(SBorder)
				.BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox"))
				.BorderBackgroundColor_Lambda([this]() { return FSlateColor(WithAlpha(Ink, 0.5f * OpenAlpha)); })
			]
		]
		+ SOverlay::Slot()
		[
			SAssignNew(FadeLayers[0], SAegisBackdrop).Darkness_Lambda([this]() { return Screen == EScreen::Main ? 0.15f : 0.4f; }).LeftShade(true)
		]
		// Screens.
		+ SOverlay::Slot().HAlign(HAlign_Fill).VAlign(VAlign_Fill)
		[
			SAssignNew(FadeLayers[1], SBox)
			[
				SwitcherRef
			]
		]
		// Mission status (right side, main screen only).
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(FMargin(0.f, 96.f, 110.f, 0.f))
		[
			SAssignNew(FadeLayers[2], SBox)
			.Visibility_Lambda([this]() { return Screen == EScreen::Main ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			[
				BuildStatus()
			]
		]
		// Saved toast.
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 0.f, 120.f))
		[
			SNew(SAegisCutPanel).Padding(FMargin(22.f, 12.f, 28.f, 12.f)).Edge(IceBlue).Fill(WithAlpha(Ink, 0.9f))
			.Visibility_Lambda([this]() { return Now() - ToastTime < 2.5 && !Toast.IsEmpty() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 14, 0)[SNew(SAegisIcon).Icon(EAegisMenuIcon::Save).Size(26.f).Color(IceBlue)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(STextBlock).Text_Lambda([this]() { return Toast; }).Font(Heading(20.f, 300.f)).ColorAndOpacity(FLinearColor::White)]
			]
		]
		// Hints.
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 40.f))
		[
			SAssignNew(FadeLayers[3], SAegisKeyLine)
			.Text_Lambda([this]()
			{
				return Screen == EScreen::Settings ? LOCTEXT("HintsSet", "[<  >] CHANGE     [Q / E] TAB     [ESC] BACK")
					: Screen == EScreen::Main ? LOCTEXT("HintsMain", "[ENTER] SELECT     [ESC / P] RESUME")
					: LOCTEXT("HintsSub", "[ENTER] SELECT     [ESC] BACK");
			})
		]
		// Black cover before leaving the level.
		+ SOverlay::Slot()
		[
			SNew(SBorder)
			.Visibility(EVisibility::HitTestInvisible)
			.BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox"))
			.BorderBackgroundColor_Lambda([this]() { return FSlateColor(FLinearColor(0.f, 0.f, 0.f, BlackAlpha)); })
		]
	];

	PlaySound(Ctx(), ESound::Back);
}

UObject* SAegisPauseMenu::Ctx() const { return Owner.Get(); }

AAegisPlayerCharacter* SAegisPauseMenu::Player() const
{
	return Owner.IsValid() ? Cast<AAegisPlayerCharacter>(Owner->GetPawn()) : nullptr;
}

// ---------------------------------------------------------------------------------------------------------------------
// Building blocks
// ---------------------------------------------------------------------------------------------------------------------

TSharedRef<SAegisMenuButton> SAegisPauseMenu::AddEntry(int32 InScreen, TSharedRef<SVerticalBox> Box, const FText& Label, const FText& Desc,
	TFunction<void()> Action, TFunction<bool()> Enabled, TAttribute<FText> Right)
{
	const int32 Index = Entries[InScreen].Num();
	TSharedRef<SAegisMenuButton> Button = SNew(SAegisMenuButton)
		.Text(Label)
		.RightText(Right)
		.Description(Desc)
		.FontSize(28.f)
		.Width(460.f)
		.Enabled_Lambda([Enabled]() { return Enabled ? Enabled() : true; })
		.OnClicked_Lambda([this, Action]() { if (bClosing || LeaveAction) { return; } PlaySound(Ctx(), ESound::Select); if (Action) { Action(); } })
		.OnFocused_Lambda([this, InScreen, Index, Desc]()
		{
			if (LastFocus[InScreen] != Index && Screen == InScreen && !bPendingFocus) { PlaySound(Ctx(), ESound::Hover); }
			LastFocus[InScreen] = Index;
			Description = Desc;
		});
	Box->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[Button];
	Button->SetOrder(Index);
	Entries[InScreen].Add({ Button, Label.ToString(), Enabled, Action });
	return Button;
}

TSharedRef<SWidget> SAegisPauseMenu::BuildMain()
{
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	TWeakObjectPtr<APlayerController> WeakOwner = Owner;

	AddEntry(EScreen::Main, List, LOCTEXT("Resume", "RESUME"), LOCTEXT("ResumeD", "Back to the operation."), [this]() { RequestClose(); })->SetLook(EAegisMenuIcon::Play);
	AddEntry(EScreen::Main, List, LOCTEXT("Restart", "RESTART FROM CHECKPOINT"), LOCTEXT("RestartD", "Return to the last checkpoint. Progress since then is lost."),
		[this]()
		{
			UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(Ctx());
			AAegisPlayerCharacter* P = Player();
			RequestClose();
			if (Save && P && !Save->ReloadLastCheckpoint()) { Save->RespawnAtCheckpoint(P); }
		},
		[this]() { const UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(Ctx()); return Save && Save->HasCheckpoint() && Player() != nullptr; })->SetLook(EAegisMenuIcon::Restart);
	AddEntry(EScreen::Main, List, LOCTEXT("SaveE", "SAVE GAME"), LOCTEXT("SaveD", "Save the current checkpoint to one of three slots."),
		[this]() { GoTo(EScreen::Save); },
		[this]() { const UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(Ctx()); return Save && Save->HasCheckpoint() && Player() != nullptr; })->SetLook(EAegisMenuIcon::Save);
	AddEntry(EScreen::Main, List, LOCTEXT("DiffE", "DIFFICULTY"), LOCTEXT("DiffD", "Novice and Operator can be swapped at any time. Valkyrie and Zero Hour are fixed for the run."),
		[this]()
		{
			if (UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(Ctx()))
			{
				D->SetDifficulty(D->GetDifficultyIndex() == 0 ? 1 : 0);
				PlaySound(Ctx(), ESound::Change);
			}
		},
		[this]() { const UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(Ctx()); return D && D->GetDifficultyIndex() <= 1; },
		TAttribute<FText>::CreateLambda([this]()
		{
			const UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(Ctx());
			return D ? DifficultyName(D->GetDifficultyIndex()) : FText::GetEmpty();
		}))->SetLook(EAegisMenuIcon::Skull);
	AddEntry(EScreen::Main, List, LOCTEXT("ControlsE", "CONTROLS"), LOCTEXT("ControlsD", "Every key at a glance, Chrono-Reflex included."), [this]() { GoTo(EScreen::Controls); })->SetLook(EAegisMenuIcon::Keys);
	AddEntry(EScreen::Main, List, LOCTEXT("SettingsE", "SETTINGS"), LOCTEXT("SettingsD", "Video, audio, controls and accessibility."), [this]() { GoTo(EScreen::Settings); })->SetLook(EAegisMenuIcon::Gear);
	AddEntry(EScreen::Main, List, LOCTEXT("ToMenu", "QUIT TO MAIN MENU"), LOCTEXT("ToMenuD", "Leave the operation."), [this]() { GoTo(EScreen::ConfirmMenu); })->SetLook(EAegisMenuIcon::Exit, &Warning);
	AddEntry(EScreen::Main, List, LOCTEXT("ToDesk", "QUIT TO DESKTOP"), LOCTEXT("ToDeskD", "Close the game."), [this]() { GoTo(EScreen::ConfirmDesktop); })->SetLook(EAegisMenuIcon::Power, &Warning);

	const FAegisChapterInfo Info = UAegisFrontEndSubsystem::Get(Ctx()) ? UAegisFrontEndSubsystem::Get(Ctx())->GetChapterInfo(FString()) : FAegisChapterInfo();
	const FText Kicker = Info.Number > 0
		? FText::Format(LOCTEXT("PauseKickerCh", "OPERATION PAUSED  //  CHAPTER {0}: {1}"), FText::AsNumber(Info.Number), Info.Title)
		: LOCTEXT("PauseKicker", "OPERATION PAUSED");

	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(PausePad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ScreenHead(Kicker, LOCTEXT("PausedTitle", "PAUSED"), EAegisMenuIcon::Clock)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 36, 0, 0)[List]
			+ SVerticalBox::Slot().FillHeight(1.f)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)[SNew(SAegisRule).Width(760.f).Color(IceBlueDim)]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SBox).WidthOverride(760.f).HeightOverride(46.f)
					[
						SNew(STextBlock).Text_Lambda([this]() { return Description; }).Font(Body(16.f)).AutoWrapText(true).ColorAndOpacity(TextDim)
					]
				]
			]
		];
}

FText SAegisPauseMenu::SlotRight(int32 Slot) const
{
	const UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(Ctx());
	if (!Save) { return FText::GetEmpty(); }
	const FAegisSaveSlotInfo Info = Save->GetSlotInfo(Slot);
	if (!Info.bExists) { return LOCTEXT("Empty", "EMPTY"); }
	return FText::FromString(Info.SavedAt.ToString(TEXT("%d.%m.%Y  %H:%M")));
}

TSharedRef<SWidget> SAegisPauseMenu::BuildSave()
{
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	for (int32 Slot = 0; Slot < 3; ++Slot)
	{
		AddEntry(EScreen::Save, List, FText::Format(LOCTEXT("SlotN", "SLOT {0}"), FText::AsNumber(Slot + 1)),
			LOCTEXT("SlotD", "Saves the last checkpoint, inventory, mods and resources. An existing save is replaced."),
			[this, Slot]()
			{
				UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(Ctx());
				const bool bOk = Save && Player() && Save->SaveToSlot(Slot, Player());
				Toast = bOk ? FText::Format(LOCTEXT("Saved", "SAVED TO SLOT {0}"), FText::AsNumber(Slot + 1)) : LOCTEXT("SaveFail", "SAVE FAILED");
				ToastTime = Now();
				PlaySound(Ctx(), bOk ? ESound::Start : ESound::Back);
			},
			nullptr,
			TAttribute<FText>::CreateLambda([this, Slot]() { return SlotRight(Slot); }))->SetLook(EAegisMenuIcon::Save);
	}
	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(PausePad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ScreenHead(LOCTEXT("SaveKicker", "MISSION ARCHIVE"), LOCTEXT("SaveTitle", "SAVE GAME"), EAegisMenuIcon::Save)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 36, 0, 0)[List]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 30, 0, 0)
			[
				SNew(SBox).WidthOverride(700.f)
				[
					SNew(STextBlock).Text_Lambda([this]() { return Description; }).Font(Body(16.f)).AutoWrapText(true).ColorAndOpacity(TextDim)
				]
			]
		];
}

TSharedRef<SWidget> SAegisPauseMenu::BuildSettings()
{
	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(PausePad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ScreenHead(LOCTEXT("SetKicker", "SUIT CONFIGURATION"), LOCTEXT("SetTitle", "SETTINGS"), EAegisMenuIcon::Gear)]
			+ SVerticalBox::Slot().FillHeight(1.f).Padding(0, 34, 0, 0)
			[
				SAssignNew(SettingsPanel, SAegisSettingsPanel).WorldContext(TWeakObjectPtr<UObject>(Owner.Get()))
			]
		];
}

TSharedRef<SWidget> SAegisPauseMenu::BuildControls()
{
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	AddEntry(EScreen::Controls, List, LOCTEXT("ControlsBack", "BACK"), LOCTEXT("ControlsBackD", "Back to the pause menu."), [this]() { Back(); })->SetLook(EAegisMenuIcon::Back);
	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(PausePad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ScreenHead(LOCTEXT("CtlKicker", "MOTOR CONTROL"), LOCTEXT("CtlTitle", "CONTROLS"), EAegisMenuIcon::Keys)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 30, 0, 0)[SNew(SAegisControlsCard).Owner(Owner).Live(false)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 22, 0, 0)[List]
		];
}

TSharedRef<SWidget> SAegisPauseMenu::BuildConfirm(int32 InScreen, const FText& Kicker, const FText& TitleText, const FText& YesLabel, const FText& YesDesc, TFunction<void()> Yes)
{
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	AddEntry(InScreen, List, LOCTEXT("Cancel", "CANCEL"), LOCTEXT("CancelD", "Back to the pause menu."), [this]() { Back(); })->SetLook(EAegisMenuIcon::Back);
	AddEntry(InScreen, List, YesLabel, YesDesc, Yes)->SetLook(EAegisMenuIcon::Exit, &Warning);
	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SAegisCutPanel).Cut(30.f).Fill(WithAlpha(Ink, 0.93f)).Edge(Warning).Padding(FMargin(70.f, 46.f, 90.f, 46.f))
			[
				SNew(SBox)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)[ScreenHead(Kicker, TitleText, EAegisMenuIcon::Warning)]
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 40, 0, 0)[List]
				]
			]
		];
}

FText SAegisPauseMenu::StatusLine(int32 Line) const
{
	const UAegisStyleSubsystem* Style = UAegisStyleSubsystem::Get(Ctx());
	const FAegisChapterReport R = Style ? Style->BuildReport() : FAegisChapterReport();
	switch (Line)
	{
	case 0:
	{
		const int32 S = FMath::FloorToInt(R.TimeSeconds);
		return FText::FromString(FString::Printf(TEXT("%02d:%02d:%02d"), S / 3600, (S / 60) % 60, S % 60));
	}
	case 1: return FText::AsNumber(R.Kills);
	case 2: return FText::AsNumber(R.GloryKills);
	case 3: return FText::AsNumber(R.StealthKills);
	case 4: return FText::AsNumber(R.Alarms);
	case 5: { const UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(Ctx()); return FText::AsNumber(Save ? Save->GetDeaths() : 0); }
	case 6: return FText::FromString(Style ? UAegisStyleSubsystem::RankName(Style->GetRank()) : FString(TEXT("-")));
	case 7: return FText::FromString(Style ? UAegisStyleSubsystem::RankName(R.BestRank) : FString(TEXT("-")));
	case 8: { const UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(Ctx()); return D ? DifficultyName(D->GetDifficultyIndex()) : FText::GetEmpty(); }
	default: return FText::GetEmpty();
	}
}

TSharedRef<SWidget> SAegisPauseMenu::BuildStatus()
{
	static const FText Labels[] = {
		LOCTEXT("StTime", "MISSION TIME"), LOCTEXT("StKills", "HOSTILES DOWN"), LOCTEXT("StGlory", "EXECUTIONS"), LOCTEXT("StStealth", "SILENT TAKEDOWNS"),
		LOCTEXT("StAlarms", "ALARMS RAISED"), LOCTEXT("StDeaths", "SUIT FAILURES"), LOCTEXT("StStyle", "STYLE"), LOCTEXT("StBest", "BEST STYLE"), LOCTEXT("StDiff", "DIFFICULTY") };

	static const EAegisMenuIcon Icons[] = { EAegisMenuIcon::Clock, EAegisMenuIcon::Kill, EAegisMenuIcon::Skull, EAegisMenuIcon::Ghost,
		EAegisMenuIcon::Alarm, EAegisMenuIcon::Heart, EAegisMenuIcon::Star, EAegisMenuIcon::Star, EAegisMenuIcon::Shield };

	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 12)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 10, 0)[SNew(SAegisIcon).Icon(EAegisMenuIcon::Intel).Size(20.f).Color(IceBlue)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(STextBlock).Text(LOCTEXT("StatusKicker", "MISSION STATUS")).Font(Heading(17.f, 260.f)).ColorAndOpacity(IceBlue)]
		];
	for (int32 i = 0; i < UE_ARRAY_COUNT(Labels); ++i)
	{
		Box->AddSlot().AutoHeight().Padding(0, 0, 0, 5)
		[
			SNew(SAegisInfoRow).Icon(Icons[i]).Label(Labels[i]).Width(400.f).FontSize(13.f)
			.Value_Lambda([this, i]() { return StatusLine(i); })
			.ValueColor(i == 6 || i == 7 ? IceBlue : AegisUI::Text)
			.Show_Lambda([this, i]() { return FMath::Clamp(float(Now() - OpenTime - 0.08 - 0.035 * i) / 0.25f, 0.f, 1.f); })
		];
	}
	return SNew(SAegisCutPanel)[Box];
}

// ---------------------------------------------------------------------------------------------------------------------
// Flow
// ---------------------------------------------------------------------------------------------------------------------

void SAegisPauseMenu::GoTo(int32 NewScreen)
{
	if (NewScreen == Screen || bClosing || LeaveAction || !Switcher.IsValid()) { return; }
	Screen = NewScreen;
	Switcher->SetActiveWidgetIndex(Screen);
	ScreenAlpha = 0.f;
	bPendingFocus = true;
	if (Screen == EScreen::Settings && SettingsPanel.IsValid()) { SettingsPanel->SetTab(0); }
}

void SAegisPauseMenu::Back()
{
	if (bClosing || LeaveAction) { return; }
	PlaySound(Ctx(), ESound::Back);
	if (Screen == EScreen::Main) { RequestClose(); return; }
	GoTo(EScreen::Main);
}

void SAegisPauseMenu::RequestClose()
{
	if (bClosing || LeaveAction) { return; }
	bClosing = true;
}

void SAegisPauseMenu::LeaveThen(TFunction<void()> Action)
{
	if (LeaveAction || bClosing) { return; }
	LeaveAction = MoveTemp(Action);
}

void SAegisPauseMenu::FocusScreen()
{
	bPendingFocus = false;
	if (Screen == EScreen::Settings && SettingsPanel.IsValid()) { SettingsPanel->FocusFirst(); return; }
	TArray<FEntry>& List = Entries[Screen];
	int32 Index = LastFocus[Screen];
	if (!List.IsValidIndex(Index) || (List[Index].Enabled && !List[Index].Enabled()))
	{
		Index = List.IndexOfByPredicate([](const FEntry& E) { return !E.Enabled || E.Enabled(); });
	}
	if (List.IsValidIndex(Index))
	{
		FSlateApplication::Get().SetAllUserFocus(List[Index].Button->GetFocusTarget(), EFocusCause::Navigation);
		Description = List[Index].Button->GetDescription();
	}
	else
	{
		FSlateApplication::Get().SetAllUserFocus(SharedThis(this), EFocusCause::SetDirectly);
	}
}

void SAegisPauseMenu::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	// The game is paused, but Slate keeps real time.
	const float Dt = FMath::Clamp(Delta, 0.f, 0.1f);

	if (LeaveAction)
	{
		BlackAlpha = FMath::Min(1.f, BlackAlpha + Dt / 0.5f);
		if (BlackAlpha >= 1.f)
		{
			TFunction<void()> Action = MoveTemp(LeaveAction);
			LeaveAction = nullptr;
			Action();
			return;
		}
	}
	else if (bClosing)
	{
		OpenAlpha = FMath::Max(0.f, OpenAlpha - Dt / 0.14f);
		if (OpenAlpha <= 0.f)
		{
			bClosing = false;
			OnClosed.ExecuteIfBound();
			return;
		}
	}
	else
	{
		OpenAlpha = FMath::Min(1.f, OpenAlpha + Dt / 0.18f);
	}

	for (const TSharedPtr<SWidget>& W : FadeLayers) { if (W.IsValid()) { W->SetRenderOpacity(OpenAlpha); } }
	ScreenAlpha = FMath::Min(1.f, ScreenAlpha + Dt / 0.25f);
	const float Ease = 1.f - FMath::Pow(1.f - ScreenAlpha, 3.f);
	if (Switcher.IsValid())
	{
		Switcher->SetRenderOpacity(Ease);
		Switcher->SetRenderTransform(FSlateRenderTransform(FVector2f((1.f - Ease) * 30.f, 0.f)));
	}
	if (!bClosing && !LeaveAction && !HasAnyUserFocusOrFocusedDescendants()) { bPendingFocus = true; }
	if (bPendingFocus) { FocusScreen(); }
}

FReply SAegisPauseMenu::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key)
{
	if (bClosing || LeaveAction) { return FReply::Handled(); }
	const FKey K = Key.GetKey();
	// A short grace so the key that opened the menu does not close it at once.
	if (Now() - OpenTime < 0.2) { return FReply::Handled(); }
	if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || K == EKeys::BackSpace)
	{
		Back();
		return FReply::Handled();
	}
	if ((K == EKeys::P || K == EKeys::Gamepad_Special_Right) && Screen == EScreen::Main)
	{
		PlaySound(Ctx(), ESound::Back);
		RequestClose();
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply SAegisPauseMenu::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Mouse)
{
	if (Mouse.GetEffectingButton() == EKeys::RightMouseButton) { Back(); return FReply::Handled(); }
	return FReply::Unhandled();
}

TArray<FString> SAegisPauseMenu::GetEntryLabels() const
{
	TArray<FString> Out;
	for (const FEntry& E : Entries[Screen]) { Out.Add(E.Label); }
	return Out;
}

bool SAegisPauseMenu::Activate(const FString& Label)
{
	for (const FEntry& E : Entries[Screen])
	{
		if (E.Label == Label)
		{
			if (E.Enabled && !E.Enabled()) { return false; }
			if (E.Action) { E.Action(); }
			return true;
		}
	}
	return false;
}

#undef LOCTEXT_NAMESPACE
