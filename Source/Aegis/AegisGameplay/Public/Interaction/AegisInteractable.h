// GDD §4.1 E "interact (hold)" (IA_Interact) · IAegisInteractable: anything the player can use by holding E while
// looking at it (fuse boxes now; workbenches later). The player traces from the camera (DA_CombatTuning.InteractRange).

#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "AegisInteractable.generated.h"

class AAegisPlayerCharacter;

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UAegisInteractable : public UInterface
{
	GENERATED_BODY()
};

class AEGISGAMEPLAY_API IAegisInteractable
{
	GENERATED_BODY()

public:
	virtual bool CanInteract(const AAegisPlayerCharacter* Player) const { return true; }
	/** Seconds E must be held. */
	virtual float GetInteractHoldTime(const AAegisPlayerCharacter* Player) const { return 0.f; }
	/** Player-facing action name for the HUD prompt ("Lights off"). */
	virtual FText GetInteractPrompt(const AAegisPlayerCharacter* Player) const { return FText::GetEmpty(); }
	virtual void Interact(AAegisPlayerCharacter* Player) = 0;
};
