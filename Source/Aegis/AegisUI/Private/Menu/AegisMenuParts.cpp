// GDD §21.12 One look for every screen · shared parts of the menus (see AegisMenuParts.h).

#include "Menu/AegisMenuParts.h"

#include "Framework/Application/SlateApplication.h"
#include "Menu/AegisMenuWidgets.h"
#include "Menu/AegisUIStyle.h"
#include "Menu/SAegisControls.h"
#include "Misc/App.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Textures/SlateShaderResource.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

using namespace AegisUI;

namespace
{
	/** The eight corners of a plate, clockwise, starting where the cut at the top left ends. */
	TArray<FVector2f> PlateCorners(FVector2f P, FVector2f S, float Cut)
	{
		Cut = FMath::Min3(Cut, S.X * 0.5f, S.Y * 0.5f);
		return { P + FVector2f(Cut, 0.f), P + FVector2f(S.X, 0.f), P + FVector2f(S.X, S.Y - Cut), P + FVector2f(S.X - Cut, S.Y), P + FVector2f(0.f, S.Y), P + FVector2f(0.f, Cut) };
	}

	/** Filled fan of a convex shape, colour from left to right. */
	void PartFan(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const TArray<FVector2f>& Points, float X0, float X1, const FLinearColor& From, const FLinearColor& To)
	{
		if (Points.Num() < 3 || (From.A <= 0.001f && To.A <= 0.001f)) { return; }
		const FSlateResourceHandle Handle = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("GenericWhiteBox"));
		const FSlateShaderResourceProxy* Proxy = Handle.GetResourceProxy();
		const FVector2f UV = Proxy ? Proxy->StartUV + Proxy->SizeUV * 0.5f : FVector2f(0.5f, 0.5f);
		const FSlateRenderTransform& Xf = Geo.GetAccumulatedRenderTransform();
		TArray<FSlateVertex> V;
		TArray<SlateIndex> I;
		for (const FVector2f& P : Points)
		{
			const FLinearColor C = FMath::Lerp(From, To, FMath::Clamp((P.X - X0) / FMath::Max(X1 - X0, 1.f), 0.f, 1.f));
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Xf, P, UV, C.ToFColor(true)));
		}
		for (int32 k = 1; k + 1 < Points.Num(); ++k) { I.Append({ SlateIndex(0), SlateIndex(k), SlateIndex(k + 1) }); }
		FSlateDrawElement::MakeCustomVerts(Out, Layer, Handle, V, I, nullptr, 0, 0);
	}

	void PartLine(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const TArray<FVector2f>& P, const FLinearColor& C, float Thickness)
	{
		if (C.A > 0.001f && P.Num() > 1) { FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, C, true, Thickness); }
	}

	FLinearColor Dim(const FLinearColor& C, float K) { return FLinearColor(C.R, C.G, C.B, C.A * K); }
}

// =====================================================================================================================
// Drawing
// =====================================================================================================================

void AegisMenuDraw::NoteShown(double T, double& Last, double& Born)
{
	// Gone for some frames = it was off the screen. A slow frame alone must not start the entrance again.
	if (T - Last > FMath::Max(0.4, 4.0 * FApp::GetDeltaTime())) { Born = T; }
	Last = T;
}

void AegisMenuDraw::Plate(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Pos, FVector2f Size, float Cut, const FLinearColor& From, const FLinearColor& To)
{
	if (Size.X > 0.f && Size.Y > 0.f) { PartFan(Out, Layer, Geo, PlateCorners(Pos, Size, Cut), Pos.X, Pos.X + Size.X, From, To); }
}

void AegisMenuDraw::Outline(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Pos, FVector2f Size, float Cut, const FLinearColor& C, float Thickness, float Part)
{
	TArray<FVector2f> P = PlateCorners(Pos, Size, Cut);
	P.Add(FVector2f(P[0]));
	if (Part < 1.f)
	{
		float Total = 0.f;
		for (int32 i = 1; i < P.Num(); ++i) { Total += FVector2f::Distance(P[i - 1], P[i]); }
		float Left = Total * FMath::Max(Part, 0.f);
		TArray<FVector2f> Q = { P[0] };
		for (int32 i = 1; i < P.Num() && Left > 0.f; ++i)
		{
			const float L = FMath::Max(FVector2f::Distance(P[i - 1], P[i]), 0.001f);
			Q.Add(L <= Left ? P[i] : FMath::Lerp(P[i - 1], P[i], Left / L));
			Left -= L;
		}
		P = MoveTemp(Q);
	}
	PartLine(Out, Layer, Geo, P, C, Thickness);
}

