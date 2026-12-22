// GDD §4.7 · a place where one pickup lies: ammo and Bio-Gel for fights that have no enemies to drop them (Rourke Haddad's pit),
// or a gift on the way. Not in GDD (Karahan 22.12.2026): without it a player could reach a boss with no ammo at all.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisLootTuning.h"
#include "AegisSupplySpot.generated.h"

class AAegisPickup;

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

	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") bool HasPickup() const { return Pickup.IsValid(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") int32 GetGiven() const { return Given; }

protected:
	virtual void BeginPlay() override;

private:
	void Check();

	TWeakObjectPtr<AAegisPickup> Pickup;
	FTimerHandle Timer;
	double NextAt = 0.0;
	int32 Given = 0;
	bool bLying = false;
};
