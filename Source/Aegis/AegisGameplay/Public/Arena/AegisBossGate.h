// AAegisBossGate: the room of a boss (or of the twins). When one of Bosses starts to fight the Entry doors close; when all are dead every
// door opens, the pickup comes out and the lift may ride. Two bosses with the twin flag are linked here.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisBossGate.generated.h"

class AAegisArenaDoor;
class AAegisElevator;
class AAegisEnemyBase;
class AAegisStoryTrigger;
class AAegisWeaponPickup;

UCLASS()
class AEGISGAMEPLAY_API AAegisBossGate : public AActor
{
	GENERATED_BODY()

public:
	AAegisBossGate();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Boss") TArray<TObjectPtr<AAegisEnemyBase>> Bosses;
	/** Open until the fight starts, open again after it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Boss") TArray<TObjectPtr<AAegisArenaDoor>> Entry;
	/** Closed until the fight is won. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Boss") TArray<TObjectPtr<AAegisArenaDoor>> Exit;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Boss") TObjectPtr<AAegisWeaponPickup> Reward;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Boss") TObjectPtr<AAegisElevator> Lift;

	/** Ambush: the bosses are not there until this has been said to the end; then they drop in and the entry closes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Boss") TObjectPtr<AAegisStoryTrigger> AmbushAfter;

	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsWon() const { return bWon; }

private:
	bool bLinked = false, bWaiting = false, bFight = false, bWon = false;
};
