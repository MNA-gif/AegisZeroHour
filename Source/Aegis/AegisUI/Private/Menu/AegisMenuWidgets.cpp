// GDD §12 Menus · front end building blocks (see AegisMenuWidgets.h).

#include "Menu/AegisMenuWidgets.h"

#include "Brushes/SlateColorBrush.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Menu/AegisUIStyle.h"
#include "Rendering/DrawElements.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"

using namespace AegisUI;

namespace
{
	const FSlateBrush* WhiteBrush()
	{
		static const FSlateColorBrush Brush(FLinearColor::White);
		return &Brush;
	}

	void Box(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Pos, FVector2f Size, const FLinearColor& C)
	{
		if (C.A <= 0.001f || Size.X <= 0.f || Size.Y <= 0.f) { return; }
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), WhiteBrush(), ESlateDrawEffect::None, C);
	}

	void Gradient(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Pos, FVector2f Size, const FLinearColor& From, const FLinearColor& To, EOrientation Orient)
	{
		TArray<FSlateGradientStop> Stops;
		Stops.Add(FSlateGradientStop(FVector2D(0, 0), From));
		Stops.Add(FSlateGradientStop(Orient == Orient_Vertical ? FVector2D(Size.X, 0) : FVector2D(0, Size.Y), To));
		// Orient_Vertical = the gradient runs left -> right (vertical bands), Orient_Horizontal = top -> bottom.
		FSlateDrawElement::MakeGradient(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), Stops, Orient);
	}

	void Lines(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const TArray<FVector2f>& Points, const FLinearColor& C, float Thickness)
	{
		FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), Points, ESlateDrawEffect::None, C, true, Thickness);
	}

	FVector2f MeasureText(const FString& Str, const FSlateFontInfo& Font)
	{
		const TSharedRef<FSlateFontMeasure> M = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		return FVector2f(M->Measure(Str, Font));
	}

	void DrawStr(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Pos, const FString& S, const FSlateFontInfo& Font, const FLinearColor& C)
	{
		const FVector2f Size = MeasureText(S, Font);
		FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), S, Font, ESlateDrawEffect::None, C);
	}
}

// =====================================================================================================================
// SAegisBackdrop
// =====================================================================================================================

void SAegisBackdrop::Construct(const FArguments& InArgs)
{
	Darkness = InArgs._Darkness;
	bLeftShade = InArgs._LeftShade;
	SetCanTick(false);
}

