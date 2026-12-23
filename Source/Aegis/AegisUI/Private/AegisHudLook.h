// GDD §21.12 HUD · the colours and curves every part of the HUD shares.

#pragma once

#include "CoreMinimal.h"

namespace AegisHudLook
{
	inline const FLinearColor Glass(0.004f, 0.010f, 0.016f, 1.f);
	inline FLinearColor Fade(const FLinearColor& C, float A) { return FLinearColor(C.R, C.G, C.B, C.A * A); }
	inline float Out3(float T) { T = FMath::Clamp(T, 0.f, 1.f); return 1.f - (1.f - T) * (1.f - T) * (1.f - T); }
	/** Glass that fades out to both sides of X = 0, with a line of light on its top (and lower) edge. */
	void Band(struct FAegisHolo& H, float Y, float HalfWidth, float Height, const FLinearColor& Accent, float Dark, bool bLowerLine = false);
	/** Box with two cut corners (top left, bottom right): glass, a fine edge, a thick bar on the left. */
	void CutBox(FAegisHolo& H, float X, float Y, float W, float Ht, float Cut, const FLinearColor& Accent, float Dark, float Edge = 0.6f);
}
