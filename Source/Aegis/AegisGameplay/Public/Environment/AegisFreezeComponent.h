// GDD §7.2 Chapter 2 "Dondurma ve parçalama" · UAegisFreezeComponent: an enemy caught in a nitrogen burst stands frozen
// (ice look, no animation, no attacks) for a few seconds; a slide kick or a ground slam then shatters it at once with the
// glory kill loot. Bosses do not freeze: the cold makes their armor plates brittle and they fall off (Frost phase 2).
// Added to the enemy at run time by FreezeEnemy; enemies that cannot be staggered (Cryo Juggernaut) are immune.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AegisFreezeComponent.generated.h"

class AAegisEnemyBase;
class UMaterialInterface;

UCLASS(ClassGroup = "Aegis", meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisFreezeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisFreezeComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Freezes one enemy (adds this component when needed). Returns true if it froze or (boss) lost its plates. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Freeze") static bool FreezeEnemy(AAegisEnemyBase* Enemy, float Seconds, AActor* Source);
	/** Every living enemy within Radius of Center. Returns how many froze. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Freeze", meta = (WorldContext = "WorldContext"))
	static int32 FreezeInRadius(const UObject* WorldContext, FVector Center, float Radius, float Seconds, AActor* Source);
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") static bool IsEnemyFrozen(const AAegisEnemyBase* Enemy);
	/** Enemies shattered since the game started (tests, chapter report). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") static int32 GetShatterCount() { return ShatterCount; }

	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") bool IsFrozen() const { return bFrozen; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") float GetTimeLeft() const;
	/** Kills the frozen owner in a burst of ice (glory kill loot). False when it is not frozen. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Freeze") bool Shatter(AActor* Killer);

private:
	void Begin(float Seconds);
	void Thaw();
	UFUNCTION() void HandlePlayerHit(AAegisEnemyBase* Enemy);
	AAegisEnemyBase* Enemy() const;

	double FrozenUntil = 0.0;
	bool bFrozen = false;
	bool bBound = false;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> OldOverlay;
	static int32 ShatterCount;
};
