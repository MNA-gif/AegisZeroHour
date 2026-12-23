// GDD §12 Menus · main menu (see header).

#include "Menu/SAegisFrontEnd.h"

#include "AegisGameplaySettings.h"
#include "Data/AegisDifficultyData.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Data/AegisSaveSubsystem.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Menu/AegisMenuWidgets.h"
#include "Menu/AegisUIStyle.h"
#include "Menu/SAegisIntro.h"
#include "Menu/SAegisSettingsPanel.h"
#include "Misc/DateTime.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "AegisFrontEnd"

using namespace AegisUI;

namespace
{
	const float LeftPad = 110.f;
	const TCHAR* BootLines[] = {
		TEXT("AEGIS BIO-DYNAMICS  //  VALKYRIE MK-IX COMBAT SUIT"),
		TEXT("NEURAL LINK ......................... OK"),
		TEXT("HYDRAULIC FRAME ..................... OK"),
		TEXT("TITANIUM PLATES  4/4 ................ OK"),
		TEXT("CHRONO-REFLEX CORE .................. OK"),
		TEXT("VISOR ............................... ONLINE"),
	};
	constexpr int32 NumBootLines = UE_ARRAY_COUNT(BootLines);

	const UAegisDifficultyData* DifficultyData(int32 Index)
	{
		const UAegisGameplaySettings* S = GetDefault<UAegisGameplaySettings>();
		return S && S->Difficulties.IsValidIndex(Index) ? S->Difficulties[Index].LoadSynchronous() : nullptr;
	}

	const FLinearColor& DifficultyColor(int32 Index) { return Index <= 1 ? IceBlue : Index == 2 ? Warning : Danger; }
}

void SAegisFrontEnd::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	OnScreenChanged = InArgs._OnScreenChanged;
	Entries.SetNum(EScreen::Count);
	LastFocus.Init(-1, EScreen::Count);
	ConstructTime = Now();
	ScreenTime = ConstructTime;
	Screen = InArgs._Credits ? EScreen::Credits : InArgs._SkipTitle ? EScreen::Main : EScreen::Title;
	bTitleShown = !InArgs._SkipTitle;

	TSharedRef<SWidgetSwitcher> SwitcherRef = SNew(SWidgetSwitcher).WidgetIndex_Lambda([this]() { return Screen; });
	Switcher = SwitcherRef;
	if (bTitleShown && InArgs._PlayIntro) { Intro = SNew(SAegisIntro); }
	SwitcherRef->AddSlot()[BuildTitle()];
	SwitcherRef->AddSlot()[BuildMain()];
	SwitcherRef->AddSlot()[BuildDifficulty()];
	SwitcherRef->AddSlot()[BuildLoad()];
	SwitcherRef->AddSlot()[BuildSettings()];
	SwitcherRef->AddSlot()[BuildCredits()];
	SwitcherRef->AddSlot()[BuildQuit()];

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SAegisBackdrop)
			.Visibility_Lambda([this]() { return Intro.IsValid() ? EVisibility::Collapsed : EVisibility::SelfHitTestInvisible; })
			.Darkness_Lambda([this]() { return (Screen == EScreen::Settings || Screen == EScreen::Credits || Screen == EScreen::Load) ? 0.55f : (Screen == EScreen::Quit ? 0.7f : 0.f); })
		]
		+ SOverlay::Slot()
		[
			SwitcherRef
		]
		+ SOverlay::Slot()
		[
			SAssignNew(IntroLayer, SBox)[Intro.IsValid() ? StaticCastSharedRef<SWidget>(Intro.ToSharedRef()) : SNullWidget::NullWidget]
		]
		+ SOverlay::Slot()
		[
			SNew(SBorder)
			.Visibility(EVisibility::HitTestInvisible)
			.BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox"))
			.BorderBackgroundColor_Lambda([this]() { return FSlateColor(FLinearColor(0.f, 0.f, 0.f, FadeAlpha)); })
		]
	];

	OnScreenChanged.ExecuteIfBound(Screen);
	if (Screen == EScreen::Title && !Intro.IsValid()) { Sound(int32(ESound::Boot)); }
}

UObject* SAegisFrontEnd::Ctx() const { return Owner.Get(); }

void SAegisFrontEnd::Sound(int32 Which) const { PlaySound(Ctx(), ESound(Which)); }

// ---------------------------------------------------------------------------------------------------------------------
// Building blocks
// ---------------------------------------------------------------------------------------------------------------------

