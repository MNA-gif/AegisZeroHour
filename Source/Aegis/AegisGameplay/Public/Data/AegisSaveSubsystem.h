// GDD §4.15 Save and checkpoints · UAegisSaveSubsystem: 3 manual slots + an auto slot, checkpoint respawn.
// Saved: chapter, checkpoint, inventory (weapons, ammo), mods, resources, collectible ids, stats, difficulty.

#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Data/AegisSaveGame.h"
#include "AegisSaveSubsystem.generated.h"

class AAegisPlayerCharacter;

USTRUCT(BlueprintType)
struct FAegisSaveSlotInfo
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly) bool bExists = false;
	UPROPERTY(BlueprintReadOnly) FString Label;
	UPROPERTY(BlueprintReadOnly) FName CheckpointId;
	UPROPERTY(BlueprintReadOnly) FDateTime SavedAt;
	UPROPERTY(BlueprintReadOnly) float PlaySeconds = 0.f;
};

UCLASS()
class AEGISGAMEPLAY_API UAegisSaveSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Save", meta = (WorldContext = "WorldContext"))
	static UAegisSaveSubsystem* Get(const UObject* WorldContext);

	static constexpr int32 ManualSlots = 3;
	static constexpr int32 AutoSlot = 3;   // slot 3 = the automatic save
	static FString SlotName(int32 Slot) { return Slot == AutoSlot ? TEXT("AegisAuto") : FString::Printf(TEXT("AegisSlot%d"), Slot); }

	/** Called by a checkpoint: remembers where to respawn and writes the auto save. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") void ActivateCheckpoint(FName CheckpointId, const FTransform& Where, bool bChapterStart, AAegisPlayerCharacter* Player);
	/** GDD §4.15: the accessibility option "boss phase checkpoints"; false when off or when the difficulty only saves at the chapter start. */
	/** GDD §18.2: remembers that this boss of this map was introduced; true when it already was (short cut then). */
	bool MarkBossIntroSeen(FName BossId);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") bool ActivateBossPhaseCheckpoint(FName BossId, int32 Phase, AAegisPlayerCharacter* Player);
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") FName GetCheckpointId() const { return CurrentCheckpoint; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") bool HasCheckpoint() const { return !CurrentCheckpoint.IsNone(); }

	/** Writes the world state to a slot (0..2 manual, 3 auto). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") bool SaveToSlot(int32 Slot, AAegisPlayerCharacter* Player);
	/** Reads a slot and applies it to the running game (mods, resources, difficulty, weapons) and puts the player at the checkpoint. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") bool LoadFromSlot(int32 Slot, AAegisPlayerCharacter* Player);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") bool DeleteSlot(int32 Slot);
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") FAegisSaveSlotInfo GetSlotInfo(int32 Slot) const;

	/** Death: back to the last checkpoint with full health, the state saved there. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") bool RespawnAtCheckpoint(AAegisPlayerCharacter* Player);
	/** GDD §21.1: loads the chapter again and puts it into the state it had at the last checkpoint (or at its start). False when there is nothing to go back to. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") bool ReloadLastCheckpoint();
	/** True from the call above until the player stands in the loaded level again (the screen stays black). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") bool IsReloading() const { return PendingRestore != nullptr; }
	/** Placed enemies killed in this level, for the next checkpoint. */
	void NoteEnemyDead(const AActor* Enemy);
	/** Number of actors the last restore put into a remembered state (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") int32 GetRestoredActors() const { return RestoredActors; }
	/** Wipes mods / economy for a new game. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") void NewGame();

	/** The chapter start is the only checkpoint on Zero Hour (GDD §4.15). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") bool IsCheckpointAllowed(bool bChapterStart) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") int32 GetDeaths() const { return Deaths; }

	/** Respawn automatically this long after death when a checkpoint exists (0 = never; tests and menus drive it). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Save") float AutoRespawnDelay = 3.f;
	/** Real time after death until the world stands still behind the death screen (the player is on the ground by then). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Save") float DeathFreezeDelay = 0.6f;
	/** Speed of the world between the last hit and that moment (the player's own fall keeps its speed). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Save") float DeathSlowdown = 0.05f;
	/** 0..1 of the way back to the checkpoint (the bar of the death screen). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") float GetRespawnProgress() const;

	UFUNCTION() void HandlePlayerDied();

	/** The player's BeginPlay (every level): binds the death handler, remembers the level start as the respawn point
	 *  when there is no checkpoint yet, drops a checkpoint left over from another map and applies a chapter carry-over. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") void BeginLevel(AAegisPlayerCharacter* Player);
	/** Chapter exit: weapons, ammo, health and armor go with the player into the next chapter's map. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") void CaptureCarryOver(AAegisPlayerCharacter* Player);
	UFUNCTION(BlueprintPure, Category = "Aegis|Save") bool HasCarryOver() const { return CarryOver != nullptr; }
	/** Death with no checkpoint in this map: back to where the level started (Emrecan 17.12.2026, review #1). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Save") bool RespawnAtLevelStart(AAegisPlayerCharacter* Player);

private:
	UAegisSaveGame* Capture(AAegisPlayerCharacter* Player) const;
	void Apply(const UAegisSaveGame* Data, AAegisPlayerCharacter* Player);
	void CaptureWorld(UAegisSaveGame* Data) const;
	void RestoreWorld(const UAegisSaveGame* Data);
	void FinishRestore(TWeakObjectPtr<AAegisPlayerCharacter> Player);
	UPROPERTY() TObjectPtr<UAegisSaveGame> PendingRestore;   // applied by the next level
	UPROPERTY() TObjectPtr<UAegisSaveGame> LevelStartState;  // before the first checkpoint: the chapter's start
	TSet<FName> DeadEnemies;
	int32 RestoredActors = 0;
	void BindPlayer(AAegisPlayerCharacter* Player);
	FName CurrentMap() const;

	FName CurrentCheckpoint;
	FTransform CheckpointTransform;
	FName CheckpointMap;
	FTransform LevelStartTransform;
	bool bHasLevelStart = false;
	UPROPERTY() TObjectPtr<UAegisSaveGame> CarryOver;   // set at a chapter exit, applied in the next map
	TWeakObjectPtr<AAegisPlayerCharacter> BoundPlayer;
	/** Runs in real time: the game is paused behind the death screen, so a world timer would never fire. */
	bool TickDeath(float DeltaSeconds);
	void EndDeath();
	FTSTicker::FDelegateHandle DeathTicker;
	float DeathClock = 0.f;
	bool bDeathPaused = false;
	bool bDeathSlow = false;
	UPROPERTY() TObjectPtr<UAegisSaveGame> CheckpointState;   // the state at the checkpoint (respawn restores it)
	int32 Deaths = 0;
	TSet<FName> SeenBossIntros;
};
