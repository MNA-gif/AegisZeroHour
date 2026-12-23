// GDD §19.6 Controls · card, key caps and the key hint (see header).

#include "Menu/SAegisControls.h"

#include "AegisPlayerCharacter.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "GameFramework/PlayerController.h"
#include "Menu/AegisMenuWidgets.h"
#include "Menu/AegisUIStyle.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "AegisControls"

using namespace AegisUI;

namespace
{
	const FSlateBrush* CapBrush(bool bGlow)
	{
		static const FSlateRoundedBoxBrush Plain(FLinearColor(0.012f, 0.016f, 0.022f, 0.95f), 5.f, FLinearColor(0.36f, 0.42f, 0.48f, 0.9f), 1.5f);
		static const FSlateRoundedBoxBrush Glow(FLinearColor(0.02f, 0.10f, 0.16f, 0.95f), 6.f, IceBlue, 2.f);
		return bGlow ? &Glow : &Plain;
	}

	const FSlateBrush* PanelBrush()
	{
		static const FSlateRoundedBoxBrush B(WithAlpha(Ink, 0.72f), 4.f, WithAlpha(IceBlueDim, 0.55f), 1.f);
		return &B;
	}

	struct FInfo { EAegisControl Control; FText Name; int32 Need; bool bPlus; };

	const TArray<FInfo>& Infos()
	{
		static const TArray<FInfo> List = {
			{ EAegisControl::Move, LOCTEXT("Move", "MOVE"), 1, false },
			{ EAegisControl::Jump, LOCTEXT("Jump", "JUMP  (TWICE: DOUBLE JUMP)"), 2, false },
			{ EAegisControl::Dash, LOCTEXT("Dash", "DASH"), 1, false },
			{ EAegisControl::Slide, LOCTEXT("Slide", "SLIDE  (IN THE AIR: SLAM)"), 1, false },
			{ EAegisControl::Fire, LOCTEXT("Fire", "FIRE"), 1, false },
			{ EAegisControl::AltFire, LOCTEXT("Alt", "AIM"), 1, false },
			{ EAegisControl::Special, LOCTEXT("Special", "WEAPON SPECIAL"), 1, false },
			{ EAegisControl::Reload, LOCTEXT("Reload", "RELOAD"), 1, false },
			{ EAegisControl::Weapons, LOCTEXT("Weapons", "WEAPONS"), 1, false },
			{ EAegisControl::Execute, LOCTEXT("Execute", "MELEE / GLORY KILL / SILENT KILL"), 1, false },
			{ EAegisControl::Interact, LOCTEXT("Interact", "USE  (HOLD)"), 1, false },
			{ EAegisControl::Suppressor, LOCTEXT("Sup", "SUPPRESSOR"), 1, false },
			{ EAegisControl::Inspect, LOCTEXT("Inspect", "INSPECT WEAPON"), 1, false },
		};
		return List;
	}
}

void SAegisKeyCap::Construct(const FArguments& InArgs)
{
	const float H = InArgs._Size * 1.75f;
	TAttribute<bool> Down = InArgs._Down;
	const bool bGlow = InArgs._Glow;
	ChildSlot
	[
		SNew(SBox).MinDesiredWidth(H).HeightOverride(H)
		[
			SNew(SBorder)
			.BorderImage_Lambda([Down, bGlow]() { return CapBrush(bGlow || Down.Get(false)); })
			.HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(FMargin(InArgs._Size * 0.5f, 0.f))
			[
				SNew(STextBlock).Text(FText::FromString(InArgs._Label)).Font(Heading(InArgs._Size, 40.f)).ColorAndOpacity(bGlow ? IceBlue : AegisUI::Text)
			]
		]
	];
}