TSharedRef<SAegisMenuButton> SAegisFrontEnd::AddEntry(int32 InScreen, TSharedRef<SVerticalBox> Box, const FText& Label, const FText& Desc,
	TFunction<void()> Action, TFunction<bool()> Enabled, TAttribute<FText> Right, float FontSize)
{
	const int32 Index = Entries[InScreen].Num();
	TSharedRef<SAegisMenuButton> Button = SNew(SAegisMenuButton)
		.Text(Label)
		.RightText(Right)
		.Description(Desc)
		.FontSize(FontSize)
		.Enabled_Lambda([Enabled]() { return Enabled ? Enabled() : true; })
		.OnClicked_Lambda([this, Action]() { Sound(int32(ESound::Select)); if (Action) { Action(); } })
		.OnFocused_Lambda([this, InScreen, Index, Desc]()
		{
			if (LastFocus[InScreen] != Index && Screen == InScreen && !bPendingFocus) { Sound(int32(ESound::Hover)); }
			LastFocus[InScreen] = Index;
			Description = Desc;
		});
	Box->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[Button];
	Button->SetOrder(Index);
	Entries[InScreen].Add({ Button, Label.ToString(), Enabled, Action });
	return Button;
}

TSharedRef<SWidget> SAegisFrontEnd::Footer()
{
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)
		[
			SNew(SAegisRule).Width(760.f).Color(IceBlueDim)
		]
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SBox).WidthOverride(760.f).HeightOverride(46.f)
			[
				SNew(SHorizontalBox).Visibility_Lambda([this]() { return Description.IsEmpty() ? EVisibility::Hidden : EVisibility::HitTestInvisible; })
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(0, 1, 12, 0)[SNew(SAegisIcon).Icon(EAegisMenuIcon::Info).Size(20.f).Color(IceBlueDim)]
				+ SHorizontalBox::Slot().FillWidth(1.f)
				[
					SNew(STextBlock)
					.Text_Lambda([this]() { return Description; })
					.Font(Body(16.f))
					.AutoWrapText(true)
					.ColorAndOpacity(TextDim)
				]
			]
		];
}

// ---------------------------------------------------------------------------------------------------------------------
// Screens
// ---------------------------------------------------------------------------------------------------------------------

