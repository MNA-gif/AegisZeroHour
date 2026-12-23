// GDD §6.1 Silah edinme / §7.1-7.2 Ganimet · AAegisWeaponPickup: a weapon on a stand that the player takes by walking
// into it (GDD: Breacher from Malik, Kodiak from Frost's armory). Modes:
//  - Placed: visible from the start.
//  - AfterBoss: hidden until RewardBoss is dead, then it rises with a light.
//  - StartKit: invisible; at the level start it gives the weapon if the player does not have it yet (a chapter played
//    from the menu / PIE without the previous chapter's carry-over still gets that chapter's main weapon).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisWeaponPickup.generated.h"

class UAegisWeaponData;
class AAegisEnemyBase;
class UBoxComponent;
class UStaticMeshComponent;
class UPointLightComponent;

UENUM(BlueprintType)
enum class EAegisWeaponPickupMode : uint8
{
	Placed,
	AfterBoss,
	StartKit,
	Locked      // hidden until somebody calls Unlock (the prototype vault of Chapter 3)
};

UCLASS()
class AEGISGAMEPLAY_API AAegisWeaponPickup : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bTaken ? 1 : (bAvailable && Mode != EAegisWeaponPickupMode::Placed) ? 2 : 0; }
	virtual void RestoreProgressState(int32 State) override { if (State == 2) { Unlock(); } else { bTaken = true; SetAvailable(false); } }

	AAegisWeaponPickup();
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|WeaponPickup") TObjectPtr<UAegisWeaponData> Weapon;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|WeaponPickup") EAegisWeaponPickupMode Mode = EAegisWeaponPickupMode::Placed;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|WeaponPickup") TObjectPtr<AAegisEnemyBase> RewardBoss;
	/** Emre / Valkyrie line when taken (GDD §7.2: "Abi, şuna bak!"). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|WeaponPickup") FName LineSpeaker;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|WeaponPickup") FText Line;

	UFUNCTION(BlueprintCallable, Category = "Aegis|WeaponPickup") bool GiveTo(APawn* Pawn);
	/** Mode Locked: it comes out now. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|WeaponPickup") void Unlock() { if (!bTaken && !bAvailable) { SetAvailable(true); Rise = 0.f; } }
	UFUNCTION(BlueprintPure, Category = "Aegis|WeaponPickup") bool IsAvailable() const { return bAvailable && !bTaken; }
	UFUNCTION(BlueprintPure, Category = "Aegis|WeaponPickup") bool IsTaken() const { return bTaken; }

protected:
	virtual void BeginPlay() override;
	void SetAvailable(bool bOn);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|WeaponPickup") TObjectPtr<UBoxComponent> Trigger;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|WeaponPickup") TObjectPtr<UStaticMeshComponent> Stand;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|WeaponPickup") TObjectPtr<UStaticMeshComponent> Model;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|WeaponPickup") TObjectPtr<UPointLightComponent> Glow;

private:
	bool bAvailable = false;
	bool bTaken = false;
	bool bStartKitDone = false;
	float Spin = 0.f;
	float Rise = 0.f;
};
