// GDD §12 Menus, §21.12 · loading screen (see header).

#include "Menu/SAegisLoadingScreen.h"

#include "Brushes/SlateColorBrush.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Menu/AegisUIStyle.h"
#include "Rendering/DrawElements.h"

#define LOCTEXT_NAMESPACE "AegisLoading"

using namespace AegisUI;

FAegisLoadState& SAegisLoadingScreen::State()
{
	static FAegisLoadState S;
	return S;
}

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
		LOCTEXT("Tip9", "Frozen solid? Hammer [F] three times and the ice breaks."),
		LOCTEXT("Tip10", "Emre marks the enemy he calls out. Look for the bracket over its head."),
		LOCTEXT("Tip11", "Bosses open up when they attack. Watch the glowing part, then hit it with everything."),
		LOCTEXT("Tip12", "Explosive barrels do not care who lit them. Let the enemy stand next to one first."),
	};
	return List;
}

void SAegisLoadingScreen::Construct(const FArguments& InArgs)
{
	SetCanTick(false);
	SetVisibility(EVisibility::HitTestInvisible);
	const FAegisChapterInfo& C = InArgs._Chapter;
	const bool bChapter = C.Number > 0 && !InArgs._IsMenu;
	Kicker = bChapter ? FString::Printf(TEXT("CHAPTER %d"), C.Number) : FString();
	Title = bChapter ? C.Title.ToString() : (InArgs._IsMenu ? TEXT("AEGIS") : TEXT("DEPLOYING"));
	Place = bChapter ? C.Location.ToString() : (InArgs._IsMenu ? FString(TEXT("RETURNING TO COMMAND")) : FString());
	if (UTexture2D* T = InArgs._Picture)
	{
		Brush.SetResourceObject(T);
		// Not GetSizeX: while the editor still compiles a texture that is the size of a stand-in, and the picture came out stretched.
		const FIntPoint Size = T->GetImportedSize();
		Brush.ImageSize = Size.X > 0 && Size.Y > 0 ? FVector2f(Size.X, Size.Y) : FVector2f(16.f, 9.f);
		Brush.DrawAs = ESlateBrushDrawType::Image;
		bPicture = true;
	}
	Shown = State().Progress.load();
}

namespace AegisLoadDraw
{
	const FSlateBrush* Plain()
	{
		static const FSlateColorBrush B(FLinearColor::White);
		return &B;
	}

	struct FInk
	{
		FSlateWindowElementList& Out;
		const FGeometry& Geo;
		int32 Layer;
		float Alpha;

		FLinearColor Dim(const FLinearColor& C) const { return WithAlpha(C, C.A * Alpha); }
		void Rect(FVector2f P, FVector2f S, const FLinearColor& C) const
		{
			if (C.A * Alpha > 0.001f && S.X > 0.f && S.Y > 0.f) { FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(S, FSlateLayoutTransform(P)), Plain(), ESlateDrawEffect::None, Dim(C)); }
		}
		void Shade(FVector2f P, FVector2f S, const FLinearColor& A, const FLinearColor& B, bool bAcross) const
		{
			TArray<FSlateGradientStop> Stops;
			Stops.Add(FSlateGradientStop(FVector2D(0, 0), Dim(A)));
			Stops.Add(FSlateGradientStop(bAcross ? FVector2D(S.X, 0) : FVector2D(0, S.Y), Dim(B)));
			FSlateDrawElement::MakeGradient(Out, Layer, Geo.ToPaintGeometry(S, FSlateLayoutTransform(P)), Stops, bAcross ? Orient_Vertical : Orient_Horizontal);
		}
		void Line(const TArray<FVector2f>& P, const FLinearColor& C, float Th) const { FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, Dim(C), true, Th); }
		static FVector2f Size(const FString& S, FSlateFontInfo F)
		{
			F.LetterSpacing = 0;
			return FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(S, F));
		}
		float Width(const FString& S, const FSlateFontInfo& F) const { return Size(S, F).X + FMath::Max(0, S.Len() - 1) * F.LetterSpacing * F.Size * 0.00133f; }
		/** Letter by letter when the font has a spacing (plain text elements ignore it). */
		void Text(FVector2f P, const FString& S, const FSlateFontInfo& F, const FLinearColor& C, float Align = 0.f) const
		{
			if (S.IsEmpty() || C.A * Alpha <= 0.001f) { return; }
			P.X -= Width(S, F) * Align;
			const float Gap = F.LetterSpacing * F.Size * 0.00133f;
			if (Gap <= 0.f) { FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(Size(S, F), FSlateLayoutTransform(P)), S, F, ESlateDrawEffect::None, Dim(C)); return; }
			for (int32 i = 0; i < S.Len(); ++i)
			{
				const FString Ch = S.Mid(i, 1);
				if (Ch != TEXT(" ")) { FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(Size(Ch, F), FSlateLayoutTransform(FVector2f(P.X + Size(S.Left(i), F).X + Gap * i, P.Y))), Ch, F, ESlateDrawEffect::None, Dim(C)); }
			}
		}
	};
}

