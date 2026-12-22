// GDD §12 Menus · the main menu: visor boot + title ("press any key"), main list (continue, new game, load, settings, credits, quit),
// difficulty select (GDD §4.15), save slots, settings, credits (GDD §3.4: no dedications), quit confirm. Fades to black before a level opens.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class SAegisIntro;
class SAegisMenuButton;
class SAegisSettingsPanel;
class SWidgetSwitcher;
class SVerticalBox;
class APlayerController;

DECLARE_DELEGATE_OneParam(FOnAegisMenuScreen, int32 /*Screen*/);

class AEGISUI_API SAegisFrontEnd : public SCompoundWidget
{
public:
	enum EScreen : int32 { Title, Main, Difficulty, Load, Settings, Credits, Quit, Count };

	SLATE_BEGIN_ARGS(SAegisFrontEnd) : _SkipTitle(false), _Credits(false), _PlayIntro(false) {}
		SLATE_ARGUMENT(TWeakObjectPtr<APlayerController>, Owner)
		SLATE_ARGUMENT(bool, SkipTitle)
		/** Open on the credits (the story was just finished). */
		SLATE_ARGUMENT(bool, Credits)
		/** The opening sequence plays before the title (only together with the title). */
		SLATE_ARGUMENT(bool, PlayIntro)
		/** Tells the owner which screen is up (camera moves between the title and the menu shots). */
		SLATE_EVENT(FOnAegisMenuScreen, OnScreenChanged)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Mouse) override;

	// ---------- Tests / automation ----------
	int32 GetScreen() const { return Screen; }
	void GoTo(int32 NewScreen, bool bForward = true);
	void Back();
	/** Labels of the entries of the current screen (tests). */
	TArray<FString> GetEntryLabels() const;
	/** Runs the entry with this label on the current screen (tests); false when missing or disabled. */
	bool Activate(const FString& Label);
	bool IsFading() const { return bool(FadeAction); }
	/** The opening sequence while it plays, else null. */
	TSharedPtr<SAegisIntro> GetIntro() const { return Intro; }
	void EndIntro();

private:
	struct FEntry
	{
		TSharedPtr<SAegisMenuButton> Button;
		FString Label;
		TFunction<bool()> Enabled;
		TFunction<void()> Action;
	};

	TSharedRef<SWidget> BuildTitle();
	TSharedRef<SWidget> BuildMain();
	TSharedRef<SWidget> BuildDifficulty();
	TSharedRef<SWidget> BuildLoad();
	TSharedRef<SWidget> BuildSettings();
	TSharedRef<SWidget> BuildCredits();
	TSharedRef<SWidget> BuildQuit();
	TSharedRef<SWidget> ScreenHeader(const FText& Kicker, const FText& Title);
	TSharedRef<SWidget> Footer();

	TSharedRef<SAegisMenuButton> AddEntry(int32 InScreen, TSharedRef<SVerticalBox> Box, const FText& Label, const FText& Desc,
		TFunction<void()> Action, TFunction<bool()> Enabled = nullptr, TAttribute<FText> Right = FText::GetEmpty(), float FontSize = 30.f);
	void FocusScreen();
	void FadeOutThen(TFunction<void()> Action);
	void Sound(int32 Which) const;
	UObject* Ctx() const;

	FText SlotTitle(int32 Slot) const;
	FText SlotDetail(int32 Slot) const;
	FText DifficultyDetail(int32 Index) const;

	TWeakObjectPtr<APlayerController> Owner;
	FOnAegisMenuScreen OnScreenChanged;
	int32 Screen = Title;
	int32 FocusedDifficulty = 1;
	TSharedPtr<SWidgetSwitcher> Switcher;
	TSharedPtr<SAegisIntro> Intro;
	TSharedPtr<SWidget> IntroLayer;
	TSharedPtr<SAegisSettingsPanel> SettingsPanel;
	TArray<TArray<FEntry>> Entries;
	TArray<int32> LastFocus;
	FText Description;
	bool bPendingFocus = true;

	// Animation state.
	double ConstructTime = 0.0;
	double ScreenTime = 0.0;
	float ScreenAlpha = 1.f;
	float FadeAlpha = 1.f;          // black cover: starts black, fades in
	float CreditsScroll = 0.f;
	TFunction<void()> FadeAction;
	bool bTitleShown = false;
};
