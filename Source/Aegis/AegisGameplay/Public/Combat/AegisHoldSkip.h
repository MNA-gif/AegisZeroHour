// GDD §21.12 cutscenes · FAegisHoldSkip: "hold jump to skip", the same in every scene. A scene ticks it while it may be skipped; the HUD draws
// the hint of the last scene that ticked. Any key brings the hint up.

#pragma once

#include "CoreMinimal.h"

class APlayerController;

struct AEGISGAMEPLAY_API FAegisHoldSkip
{
	/** True once, when the key was held long enough. */
	bool Tick(const APlayerController* PC, float DeltaSeconds);
	void Reset() { Held = Hint = 0.f; }

	/** HUD: 0..1 how far the hold is, 0..1 how clearly the hint shows. False = no scene that can be skipped. */
	static bool GetShown(float& OutHeld, float& OutHint);

	static constexpr float HoldTime = 0.9f;

private:
	float Held = 0.f, Hint = 0.f;
};