void AegisMenuDraw::Icon(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, FVector2f Mid, float R, EAegisMenuIcon Which, const FLinearColor& C)
{
	if (Which == EAegisMenuIcon::None || C.A <= 0.001f) { return; }
	const float Th = FMath::Max(1.4f, R * 0.17f);
	// Points in a square of -1 .. 1, y down.
	auto L = [&](std::initializer_list<FVector2f> In, bool bClose = false)
	{
		TArray<FVector2f> P;
		for (const FVector2f& V : In) { P.Add(Mid + V * R); }
		if (bClose && P.Num()) { P.Add(FVector2f(P[0])); }
		PartLine(Out, Layer, Geo, P, C, Th);
	};
	auto Arc = [&](float X, float Y, float Rad, float FromDeg, float ToDeg)
	{
		TArray<FVector2f> P;
		const int32 N = FMath::Max(4, FMath::CeilToInt(FMath::Abs(ToDeg - FromDeg) / 20.f));
		for (int32 i = 0; i <= N; ++i)
		{
			const float A = FMath::DegreesToRadians(FMath::Lerp(FromDeg, ToDeg, float(i) / N));
			P.Add(Mid + FVector2f(X + FMath::Cos(A) * Rad, Y + FMath::Sin(A) * Rad) * R);
		}
		PartLine(Out, Layer, Geo, P, C, Th);
	};
	auto Fill = [&](std::initializer_list<FVector2f> In)
	{
		TArray<FVector2f> P;
		for (const FVector2f& V : In) { P.Add(Mid + V * R); }
		PartFan(Out, Layer, Geo, P, 0.f, 1.f, C, C);
	};
	auto Dot = [&](float X, float Y, float H) { Fill({ { X - H, Y - H }, { X + H, Y - H }, { X + H, Y + H }, { X - H, Y + H } }); };

	switch (Which)
	{
	case EAegisMenuIcon::Play: Fill({ { -0.55f, -0.8f }, { 0.8f, 0.f }, { -0.55f, 0.8f } }); break;
	case EAegisMenuIcon::Restart: Arc(0.f, 0.05f, 0.72f, -50.f, 230.f); Fill({ { 0.12f, -0.55f }, { 0.75f, -0.95f }, { 0.75f, -0.2f } }); break;
	case EAegisMenuIcon::Save: L({ { -0.8f, -0.8f }, { 0.5f, -0.8f }, { 0.8f, -0.5f }, { 0.8f, 0.8f }, { -0.8f, 0.8f } }, true); L({ { -0.4f, -0.8f }, { -0.4f, -0.3f }, { 0.35f, -0.3f }, { 0.35f, -0.8f } }); L({ { -0.45f, 0.8f }, { -0.45f, 0.2f }, { 0.45f, 0.2f }, { 0.45f, 0.8f } }); break;
	case EAegisMenuIcon::Load: L({ { -0.85f, 0.7f }, { -0.85f, -0.65f }, { -0.25f, -0.65f }, { -0.05f, -0.4f }, { 0.85f, -0.4f }, { 0.85f, 0.7f } }, true); L({ { 0.f, -0.1f }, { 0.f, 0.45f } }); L({ { -0.25f, 0.2f }, { 0.f, 0.45f }, { 0.25f, 0.2f } }); break;
	case EAegisMenuIcon::Skull: Arc(0.f, -0.2f, 0.72f, 150.f, 390.f); L({ { -0.62f, 0.16f }, { -0.38f, 0.4f }, { -0.38f, 0.85f }, { 0.38f, 0.85f }, { 0.38f, 0.4f }, { 0.62f, 0.16f } }); Dot(-0.28f, -0.12f, 0.16f); Dot(0.28f, -0.12f, 0.16f); L({ { 0.f, 0.55f }, { 0.f, 0.85f } }); break;
	case EAegisMenuIcon::Keys: L({ { -0.95f, -0.5f }, { 0.95f, -0.5f }, { 0.95f, 0.55f }, { -0.95f, 0.55f } }, true); for (int32 i = 0; i < 4; ++i) { Dot(-0.6f + 0.4f * i, -0.18f, 0.08f); } L({ { -0.5f, 0.25f }, { 0.5f, 0.25f } }); break;
	case EAegisMenuIcon::Gear:
		Arc(0.f, 0.f, 0.5f, 0.f, 360.f);
		for (int32 i = 0; i < 6; ++i)
		{
			const float A = PI / 3.f * i;
			Fill({ { FMath::Cos(A - 0.24f) * 0.55f, FMath::Sin(A - 0.24f) * 0.55f }, { FMath::Cos(A - 0.17f), FMath::Sin(A - 0.17f) }, { FMath::Cos(A + 0.17f), FMath::Sin(A + 0.17f) }, { FMath::Cos(A + 0.24f) * 0.55f, FMath::Sin(A + 0.24f) * 0.55f } });
		}
		break;
	case EAegisMenuIcon::Exit: L({ { 0.1f, -0.85f }, { -0.8f, -0.85f }, { -0.8f, 0.85f }, { 0.1f, 0.85f } }); L({ { -0.25f, 0.f }, { 0.9f, 0.f } }); L({ { 0.5f, -0.4f }, { 0.9f, 0.f }, { 0.5f, 0.4f } }); break;
	case EAegisMenuIcon::Power: Arc(0.f, 0.08f, 0.76f, -55.f, 235.f); L({ { 0.f, -0.95f }, { 0.f, -0.05f } }); break;
	case EAegisMenuIcon::People: Arc(-0.3f, -0.4f, 0.33f, 0.f, 360.f); L({ { -0.95f, 0.75f }, { -0.8f, 0.25f }, { -0.3f, 0.1f }, { 0.2f, 0.25f }, { 0.35f, 0.75f } }); Arc(0.45f, -0.35f, 0.27f, -110.f, 120.f); L({ { 0.5f, 0.15f }, { 0.85f, 0.3f }, { 0.95f, 0.75f } }); break;
	case EAegisMenuIcon::Back: L({ { -0.2f, -0.65f }, { -0.85f, 0.f }, { -0.2f, 0.65f } }); L({ { -0.85f, 0.f }, { 0.85f, 0.f } }); break;
	case EAegisMenuIcon::Clock: Arc(0.f, 0.f, 0.85f, 0.f, 360.f); L({ { 0.f, -0.5f }, { 0.f, 0.f }, { 0.38f, 0.22f } }); break;
	case EAegisMenuIcon::Kill: Arc(0.f, 0.f, 0.6f, 0.f, 360.f); L({ { 0.f, -0.98f }, { 0.f, -0.35f } }); L({ { 0.f, 0.35f }, { 0.f, 0.98f } }); L({ { -0.98f, 0.f }, { -0.35f, 0.f } }); L({ { 0.35f, 0.f }, { 0.98f, 0.f } }); break;
	case EAegisMenuIcon::Blade: L({ { 0.85f, -0.85f }, { -0.3f, 0.3f } }); L({ { 0.85f, -0.85f }, { 0.75f, -0.35f }, { -0.1f, 0.5f } }); L({ { -0.55f, 0.f }, { 0.1f, 0.65f } }); L({ { -0.25f, 0.35f }, { -0.8f, 0.9f } }); break;
	case EAegisMenuIcon::Ghost: L({ { -0.95f, 0.f }, { -0.45f, -0.45f }, { 0.f, -0.58f }, { 0.45f, -0.45f }, { 0.95f, 0.f }, { 0.45f, 0.45f }, { 0.f, 0.58f }, { -0.45f, 0.45f } }, true); L({ { -0.75f, 0.85f }, { 0.75f, -0.85f } }); break;
	case EAegisMenuIcon::Alarm: L({ { -0.55f, 0.5f }, { -0.55f, -0.1f }, { -0.3f, -0.45f }, { 0.3f, -0.45f }, { 0.55f, -0.1f }, { 0.55f, 0.5f } }); L({ { -0.85f, 0.5f }, { 0.85f, 0.5f }, { 0.85f, 0.8f }, { -0.85f, 0.8f } }, true); L({ { 0.f, -0.95f }, { 0.f, -0.7f } }); L({ { -0.85f, -0.75f }, { -0.62f, -0.55f } }); L({ { 0.85f, -0.75f }, { 0.62f, -0.55f } }); break;
	case EAegisMenuIcon::Chest: L({ { -0.9f, -0.15f }, { -0.7f, -0.65f }, { 0.7f, -0.65f }, { 0.9f, -0.15f }, { 0.9f, 0.7f }, { -0.9f, 0.7f } }, true); L({ { -0.9f, -0.15f }, { 0.9f, -0.15f } }); Dot(0.f, 0.05f, 0.18f); break;
	case EAegisMenuIcon::Intel: L({ { -0.65f, -0.9f }, { 0.3f, -0.9f }, { 0.65f, -0.5f }, { 0.65f, 0.9f }, { -0.65f, 0.9f } }, true); L({ { -0.3f, -0.2f }, { 0.3f, -0.2f } }); L({ { -0.3f, 0.15f }, { 0.3f, 0.15f } }); L({ { -0.3f, 0.5f }, { 0.1f, 0.5f } }); break;
	case EAegisMenuIcon::Star:
	{
		TArray<FVector2f> P;
		for (int32 i = 0; i <= 10; ++i) { const float A = -PI * 0.5f + PI * 0.2f * i; P.Add(Mid + FVector2f(FMath::Cos(A), FMath::Sin(A)) * R * (i % 2 ? 0.42f : 0.98f)); }
		PartLine(Out, Layer, Geo, P, C, Th);
		break;
	}
	case EAegisMenuIcon::Shield: L({ { 0.f, -0.95f }, { 0.75f, -0.65f }, { 0.75f, 0.1f }, { 0.f, 0.95f }, { -0.75f, 0.1f }, { -0.75f, -0.65f } }, true); break;
	case EAegisMenuIcon::Heart: L({ { -0.98f, 0.1f }, { -0.45f, 0.1f }, { -0.25f, -0.35f }, { 0.f, 0.75f }, { 0.25f, -0.8f }, { 0.45f, 0.1f }, { 0.98f, 0.1f } }); break;
	case EAegisMenuIcon::Screen: L({ { -0.95f, -0.75f }, { 0.95f, -0.75f }, { 0.95f, 0.4f }, { -0.95f, 0.4f } }, true); L({ { 0.f, 0.4f }, { 0.f, 0.8f } }); L({ { -0.45f, 0.8f }, { 0.45f, 0.8f } }); break;
	case EAegisMenuIcon::Speaker: L({ { -0.9f, -0.3f }, { -0.5f, -0.3f }, { 0.f, -0.75f }, { 0.f, 0.75f }, { -0.5f, 0.3f }, { -0.9f, 0.3f } }, true); Arc(0.05f, 0.f, 0.45f, -50.f, 50.f); Arc(0.05f, 0.f, 0.85f, -50.f, 50.f); break;
	case EAegisMenuIcon::Pad: L({ { -0.6f, -0.45f }, { 0.6f, -0.45f }, { 0.95f, 0.5f }, { 0.65f, 0.65f }, { 0.35f, 0.25f }, { -0.35f, 0.25f }, { -0.65f, 0.65f }, { -0.95f, 0.5f } }, true); L({ { -0.55f, -0.1f }, { -0.15f, -0.1f } }); L({ { -0.35f, -0.3f }, { -0.35f, 0.1f } }); Dot(0.38f, -0.1f, 0.11f); break;
	case EAegisMenuIcon::Eye: L({ { -0.98f, 0.f }, { -0.5f, -0.5f }, { 0.f, -0.65f }, { 0.5f, -0.5f }, { 0.98f, 0.f }, { 0.5f, 0.5f }, { 0.f, 0.65f }, { -0.5f, 0.5f } }, true); Arc(0.f, 0.f, 0.28f, 0.f, 360.f); break;
	case EAegisMenuIcon::Info: Arc(0.f, 0.f, 0.88f, 0.f, 360.f); Dot(0.f, -0.42f, 0.11f); L({ { 0.f, -0.1f }, { 0.f, 0.52f } }); break;
	case EAegisMenuIcon::Warning: L({ { 0.f, -0.88f }, { 0.98f, 0.8f }, { -0.98f, 0.8f } }, true); L({ { 0.f, -0.3f }, { 0.f, 0.25f } }); Dot(0.f, 0.52f, 0.1f); break;
	case EAegisMenuIcon::Link: Arc(0.f, 0.75f, 0.35f, -140.f, -40.f); Arc(0.f, 0.75f, 0.85f, -140.f, -40.f); Arc(0.f, 0.75f, 1.35f, -140.f, -40.f); Dot(0.f, 0.72f, 0.11f); break;
	case EAegisMenuIcon::Lock: L({ { -0.7f, -0.05f }, { 0.7f, -0.05f }, { 0.7f, 0.85f }, { -0.7f, 0.85f } }, true); Arc(0.f, -0.35f, 0.45f, 180.f, 360.f); L({ { -0.45f, -0.35f }, { -0.45f, -0.05f } }); L({ { 0.45f, -0.35f }, { 0.45f, -0.05f } }); break;
	default: break;
	}
}

