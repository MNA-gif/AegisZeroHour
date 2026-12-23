// GDD §4.13 / §18.3 Hack points · AAegisHackTerminal: Emre walks to it and hacks (door, laser, data); it slows down while enemies
// fight near it (the player protects him), but never stops for good (21.12.2026: a boss sending guards held the Ch2 laser grid up for ever).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisHackTerminal.generated.h"

class UBoxComponent;
class AAegisCompanion;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisHackDoneSignature);

UCLASS()
class AEGISGAMEPLAY_API AAegisHackTerminal : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bDone ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override { bDone = bAnnounced = true; bHacking = false; Progress = HackSeconds; }

	AAegisHackTerminal();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Hack", meta = (ClampMin = "0.1", Units = "s")) float HackSeconds = 6.f;
	/** Radius around the terminal where living enemies in Combat slow the hack. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Hack", meta = (ClampMin = "0", Units = "cm")) float ProtectRadius = 1500.f;
	/** GDD §18.3: hack speed while enemies fight near the terminal (0 = stops). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Hack", meta = (ClampMin = "0", ClampMax = "1")) float BlockedRate = 0.4f;
	/** Emre is at the terminal and typing (HUD ring, cable lights). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Hack") bool IsHacking() const { return bHacking; }
	/** Emre starts walking here once the player is within this range. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Hack", meta = (ClampMin = "0", Units = "cm")) float CallRadius = 1800.f;
	/** A barrier objective (GDD §18.3) sends Emre: bInCalled = to this terminal, bInManaged = the barrier decides, not the player's distance. */
	void SetCalled(bool bInCalled, bool bInManaged) { bCalled = bInCalled; bManaged = bInManaged; }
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
	bool bHacking = false;
	bool bCalled = false;
	bool bManaged = false;
	bool bAnnounced = false;
	double NextMoveOrder = 0.0;
};
