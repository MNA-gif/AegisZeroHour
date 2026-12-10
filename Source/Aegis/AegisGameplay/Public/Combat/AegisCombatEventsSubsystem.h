// GDD §4.5 Chrono-Reflex bar gains, GDD §4.7 loot (M0 step 8) · one place that announces combat events for the whole world.
// Listeners (UAegisChronoComponent, later UAegisLootSubsystem and the style score) bind here instead of to every enemy.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Enemies/AegisEnemyBase.h"
#include "AegisCombatEventsSubsystem.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FAegisEnemyKilledSignature, AAegisEnemyBase*, Enemy, AActor*, Killer, EAegisKillType, KillType, bool, bHeadshot);

UCLASS()
class AEGISGAMEPLAY_API UAegisCombatEventsSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Called by AAegisEnemyBase when it dies. */
	void NotifyEnemyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot);

	UFUNCTION(BlueprintPure, Category = "Aegis|Combat")
	int32 GetKillCount() const { return KillCount; }

	/** Every enemy death in this world (kill type, headshot, who killed it). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Combat")
	FAegisEnemyKilledSignature OnEnemyKilled;

private:
	int32 KillCount = 0;
};
