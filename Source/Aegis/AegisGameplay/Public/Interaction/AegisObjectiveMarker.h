// GDD §13 Accessibility: target marker and wayfinding aid (off by default). AAegisObjectiveMarker: a placeable point the HUD points to.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisObjectiveMarker.generated.h"

UCLASS()
class AEGISGAMEPLAY_API AAegisObjectiveMarker : public AActor
{
	GENERATED_BODY()

public:
	AAegisObjectiveMarker();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Marker") FText Label;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Marker") bool bActive = true;
	UFUNCTION(BlueprintCallable, Category = "Marker") void SetMarkerActive(bool bInActive) { bActive = bInActive; }
	UFUNCTION(BlueprintPure, Category = "Marker") bool IsMarkerActive() const { return bActive; }
};
