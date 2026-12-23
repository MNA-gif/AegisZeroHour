// GDD §7.3 Sunucu tapınağı savunması · Emre pulls the data out of the main server for three minutes while waves come through three
// entrances. Enemy fire on the server tower stops the download; a Sand Claw comes out of the floor at minute two.
//  - AAegisServerTower: the tower in the middle; feels enemy fire, cannot be destroyed.
//  - AAegisServerDefense: the siege. Starts when Emre's terminal is hacked, keeps the arena going until 100 %, then the server
//    overloads and the pulse kills what is left.

#pragma once

#include "CoreMinimal.h"
#include "Environment/AegisBreakableProp.h"
#include "Data/AegisProgress.h"
#include "AegisServerDefense.generated.h"

class AAegisArenaDirector;
class AAegisHackTerminal;
class ALight;
class UAegisTempleData;

UCLASS()
class AEGISGAMEPLAY_API AAegisServerTower : public AAegisBreakableProp
{
	GENERATED_BODY()

public:
	virtual bool ApplyBreakDamage(float Damage, FVector From, float Force = 1.f) override { return false; }
	virtual void TakeEnemyFire(float Damage, const FVector& From) override;
	double LastEnemyHit = -100.0;
	UPROPERTY(BlueprintReadOnly, Category = "Aegis|Defence") int32 EnemyHits = 0;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisDefenseSignature);

UCLASS()
class AEGISGAMEPLAY_API AAegisServerDefense : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bDone ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override { bDone = bElite = true; bRunning = false; Seconds = 1.e6f; }

	AAegisServerDefense();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Defence") TObjectPtr<UAegisTempleData> Data;
	/** Emre starts the download here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Defence") TObjectPtr<AAegisHackTerminal> Terminal;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Defence") TObjectPtr<AAegisServerTower> Tower;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Defence") TObjectPtr<AAegisArenaDirector> Arena;
	/** The elite comes out of the floor here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Defence") FVector ElitePoint = FVector::ZeroVector;
	/** Lights of the tower: white while it runs, red while it is stopped. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Defence") TArray<TObjectPtr<ALight>> TowerLights;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Defence") FAegisDefenseSignature OnDone;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Defence") void StartDefense();
	UFUNCTION(BlueprintPure, Category = "Aegis|Defence") bool IsRunning() const { return bRunning; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Defence") bool IsDone() const { return bDone; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Defence") bool IsPaused() const { return bPaused; }
	/** 0..1 of the download. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Defence") float GetProgress() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Defence") bool IsEliteOut() const { return bElite; }
	/** Tests: jump to this second of the download. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Defence") void SetSeconds(float NewSeconds) { Seconds = NewSeconds; }

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION() void HandleHacked() { StartDefense(); }
	void SpawnElite();
	void Finish();
	void Say(FName Key, FName Speaker, const FText& Line, float Hold = 3.2f);

	bool bRunning = false, bDone = false, bPaused = false, bElite = false;
	float Seconds = 0.f;
	int32 Told = 0;
	TArray<FLinearColor> LightColors;
};
