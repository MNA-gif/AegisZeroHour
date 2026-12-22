// GDD §10 Sound · footsteps: the shared step player (enemies, bosses, companion) and the player's own steps.
// Emrecan 22.12.2026: every step is heard, on the surface it lands on, at the moment the foot lands.

#pragma once

#include "CoreMinimal.h"
#include "Chaos/ChaosEngineInterface.h"
#include "Components/ActorComponent.h"
#include "AegisFootsteps.generated.h"

class ACharacter;
class UAegisCharacterMovementComponent;
class USkeletalMeshComponent;
class USoundAttenuation;
class USoundConcurrency;

/** Finds the moments the feet of an animated character are put down, from the pose itself. */
struct AEGISGAMEPLAY_API FAegisFootPlants
{
	/** Returns a bit per foot that landed this frame (1 left, 2 right); -1 when the mesh has no foot bones. */
	int32 Update(const USkeletalMeshComponent* Mesh, float DeltaSeconds);
	void Reset() { *this = FAegisFootPlants(); }

private:
	struct FFoot { float Low = 0.f; float High = 0.f; bool bUp = false; bool bKnown = false; };
	FFoot Feet[2];
};

/** One step in the world. */
struct FAegisStepParams
{
	float Volume = 1.f;
	float Pitch = 1.f;
	/** 0 = a person, 1 = a giant: the heavy layer grows, the surface goes deeper. */
	float Weight = 0.f;
	/** The player's own feet: not placed in the world, only slightly left / right. */
	bool bFirstPerson = false;
	float Side = 0.f;
	/** Landing on both feet instead of a step. */
	bool bLanding = false;
	USoundAttenuation* Attenuation = nullptr;
	USoundConcurrency* Concurrency = nullptr;
};

namespace AegisFootsteps
{
	/** Traces the ground under Feet, plays the step of that surface and returns the surface. */
	AEGISGAMEPLAY_API EPhysicalSurface PlayStep(const AActor* Walker, const FVector& Feet, const FAegisStepParams& Params);
}

/** The player's steps: a cadence that follows the real ground speed; the first-person rig bobs to the same clock. */
UCLASS(ClassGroup = (Aegis))
class AEGISGAMEPLAY_API UAegisPlayerFootstepComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisPlayerFootstepComponent();
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Walk clock in steps: a foot lands at every whole number. */
	double GetStepClock() const { return Clock; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Sound") int32 GetStepCount() const { return StepCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Sound") int32 GetLandCount() const { return LandCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Sound") int32 GetJumpCount() const { return JumpCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Sound") int32 GetLastSurface() const { return (int32)LastSurface.GetValue(); }
	/** Steps per second at the speed of this frame. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Sound") float GetStepRate() const { return Rate; }

private:
	UFUNCTION() void HandleJumped(int32 JumpIndex);
	UFUNCTION() void HandleLanded(float FallHeight, bool bShockwave);
	void Step(float Volume, float Pitch);
	FVector FeetLocation() const;
	const UAegisCharacterMovementComponent* GetMove() const;

	double Clock = 0.0;
	float Rate = 0.f;
	double LastStepTime = -100.0;
	bool bWasStepping = false;
	int32 StepCount = 0;
	int32 LandCount = 0;
	int32 JumpCount = 0;
	TEnumAsByte<EPhysicalSurface> LastSurface = SurfaceType_Default;
};
