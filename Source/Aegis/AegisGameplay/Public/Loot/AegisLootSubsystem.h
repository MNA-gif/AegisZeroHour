// GDD §4.7 Dynamic loot algorithm · UAegisLootSubsystem (GDD §14.3)
// Listens to UAegisCombatEventsSubsystem::OnEnemyKilled, decides the drops (steps 1-4) and spawns them with the
// scarcity cap and magnet (step 5). Values: DA_LootTuning + DT_LootRules (Project Settings > Aegis Gameplay).
// aegis.Loot.Debug 0|1 prints every decision on screen and to the log (GDD §14.6).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Data/AegisLootTuning.h"
#include "Enemies/AegisEnemyBase.h"
#include "AegisLootSubsystem.generated.h"

class AAegisPickup;
class AAegisPlayerCharacter;

/** Everything the algorithm looks at for one kill. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisLootContext
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loot") FGameplayTag Role;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loot") EAegisKillType KillType = EAegisKillType::Normal;
	/** Player health / max health, 0..1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loot") float HealthPct = 1.f;
	/** Held weapon (magazine + pool) / (magazine size + pool cap), 0..1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loot") float AmmoPct = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loot") float TimeSinceLastBioGel = 1000.f;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisLootCollectedSignature, EAegisLootType, Type, AAegisPickup*, Pickup);

UCLASS()
class AEGISGAMEPLAY_API UAegisLootSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static bool bDebug;

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

	/** Steps 1-4 of GDD §4.7 for one kill, without spawning anything. Reasons go to OutLog when given. */
	TArray<EAegisLootType> EvaluateDrops(const FAegisLootContext& Context, TArray<FString>* OutLog = nullptr);

	/** Blueprint / test version of EvaluateDrops. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Loot", meta = (DisplayName = "Evaluate Drops"))
	TArray<EAegisLootType> K2_EvaluateDrops(const FAegisLootContext& Context) { return EvaluateDrops(Context); }

	/** The context for the local player now (health, ammo, time since the last Bio-Gel). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Loot")
	FAegisLootContext MakeContext(AAegisEnemyBase* Enemy, EAegisKillType KillType) const;

	/** Spawns the drops around Location (step 5: cap and magnet). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Loot")
	TArray<AAegisPickup*> SpawnDrops(const TArray<EAegisLootType>& Drops, FVector Location);

	UFUNCTION(BlueprintCallable, Category = "Aegis|Loot") void SetSeed(int32 Seed) { Stream.Initialize(Seed); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") int32 GetPickupCount() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") const UAegisLootTuning* GetTuning() const { return Tuning; }

	/** Called by AAegisPickup. */
	void NotifyCollected(AAegisPickup* Pickup);

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Loot") FAegisLootCollectedSignature OnLootCollected;

private:
	UFUNCTION() void HandleEnemyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot);
	AAegisPlayerCharacter* GetPlayer() const;

	UPROPERTY() TObjectPtr<const UAegisLootTuning> Tuning;
	TArray<TWeakObjectPtr<AAegisPickup>> Pickups;
	FRandomStream Stream;
	double LastBioGelDropTime = -1000.0;
};
