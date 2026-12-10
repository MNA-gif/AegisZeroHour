// GDD §14.1 · project-wide gameplay assets that world subsystems need (they cannot hold editor-set properties).
// Project Settings > Game > Aegis Gameplay; stored in Config/DefaultGame.ini.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "AegisGameplaySettings.generated.h"

class UAegisLootTuning;
class UAegisEconomyTuning;

UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Aegis Gameplay"))
class AEGISGAMEPLAY_API UAegisGameplaySettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	/** GDD §4.7: DA_LootTuning used by UAegisLootSubsystem. */
	UPROPERTY(Config, EditAnywhere, Category = "Loot")
	TSoftObjectPtr<UAegisLootTuning> LootTuning;

	/** GDD §4.12: DA_EconomyTuning used by UAegisEconomySubsystem and stashes. */
	UPROPERTY(Config, EditAnywhere, Category = "Economy")
	TSoftObjectPtr<UAegisEconomyTuning> EconomyTuning;
};
