// GDD §5.2 AI Director (wave budget, role points, 14 alive), GDD §14.3 AAegisArenaDirector · DA_Arena_* (one per arena)

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameplayTagContainer.h"
#include "AegisArenaData.generated.h"

class AAegisEnemyBase;
class UAegisEnemyData;
class UMaterialInterface;

/** One wave: a point budget sent in groups. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisArenaWave
{
	GENERATED_BODY()

	/** Total role points of the wave (GDD §5.2 "dalga bütçesi"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wave", meta = (ClampMin = "1"))
	int32 Budget = 12;

	/** Points sent in one group. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wave", meta = (ClampMin = "1"))
	int32 GroupPoints = 8;

	/** A new group comes when the points on the field drop below this (GDD §5.2 "eşik"). Not in GDD (number). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wave", meta = (ClampMin = "0"))
	int32 RefillBelowPoints = 4;

	/** Enemy classes of this wave, used in turn. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wave")
	TArray<TSubclassOf<AAegisEnemyBase>> Enemies;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisArenaData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Enemy.Role.* -> points (GDD §5.2: Rusher 2, Support 3, Glass Cannon 3, Elite 8). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Director", meta = (Categories = "Enemy.Role"))
	TMap<FGameplayTag, int32> RolePoints;

	/** Points of an enemy whose role is missing in RolePoints. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Director", meta = (ClampMin = "1"))
	int32 DefaultRolePoints = 2;

	/** GDD §5.2: at most 14 enemies at once (8 in boss fights). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Director", meta = (ClampMin = "1"))
	int32 MaxAliveEnemies = 14;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Director")
	TArray<FAegisArenaWave> Waves;

	/** Seconds between two spawns of one group. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "s"))
	float SpawnInterval = 0.4f;

	/** Not in GDD (Karahan 21.12.2026): pause after a group has arrived before the next group of the same wave may come
	 *  (a wave comes in readable groups, not as a stream). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "s"))
	float GroupInterval = 4.f;

	/** Not in GDD (Karahan 21.12.2026): the arena sends no new group while the player is farther than this from its
	 *  start volume (an arena left behind does not keep feeding enemies into the next one). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "cm"))
	float LeashDistance = 4500.f;

	/** Pause between the doors locking and the first enemy. Short: locked doors with nothing happening feel broken. Not in GDD (Karahan 22.12.2026). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "s"))
	float FirstWaveDelay = 1.2f;

	/** The breather before each next wave. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "s"))
	float WaveStartDelay = 2.f;

	/** A spawn point closer than this to the player is not used. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "cm"))
	float MinSpawnDistance = 1200.f;

	/** Half angle of the player's view cone used for "out of sight" (GDD §5.2). Not in GDD (number). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", ClampMax = "180", Units = "deg"))
	float ViewHalfAngle = 65.f;

	/** Height above the spawn point used for the line-of-sight test (enemy chest). Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "cm"))
	float SightTestHeight = 120.f;

	/** GDD §21.2: a point in view may only be used from this far away. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "cm"))
	float VisibleSpawnDistance = 2500.f;

	/** GDD §21.2: with every point in view or cut off, wait this long for the player to look away; then the enemy jumps in from above. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "s"))
	float HiddenSpawnWait = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "cm"))
	float DropInHeight = 900.f;

	/** GDD §21.2: an enemy that neither sees nor reaches the player for this long comes in again somewhere else. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spawn", meta = (ClampMin = "0", Units = "s"))
	float LostEnemySeconds = 14.f;

	/** Door open / close time. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Doors", meta = (ClampMin = "0", Units = "s"))
	float DoorMoveTime = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Doors")
	TObjectPtr<UMaterialInterface> DoorMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Doors")
	FLinearColor DoorLockedColor = FLinearColor(1.f, 0.05f, 0.02f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Doors")
	FLinearColor DoorOpenColor = FLinearColor(0.05f, 1.f, 0.2f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Doors", meta = (ClampMin = "0"))
	float DoorGlow = 1.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Doors", meta = (ClampMin = "0"))
	float DoorLightIntensity = 3000.f;

	int32 GetPointsFor(TSubclassOf<AAegisEnemyBase> EnemyClass) const;

	/** Points of one enemy type (RolePoints of its director role, or DefaultRolePoints). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena")
	int32 GetPointsForData(const UAegisEnemyData* EnemyData) const;
};
