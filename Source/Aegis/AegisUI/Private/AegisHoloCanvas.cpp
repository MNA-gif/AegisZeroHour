// GDD §21.12 HUD · FAegisHolo (see header)

#include "AegisHoloCanvas.h"

#include "Engine/Canvas.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Menu/AegisUIStyle.h"
#include "RenderResource.h"
#include "TextureResource.h"

FMatrix FAegisHolo::MakeMatrix(const UCanvas* Canvas, const FVector2D& Pivot, float Yaw, float Pitch, float Roll, const FVector2D& Offset, float Depth)
{
	const float Focal = Canvas->ClipY * 1.15f;                       // about the game's own field of view
	const FVector2D C(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
	const FQuat Q = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Yaw)) * FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(Pitch)) * FQuat(FVector(0, 0, 1), FMath::DegreesToRadians(Roll));
	const FMatrix Project(FPlane(1, 0, 0, 0), FPlane(0, 1, 0, 0), FPlane(C.X / Focal, C.Y / Focal, 0, 1.f / Focal), FPlane(0, 0, 0, 0));
	return FTranslationMatrix(FVector(-Pivot.X, -Pivot.Y, 0)) * FQuatRotationMatrix(Q) * FTranslationMatrix(FVector(Pivot.X - C.X + Offset.X, Pivot.Y - C.Y + Offset.Y, Focal + Depth)) * Project;
}

FVector2D FAegisHolo::Map(const FVector2D& P) const
{
	const float Lift = BendWidth > 0.f ? Bend * FMath::Sin(PI * FMath::Clamp(FMath::Abs(P.X) / BendWidth, 0.f, 1.f)) : 0.f;
	return FVector2D(At.X + P.X * S, At.Y + (P.Y - Lift) * S);
}

FLinearColor FAegisHolo::Out(const FLinearColor& C) const
{
	FLinearColor R = C * Tint;
	if (bAdditive) { R.R *= R.A; R.G *= R.A; R.B *= R.A; }          // the canvas adds the colour without looking at alpha
	return R;
}

void FAegisHolo::Tri(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& CA, const FLinearColor& CB, const FLinearColor& CC)
{
	FCanvasUVTri& T = Tris.AddDefaulted_GetRef();
	T.V0_Pos = A; T.V1_Pos = B; T.V2_Pos = C;
	T.V0_Color = CA; T.V1_Color = CB; T.V2_Color = CC;
	T.V0_UV = T.V1_UV = T.V2_UV = FVector2D(0.5, 0.5);
}

void FAegisHolo::Poly(TConstArrayView<FVector2D> Points, TConstArrayView<FLinearColor> Colors, float Feather)
{
	const int32 N = Points.Num();
	if (N < 3) { return; }
	TArray<FVector2D, TInlineAllocator<16>> P, O;
	TArray<FLinearColor, TInlineAllocator<16>> C;
	double Area = 0.0;
	for (int32 i = 0; i < N; ++i) { P.Add(Map(Points[i])); C.Add(Out(Colors[Colors.Num() == 1 ? 0 : i])); }
	for (int32 i = 0; i < N; ++i) { Area += FVector2D::CrossProduct(P[i], P[(i + 1) % N]); }
	const float Sign = Area > 0.0 ? 1.f : -1.f, W = FMath::Max(0.75f, Feather * S);
	for (int32 i = 0; i < N; ++i)
	{
		const FVector2D In = (P[i] - P[(i + N - 1) % N]).GetSafeNormal(), Next = (P[(i + 1) % N] - P[i]).GetSafeNormal();
		const FVector2D Nor = FVector2D(In.Y + Next.Y, -In.X - Next.X).GetSafeNormal() * Sign;
		O.Add(P[i] + Nor * W / FMath::Max(0.5, FVector2D::DotProduct(Nor, FVector2D(Next.Y, -Next.X) * Sign)));
	}
	for (int32 i = 1; i + 1 < N; ++i) { Tri(P[0], P[i], P[i + 1], C[0], C[i], C[i + 1]); }
	if (Feather < 0.f) { return; }                     // tiles of one surface: a soft edge would show every seam
	for (int32 i = 0; i < N; ++i)
	{
		const int32 j = (i + 1) % N;
		const FLinearColor Ci = bAdditive ? FLinearColor(0, 0, 0, 0) : C[i].CopyWithNewOpacity(0.f), Cj = bAdditive ? FLinearColor(0, 0, 0, 0) : C[j].CopyWithNewOpacity(0.f);
		Tri(P[i], P[j], O[j], C[i], C[j], Cj);
		Tri(P[i], O[j], O[i], C[i], Cj, Ci);
	}
}

void FAegisHolo::Rect(float X, float Y, float W, float H, const FLinearColor& Color, float Feather)
{
	const FVector2D P[4] = { { X, Y }, { X + W, Y }, { X + W, Y + H }, { X, Y + H } };
	Poly(P, Color, Feather);
}

void FAegisHolo::Slab(float X, float Y, float W, float H, float Slant, const FLinearColor& Color, float Feather)
{
	const FVector2D P[4] = { { X + Slant, Y }, { X + W + Slant, Y }, { X + W, Y + H }, { X, Y + H } };
	Poly(P, Color, Feather);
}

void FAegisHolo::SlabFade(float X, float Y, float W, float H, float Slant, const FLinearColor& Left, const FLinearColor& Right, float Feather)
{
	const FVector2D P[4] = { { X + Slant, Y }, { X + W + Slant, Y }, { X + W, Y + H }, { X, Y + H } };
	const FLinearColor C[4] = { Left, Right, Right, Left };
	Poly(P, C, Feather);
}

