// GDD §4.14 Style and chapter report · the end-of-chapter report screen: time, kills / stealth kills / executions, alarms,
// stashes and intel found, best and average style, the letter grade (D C B A S V) and the two medals
// ("Ghost": no alarm, "Storm": average style S). Lines count up one after another, the grade stamps in last.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "Combat/AegisStyleSubsystem.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Menu/AegisMenuParts.h"
#include "Styling/SlateBrush.h"
#include "UObject/StrongObjectPtr.h"

class SAegisMenuButton;
class APlayerController;

class AEGISUI_API SAegisChapterReport : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisChapterReport) : _bHasNextChapter(true) {}
		SLATE_ARGUMENT(TWeakObjectPtr<APlayerController>, Owner)
		SLATE_ARGUMENT(FAegisChapterReport, Report)
		SLATE_ARGUMENT(FAegisChapterInfo, Chapter)
		SLATE_ARGUMENT(bool, bHasNextChapter)
		/** CONTINUE pressed (after the fade to black). */
		SLATE_EVENT(FSimpleDelegate, OnContinue)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Mouse) override;

	/** Jumps to the end of the reveal (first press), then continues (second press). Tests call it twice. */
	void Advance();
	bool IsRevealDone() const { return Clock >= RevealEnd; }

private:
	TSharedRef<SWidget> StatRow(int32 Index, EAegisMenuIcon Icon, const FText& Label, TFunction<FText(float)> Value);
	TSharedRef<SWidget> Medal(EAegisMenuIcon Icon, const FText& Name, const FText& Rule, bool bEarned);
	float RowAlpha(int32 Index) const;
	float RowCount(int32 Index) const;
	void Sound(int32 Which) const;

	TWeakObjectPtr<APlayerController> Owner;
	FAegisChapterReport Report;
	FAegisChapterInfo Chapter;
	FSimpleDelegate OnContinue;
	TSharedPtr<SAegisMenuButton> ContinueButton;
	TSharedPtr<SWidget> GradeWidget;
	/** Loading picture of the chapter, dark behind the numbers. */
	TStrongObjectPtr<class UTexture2D> Picture;
	FSlateBrush PictureBrush;

	float Clock = 0.f;
	float RevealEnd = 0.f;
	int32 LastTicked = -1;
	bool bStamped = false;
	bool bButtonFocused = false;
	bool bLeaving = false;
	float BlackAlpha = 1.f;
	static constexpr int32 NumRows = 9;
	static constexpr float RowStart = 0.9f;
	static constexpr float RowStep = 0.22f;
	static constexpr float CountTime = 0.45f;
};