void SAegisControlsCard::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	bLive = InArgs._Live;
	Alpha = bLive ? 0.f : 1.f;
	SetVisibility(EVisibility::HitTestInvisible);
	const AAegisPlayerCharacter* Player = Owner.IsValid() ? Cast<AAegisPlayerCharacter>(Owner->GetPawn()) : nullptr;
	const float F = bLive ? 13.f : 16.f;
	const float Width = bLive ? 430.f : 620.f;

	auto Caps = [this, Player, F](EAegisControl Control, bool bGlow, int32 RowIndex)
	{
		TSharedRef<SHorizontalBox> Box = SNew(SHorizontalBox);
		const TArray<FKey> Keys = Player ? Player->GetControlKeys(Control) : TArray<FKey>();
		// Five number keys read as one range.
		if (Control == EAegisControl::Weapons && Keys.Num() > 2)
		{
			const FString Range = AAegisPlayerCharacter::GetKeyLabel(Keys[0]) + TEXT(" - ") + AAegisPlayerCharacter::GetKeyLabel(Keys.Last());
			Box->AddSlot().AutoWidth()[SNew(SAegisKeyCap).Label(Range).Size(F)];
		}
		else
		{
			for (const FKey& Key : Keys)
			{
				Box->AddSlot().AutoWidth().Padding(4.f, 0.f, 0.f, 0.f)
				[
					SNew(SAegisKeyCap).Label(AAegisPlayerCharacter::GetKeyLabel(Key)).Size(bGlow ? F * 1.7f : F).Glow(bGlow)
					.Down_Lambda([this, Key]() { return bLive && Owner.IsValid() && Owner->IsInputKeyDown(Key); })
				];
			}
		}
		return Box;
	};

	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	for (const FInfo& Info : Infos())
	{
		FRow Row;
		Row.Name = Info.Name.ToString();
		Row.Keys = Player ? Player->GetControlKeys(Info.Control) : TArray<FKey>();
		Row.Need = Info.Need;
		const int32 Index = Rows.Add(Row);
		List->AddSlot().AutoHeight().Padding(0.f, 0.f, 0.f, bLive ? 5.f : 9.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
			[
				SNew(STextBlock).Text(Info.Name).Font(Heading(F, 60.f))
				.ColorAndOpacity_Lambda([this, Index]()
				{
					const bool bDone = bLive && Rows.IsValidIndex(Index) && Rows[Index].DoneAt >= 0.0;
					return FSlateColor(bDone ? IceBlue : AegisUI::Text);
				})
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Caps(Info.Control, false, Index)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(8.f, 0.f, 0.f, 0.f)
			[
				SNew(SBox).WidthOverride(bLive ? 7.f : 0.f).HeightOverride(F * 1.5f)
				[
					SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox"))
					.BorderBackgroundColor_Lambda([this, Index]()
					{
						const bool bDone = Rows.IsValidIndex(Index) && Rows[Index].DoneAt >= 0.0;
						return FSlateColor(bDone ? IceBlue : WithAlpha(Gunmetal, 0.35f));
					})
				]
			]
		];
	}

	FRow Chrono;
	Chrono.Name = TEXT("CHRONO-REFLEX");
	Chrono.Keys = Player ? Player->GetControlKeys(EAegisControl::Chrono) : TArray<FKey>();
	Rows.Add(Chrono);

	TSharedRef<SWidget> ChronoBox = SNew(SBorder)
		.BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox"))
		.BorderBackgroundColor_Lambda([this]()
		{
			const float Pulse = bLive ? 0.5f + 0.5f * FMath::Sin(Shown * 3.2f) : 0.4f;
			return FSlateColor(WithAlpha(IceBlueDim, 0.16f + 0.12f * Pulse));
		})
		.Padding(FMargin(14.f, 11.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Caps(EAegisControl::Chrono, true, Rows.Num() - 1)]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center).Padding(16.f, 0.f, 0.f, 0.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(LOCTEXT("Chrono", "CHRONO-REFLEX")).Font(Heading(F * 1.45f, 120.f)).ColorAndOpacity(IceBlue)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 2.f, 0.f, 0.f)
				[
					SNew(STextBlock).AutoWrapText(true).Font(Body(F * 0.92f)).ColorAndOpacity(AegisUI::Text)
					.Text(LOCTEXT("ChronoD", "The world slows down, you do not. Kills, slide kicks and glory kills refill the arc under the crosshair. Press again to stop."))
				]
			]
		];

	TSharedRef<SVerticalBox> Content = SNew(SVerticalBox);
	if (bLive)
	{
		Content->AddSlot().AutoHeight()[SNew(STextBlock).Text(LOCTEXT("Kicker", "VALKYRIE  //  MOTOR CONTROL CALIBRATION")).Font(Mono(11.f)).ColorAndOpacity(IceBlue)];
		Content->AddSlot().AutoHeight().Padding(0.f, 6.f, 0.f, 12.f)[SNew(SAegisRule).Width(Width - 44.f).Color(IceBlueDim)];
	}
	Content->AddSlot().AutoHeight()[List];
	Content->AddSlot().AutoHeight().Padding(0.f, bLive ? 7.f : 12.f, 0.f, 0.f)[ChronoBox];
	if (bLive)
	{
		Content->AddSlot().AutoHeight().Padding(0.f, 10.f, 0.f, 0.f).HAlign(HAlign_Right)
		[
			SNew(STextBlock).Text(LOCTEXT("HideIt", "[H] HIDE / SHOW")).Font(Mono(11.f)).ColorAndOpacity(TextDim)
		];
	}

	ChildSlot
	[
		SNew(SBox).WidthOverride(Width)
		[
			SNew(SBorder).BorderImage(PanelBrush()).Padding(FMargin(22.f, 18.f))[Content]
		]
	];
	SetRenderOpacity(Alpha);
}