TSharedRef<SWidget> SAegisFrontEnd::BuildTitle()
{
	auto Reveal = [this](float Delay, float Length)
	{
		return [this, Delay, Length]() { return FMath::Clamp(float(Now() - ConstructTime - Delay) / Length, 0.f, 1.f); };
	};
	const auto LogoAlpha = Reveal(1.7f, 0.9f);
	const auto TitleAlpha = Reveal(2.1f, 0.9f);
	const auto PromptAlpha = Reveal(3.0f, 0.6f);

	return SNew(SOverlay)
		// Visor boot log (top left), typed line by line.
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(FMargin(70.f, 66.f, 0.f, 0.f))
		[
			SNew(STextBlock)
			.Font(Mono(13.f))
			.ColorAndOpacity(WithAlpha(IceBlue, 0.85f))
			.Text_Lambda([this]()
			{
				const double T = Now() - ConstructTime;
				FString Out;
				for (int32 i = 0; i < NumBootLines; ++i)
				{
					const double Start = 0.15 + i * 0.26;
					if (T < Start) { break; }
					const FString Line = BootLines[i];
					const int32 Chars = FMath::Min(Line.Len(), int32((T - Start) * 90.0));
					Out += Line.Left(Chars) + TEXT("\n");
				}
				return FText::FromString(Out);
			})
		]
		// Title block (bottom left; the suit stands on the right of the title shot).
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(FMargin(LeftPad, 0.f, 0.f, 120.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(4, 0, 0, 10)
			[
				SNew(SAegisLogo).Size(92.f)
				.Color_Lambda([LogoAlpha]() { return WithAlpha(IceBlue, LogoAlpha()); })
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)
			[
				SNew(STextBlock)
				.Text(LOCTEXT("Aegis", "AEGIS"))
				.Font(Heading(120.f, 380.f))
				.ColorAndOpacity_Lambda([TitleAlpha]() { return FSlateColor(WithAlpha(FLinearColor::White, TitleAlpha())); })
				.ShadowOffset(FVector2D(0, 3)).ShadowColorAndOpacity_Lambda([TitleAlpha]() { return FLinearColor(0.f, 0.f, 0.f, 0.6f * TitleAlpha()); })
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(6, -16, 0, 0)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SNew(STextBlock)
					.Text(LOCTEXT("ZeroHour", "ZERO HOUR"))
					.Font(Heading(30.f, 900.f))
					.ColorAndOpacity_Lambda([TitleAlpha]()
					{
						// A short visor flicker as it appears.
						const float A = TitleAlpha();
						const float Flick = (A < 1.f && FMath::Fmod(Now() * 23.0, 1.0) < 0.35) ? 0.3f : 1.f;
						return FSlateColor(WithAlpha(IceBlue, A * Flick));
					})
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(22, 0, 0, 0)
				[
					SNew(SAegisRule).Width(180.f).Color(IceBlue)
					.Visibility_Lambda([TitleAlpha]() { return TitleAlpha() > 0.3f ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
				]
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(6, 64, 0, 0)
			[
				SNew(STextBlock)
				.Text(LOCTEXT("PressAny", "PRESS ANY KEY"))
				.Font(Heading(18.f, 600.f))
				.ColorAndOpacity_Lambda([PromptAlpha]()
				{
					const float Pulse = 0.45f + 0.55f * (0.5f + 0.5f * FMath::Sin(float(Now()) * 3.2f));
					return FSlateColor(WithAlpha(FLinearColor::White, PromptAlpha() * Pulse));
				})
			]
		]
		// Small print.
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 72.f))
		[
			SNew(STextBlock).Text(LOCTEXT("TitleFoot", "PROTOTYPE COMBAT SUIT  //  CLEARANCE: VANGUARD")).Font(Mono(12.f)).ColorAndOpacity(TextOff)
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 52.f))
		[
			SNew(STextBlock).Text(LOCTEXT("Build", "BUILD 0.1  //  UNREAL ENGINE 5.8")).Font(Mono(12.f)).ColorAndOpacity(TextOff)
		];
}

TSharedRef<SWidget> SAegisFrontEnd::BuildMain()
{
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	UAegisFrontEndSubsystem* FE = UAegisFrontEndSubsystem::Get(Ctx());
	TWeakObjectPtr<UAegisFrontEndSubsystem> WeakFE = FE;

	AddEntry(EScreen::Main, List, LOCTEXT("Continue", "CONTINUE"), LOCTEXT("ContinueD", "Resume from your latest save."),
		[this, WeakFE]() { if (UAegisFrontEndSubsystem* F = WeakFE.Get()) { const int32 Slot = F->GetLatestSlot(); FadeOutThen([WeakFE, Slot]() { if (WeakFE.IsValid()) { WeakFE->LoadSlot(Slot); } }); } },
		[WeakFE]() { return WeakFE.IsValid() && WeakFE->GetLatestSlot() >= 0; },
		TAttribute<FText>::CreateLambda([this, WeakFE]() { const int32 Slot = WeakFE.IsValid() ? WeakFE->GetLatestSlot() : -1; return Slot >= 0 ? SlotTitle(Slot) : FText::GetEmpty(); }))->SetLook(EAegisMenuIcon::Play);
	AddEntry(EScreen::Main, List, LOCTEXT("NewGame", "NEW GAME"), LOCTEXT("NewGameD", "Start the operation from Chapter 1: Rusty Rain."),
		[this]() { GoTo(EScreen::Difficulty); })->SetLook(EAegisMenuIcon::Star);
	AddEntry(EScreen::Main, List, LOCTEXT("LoadGame", "LOAD GAME"), LOCTEXT("LoadGameD", "Continue from a manual save or the autosave."),
		[this]() { GoTo(EScreen::Load); },
		[WeakFE]() { return WeakFE.IsValid() && WeakFE->GetLatestSlot() >= 0; })->SetLook(EAegisMenuIcon::Load);
	AddEntry(EScreen::Main, List, LOCTEXT("SettingsE", "SETTINGS"), LOCTEXT("SettingsD", "Video, audio, controls and accessibility."),
		[this]() { GoTo(EScreen::Settings); })->SetLook(EAegisMenuIcon::Gear);
	AddEntry(EScreen::Main, List, LOCTEXT("CreditsE", "CREDITS"), LOCTEXT("CreditsD", "The team behind AEGIS: ZERO HOUR."),
		[this]() { GoTo(EScreen::Credits); })->SetLook(EAegisMenuIcon::People);
	AddEntry(EScreen::Main, List, LOCTEXT("QuitE", "QUIT"), LOCTEXT("QuitD", "Close the game."),
		[this]() { GoTo(EScreen::Quit); })->SetLook(EAegisMenuIcon::Power, &Warning);

	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(LeftPad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			// Logo + name.
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 18, 0)
				[
					SNew(SAegisLogo).Size(70.f).Color(IceBlue)
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()
					[
						SNew(STextBlock).Text(LOCTEXT("Aegis", "AEGIS")).Font(Heading(58.f, 520.f)).ColorAndOpacity(FLinearColor::White)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(2, -8, 0, 0)
					[
						SNew(STextBlock).Text(LOCTEXT("ZeroHour", "ZERO HOUR")).Font(Heading(17.f, 1450.f)).ColorAndOpacity(IceBlue)
					]
				]
			]
			+ SVerticalBox::Slot().FillHeight(1.f).VAlign(VAlign_Center).Padding(0, 0, 0, 0)
			[
				List
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				Footer()
			]
		]
		// Suit telemetry (top right).
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(FMargin(0.f, 70.f, 70.f, 0.f))
		[
			SNew(SVerticalBox).Visibility(EVisibility::HitTestInvisible)
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 5)[SNew(SAegisInfoRow).Icon(EAegisMenuIcon::Clock).Label(LOCTEXT("TelTime", "LOCAL TIME")).Width(300.f).FontSize(12.f)
				.Value_Lambda([]() { const FDateTime N = FDateTime::Now(); return FText::FromString(FString::Printf(TEXT("%02d:%02d:%02d"), N.GetHour(), N.GetMinute(), N.GetSecond())); })]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 5)[SNew(SAegisInfoRow).Icon(EAegisMenuIcon::Heart).Label(LOCTEXT("TelSuit", "SUIT INTEGRITY")).Value(LOCTEXT("TelSuitV", "100%")).Bar(1.f).ValueColor(IceBlue).Width(300.f).FontSize(12.f)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 5)[SNew(SAegisInfoRow).Icon(EAegisMenuIcon::Shield).Label(LOCTEXT("TelPlates", "ARMOR PLATES")).Value(LOCTEXT("TelPlatesV", "4 / 4")).Bar(1.f).ValueColor(IceBlue).Width(300.f).FontSize(12.f)]
			+ SVerticalBox::Slot().AutoHeight()[SNew(SAegisInfoRow).Icon(EAegisMenuIcon::Link).Label(LOCTEXT("TelLink", "UPLINK")).Value(LOCTEXT("TelLinkV", "AEGIS COMMAND")).Width(300.f).FontSize(12.f)]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 52.f))
		[
			SNew(SAegisKeyLine).Text(LOCTEXT("Hints", "[ENTER] SELECT     [ESC] BACK"))
		];
}

