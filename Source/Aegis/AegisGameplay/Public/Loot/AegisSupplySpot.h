// GDD §4.7 · a place where one pickup lies: ammo and Bio-Gel for fights that have no enemies to drop them (Rourke Haddad's pit),
// or a gift on the way. Not in GDD (Karahan 22.12.2026): without it a player could reach a boss with no ammo at all.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisLootTuning.h"
#include "AegisSupplySpot.generated.h"

class AAegisPickup;
class UStaticMeshComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisSupplySpot : public AActor
{
	GENERATED_BODY()

public:
	AAegisSupplySpot();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Loot") EAegisLootType Type = EAegisLootType::AmmoUniversal;
	/** Seconds until the next one lies there after it was taken; 0 = only one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Loot", meta = (ClampMin = "0", Units = "s")) float RespawnSeconds = 0.f;
	/** Nothing is spawned before the player is this near. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Loot", meta = (ClampMin = "0", Units = "cm")) float ActiveRange = 6000.f;

	/** Not in GDD (Emrecan 22.12.2026): an ammunition crate that stands under the pickup (empty = the pickup lies on the floor). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Loot") TObjectPtr<UStaticMeshComponent> Crate;
	/** How high the pickup hangs over the floor on top of its normal hover height (the crate). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Loot", meta = (ClampMin = "0", Units = "cm")) float PickupHeight = 0.f;
	/** The light strips of the crate (material parameter Glow) while something lies there / while it is empty. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Loot", meta = (ClampMin = "0")) float CrateGlowFull = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Loot", meta = (ClampMin = "0")) float CrateGlowEmpty = 0.3f;

	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") bool HasPickup() const { return Pickup.IsValid(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") int32 GetGiven() const { return Given; }

protected:
	virtual void BeginPlay() override;

private:
	void Check();
	void SetCrateGlow(float Glow);

	TWeakObjectPtr<AAegisPickup> Pickup;
	FTimerHandle Timer;
	double NextAt = 0.0;
	int32 Given = 0;
	bool bLying = false;
};
