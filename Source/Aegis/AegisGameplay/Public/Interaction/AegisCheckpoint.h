// GDD §4.15 Checkpoint · AAegisCheckpoint: walk into it and the game saves (auto slot); death respawns here.
// Placed at the start and end of each arena, at every zone change and at the start of each boss fight.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisCheckpoint.generated.h"

class UBoxComponent;
class AAegisPlayerCharacter;

UCLASS()
class AEGISGAMEPLAY_API AAegisCheckpoint : public AActor
{
	GENERATED_BODY()

public:
	AAegisCheckpoint();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Checkpoint") FName CheckpointId;
	/** A chapter start checkpoint (the only kind used on Zero Hour). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Checkpoint") bool bChapterStart = false;
	/** Boss fight start (phase checkpoints are an accessibility option). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Checkpoint") bool bBossStart = false;
	UFUNCTION(BlueprintPure, Category = "Aegis|Checkpoint") bool IsActivated() const { return bActivated; }
	/** Activates it (used by the overlap and by tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Checkpoint") bool Activate(AAegisPlayerCharacter* Player);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Checkpoint") void ResetCheckpoint() { bActivated = false; }

protected:
	UFUNCTION() void HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Trigger;
	bool bActivated = false;
};