// =====================================================================================================================
// SAegisCutPanel
// =====================================================================================================================

SAegisCutPanel::FArguments::FArguments()
	: _Padding(FMargin(22.f, 18.f)), _Cut(16.f), _Bar(true), _Fill(WithAlpha(Ink, 0.74f)), _Edge(WithAlpha(IceBlueDim, 0.8f))
{
}

void SAegisCutPanel::Construct(const FArguments& InArgs)
{
	Fill = InArgs._Fill;
	Edge = InArgs._Edge;
	Cut = InArgs._Cut;
	bBar = InArgs._Bar;
	SetCanTick(false);
	ChildSlot.Padding(InArgs._Padding)[InArgs._Content.Widget];
}

int32 SAegisCutPanel::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	// The edge is drawn once each time the panel comes on screen.
	const double T = Now();
	AegisMenuDraw::NoteShown(T, LastPaint, Born);
	const float Part = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(float(T - Born) / 0.45f, 0.f, 1.f), 2.f);
	const float A = Style.GetColorAndOpacityTint().A;
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const FLinearColor F = Dim(Fill.Get(), A * (0.4f + 0.6f * Part)), E = Dim(Edge.Get(), A);
	AegisMenuDraw::Plate(Out, Layer, Geo, FVector2f(0.f, 0.f), S, Cut, F, Dim(F, 0.82f));
	AegisMenuDraw::Outline(Out, Layer + 1, Geo, FVector2f(0.5f, 0.5f), S - FVector2f(1.f, 1.f), Cut, E, 1.25f, Part);
	if (bBar)
	{
		const float H = FMath::Min(S.Y - Cut, 64.f) * Part;
		PartFan(Out, Layer + 1, Geo, { { 0.f, Cut }, { 3.f, Cut - 3.f }, { 3.f, Cut + H }, { 0.f, Cut + H } }, 0.f, 1.f, Dim(E, 1.25f), Dim(E, 1.25f));
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 2, Style, bParentEnabled);
}