int32 SAegisBackdrop::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const float Dark = FMath::Clamp(Darkness.Get(), 0.f, 1.f);
	const double T = Now();

	// Base: a full dark layer (pause / loading), then edge shading that keeps text readable over the 3D scene.
	Box(Out, Layer, Geo, FVector2f(0, 0), S, WithAlpha(Ink, 0.82f * Dark));
	if (bLeftShade)
	{
		Gradient(Out, Layer, Geo, FVector2f(0, 0), FVector2f(S.X * 0.62f, S.Y), WithAlpha(Ink, 0.92f), WithAlpha(Ink, 0.f), Orient_Vertical);
	}
	Gradient(Out, Layer, Geo, FVector2f(0, S.Y * 0.62f), FVector2f(S.X, S.Y * 0.38f), WithAlpha(Ink, 0.f), WithAlpha(Ink, 0.85f), Orient_Horizontal);
	Gradient(Out, Layer, Geo, FVector2f(0, 0), FVector2f(S.X, S.Y * 0.16f), WithAlpha(Ink, 0.7f), WithAlpha(Ink, 0.f), Orient_Horizontal);

	// Visor scan lines and a slow bright band moving down (GDD §12: everything is inside the Valkyrie visor).
	++Layer;
	const FLinearColor Scan = WithAlpha(IceBlue, 0.028f);
	for (float Y = 0.f; Y < S.Y; Y += 3.f) { Box(Out, Layer, Geo, FVector2f(0, Y), FVector2f(S.X, 1.f), Scan); }
	const float Band = float(FMath::Fmod(T * 0.07, 1.25) - 0.125) * S.Y;
	Gradient(Out, Layer, Geo, FVector2f(0, Band - 80.f), FVector2f(S.X, 80.f), WithAlpha(IceBlue, 0.f), WithAlpha(IceBlue, 0.035f), Orient_Horizontal);
	Gradient(Out, Layer, Geo, FVector2f(0, Band), FVector2f(S.X, 30.f), WithAlpha(IceBlue, 0.035f), WithAlpha(IceBlue, 0.f), Orient_Horizontal);

	// Corner brackets of the visor frame.
	const float M = 28.f, L = 64.f, Th = 2.f;
	const FLinearColor Br = WithAlpha(IceBlue, 0.55f);
	auto Corner = [&](float X, float Y, float DX, float DY)
	{
		Lines(Out, Layer, Geo, { FVector2f(X + DX * L, Y), FVector2f(X, Y), FVector2f(X, Y + DY * L) }, Br, Th);
	};
	Corner(M, M, 1, 1);
	Corner(S.X - M, M, -1, 1);
	Corner(M, S.Y - M, 1, -1);
	Corner(S.X - M, S.Y - M, -1, -1);

	// Tiny tick marks on the top and bottom edges (rangefinder feel).
	const FLinearColor Tick = WithAlpha(IceBlue, 0.25f);
	for (int32 i = 0; i <= 40; ++i)
	{
		const float X = S.X * 0.3f + (S.X * 0.4f) * (i / 40.f);
		const float H = (i % 5 == 0) ? 10.f : 5.f;
		Box(Out, Layer, Geo, FVector2f(X, M - 6.f), FVector2f(1.f, H), Tick);
	}
	return Layer;
}

// =====================================================================================================================
// SAegisLogo
// =====================================================================================================================

void SAegisLogo::Construct(const FArguments& InArgs)
{
	Size = InArgs._Size;
	Color = InArgs._Color;
	bAnimate = InArgs._Animate;
}

int32 SAegisLogo::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const float K = FMath::Min(S.X, S.Y);
	const FVector2f O = (S - FVector2f(K, K)) * 0.5f;
	auto P = [&](float X, float Y) { return O + FVector2f(X * K, Y * K); };
	const FLinearColor C = Color.Get();
	const float Th = FMath::Max(1.5f, K * 0.022f);

	// Orbit ring (tilted ellipse) behind the shield.
	const float Tilt = FMath::DegreesToRadians(-18.f);
	TArray<FVector2f> Ring;
	for (int32 i = 0; i <= 72; ++i)
	{
		const float A = 2.f * PI * i / 72.f;
		const FVector2f E(FMath::Cos(A) * 0.49f, FMath::Sin(A) * 0.15f);
		const FVector2f R(E.X * FMath::Cos(Tilt) - E.Y * FMath::Sin(Tilt), E.X * FMath::Sin(Tilt) + E.Y * FMath::Cos(Tilt));
		Ring.Add(P(0.5f + R.X, 0.52f + R.Y));
	}
	Lines(Out, Layer, Geo, Ring, WithAlpha(C, C.A * 0.55f), Th * 0.7f);

	// Shield: faceted, angular (Aegis shape language).
	++Layer;
	const TArray<FVector2f> Shield = { P(0.5f, 0.06f), P(0.78f, 0.16f), P(0.78f, 0.50f), P(0.5f, 0.93f), P(0.22f, 0.50f), P(0.22f, 0.16f), P(0.5f, 0.06f) };
	// Dark fill so the ring passes "behind" it.
	for (float Y = 0.08f; Y < 0.92f; Y += 0.012f)
	{
		const float Half = Y < 0.16f ? 0.28f * (Y - 0.06f) / 0.10f : (Y < 0.5f ? 0.28f : 0.28f * (0.93f - Y) / 0.43f);
		Box(Out, Layer, Geo, P(0.5f - Half, Y), FVector2f(2.f * Half * K, 0.014f * K), WithAlpha(Ink, 0.85f * C.A));
	}
	++Layer;
	Lines(Out, Layer, Geo, Shield, C, Th);
	// Inner facet lines and the "A" chevron.
	Lines(Out, Layer, Geo, { P(0.5f, 0.06f), P(0.5f, 0.24f) }, WithAlpha(C, C.A * 0.6f), Th * 0.6f);
	Lines(Out, Layer, Geo, { P(0.34f, 0.70f), P(0.5f, 0.30f), P(0.66f, 0.70f) }, C, Th * 1.3f);
	Lines(Out, Layer, Geo, { P(0.41f, 0.56f), P(0.59f, 0.56f) }, C, Th);

	// Front half of the orbit over the shield + the travelling dot.
	TArray<FVector2f> Front;
	for (int32 i = 0; i <= 36; ++i) { Front.Add(Ring[i]); }
	Lines(Out, Layer, Geo, Front, WithAlpha(C, C.A * 0.8f), Th * 0.8f);
	if (bAnimate)
	{
		const int32 Idx = int32(FMath::Fmod(Now() * 18.0, 72.0));
		const FVector2f D = Ring[Idx];
		const float Dot = Th * 2.4f;
		Box(Out, Layer + 1, Geo, D - FVector2f(Dot, Dot) * 0.5f, FVector2f(Dot, Dot), WithAlpha(FLinearColor::White, C.A));
	}
	return Layer + 1;
}

