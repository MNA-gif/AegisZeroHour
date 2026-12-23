// GDD §21.9 KOLOS (Karahan 23.12.2026, was §7.3 "Matkap-Kolos") · the round pit in front of the cliff, and what the fight does with it:
// the way in closes, the scaffolds come down under the fists of the colossus, the way to the vault opens when it lies in the deep.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisDrillPit.generated.h"

class AAegisArenaDoor;
class AAegisEnemyBase;
class UStaticMeshComponent;

/** Three storeys of scaffold that can come down once. */
UCLASS()
class AEGISGAMEPLAY_API AAegisPitScaffold : public AActor
{
	GENERATED_BODY()

public:
	AAegisPitScaffold();
	virtual void Tick(float DeltaSeconds) override;

	/** From the ground up; each falls on its own. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Pit") TArray<TObjectPtr<UStaticMeshComponent>> Storeys;
	/** What lies there afterwards. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Pit") TObjectPtr<UStaticMeshComponent> Wreck;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit", meta = (Units = "cm")) float StoreyHeight = 340.f;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Pit") void Collapse();
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") bool IsDown() const { return bDown; }

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

private:
	bool bDown = false;
	float Age = 0.f;
	FRandomStream Rng;
	TArray<FRotator> Tilt;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisDrillPit : public AActor
{
	GENERATED_BODY()

public:
	/** The actor stands in the middle of the pit, on the floor. */
	AAegisDrillPit();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AAegisEnemyBase> Boss;
	/** Closes behind the player / opens after the end. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AAegisArenaDoor> EntryDoor;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AAegisArenaDoor> ExitDoor;

	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") bool IsOver() const { return bOver; }

private:
	bool bLocked = false, bOver = false;
};
