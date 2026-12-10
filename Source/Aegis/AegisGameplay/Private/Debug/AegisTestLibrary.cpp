// GDD §14.6 Debug and test support · UAegisTestLibrary

#include "Debug/AegisTestLibrary.h"
#include "Engine/Engine.h"
#include "Engine/World.h"

AActor* UAegisTestLibrary::SpawnActorForTest(UObject* WorldContext, TSubclassOf<AActor> ActorClass, FVector Location, FRotator Rotation)
{
	UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::LogAndReturnNull) : nullptr;
	if (!World || !ActorClass)
	{
		return nullptr;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return World->SpawnActor<AActor>(ActorClass, Location, Rotation, Params);
}