// =====================================================================================================================
// SAegisRule / SAegisSpinner
// =====================================================================================================================

int32 SAegisRule::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	Gradient(Out, Layer, Geo, FVector2f(0, S.Y * 0.5f - 0.5f), FVector2f(S.X, 1.6f), WithAlpha(Color, 0.9f), WithAlpha(Color, 0.f), Orient_Vertical);
	Box(Out, Layer, Geo, FVector2f(0, S.Y * 0.5f - 2.f), FVector2f(18.f, 4.f), Color);
	return Layer;
}

int32 SAegisSpinner::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const FVector2f C = S * 0.5f;
	const float R = FMath::Min(S.X, S.Y) * 0.45f;
	const float Base = float(Now() * 4.0);
	for (int32 Seg = 0; Seg < 8; ++Seg)
	{
		const float A0 = Base + Seg * (2.f * PI / 8.f);
		const float A1 = A0 + 0.45f;
		const float Alpha = 0.15f + 0.85f * (Seg / 7.f);
		TArray<FVector2f> Arc;
		for (int32 i = 0; i <= 4; ++i)
		{
			const float A = FMath::Lerp(A0, A1, i / 4.f);
			Arc.Add(C + FVector2f(FMath::Cos(A), FMath::Sin(A)) * R);
		}
		Lines(Out, Layer, Geo, Arc, WithAlpha(IceBlue, Alpha), 3.f);
	}
	return Layer;
}

// =====================================================================================================================
// SAegisMenuButton
// =====================================================================================================================

/** The entry shows its focus itself: no engine focus rectangle. */
class SPlainButton : public SButton
{
public:
	virtual const FSlateBrush* GetFocusBrush() const override { return nullptr; }
};

