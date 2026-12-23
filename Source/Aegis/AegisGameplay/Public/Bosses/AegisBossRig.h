// GDD §21.10 · AAegisBossRig: what belongs to one boss and moves by itself (wings, halo, sword, flight). UAegisBossComponent spawns it
// (UAegisBossData::RigClass) as soon as the boss has his body; it lives as long as he does. Story scenes talk to it with cues.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisBossRig.generated.h"

class AAegisEnemyBase;
class UAegisBossComponent;

UCLASS(Abstract, NotPlaceable)
class AEGISGAMEPLAY_API AAegisBossRig : public AActor
{
	GENERATED_BODY()

public:
	void Init(UAegisBossComponent* InComp, UDataAsset* InData);
	/** The rig of this boss (null: he has none). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") static AAegisBossRig* Of(const AActor* Boss);
	/** A word from the scene ("Grab", "Wings", ...), Seconds = how long it may take. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") virtual void Cue(FName Name, float Seconds) {}
	/** Up in the air and steered by the rig: the boss's own legs and brain wait. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") virtual bool IsAloft() const { return false; }
	/** His last fight is over: down, everything goes out. */
	virtual void EndFight() {}

protected:
	virtual void Setup(UDataAsset* InData) {}
	TWeakObjectPtr<AAegisEnemyBase> BossPawn;
	TWeakObjectPtr<UAegisBossComponent> Comp;
};