int32 SAegisLoadingScreen::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	const FAegisLoadState& L = State();
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const float K = FMath::Clamp(FMath::Min(S.Y / 1080.f, S.X / 1920.f), 0.35f, 3.f);
	const double Now = FPlatformTime::Seconds();
	const float T = float(Now - L.StartTime);
	const float Dt = LastPaint > 0.0 ? FMath::Min(0.1f, float(Now - LastPaint)) : 0.f;
	LastPaint = Now;
	const float Goal = L.Progress.load();
	Shown = Goal < Shown ? Goal : FMath::Min(Goal, FMath::FInterpTo(Shown, Goal, Dt, 5.f) + Dt * 0.02f);
	AegisLoadDraw::FInk Pen{ Out, Geo, Layer, L.Opacity.load() };

	// ---------- The picture: fills the screen, comes slowly closer ----------
	Pen.Rect(FVector2f(0, 0), S, FLinearColor(0.004f, 0.006f, 0.010f, 1.f));
	if (bPicture)
	{
		++Pen.Layer;
		const float Zoom = 1.05f + 0.06f * (1.f - FMath::Exp(-T * 0.05f));
		const float Fit = FMath::Max(S.X / Brush.ImageSize.X, S.Y / Brush.ImageSize.Y) * Zoom;
		const FVector2f Size(Brush.ImageSize.X * Fit, Brush.ImageSize.Y * Fit);
		const FVector2f Pos = (S - Size) * 0.5f + FVector2f(FMath::Sin(T * 0.09f) * 0.012f * S.X, 0.f);
		const float In = FMath::SmoothStep(0.f, 0.9f, T);
		FSlateDrawElement::MakeBox(Out, Pen.Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), &Brush, ESlateDrawEffect::None, FLinearColor(In, In, In, Pen.Alpha));
	}
	++Pen.Layer;
	Pen.Shade(FVector2f(0, S.Y * 0.42f), FVector2f(S.X, S.Y * 0.58f), WithAlpha(Ink, 0.f), WithAlpha(Ink, 0.96f), false);
	Pen.Shade(FVector2f(0, 0), FVector2f(S.X * 0.55f, S.Y), WithAlpha(Ink, 0.62f), WithAlpha(Ink, 0.f), true);
	Pen.Shade(FVector2f(0, 0), FVector2f(S.X, S.Y * 0.14f), WithAlpha(Ink, 0.7f), WithAlpha(Ink, 0.f), false);
	++Pen.Layer;
	for (float Y = 0.f; Y < S.Y; Y += 4.f * K) { Pen.Rect(FVector2f(0, Y), FVector2f(S.X, 1.f), WithAlpha(IceBlue, 0.02f)); }

	// ---------- Visor frame ----------
	const float M = 30.f * K, Br = 58.f * K;
	for (const FVector2f& C : { FVector2f(0, 0), FVector2f(1, 0), FVector2f(0, 1), FVector2f(1, 1) })
	{
		const FVector2f P(FMath::Lerp(M, S.X - M, C.X), FMath::Lerp(M, S.Y - M, C.Y));
		const float DX = C.X > 0.f ? -1.f : 1.f, DY = C.Y > 0.f ? -1.f : 1.f;
		Pen.Line({ P + FVector2f(DX * Br, 0.f), P, P + FVector2f(0.f, DY * Br) }, WithAlpha(IceBlue, 0.5f), 2.f * K);
	}

	// ---------- Name of the chapter: the letters move apart, a light runs over the rule ----------
	const float X0 = 110.f * K, X1 = S.X - 110.f * K, BarY = S.Y - 104.f * K;
	const float Ease = 1.f - FMath::Pow(1.f - FMath::Clamp(T / 1.1f, 0.f, 1.f), 3.f);
	const float NameY = BarY - 250.f * K;
	Pen.Rect(FVector2f(X0, NameY - 40.f * K), FVector2f(5.f * K, 184.f * K * Ease), IceBlue);
	Pen.Text(FVector2f(X0 + 28.f * K, NameY - 44.f * K), Kicker, Heading(23.f * K, 700.f), WithAlpha(IceBlue, Ease));
	Pen.Text(FVector2f(X0 + 24.f * K, NameY - 14.f * K), Title, Heading(76.f * K, 40.f + 120.f * Ease), WithAlpha(FLinearColor::White, Ease));
	Pen.Text(FVector2f(X0 + 28.f * K, NameY + 112.f * K), Place.Left(int32(FMath::Max(0.f, T - 0.4f) * 46.f)), Mono(16.f * K), TextDim);

	// ---------- Tip: cut-corner plate on the right, the next one slides in ----------
	{
		const TArray<FText>& List = Tips();
		const double Turn = FMath::Max(0.f, T) / TipSeconds;
		const int32 Tip = (L.FirstTip + int32(Turn)) % List.Num();
		const float Part = float(FMath::Frac(Turn)) * TipSeconds;
		const float A = FMath::Min(FMath::Clamp(Part / 0.35f, 0.f, 1.f), FMath::Clamp((TipSeconds - Part) / 0.25f, 0.f, 1.f));
		const float W = FMath::Min(640.f * K, S.X * 0.40f), Pad = 24.f * K, Cut = 18.f * K;
		// Word wrap by measured width.
		const FSlateFontInfo F = Body(17.f * K);
		TArray<FString> Words, Rows;
		List[Tip].ToString().ParseIntoArray(Words, TEXT(" "));
		for (const FString& Word : Words)
		{
			if (Rows.Num() && Pen.Width(Rows.Last() + TEXT(" ") + Word, F) < W - 2.f * Pad - 40.f * K) { Rows.Last() += TEXT(" ") + Word; }
			else { Rows.Add(Word); }
		}
		const float RowH = 27.f * K, H = 2.f * Pad + 26.f * K + RowH * Rows.Num();
		const FVector2f P(X1 - W, BarY - 40.f * K - H);
		++Pen.Layer;
		Pen.Rect(P + FVector2f(Cut, 0.f), FVector2f(W - Cut, Cut), WithAlpha(Ink, 0.62f));
		Pen.Rect(P + FVector2f(0.f, Cut), FVector2f(W, H - Cut), WithAlpha(Ink, 0.62f));
		Pen.Line({ P + FVector2f(0.f, H), P + FVector2f(0.f, Cut), P + FVector2f(Cut, 0.f), P + FVector2f(W, 0.f) }, WithAlpha(IceBlue, 0.55f), 1.5f * K);
		Pen.Rect(P + FVector2f(W - 70.f * K, -1.5f * K), FVector2f(70.f * K, 4.f * K), IceBlue);
		++Pen.Layer;
		// Icon: a hexagon with a mark.
		TArray<FVector2f> Hex;
		const FVector2f O = P + FVector2f(Pad + 10.f * K, Pad + 9.f * K);
		for (int32 i = 0; i <= 6; ++i) { Hex.Add(O + FVector2f(FMath::Cos(PI / 3.f * i + PI / 6.f), FMath::Sin(PI / 3.f * i + PI / 6.f)) * 13.f * K); }
		Pen.Line(Hex, IceBlue, 1.8f * K);
		Pen.Rect(O + FVector2f(-1.5f, -6.f) * K, FVector2f(3.f, 7.f) * K, IceBlue);
		Pen.Rect(O + FVector2f(-1.5f, 3.5f) * K, FVector2f(3.f, 3.f) * K, IceBlue);
		Pen.Text(P + FVector2f(Pad + 36.f * K, Pad - 3.f * K), TEXT("FIELD NOTE"), Heading(15.f * K, 380.f), IceBlue);
		for (int32 i = 0; i < Rows.Num(); ++i)
		{
			Pen.Text(P + FVector2f(Pad + 36.f * K + (1.f - A) * 14.f * K, Pad + 26.f * K + RowH * i), Rows[i], F, WithAlpha(Text, A));
		}
		// Time until the next one.
		Pen.Rect(P + FVector2f(0.f, H - 2.f * K), FVector2f(W * float(FMath::Frac(Turn)), 2.f * K), WithAlpha(IceBlue, 0.35f));
	}

	// ---------- Real progress: cells, percent, what is happening ----------
	{
		++Pen.Layer;
		const int32 Cells = 72;
		const float PctW = 118.f * K, W = X1 - X0 - PctW, Step = W / Cells, H = 14.f * K;
		const float Fill = FMath::Clamp(Shown, 0.f, 1.f) * Cells;
		for (int32 i = 0; i < Cells; ++i)
		{
			const float On = FMath::Clamp(Fill - i, 0.f, 1.f);
			const FVector2f P(X0 + Step * i, BarY);
			Pen.Rect(P, FVector2f(Step - 4.f * K, H), WithAlpha(IceBlue, 0.13f));
			if (On > 0.f)
			{
				const float Head = FMath::Exp(-FMath::Max(0.f, Fill - i) * 0.35f);
				Pen.Rect(P, FVector2f((Step - 4.f * K) * On, H), WithAlpha(FMath::Lerp(IceBlue, FLinearColor::White, Head * 0.8f), 0.85f));
			}
		}
		// A light runs through the filled part.
		const float Run = float(FMath::Frac(T * 0.45f)) * Fill * Step;
		Pen.Shade(FVector2f(X0 + FMath::Max(0.f, Run - 90.f * K), BarY), FVector2f(FMath::Min(90.f * K, Run), H), WithAlpha(FLinearColor::White, 0.f), WithAlpha(FLinearColor::White, 0.4f), true);
		Pen.Text(FVector2f(X1, BarY - 17.f * K), FString::Printf(TEXT("%d%%"), FMath::FloorToInt(Shown * 100.f + 0.01f)), Heading(34.f * K, 20.f), FLinearColor::White, 1.f);
		const int32 Stage = L.Stage.load();
		const FString What = Stage == 0 ? FString::Printf(TEXT("STREAMING ASSETS  %d / %d"), L.Loaded.load(), L.Total.load()) : (Stage == 1 ? FString(TEXT("BUILDING THE WORLD")) : FString(TEXT("ESTABLISHING NEURAL LINK")));
		Pen.Text(FVector2f(X0, BarY + 26.f * K), What, Mono(14.f * K), TextDim);
	}
	return Pen.Layer;
}

#undef LOCTEXT_NAMESPACE
