// GDD §7.2 Asansör şaftı · AAegisElevator: a freight platform that rides down the shaft once the player steps on it
// (the ambush waits at the bottom). It stays down; the ledges along the shaft wall are the way back up.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisElevator.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UAudioComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisElevator : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bArrived ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override;

	AAegisElevator();
	virtual void Tick(float DeltaSeconds) override;

	/** Platform size (cm): X, Y and thickness. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Elevator") FVector Size = FVector(800.f, 800.f, 40.f);
	/** How far down it goes (the actor starts at the top). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Elevator", meta = (Units = "cm")) float Travel = 2400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Elevator", meta = (Units = "s")) float RideSeconds = 14.f;
	/** Wait after the player steps on (so he can look around before the drop). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Elevator", meta = (Units = "s")) float StartDelay = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Elevator") TObjectPtr<UMaterialInterface> PlatformMaterial;
	/** Own cabin model, its floor at z = 0 (then Size only sets the step-on area). Negative Travel = it rides up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Elevator") TObjectPtr<UStaticMesh> CabinMesh;
	/** It does not start while this is on (boss gate). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Elevator") bool bLocked = false;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Elevator") void StartRide();
	UFUNCTION(BlueprintPure, Category = "Aegis|Elevator") bool IsMoving() const { return bMoving; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Elevator") bool HasArrived() const { return bArrived; }
	/** 0 at the top .. 1 at the bottom. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Elevator") float GetProgress() const { return Progress; }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Elevator") TObjectPtr<UStaticMeshComponent> Platform;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Elevator") TObjectPtr<UBoxComponent> StepOn;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Elevator") TObjectPtr<UAudioComponent> Hum;

private:
	FVector TopLocation = FVector::ZeroVector;
	double StartAt = -1.0;
	float Progress = 0.f;
	bool bMoving = false;
	bool bArrived = false;
};