void FAegisHolo::Line(const FVector2D& A, const FVector2D& B, float Thick, const FLinearColor& From, const FLinearColor& To)
{
	const FVector2D N = FVector2D(A.Y - B.Y, B.X - A.X).GetSafeNormal() * Thick * 0.5f;
	const FVector2D P[4] = { A + N, B + N, B - N, A - N };
	const FLinearColor C[4] = { From, To, To, From };
	Poly(P, C, 0.8f);
}

void FAegisHolo::Arc(const FVector2D& Centre, float Radius, float FromDeg, float ToDeg, float Thick, const FLinearColor& Color)
{
	if (ToDeg <= FromDeg || Radius <= 0.f) { return; }
	const float Span = ToDeg - FromDeg;
	const int32 Steps = FMath::Clamp(FMath::CeilToInt(Span * FMath::DegreesToRadians(1.f) * Radius * S / 5.f), 2, 120);
	const float F = FMath::Max(0.9f / S, 0.8f), In = Radius - Thick * 0.5f, Ex = Radius + Thick * 0.5f;
	const FLinearColor C = Out(Color), Z = bAdditive ? FLinearColor(0, 0, 0, 0) : C.CopyWithNewOpacity(0.f);
	const auto At2 = [&](float Deg, float R) { const float A = FMath::DegreesToRadians(Deg); return Map(FVector2D(Centre.X + R * FMath::Sin(A), Centre.Y + R * FMath::Cos(A))); };
	const float R[4] = { In - F, In, Ex, Ex + F };
	const FLinearColor K[4] = { Z, C, C, Z };
	for (int32 i = 0; i < Steps; ++i)
	{
		const float D0 = FromDeg + Span * i / Steps, D1 = FromDeg + Span * (i + 1) / Steps;
		for (int32 b = 0; b < 3; ++b)
		{
			const FVector2D A0 = At2(D0, R[b]), B0 = At2(D0, R[b + 1]), A1 = At2(D1, R[b]), B1 = At2(D1, R[b + 1]);
			Tri(A0, B0, B1, K[b], K[b + 1], K[b + 1]);
			Tri(A0, B1, A1, K[b], K[b + 1], K[b]);
		}
	}
}

void FAegisHolo::Glow(TConstArrayView<FVector2D> Points, const FLinearColor& Color, float Width)
{
	Flush();
	const bool bWas = bAdditive;
	bAdditive = true;
	Poly(Points, Color, Width);
	Flush();
	bAdditive = bWas;
}

FSlateFontInfo FAegisHolo::Font(float SizePx, float Spacing)
{
	return AegisUI::Heading(FMath::Max(6, FMath::RoundToInt(SizePx)), Spacing);
}

FVector2D FAegisHolo::Measure(const FString& Str, float SizePx, float Spacing)
{
	if (!FSlateApplication::IsInitialized() || !FSlateApplication::Get().GetRenderer()) { return FVector2D(Str.Len() * SizePx * 0.6f, SizePx * 1.3f); }
	return FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Str, Font(SizePx, Spacing)));
}

FVector2D FAegisHolo::Text(const FString& Str, float Size, float X, float Y, const FLinearColor& Color, int32 Align, float Spacing, float GlowAmount)
{
	if (Str.IsEmpty()) { return FVector2D::ZeroVector; }
	Flush();
	const FVector2D Dim = Measure(Str, Size * S, Spacing);
	FVector2D P(At.X + X * S - Dim.X * 0.5f * Align, At.Y + Y * S);
	const FLinearColor C = Out(Color);
	if (C.A < 0.01f && !bAdditive) { return Dim / S; }
	const FText T = FText::FromString(Str);
	if (GlowAmount > 0.f && Size * S >= 11.f && !bAdditive)
	{
		// Light of the letters on the glass: the same letters with a soft outline, added.
		FSlateFontInfo G = Font(Size * S, Spacing);
		G.OutlineSettings = FFontOutlineSettings(FMath::Clamp(FMath::RoundToInt(Size * S * 0.09f), 1, 5), FLinearColor(C.R, C.G, C.B, C.A * GlowAmount * 0.45f));
		FCanvasTextItem Halo(P, T, G, FLinearColor(C.R, C.G, C.B, 0.f));
		Halo.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Halo);
	}
	FCanvasTextItem Item(P, T, Font(Size * S, Spacing), C);
	Item.BlendMode = SE_BLEND_Translucent;   // text of a runtime font may not be additive (the engine asserts)
	if (!bAdditive) { Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.55f * C.A), FVector2D(1.f, 1.f) * FMath::Max(1.f, S)); }
	Canvas->DrawItem(Item);
	return Dim / S;
}

void FAegisHolo::Icon(const FTexture* Texture, float X, float Y, float W, float H, const FLinearColor& Color, bool bAdd)
{
	if (!Texture) { return; }
	Flush();
	FCanvasTileItem Item(FVector2D(At.X + X * S, At.Y + Y * S), Texture, FVector2D(W, H) * S, Out(Color));
	Item.BlendMode = bAdd || bAdditive ? SE_BLEND_Additive : SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void FAegisHolo::Flush()
{
	if (Tris.IsEmpty() || !Canvas) { return; }
	FCanvasTriangleItem Item(Tris, GWhiteTexture);
	Item.BlendMode = bAdditive ? SE_BLEND_Additive : SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
	Tris.Reset();
}
