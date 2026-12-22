// GDD §7.3 kum havuzu · AAegisQuicksand: sand that runs into a turning drill. Within PullRadius it drags everybody on the ground to the
// middle; a jump, a slide or a dash gets out. The drill hurts and throws the player out, enemies do not come back.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisQuicksand.generated.h"

class UAegisTempleData;
class UAudioComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

UCLASS()
class AEGISGAMEPLAY_API AAegisQuicksand : public AActor
{
	GENERATED_BODY()

public:
	AAegisQuicksand();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Quicksand") TObjectPtr<UAegisTempleData> Data;
	/** 0 = the data's PullRadius. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Quicksand", meta = (Units = "cm")) float Radius = 0.f;
	/** Enemies plan their way round this circle (0 = they walk straight in). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Quicksand", meta = (Units = "cm")) float NavAvoidRadius = 0.f;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Quicksand") TObjectPtr<class UCapsuleComponent> NavCore;
	/** Off: calm sand (the drill stands still). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Quicksand") bool bRunning = true;
	/** The funnel of sand (walkable). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Quicksand") TObjectPtr<UStaticMeshComponent> Sand;
	/** The drill in the middle: turns, no collision (the core does the hurting). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Quicksand") TObjectPtr<UStaticMeshComponent> Drill;

	UFUNCTION(BlueprintPure, Category = "Aegis|Quicksand") float GetPullRadius() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Quicksand") bool IsPullingPlayer() const { return bPulling; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Quicksand") int32 GetCoreHits() const { return CoreHits; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Quicksand") int32 GetEnemiesSwallowed() const { return Swallowed; }
	/** Pull on somebody standing here. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Quicksand") FVector GetPullAt(FVector Feet) const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Quicksand") void SetRunning(bool bOn);

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Quicksand") TObjectPtr<UAudioComponent> Hum;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SandMID;
	bool bPulling = false;
	int32 CoreHits = 0;
	int32 Swallowed = 0;
	double NextCoreHit = 0.0;
	float Spin = 0.f;
	float Flow = 0.f;
};
