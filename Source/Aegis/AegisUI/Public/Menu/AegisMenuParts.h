// GDD §21.12 One look for every screen · the shared parts of the menus, drawn in Slate: cut-corner plates with a light line,
// line icons, info rows, key caps instead of "[ENTER] SELECT", the ring around a grade and the header of a screen.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"

/** Line icons of the menus (drawn, no textures). */
enum class EAegisMenuIcon : uint8
{
	None, Play, Restart, Save, Load, Skull, Keys, Gear, Exit, Power, People, Back, Clock, Kill, Blade, Ghost, Alarm, Chest, Intel, Star, Shield, Heart,
	Screen, Speaker, Pad, Eye, Info, Warning, Link, Lock
};

/** Drawing helpers that the menu widgets share. Alpha of the widget style is applied by the caller. */
namespace AegisMenuDraw
{
	/** Called every frame a part is on the screen; Born = when it came on (start of its entrance). */
	void NoteShown(double T, double& Last, double& Born);
	/** A plate whose top left and bottom right corners are cut; the colour runs from From (left) to To (right). */
	void Plate(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Pos, FVector2f Size, float Cut, const FLinearColor& From, const FLinearColor& To);
	/** Its outline; Part 0..1 draws only the first piece of it (entrance). */
	void Outline(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Pos, FVector2f Size, float Cut, const FLinearColor& C, float Thickness, float Part = 1.f);
	/** An icon in a circle of radius R around Mid. */
	void Icon(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Mid, float R, EAegisMenuIcon Which, const FLinearColor& C);
}

/** Cut-corner plate with content: dark glass, thin edge, a bar of light on the left. Draws its edge when it appears. */
class AEGISUI_API SAegisCutPanel : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisCutPanel);
		SLATE_DEFAULT_SLOT(FArguments, Content)
		SLATE_ARGUMENT(FMargin, Padding)
		SLATE_ARGUMENT(float, Cut)
		SLATE_ARGUMENT(bool, Bar)
		SLATE_ATTRIBUTE(FLinearColor, Fill)
		SLATE_ATTRIBUTE(FLinearColor, Edge)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	TAttribute<FLinearColor> Fill, Edge;
	float Cut = 14.f;
	bool bBar = true;
	mutable double Born = 0.0;
	mutable double LastPaint = 0.0;
};

/** One icon. */
class AEGISUI_API SAegisIcon : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisIcon) : _Icon(EAegisMenuIcon::None), _Size(24.f), _Color(FLinearColor::White), _Hexagon(false) {}
		SLATE_ARGUMENT(EAegisMenuIcon, Icon)
		SLATE_ARGUMENT(float, Size)
		SLATE_ATTRIBUTE(FLinearColor, Color)
		/** With a hexagon around it (medals). */
		SLATE_ARGUMENT(bool, Hexagon)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs) { Which = InArgs._Icon; Size = InArgs._Size; Color = InArgs._Color; bHexagon = InArgs._Hexagon; SetCanTick(false); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Size, Size); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	EAegisMenuIcon Which = EAegisMenuIcon::None;
	float Size = 24.f;
	TAttribute<FLinearColor> Color;
	bool bHexagon = false;
};

/** One fact: plate with icon, name and value; an optional bar shows how much of the maximum it is. Show 0..1 slides it in. */
class AEGISUI_API SAegisInfoRow : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisInfoRow);
		SLATE_ARGUMENT(EAegisMenuIcon, Icon)
		SLATE_ARGUMENT(FText, Label)
		SLATE_ATTRIBUTE(FText, Value)
		SLATE_ATTRIBUTE(FLinearColor, ValueColor)
		SLATE_ATTRIBUTE(float, Show)
		/** 0..1, below 0 = no bar. */
		SLATE_ATTRIBUTE(float, Bar)
		SLATE_ARGUMENT(float, Width)
		SLATE_ARGUMENT(float, FontSize)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	EAegisMenuIcon Which = EAegisMenuIcon::None;
	TAttribute<FLinearColor> ValueColor;
	TAttribute<float> Show;
	TAttribute<float> Bar;
	float BarNow = 0.f;
};

/** "[ENTER] SELECT     [ESC] BACK" as key caps with their names. */
class AEGISUI_API SAegisKeyLine : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisKeyLine) : _Size(13.f) {}
		SLATE_ATTRIBUTE(FText, Text)
		SLATE_ARGUMENT(float, Size)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;

private:
	void Rebuild();
	TAttribute<FText> Text;
	FString Built;
	float Size = 13.f;
};

/** Ring around a grade: a hexagon, 48 marks that fill up and a slow outer arc. */
class AEGISUI_API SAegisGradeRing : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisGradeRing) : _Size(340.f), _Color(FLinearColor::White), _Part(1.f) {}
		SLATE_ARGUMENT(float, Size)
		SLATE_ATTRIBUTE(FLinearColor, Color)
		SLATE_ATTRIBUTE(float, Part)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs) { Size = InArgs._Size; Color = InArgs._Color; Part = InArgs._Part; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Size, Size); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;

private:
	float Size = 340.f;
	TAttribute<FLinearColor> Color;
	TAttribute<float> Part;
};

namespace AegisUI
{
	/** Head of a screen: a chip with the kicker, the title, a rule. */
	TSharedRef<SWidget> ScreenHead(const FText& Kicker, const FText& TitleText, EAegisMenuIcon Icon, float TitleSize = 56.f);
}
