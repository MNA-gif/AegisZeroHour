// GDD §14.1 · project-wide gameplay assets that world subsystems need (they cannot hold editor-set properties).
// Project Settings > Game > Aegis Gameplay; stored in Config/DefaultGame.ini.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "AegisGameplaySettings.generated.h"

class UAegisLootTuning;
class UAegisEconomyTuning;
class UAegisStyleTuning;
class UAegisDifficultyData;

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

	/** GDD §4.14: DA_StyleTuning used by UAegisStyleSubsystem. */
	UPROPERTY(Config, EditAnywhere, Category = "Style")
	TSoftObjectPtr<UAegisStyleTuning> StyleTuning = TSoftObjectPtr<UAegisStyleTuning>(FSoftObjectPath(TEXT("/Game/Aegis/Data/DA_StyleTuning.DA_StyleTuning")));

	/** GDD §13: line text -> voice recording, played by UAegisSubtitleSubsystem (kept under /Game/Aegis/Audio, which is always cooked). */
	UPROPERTY(Config, EditAnywhere, Category = "Voice")
	TSoftObjectPtr<class UAegisVoiceTable> VoiceTable = TSoftObjectPtr<UAegisVoiceTable>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/VO/DA_VoiceTable.DA_VoiceTable")));

	/** GDD §21.12: muzzle flashes, impacts and bursts (AegisShotFX). */
	UPROPERTY(Config, EditAnywhere, Category = "Effects")
	TSoftObjectPtr<class UAegisShotFXData> ShotFX = TSoftObjectPtr<UAegisShotFXData>(FSoftObjectPath(TEXT("/Game/Aegis/Data/DA_ShotFX.DA_ShotFX")));

	/** GDD §4.15: the four difficulty assets (Novice, Operator, Valkyrie, Zero Hour) in this order. */
	UPROPERTY(Config, EditAnywhere, Category = "Difficulty")
	TArray<TSoftObjectPtr<UAegisDifficultyData>> Difficulties = {
		TSoftObjectPtr<UAegisDifficultyData>(FSoftObjectPath(TEXT("/Game/Aegis/Data/Difficulty/DA_Difficulty_Novice.DA_Difficulty_Novice"))),
		TSoftObjectPtr<UAegisDifficultyData>(FSoftObjectPath(TEXT("/Game/Aegis/Data/Difficulty/DA_Difficulty_Operator.DA_Difficulty_Operator"))),
		TSoftObjectPtr<UAegisDifficultyData>(FSoftObjectPath(TEXT("/Game/Aegis/Data/Difficulty/DA_Difficulty_Valkyrie.DA_Difficulty_Valkyrie"))),
		TSoftObjectPtr<UAegisDifficultyData>(FSoftObjectPath(TEXT("/Game/Aegis/Data/Difficulty/DA_Difficulty_ZeroHour.DA_Difficulty_ZeroHour")))
	};
};
