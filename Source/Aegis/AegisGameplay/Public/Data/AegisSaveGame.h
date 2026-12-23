// GDD §4.15 Save · UAegisSaveGame: what a slot holds (chapter, checkpoint, inventory, mods, resources, collectible ids, stats).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "AegisSaveGame.generated.h"

UCLASS()
class AEGISGAMEPLAY_API UAegisSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY(BlueprintReadWrite, Category = "Save") int32 Version = 1;
	UPROPERTY(BlueprintReadWrite, Category = "Save") FString Label;
	UPROPERTY(BlueprintReadWrite, Category = "Save") FDateTime SavedAt;

	// ---- Where ----
	UPROPERTY(BlueprintReadWrite, Category = "Save") FName ChapterMap;            // /Game/... map package name
	UPROPERTY(BlueprintReadWrite, Category = "Save") FName CheckpointId;
	UPROPERTY(BlueprintReadWrite, Category = "Save") FTransform CheckpointTransform;
	UPROPERTY(BlueprintReadWrite, Category = "Save") int32 Difficulty = 1;
	UPROPERTY(BlueprintReadWrite, Category = "Save") bool bGameFinished = false;
	/** GDD §21.1: what the chapter's placed actors had been through at this moment (actor name -> IAegisProgress state). */
	UPROPERTY() TMap<FName, int32> World;

	// ---- Player ----
	UPROPERTY(BlueprintReadWrite, Category = "Save") float Health = 100.f;
	UPROPERTY(BlueprintReadWrite, Category = "Save") float Armor = 100.f;
	UPROPERTY(BlueprintReadWrite, Category = "Save") TArray<FName> Weapons;      // weapon ids in slot order
	UPROPERTY(BlueprintReadWrite, Category = "Save") int32 KineticReserve = 0;
	UPROPERTY(BlueprintReadWrite, Category = "Save") int32 EnergyReserve = 0;

	// ---- Economy and mods ----
	UPROPERTY(BlueprintReadWrite, Category = "Save") TArray<int32> Units;         // Nano, Bio
	UPROPERTY(BlueprintReadWrite, Category = "Save") TArray<int32> Fragments;
	UPROPERTY(BlueprintReadWrite, Category = "Save") TArray<int32> FragmentsCollected;
	UPROPERTY(BlueprintReadWrite, Category = "Save") int32 StashesOpened = 0;
	UPROPERTY(BlueprintReadWrite, Category = "Save") TArray<FName> OpenedStashIds;
	UPROPERTY(BlueprintReadWrite, Category = "Save") TArray<FName> OwnedMods;
	UPROPERTY(BlueprintReadWrite, Category = "Save") TArray<FName> DisabledMods;
	UPROPERTY(BlueprintReadWrite, Category = "Save") TArray<FName> CollectedIntel;

	// ---- Stats ----
	UPROPERTY(BlueprintReadWrite, Category = "Save") float PlaySeconds = 0.f;
	UPROPERTY(BlueprintReadWrite, Category = "Save") int32 Kills = 0;
	UPROPERTY(BlueprintReadWrite, Category = "Save") int32 Alarms = 0;
};
