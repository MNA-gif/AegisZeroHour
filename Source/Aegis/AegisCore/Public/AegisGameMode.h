// GDD §14.3 Core classes · game mode
// Pawn, controller and HUD classes are chosen in the Blueprint child (BP_AegisGameMode),
// so AegisCore does not depend on AegisGameplay or AegisUI.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "AegisGameMode.generated.h"

UCLASS(Abstract)
class AEGISCORE_API AAegisGameMode : public AGameModeBase
{
	GENERATED_BODY()
};
