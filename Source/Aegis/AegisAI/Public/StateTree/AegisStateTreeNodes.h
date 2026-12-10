// GDD §5.2 AI architecture · StateTree tasks and conditions for enemies (ST_*), GDD M0 step 6: detect -> run -> melee.
// Every node reads the AIController from the StateTree context (UStateTreeAIComponentSchema).
// Tasks fail when the enemy staggers or dies so the tree goes back to the root and picks the Staggered state.

#pragma once

#include "CoreMinimal.h"
#include "StateTreeTaskBase.h"
#include "StateTreeConditionBase.h"
#include "AegisStateTreeNodes.generated.h"

class AAIController;

USTRUCT()
struct AEGISAI_API FAegisSTControllerData
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Context")
	TObjectPtr<AAIController> AIController = nullptr;
};

/** Running until the controller has a target (Combat). Meanwhile the alarm state's walk runs (GDD §4.9: Suspicious goes to
 *  the noise, Search walks the area; AAegisAIController::UpdateInvestigate). */
USTRUCT(meta = (DisplayName = "Aegis Wait For Target", Category = "Aegis"))
struct AEGISAI_API FAegisSTTask_WaitForTarget : public FStateTreeTaskCommonBase
{
	GENERATED_BODY()
	using FInstanceDataType = FAegisSTControllerData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
};

/**
 * Runs to the target. Succeeds once within AttackRange and holding a melee token (GDD §5.2).
 * Without a free token the enemy waits at HoldDistance.
 */
USTRUCT(meta = (DisplayName = "Aegis Chase Target", Category = "Aegis"))
struct AEGISAI_API FAegisSTTask_ChaseTarget : public FStateTreeTaskCommonBase
{
	GENERATED_BODY()
	using FInstanceDataType = FAegisSTControllerData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
	virtual void ExitState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
};

/** Telegraph -> hit -> recovery (AAegisEnemyBase). Releases the token at the end. */
USTRUCT(meta = (DisplayName = "Aegis Melee Attack", Category = "Aegis"))
struct AEGISAI_API FAegisSTTask_MeleeAttack : public FStateTreeTaskCommonBase
{
	GENERATED_BODY()
	using FInstanceDataType = FAegisSTControllerData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual EStateTreeRunStatus EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
	virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
	virtual void ExitState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
};

USTRUCT()
struct AEGISAI_API FAegisSTRangedCombatData
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Context")
	TObjectPtr<AAIController> AIController = nullptr;

	bool bFleeing = false;
	bool bShooting = false;

	/** GDD §5.1 Glass Cannon high ground: the claimed perch, the last one given up, and timers. */
	TWeakObjectPtr<class AAegisPerchPoint> Perch;
	TWeakObjectPtr<class AAegisPerchPoint> DroppedPerch;
	float PerchNoSight = 0.f;
	float PerchSearchCooldown = 0.f;
};

/**
 * GDD §5.1 Support / Glass Cannon: keeps PreferredRange from the target, flees when it comes closer than FleeDistance,
 * walks in until it sees the target, and shoots (UAegisEnemyData ranged attack) while holding a ranged token
 * (GDD §5.2, at most 3 shooters). The token goes back after each shot so the shooters take turns. Never succeeds.
 * With bUsesPerches it first claims a free AAegisPerchPoint (highest first) that sees the target, walks there and
 * shoots from it; it gives the perch up when the target comes too close or stays out of sight.
 */
USTRUCT(meta = (DisplayName = "Aegis Ranged Combat", Category = "Aegis"))
struct AEGISAI_API FAegisSTTask_RangedCombat : public FStateTreeTaskCommonBase
{
	GENERATED_BODY()
	using FInstanceDataType = FAegisSTRangedCombatData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
	virtual void ExitState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
};

/** Stands still while the enemy is staggered (short or glory stagger), succeeds when it is over. */
USTRUCT(meta = (DisplayName = "Aegis Staggered", Category = "Aegis"))
struct AEGISAI_API FAegisSTTask_Staggered : public FStateTreeTaskCommonBase
{
	GENERATED_BODY()
	using FInstanceDataType = FAegisSTControllerData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual EStateTreeRunStatus EnterState(FStateTreeExecutionContext& Context, const FStateTreeTransitionResult& Transition) const override;
	virtual EStateTreeRunStatus Tick(FStateTreeExecutionContext& Context, const float DeltaTime) const override;
};

USTRUCT(meta = (DisplayName = "Aegis Is Staggered", Category = "Aegis"))
struct AEGISAI_API FAegisSTCondition_IsStaggered : public FStateTreeConditionCommonBase
{
	GENERATED_BODY()
	using FInstanceDataType = FAegisSTControllerData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual bool TestCondition(FStateTreeExecutionContext& Context) const override;

	UPROPERTY(EditAnywhere, Category = "Condition")
	bool bInvert = false;
};

USTRUCT(meta = (DisplayName = "Aegis Has Target", Category = "Aegis"))
struct AEGISAI_API FAegisSTCondition_HasTarget : public FStateTreeConditionCommonBase
{
	GENERATED_BODY()
	using FInstanceDataType = FAegisSTControllerData;
	virtual const UStruct* GetInstanceDataType() const override { return FInstanceDataType::StaticStruct(); }
	virtual bool TestCondition(FStateTreeExecutionContext& Context) const override;

	UPROPERTY(EditAnywhere, Category = "Condition")
	bool bInvert = false;
};
