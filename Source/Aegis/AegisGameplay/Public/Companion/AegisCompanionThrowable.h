// GDD §18.1 Emre companion 2.0 · AAegisCompanionThrowable: what Emre throws - a health pack or an ammo box to the player
// (§18.1.2), or the EMP grenade that clears the enemies off a downed player (§18.1.3). Flies on an arc with a glowing
// light and a spin, then calls back its thrower and removes itself.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisCompanionThrowable.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UStaticMesh;
class UMaterialInterface;

UENUM(BlueprintType)
enum class EAegisThrowKind : uint8
{
	HealthPack,
	AmmoBox,
	Emp
};

UCLASS(NotBlueprintable)
class AEGISGAMEPLAY_API AAegisCompanionThrowable : public AActor
{
	GENERATED_BODY()

public:
	AAegisCompanionThrowable();
	virtual void Tick(float DeltaSeconds) override;

	/** Starts the flight. Target (if set) is followed: the arc ends at TargetPointFn() at arrival time. */
	void Launch(EAegisThrowKind InKind, const FVector& From, const FVector& To, float InFlightTime, float InArc,
		UStaticMesh* Mesh, UMaterialInterface* Material, float Scale, const FLinearColor& Glow, TFunction<FVector()> InTargetFn,
		TFunction<void(AAegisCompanionThrowable*)> InOnArrive);

	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") EAegisThrowKind GetKind() const { return Kind; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") float GetFlightAlpha() const { return FlightTime > 0.f ? FMath::Clamp(Age / FlightTime, 0.f, 1.f) : 1.f; }

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;

private:
	EAegisThrowKind Kind = EAegisThrowKind::HealthPack;
	FVector Start = FVector::ZeroVector;
	FVector End = FVector::ZeroVector;
	float FlightTime = 0.5f;
	float Arc = 60.f;
	float Age = 0.f;
	FRotator Spin = FRotator::ZeroRotator;
	bool bArrived = false;
	TFunction<FVector()> TargetFn;
	TFunction<void(AAegisCompanionThrowable*)> OnArrive;
};
