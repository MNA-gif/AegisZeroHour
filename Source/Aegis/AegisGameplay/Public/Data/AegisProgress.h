// GDD §21.1 Checkpoint and death · IAegisProgress: what a placed actor has to remember so that a reloaded level stands at the moment of
// the checkpoint again. One number per actor is enough: 0 = untouched, everything else is the actor's own business.

#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "AegisProgress.generated.h"

UINTERFACE(MinimalAPI)
class UAegisProgress : public UInterface { GENERATED_BODY() };

class IAegisProgress
{
	GENERATED_BODY()
public:
	/** 0 = as placed. Asked when a checkpoint is reached. */
	virtual int32 GetProgressState() const = 0;
	/** The level was loaded again: be in this state at once, without sounds, effects or events. */
	virtual void RestoreProgressState(int32 State) = 0;
};
