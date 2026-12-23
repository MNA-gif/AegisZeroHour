// GDD §7.3 Ganimet · AAegisVault: the locked prototype crate of the dig. When the way is free Emre walks up to it and opens it; the
// HL-07 Vektor rises out of it. Works without Emre too (it opens by itself then).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisVault.generated.h"

class AAegisDrillPit;
class AAegisWeaponPickup;
class UPointLightComponent;
class USoundBase;
class UStaticMeshComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisVault : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return Opened >= 1.f ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override { bStarted = bWorking = true; Working = LockSeconds; Opened = 1.f; Lid->SetRelativeRotation(FRotator(0.f, 0.f, -OpenAngle)); SetActorTickEnabled(false); }

	AAegisVault();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Vault") TObjectPtr<UStaticMeshComponent> Crate;
	/** Turns round its origin (the back edge). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Vault") TObjectPtr<UStaticMeshComponent> Lid;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Vault") TObjectPtr<UPointLightComponent> Inside;
	/** Waits until this fight is over (null = no wait). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault") TObjectPtr<AAegisDrillPit> Pit;
	/** Mode Locked: comes out when the lid is open. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault") TObjectPtr<AAegisWeaponPickup> Pickup;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault", meta = (Units = "cm")) float StartDistance = 900.f;
	/** Emre works on the lock this long. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault", meta = (Units = "s")) float LockSeconds = 2.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault", meta = (Units = "s")) float OpenSeconds = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault", meta = (Units = "deg")) float OpenAngle = 104.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault") FText EmreLine;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault") TObjectPtr<USoundBase> LockSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Vault") TObjectPtr<USoundBase> OpenSound;

	UFUNCTION(BlueprintPure, Category = "Aegis|Vault") bool IsOpen() const { return Opened >= 1.f; }

private:
	float Waited = 0.f;
	float Working = 0.f;
	float Opened = 0.f;
	bool bStarted = false;
	bool bWorking = false;
};