FText SAegisFrontEnd::DifficultyDetail(int32 Index) const
{
	static const FText Desc[] = {
		LOCTEXT("DNov", "For players new to fast shooters. Enemies hit softer, come in smaller numbers and wait longer before they strike."),
		LOCTEXT("DOp", "The intended experience. Fast, demanding and fair. Keep moving and the suit keeps you alive."),
		LOCTEXT("DVal", "For veterans. More enemies, harder hits, shorter warnings and scarcer supplies."),
		LOCTEXT("DZero", "The suit at its limit. Double damage, the shortest warnings, and checkpoints only at the start of a chapter."),
	};
	return Desc[FMath::Clamp(Index, 0, 3)];
}

TSharedRef<SWidget> SAegisFrontEnd::DifficultyRow(int32 Row) const
{
	static const FText Names[] = { LOCTEXT("DifDamage", "DAMAGE TAKEN"), LOCTEXT("DifCount", "ENEMY COUNT"), LOCTEXT("DifWarn", "ATTACK WARNING"), LOCTEXT("DifCheck", "CHECKPOINTS") };
	static const EAegisMenuIcon Icons[] = { EAegisMenuIcon::Heart, EAegisMenuIcon::Skull, EAegisMenuIcon::Clock, EAegisMenuIcon::Save };
	return SNew(SAegisInfoRow).Icon(Icons[Row]).Label(Names[Row]).Width(576.f).FontSize(14.f)
		.ValueColor_Lambda([this]() { return DifficultyColor(FocusedDifficulty); })
		.Value_Lambda([this, Row]()
		{
			const UAegisDifficultyData* D = DifficultyData(FocusedDifficulty);
			if (!D) { return FText::GetEmpty(); }
			if (Row == 3) { return D->bCheckpointsOnlyAtChapterStart ? LOCTEXT("DifChapter", "CHAPTER START ONLY") : LOCTEXT("DifArena", "EVERY ARENA"); }
			return FText::FromString(Row == 0 ? FString::Printf(TEXT("x%.1f"), D->DamageTakenMultiplier) : Row == 1 ? FString::Printf(TEXT("x%.1f"), D->EnemyCountMultiplier) : FString::Printf(TEXT("%.1f s"), D->TelegraphSeconds));
		})
		// The bars compare with the hardest setting (the warning with the longest one).
		.Bar_Lambda([this, Row]()
		{
			const UAegisDifficultyData* D = DifficultyData(FocusedDifficulty);
			if (!D || Row == 3) { return -1.f; }
			auto Of = [Row](const UAegisDifficultyData* X) { return Row == 0 ? X->DamageTakenMultiplier : Row == 1 ? X->EnemyCountMultiplier : X->TelegraphSeconds; };
			float Most = 0.01f;
			for (int32 i = 0; i < 4; ++i) { if (const UAegisDifficultyData* X = DifficultyData(i)) { Most = FMath::Max(Most, Of(X)); } }
			return Of(D) / Most;
		});
}