// =====================================================================================================================
// SAegisIcon
// =====================================================================================================================

int32 SAegisIcon::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const float R = FMath::Min(S.X, S.Y) * 0.5f;
	const FLinearColor C = Dim(Color.Get(), Style.GetColorAndOpacityTint().A);
	if (bHexagon)
	{
		TArray<FVector2f> P;
		for (int32 i = 0; i <= 6; ++i) { const float A = PI / 3.f * i + PI / 6.f; P.Add(S * 0.5f + FVector2f(FMath::Cos(A), FMath::Sin(A)) * R * 0.96f); }
		TArray<FVector2f> In = P;
		In.Pop();
		PartFan(Out, Layer, Geo, In, 0.f, S.X, Dim(C, 0.22f), Dim(C, 0.05f));
		PartLine(Out, Layer + 1, Geo, P, C, 1.8f);
	}
	AegisMenuDraw::Icon(Out, Layer + 2, Geo, S * 0.5f, R * (bHexagon ? 0.48f : 0.9f), Which, C);
	return Layer + 2;
}

// =====================================================================================================================
// SAegisInfoRow
// =====================================================================================================================

SAegisInfoRow::FArguments::FArguments()
	: _Icon(EAegisMenuIcon::None), _ValueColor(FLinearColor::White), _Show(1.f), _Bar(-1.f), _Width(420.f), _FontSize(16.f)
{
}