void SAegisMenuButton::Construct(const FArguments& InArgs)
{
	Text = InArgs._Text;
	Enabled = InArgs._Enabled;
	Description = InArgs._Description;
	OnClicked = InArgs._OnClicked;
	OnFocused = InArgs._OnFocused;

	static FButtonStyle Invisible = []
	{
		FButtonStyle S;
		const FSlateNoResource None;
		S.SetNormal(None).SetHovered(None).SetPressed(None).SetDisabled(None);
		S.SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0));
		return S;
	}();

	const float Size = InArgs._FontSize;
	TAttribute<FText> Right = InArgs._RightText;

	ChildSlot
	[
		SNew(SBox)
		.WidthOverride(InArgs._Width)
		.HeightOverride(Size * 1.68f)
		[
			SAssignNew(Button, SPlainButton)
			.ButtonStyle(&Invisible)
			.IsFocusable(true)
			.OnClicked(this, &SAegisMenuButton::HandleClicked)
			.ContentPadding(FMargin(Size * 1.68f + 16.f, 0.f, 20.f, 0.f))
			.VAlign(VAlign_Center)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
				[
					SNew(STextBlock)
					.Text(Text)
					.Font(Heading(Size * 0.86f, 110.f))
					.RenderTransform_Lambda([this]() -> TOptional<FSlateRenderTransform> { return FSlateRenderTransform(FVector2f(8.f * Highlight, 0.f)); })
					.ColorAndOpacity_Lambda([this]()
					{
						if (!Enabled.Get(true)) { return FSlateColor(TextOff); }
						return FSlateColor(FMath::Lerp(FMath::Lerp(TextDim, AegisUI::Text, 0.45f), FLinearColor::White, Highlight));
					})
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SNew(STextBlock)
					.Text(Right)
					.Font(Heading(Size * 0.52f, 160.f))
					.ColorAndOpacity_Lambda([this]() { return FSlateColor(Enabled.Get(true) ? WithAlpha(IceBlue, 0.75f + 0.25f * Highlight) : TextDim); })
				]
			]
		]
	];
}

TSharedPtr<SWidget> SAegisMenuButton::GetFocusTarget() const { return Button; }

bool SAegisMenuButton::IsActive() const
{
	return Button.IsValid() && (Button->HasKeyboardFocus() || Button->HasUserFocus(0).IsSet());
}

FReply SAegisMenuButton::HandleClicked()
{
	if (Enabled.Get(true)) { OnClicked.ExecuteIfBound(); }
	return FReply::Handled();
}

void SAegisMenuButton::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	// Mouse hover moves the focus, so keyboard, gamepad and mouse always agree on the selected entry.
	if (Button->IsHovered() && !IsActive() && FSlateApplication::Get().GetPressedMouseButtons().Num() == 0)
	{
		const FVector2f Delta2 = FVector2f(FSlateApplication::Get().GetCursorPos() - FSlateApplication::Get().GetLastCursorPos());
		if (!Delta2.IsNearlyZero())
		{
			FSlateApplication::Get().SetAllUserFocus(Button, EFocusCause::Mouse);
		}
	}
	const bool bActive = IsActive();
	if (bActive && !bWasActive)
	{
		OnFocused.ExecuteIfBound();
		OnFocusedEx.ExecuteIfBound();
	}
	if (bActive && !bWasActive) { FocusTime = Now(); }
	bWasActive = bActive;
	Highlight = FMath::FInterpTo(Highlight, bActive ? 1.f : 0.f, Delta, 14.f);

	// Comes in from the left whenever its screen opens, one entry after the other.
	const double T = Now();
	AegisMenuDraw::NoteShown(T, LastTick, Born);
	const float In = FMath::Clamp(float(T - Born - 0.045 * Order) / 0.28f, 0.f, 1.f), Ease = 1.f - FMath::Pow(1.f - In, 3.f);
	SetRenderOpacity(Ease);
	SetRenderTransform(FSlateRenderTransform(FVector2f(-46.f * (1.f - Ease), 0.f)));
}

