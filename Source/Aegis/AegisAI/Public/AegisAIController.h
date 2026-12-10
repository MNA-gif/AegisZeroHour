// GDD §14.3 AAegisAIController, GDD §5.2 AI architecture (StateTree + AIPerception), GDD §14.6 aegis.AI.Freeze
// GDD §4.9: the enemy's UAegisDetectionComponent (sight + light + stance + noise meter) and its alarm state decide the
// target: Combat = the player is the target (damage and arena alerts give it at once); leaving Combat (45 s without
// contact) drops it. Outside Combat UpdateInvestigate walks: Suspicious to the last sight / noise point, Search to random
// points around the search centre, Hidden walks the enemy's AAegisPatrolRoute (or goes back to its post when it has none).

#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "Enemies/AegisDetectionComponent.h"
#include "AegisAIController.generated.h"

class UStateTreeAIComponent;
class AAegisEnemyBase;
struct FAegisDamageResult;

UCLASS()
class AEGISAI_API AAegisAIController : public AAIController
{
	GENERATED_BODY()

public:
	AAegisAIController();

	UFUNCTION(BlueprintPure, Category = "Aegis|AI") AActor* GetTarget() const { return Target.Get(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") AAegisEnemyBase* GetEnemy() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") bool HasAttackToken() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|AI") void SetTarget(AActor* NewTarget);

	/** GDD §5.2 melee token (limit from the enemy's DA_CombatTuning). */
	bool TryAcquireMeleeToken();
	bool CanAcquireMeleeToken() const;
	/** GDD §5.2 ranged token (at most MaxRangedAttackers shooters at once). */
	bool TryAcquireRangedToken();
	bool CanAcquireRangedToken() const;
	void ReleaseAttackToken();

	/** GDD §4.9: the no-target behaviour of the current alarm state (called by the "Aegis Wait For Target" task). */
	void UpdateInvestigate(float DeltaSeconds);
	/** Suspicious / Search: the point it walks to now (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") FVector GetInvestigatePoint() const { return InvestigatePoint; }
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") bool IsInvestigating() const { return bInvestigating; }
	/** Hidden: the patrol stop it walks to / waits at (-1 = no route) (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") int32 GetPatrolStop() const { return PatrolStop; }
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") int32 GetPatrolStopsReached() const { return PatrolStopsReached; }

	/** Chase: when the path to the target is partial (the enemy stands on a ledge, the target is below), jump down
	 *  toward the target once the ledge is reached. Returns true when it jumped (UAegisCombatTuning "Ledge Drop"). */
	bool TryLedgeDrop(AActor* ChaseTarget, bool bMoveFailed);
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") int32 GetLedgeDrops() const { return LedgeDrops; }

	/** aegis.AI.Freeze: logic paused, movement stopped, the pawn's clock stopped. */
	void SetFrozen(bool bFreeze);
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") bool IsFrozen() const { return bFrozen; }

	/** Set by aegis.AI.Freeze so controllers that possess later freeze too. */
	static bool bFreezeAll;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void OnPossess(APawn* InPawn) override;
	virtual void OnUnPossess() override;

	UFUNCTION() void HandleAlarmStateChanged(EAegisAlarmState OldState, EAegisAlarmState NewState);
	UFUNCTION() void HandleEnemyDamaged(const FAegisDamageResult& Result);
	UFUNCTION() void HandleEnemyAlerted(AActor* AlertTarget);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|AI") TObjectPtr<UStateTreeAIComponent> StateTreeAI;

private:
	TWeakObjectPtr<AActor> Target;
	bool bFrozen = false;
	bool bInvestigating = false;
	FVector InvestigatePoint = FVector::ZeroVector;
	float SearchWaitLeft = 0.f;

	/** GDD §4.9 Hidden: patrol along the enemy's AAegisPatrolRoute, or walk back to the post (spawn point). */
	void UpdatePatrol(float DeltaSeconds, const class UAegisDetectionTuning* T);
	FVector PostLocation = FVector::ZeroVector;
	FRotator PostRotation = FRotator::ZeroRotator;
	int32 PatrolStop = -1;
	int32 PatrolDirection = 1;
	int32 PatrolStopsReached = 0;
	float PatrolWaitLeft = 0.f;
	bool bPatrolMoving = false;
	bool bReturningToPost = false;

	int32 LedgeDrops = 0;
	float LastLedgeDropTime = -1000.f;
	FVector PendingDropDir = FVector::ZeroVector;
	bool bDropPending = false;
	void UpdateLedgeDrop();
};
