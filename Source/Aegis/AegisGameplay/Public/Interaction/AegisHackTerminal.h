// GDD §4.13 Hack points · AAegisHackTerminal: Emre walks to it and hacks (door, laser, data); it pauses while enemies fight near it (the player protects him).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisHackTerminal.generated.h"

class UBoxComponent;
class AAegisCompanion;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisHackDoneSignature);

UCLASS()
class AEGISGAMEPLAY_API AAegisHackTerminal : public AActor
{
	GENERATED_BODY()

public:
	AAegisHackTerminal();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Hack", meta = (ClampMin = "0.1", Units = "s")) float HackSeconds = 6.f;
	/** Radius around the terminal where living enemies in Combat stop the hack. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Hack", meta = (ClampMin = "0", Units = "cm")) float ProtectRadius = 1500.f;
	/** Emre starts walking here once the player is within this range. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Hack", meta = (ClampMin = "0", Units = "cm")) float CallRadius = 1800.f;
	/** Doors / lasers listen to this. */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Hack") FAegisHackDoneSignature OnHacked;
	UFUNCTION(BlueprintPure, Category = "Aegis|Hack") bool IsDone() const { return bDone; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Hack") float GetProgress() const { return FMath::Clamp(Progress / HackSeconds, 0.f, 1.f); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Hack") bool IsBlocked() const { return bBlocked; }

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	TWeakObjectPtr<AAegisCompanion> Hacker;
	float Progress = 0.f;
	bool bDone = false;
	bool bBlocked = false;
	bool bAnnounced = false;
	double NextMoveOrder = 0.0;
};
