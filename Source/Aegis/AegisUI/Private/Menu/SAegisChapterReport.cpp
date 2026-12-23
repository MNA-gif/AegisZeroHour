// GDD §4.14 Style and chapter report · end-of-chapter report screen (see header).

#include "Menu/SAegisChapterReport.h"

#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Menu/AegisMenuWidgets.h"
#include "Menu/AegisUIStyle.h"
#include "Engine/Texture2D.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBackgroundBlur.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "AegisReport"

using namespace AegisUI;

namespace
{
	FText FormatClock(float Seconds)
	{
		const int32 S = FMath::Max(0, FMath::FloorToInt(Seconds));
		return FText::FromString(FString::Printf(TEXT("%02d:%02d:%02d"), S / 3600, (S / 60) % 60, S % 60));
	}

	FLinearColor GradeColor(const FString& Grade)
	{
		if (Grade == TEXT("V")) { return FLinearColor::FromSRGBColor(FColor(0xFF, 0xD2, 0x6B)); }   // gold
		if (Grade == TEXT("S")) { return IceBlue; }
		if (Grade == TEXT("A")) { return FLinearColor::White; }
		return AegisUI::Text;
	}
}

void SAegisChapterReport::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	Report = InArgs._Report;
	Chapter = InArgs._Chapter;
	OnContinue = InArgs._OnContinue;
	RevealEnd = RowStart + RowStep * NumRows + CountTime + 0.6f;

	const FText ChapterKicker = Chapter.Number > 0
		? FText::Format(LOCTEXT("Kicker", "OPERATION REPORT  //  CHAPTER {0}"), FText::AsNumber(Chapter.Number))
		: LOCTEXT("KickerNone", "OPERATION REPORT");
	const FText ChapterTitle = Chapter.Title.IsEmpty() ? LOCTEXT("Untitled", "OPERATION") : Chapter.Title;

	const FAegisChapterReport R = Report;
	TSharedRef<SVerticalBox> Rows = SNew(SVerticalBox);
	auto Int = [](int32 V) { return [V](float T) { return FText::AsNumber(FMath::RoundToInt(V * T)); }; };
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(0, EAegisMenuIcon::Clock, LOCTEXT("RTime", "MISSION TIME"), [R](float T) { return FormatClock(R.TimeSeconds * T); })];
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(1, EAegisMenuIcon::Kill, LOCTEXT("RKills", "HOSTILES DOWN"), Int(R.Kills))];
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(2, EAegisMenuIcon::Ghost, LOCTEXT("RStealth", "SILENT TAKEDOWNS"), Int(R.StealthKills))];
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(3, EAegisMenuIcon::Skull, LOCTEXT("RGlory", "EXECUTIONS"), Int(R.GloryKills))];
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(4, EAegisMenuIcon::Alarm, LOCTEXT("RAlarms", "ALARMS RAISED"), Int(R.Alarms))];
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(5, EAegisMenuIcon::Chest, LOCTEXT("RStash", "STASHES FOUND"), Int(R.Stashes))];
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(6, EAegisMenuIcon::Intel, LOCTEXT("RIntel", "INTEL RECOVERED"), Int(R.Intel))];
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(7, EAegisMenuIcon::Star, LOCTEXT("RBest", "BEST STYLE"), [R](float) { return FText::FromString(UAegisStyleSubsystem::RankName(R.BestRank)); })];
	Rows->AddSlot().AutoHeight().Padding(0, 0, 0, 7)[StatRow(8, EAegisMenuIcon::Star, LOCTEXT("RAvg", "AVERAGE STYLE"), [R](float) { return FText::FromString(UAegisStyleSubsystem::RankName(R.AverageRank)); })];

	// The picture of the chapter behind everything.
	if (Chapter.Number > 0)
	{
		const FString Name = FString::Printf(TEXT("T_Loading_Ch%d"), Chapter.Number);
		if (UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Aegis/UI/Loading/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			T->SetForceMipLevelsToBeResident(30.f);
			Picture.Reset(T);
			PictureBrush.SetResourceObject(T);
			PictureBrush.ImageSize = FVector2D(T->GetImportedSize());
			PictureBrush.DrawAs = ESlateBrushDrawType::Image;
		}
	}

	const FString GradeLetter = R.Grade.IsEmpty() ? FString(TEXT("D")) : R.Grade;
	const FLinearColor GColor = GradeColor(GradeLetter);

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SBackgroundBlur).BlurStrength(8.f).Padding(0.f)
			[
				SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox")).BorderBackgroundColor(WithAlpha(Ink, 0.78f))
			]
		]
		+ SOverlay::Slot()
		[
			SNew(SScaleBox).Stretch(EStretch::ScaleToFill).Clipping(EWidgetClipping::ClipToBounds)
			.Visibility(Picture.IsValid() ? EVisibility::HitTestInvisible : EVisibility::Collapsed)
			[
				SNew(SImage).Image(&PictureBrush)
				.RenderTransformPivot(FVector2D(0.5f, 0.5f))
				.RenderTransform_Lambda([this]() -> TOptional<FSlateRenderTransform> { return FSlateRenderTransform(FScale2f(1.10f - 0.08f * FMath::Exp(-Clock * 0.12f))); })
				.ColorAndOpacity_Lambda([this]() { const float V = FMath::Clamp(Clock / 1.2f, 0.f, 1.f) * (0.72f - 0.42f * FMath::Clamp((Clock - (RevealEnd - 0.6f)) / 0.7f, 0.f, 1.f)); return FSlateColor(FLinearColor(V, V, V, 1.f)); })
			]
		]
		+ SOverlay::Slot()[SNew(SAegisBackdrop).Darkness(0.2f).LeftShade(true)]
		// Left: header + stats.
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(FMargin(110.f, 86.f, 0.f, 70.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				ScreenHead(ChapterKicker, ChapterTitle, EAegisMenuIcon::Intel, 64.f)
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 8, 0, 0)
			[
				SNew(STextBlock).Text(LOCTEXT("Complete", "CHAPTER COMPLETE")).Font(Heading(19.f, 380.f))
				.ColorAndOpacity_Lambda([this]() { return FSlateColor(WithAlpha(AegisUI::Text, FMath::Clamp(Clock / 0.5f, 0.f, 1.f))); })
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 22, 0, 0)[Rows]
			+ SVerticalBox::Slot().FillHeight(1.f)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SAssignNew(ContinueButton, SAegisMenuButton)
				.Text(InArgs._bHasNextChapter ? LOCTEXT("Continue", "CONTINUE") : LOCTEXT("ToMenu", "RETURN TO MAIN MENU"))
				.Description(LOCTEXT("ContinueD", "Proceed to the next operation."))
				.FontSize(30.f)
				.Width(460.f)
				.Enabled_Lambda([this]() { return IsRevealDone() && !bLeaving; })
				.OnClicked_Lambda([this]() { Advance(); })
			]
		]
		// Right: grade + medals.
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0.f, 0.f, 140.f, 40.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(STextBlock).Text(LOCTEXT("Grade", "GRADE")).Font(Heading(20.f, 700.f))
				.ColorAndOpacity_Lambda([this]() { return FSlateColor(WithAlpha(FLinearColor::White, bStamped ? 1.f : 0.f)); })
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 0)
			[
				SAssignNew(GradeWidget, SBox).WidthOverride(400.f).HeightOverride(400.f)
				.RenderTransformPivot(FVector2D(0.5f, 0.5f))
				[
					SNew(SOverlay)
					+ SOverlay::Slot()
					[
						// The marks run up to the grade: D = 1 of 6, V = all of them.
						SNew(SAegisGradeRing).Size(400.f).Color(GColor)
						.Part_Lambda([this, GradeLetter]()
						{
							const int32 Place = FString(TEXT("DCBASV")).Find(GradeLetter) + 1;
							const float T = FMath::Clamp((Clock - (RowStart + RowStep * NumRows + CountTime + 0.15f)) / 0.8f, 0.f, 1.f);
							return Place / 6.f * (1.f - FMath::Pow(1.f - T, 3.f));
						})
					]
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
					[
						SNew(STextBlock).Text(FText::FromString(GradeLetter)).Font(Heading(190.f))
						.ColorAndOpacity(GColor)
						.ShadowOffset(FVector2D(0, 5)).ShadowColorAndOpacity(WithAlpha(GColor, 0.25f))
					]
				]
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 22)
			[
				SNew(STextBlock)
				.Text(GradeLetter == TEXT("V") ? LOCTEXT("GradeV", "VALKYRIE") : FText::GetEmpty())
				.Font(Heading(22.f, 900.f)).ColorAndOpacity(GColor)
				.Visibility_Lambda([this]() { return bStamped ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 18, 0)[Medal(EAegisMenuIcon::Ghost, LOCTEXT("Ghost", "GHOST"), LOCTEXT("GhostR", "NO ALARM RAISED"), R.bGhostMedal)]
				+ SHorizontalBox::Slot().AutoWidth()[Medal(EAegisMenuIcon::Star, LOCTEXT("Storm", "STORM"), LOCTEXT("StormR", "AVERAGE STYLE S"), R.bStormMedal)]
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 70.f, 40.f))
		[
			SNew(SAegisKeyLine).Text(LOCTEXT("Hints", "[ENTER] CONTINUE"))
		]
		+ SOverlay::Slot()
		[
			SNew(SBorder).Visibility(EVisibility::HitTestInvisible)
			.BorderImage(FCoreStyle::Get().GetBrush("GenericWhiteBox"))
			.BorderBackgroundColor_Lambda([this]() { return FSlateColor(FLinearColor(0.f, 0.f, 0.f, BlackAlpha)); })
		]
	];
	ContinueButton->SetLook(EAegisMenuIcon::Play);
	if (GradeWidget.IsValid()) { GradeWidget->SetRenderOpacity(0.f); }
}

