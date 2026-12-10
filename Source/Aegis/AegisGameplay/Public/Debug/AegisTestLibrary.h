// GDD §14.6 Debug and test support · helpers the PIE regression scripts (Tools/Tests) call from Python.
// Not gameplay: nothing in the game calls these.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AegisTestLibrary.generated.h"

UCLASS()
class AEGISGAMEPLAY_API UAegisTestLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Spawns an actor in the world of WorldContext (Python cannot spawn into the PIE world by itself). Always spawns. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Test", meta = (WorldContext = "WorldContext"))
	static AActor* SpawnActorForTest(UObject* WorldContext, TSubclassOf<AActor> ActorClass, FVector Location, FRotator Rotation);
};
