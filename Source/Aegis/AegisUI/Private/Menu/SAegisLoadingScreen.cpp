// GDD §12 Menus · loading screen (see header).

#include "Menu/SAegisLoadingScreen.h"

#include "Menu/AegisMenuWidgets.h"
#include "Menu/AegisUIStyle.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "AegisLoading"

using namespace AegisUI;

const TArray<FText>& SAegisLoadingScreen::Tips()
{
	static const TArray<FText> List = {
		LOCTEXT("Tip0", "Momentum is life. Dash and slide between covers - standing still gets you killed."),
		LOCTEXT("Tip1", "A heavy landing from high up becomes a Hydraulic Slam. The higher the drop, the wider the shock wave."),
		LOCTEXT("Tip2", "Staggered enemies glow orange. Press [F] in reach for a Glory Kill - it drops health."),
		LOCTEXT("Tip3", "Chrono-Reflex [Q] slows the world, not you. It refills on its own between fights."),
		LOCTEXT("Tip4", "Low on ammo? Enemies drop what you need most. Keep killing to keep fighting."),
		LOCTEXT("Tip5", "Every zone can be crossed unseen or with brute force. Both paths are rewarded."),
		LOCTEXT("Tip6", "Workbenches spend Nano-Alloy on weapon mods. Each upgrade is felt in the recoil and the sound."),
		LOCTEXT("Tip7", "Support units heal and shield the others. Kill the cyan ones first."),
		LOCTEXT("Tip8", "Glass Cannons warn with a red laser before they fire. Break the line of sight or close the distance."),
	};
	return List;
}

void SAegisLoadingScreen::Construct(const FArguments& InArgs)
{
	const FAegisChapterInfo& C = InArgs._Chapter;
	TipIndex = FMath::RandRange(0, Tips().Num() - 1);
	const bool bChapter = C.Number > 0 && !InArgs._IsMenu;

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SAegisBackdrop).Darkness(1.f).LeftShade(false)
		]
		// Chapter card (bottom left).
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(FMargin(110.f, 0.f, 0.f, 150.f))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(STextBlock)
				.Visibility(bChapter ? EVisibility::Visible : EVisibility::Collapsed)
				.Text(FText::Format(LOCTEXT("ChapterN", "CHAPTER {0}"), FText::AsNumber(C.Number)))
				.Font(Heading(22.f, 900.f))
				.ColorAndOpacity(IceBlue)
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 6)
			[
				SNew(STextBlock)
				.Text(bChapter ? C.Title : (InArgs._IsMenu ? LOCTEXT("Menu", "AEGIS: ZERO HOUR") : LOCTEXT("Loading", "DEPLOYING")))
				.Font(Heading(64.f, 220.f))
				.ColorAndOpacity(FLinearColor::White)
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SAegisRule).Width(520.f).Color(IceBlue)
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 0)
			[
				SNew(STextBlock)
				.Visibility(bChapter ? EVisibility::Visible : EVisibility::Collapsed)
				.Text(C.Location)
				.Font(Mono(15.f))
				.ColorAndOpacity(TextDim)
			]
		]
		// Tip (bottom centre) and spinner (bottom right).
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(FMargin(110.f, 0.f, 0.f, 64.f))
		[
			SNew(SBox).WidthOverride(700.f)   // a long tip breaks into two lines instead of running into the status text on a small window
			[
				SNew(STextBlock)
				.Text(Tips()[TipIndex])
				.Font(Body(16.f))
				.AutoWrapText(true)
				.ColorAndOpacity(TextDim)
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(FMargin(0.f, 0.f, 90.f, 60.f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 16, 0)
			[
				SNew(STextBlock).Text(LOCTEXT("Link", "ESTABLISHING NEURAL LINK")).Font(Mono(14.f)).ColorAndOpacity(IceBlue)
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				SNew(SAegisSpinner).Size(40.f)
			]
		]
	];
}

#undef LOCTEXT_NAMESPACE