TSharedRef<SWidget> SAegisFrontEnd::BuildDifficulty()
{
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	TWeakObjectPtr<APlayerController> WeakOwner = Owner;
	static const FText Names[] = { LOCTEXT("Novice", "NOVICE"), LOCTEXT("Operator", "OPERATOR"), LOCTEXT("Valkyrie", "VALKYRIE"), LOCTEXT("ZeroHourD", "ZERO HOUR") };
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bLockable = i == 3;
		TSharedRef<SAegisMenuButton> B = AddEntry(EScreen::Difficulty, List, Names[i], FText::GetEmpty(),
			[this, i, WeakOwner]()
			{
				Sound(int32(ESound::Start));
				FadeOutThen([WeakOwner, i]() { if (UAegisFrontEndSubsystem* F = UAegisFrontEndSubsystem::Get(WeakOwner.Get())) { F->StartNewGame(i); } });
			},
			[this, bLockable]()
			{
				if (!bLockable) { return true; }
				const UAegisDifficultySubsystem* Diff = UAegisDifficultySubsystem::Get(Ctx());
				return Diff && Diff->IsGameFinished();
			},
			TAttribute<FText>::CreateLambda([this, i]()
			{
				if (i == 1) { return LOCTEXT("Recommended", "RECOMMENDED"); }
				if (i == 3) { const UAegisDifficultySubsystem* Diff = UAegisDifficultySubsystem::Get(Ctx()); if (!Diff || !Diff->IsGameFinished()) { return LOCTEXT("Locked", "LOCKED"); } }
				return FText::GetEmpty();
			}));
		B->SetOnFocusedEx(FSimpleDelegate::CreateLambda([this, i]() { FocusedDifficulty = i; }));
		static const EAegisMenuIcon Icons[] = { EAegisMenuIcon::Shield, EAegisMenuIcon::Kill, EAegisMenuIcon::Blade, EAegisMenuIcon::Skull };
		B->SetLook(Icons[i], &DifficultyColor(i));
	}
	LastFocus[EScreen::Difficulty] = 1;   // Operator is the default

	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(LeftPad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ScreenHead(LOCTEXT("DiffKicker", "NEW OPERATION  //  CHAPTER 1: RUSTY RAIN"), LOCTEXT("DiffTitle", "SELECT DIFFICULTY"), EAegisMenuIcon::Shield)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 40, 0, 0)[List]
			+ SVerticalBox::Slot().FillHeight(1.f)
			[
				SNew(SBox).WidthOverride(620.f).Padding(FMargin(0, 26, 0, 0)).VAlign(VAlign_Top)
				[
					SNew(SAegisCutPanel).Edge_Lambda([this]() { return WithAlpha(DifficultyColor(FocusedDifficulty), 0.8f); })
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 12)
						[
							SNew(SBox).HeightOverride(48.f)
							[
								SNew(STextBlock).Font(Body(16.f)).AutoWrapText(true).ColorAndOpacity(AegisUI::Text)
								.Text_Lambda([this]() { return DifficultyDetail(FocusedDifficulty); })
							]
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)[DifficultyRow(0)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)[DifficultyRow(1)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)[DifficultyRow(2)]
						+ SVerticalBox::Slot().AutoHeight()[DifficultyRow(3)]
					]
				]
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(STextBlock).Text(LOCTEXT("DiffNote", "Novice and Operator can be changed in the pause menu. Zero Hour unlocks when the game is finished.")).Font(Body(14.f)).ColorAndOpacity(TextDim)
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 52.f))
		[
			SNew(SAegisKeyLine).Text(LOCTEXT("HintsDiff", "[ENTER] DEPLOY     [ESC] BACK"))
		];
}

FText SAegisFrontEnd::SlotTitle(int32 Slot) const
{
	const UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(Ctx());
	if (!Save) { return FText::GetEmpty(); }
	const FAegisSaveSlotInfo Info = Save->GetSlotInfo(Slot);
	if (!Info.bExists) { return LOCTEXT("Empty", "EMPTY"); }
	return FText::FromString(Info.SavedAt.ToString(TEXT("%d.%m.%Y  %H:%M")));
}

FText SAegisFrontEnd::SlotDetail(int32 Slot) const
{
	const UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(Ctx());
	if (!Save) { return FText::GetEmpty(); }
	const FAegisSaveSlotInfo Info = Save->GetSlotInfo(Slot);
	if (!Info.bExists) { return LOCTEXT("EmptyD", "No save in this slot."); }
	const int32 Minutes = FMath::FloorToInt(Info.PlaySeconds / 60.f);
	// "Ch4_CP03" reads as chapter and checkpoint.
	FString Place = Info.CheckpointId.ToString(), Left, Right;
	if (Place.StartsWith(TEXT("Ch")) && Place.Split(TEXT("_CP"), &Left, &Right) && Right.IsNumeric())
	{
		Place = FString::Printf(TEXT("Chapter %s, checkpoint %d"), *Left.Mid(2), FCString::Atoi(*Right));
	}
	return FText::FromString(FString::Printf(TEXT("%s%s  //  play time %dh %02dm"), *(Info.Label.IsEmpty() ? FString() : Info.Label + TEXT("  //  ")), *Place, Minutes / 60, Minutes % 60));
}