int32 SAegisMenuButton::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const float A = Style.GetColorAndOpacityTint().A, H = Highlight, Cut = S.Y * 0.26f;
	const bool bOn = Enabled.Get(true);
	const FLinearColor Accent = bOn ? (AccentColor.A > 0.f ? AccentColor : IceBlue) : TextOff;
	auto Mix = [A](const FLinearColor& X, float XA, const FLinearColor& Y, float YA, float T) { FLinearColor C = FMath::Lerp(X, Y, T); C.A = FMath::Lerp(XA, YA, T) * A; return C; };

	// Plate, icon cell, edge.
	AegisMenuDraw::Plate(Out, Layer, Geo, FVector2f(0.f, 0.f), S, Cut, Mix(Ink, bOn ? 0.62f : 0.38f, Accent, 0.42f, H), Mix(Ink, bOn ? 0.42f : 0.25f, Ink, 0.55f, H));
	AegisMenuDraw::Plate(Out, Layer + 1, Geo, FVector2f(0.f, 0.f), FVector2f(S.Y, S.Y), Cut, Mix(Gunmetal, bOn ? 0.42f : 0.18f, Accent, 0.95f, H), Mix(Gunmetal, bOn ? 0.16f : 0.08f, Accent, 0.6f, H));
	AegisMenuDraw::Outline(Out, Layer + 1, Geo, FVector2f(0.5f, 0.5f), S - FVector2f(1.f, 1.f), Cut, Mix(Gunmetal, bOn ? 0.6f : 0.3f, Accent, 1.f, H), 1.f + 0.6f * H);
	AegisMenuDraw::Icon(Out, Layer + 2, Geo, FVector2f(S.Y, S.Y) * 0.5f, S.Y * 0.25f, Icon, Mix(bOn ? FMath::Lerp(TextDim, IceBlue, 0.5f) : TextOff, 1.f, Ink, 1.f, bOn ? H : 0.f));
	if (H > 0.01f)
	{
		// A light runs once along the lower edge when the entry is selected, then again every few seconds.
		const float T = float(FMath::Fmod(Now() - FocusTime, 3.2)) / 0.7f;
		if (T < 1.f)
		{
			const float X = FMath::Lerp(S.Y, S.X - Cut, T), W = FMath::Min(110.f, X - S.Y);
			Gradient(Out, Layer + 2, Geo, FVector2f(X - W, S.Y - 2.f), FVector2f(W, 2.f), WithAlpha(FLinearColor::White, 0.f), WithAlpha(FLinearColor::White, 0.9f * H * A), Orient_Vertical);
		}
		// Chevrons at the right end.
		for (int32 i = 0; i < 2 && bOn; ++i)
		{
			const float X = S.X + 8.f + 9.f * i + 3.f * FMath::Sin(float(Now()) * 5.f), CY = S.Y * 0.5f;
			Lines(Out, Layer + 2, Geo, { FVector2f(X, CY - 6.f), FVector2f(X + 6.f, CY), FVector2f(X, CY + 6.f) }, WithAlpha(Accent, H * A * (i ? 0.45f : 0.9f)), 2.f);
		}
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 3, Style, bParentEnabled);
}

// =====================================================================================================================
// SAegisOptionRow
// =====================================================================================================================

void SAegisOptionRow::Construct(const FArguments& InArgs)
{
	Label = InArgs._Label;
	Description = InArgs._Description;
	Min = InArgs._Min;
	Max = FMath::Max(InArgs._Max, InArgs._Min);
	Step = FMath::Max(1, InArgs._Step);
	bShowBar = InArgs._ShowBar;
	Width = InArgs._Width;
	Getter = InArgs._Getter;
	Setter = InArgs._Setter;
	Formatter = InArgs._Formatter;
	Enabled = InArgs._Enabled;
	OnFocused = InArgs._OnFocused;

	ChildSlot
	[
		SNew(SBox).WidthOverride(Width).HeightOverride(50.f)
	];
}

FText SAegisOptionRow::ValueText() const
{
	const int32 V = Getter ? Getter() : Min;
	return Formatter ? Formatter(V) : FText::AsNumber(V);
}