void SAegisInfoRow::Construct(const FArguments& InArgs)
{
	Which = InArgs._Icon;
	ValueColor = InArgs._ValueColor;
	Show = InArgs._Show;
	Bar = InArgs._Bar;
	const float F = InArgs._FontSize, H = F * 2.2f;
	ChildSlot
	[
		SNew(SBox).WidthOverride(InArgs._Width).HeightOverride(H).Padding(FMargin(H + F * 0.6f, 0.f, F * 1.1f, 0.f)).VAlign(VAlign_Center)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
			[
				SNew(STextBlock).Text(InArgs._Label).Font(Heading(F, 110.f)).ColorAndOpacity(FMath::Lerp(TextDim, AegisUI::Text, 0.35f))
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				SNew(STextBlock).Text(InArgs._Value).Font(Heading(F * 1.25f, 60.f)).ColorAndOpacity_Lambda([this]() { return FSlateColor(ValueColor.Get()); })
			]
		]
	];
	SetRenderOpacity(FMath::Clamp(Show.Get(), 0.f, 1.f));
}

void SAegisInfoRow::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	const float S = FMath::Clamp(Show.Get(), 0.f, 1.f), E = 1.f - FMath::Pow(1.f - S, 3.f);
	SetRenderOpacity(E);
	SetRenderTransform(FSlateRenderTransform(FVector2f(-36.f * (1.f - E), 0.f)));
	BarNow = FMath::FInterpTo(BarNow, FMath::Max(Bar.Get(), 0.f), FMath::Min(Delta, 0.1f), 9.f);
}

