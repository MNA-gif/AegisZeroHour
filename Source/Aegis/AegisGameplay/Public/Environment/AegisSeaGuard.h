// GDD §18.2 Nobody falls into the sea · AAegisPawnBlocker (edge walls) + AAegisSeaGuard (safety net)
//  - AAegisPawnBlocker: an invisible wall along quay and pier edges. Stops pawns only: bullets, sight and gibs go through.
//  - AAegisSeaGuard: a box over the water. The player is put back on the last safe ground (10 damage, short black fade),
//    a boss on the nearest navmesh point, Emre next to the player; any other enemy drowns, so an arena can always end.
// Values are per placed actor. Placed by Tools/Env/place_sea_guard.py.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisSeaGuard.generated.h"

class UBoxComponent;
class AAegisPlayerCharacter;

UCLASS()
class AEGISGAMEPLAY_API AAegisPawnBlocker : public AActor
{
	GENERATED_BODY()

public:
	AAegisPawnBlocker();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis") TObjectPtr<UBoxComponent> Box;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisSeaGuard : public AActor
{
	GENERATED_BODY()

public:
	AAegisSeaGuard();
	virtual void Tick(float DeltaSeconds) override;

	/** A pawn whose centre is inside this box is in the water. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis") TObjectPtr<UBoxComponent> Water;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis", meta = (ClampMin = "0")) float PlayerDamage = 10.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis", meta = (ClampMin = "0", Units = "s")) float FadeTime = 0.6f;

	UFUNCTION(BlueprintPure, Category = "Aegis") int32 GetPlayerRescues() const { return PlayerRescues; }
	UFUNCTION(BlueprintPure, Category = "Aegis") int32 GetBossRescues() const { return BossRescues; }
	UFUNCTION(BlueprintPure, Category = "Aegis") int32 GetDrowned() const { return Drowned; }

private:
	bool IsInWater(const FVector& Where) const;
	/** Solid ground under the feet and 90 cm around: never put the player back on the very edge. */
	bool IsSafeGround(const AAegisPlayerCharacter* P) const;

	FVector LastSafe = FVector::ZeroVector;
	bool bHasSafe = false;
	float NextCheck = 0.f;
	int32 PlayerRescues = 0;
	int32 BossRescues = 0;
	int32 Drowned = 0;
};
