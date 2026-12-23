// GDD §12 Menus · shared look of the front end (main menu, pause, settings, loading): Aegis palette from docs/art/ART_DIRECTION.md §2,
// condensed technical font, menu sounds. Slate only, no assets needed (sounds are optional and loaded by path).

#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Styling/SlateColor.h"

class USoundBase;
class UObject;

namespace AegisUI
{
	// ---------- Palette (ART_DIRECTION §2: Aegis graphite / gunmetal / ice blue; Ch1 red-orange as the warm accent) ----------
	inline const FLinearColor Graphite    = FLinearColor::FromSRGBColor(FColor(0x2B, 0x2F, 0x33));
	inline const FLinearColor Gunmetal    = FLinearColor::FromSRGBColor(FColor(0x4A, 0x50, 0x58));
	inline const FLinearColor Ink         = FLinearColor::FromSRGBColor(FColor(0x07, 0x09, 0x0C));
	inline const FLinearColor IceBlue     = FLinearColor::FromSRGBColor(FColor(0x5C, 0xC8, 0xFF));
	inline const FLinearColor IceBlueDim  = FLinearColor::FromSRGBColor(FColor(0x2A, 0x6E, 0x94));
	inline const FLinearColor Text        = FLinearColor::FromSRGBColor(FColor(0xE6, 0xEC, 0xF2));
	inline const FLinearColor TextDim     = FLinearColor::FromSRGBColor(FColor(0x8A, 0x95, 0xA1));
	inline const FLinearColor TextOff     = FLinearColor::FromSRGBColor(FColor(0x4C, 0x55, 0x5E));
	inline const FLinearColor Warning     = FLinearColor::FromSRGBColor(FColor(0xFF, 0x6A, 0x2B));
	inline const FLinearColor Danger      = FLinearColor::FromSRGBColor(FColor(0xFF, 0x3B, 0x4E));

	inline FLinearColor WithAlpha(const FLinearColor& C, float A) { return FLinearColor(C.R, C.G, C.B, A); }

	// ---------- Fonts ----------
	/** Rajdhani (SIL OFL, Tools/Content/setup_ui_font.py): faces Bold, SemiBold, Medium. Null when the assets are missing. */
	class UFont* HudFont();
	/** HudFont Bold, or Roboto Bold Condensed without it: titles, buttons, the whole HUD. */
	FSlateFontInfo Heading(float Size, float LetterSpacing = 0.f);
	/** Roboto Regular / Light: body text. */
	FSlateFontInfo Body(float Size);
	FSlateFontInfo Light(float Size);
	/** Mono: boot lines, technical labels. */
	FSlateFontInfo Mono(float Size);

	// ---------- Sounds (optional assets in /Game/Aegis/Audio/UI; silent when missing) ----------
	enum class ESound : uint8 { Hover, Select, Back, Change, Start, Boot };
	void PlaySound(const UObject* WorldContext, ESound Sound);
	USoundBase* GetSound(ESound Sound);

	/** Seconds since the app started (menu animations keep running while the game is paused). */
	double Now();
}
