// GDD §12 Menus / §4.15 Save · the in-game pause menu: resume, restart from checkpoint, save to a slot, difficulty
// (GDD §4.15: Novice <-> Operator may be changed during play), settings, quit to the main menu / desktop (with a confirm).
// The game is paused behind it (blurred), the right side shows the mission status of the chapter (GDD §4.14 report so far).

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class SAegisMenuButton;
class SAegisSettingsPanel;
class SWidgetSwitcher;
class SVerticalBox;
class APlayerController;

class AEGISUI_API SAegisPauseMenu : public SCompoundWidget
{
public:
	enum EScreen : int32 { Main, Save, Settings, Controls, ConfirmMenu, ConfirmDesktop, Count };

	SLATE_BEGIN_ARGS(SAegisPauseMenu) {}
		SLATE_ARGUMENT(TWeakObjectPtr<APlayerController>, Owner)
		/** Called once the close animation has finished (the owner removes the widget and unpauses). */
		SLATE_EVENT(FSimpleDelegate, OnClosed)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Mouse) override;

	/** Plays the close animation, then OnClosed. */
	void RequestClose();
	bool IsClosing() const { return bClosing; }

	// ---------- Tests / automation ----------
	int32 GetScreen() const { return Screen; }
	void GoTo(int32 NewScreen);
	void Back();
	TArray<FString> GetEntryLabels() const;
	bool Activate(const FString& Label);

private:
	struct FEntry
	{
		TSharedPtr<SAegisMenuButton> Button;
		FString Label;
		TFunction<bool()> Enabled;
		TFunction<void()> Action;
	};

	TSharedRef<SWidget> BuildMain();
	TSharedRef<SWidget> BuildSave();
	TSharedRef<SWidget> BuildSettings();
	TSharedRef<SWidget> BuildControls();
	TSharedRef<SWidget> BuildConfirm(int32 InScreen, const FText& Kicker, const FText& Title, const FText& YesLabel, const FText& YesDesc, TFunction<void()> Yes);
	TSharedRef<SWidget> BuildStatus();
	TSharedRef<SAegisMenuButton> AddEntry(int32 InScreen, TSharedRef<SVerticalBox> Box, const FText& Label, const FText& Desc,
		TFunction<void()> Action, TFunction<bool()> Enabled = nullptr, TAttribute<FText> Right = FText::GetEmpty());
	void FocusScreen();
	void LeaveThen(TFunction<void()> Action);
	UObject* Ctx() const;
	class AAegisPlayerCharacter* Player() const;
	FText SlotRight(int32 Slot) const;
	FText StatusLine(int32 Line) const;

	TWeakObjectPtr<APlayerController> Owner;
	FSimpleDelegate OnClosed;
	int32 Screen = Main;
	TSharedPtr<SWidgetSwitcher> Switcher;
	TSharedPtr<SAegisSettingsPanel> SettingsPanel;
	TSharedPtr<SWidget> FadeLayers[4];
	TArray<TArray<FEntry>> Entries;
	TArray<int32> LastFocus;
	FText Description;
	FText Toast;
	double ToastTime = -100.0;
	bool bPendingFocus = true;

	double OpenTime = 0.0;
	float OpenAlpha = 0.f;       // 0..1 menu in
	float ScreenAlpha = 1.f;
	float BlackAlpha = 0.f;      // fade to black before leaving the level
	bool bClosing = false;
	TFunction<void()> LeaveAction;
};