void SAegisOptionRow::Change(int32 Dir)
{
	if (!Getter || !Setter || !Enabled.Get(true) || Dir == 0) { return; }
	const int32 V = Getter();
	int32 N = V + Dir * Step;
	if (bShowBar) { N = FMath::Clamp(N, Min, Max); }
	else if (N > Max) { N = Min; }
	else if (N < Min) { N = Max; }
	if (N != V)
	{
		Setter(N);
		if (GEngine && GEngine->GameViewport) { PlaySound(GEngine->GameViewport->GetWorld(), ESound::Change); }
	}
}

FReply SAegisOptionRow::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key)
{
	const FKey K = Key.GetKey();
	if (K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left) { Change(-1); return FReply::Handled(); }
	if (K == EKeys::Right || K == EKeys::D || K == EKeys::Gamepad_DPad_Right || K == EKeys::Enter || K == EKeys::Gamepad_FaceButton_Bottom) { Change(+1); return FReply::Handled(); }
	return SCompoundWidget::OnKeyDown(Geo, Key);
}

FReply SAegisOptionRow::OnAnalogValueChanged(const FGeometry& Geo, const FAnalogInputEvent& Event)
{
	if (Event.GetKey() == EKeys::Gamepad_LeftX && FMath::Abs(Event.GetAnalogValue()) > 0.6f && Now() - LastStickChange > 0.18)
	{
		LastStickChange = Now();
		Change(Event.GetAnalogValue() > 0.f ? 1 : -1);
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply SAegisOptionRow::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Mouse)
{
	if (Mouse.GetEffectingButton() != EKeys::LeftMouseButton) { return FReply::Unhandled(); }
	const FVector2f Local = FVector2f(Geo.AbsoluteToLocal(Mouse.GetScreenSpacePosition()));
	const float ValueX = Width * 0.55f;
	const float Mid = ValueX + (Width - ValueX) * 0.5f;
	if (bShowBar && Local.X > ValueX + 40.f && Local.X < Width - 40.f && Getter && Setter && Enabled.Get(true))
	{
		// Click on the bar sets the value directly.
		const float A = FMath::Clamp((Local.X - (ValueX + 40.f)) / (Width - ValueX - 80.f), 0.f, 1.f);
		const int32 Steps = FMath::RoundToInt(A * float(Max - Min) / float(Step));
		Setter(FMath::Clamp(Min + Steps * Step, Min, Max));
		if (GEngine && GEngine->GameViewport) { PlaySound(GEngine->GameViewport->GetWorld(), ESound::Change); }
	}
	else
	{
		Change(Local.X < Mid ? -1 : 1);
	}
	return FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::Mouse);
}

void SAegisOptionRow::OnMouseEnter(const FGeometry& Geo, const FPointerEvent& Mouse)
{
	SCompoundWidget::OnMouseEnter(Geo, Mouse);
	FSlateApplication::Get().SetAllUserFocus(SharedThis(this), EFocusCause::Mouse);
}

FReply SAegisOptionRow::OnFocusReceived(const FGeometry& Geo, const FFocusEvent& Event)
{
	OnFocused.ExecuteIfBound();
	return FReply::Handled();
}

void SAegisOptionRow::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	Highlight = FMath::FInterpTo(Highlight, HasKeyboardFocus() ? 1.f : 0.f, Delta, 14.f);
}

