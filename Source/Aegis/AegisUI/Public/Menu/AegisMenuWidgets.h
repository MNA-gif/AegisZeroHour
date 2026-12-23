// GDD §12 Menus · building blocks of the front end, drawn in Slate in the Valkyrie visor style (GDD §12 "diegetic":
// thin frame brackets, scan lines, ice blue accents). Mouse, keyboard and gamepad all work (focus follows the mouse).

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"
#include "Menu/AegisMenuParts.h"

class SButton;
class STextBlock;

/** Full screen backdrop: dark gradients for readability over the 3D scene, scan lines, a slow scan band, visor corner brackets. */
class AEGISUI_API SAegisBackdrop : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisBackdrop) : _Darkness(0.f), _LeftShade(true) {}
		/** 0 = only edges are shaded (3D scene visible), 1 = solid dark (pause / loading). */
		SLATE_ATTRIBUTE(float, Darkness)
		SLATE_ARGUMENT(bool, LeftShade)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(64, 64); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	TAttribute<float> Darkness;
	bool bLeftShade = true;
};

/** Aegis Bio-Dynamics logo (ART_DIRECTION §2: shield + orbit ring), drawn with lines; a dot travels the orbit. */
class AEGISUI_API SAegisLogo : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisLogo) : _Size(120.f), _Color(FLinearColor::White), _Animate(true) {}
		SLATE_ARGUMENT(float, Size)
		SLATE_ATTRIBUTE(FLinearColor, Color)
		SLATE_ARGUMENT(bool, Animate)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Size, Size); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	float Size = 120.f;
	TAttribute<FLinearColor> Color;
	bool bAnimate = true;
};

/** A thin horizontal rule with a bright end tick (section separators). */
class AEGISUI_API SAegisRule : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisRule) : _Width(320.f), _Color(FLinearColor::White) {}
		SLATE_ARGUMENT(float, Width)
		SLATE_ARGUMENT(FLinearColor, Color)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs) { Width = InArgs._Width; Color = InArgs._Color; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Width, 6.f); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	float Width = 320.f;
	FLinearColor Color;
};

/** Spinning segmented ring (loading, saving). */
class AEGISUI_API SAegisSpinner : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisSpinner) : _Size(36.f) {}
		SLATE_ARGUMENT(float, Size)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs) { Size = InArgs._Size; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Size, Size); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	float Size = 36.f;
};

/** Menu entry: cut-corner plate with an icon cell and a large label; the selected one lights up, a light runs along its edge. Entries slide in one after another. */
class AEGISUI_API SAegisMenuButton : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisMenuButton) : _FontSize(30.f), _Enabled(true), _Width(420.f) {}
		SLATE_ATTRIBUTE(FText, Text)
		SLATE_ATTRIBUTE(FText, RightText)
		/** Shown in the menu's description line while this entry has focus. */
		SLATE_ARGUMENT(FText, Description)
		SLATE_ARGUMENT(float, FontSize)
		SLATE_ATTRIBUTE(bool, Enabled)
		SLATE_ARGUMENT(float, Width)
		SLATE_EVENT(FSimpleDelegate, OnClicked)
		SLATE_EVENT(FSimpleDelegate, OnFocused)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;
	virtual bool SupportsKeyboardFocus() const override { return false; }

	/** The focusable part (give it user focus to select the entry). */
	TSharedPtr<SWidget> GetFocusTarget() const;
	bool IsActive() const;
	const FText& GetDescription() const { return Description; }
	/** A second focus callback (screens use it for their detail panels). */
	void SetOnFocusedEx(FSimpleDelegate In) { OnFocusedEx = In; }
	/** Icon cell, place in the list (entrance order) and colour of the highlight. */
	void SetLook(EAegisMenuIcon InIcon, const FLinearColor* InAccent = nullptr) { Icon = InIcon; if (InAccent) { AccentColor = *InAccent; } }
	void SetOrder(int32 In) { Order = In; }

private:
	FReply HandleClicked();
	TSharedPtr<SButton> Button;
	TAttribute<FText> Text;
	TAttribute<bool> Enabled;
	FText Description;
	FSimpleDelegate OnClicked;
	FSimpleDelegate OnFocused;
	FSimpleDelegate OnFocusedEx;
	float Highlight = 0.f;
	bool bWasActive = false;
	EAegisMenuIcon Icon = EAegisMenuIcon::None;
	FLinearColor AccentColor = FLinearColor(0.f, 0.f, 0.f, 0.f);
	int32 Order = 0;
	double Born = 0.0;
	double LastTick = 0.0;
	double FocusTime = 0.0;
};

/** Settings row: label on the left, "<  value  >" on the right, optional bar for ranges. Left / right (keys, d-pad, stick, clicks) change it. */
class AEGISUI_API SAegisOptionRow : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisOptionRow) : _Min(0), _Max(1), _Step(1), _ShowBar(false), _Width(900.f) {}
		SLATE_ARGUMENT(FText, Label)
		SLATE_ARGUMENT(FText, Description)
		SLATE_ARGUMENT(int32, Min)
		SLATE_ARGUMENT(int32, Max)
		SLATE_ARGUMENT(int32, Step)
		SLATE_ARGUMENT(bool, ShowBar)
		SLATE_ARGUMENT(float, Width)
		SLATE_ARGUMENT(TFunction<int32()>, Getter)
		SLATE_ARGUMENT(TFunction<void(int32)>, Setter)
		SLATE_ARGUMENT(TFunction<FText(int32)>, Formatter)
		SLATE_ATTRIBUTE(bool, Enabled)
		SLATE_EVENT(FSimpleDelegate, OnFocused)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key) override;
	virtual FReply OnAnalogValueChanged(const FGeometry& Geo, const FAnalogInputEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Mouse) override;
	virtual void OnMouseEnter(const FGeometry& Geo, const FPointerEvent& Mouse) override;
	virtual FReply OnFocusReceived(const FGeometry& Geo, const FFocusEvent& Event) override;
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

	const FText& GetDescription() const { return Description; }
	void SetOnFocused(FSimpleDelegate In) { OnFocused = In; }
	/** Moves the value by Dir steps (wraps for lists, clamps for ranges). */
	void Change(int32 Dir);

private:
	FText ValueText() const;
	FText Label;
	FText Description;
	int32 Min = 0, Max = 1, Step = 1;
	bool bShowBar = false;
	float Width = 900.f;
	TFunction<int32()> Getter;
	TFunction<void(int32)> Setter;
	TFunction<FText(int32)> Formatter;
	TAttribute<bool> Enabled;
	FSimpleDelegate OnFocused;
	float Highlight = 0.f;
	double LastStickChange = 0.0;
};