TSharedRef<SWidget> SAegisFrontEnd::BuildLoad()
{
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	TWeakObjectPtr<APlayerController> WeakOwner = Owner;
	for (int32 Slot : { int32(UAegisSaveSubsystem::AutoSlot), 0, 1, 2 })
	{
		const FText Name = Slot == UAegisSaveSubsystem::AutoSlot ? LOCTEXT("AutoSlot", "AUTOSAVE") : FText::Format(LOCTEXT("SlotN", "SLOT {0}"), FText::AsNumber(Slot + 1));
		TSharedRef<SAegisMenuButton> B = AddEntry(EScreen::Load, List, Name, FText::GetEmpty(),
			[this, Slot, WeakOwner]() { FadeOutThen([WeakOwner, Slot]() { if (UAegisFrontEndSubsystem* F = UAegisFrontEndSubsystem::Get(WeakOwner.Get())) { F->LoadSlot(Slot); } }); },
			[this, Slot]() { const UAegisSaveSubsystem* S = UAegisSaveSubsystem::Get(Ctx()); return S && S->GetSlotInfo(Slot).bExists; },
			TAttribute<FText>::CreateLambda([this, Slot]() { return SlotTitle(Slot); }));
		B->SetOnFocusedEx(FSimpleDelegate::CreateLambda([this, Slot]() { Description = SlotDetail(Slot); }));
		B->SetLook(Slot == UAegisSaveSubsystem::AutoSlot ? EAegisMenuIcon::Restart : EAegisMenuIcon::Save);
	}

	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(LeftPad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ScreenHead(LOCTEXT("LoadKicker", "MISSION ARCHIVE"), LOCTEXT("LoadTitle", "LOAD GAME"), EAegisMenuIcon::Load)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 40, 0, 0)[List]
			+ SVerticalBox::Slot().FillHeight(1.f)
			+ SVerticalBox::Slot().AutoHeight()[Footer()]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 52.f))
		[
			SNew(SAegisKeyLine).Text(LOCTEXT("HintsLoad", "[ENTER] LOAD     [ESC] BACK"))
		];
}

TSharedRef<SWidget> SAegisFrontEnd::BuildSettings()
{
	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(LeftPad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ScreenHead(LOCTEXT("SetKicker", "SUIT CONFIGURATION"), LOCTEXT("SetTitle", "SETTINGS"), EAegisMenuIcon::Gear)]
			+ SVerticalBox::Slot().FillHeight(1.f).Padding(0, 36, 0, 0)
			[
				SAssignNew(SettingsPanel, SAegisSettingsPanel).WorldContext(TWeakObjectPtr<UObject>(Owner.Get()))
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 52.f))
		[
			SNew(SAegisKeyLine).Text(LOCTEXT("HintsSet", "[<  >] CHANGE     [Q / E] TAB     [ESC] BACK"))
		];
}

