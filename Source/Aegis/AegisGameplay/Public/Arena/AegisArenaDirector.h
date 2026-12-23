// GDD §14.3 AAegisArenaDirector (arena lock, wave budget, spawn points), GDD §5.2 AI Director, GDD §4.15 checkpoints, GDD §5.1 Elite limit
// The player walks into StartVolume -> doors close -> waves of role points are sent in groups from spawn points out of
// the player's sight, never more than MaxAliveEnemies at once -> after the last wave the doors open.
// aegis.Arena.Skip ends every active arena (GDD §14.6). Numbers: DA_Arena_* (UAegisArenaData).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisArenaData.h"
#include "Data/AegisProgress.h"
#include "AegisArenaDirector.generated.h"

class UBoxComponent;
class UAegisArenaData;
class AAegisArenaSpawnPoint;
class AAegisArenaDoor;
class AAegisEnemyBase;

UENUM(BlueprintType)
enum class EAegisArenaState : uint8
{
	Idle,
	Active,
	Cleared
};

/** One spawn, kept for tests and the debug log. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisArenaSpawnRecord
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Arena") int32 Wave = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Arena") int32 SpawnPointIndex = -1;
	UPROPERTY(BlueprintReadOnly, Category = "Arena") float DistanceToPlayer = 0.f;
	/** The point was inside the player's view at spawn time (only when no hidden point existed). */
	UPROPERTY(BlueprintReadOnly, Category = "Arena") bool bVisibleToPlayer = false;
	UPROPERTY(BlueprintReadOnly, Category = "Arena") int32 AliveAfterSpawn = 0;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisArenaEventSignature);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisArenaWaveSignature, int32, WaveIndex);

UCLASS()
class AEGISGAMEPLAY_API AAegisArenaDirector : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return State == EAegisArenaState::Cleared ? 1 : State == EAegisArenaState::Active ? 10 + FMath::Max(0, WaveIndex) : 0; }
	virtual void RestoreProgressState(int32 NewState) override;

	AAegisArenaDirector();

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Arena") void StartArena();
	/** Ends the arena: doors open. bSkipped removes the living arena enemies (aegis.Arena.Skip). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Arena") void FinishArena(bool bSkipped);
	/** Back to Idle: arena enemies removed, doors to their start state (retry from the arena-start checkpoint, tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Arena") void ResetArena();

	/** aegis.Arena.Skip: finishes every active arena in the world; returns how many. */
	static int32 SkipActiveArenas(UWorld* World);

	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") EAegisArenaState GetState() const { return State; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") int32 GetCurrentWave() const { return WaveIndex; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") int32 GetWaveCount() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") int32 GetAliveCount() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") int32 GetAlivePoints() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") int32 GetWaveSpentPoints() const { return WaveSpentPoints; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") int32 GetMaxAliveSeen() const { return MaxAliveSeen; }
	/** Elites this arena sent in the current attempt (GDD §5.1: at most MaxElitesPerChapter for all arenas of a level). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") int32 GetEliteSpawns() const { return EliteSpawns; }
	/** Elites sent by all arena directors in this world (= this chapter). */
	static int32 CountEliteSpawns(const UWorld* World);
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") TArray<FAegisArenaSpawnRecord> GetSpawnRecords() const { return SpawnRecords; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") TArray<AAegisEnemyBase*> GetAliveEnemies() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") const UAegisArenaData* GetArenaData() const { return ArenaData; }
	/** Is this point inside the local player's view cone with a clear line of sight? */
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") bool IsPointVisibleToPlayer(FVector FloorLocation) const;
	/** Enemies taken out of a dead end (GDD §21.2). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") int32 GetRescuedCount() const { return Rescued; }

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Arena") FAegisArenaEventSignature OnArenaStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Arena") FAegisArenaWaveSignature OnWaveStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Arena") FAegisArenaEventSignature OnArenaCleared;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Arena") TObjectPtr<UAegisArenaData> ArenaData;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Arena") TArray<TObjectPtr<AAegisArenaSpawnPoint>> SpawnPoints;
	/** Every door of the arena: all close at the start, all open at the end. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Arena") TArray<TObjectPtr<AAegisArenaDoor>> Doors;

protected:
	int32 ScaledBudget(const FAegisArenaWave& Wave) const;
	virtual void BeginPlay() override;

	UFUNCTION() void HandleStartOverlap(UPrimitiveComponent* OverlappedComp, AActor* Other, UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex, bool bFromSweep, const FHitResult& Sweep);

	void BeginWave(int32 Index);
	void RemoveAliveEnemies();
	void PruneDead();
	bool TrySpawnOne();
	/** GDD §21.2: a place on the floor out of the player's sight from which he can be reached. Index = spawn point, -1 = a free place nearby. */
	bool FindSpawnSpot(const AAegisEnemyBase* Kind, FVector& OutFloor, int32& OutIndex, bool& bOutVisible, float& OutDistance, bool& bOutDrop);
	bool CanReachPlayer(const FVector& Floor) const;
	bool HasRoom(const AAegisEnemyBase* Kind, const FVector& Floor) const;
	void RescueLostEnemies();
	bool GetPlayerView(FVector& OutLocation, FRotator& OutRotation) const;
	const struct FAegisArenaWave* GetWave() const;

	/** The player entering this box starts the arena. */
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Arena") TObjectPtr<UBoxComponent> StartVolume;

private:
	TArray<TWeakObjectPtr<AAegisEnemyBase>> Alive;
	TArray<FAegisArenaSpawnRecord> SpawnRecords;
	EAegisArenaState State = EAegisArenaState::Idle;
	int32 WaveIndex = -1;
	int32 WaveSpentPoints = 0;
	int32 GroupSpentPoints = 0;
	int32 EnemyCursor = 0;
	int32 MaxAliveSeen = 0;
	int32 EliteSpawns = 0;
	bool bSendingGroup = false;
	double NextSpawnTime = 0.0;
	double NextGroupTime = 0.0;
	double NoSpotSince = -1.0;
	double NextLostCheck = 0.0;
	struct FLost { FVector At = FVector::ZeroVector; float Seconds = 0.f; };
	TMap<TWeakObjectPtr<AAegisEnemyBase>, FLost> Lost;
	int32 Rescued = 0;
	bool IsPlayerInReach() const;
	bool IsOvertaken() const;
	double ActivatedTime = 0.0;
public:
	/** Not in GDD (Karahan 21.12.2026): true while the player is too far away and no group is sent. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") bool IsLeashed() const { return State == EAegisArenaState::Active && (!IsPlayerInReach() || IsOvertaken()); }
private:
	double WaveStartTime = 0.0;
	FRandomStream Stream;
};
