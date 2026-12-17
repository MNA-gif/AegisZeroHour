// GDD §7.2 Kriyojenik Kapsül Salonu · AAegisNitrogenTank: a liquid nitrogen tank. Shot (or hit by a shock wave) it
// bursts: every enemy within FreezeRadius freezes for FreezeSeconds (UAegisFreezeComponent), the player inside the
// cloud is slowed (not frozen), and a white cloud rolls out and fades. A boss inside the burst loses his armor plates.

#pragma once

#include "CoreMinimal.h"
#include "Environment/AegisBreakableProp.h"
#include "AegisNitrogenTank.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisNitrogenTank : public AAegisBreakableProp
{
	GENERATED_BODY()

public:
	AAegisNitrogenTank();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Nitrogen", meta = (Units = "cm")) float FreezeRadius = 500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Nitrogen", meta = (Units = "s")) float FreezeSeconds = 4.f;
	/** GDD §7.2: the player in the cloud is slowed by half for 2 s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Nitrogen", meta = (ClampMin = "0.05", ClampMax = "1")) float PlayerSlowScale = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Nitrogen", meta = (Units = "s")) float PlayerSlowSeconds = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Nitrogen", meta = (Units = "s")) float CloudSeconds = 3.f;

	/** Bursts now (tests, scripted moments). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Nitrogen") void Burst();
	UFUNCTION(BlueprintPure, Category = "Aegis|Nitrogen") bool HasBurst() const { return bBurst; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Nitrogen") int32 GetLastFrozenCount() const { return LastFrozen; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Nitrogen") bool IsPlayerSlowed() const { return SlowUntil > 0.0; }

protected:
	virtual void BeginPlay() override;
	UFUNCTION() void HandleBroken(AAegisBreakableProp* Prop);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Nitrogen") TObjectPtr<UStaticMeshComponent> Cloud;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Nitrogen") TObjectPtr<UPointLightComponent> Glow;

private:
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> CloudMID;
	TWeakObjectPtr<APawn> SlowedPlayer;
	double BurstAt = -1.0;
	double SlowUntil = 0.0;
	int32 LastFrozen = 0;
	bool bBurst = false;
};
