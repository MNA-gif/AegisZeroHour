// GDD §14.6 Debug and test support · UAegisTestLibrary

#include "Debug/AegisTestLibrary.h"
#include "Environment/AegisShotFX.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"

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

void UAegisTestLibrary::HoldKeyForTest(APlayerController* PC, FKey Key, bool bDown)
{
	if (PC) { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f)); }
}

int32 UAegisTestLibrary::PlayShotFXForTest(UObject* WorldContext, FName Kind, FName Name, FVector At, FVector Dir, float Radius)
{
	UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::LogAndReturnNull) : nullptr;
	if (!World) { return 0; }
	const FVector N = Dir.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	if (Kind == TEXT("Surface")) { return AegisShotFX::ImpactOn(World, Name, At, N, -N); }
	if (Kind == TEXT("Muzzle")) { return AegisShotFX::Muzzle(World, Name, At, N) + AegisShotFX::Tracer(World, Name, At, At + N * 3000.f); }
	return AegisShotFX::Burst(World, Name, At, N, Radius);
}
