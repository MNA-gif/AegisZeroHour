// GDD §8 Boss summary table · UAegisBossComponent: phases by health, scheduled boss attacks, weak windows, twin bond, HUD data.
// Lives on an AAegisEnemyBase whose DA_Enemy has a Boss data asset; the enemy's own melee / chain / ranged AI keeps running.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Data/AegisBossData.h"
#include "AegisBossComponent.generated.h"

class AAegisEnemyBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisBossPhaseSignature, int32, NewPhase);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisBossEventSignature);

enum class EAegisChainPhase : uint8;

UCLASS(ClassGroup = "Aegis", meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisBossComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisBossComponent();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	void SetData(const UAegisBossData* InData) { Data = InData; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") const UAegisBossData* GetData() const { return Data; }

	/** The two twins call this on each other. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void LinkTwin(AAegisEnemyBase* Other);
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") AAegisEnemyBase* GetTwin() const { return Twin.Get(); }

	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetPhaseIndex() const { return Phase; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetPhaseCount() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetHealthFraction() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsEngaged() const { return bEngaged; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsDefeated() const { return bDefeated; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsInTransition() const { return Time < TransitionEnd; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsWeakWindowOpen() const { return Time < WeakEnd; }
	/** He stands still, does not turn and does not attack for this long (the Drill Colossus after it broke out of the sand). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void Stall(float Seconds) { StallEnd = Time + Seconds; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsStalled() const { return Time < StallEnd; }
	/** A boss attack with its own body language is under way (wind-up to strike); the enemy's generic telegraph and
	 *  strike montages wait so they do not cut it off. The hook uses the enemy chain, so it does not count. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsAttackAnimating() const { return bAttacking && Current.Type != EAegisBossAttackType::Hook; }
	/** Seconds until the running attack strikes, -1 when none is winding up (attack glint). */
	float GetWindupLeft() const { return bAttacking && AttackStrikeAt > Time ? static_cast<float>(AttackStrikeAt - Time) : -1.f; }
	/** The signature attack that is running (null = none). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") class AAegisBossMove* GetMove() const;
	/** The last signature attack, also after the boss is done with it (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") class AAegisBossMove* GetLastMove() const;
	/** Wings, sword and flight of SERAPHIM (GDD 21.10); null for the others. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") class AAegisBossRig* GetRig() const;
	/** He plays a part in a scene before the fight: nobody can hurt him, he notices nobody. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void SetOnStage(bool bOn);
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsOnStage() const { return bOnStage; }
	/** A word from the scene to his rig. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void StageCue(FName Name, float Seconds);
	/** Open for WeakMultiplier for this long. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void OpenWeakWindow(float Seconds) { WeakEnd = FMath::Max(WeakEnd, Time + Seconds); }
	/** The survivor of the twins took over the attacks of the fallen one (GDD 21.8). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool HasInherited() const { return bInherited; }
	void Inherit();
	/** Where the bullets of his gun leave (false: he has none). */
	bool GetGunMuzzle(FVector& Out) const;
	/** The weapon in his hand (HandWeapon of the data). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") class UStaticMeshComponent* GetHandWeapon() const { return HandWeapon; }
	/** Damage multiplier the boss takes right now: 0 in a phase transition, WeakMultiplier in a weak window. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetDamageGate() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetNameCardAlpha() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetPhaseThreshold(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetAttacksDone() const { return AttacksDone; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetAttackCount(EAegisBossAttackType Type) const;
	/** Seconds the twin has left before it rises again (0 = no countdown). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetReviveCountdown() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsEnraged() const { return bEnraged; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetSpeedMultiplier() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetDamageMultiplier() const;
	/** Tests: the intro plays again (as on a second try). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void ReplayIntro() { bIntroDone = false; bEngaged = false; }
	/** The intro scene is over: the fight starts now. */
	void FinishIntro();
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsInIntro() const { return bInIntro; }
	/** A lethal hit: true = he goes into his death scene instead of dying (DeathLines in the data, GDD §7.1). */
	bool BeginDying(AActor* Killer);
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsDying() const { return bDying; }
	/** Its intro scene played (the HUD shows no second name card). */
	bool HadIntro() const { return bIntroDone; }
	/** GDD §18.2: back on the last navmesh point it stood on (fell into the sea or off the map). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") bool ReturnToSafeGround();
	/** Tests: run one attack of the current phase now. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") bool ForceAttack(EAegisBossAttackType Type);

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Boss") FAegisBossPhaseSignature OnPhaseChanged;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Boss") FAegisBossEventSignature OnEngaged;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Boss") FAegisBossEventSignature OnDefeated;

	/** HUD: the live bosses of this world (twins show as one pair). */
	static void GetActiveBosses(const UWorld* World, TArray<UAegisBossComponent*>& Out);

private:
	AAegisEnemyBase* Owner() const;
	AActor* GetPlayer() const;
	const FAegisBossPhase* CurrentPhase() const;
	void EnterPhase(int32 NewPhase);
	void UpdatePhase();
	void UpdateAttacks();
	void BeginAttack(const FAegisBossAttack& A);
	void ExecuteAttack();
	void UpdateRun();
	void UpdateTwin();
	void UpdateEnd();
	void UpdateSafety();
	void SpawnAdds(TSubclassOf<AAegisEnemyBase> Class, int32 Count);
	int32 CountAddsAlive() const;
	void SpawnShell(const FVector& Where, float Delay, float Radius, float Damage, const FLinearColor& Color, bool bLeavesFire = false) const;

	UPROPERTY(Transient) TObjectPtr<const UAegisBossData> Data;
	TWeakObjectPtr<AAegisEnemyBase> Twin;
	TArray<TWeakObjectPtr<AAegisEnemyBase>> Adds;
	TMap<uint8, double> NextReady;
	TMap<uint8, int32> Done;

	double Time = 0.0;
	double EngageTime = 0.0;
	double TransitionEnd = 0.0;
	double WeakEnd = 0.0;
	double StallEnd = 0.0;
	double NextAttack = 0.0;
	double AttackStrikeAt = 0.0;
	double AttackEnd = 0.0;
	double ChargeEnd = 0.0;
	double TwinDeadSince = -1.0;
	int32 Phase = -1;
	int32 AttacksDone = 0;
	int32 ShotsLeft = 0;
	double NextShot = 0.0;
	bool bEngaged = false;
	bool bInIntro = false;
	bool bIntroDone = false;
	bool bDying = false;
	double DyingSince = 0.0;
	TWeakObjectPtr<AActor> DyingKiller;
	TWeakObjectPtr<class AAegisBossDeath> DeathScene;
	void UpdateDying();
	bool bHasSafe = false;
	FVector LastSafe = FVector::ZeroVector;
	double NextSafety = 0.0;
	double OffNavSince = -1.0;
	bool bDefeated = false;
	bool bEnraged = false;
	bool bAttacking = false;
	bool bChargeActive = false;
	bool bChargeHit = false;
	bool bWatchHook = false;
	bool bPrevChaining = false;
	bool bEndHandled = false;
	FAegisBossAttack Current;
	TWeakObjectPtr<class AAegisBossMove> Move;
	TWeakObjectPtr<class AAegisBossRig> Rig;
	void EnsureRig();
	bool bOnStage = false;
	/** A cue that came before his rig was there (the scene begins play before he does). */
	FName CueWaits;
	UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> HandWeapon;
	UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> SecondWeapon;
	UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> GunMesh;
	EAegisChainPhase ShownChain = EAegisChainPhase(0);
	class UStaticMeshComponent* Carry(const UAegisBossData* From, FName Bone);
	bool bInherited = false;
	void AbortMove();
	void UpdateBody();
	FVector ChargeDir = FVector::ForwardVector;
	float BaseRunSpeed = 0.f;
};