void SAegisControlsCard::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	if (!bLive)
	{
		return;
	}
	const APlayerController* PC = Owner.Get();
	const float Dt = FMath::Clamp(Delta, 0.f, 0.1f);
	if (!PC || PC->IsPaused())
	{
		return;
	}
	Shown += Dt;
	bool bAll = true;
	for (FRow& Row : Rows)
	{
		if (Row.DoneAt < 0.0)
		{
			for (const FKey& Key : Row.Keys)
			{
				if (PC->WasInputKeyJustPressed(Key) && ++Row.Count >= Row.Need)
				{
					Row.DoneAt = Time;
					PlaySound(PC, ESound::Change);
					break;
				}
			}
		}
		bAll &= Row.DoneAt >= 0.0;
	}
	AllDoneTime = bAll ? AllDoneTime + Dt : 0.f;
	// Leaves when everything was tried, or after 45 s at the latest.
	bLeaving |= AllDoneTime > 1.5f || Shown > 45.f;
	Alpha = FMath::Clamp(Alpha + (bLeaving ? -Dt / 0.35f : Dt / 0.5f), 0.f, 1.f);
	const float Ease = 1.f - FMath::Pow(1.f - Alpha, 3.f);
	SetRenderOpacity(Ease);
	SetRenderTransform(FSlateRenderTransform(FVector2f((1.f - Ease) * 90.f, 0.f)));
}

int32 SAegisControlsCard::GetDone() const
{
	int32 N = 0;
	for (const FRow& Row : Rows) { N += Row.DoneAt >= 0.0 ? 1 : 0; }
	return N;
}

TArray<FString> SAegisControlsCard::GetRows() const
{
	TArray<FString> Out;
	for (const FRow& Row : Rows)
	{
		TArray<FString> Keys;
		for (const FKey& Key : Row.Keys) { Keys.Add(AAegisPlayerCharacter::GetKeyLabel(Key)); }
		Out.Add(Row.Name + TEXT(" = ") + FString::Join(Keys, TEXT(" ")));
	}
	return Out;
}

void SAegisKeyHint::Construct(const FArguments& InArgs)
{
	Left = InArgs._Seconds;
	Text = FString::Printf(TEXT("[%s] %s"), *InArgs._Key, *InArgs._Title.ToString());
	SetVisibility(EVisibility::HitTestInvisible);
	ChildSlot
	[
		SNew(SBorder).BorderImage(PanelBrush()).Padding(FMargin(18.f, 12.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SAegisKeyCap).Label(InArgs._Key).Size(24.f).Glow(true)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(16.f, 0.f, 4.f, 0.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(InArgs._Title).Font(Heading(21.f, 140.f)).ColorAndOpacity(IceBlue)]
				+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(InArgs._Line).Font(Body(13.f)).ColorAndOpacity(AegisUI::Text)]
			]
		]
	];
	SetRenderOpacity(0.f);
}

void SAegisKeyHint::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	const float Dt = FMath::Clamp(Delta, 0.f, 0.1f);
	Age += Dt;
	Left -= Dt;
	SetRenderOpacity(FMath::Min(FMath::Clamp(Age / 0.18f, 0.f, 1.f), FMath::Clamp(Left / 0.25f, 0.f, 1.f)));
	const float Pop = 1.f + 0.10f * FMath::Exp(-Age * 9.f) + 0.015f * FMath::Sin(Age * 7.f);
	SetRenderTransformPivot(FVector2D(0.5, 0.5));
	SetRenderTransform(FSlateRenderTransform(FScale2D(Pop)));
}

#undef LOCTEXT_NAMESPACE