int32 SAegisOptionRow::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const bool bOn = Enabled.Get(true);
	const FLinearColor Accent = bOn ? IceBlue : TextOff;

	// Row background + focus highlight.
	const float Cut = 13.f;
	AegisMenuDraw::Plate(Out, Layer, Geo, FVector2f(0, 0), S, Cut, WithAlpha(FMath::Lerp(Graphite, Accent, 0.55f * Highlight), 0.5f), WithAlpha(Ink, 0.55f));
	AegisMenuDraw::Plate(Out, Layer + 1, Geo, FVector2f(S.X * 0.55f, 4.f), FVector2f(S.X * 0.45f - 4.f, S.Y - 8.f), Cut * 0.8f, WithAlpha(Ink, 0.55f), WithAlpha(Ink, 0.35f));
	AegisMenuDraw::Outline(Out, Layer + 1, Geo, FVector2f(0.5f, 0.5f), S - FVector2f(1.f, 1.f), Cut, FMath::Lerp(WithAlpha(Gunmetal, 0.45f), Accent, Highlight), 1.f + 0.5f * Highlight);
	Box(Out, Layer + 1, Geo, FVector2f(9.f, S.Y * 0.5f - 9.f * (0.35f + 0.65f * Highlight)), FVector2f(3.f, 18.f * (0.35f + 0.65f * Highlight)), WithAlpha(Accent, 0.35f + 0.65f * Highlight));

	Layer += 2;
	const FSlateFontInfo LabelFont = Heading(19.f, 80.f);
	const FVector2f LabelSize = MeasureText(Label.ToString(), LabelFont);
	DrawStr(Out, Layer, Geo, FVector2f(22.f, (S.Y - LabelSize.Y) * 0.5f), Label.ToString(), LabelFont, bOn ? FMath::Lerp(TextDim, FLinearColor::White, Highlight) : TextOff);

	// Value area: "<  value  >" (+ bar).
	const float ValueX = S.X * 0.55f;
	const float CY = S.Y * 0.5f;
	const FLinearColor ArrowC = WithAlpha(Accent, 0.45f + 0.55f * Highlight);
	Lines(Out, Layer, Geo, { FVector2f(ValueX + 14.f, CY - 7.f), FVector2f(ValueX + 7.f, CY), FVector2f(ValueX + 14.f, CY + 7.f) }, ArrowC, 2.f);
	Lines(Out, Layer, Geo, { FVector2f(S.X - 14.f, CY - 7.f), FVector2f(S.X - 7.f, CY), FVector2f(S.X - 14.f, CY + 7.f) }, ArrowC, 2.f);

	const FString Value = ValueText().ToString();
	const FSlateFontInfo ValueFont = Heading(18.f, 100.f);
	const FVector2f VS = MeasureText(Value, ValueFont);
	if (bShowBar)
	{
		const float BarX = ValueX + 40.f;
		const float BarW = S.X - ValueX - 80.f - 70.f;
		const float A = (Max > Min && Getter) ? float(Getter() - Min) / float(Max - Min) : 0.f;
		Box(Out, Layer, Geo, FVector2f(BarX, CY - 2.f), FVector2f(BarW, 4.f), WithAlpha(Gunmetal, 0.9f));
		Box(Out, Layer, Geo, FVector2f(BarX, CY - 2.f), FVector2f(BarW * A, 4.f), Accent);
		Box(Out, Layer, Geo, FVector2f(BarX + BarW * A - 2.f, CY - 9.f), FVector2f(4.f, 18.f), bOn ? FLinearColor::White : TextOff);
		DrawStr(Out, Layer, Geo, FVector2f(S.X - 40.f - VS.X, CY - VS.Y * 0.5f), Value, ValueFont, bOn ? AegisUI::Text : TextOff);
	}
	else
	{
		const float Mid = ValueX + (S.X - ValueX) * 0.5f;
		// A short list shows its place under the value.
		const int32 Num = (Max - Min) / Step + 1;
		const bool bMarks = Num > 1 && Num <= 8 && bOn;
		DrawStr(Out, Layer, Geo, FVector2f(Mid - VS.X * 0.5f, CY - VS.Y * 0.5f - (bMarks ? 4.f : 0.f)), Value, ValueFont, bOn ? FLinearColor::White : TextOff);
		const int32 At = Getter ? (Getter() - Min) / Step : 0;
		for (int32 i = 0; bMarks && i < Num; ++i)
		{
			Box(Out, Layer, Geo, FVector2f(Mid + (i - Num * 0.5f) * 18.f + 2.f, S.Y - 11.f), FVector2f(14.f, 2.f), i == At ? Accent : WithAlpha(Gunmetal, 0.8f));
		}
	}
	return Layer;
}