float SAegisChapterReport::RowAlpha(int32 Index) const
{
	return FMath::Clamp((Clock - (RowStart + Index * RowStep)) / 0.2f, 0.f, 1.f);
}

float SAegisChapterReport::RowCount(int32 Index) const
{
	const float T = FMath::Clamp((Clock - (RowStart + Index * RowStep)) / CountTime, 0.f, 1.f);
	return 1.f - FMath::Pow(1.f - T, 3.f);
}

TSharedRef<SWidget> SAegisChapterReport::StatRow(int32 Index, EAegisMenuIcon Icon, const FText& Label, TFunction<FText(float)> Value)
{
	return SNew(SAegisInfoRow).Icon(Icon).Label(Label).Width(620.f).FontSize(17.f)
		.Value_Lambda([this, Index, Value]() { return Value(RowCount(Index)); })
		.ValueColor(Index >= 7 ? IceBlue : FLinearColor::White)
		.Show_Lambda([this, Index]() { return RowAlpha(Index); });
}

TSharedRef<SWidget> SAegisChapterReport::Medal(EAegisMenuIcon Icon, const FText& Name, const FText& Rule, bool bEarned)
{
	const FLinearColor Gold = FLinearColor::FromSRGBColor(FColor(0xFF, 0xD2, 0x6B)), C = bEarned ? Gold : TextDim;
	return SNew(SAegisCutPanel).Bar(false).Padding(FMargin(16.f, 12.f, 20.f, 12.f)).Edge(bEarned ? Gold : Gunmetal).Fill(WithAlpha(Ink, 0.9f))
		.Visibility_Lambda([this]() { return bStamped ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 16, 0)[SNew(SAegisIcon).Icon(Icon).Hexagon(true).Size(66.f).Color(C)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				SNew(SBox).WidthOverride(190.f)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(Name).Font(Heading(24.f, 300.f)).ColorAndOpacity(C)]
					+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Text(Rule).Font(Heading(13.f, 100.f)).ColorAndOpacity(bEarned ? AegisUI::Text : TextDim)]
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 0)
					[
						SNew(STextBlock).Text(bEarned ? LOCTEXT("Earned", "EARNED") : LOCTEXT("NotEarned", "NOT EARNED")).Font(Heading(13.f, 200.f))
						.ColorAndOpacity(bEarned ? Gold : TextDim)
					]
				]
			]
		];
}

