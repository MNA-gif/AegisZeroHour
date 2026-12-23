// GDD §21.12 cutscenes · FAegisHoldSkip (see header)

#include "Combat/AegisHoldSkip.h"

#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

namespace
{
	float ShownHeld = 0.f, ShownHint = 0.f;
	uint64 ShownFrame = 0;
}

bool FAegisHoldSkip::Tick(const APlayerController* PC, float DeltaSeconds)
{
	if (!PC) { return false; }
	const bool bHeld = PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom);
	Hint = bHeld || PC->IsInputKeyDown(EKeys::AnyKey) ? 2.5f : FMath::Max(0.f, Hint - DeltaSeconds);
	Held = bHeld ? Held + DeltaSeconds : 0.f;
	ShownHeld = FMath::Clamp(Held / HoldTime, 0.f, 1.f);
	ShownHint = FMath::Clamp(Hint, 0.f, 1.f);
	ShownFrame = GFrameCounter;
	if (Held < HoldTime) { return false; }
	Reset();
	return true;
}

bool FAegisHoldSkip::GetShown(float& OutHeld, float& OutHint)
{
	OutHeld = ShownHeld;
	OutHint = ShownHint;
	return ShownHint > 0.f && GFrameCounter - ShownFrame <= 1;
}