TSharedRef<SWidget> SAegisFrontEnd::BuildCredits()
{
	// GDD §3.4: no special thanks, no "in memory of", no dedications.
	struct FLine { const TCHAR* Role; const TCHAR* Names; };
	static const FLine Lines[] = {
		{ TEXT("GAMEPLAY SYSTEMS, INTEGRATION AND LEVEL DESIGN"), TEXT("Muhammed Nebil Arslan") },
		{ TEXT("GAMEPLAY FEEL, COMBAT AND PROPS"), TEXT("Karahan Y\u00FCce") },
		{ TEXT("CHARACTER AND ENVIRONMENT ART"), TEXT("Emrecan Garip") },
		{ TEXT("USER INTERFACE, MENUS AND AUDIO"), TEXT("Kartal Yavuz") },
		{ TEXT("CHARACTERS AND ANIMATION (PLACEHOLDER)"), TEXT("Paragon: Kallari, Lt. Belica, Murdock  -  Epic Games") },
		{ TEXT("WEAPONS AND EFFECTS (PLACEHOLDER)"), TEXT("Lyra Starter Game  -  Epic Games") },
		{ TEXT("3D GENERATION"), TEXT("Tripo") },
		{ TEXT("TEXTURES"), TEXT("ambientCG  //  Poly Haven") },
		{ TEXT("ENGINE"), TEXT("Unreal Engine 5.8  -  Epic Games") },
	};

	TSharedRef<SVerticalBox> Col = SNew(SVerticalBox);
	Col->AddSlot().AutoHeight().Padding(0, 0, 0, 50)
	[
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(LOCTEXT("Aegis", "AEGIS")).Font(Heading(64.f, 520.f)).ColorAndOpacity(FLinearColor::White)]
		+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(LOCTEXT("ZeroHour", "ZERO HOUR")).Font(Heading(18.f, 1450.f)).ColorAndOpacity(IceBlue)]
	];
	for (const FLine& L : Lines)
	{
		Col->AddSlot().AutoHeight().Padding(0, 0, 0, 34)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(FText::FromString(L.Role)).Font(Heading(14.f, 220.f)).ColorAndOpacity(IceBlue)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 0)[SNew(STextBlock).Text(FText::FromString(L.Names)).Font(Heading(30.f, 80.f)).ColorAndOpacity(FLinearColor::White)]
		];
	}

	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(LeftPad, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ScreenHead(LOCTEXT("CredKicker", "PERSONNEL FILE"), LOCTEXT("CredTitle", "CREDITS"), EAegisMenuIcon::People)]
			+ SVerticalBox::Slot().FillHeight(1.f).Padding(0, 40, 0, 0)
			[
				SNew(SBox).WidthOverride(900.f).Clipping(EWidgetClipping::ClipToBounds)
				[
					SNew(SBox)
					.RenderTransform_Lambda([this]() -> TOptional<FSlateRenderTransform> { return FSlateRenderTransform(FVector2f(0.f, -CreditsScroll)); })
					[
						Col
					]
				]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 52.f))
		[
			SNew(SAegisKeyLine).Text(LOCTEXT("HintsCred", "[ESC] BACK"))
		];
}

TSharedRef<SWidget> SAegisFrontEnd::BuildQuit()
{
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	TWeakObjectPtr<APlayerController> WeakOwner = Owner;
	AddEntry(EScreen::Quit, List, LOCTEXT("QuitNo", "CANCEL"), LOCTEXT("QuitNoD", "Back to the main menu."), [this]() { Back(); })->SetLook(EAegisMenuIcon::Back);
	AddEntry(EScreen::Quit, List, LOCTEXT("QuitYes", "QUIT TO DESKTOP"), LOCTEXT("QuitYesD", "Unsaved progress since the last checkpoint is lost."),
		[this, WeakOwner]() { FadeOutThen([WeakOwner]() { if (UAegisFrontEndSubsystem* F = UAegisFrontEndSubsystem::Get(WeakOwner.Get())) { F->QuitGame(); } }); })->SetLook(EAegisMenuIcon::Power, &Warning);

	// A dark plate in the middle of the screen, so the dialog reads over the bright suit.
	return SNew(SOverlay)
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SAegisCutPanel).Cut(30.f).Fill(WithAlpha(Ink, 0.93f)).Edge(Warning).Padding(FMargin(70.f, 46.f, 90.f, 46.f))
			[
				SNew(SBox)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)
					[
						ScreenHead(LOCTEXT("QuitKicker", "DISCONNECT NEURAL LINK"), LOCTEXT("QuitTitle", "QUIT THE GAME?"), EAegisMenuIcon::Power)
					]
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 40, 0, 0)[List]
				]
			]
		];
}

// ---------------------------------------------------------------------------------------------------------------------
// Flow
// ---------------------------------------------------------------------------------------------------------------------

void SAegisFrontEnd::EndIntro()
{
	if (!Intro.IsValid()) { return; }
	const bool bSkipped = Intro->IsPlaying();
	Intro->Skip();
	Intro.Reset();
	if (Switcher.IsValid()) { Switcher->SetVisibility(EVisibility::Visible); }
	if (IntroLayer.IsValid()) { IntroLayer->SetVisibility(EVisibility::Collapsed); }
	// The visor boot of the title starts now. After a skip the picture comes out of black.
	ConstructTime = Now();
	ScreenTime = ConstructTime;
	FadeAlpha = bSkipped ? 1.f : 0.f;
	Sound(int32(ESound::Boot));
}

void SAegisFrontEnd::GoTo(int32 NewScreen, bool bForward)
{
	EndIntro();
	if (NewScreen == Screen || FadeAction) { return; }
	if (Screen == EScreen::Title)
	{
		if (UAegisFrontEndSubsystem* F = UAegisFrontEndSubsystem::Get(Ctx())) { F->MarkTitleSeen(); }
	}
	Screen = NewScreen;
	ScreenTime = Now();
	ScreenAlpha = 0.f;
	CreditsScroll = -40.f;
	Description = FText::GetEmpty();
	bPendingFocus = true;
	OnScreenChanged.ExecuteIfBound(Screen);
}

