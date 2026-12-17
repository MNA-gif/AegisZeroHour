// GDD §7.2 Türbin Galerisi · AAegisRotatingHazard: a turbine rotor whose blades sweep across the path between platforms.
// The player times a dash through the gap; a blade that catches him hurts and knocks him off (a fall is not death:
// he lands on the floor below and climbs back). Blades never block bullets or the navmesh.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisRotatingHazard.generated.h"

class UStaticMeshComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisRotatingHazard : public AActor
{
	GENERATED_BODY()

public:
	AAegisRotatingHazard();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine", meta = (ClampMin = "1", ClampMax = "8")) int32 BladeCount = 3;
	/** Hub centre to blade tip. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine", meta = (Units = "cm")) float BladeLength = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine", meta = (Units = "cm")) float BladeWidth = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine", meta = (Units = "cm")) float BladeThickness = 40.f;
	/** Degrees per second around the actor's X axis (the path runs along it). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine") float DegreesPerSecond = 55.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine") float StartAngle = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine") float HitDamage = 15.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine") float KnockSpeed = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Turbine") TObjectPtr<UMaterialInterface> BladeMaterial;

	UFUNCTION(BlueprintPure, Category = "Aegis|Turbine") float GetAngle() const { return Angle; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Turbine") int32 GetHits() const { return Hits; }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	void BuildBlades();
	void ApplyAngle();

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Turbine") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Turbine") TObjectPtr<USceneComponent> Rotor;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Turbine") TObjectPtr<UStaticMeshComponent> Hub;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Blades;

private:
	float Angle = 0.f;
	int32 Hits = 0;
	TMap<TWeakObjectPtr<AActor>, double> LastHit;
};
