// GDD §4.7 / §4.4 · one pickup on the ground (Bio-Gel, ammo, armor shard, resource fragment).
// Pulled to the player inside MagnetRadius, collected at CollectRadius. Bio-Gel and armor shards stay on the ground
// while the player is full (Not in GDD: no wasted pickups).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisLootTuning.h"
#include "AegisPickup.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UAegisLootTuning;
class AAegisPlayerCharacter;

UCLASS()
class AEGISGAMEPLAY_API AAegisPickup : public AActor
{
	GENERATED_BODY()

public:
	AAegisPickup();

	void InitPickup(EAegisLootType InType, const UAegisLootTuning* InTuning);

	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") EAegisLootType GetLootType() const { return LootType; }
	/** Gameplay tag of the type (Loot.*). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") FGameplayTag GetLootTag() const;
	/** False while the pickup would be wasted (full health for Bio-Gel, full armor for shards, full pools for ammo). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") bool CanBeCollectedBy(const AAegisPlayerCharacter* Player) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") bool IsBeingPulled() const { return bPulled; }

	/** Gives the pickup to the player and removes it. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Loot") bool Collect(AAegisPlayerCharacter* Player);

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") UStaticMeshComponent* GetMesh() const { return Mesh; }
	/** True when the pickup shows its Blender model (not the gray box sphere). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Loot") bool UsesModel() const { return bModel; }

	static FGameplayTag TagFor(EAegisLootType Type);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Loot") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Loot") TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<UStaticMesh> Fallback;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Loot") TObjectPtr<UPointLightComponent> Light;

private:
	UPROPERTY() TObjectPtr<const UAegisLootTuning> Tuning;
	EAegisLootType LootType = EAegisLootType::BioGelSmall;
	bool bPulled = false;
	bool bModel = false;
	float Age = 0.f;
	float Phase = 0.f;
};
