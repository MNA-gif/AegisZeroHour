// GDD §5.2 AI Director spawn points ("belirlenmiş spawn noktaları") · placed in the level, listed on AAegisArenaDirector

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisArenaSpawnPoint.generated.h"

class UArrowComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisArenaSpawnPoint : public AActor
{
	GENERATED_BODY()

public:
	AAegisArenaSpawnPoint();

	/** Floor point; the enemy is spawned with its capsule above it. */
	FVector GetSpawnLocation() const { return GetActorLocation(); }

protected:
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Arena") TObjectPtr<UArrowComponent> Arrow;
};
