// GDD §21.12 HUD · FAegisHolo: drawing inside one tilted hologram panel. The panel is a plane in front of the camera; its matrix goes on the canvas
// transform stack, so bars and letters are projected by the GPU and stay sharp at every resolution (no render target).
// Shapes are convex polygons with a feathered edge: the canvas has no anti-aliasing and a tilted edge would show steps.

#pragma once

#include "CoreMinimal.h"
#include "CanvasItem.h"
#include "Fonts/SlateFontInfo.h"

class UCanvas;

struct FAegisHolo
{
	/** At = where the panel's own (0,0) lies on the screen (pixels), S = pixels per 1080p unit. */
	FAegisHolo(UCanvas* InCanvas, const FVector2D& InAt, float InS) : Canvas(InCanvas), At(InAt), S(InS) {}
	~FAegisHolo() { Flush(); }

	/** Yaw < 0: the left edge is nearer. Pitch > 0: the lower edge is nearer. Offset in pixels, Depth in pixels (+ = further away). */
	static FMatrix MakeMatrix(const UCanvas* Canvas, const FVector2D& Pivot, float Yaw, float Pitch, float Roll, const FVector2D& Offset, float Depth);

	// Positions and sizes are 1080p units relative to At; y goes down.
	void Poly(TConstArrayView<FVector2D> Points, TConstArrayView<FLinearColor> Colors, float Feather = 1.f);
	void Poly(TConstArrayView<FVector2D> Points, const FLinearColor& Color, float Feather = 1.f) { Poly(Points, MakeArrayView(&Color, 1), Feather); }
	void Rect(float X, float Y, float W, float H, const FLinearColor& Color, float Feather = 1.f);
	/** Leaning box: the top edge is moved by Slant. */
	void Slab(float X, float Y, float W, float H, float Slant, const FLinearColor& Color, float Feather = 1.f);
	/** Two colours: left / right. */
	void SlabFade(float X, float Y, float W, float H, float Slant, const FLinearColor& Left, const FLinearColor& Right, float Feather = 1.f);
	void Line(const FVector2D& A, const FVector2D& B, float Thick, const FLinearColor& From, const FLinearColor& To);
	void Line(const FVector2D& A, const FVector2D& B, float Thick, const FLinearColor& Color) { Line(A, B, Thick, Color, Color); }
	/** Ring part; degrees, 0 = down, + = to the right (as AAegisHUD::DrawArc). */
	void Arc(const FVector2D& Centre, float Radius, float FromDeg, float ToDeg, float Thick, const FLinearColor& Color);
	/** Light around a shape: the same shape with a wide soft edge, added to the picture. */
	void Glow(TConstArrayView<FVector2D> Points, const FLinearColor& Color, float Width);
	/** Align 0 left, 1 centre, 2 right; Y = top of the letters. Returns the size (1080p units). */
	FVector2D Text(const FString& Str, float Size, float X, float Y, const FLinearColor& Color, int32 Align = 0, float Spacing = 0.f, float GlowAmount = 0.35f);
	void Icon(const FTexture* Texture, float X, float Y, float W, float H, const FLinearColor& Color, bool bAdditive = false);
	static FVector2D Measure(const FString& Str, float SizePx, float Spacing);
	static FSlateFontInfo Font(float SizePx, float Spacing = 0.f);
	void Flush();

	UCanvas* Canvas;
	FVector2D At;
	float S;
	/** Multiplies every colour (colour ghosts of a hit, fades). */
	FLinearColor Tint = FLinearColor::White;
	bool bAdditive = false;
	/** Slight curve of the panel: the middle of a BendWidth long row is lifted by Bend. */
	float Bend = 0.f, BendWidth = 0.f;

private:
	FVector2D Map(const FVector2D& P) const;
	FLinearColor Out(const FLinearColor& C) const;
	void Tri(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& CA, const FLinearColor& CB, const FLinearColor& CC);
	TArray<FCanvasUVTri> Tris;
};