int32 SAegisInfoRow::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const float A = Style.GetColorAndOpacityTint().A;
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const float Cut = S.Y * 0.28f;
	AegisMenuDraw::Plate(Out, Layer, Geo, FVector2f(0.f, 0.f), S, Cut, Dim(WithAlpha(Graphite, 0.62f), A), Dim(WithAlpha(Ink, 0.5f), A));
	// Icon cell.
	AegisMenuDraw::Plate(Out, Layer + 1, Geo, FVector2f(0.f, 0.f), FVector2f(S.Y, S.Y), Cut, Dim(WithAlpha(IceBlueDim, 0.45f), A), Dim(WithAlpha(IceBlueDim, 0.12f), A));
	AegisMenuDraw::Outline(Out, Layer + 1, Geo, FVector2f(0.5f, 0.5f), S - FVector2f(1.f, 1.f), Cut, Dim(WithAlpha(Gunmetal, 0.55f), A), 1.f);
	AegisMenuDraw::Icon(Out, Layer + 2, Geo, FVector2f(S.Y, S.Y) * 0.5f, S.Y * 0.27f, Which, Dim(IceBlue, A));
	if (Bar.Get() >= 0.f)
	{
		const float X0 = S.Y, W = S.X - S.Y - Cut;
		PartFan(Out, Layer + 1, Geo, { { X0, S.Y - 3.f }, { X0 + W, S.Y - 3.f }, { X0 + W, S.Y }, { X0, S.Y } }, 0.f, 1.f, Dim(WithAlpha(Gunmetal, 0.5f), A), Dim(WithAlpha(Gunmetal, 0.5f), A));
		const float B = W * FMath::Clamp(BarNow, 0.f, 1.f);
		if (B > 1.f) { PartFan(Out, Layer + 2, Geo, { { X0, S.Y - 3.f }, { X0 + B, S.Y - 3.f }, { X0 + B, S.Y }, { X0, S.Y } }, X0, X0 + B, Dim(ValueColor.Get(), 0.45f * A), Dim(ValueColor.Get(), A)); }
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 3, Style, bParentEnabled);
}

// =====================================================================================================================
// SAegisKeyLine
// =====================================================================================================================

void SAegisKeyLine::Construct(const FArguments& InArgs)
{
	Text = InArgs._Text;
	Size = InArgs._Size;
	SetVisibility(EVisibility::HitTestInvisible);
	Rebuild();
}

void SAegisKeyLine::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	if (Text.Get().ToString() != Built) { Rebuild(); }
}

void SAegisKeyLine::Rebuild()
{
	Built = Text.Get().ToString();
	TSharedRef<SHorizontalBox> Box = SNew(SHorizontalBox);
	FString Rest = Built;
	bool bFirst = true;
	int32 Open = INDEX_NONE;
	while (Rest.FindChar(TEXT('['), Open))
	{
		int32 Close = INDEX_NONE, Next = INDEX_NONE;
		if (!Rest.FindChar(TEXT(']'), Close)) { break; }
		const FString Keys = Rest.Mid(Open + 1, Close - Open - 1);
		Rest = Rest.Mid(Close + 1);
		const FString Name = (Rest.FindChar(TEXT('['), Next) ? Rest.Left(Next) : Rest).TrimStartAndEnd();
		// "Q / E" and "<  >" are two caps.
		TArray<FString> Caps;
		Keys.Replace(TEXT("/"), TEXT(" ")).ParseIntoArrayWS(Caps);
		if (Keys.Contains(TEXT("ANY"))) { Caps = { Keys }; }
		for (int32 i = 0; i < Caps.Num(); ++i)
		{
			Box->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(i ? 4.f : (bFirst ? 0.f : 26.f), 0.f, 0.f, 0.f)[SNew(SAegisKeyCap).Label(Caps[i]).Size(Size)];
		}
		if (!Name.IsEmpty())
		{
			Box->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(9.f, 0.f, 0.f, 0.f)
			[
				SNew(STextBlock).Text(FText::FromString(Name)).Font(Heading(Size * 1.1f, 140.f)).ColorAndOpacity(TextDim)
			];
		}
		bFirst = false;
	}
	ChildSlot[Box];
}