void SAegisFrontEnd::Back()
{
	switch (Screen)
	{
	case EScreen::Title: return;
	case EScreen::Main: Sound(int32(ESound::Back)); GoTo(EScreen::Quit); return;
	default: Sound(int32(ESound::Back)); GoTo(EScreen::Main, false); return;
	}
}

void SAegisFrontEnd::FocusScreen()
{
	bPendingFocus = false;
	if (Screen == EScreen::Settings && SettingsPanel.IsValid())
	{
		SettingsPanel->FocusFirst();
		return;
	}
	TArray<FEntry>& List = Entries[Screen];
	if (List.Num() == 0)
	{
		FSlateApplication::Get().SetAllUserFocus(SharedThis(this), EFocusCause::SetDirectly);
		return;
	}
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
}

void SAegisFrontEnd::FadeOutThen(TFunction<void()> Action)
{
	if (FadeAction) { return; }
	FadeAction = MoveTemp(Action);
}

void SAegisFrontEnd::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	const float Dt = FMath::Min(Delta, 0.1f);

	if (Intro.IsValid())
	{
		// The title waits behind the opening: nothing of it has started yet.
		ConstructTime = Now();
		FadeAlpha = Intro->HasStarted() ? 0.f : 1.f;
		if (Switcher.IsValid()) { Switcher->SetVisibility(EVisibility::Hidden); }
		ScreenAlpha = 0.f;
		if (!Intro->IsPlaying()) { EndIntro(); }
		if (!HasKeyboardFocus()) { FSlateApplication::Get().SetAllUserFocus(SharedThis(this), EFocusCause::SetDirectly); }
		return;
	}

	// Fade: in after construction, out before an action that leaves the menu.
	if (FadeAction)
	{
		FadeAlpha = FMath::Min(1.f, FadeAlpha + Dt / 0.6f);
		if (FadeAlpha >= 1.f)
		{
			TFunction<void()> Action = MoveTemp(FadeAction);
			FadeAction = nullptr;
			Action();
			return;
		}
	}
	else
	{
		FadeAlpha = FMath::Max(0.f, FadeAlpha - Dt / (bTitleShown ? 1.4f : 0.6f));
	}

	ScreenAlpha = FMath::Min(1.f, ScreenAlpha + Dt / 0.28f);
	const float Ease = 1.f - FMath::Pow(1.f - ScreenAlpha, 3.f);
	if (Switcher.IsValid())
	{
		Switcher->SetRenderOpacity(Ease);
		Switcher->SetRenderTransform(FSlateRenderTransform(FVector2f((1.f - Ease) * 36.f, 0.f)));
	}

	if (Screen == EScreen::Credits && Now() - ScreenTime > 1.5) { CreditsScroll += Dt * 22.f; if (CreditsScroll > 900.f) { CreditsScroll = -400.f; } }

	if (!FadeAction && Screen != EScreen::Title && !HasAnyUserFocusOrFocusedDescendants()) { bPendingFocus = true; }
	if (bPendingFocus && Screen != EScreen::Title) { FocusScreen(); }
	else if (Screen == EScreen::Title && !HasKeyboardFocus()) { FSlateApplication::Get().SetAllUserFocus(SharedThis(this), EFocusCause::SetDirectly); }
}

FReply SAegisFrontEnd::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key)
{
	if (FadeAction) { return FReply::Handled(); }
	const FKey K = Key.GetKey();
	if (Intro.IsValid())
	{
		if (Intro->HasStarted() && !Key.IsRepeat()) { EndIntro(); }
		return FReply::Handled();
	}
	if (Screen == EScreen::Title)
	{
		if (Now() - ConstructTime > 1.0) { Sound(int32(ESound::Select)); GoTo(EScreen::Main); }
		return FReply::Handled();
	}
	if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || K == EKeys::BackSpace)
	{
		Back();
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply SAegisFrontEnd::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Mouse)
{
	if (Intro.IsValid())
	{
		if (Intro->HasStarted()) { EndIntro(); }
		return FReply::Handled();
	}
	if (Screen == EScreen::Title && !FadeAction && Now() - ConstructTime > 1.0)
	{
		Sound(int32(ESound::Select));
		GoTo(EScreen::Main);
		return FReply::Handled();
	}
	if (Mouse.GetEffectingButton() == EKeys::RightMouseButton && Screen != EScreen::Title)
	{
		Back();
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

TArray<FString> SAegisFrontEnd::GetEntryLabels() const
{
	TArray<FString> Out;
	for (const FEntry& E : Entries[Screen]) { Out.Add(E.Label); }
	return Out;
}

bool SAegisFrontEnd::Activate(const FString& Label)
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
