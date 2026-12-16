// GDD §12 Menus / §13 Accessibility · settings panel shared by the main menu and the pause menu.
// Tabs: VIDEO (engine GameUserSettings), AUDIO (UAegisUserOptions volumes), GAMEPLAY (FOV, mouse), ACCESSIBILITY (UAegisAccessibilitySettings).
// Every change is applied and saved at once. Q / E or LB / RB switch tabs.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class SAegisOptionRow;
class SScrollBox;
class SVerticalBox;
class SWidgetSwitcher;

class AEGISUI_API SAegisSettingsPanel : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisSettingsPanel) {}
		/** World context for sounds and the world-bound options (game speed). */
		SLATE_ARGUMENT(TWeakObjectPtr<UObject>, WorldContext)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key) override;

	/** Puts the keyboard / gamepad focus on the first row of the current tab. */
	void FocusFirst();
	void SetTab(int32 Tab);
	int32 GetTab() const { return CurrentTab; }
	int32 GetRowCount(int32 Tab) const;

private:
	enum ETab : int32 { TabVideo, TabAudio, TabGameplay, TabAccessibility, TabCount };

	TSharedRef<SWidget> BuildTab(int32 Tab);
	TSharedRef<SWidget> TabHeader(int32 Tab, const FText& Name);
	void AddRow(int32 Tab, TSharedRef<SVerticalBox> Box, const FText& Label, const FText& Desc, int32 Min, int32 Max, int32 Step, bool bBar,
		TFunction<int32()> Get, TFunction<void(int32)> Set, TFunction<FText(int32)> Fmt, TAttribute<bool> Enabled = true);
	void AddHeader(TSharedRef<SVerticalBox> Box, const FText& Name);
	void OnRowFocused(TWeakPtr<SAegisOptionRow> Row);
	void ApplyVideo();

	TWeakObjectPtr<UObject> WorldContext;
	int32 CurrentTab = 0;
	TSharedPtr<SWidgetSwitcher> Switcher;
	TArray<TSharedPtr<SScrollBox>> Scrolls;
	TArray<TArray<TSharedPtr<SAegisOptionRow>>> Rows;
	FText CurrentDescription;
	TArray<FIntPoint> Resolutions;
};
