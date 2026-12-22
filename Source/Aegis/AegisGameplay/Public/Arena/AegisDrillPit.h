// GDD §7.3 Boss: Rourke Haddad ("Matkap-Kolos") · the round drill pit and what the fight does with it.
//  - Phase 1: charges and mortars (his DA_Boss); a charge into the wall dazes him.
//  - Phase 2: he dives under the sand. A dune follows the player and bursts open under them: up on the scaffold it does not hurt, but it
//    brings the scaffold down. When he comes up, two coolers on his back stand open.
//  - Phase 3: the cockpit glass is gone (hits on Haddad count x3), the armour burns, the middle of the pit turns to quicksand.
//  - End: Haddad crawls out, says his line and is silenced by hand (an execution); then the way to the vault opens.

#pragma once

#include "CoreMinimal.h"
#include "Environment/AegisBreakableProp.h"
#include "AegisDrillPit.generated.h"

class AAegisArenaDoor;
class AAegisEnemyBase;
class AAegisFireFX;
class AAegisMortarShell;
class AAegisQuicksand;
class UAegisTempleData;
class UAudioComponent;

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

/** Cooler on the back of the Colossus: only open for a few seconds after a dive. */
UCLASS()
class AEGISGAMEPLAY_API AAegisPitCooler : public AAegisBreakableProp
{
	GENERATED_BODY()

public:
	AAegisPitCooler();
	virtual bool ApplyBreakDamage(float Damage, FVector From, float Force = 1.f) override;
	void SetOpen(bool bOn, float Health);
	float Left = 0.f;
	bool bOpen = false;
	bool bBurst = false;
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UPointLightComponent> Glow;
	TWeakObjectPtr<class AAegisDrillPit> Pit;
};

UENUM(BlueprintType)
enum class EAegisDiveState : uint8
{
	Surface,
	Wave,      // under the sand, on the way to the player
	Strike     // the warning circle is on the ground
};

UCLASS()
class AEGISGAMEPLAY_API AAegisDrillPit : public AActor
{
	GENERATED_BODY()

public:
	/** The actor stands in the middle of the pit, on the floor. */
	AAegisDrillPit();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<UAegisTempleData> Data;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AAegisEnemyBase> Boss;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TArray<TObjectPtr<AAegisPitScaffold>> Scaffolds;
	/** Sand of phases 1-2, and the big one of phase 3 (with the floors that belong to them). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AAegisQuicksand> SmallSand;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AActor> SmallFloor;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AAegisQuicksand> BigSand;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AActor> BigFloor;
	/** Closes behind the player / opens after the end. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AAegisArenaDoor> EntryDoor;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TObjectPtr<AAegisArenaDoor> ExitDoor;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit", meta = (Units = "cm")) float PitRadius = 3500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Pit") TSubclassOf<AAegisFireFX> FireClass;
	/** The dune that runs over him. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Pit") TObjectPtr<UStaticMeshComponent> Wave;

	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") EAegisDiveState GetDive() const { return Dive; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") int32 GetDives() const { return Dives; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") bool AreCoolersOpen() const { return CoolersLeft > 0.f; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") int32 GetCoolersBurst() const { return Bursts; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") TArray<AAegisPitCooler*> GetCoolers() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") bool IsSandBig() const { return bBig; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") bool IsCockpitOpen() const { return bCockpit; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") FVector GetCockpit() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") AAegisEnemyBase* GetPilot() const { return Pilot; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Pit") bool IsOver() const { return bOver; }
	/** Tests: dive now. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Pit") void DiveNow() { SurfaceLeft = 0.f; }
	void HandleCoolerBurst(const FVector& At);

protected:
	virtual void BeginPlay() override;

private:
	void TickDive(float Dt, class AAegisPlayerCharacter* P);
	void Emerge();
	void SetBig(bool bOn);
	AAegisPitScaffold* ScaffoldUnder(const FVector& At, float Extra) const;
	void TickEnd(float Dt, class AAegisPlayerCharacter* P);

	UPROPERTY(Transient) TArray<TObjectPtr<AAegisPitCooler>> Coolers;
	UPROPERTY(Transient) TObjectPtr<AAegisEnemyBase> Pilot;
	UPROPERTY(Transient) TArray<TObjectPtr<AAegisFireFX>> Flames;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UAudioComponent> Rumble;
	EAegisDiveState Dive = EAegisDiveState::Surface;
	FVector WaveAt = FVector::ZeroVector;
	FVector StrikeAt = FVector::ZeroVector;
	float SurfaceLeft = 2.5f;
	float DiveAge = 0.f;
	float StrikeLeft = 0.f;
	float CoolersLeft = 0.f;
	float DeadFor = 0.f;
	float HeatClock = 0.f;
	int32 Dives = 0;
	int32 Bursts = 0;
	bool bDiving = false, bLocked = false, bBig = false, bCockpit = false, bOver = false, bSaid = false;
};