// =====================================================================================================================
// SAegisGradeRing
// =====================================================================================================================

int32 SAegisGradeRing::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FVector2f S = FVector2f(Geo.GetLocalSize()), Mid = S * 0.5f;
	const float R = FMath::Min(S.X, S.Y) * 0.5f, A = Style.GetColorAndOpacityTint().A;
	const FLinearColor C = Dim(Color.Get(), A);
	auto At = [&](float Angle, float Rad) { return Mid + FVector2f(FMath::Cos(Angle), FMath::Sin(Angle)) * Rad; };
	auto Hex = [&](float Rad, bool bClose)
	{
		TArray<FVector2f> P;
		for (int32 i = 0; i < (bClose ? 7 : 6); ++i) { P.Add(At(PI / 3.f * i, Rad)); }
		return P;
	};
	PartFan(Out, Layer, Geo, Hex(R * 0.74f, false), 0.f, 1.f, Dim(WithAlpha(Ink, 0.8f), A), Dim(WithAlpha(Ink, 0.8f), A));
	PartFan(Out, Layer + 1, Geo, Hex(R * 0.74f, false), 0.f, S.X, Dim(C, 0.16f), Dim(C, 0.02f));
	PartLine(Out, Layer + 2, Geo, Hex(R * 0.74f, true), C, 2.5f);
	PartLine(Out, Layer + 2, Geo, Hex(R * 0.68f, true), Dim(C, 0.35f), 1.f);
	// 48 marks, filled up to the grade.
	const float On = FMath::Clamp(Part.Get(), 0.f, 1.f) * 48.f;
	for (int32 i = 0; i < 48; ++i)
	{
		const float An = -PI * 0.5f + 2.f * PI * i / 48.f;
		PartLine(Out, Layer + 2, Geo, { At(An, R * 0.82f), At(An, R * (i % 8 ? 0.88f : 0.91f)) }, i < On ? C : Dim(WithAlpha(Gunmetal, 0.7f), A), 3.f);
	}
	// Two arcs turn slowly outside.
	for (int32 k = 0; k < 2; ++k)
	{
		TArray<FVector2f> P;
		const float From = float(FMath::Fmod(Now() * 0.35, 2.0 * PI)) + PI * k;
		for (int32 i = 0; i <= 16; ++i) { P.Add(At(From + 1.1f * i / 16.f, R * 0.97f)); }
		PartLine(Out, Layer + 2, Geo, P, Dim(C, 0.6f), 1.6f);
	}
	return Layer + 2;
}

// =====================================================================================================================
// Head of a screen
// =====================================================================================================================

TSharedRef<SWidget> AegisUI::ScreenHead(const FText& Kicker, const FText& TitleText, EAegisMenuIcon Icon, float TitleSize)
{
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)
		[
			SNew(SAegisCutPanel).Padding(FMargin(14.f, 5.f, 18.f, 5.f)).Cut(9.f).Bar(false).Fill(WithAlpha(IceBlueDim, 0.28f)).Edge(WithAlpha(IceBlueDim, 0.7f))
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0.f, 0.f, 10.f, 0.f)[SNew(SAegisIcon).Icon(Icon).Size(17.f).Color(IceBlue)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(STextBlock).Text(Kicker).Font(Heading(14.f, 240.f)).ColorAndOpacity(IceBlue)]
			]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 2.f, 0.f, 6.f)
		[
			SNew(STextBlock).Text(TitleText).Font(Heading(TitleSize, 160.f)).ColorAndOpacity(FLinearColor::White)
		]
		+ SVerticalBox::Slot().AutoHeight()[SNew(SAegisRule).Width(560.f).Color(IceBlue)];
}