void SAegisChapterReport::Sound(int32 Which) const { PlaySound(Owner.Get(), ESound(Which)); }

void SAegisChapterReport::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	const float Dt = FMath::Clamp(Delta, 0.f, 0.1f);
	if (bLeaving)
	{
		BlackAlpha = FMath::Min(1.f, BlackAlpha + Dt / 0.7f);
		if (BlackAlpha >= 1.f)
		{
			bLeaving = false;
			FSimpleDelegate Cb = OnContinue;
			OnContinue.Unbind();
			Cb.ExecuteIfBound();
		}
		return;
	}
	BlackAlpha = FMath::Max(0.f, BlackAlpha - Dt / 0.8f);
	Clock += Dt;

	// One tick per stat line as it appears.
	const int32 Row = FMath::FloorToInt((Clock - RowStart) / RowStep);
	if (Row >= 0 && Row < NumRows && Row != LastTicked) { LastTicked = Row; Sound(int32(ESound::Hover)); }

	// The grade stamps in last: big and transparent, then hard onto the page.
	const float StampAt = RowStart + RowStep * NumRows + CountTime;
	if (GradeWidget.IsValid())
	{
		const float T = FMath::Clamp((Clock - StampAt) / 0.22f, 0.f, 1.f);
		const float Ease = T * T;
		GradeWidget->SetRenderOpacity(T);
		GradeWidget->SetRenderTransform(FSlateRenderTransform(FScale2f(2.2f - 1.2f * Ease)));
	}
	if (!bStamped && Clock >= StampAt + 0.22f)
	{
		bStamped = true;
		Sound(int32(ESound::Start));
	}
	if (!bLeaving && !HasAnyUserFocusOrFocusedDescendants())
	{
		bButtonFocused = false;
		if (!IsRevealDone()) { FSlateApplication::Get().SetAllUserFocus(SharedThis(this), EFocusCause::SetDirectly); }
	}
	if (IsRevealDone() && ContinueButton.IsValid() && !bButtonFocused)
	{
		bButtonFocused = true;
		FSlateApplication::Get().SetAllUserFocus(ContinueButton->GetFocusTarget(), EFocusCause::Navigation);
	}
}

void SAegisChapterReport::Advance()
{
	if (bLeaving) { return; }
	if (!IsRevealDone())
	{
		Clock = RevealEnd;
		LastTicked = NumRows;
		return;
	}
	Sound(int32(ESound::Select));
	bLeaving = true;
}

FReply SAegisChapterReport::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key)
{
	const FKey K = Key.GetKey();
	if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom || K == EKeys::Escape)
	{
		Advance();
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply SAegisChapterReport::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Mouse)
{
	if (!IsRevealDone()) { Advance(); return FReply::Handled(); }
	return FReply::Unhandled();
}

#undef LOCTEXT_NAMESPACE
